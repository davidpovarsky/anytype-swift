import Foundation
import PinkhaAnyEngine

public struct UnifiedMetadataPatch: Codable, Sendable, Equatable {
    public let name: String?
    public let description: String?
    public let icon: String?
    public let tags: [String]?

    public init(name: String? = nil, description: String? = nil, icon: String? = nil, tags: [String]? = nil) throws {
        guard name != nil || description != nil || icon != nil || tags != nil,
              [name, description, icon].compactMap({ $0 }).allSatisfy({ $0.utf8.count <= 16_384 && !$0.utf8.contains(0) }),
              (tags?.count ?? 0) <= 100,
              (tags ?? []).allSatisfy({ !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty &&
                  $0.utf8.count <= 512 && !$0.utf8.contains(0) }) else {
            throw UnifiedDocumentFailure.invalidInput("native metadata patch")
        }
        self.name = name; self.description = description; self.icon = icon; self.tags = tags
    }

    public init(from decoder: any Decoder) throws {
        let v = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(name: v.decodeIfPresent(String.self, forKey: .name),
            description: v.decodeIfPresent(String.self, forKey: .description),
            icon: v.decodeIfPresent(String.self, forKey: .icon),
            tags: v.decodeIfPresent([String].self, forKey: .tags))
    }

    var native: AnyJSON {
        var fields: [String: AnyJSON] = [:]
        if let name { fields["name"] = .string(name) }
        if let description { fields["description"] = .string(description) }
        if let icon { fields["icon"] = .string(icon) }
        if let tags { fields["tags"] = .array(tags.map(AnyJSON.string)) }
        return .object(fields)
    }
}

public enum UnifiedNativeMutationAction: String, Codable, Sendable { case properties, trash, restore }

public struct UnifiedPreparedNativeMutation: Sendable {
    public let document: UnifiedDocumentReference
    public let operationID: UUID
    public let action: UnifiedNativeMutationAction
    /// Exact original native request; retain it if the write becomes uncertain.
    public let originalNativeRequest: Data
    let ownerGeneration: UUID
}

public struct UnifiedHistoryPage: Sendable {
    public let entries: [UnifiedDocumentHistoryEntry]
    public let nextCursor: String?
}

private struct UnifiedNativeQueryCursor: Codable {
    let schema: Int
    let scope: UnifiedDocumentScope
    let generation: UUID
    let filter: Data
    let afterID: String
}

extension ManagedDocumentsAdapter {
    public func prepareMetadataEdit(in snapshot: UnifiedDocumentSnapshot, patch: UnifiedMetadataPatch,
                                    operationID: UUID) throws -> UnifiedPreparedNativeMutation {
        try prepareObjectMutation(in: snapshot, action: .properties, properties: patch.native, operationID: operationID)
    }

    public func prepareDeletion(in snapshot: UnifiedDocumentSnapshot,
                                operationID: UUID) throws -> UnifiedPreparedNativeMutation {
        try prepareObjectMutation(in: snapshot, action: .trash, properties: nil, operationID: operationID)
    }

    public func prepareRestoration(in snapshot: UnifiedDocumentSnapshot,
                                   operationID: UUID) throws -> UnifiedPreparedNativeMutation {
        try prepareObjectMutation(in: snapshot, action: .restore, properties: nil, operationID: operationID)
    }

    /// Uses the original native object CAS capture. It never converts metadata
    /// to text or refreshes a stale capture silently.
    public func apply(_ mutation: UnifiedPreparedNativeMutation) async throws -> UnifiedAcknowledgement {
        try requireScope(mutation.document)
        let request = try decode(mutation.originalNativeRequest)
        guard mutation.ownerGeneration == backend.generation,
              request["ifStartedAt"]?.string == backend.engineStartedAt else { throw UnifiedDocumentFailure.wrongOwner }
        guard try await supportsUnifiedMutations() else {
            throw UnifiedDocumentFailure.unsupported(operation(for: mutation.action))
        }
        let current = try await read(mutation.document)
        guard NativeExact.equal(current.nativeObject["_ver"], request["ifPropertiesVersion"]),
              current.nativeObject["_applySeq"] == request["ifApplySeq"] else {
            throw UnifiedDocumentFailure.conflict
        }
        let response: AnyJSON
        try await backend.validate()
        try Task.checkCancellation()
        do {
            response = try await backend.unifiedMutate(objectID: mutation.document.nativeObjectID, body: request)
        } catch AnyEngineError.http(let status, let code) where status == 409 &&
            ["unified_document.conflict", "unified_document.engine_restarted", "pinkha.properties.conflict",
             "pinkha.properties.engine_restarted", "unified_document.identity_mismatch"].contains(code) {
            throw UnifiedDocumentFailure.conflict
        } catch {
            throw UnifiedDocumentFailure.unresolvedWrite(mutation.operationID)
        }
        let acknowledgement = try mutationAcknowledgement(response, bytes: encode(response), document: mutation.document,
            operationID: mutation.operationID, action: mutation.action.rawValue, request: request)
        await localEvents.publish(.init(document: mutation.document, nativeVersion: nil,
            operationID: mutation.operationID, origin: .localNativeCommit,
            acknowledgementStrength: .historicalMutation))
        return acknowledgement
    }

    /// Resolves an uncertain original text operation using authenticated native
    /// signed history. It never applies an absent operation, refreshes its CAS,
    /// or infers success from matching current text. The old owner generation
    /// may differ after reconnect; account/workspace/Space and original request
    /// fields remain unchanged.
    public func reconcileTextEdit(_ edit: UnifiedTextEdit) async throws -> UnifiedEditResult {
        let request = try originalTextMutationRequest(edit)
        let acknowledgement: UnifiedAcknowledgement
        do {
            acknowledgement = try await reconcileNativeMutation(in: edit.original.reference,
                operationID: edit.operationID, originalNativeRequest: encode(request))
        } catch AnyEngineError.http(_, let code) where [
            "unified_document.unresolved", "unified_document.write_uncertain",
            "unified_document.ambiguous_operation", "unified_document.operation_collision",
            "unified_document.invalid_receipt"
        ].contains(code) {
            throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID)
        } catch AnyEngineError.writeUncertain {
            throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID)
        }
        // Historical proof is separate from current content. A later writer is
        // returned honestly; a failed read leaves no usable current snapshot.
        let current = try? await read(edit.original.reference)
        return .init(acknowledgement: acknowledgement, currentSnapshot: current)
    }

    /// The single exact builder is shared by first dispatch and reconciliation.
    /// It intentionally retains the original version/run instead of current ones.
    func originalTextMutationRequest(_ edit: UnifiedTextEdit) throws -> AnyJSON {
        try requireScope(edit.original.reference)
        guard edit.operationID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              UnifiedDocumentScope.validComponent(edit.blockID),
              !edit.original.nativeVersion.isEmpty, edit.original.nativeVersion.utf8.count <= 1024,
              !edit.original.engineStartedAt.isEmpty, edit.original.engineStartedAt.utf8.count <= 128,
              edit.text.utf8.count <= 65_536, !edit.text.utf8.contains(0),
              edit.original.editableTextBlocks.contains(where: { $0.id == edit.blockID }) else {
            throw UnifiedDocumentFailure.invalidInput("original text mutation")
        }
        return .object([
            "operationId": .string(edit.operationID.uuidString.lowercased()),
            "logicalId": .string(edit.original.reference.logicalID.uuidString.lowercased()),
            "action": .string("text"), "blockId": .string(edit.blockID), "text": .string(edit.text),
            "ifVersion": .string(edit.original.nativeVersion),
            "ifStartedAt": .string(edit.original.engineStartedAt)
        ])
    }

    /// Reconciliation sends only the original request plus reconcileOnly. It
    /// cannot apply a missing operation, even when invoked after a new session.
    public func reconcileNativeMutation(in document: UnifiedDocumentReference,
                                        operationID: UUID, originalNativeRequest: Data) async throws -> UnifiedAcknowledgement {
        try requireScope(document)
        guard originalNativeRequest.count <= 128 * 1024,
              try await supportsUnifiedMutations() else {
            throw UnifiedDocumentFailure.unsupported(.uncertainWriteReconciliation)
        }
        var fields = try decode(originalNativeRequest).object ?? [:]
        guard fields["operationId"]?.string == operationID.uuidString.lowercased(),
              fields["logicalId"]?.string == document.logicalID.uuidString.lowercased(),
              let action = fields["action"]?.string,
              ["text", "properties", "trash", "restore"].contains(action),
              fields["reconcileOnly"] == nil || fields["reconcileOnly"] == .bool(false) else {
            throw UnifiedDocumentFailure.invalidInput("original native mutation")
        }
        guard try await resolve(nativeObjectID: document.nativeObjectID) == document else {
            throw UnifiedDocumentFailure.invalidReference
        }
        fields["reconcileOnly"] = .bool(true)
        let request = AnyJSON.object(fields)
        let response = try await backend.unifiedMutate(objectID: document.nativeObjectID, body: request)
        let acknowledgement = try mutationAcknowledgement(response, bytes: encode(response), document: document,
            operationID: operationID, action: action, request: request)
        await localEvents.publish(.init(document: document, nativeVersion: nil, operationID: operationID,
            origin: .localNativeCommit, acknowledgementStrength: .historicalMutation))
        return acknowledgement
    }

    public func historyPage(of document: UnifiedDocumentReference, after: String? = nil,
                            limit: Int = 100, dataset: String? = nil) async throws -> UnifiedHistoryPage {
        try requireScope(document)
        guard (1...100).contains(limit), (after?.utf8.count ?? 0) <= 16_384,
              dataset == nil || ["objects", "editor_blocks"].contains(dataset!) else {
            throw UnifiedDocumentFailure.invalidInput("native history query")
        }
        try await requireNativeExtension(.history, key: "signedHistory")
        guard try await resolve(nativeObjectID: document.nativeObjectID) == document else {
            throw UnifiedDocumentFailure.invalidReference
        }
        var body: [String: AnyJSON] = ["limit": .integer(Int64(limit))]
        if let after { body["cursor"] = .string(after) }
        if let dataset { body["dataset"] = .string(dataset) }
        let result = try await backend.unifiedHistory(objectID: document.nativeObjectID, body: .object(body))
        guard result["contract"]?.string == "unified-documents-history-v1",
              let changes = result["changes"]?.array, changes.count <= limit,
              let cursor = result["cursor"]?.string, cursor.utf8.count <= 16_384 else {
            throw UnifiedDocumentFailure.inconsistentSnapshot
        }
        let entries = try changes.map { change -> UnifiedDocumentHistoryEntry in
            guard let revision = change["Version"]?.string, !revision.isEmpty else {
                throw UnifiedDocumentFailure.inconsistentSnapshot
            }
            return .init(nativeRevisionID: revision, nativePayload: try .init(
                contractIdentifier: "unified-documents-history-v1", schemaVersion: 1, bytes: encode(change)))
        }
        return .init(entries: entries, nextCursor: cursor.isEmpty ? nil : cursor)
    }

    public func historicalProjection(of document: UnifiedDocumentReference, revision: String,
                                     dataset: String) async throws -> UnifiedOpaquePayload {
        try requireScope(document)
        guard UnifiedDocumentScope.validComponent(revision),
              ["objects", "editor_blocks"].contains(dataset) else {
            throw UnifiedDocumentFailure.invalidInput("native historical projection")
        }
        try await requireNativeExtension(.history, key: "signedHistory")
        guard try await resolve(nativeObjectID: document.nativeObjectID) == document else {
            throw UnifiedDocumentFailure.invalidReference
        }
        let result = try await backend.unifiedHistoryView(objectID: document.nativeObjectID,
            body: .object(["version": .string(revision), "dataset": .string(dataset)]))
        guard result["contract"]?.string == "unified-documents-history-v1",
              result["version"]?.string == revision, result["dataset"]?.string == dataset,
              result["records"]?.array != nil else { throw UnifiedDocumentFailure.inconsistentSnapshot }
        return try .init(contractIdentifier: "unified-documents-history-v1", schemaVersion: 1, bytes: encode(result))
    }

    func supportsUnifiedMutations() async throws -> Bool {
        let advertised = try await json("GET", ["v1", "pinkha", "capabilities"])
        guard advertised["unifiedManagedMutations"]?.integer == 1 else { return false }
        let actual = try await backend.unifiedCapabilities()
        guard actual["contract"]?.string == "unified-documents-native-v1",
              actual["mutations"]?.integer == 1 else {
            throw UnifiedDocumentFailure.unsupported(.uncertainWriteReconciliation)
        }
        return true
    }

    func queryNative(_ query: UnifiedDocumentQuery) async throws -> UnifiedDocumentPage {
        try await requireNativeExtension(.search, key: "workspaceQuery")
        guard (query.text?.utf8.count ?? 0) <= 4096, query.tags.count <= 100,
              query.tags.allSatisfy({ !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty &&
                  $0.utf8.count <= 512 }) else { throw UnifiedDocumentFailure.invalidInput("native document query") }
        var filterFields: [String: AnyJSON] = [
            "state": .string(query.state.rawValue), "tags": .array(query.tags.map(AnyJSON.string))
        ]
        if let text = query.text { filterFields["search"] = .string(text) }
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let filter = try encoder.encode(AnyJSON.object(filterFields))
        var after = ""
        if let cursor = query.afterCursor {
            let prefix = "unified-query-v1:"
            guard cursor.hasPrefix(prefix), cursor.utf8.count <= 16_384,
                  let bytes = Data(base64Encoded: String(cursor.dropFirst(prefix.count))) else {
                throw UnifiedDocumentFailure.invalidInput("native document cursor")
            }
            let captured = try JSONDecoder().decode(UnifiedNativeQueryCursor.self, from: bytes)
            guard captured.schema == 1, captured.scope == scope, captured.generation == backend.generation,
                  captured.filter == filter, UnifiedDocumentScope.validComponent(captured.afterID) else {
                throw UnifiedDocumentFailure.wrongOwner
            }
            after = captured.afterID
        }
        var body = filterFields
        body["limit"] = .integer(100)
        if !after.isEmpty { body["afterId"] = .string(after) }
        let result = try await backend.unifiedQuery(body: .object(body))
        guard let records = result["documents"]?.array, records.count <= 100 else {
            throw UnifiedDocumentFailure.inconsistentSnapshot
        }
        var previous = after, summaries: [UnifiedDocumentSummary] = []
        for record in records {
            guard let id = record["objectId"]?.string, UnifiedDocumentScope.validComponent(id),
                  id > previous, let title = record["title"]?.string, title.utf8.count <= 16_384 else {
                throw UnifiedDocumentFailure.inconsistentSnapshot
            }
            previous = id
            do {
                let reference = try await resolve(nativeObjectID: id)
                summaries.append(.init(nativeObjectID: id, title: title, reference: reference,
                                       identityMigrationRequired: false))
            } catch UnifiedDocumentFailure.identityMigrationRequired {
                summaries.append(.init(nativeObjectID: id, title: title, reference: nil,
                                       identityMigrationRequired: true))
            }
        }
        let next: String?
        if let id = result["nextAfterId"]?.string {
            guard UnifiedDocumentScope.validComponent(id), id > after, id >= previous else {
                throw UnifiedDocumentFailure.inconsistentSnapshot
            }
            next = "unified-query-v1:" + (try encoder.encode(UnifiedNativeQueryCursor(schema: 1,
                scope: scope, generation: backend.generation, filter: filter, afterID: id))).base64EncodedString()
        } else {
            guard result["nextAfterId"] == nil || result["nextAfterId"] == .null else {
                throw UnifiedDocumentFailure.inconsistentSnapshot
            }
            next = nil
        }
        try await backend.validate()
        return .init(documents: summaries, nextCursor: next)
    }

    func mutationAcknowledgement(_ receipt: AnyJSON, bytes: Data, document: UnifiedDocumentReference,
                                 operationID: UUID, action: String, request: AnyJSON) throws -> UnifiedAcknowledgement {
        let dataset = action == "text" ? "editor_blocks" : "objects"
        let recordID = action == "text" ? request["blockId"]?.string : document.nativeObjectID
        guard receipt["contract"]?.string == "unified-managed-mutation-v1",
              receipt["operationId"]?.string == operationID.uuidString.lowercased(),
              receipt["logicalId"]?.string == document.logicalID.uuidString.lowercased(),
              receipt["objectId"]?.string == document.nativeObjectID,
              receipt["state"]?.string == "committed", receipt["dataset"]?.string == dataset,
              receipt["recordId"]?.string == recordID,
              let fingerprint = receipt["fingerprint"]?.string, fingerprint.utf8.count == 64,
              fingerprint.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              let change = receipt["changeId"]?.string, !change.isEmpty, change.utf8.count <= 1024,
              receipt["replayed"]?.bool != nil,
              let record = receipt["record"], record["id"]?.string == recordID,
              record["_deletedAt"] == nil else { throw UnifiedDocumentFailure.unresolvedWrite(operationID) }
        if action == "text" {
            guard NativeExact.equal(record["text"], request["text"]) else {
                throw UnifiedDocumentFailure.unresolvedWrite(operationID)
            }
        } else if action == "properties" {
            guard let fields = request["properties"]?.object,
                  fields.allSatisfy({ NativeExact.equal(record["any"]?[$0.key], $0.value) }) else {
                throw UnifiedDocumentFailure.unresolvedWrite(operationID)
            }
        } else {
            let collections = record["any"]?["collections"]?.array ?? []
            guard collections.allSatisfy({ $0.string != nil }),
                  (action == "trash" ? collections.contains(.string("bin")) :
                    (!collections.contains(.string("bin")) && record["bin"] == nil)) else {
                throw UnifiedDocumentFailure.unresolvedWrite(operationID)
            }
        }
        return .init(operationID: operationID, document: document, strength: .historicalMutation,
                     nativeVersionID: change, observedEditorVersion: nil, nativeResponse: bytes)
    }

    private func prepareObjectMutation(in snapshot: UnifiedDocumentSnapshot, action: UnifiedNativeMutationAction,
                                       properties: AnyJSON?, operationID: UUID) throws -> UnifiedPreparedNativeMutation {
        try requireCurrentOwner(snapshot)
        guard operationID != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)),
              let version = snapshot.nativeObject["_ver"], version.object != nil,
              validVersion(version, depth: 0),
              let sequence = snapshot.nativeObject["_applySeq"]?.integer, sequence > 0 else {
            throw UnifiedDocumentFailure.invalidInput("native object CAS capture")
        }
        var body: [String: AnyJSON] = [
            "operationId": .string(operationID.uuidString.lowercased()),
            "logicalId": .string(snapshot.reference.logicalID.uuidString.lowercased()),
            "action": .string(action.rawValue), "ifStartedAt": .string(snapshot.engineStartedAt),
            "ifPropertiesVersion": version, "ifApplySeq": .integer(sequence)
        ]
        if let properties { body["properties"] = properties }
        return .init(document: snapshot.reference, operationID: operationID, action: action,
                     originalNativeRequest: try encode(.object(body)), ownerGeneration: snapshot.ownerGeneration)
    }

    private func requireNativeExtension(_ operation: UnifiedDocumentOperation, key: String) async throws {
        guard try await supportsUnifiedMutations() else { throw UnifiedDocumentFailure.unsupported(operation) }
        let capability = try await backend.unifiedCapabilities()
        guard capability[key]?.integer == 1 else { throw UnifiedDocumentFailure.unsupported(operation) }
    }

    private func operation(for action: UnifiedNativeMutationAction) -> UnifiedDocumentOperation {
        switch action { case .properties: .editMetadata; case .trash: .delete; case .restore: .restore }
    }

    private func validVersion(_ value: AnyJSON, depth: Int) -> Bool {
        guard depth <= 32 else { return false }
        switch value {
        case .string(let text): return !text.isEmpty && text.utf8.count <= 1024
        case .object(let entries):
            return !entries.isEmpty && entries.count <= 1024 &&
                entries.allSatisfy { !$0.key.isEmpty && $0.key.utf8.count <= 1024 && validVersion($0.value, depth: depth + 1) }
        default: return false
        }
    }
}
