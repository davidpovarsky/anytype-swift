import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

public enum AnyManagedWorkspaceCreationRecoveryState: String, Sendable, Codable, CaseIterable {
    case legacyUnresolved = "legacy-unresolved"
    case absent
    case rootPrepared = "root-prepared"
    case rootStored = "root-stored"
    case bootstrapPrepared = "bootstrap-prepared"
    case bootstrapStored = "bootstrap-stored"
    case paragraphPrepared = "paragraph-prepared"
    case complete
    case completeModified = "complete-modified"
    case completeDeleted = "complete-deleted"
    case deleted
    case obsolete

    public var canResumeOriginal: Bool {
        switch self {
        case .rootPrepared, .rootStored, .bootstrapPrepared, .bootstrapStored, .paragraphPrepared: true
        default: false
        }
    }
}

public struct AnyManagedWorkspaceCreationRecovery: Sendable, Equatable {
    public let creationID: UUID
    public let state: AnyManagedWorkspaceCreationRecoveryState
    public let objectID: String?
    public let firstParagraphID: String?
    public var canResumeOriginal: Bool { state.canResumeOriginal }

    public var receipt: AnyManagedWorkspaceCreationReceipt? {
        guard state == .complete || state == .completeModified,
              let objectID, let firstParagraphID else { return nil }
        return .init(creationID: creationID, objectID: objectID,
                     firstParagraphID: firstParagraphID, state: state)
    }
}

/// Byte-exact counterpart of the native v2 input fingerprint. No title/body is
/// persisted in the protected metadata journal. This plan is only in memory.
struct AnyManagedNativeCreationPlan: Sendable {
    static let contract = "pinkha-managed-document-creation-v2"
    static let journalKind = "managedDocumentNativeV2"
    let creationID: UUID
    let logicalID: String
    let title: String
    let initialParagraph: String
    let identity: AnyNativeCreationIdentity

    init(workspace: AnyTorahWorkspace, creationID: UUID,
         title: String, initialParagraph: String) throws {
        let logicalID = creationID.uuidString.lowercased()
        guard logicalID != "00000000-0000-0000-0000-000000000000",
              !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              title.utf8.count <= 512, initialParagraph.utf8.count <= 65_536,
              !title.utf8.contains(0), !initialParagraph.utf8.contains(0) else {
            throw AnyNativeCreationError.invalidIntent
        }
        var canonical = Data()
        for value in [Self.contract, workspace.accountID, workspace.spaceID,
                      logicalID, title, initialParagraph] {
            var length = UInt64(value.utf8.count).bigEndian
            withUnsafeBytes(of: &length) { canonical.append(contentsOf: $0) }
            canonical.append(contentsOf: value.utf8)
        }
        self.creationID = creationID
        self.logicalID = logicalID
        self.title = title
        self.initialParagraph = initialParagraph
        self.identity = try .init(workspace: workspace,
            mutationID: logicalID.replacingOccurrences(of: "-", with: ""),
            kind: Self.journalKind, fingerprint: AnyContentDigest.sha256(canonical))
    }

    var body: AnyJSON {
        .object(["managedPlaintext": .bool(true), "logicalId": .string(logicalID),
                 "title": .string(title), "initialParagraph": .string(initialParagraph)])
    }
}

/// Uses only the existing bound native transport and protected metadata owner.
/// Reconciliation is read-only. Explicit resume has its own server-enforced
/// existing-intent route; an absent local native ledger never starts a create.
struct AnyManagedNativeCreationWorkflow: Sendable {
    typealias Authorize = @Sendable () async throws -> Void
    typealias Request = @Sendable (String, [String], AnyJSON?, @escaping Authorize) async throws -> AnyJSON
    let journal: any AnyNativeCreationJournaling
    let request: Request

    func create(_ plan: AnyManagedNativeCreationPlan,
                authorize: @escaping Authorize) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await authorize()
        let reservation = try await journal.reserve(plan.identity)
        if !reservation.ownsDispatch {
            guard let receipt = try await recover(plan.identity, authorize: authorize).receipt else {
                throw AnyNativeCreationError.writeUncertain
            }
            return receipt
        }
        let response = try await request("POST", ["creations"], plan.body, authorize)
        let result = try decode(response, identity: plan.identity)
        // Capture the native ACK before any later owner/cancellation await.
        try await retain(result, identity: plan.identity)
        try await authorize()
        guard let receipt = result.receipt else { throw AnyNativeCreationError.writeUncertain }
        return receipt
    }

    func reconcile(_ plan: AnyManagedNativeCreationPlan,
                   authorize: @escaping Authorize) async throws -> AnyManagedWorkspaceCreationReceipt? {
        try await authorize()
        guard try await journal.lookup(plan.identity) != nil else { return nil }
        return try await recover(plan.identity, authorize: authorize).receipt
    }

    func recover(_ identity: AnyNativeCreationIdentity,
                 authorize: @escaping Authorize) async throws -> AnyManagedWorkspaceCreationRecovery {
        try await authorize()
        guard identity.kind == AnyManagedNativeCreationPlan.journalKind,
              identity.workspace == journal.workspace,
              let previous = try await journal.lookup(identity) else {
            throw AnyNativeCreationError.invalidIntent
        }
        let id = try AnyManagedWorkspaceCreationPlan.uuid(mutationID: identity.mutationID)
        let response = try await request("GET", ["creations", id.uuidString.lowercased()], nil, authorize)
        let result = try decode(response, identity: identity)
        if case .verified = previous, result.canResumeOriginal {
            throw AnyNativeCreationError.writeUncertain
        }
        try await retain(result, identity: identity)
        try await authorize()
        return result
    }

    func resumeOriginal(_ plan: AnyManagedNativeCreationPlan,
                        authorize: @escaping Authorize) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await authorize()
        guard let previous = try await journal.lookup(plan.identity) else {
            throw AnyNativeCreationError.invalidIntent
        }
        let current = try await recover(plan.identity, authorize: authorize)
        if let receipt = current.receipt { return receipt }
        // A previously verified creation is never replayed from an incomplete
        // replacement store. Its history must be restored/reconciled separately.
        if case .verified = previous { throw AnyNativeCreationError.writeUncertain }
        guard current.canResumeOriginal, let originalObjectID = current.objectID else {
            throw AnyEngineError.invalidOperation("original managed creation is not resumable")
        }
        let response = try await request("POST", ["creations", plan.logicalID, "resume"],
                                         plan.body, authorize)
        let result = try decode(response, identity: plan.identity)
        guard result.objectID?.utf8.elementsEqual(originalObjectID.utf8) == true else {
            throw AnyNativeCreationError.contentConflict
        }
        try await retain(result, identity: plan.identity)
        try await authorize()
        guard let receipt = result.receipt else { throw AnyNativeCreationError.writeUncertain }
        return receipt
    }

    private func retain(_ result: AnyManagedWorkspaceCreationRecovery,
                        identity: AnyNativeCreationIdentity) async throws {
        guard let objectID = result.objectID else { return }
        try await journal.record(.created(objectID), identity: identity)
        if result.receipt != nil {
            try await journal.record(.verified(objectID), identity: identity)
        }
    }

    private func decode(_ response: AnyJSON, identity: AnyNativeCreationIdentity) throws -> AnyManagedWorkspaceCreationRecovery {
        guard identity.kind == AnyManagedNativeCreationPlan.journalKind,
              let fields = response.object,
              Set(fields.keys).isSubset(of: ["contract", "logicalId", "fingerprint", "objectId", "firstParagraphId", "state"]),
              response["contract"]?.string == AnyManagedNativeCreationPlan.contract,
              let id = try? AnyManagedWorkspaceCreationPlan.uuid(mutationID: identity.mutationID),
              response["logicalId"]?.string?.utf8.elementsEqual(id.uuidString.lowercased().utf8) == true,
              let rawState = response["state"]?.string,
              let state = AnyManagedWorkspaceCreationRecoveryState(rawValue: rawState),
              state != .legacyUnresolved else {
            throw AnyEngineError.malformedResponse("managed creation identity or state")
        }
        if state == .absent {
            guard response["fingerprint"] == nil, response["objectId"] == nil,
                  response["firstParagraphId"] == nil else {
                throw AnyEngineError.malformedResponse("absent managed creation")
            }
            return .init(creationID: id, state: .absent, objectID: nil, firstParagraphID: nil)
        }
        guard response["fingerprint"]?.string?.utf8.elementsEqual(identity.fingerprint.utf8) == true,
              let objectID = response["objectId"]?.string,
              AnyManagedDocumentTransport.validComponent(objectID) else {
            throw AnyNativeCreationError.contentConflict
        }
        let paragraphID = response["firstParagraphId"]?.string
        if [.complete, .completeModified, .completeDeleted].contains(state) {
            guard let paragraphID, AnyManagedDocumentTransport.validComponent(paragraphID) else {
                throw AnyEngineError.malformedResponse("managed creation paragraph")
            }
        } else {
            guard response["firstParagraphId"] == nil else {
                throw AnyEngineError.malformedResponse("partial managed creation")
            }
        }
        return .init(creationID: id, state: state, objectID: objectID, firstParagraphID: paragraphID)
    }
}
