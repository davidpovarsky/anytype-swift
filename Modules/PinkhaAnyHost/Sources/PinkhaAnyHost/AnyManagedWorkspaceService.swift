import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

public struct AnyManagedWorkspaceDocument: Sendable, Equatable, Identifiable {
    public let id: String
    public let title: String
}

public struct AnyManagedWorkspacePage: Sendable {
    public let documents: [AnyManagedWorkspaceDocument]
    /// An opaque continuation tied to this owner generation. A page may contain
    /// no managed rows while still advancing over ordinary native objects.
    public let nextCursor: String?
}

public struct AnyManagedWorkspaceCreationReceipt: Sendable, Equatable {
    public let creationID: UUID
    public let objectID: String
    public let firstParagraphID: String
    /// Original creation acknowledgment; modified content must be read afresh.
    public let state: AnyManagedWorkspaceCreationRecoveryState
    public init(creationID: UUID, objectID: String, firstParagraphID: String,
                state: AnyManagedWorkspaceCreationRecoveryState = .complete) {
        self.creationID = creationID; self.objectID = objectID
        self.firstParagraphID = firstParagraphID; self.state = state
    }
}

public struct AnyManagedWorkspacePendingCreation: Sendable, Equatable, Identifiable {
    public var id: UUID { creationID }
    public let creationID: UUID
    public let fingerprint: String
    public let objectID: String?
    public let contract: String
    /// V2 status can recover native IDs from metadata alone; resuming a partial
    /// creation still requires its original input and an explicit action.
    public var requiresOriginalInputForReconciliation: Bool { contract != AnyManagedNativeCreationPlan.contract }
    public init(creationID: UUID, fingerprint: String, objectID: String?,
                contract: String = "pinkha-managed-document-workflow/v1") {
        self.creationID = creationID; self.fingerprint = fingerprint
        self.objectID = objectID; self.contract = contract
    }
}

/// One immutable, bounded creation plan. The first paragraph has a deterministic
/// child intent; an uncertain operation never acquires a fresh mutation ID.
struct AnyManagedWorkspaceCreationPlan: Sendable {
    let creationID: UUID
    let objectIntent: AnyNativeObjectCreationIntent
    let initialParagraph: String
    let paragraphMutationID: String
    let identity: AnyNativeCreationIdentity

    init(workspace: AnyTorahWorkspace, creationID: UUID, title: String,
         initialParagraph: String) throws {
        guard title.utf8.count <= 512, initialParagraph.utf8.count <= 65_536 else {
            throw AnyNativeCreationError.invalidIntent
        }
        let mutationID = creationID.uuidString.replacingOccurrences(of: "-", with: "").lowercased()
        let object = try AnyNativeObjectCreationIntent(workspace: workspace, mutationID: mutationID,
            typeID: "page", initialProperties: .object(["any": .object(["name": .string(title)])]),
            managedPlaintext: true)
        let child: AnyJSON = .object([
            "domain": .string("pinkha-managed-first-paragraph/v1"),
            "account": .string(workspace.accountID), "space": .string(workspace.spaceID),
            "creationID": .string(mutationID)])
        let childID = String(AnyContentDigest.sha256(try AnyHostCanonical.bytes(child)).prefix(32))
        guard childID != mutationID else { throw AnyNativeCreationError.invalidIntent }
        let fingerprint: AnyJSON = .object([
            "domain": .string("pinkha-managed-document-workflow/v1"),
            "objectIntent": .string(object.fingerprint), "paragraphMutationID": .string(childID),
            "initialParagraph": .string(initialParagraph)])
        self.creationID = creationID
        self.objectIntent = object
        self.initialParagraph = initialParagraph
        self.paragraphMutationID = childID
        self.identity = try .init(workspace: workspace, mutationID: mutationID,
            kind: "managedDocumentWorkflow",
            fingerprint: AnyContentDigest.sha256(try AnyHostCanonical.bytes(fingerprint, maximumBytes: 131_072)))
    }

    func paragraphIntent(objectID: String) throws -> AnyNativeBlockCreationIntent {
        try .init(workspace: objectIntent.workspace, mutationID: paragraphMutationID,
            objectID: objectID, type: "paragraph", text: initialParagraph, position: "a0")
    }

    static func uuid(mutationID: String) throws -> UUID {
        guard AnyNativeCreationIdentity.isHex(mutationID, count: 32) else {
            throw AnyNativeCreationError.corruptJournal
        }
        let characters = Array(mutationID)
        let value = [0..<8, 8..<12, 12..<16, 16..<20, 20..<32]
            .map { String(characters[$0]) }.joined(separator: "-")
        guard let id = UUID(uuidString: value) else { throw AnyNativeCreationError.corruptJournal }
        return id
    }
}

/// Coordinates the two existing creator receipts in the same protected journal.
/// The injected operations are the real creator methods in the product service;
/// injection permits focused lost-reply/restart tests without another store.
struct AnyManagedDocumentWorkflow: Sendable {
    typealias Authorize = @Sendable () async throws -> Void
    typealias Confirm = @Sendable (String) async throws -> Void
    let journal: any AnyNativeCreationJournaling
    let object: @Sendable (AnyNativeObjectCreationIntent, @escaping Authorize, @escaping Confirm) async throws -> String
    let paragraph: @Sendable (AnyNativeBlockCreationIntent, @escaping Authorize, @escaping Confirm) async throws -> String

    func create(_ plan: AnyManagedWorkspaceCreationPlan,
                authorize: @escaping Authorize) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await authorize()
        let reservation = try await journal.reserve(plan.identity)
        if !reservation.ownsDispatch {
            guard let receipt = try await reconcile(plan, authorize: authorize) else {
                throw AnyNativeCreationError.writeUncertain
            }
            return receipt
        }
        let journal = journal
        let objectID = try await object(plan.objectIntent, authorize, { id in
            try await journal.record(.created(id), identity: plan.identity)
        })
        try await authorize()
        let intent = try plan.paragraphIntent(objectID: objectID)
        let blockID = try await paragraph(intent, authorize, { _ in
            try await journal.record(.verified(objectID), identity: plan.identity)
        })
        try await authorize()
        return .init(creationID: plan.creationID, objectID: objectID, firstParagraphID: blockID)
    }

    /// Native reads and journal refinements only. Both child receipts must already
    /// identify their original native objects before either creator is entered.
    func reconcile(_ plan: AnyManagedWorkspaceCreationPlan,
                   authorize: @escaping Authorize) async throws -> AnyManagedWorkspaceCreationReceipt? {
        try await authorize()
        guard let workflowState = try await journal.lookup(plan.identity),
              let objectID = try await journal.lookup(plan.objectIntent.identity)?.objectID else {
            return nil
        }
        if let recorded = workflowState.objectID, !recorded.utf8.elementsEqual(objectID.utf8) {
            throw AnyNativeCreationError.contentConflict
        }
        let intent = try plan.paragraphIntent(objectID: objectID)
        guard let originalBlockID = try await journal.lookup(intent.identity)?.objectID else { return nil }
        let journal = journal
        let verifiedObjectID = try await object(plan.objectIntent, authorize, { id in
            try await journal.record(.created(id), identity: plan.identity)
        })
        guard verifiedObjectID.utf8.elementsEqual(objectID.utf8) else {
            throw AnyNativeCreationError.contentConflict
        }
        let blockID = try await paragraph(intent, authorize, { _ in
            try await journal.record(.verified(objectID), identity: plan.identity)
        })
        guard blockID.utf8.elementsEqual(originalBlockID.utf8) else {
            throw AnyNativeCreationError.contentConflict
        }
        try await authorize()
        return .init(creationID: plan.creationID, objectID: objectID, firstParagraphID: blockID)
    }
}

/// The selected application's existing account/Space owner supplies every
/// dependency. This service creates no runtime, session, journal or credential.
public struct AnyManagedWorkspaceService: Sendable {
    public var scope: AnyManagedDocumentTransport.Scope { documents.scope }
    private let documents: AnyManagedDocumentTransport
    private let journal: AnyProtectedCreationJournal
    private let workflow: AnyManagedDocumentWorkflow
    private let nativeWorkflow: AnyManagedNativeCreationWorkflow

    public static func attach(client: AnyHTTPClient, session: AnyApplicationSession,
                              journal: AnyProtectedCreationJournal,
                              objects: AnyNativeObjectCreator, blocks: AnyNativeBlockCreator,
                              expectedNetworkID: String) async throws -> Self {
        let documents = try await AnyManagedDocumentTransport.attach(client: client,
            session: session, expectedNetworkID: expectedNetworkID)
        try documents.requireWorkspace(journal.workspace)
        try documents.requireWorkspace(objects.workspace)
        try documents.requireWorkspace(blocks.workspace)
        try await session.perform { lease in
            let value = try await client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"])
            guard value["managedDocumentWorkspace"]?.integer == 1,
                  value["managedDocumentCreation"]?.integer == 2,
                  value["managedDocumentCreationResume"]?.integer == 1,
                  value["managedDocumentLogicalIdentity"]?.integer == 1,
                  value["currentWriterObjectCreate"]?.integer == 1,
                  value["currentWriterBlockCreate"]?.integer == 1 else {
                throw AnyEngineError.incompatibleSchema("managed workspace native contract")
            }
            try await client.requireNativeAccountRun(documents.binding)
            try await lease.validate()
        }
        let workflow = AnyManagedDocumentWorkflow(journal: journal,
            object: { intent, authorize, confirmed in
                try await objects.ensureManagedObject(intent, transport: documents,
                    authorize: authorize, onNativeConfirmed: confirmed)
            },
            paragraph: { intent, authorize, confirmed in
                try await blocks.ensureManagedInitialParagraph(intent, transport: documents,
                    authorize: authorize, onNativeConfirmed: confirmed)
            })
        let nativeWorkflow = AnyManagedNativeCreationWorkflow(journal: journal,
            request: { method, suffix, body, authorize in
                try await documents.boundRequest(method: method, suffix: suffix,
                                                  body: body, authorize: authorize)
            })
        return .init(documents: documents, journal: journal, workflow: workflow,
                     nativeWorkflow: nativeWorkflow)
    }

    public func validate() async throws { try await documents.validate() }

    public func request(method: String, path: [String], body: Data?) async throws -> Data {
        try await documents.request(method: method, path: path, body: body)
    }

    private struct Cursor: Codable {
        let version: Int
        let generation: UUID
        let accountID: String
        let spaceID: String
        let afterID: String
    }

    public func list(after cursor: String? = nil) async throws -> AnyManagedWorkspacePage {
        let afterID: String?
        if let cursor {
            guard cursor.utf8.count <= 8192, let data = Data(base64Encoded: cursor) else {
                throw AnyEngineError.invalidOperation("managed workspace cursor")
            }
            let value = try JSONDecoder().decode(Cursor.self, from: data)
            guard value.version == 1, value.generation == scope.generation,
                  value.accountID.utf8.elementsEqual(scope.accountID.utf8),
                  value.spaceID.utf8.elementsEqual(scope.spaceID.utf8),
                  AnyManagedDocumentTransport.validComponent(value.afterID) else {
                throw AnyHostError.wrongWorkspace
            }
            afterID = value.afterID
        } else { afterID = nil }
        return try await documents.owner.perform { lease in
            var body: [String: AnyJSON] = ["limit": .integer(100)]
            if let afterID { body["afterId"] = .string(afterID) }
            let value = try await documents.boundRequest(method: "POST", suffix: ["query"],
                body: .object(body), authorize: { try await lease.validate() })
            guard let fields = value.object, Set(fields.keys) == ["documents", "nextAfterId"],
                  let rows = value["documents"]?.array, rows.count <= 100 else {
                throw AnyEngineError.malformedResponse("managed workspace page")
            }
            let nextID: String?
            if value["nextAfterId"] == .null { nextID = nil }
            else if let id = value["nextAfterId"]?.string,
                    AnyManagedDocumentTransport.validComponent(id),
                    afterID.map({ $0 < id }) ?? true { nextID = id }
            else { throw AnyEngineError.malformedResponse("managed workspace continuation") }
            var lastID = afterID
            let result = try rows.map { row -> AnyManagedWorkspaceDocument in
                guard let fields = row.object, Set(fields.keys) == ["objectId", "title"],
                      let id = row["objectId"]?.string, AnyManagedDocumentTransport.validComponent(id),
                      lastID.map({ $0 < id }) ?? true,
                      nextID.map({ id <= $0 }) ?? true,
                      let title = row["title"]?.string, title.utf8.count <= 16_384 else {
                    throw AnyEngineError.malformedResponse("managed workspace document")
                }
                lastID = id
                return .init(id: id, title: title)
            }
            let next = try nextID.map { id in
                try JSONEncoder().encode(Cursor(version: 1, generation: scope.generation,
                    accountID: scope.accountID, spaceID: scope.spaceID, afterID: id)).base64EncodedString()
            }
            return .init(documents: result, nextCursor: next)
        }
    }

    public func create(creationID: UUID, title: String,
                       initialParagraph: String) async throws -> AnyManagedWorkspaceCreationReceipt {
        let legacy = try AnyManagedWorkspaceCreationPlan(workspace: documents.owner.workspace,
            creationID: creationID, title: title, initialParagraph: initialParagraph)
        return try await documents.owner.perform { lease in
            if try await journal.lookup(legacy.identity) != nil {
                guard let receipt = try await workflow.reconcile(legacy, authorize: { try await lease.validate() }) else {
                    throw AnyNativeCreationError.writeUncertain
                }
                return receipt
            }
            let plan = try AnyManagedNativeCreationPlan(workspace: documents.owner.workspace,
                creationID: creationID, title: title, initialParagraph: initialParagraph)
            return try await nativeWorkflow.create(plan, authorize: { try await lease.validate() })
        }
    }

    public func reconcile(creationID: UUID, title: String,
                          initialParagraph: String) async throws -> AnyManagedWorkspaceCreationReceipt? {
        let legacy = try AnyManagedWorkspaceCreationPlan(workspace: documents.owner.workspace,
            creationID: creationID, title: title, initialParagraph: initialParagraph)
        return try await documents.owner.perform { lease in
            if try await journal.lookup(legacy.identity) != nil {
                return try await workflow.reconcile(legacy, authorize: { try await lease.validate() })
            }
            let plan = try AnyManagedNativeCreationPlan(workspace: documents.owner.workspace,
                creationID: creationID, title: title, initialParagraph: initialParagraph)
            return try await nativeWorkflow.reconcile(plan, authorize: { try await lease.validate() })
        }
    }

    /// Metadata-only native reads. This never resumes or allocates a creation.
    public func creationRecovery(creationID: UUID) async throws -> AnyManagedWorkspaceCreationRecovery {
        try await documents.owner.perform { lease in
            let mutationID = creationID.uuidString.replacingOccurrences(of: "-", with: "").lowercased()
            let legacy = try await journal.records(kind: "managedDocumentWorkflow")
                .filter { $0.identity.mutationID == mutationID }
            let native = try await journal.records(kind: AnyManagedNativeCreationPlan.journalKind)
                .filter { $0.identity.mutationID == mutationID }
            guard legacy.count + native.count == 1 else { throw AnyNativeCreationError.invalidIntent }
            if let record = legacy.first {
                try await lease.validate()
                return .init(creationID: creationID, state: .legacyUnresolved,
                             objectID: record.state.objectID, firstParagraphID: nil)
            }
            return try await nativeWorkflow.recover(native[0].identity, authorize: { try await lease.validate() })
        }
    }

    /// Explicit user action, separate from reconciliation. The native resume
    /// route atomically requires the same existing intent; absence cannot create.
    public func resumeOriginalCreation(creationID: UUID, title: String,
                                       initialParagraph: String) async throws -> AnyManagedWorkspaceCreationReceipt {
        let legacy = try AnyManagedWorkspaceCreationPlan(workspace: documents.owner.workspace,
            creationID: creationID, title: title, initialParagraph: initialParagraph)
        let plan = try AnyManagedNativeCreationPlan(workspace: documents.owner.workspace,
            creationID: creationID, title: title, initialParagraph: initialParagraph)
        return try await documents.owner.perform { lease in
            guard try await journal.lookup(legacy.identity) == nil else {
                throw AnyEngineError.invalidOperation("legacy managed creation cannot use native v2 resume")
            }
            return try await nativeWorkflow.resumeOriginal(plan, authorize: { try await lease.validate() })
        }
    }

    public func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] {
        try await documents.owner.perform { lease in
            let legacy = try await journal.records(kind: "managedDocumentWorkflow")
            let native = try await journal.records(kind: AnyManagedNativeCreationPlan.journalKind)
            var seen = Set<String>()
            let result = try (legacy + native).compactMap { record -> AnyManagedWorkspacePendingCreation? in
                guard seen.insert(record.identity.mutationID).inserted else { throw AnyNativeCreationError.corruptJournal }
                if case .verified = record.state { return nil }
                return .init(creationID: try AnyManagedWorkspaceCreationPlan.uuid(mutationID: record.identity.mutationID),
                    fingerprint: record.identity.fingerprint, objectID: record.state.objectID,
                    contract: record.identity.kind == AnyManagedNativeCreationPlan.journalKind
                        ? AnyManagedNativeCreationPlan.contract : "pinkha-managed-document-workflow/v1")
            }
            try await lease.validate()
            return result.sorted { $0.creationID.uuidString < $1.creationID.uuidString }
        }
    }
}

extension AnyManagedDocumentTransport {
    func requireWorkspace(_ workspace: AnyTorahWorkspace) throws {
        guard scope.accountID.utf8.elementsEqual(workspace.accountID.utf8),
              scope.spaceID.utf8.elementsEqual(workspace.spaceID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
    }

    func boundRequest(method: String, suffix: [String], body: AnyJSON? = nil,
                      authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyJSON {
        guard suffix.allSatisfy(Self.validComponent) else { throw AnyEngineError.invalidEndpoint }
        return try await client.requestManagedDocumentJSON(method: method,
            path: ["v1", "pinkha", "bound", "spaces", scope.spaceID, "managed-documents"] + suffix,
            body: body, binding: binding, authorize: authorize)
    }

    func requireManagedObject(id: String,
                              authorize: @escaping @Sendable () async throws -> Void) async throws {
        let value = try await boundRequest(method: "GET", suffix: [id], authorize: authorize)
        guard value["objectId"]?.string?.utf8.elementsEqual(id.utf8) == true,
              value["spaceId"]?.string?.utf8.elementsEqual(scope.spaceID.utf8) == true,
              value["managedPlaintext"]?.bool == true else {
            throw AnyNativeCreationError.createdObjectIncomplete(id)
        }
    }

    func managedObjectRecord(id: String,
                             authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyJSON {
        let value = try await boundRequest(method: "GET", suffix: [id, "object"], authorize: authorize)
        guard value["objectId"]?.string?.utf8.elementsEqual(id.utf8) == true,
              let record = value["record"], record["id"]?.string?.utf8.elementsEqual(id.utf8) == true,
              record["spaceId"]?.string?.utf8.elementsEqual(scope.spaceID.utf8) == true,
              record["any"]?["type"]?.string == "page",
              record["any"]?["collections"] == nil || record["any"]?["collections"]?.array != nil else {
            throw AnyNativeCreationError.createdObjectIncomplete(id)
        }
        let collections = record["any"]?["collections"]?.array ?? []
        guard collections.allSatisfy({ $0.string != nil }),
              !collections.contains(.string("bin")), !collections.contains(.string("template")) else {
            throw AnyNativeCreationError.createdObjectIncomplete(id)
        }
        return record
    }

    func managedBlockRecord(objectID: String, blockID: String,
                            authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyJSON {
        guard Self.validComponent(blockID) else { throw AnyNativeCreationError.invalidIntent }
        let value = try await boundRequest(method: "POST", suffix: [objectID, "query"],
            body: .object(["objectId": .string(objectID), "dataset": .string("editor_blocks"),
                "limit": .integer(10_001), "includeTotal": .bool(true),
                "sort": .array([.string("nav.pos"), .string("id")])]), authorize: authorize)
        guard let rows = value["records"]?.array, rows.count <= 10_000,
              value["total"]?.integer == Int64(rows.count), value["hasNext"]?.bool == false else {
            throw AnyEngineError.readLimit
        }
        var seen = Set<String>()
        for row in rows {
            guard let id = row["id"]?.string, Self.validComponent(id), seen.insert(id).inserted else {
                throw AnyEngineError.malformedResponse("managed block record")
            }
        }
        guard let row = rows.first(where: { $0["id"]?.string?.utf8.elementsEqual(blockID.utf8) == true }) else {
            throw AnyNativeCreationError.createdObjectIncomplete(blockID)
        }
        return row
    }
}
