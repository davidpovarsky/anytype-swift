import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

/// Borrows the existing native service. It has no session, engine, credential or document-store constructor.
public struct ManagedDocumentsAdapter: UnifiedDocumentsStore {
    public let scope: UnifiedDocumentScope
    let backend: any ManagedDocumentsBackend
    let localEvents = UnifiedLocalChangeBus()
    private let lifecycle: (any UnifiedDocumentLifecycleProviding)?
    private let nativeEvents: (any UnifiedDocumentEventProviding)?

    public init(service: AnyManagedWorkspaceService, workspaceID: String,
                lifecycle: (any UnifiedDocumentLifecycleProviding)? = nil,
                events: (any UnifiedDocumentEventProviding)? = nil) throws {
        try self.init(backend: OriginalManagedDocumentsBackend(service: service),
                      workspaceID: workspaceID, lifecycle: lifecycle, events: events)
    }

    init(backend: any ManagedDocumentsBackend, workspaceID: String,
         lifecycle: (any UnifiedDocumentLifecycleProviding)? = nil,
         events: (any UnifiedDocumentEventProviding)? = nil) throws {
        scope = try .init(accountID: backend.accountID, workspaceID: workspaceID, spaceID: backend.spaceID)
        guard !backend.engineStartedAt.isEmpty else { throw UnifiedDocumentFailure.wrongOwner }
        self.backend = backend; self.lifecycle = lifecycle; nativeEvents = events
    }

    public func capabilities() async throws -> UnifiedDocumentCapabilities {
        let value = try await json("GET", ["v1", "pinkha", "capabilities"])
        guard value["managedPlaintextDocuments"]?.integer == 1,
              value["managedDocumentBoundHTTP"]?.integer == 1,
              value["managedDocumentLogicalIdentity"]?.integer == 1 else {
            throw UnifiedDocumentFailure.unsupported(.read)
        }
        var operations: Set<UnifiedDocumentOperation> = [
            .resolve, .read, .list, .create, .recoverCreation, .resumeCreation, .editText,
            .opaquePreservation, .localChangeEvents, .nativePollingEvents
        ]
        // Asset methods are always present in this pinned service, but the native capability is still required.
        if value["managedDocumentAssets"]?.integer == 1 {
            operations.formUnion([.listAssets, .attachAsset, .readAsset])
        }
        if value["unifiedManagedMutations"]?.integer == 1 {
            let native = try await backend.unifiedCapabilities()
            guard native["contract"]?.string == "unified-documents-native-v1",
                  native["mutations"]?.integer == 1 else {
                throw UnifiedDocumentFailure.unsupported(.uncertainWriteReconciliation)
            }
            operations.formUnion([.uncertainWriteReconciliation, .editTags, .editMetadata, .delete, .restore])
            if native["signedHistory"]?.integer == 1 { operations.insert(.history) }
            if native["workspaceQuery"]?.integer == 1 { operations.insert(.search) }
        }
        if lifecycle != nil { operations.formUnion([.delete, .restore, .history]) }
        if nativeEvents != nil { operations.insert(.nativeChangeEvents) }
        return .init(contractVersion: UnifiedDocumentsContract.version, operations: operations,
            editableTextBlockKinds: UnifiedDocumentSnapshot.textKinds,
            maximumAssetBytes: AnyManagedAssetSource.maximumBytes, contentIsServerReadable: true,
            preservedFormats: ["native-blocks", "markdown", "asciidoc-source", "hanlin-native-payload",
                               "otzaria-annotation-envelope", "image", "pdf", "binary-file"],
            limitations: [
                "Text writes patch one existing supported native block; unknown subtrees are read/preserve only.",
                "AsciiDoc is source text; no rich AsciiDoc-to-native conversion is advertised.",
                "List cursors belong to the existing account/Space owner generation.",
                "Native acknowledgement is not peer convergence.",
                "Offline queue is attached separately to the original protected intention journal.",
                "Automatic uncertain text-write replay requires native operation-status support."
            ])
    }

    public func resolve(nativeObjectID: String) async throws -> UnifiedDocumentReference {
        try await signedIdentity(nativeObjectID: nativeObjectID).0
    }

    public func read(_ document: UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot {
        try requireScope(document)
        let (resolved, identityBytes) = try await signedIdentity(nativeObjectID: document.nativeObjectID)
        guard resolved == document else { throw UnifiedDocumentFailure.invalidReference }
        try await requireManaged(document.nativeObjectID)
        for _ in 0..<3 {
            let (objectBefore, objectBytes) = try await objectRecord(document.nativeObjectID)
            let (first, _) = try await rendering(document.nativeObjectID)
            let query = AnyJSON.object([
                "objectId": .string(document.nativeObjectID), "dataset": .string("editor_blocks"),
                "limit": .integer(10_001), "includeTotal": .bool(true),
                "sort": .array([.string("nav.pos"), .string("id")])
            ])
            let blockBytes = try await response("POST", spacePath + ["query"], body: encode(query))
            let blocks = try decode(blockBytes)
            let (second, markdownBytes) = try await rendering(document.nativeObjectID)
            let (objectAfter, _) = try await objectRecord(document.nativeObjectID)
            guard NativeExact.equal(first, second), NativeExact.equal(objectBefore, objectAfter) else { continue }
            let title = objectBefore["any"]?["name"]?.string ?? ""
            let native = try AnyEditorSnapshot(spaceID: scope.spaceID, objectID: document.nativeObjectID,
                title: title, response: blocks)
            guard native.blocks.allSatisfy({
                $0.native["_objectId"] == nil ||
                $0.native["_objectId"]?.string?.utf8.elementsEqual(document.nativeObjectID.utf8) == true
            }) else { throw UnifiedDocumentFailure.invalidReference }
            try await requireManaged(document.nativeObjectID)
            return .init(reference: document, nativeVersion: try second.requireString("version"),
                engineStartedAt: backend.engineStartedAt, ownerGeneration: backend.generation,
                native: native, nativeObject: objectBefore, markdown: try second.requireString("content"),
                responses: .init(identity: identityBytes, object: objectBytes,
                                 blockQuery: blockBytes, markdown: markdownBytes))
        }
        throw UnifiedDocumentFailure.inconsistentSnapshot
    }

    public func list(_ query: UnifiedDocumentQuery = .init()) async throws -> UnifiedDocumentPage {
        if query.text != nil || !query.tags.isEmpty || query.state != .active ||
            query.afterCursor?.hasPrefix("unified-query-v1:") == true {
            return try await queryNative(query)
        }
        try await backend.validate()
        let page = try await backend.list(after: query.afterCursor)
        var documents: [UnifiedDocumentSummary] = []
        for row in page.rows {
            do {
                let reference = try await resolve(nativeObjectID: row.objectID)
                documents.append(.init(nativeObjectID: row.objectID, title: row.title,
                                       reference: reference, identityMigrationRequired: false))
            } catch UnifiedDocumentFailure.identityMigrationRequired {
                documents.append(.init(nativeObjectID: row.objectID, title: row.title,
                                       reference: nil, identityMigrationRequired: true))
            }
        }
        try await backend.validate()
        return .init(documents: documents, nextCursor: page.nextCursor)
    }

    public func create(_ intent: UnifiedDocumentCreationIntent) async throws -> UnifiedCreationResult {
        try validateCreation(intent)
        let receipt = try await backend.create(intent)
        return try await creationResult(receipt, intent: intent)
    }

    public func creationRecovery(logicalID: UUID) async throws -> UnifiedCreationStatus {
        try await backend.creationRecovery(logicalID)
    }

    public func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] {
        try await backend.pendingCreations()
    }

    public func resumeOriginalCreation(_ intent: UnifiedDocumentCreationIntent) async throws -> UnifiedCreationResult {
        try validateCreation(intent)
        let receipt = try await backend.resumeOriginalCreation(intent)
        return try await creationResult(receipt, intent: intent)
    }

    public func prepareTextEdit(in snapshot: UnifiedDocumentSnapshot, blockID: String,
                                text: String, operationID: UUID) throws -> UnifiedTextEdit {
        try requireCurrentOwner(snapshot)
        guard UnifiedTextEditInput.acceptsText(text),
              UnifiedTextEditInput.acceptsOperationID(operationID) else {
            throw UnifiedDocumentFailure.invalidInput("text edit")
        }
        guard snapshot.editableTextBlocks.contains(where: { $0.id == blockID }) else {
            throw UnifiedDocumentFailure.readOnlyBlock(blockID)
        }
        return .init(operationID: operationID, original: snapshot, blockID: blockID, text: text)
    }

    public func apply(_ edit: UnifiedTextEdit) async throws -> UnifiedEditResult {
        try await apply(edit, beforeDispatch: { _ in })
    }

    func apply(_ edit: UnifiedTextEdit,
               beforeDispatch: @Sendable (Data) throws -> Void) async throws -> UnifiedEditResult {
        // Public value constructors do not bypass owner/input validation.
        _ = try prepareTextEdit(in: edit.original, blockID: edit.blockID,
                                text: edit.text, operationID: edit.operationID)
        let current = try await read(edit.original.reference)
        guard current.nativeVersion == edit.original.nativeVersion,
              sameContent(current, edit.original) else { throw UnifiedDocumentFailure.conflict }
        let useUnified = try await supportsUnifiedMutations()
        let request: AnyJSON = useUnified ? try originalTextMutationRequest(edit) : .object([
            "set": .object(["text": .string(edit.text)]), "unset": .array([]),
            "ifVersion": .string(edit.original.nativeVersion),
            "ifStartedAt": .string(edit.original.engineStartedAt)
        ])
        let body = try encode(request)
        let receiptBytes: Data
        try await backend.validate()
        try Task.checkCancellation()
        try beforeDispatch(body)
        do {
            if useUnified {
                receiptBytes = try encode(await backend.unifiedMutate(
                    objectID: edit.original.reference.nativeObjectID, body: request))
            } else {
                receiptBytes = try await backend.request(method: "PATCH",
                    path: editorPath(edit.original.reference.nativeObjectID) + ["blocks", edit.blockID], body: body)
            }
        } catch AnyEngineError.http(let status, let code) where status == 409 &&
            ["blocks.conflict", "blocks.engine_restarted", "unified_document.conflict",
             "unified_document.engine_restarted", "unified_document.identity_mismatch"].contains(code) {
            throw UnifiedDocumentFailure.conflict
        } catch {
            // The only safe default after calling a mutating transport is unknown dispatch.
            throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID)
        }
        let receipt: AnyJSON
        do { receipt = try decode(receiptBytes) }
        catch { throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID) }
        if useUnified {
            let acknowledgement = try mutationAcknowledgement(receipt, bytes: receiptBytes,
                document: edit.original.reference, operationID: edit.operationID,
                action: "text", request: request)
            let observed = try? await read(edit.original.reference)
            await localEvents.publish(.init(document: edit.original.reference,
                nativeVersion: observed?.nativeVersion, operationID: edit.operationID,
                origin: .localNativeCommit, acknowledgementStrength: .historicalMutation))
            return .init(acknowledgement: acknowledgement, currentSnapshot: observed)
        }
        guard receipt["recordIds"] == .array([.string(edit.blockID)]),
              let versionID = receipt["versionId"]?.string, !versionID.isEmpty,
              receipt["engineStartedAt"]?.string?.utf8.elementsEqual(edit.original.engineStartedAt.utf8) == true else {
            throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID)
        }
        let expectedVersion = receipt["editorVersion"]?.string
        let observed = try? await read(edit.original.reference)
        let verified = observed.map { candidate in
            guard let expectedVersion, !expectedVersion.isEmpty,
                  candidate.nativeVersion.utf8.elementsEqual(expectedVersion.utf8),
                  NativeExact.equal(.object(NativeExact.content(candidate.nativeObject)),
                                    .object(NativeExact.content(current.nativeObject))),
                  candidate.blocks.count == current.blocks.count else { return false }
            let byID = Dictionary(uniqueKeysWithValues: candidate.blocks.map { ($0.id, $0) })
            for block in current.blocks {
                guard let after = byID[block.id] else { return false }
                var expected = NativeExact.content(block.native)
                if block.id == edit.blockID { expected["text"] = .string(edit.text) }
                guard NativeExact.equal(.object(NativeExact.content(after.native)), .object(expected)) else { return false }
            }
            return true
        } ?? false
        let acknowledgement = UnifiedAcknowledgement(operationID: edit.operationID,
            document: edit.original.reference, strength: verified ? .nativeReadbackVerified : .nativeAccepted,
            nativeVersionID: versionID, observedEditorVersion: verified ? observed?.nativeVersion : nil,
            nativeResponse: receiptBytes)
        if verified, let observed {
            await localEvents.publish(.init(document: observed.reference, nativeVersion: observed.nativeVersion,
                operationID: edit.operationID, origin: .localNativeReadback,
                acknowledgementStrength: .nativeReadbackVerified))
        }
        return .init(acknowledgement: acknowledgement, currentSnapshot: verified ? observed : nil)
    }

    public func assets(in document: UnifiedDocumentReference, after: String? = nil) async throws -> UnifiedAssetPage {
        try requireScope(document)
        guard try await resolve(nativeObjectID: document.nativeObjectID) == document else {
            throw UnifiedDocumentFailure.invalidReference
        }
        return try await backend.listAssets(objectID: document.nativeObjectID, after: after)
    }

    public func attachAsset(to snapshot: UnifiedDocumentSnapshot, operationID: UUID,
                            fileURL: URL, name: String, mime: String,
                            serverReadableConsent: Bool) async throws -> AnyManagedAssetReference {
        try requireCurrentOwner(snapshot)
        let current = try await read(snapshot.reference)
        guard current.nativeVersion == snapshot.nativeVersion else { throw UnifiedDocumentFailure.conflict }
        return try await backend.attachAsset(objectID: snapshot.reference.nativeObjectID,
            ifVersion: snapshot.nativeVersion, mutationID: operationID, fileURL: fileURL,
            name: name, mime: mime, consent: serverReadableConsent)
    }

    /// Status of the identical original attachment, not a new attachment or a
    /// refreshed CAS. A nil result means this owner's protected journal has no
    /// matching operation; it does not authorize retrying with a new UUID.
    public func reconcileAssetAttachment(to snapshot: UnifiedDocumentSnapshot, operationID: UUID,
                                         fileURL: URL, name: String, mime: String,
                                         serverReadableConsent: Bool) async throws -> AnyManagedAssetReference? {
        try requireCurrentOwner(snapshot)
        guard try await resolve(nativeObjectID: snapshot.reference.nativeObjectID) == snapshot.reference else {
            throw UnifiedDocumentFailure.invalidReference
        }
        try await requireManaged(snapshot.reference.nativeObjectID)
        try await backend.validate()
        let asset = try await backend.reconcileAssetAttachment(objectID: snapshot.reference.nativeObjectID,
            ifVersion: snapshot.nativeVersion, mutationID: operationID, fileURL: fileURL,
            name: name, mime: mime, consent: serverReadableConsent)
        try await backend.validate()
        try Task.checkCancellation()
        return asset
    }

    public func readAsset(_ asset: AnyManagedAssetReference, in document: UnifiedDocumentReference) async throws -> Data {
        try requireScope(document)
        guard asset.objectID.utf8.elementsEqual(document.nativeObjectID.utf8),
              try await resolve(nativeObjectID: document.nativeObjectID) == document else {
            throw UnifiedDocumentFailure.invalidReference
        }
        return try await backend.readAsset(asset)
    }

    public func localChanges() async -> AsyncStream<UnifiedDocumentChange> { await localEvents.stream() }

    public func changes() async throws -> AsyncThrowingStream<UnifiedDocumentChange, any Error> {
        guard let nativeEvents else { throw UnifiedDocumentFailure.unsupported(.nativeChangeEvents) }
        try await backend.validate()
        return try await nativeEvents.changes(in: scope)
    }

    public func delete(_ document: UnifiedDocumentReference, expectedVersion: String,
                       operationID: UUID) async throws -> UnifiedAcknowledgement {
        try requireScope(document)
        if let lifecycle {
            try await backend.validate()
            return try await lifecycle.delete(document, expectedVersion: expectedVersion, operationID: operationID)
        }
        let snapshot = try await read(document)
        guard snapshot.nativeVersion.utf8.elementsEqual(expectedVersion.utf8) else { throw UnifiedDocumentFailure.conflict }
        return try await apply(prepareDeletion(in: snapshot, operationID: operationID))
    }

    public func restore(_ document: UnifiedDocumentReference, expectedVersion: String,
                        operationID: UUID) async throws -> UnifiedAcknowledgement {
        try requireScope(document)
        if let lifecycle {
            try await backend.validate()
            return try await lifecycle.restore(document, expectedVersion: expectedVersion, operationID: operationID)
        }
        let snapshot = try await read(document)
        guard snapshot.nativeVersion.utf8.elementsEqual(expectedVersion.utf8) else { throw UnifiedDocumentFailure.conflict }
        return try await apply(prepareRestoration(in: snapshot, operationID: operationID))
    }

    public func history(of document: UnifiedDocumentReference) async throws -> [UnifiedDocumentHistoryEntry] {
        try requireScope(document)
        if let lifecycle {
            try await backend.validate()
            return try await lifecycle.history(of: document)
        }
        let page = try await historyPage(of: document)
        guard page.nextCursor == nil else { throw UnifiedDocumentFailure.invalidInput("use paged native history") }
        return page.entries
    }

    func sameContent(_ a: UnifiedDocumentSnapshot, _ b: UnifiedDocumentSnapshot) -> Bool {
        guard a.reference == b.reference, a.blocks.count == b.blocks.count,
              NativeExact.equal(a.nativeObject, b.nativeObject) else { return false }
        let index = Dictionary(uniqueKeysWithValues: b.blocks.map { ($0.id, $0) })
        return a.blocks.allSatisfy { NativeExact.equal($0.native, index[$0.id]?.native) }
    }

    private func creationResult(_ receipt: AnyManagedWorkspaceCreationReceipt,
                                intent: UnifiedDocumentCreationIntent) async throws -> UnifiedCreationResult {
        guard receipt.creationID == intent.logicalID else { throw UnifiedDocumentFailure.invalidReference }
        let reference = try await resolve(nativeObjectID: receipt.objectID)
        guard reference.logicalID == intent.logicalID else { throw UnifiedDocumentFailure.invalidReference }
        let snapshot = try await read(reference)
        let acknowledgement = UnifiedAcknowledgement(operationID: intent.logicalID, document: reference,
            strength: .historicalCreation, nativeVersionID: nil, observedEditorVersion: snapshot.nativeVersion,
            nativeResponse: snapshot.responses.identity)
        await localEvents.publish(.init(document: reference, nativeVersion: snapshot.nativeVersion,
            operationID: intent.logicalID, origin: .localNativeReadback,
            acknowledgementStrength: .historicalCreation))
        return .init(acknowledgement: acknowledgement, snapshot: snapshot)
    }

    private func signedIdentity(nativeObjectID: String) async throws -> (UnifiedDocumentReference, Data) {
        guard UnifiedDocumentScope.validComponent(nativeObjectID) else { throw UnifiedDocumentFailure.invalidReference }
        let bytes: Data
        do { bytes = try await response("GET", spacePath + ["pinkha", "managed-documents", nativeObjectID, "identity"]) }
        catch AnyEngineError.http(let status, let code) where status == 404 &&
            code == "managed_creation.identity_absent" {
            throw UnifiedDocumentFailure.identityMigrationRequired
        }
        let value = try decode(bytes)
        let identity: AnyManagedDocumentIdentity
        do {
            identity = try .decode(value, expectedObjectID: nativeObjectID, accountID: scope.accountID,
                networkID: backend.nativeNetworkID ?? "", spaceID: scope.spaceID, workspaceID: scope.workspaceID)
        } catch { throw UnifiedDocumentFailure.invalidReference }
        return (try .init(scope: scope, logicalID: identity.logicalID, nativeObjectID: nativeObjectID), bytes)
    }

    private func requireManaged(_ objectID: String) async throws {
        let value = try await json("GET", spacePath + ["pinkha", "managed-documents", objectID])
        guard value["managedPlaintext"]?.bool == true,
              value["objectId"]?.string?.utf8.elementsEqual(objectID.utf8) == true,
              value["spaceId"]?.string?.utf8.elementsEqual(scope.spaceID.utf8) == true else {
            throw UnifiedDocumentFailure.invalidReference
        }
    }
    private func objectRecord(_ objectID: String) async throws -> (AnyJSON, Data) {
        let bytes = try await response("GET", spacePath + ["objects", objectID])
        let value = try decode(bytes)
        guard value["objectId"]?.string?.utf8.elementsEqual(objectID.utf8) == true,
              let record = value["record"],
              record["id"]?.string?.utf8.elementsEqual(objectID.utf8) == true,
              record["spaceId"]?.string?.utf8.elementsEqual(scope.spaceID.utf8) == true,
              record["any"]?["name"] == nil || record["any"]?["name"]?.string != nil else {
            throw UnifiedDocumentFailure.invalidReference
        }
        return (record, bytes)
    }
    private func rendering(_ objectID: String) async throws -> (AnyJSON, Data) {
        let bytes = try await response("GET", editorPath(objectID) + ["markdown"])
        let value = try decode(bytes)
        guard let version = value["version"]?.string, !version.isEmpty, version.utf8.count <= 1024,
              let content = value["content"]?.string, content.utf8.count <= 16_777_216 else {
            throw UnifiedDocumentFailure.inconsistentSnapshot
        }
        return (value, bytes)
    }
    private func validateCreation(_ intent: UnifiedDocumentCreationIntent) throws {
        guard intent.logicalID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              !intent.title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              intent.title.utf8.count <= 512, intent.initialParagraph.utf8.count <= 65_536,
              !intent.title.utf8.contains(0), !intent.initialParagraph.utf8.contains(0) else {
            throw UnifiedDocumentFailure.invalidInput("creation intent")
        }
    }
    func requireScope(_ document: UnifiedDocumentReference) throws {
        guard document.scope == scope else { throw UnifiedDocumentFailure.wrongOwner }
    }
    func requireCurrentOwner(_ snapshot: UnifiedDocumentSnapshot) throws {
        try requireScope(snapshot.reference)
        guard snapshot.ownerGeneration == backend.generation,
              snapshot.engineStartedAt.utf8.elementsEqual(backend.engineStartedAt.utf8) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
    }
    func json(_ method: String, _ path: [String], body: Data? = nil) async throws -> AnyJSON {
        try decode(await response(method, path, body: body))
    }
    func response(_ method: String, _ path: [String], body: Data? = nil) async throws -> Data {
        try await backend.validate()
        let bytes = try await backend.request(method: method, path: path, body: body)
        try await backend.validate()
        guard bytes.count <= 32 * 1024 * 1024 else { throw UnifiedDocumentFailure.inconsistentSnapshot }
        return bytes
    }
    func decode(_ data: Data) throws -> AnyJSON { try JSONDecoder().decode(AnyJSON.self, from: data) }
    func encode(_ value: AnyJSON) throws -> Data { try JSONEncoder().encode(value) }
    private var spacePath: [String] { ["v1", "spaces", scope.spaceID] }
    private func editorPath(_ objectID: String) -> [String] { spacePath + ["objects", objectID, "editor", "editor_blocks"] }
}
