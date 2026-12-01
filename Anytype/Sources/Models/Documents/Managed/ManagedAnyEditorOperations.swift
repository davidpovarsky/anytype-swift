#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import Services
import UnifiedDocumentsSDK

enum ManagedAnyEditorError: Error, Equatable, Sendable {
    case wrongDocument
    case retired
    case notOpened
    case unsupportedOperation(String)
    case unsupportedInline
    case invalidMarks
    case invalidHierarchy
    case invalidReceipt
    case limit
    case pendingWrite(UUID)
    case undispatchedDraft
    case refreshUnavailable
}

/// The original renderer receives operations, never a second runtime or a
/// retained raw managed service. The factory re-enters its real presentation
/// owner for each callback and awaits all native work inside that scope.
struct ManagedAnyEditorOperations: Sendable {
    typealias Read = @Sendable (UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot
    typealias Save = @Sendable (
        UnifiedDocumentSnapshot, String, String, UUID
    ) async throws -> UnifiedEditResult

    let ownerGeneration: UUID
    let engineStartedAt: String
    /// Renderer admission, not a native capability or a write grant. The real
    /// factory may opt in only when its original code row captures literal text
    /// before scheduling work, without converting syntax-highlight attributes
    /// into semantic marks. Other factories keep the existing read-only path.
    let permitsLiteralCodeText: Bool
    private let readBody: Read
    private let saveBody: Save
    private let reconcileBody: Save?
    private let validateBody: @Sendable () async throws -> Void

    init(ownerGeneration: UUID, engineStartedAt: String,
         permitsLiteralCodeText: Bool = false,
         read: @escaping Read, save: @escaping Save,
         reconcile: Save? = nil,
         validate: @escaping @Sendable () async throws -> Void) throws {
        guard !engineStartedAt.isEmpty else { throw ManagedAnyEditorError.wrongDocument }
        self.ownerGeneration = ownerGeneration
        self.engineStartedAt = engineStartedAt
        self.permitsLiteralCodeText = permitsLiteralCodeText
        readBody = read
        saveBody = save
        reconcileBody = reconcile
        validateBody = validate
    }

    func validate() async throws {
        try Task.checkCancellation()
        try await validateBody()
    }

    func requireSnapshot(_ snapshot: UnifiedDocumentSnapshot,
                         reference: UnifiedDocumentReference) throws {
        guard snapshot.reference == reference,
              snapshot.ownerGeneration == ownerGeneration,
              snapshot.engineStartedAt.utf8.elementsEqual(engineStartedAt.utf8),
              snapshot.native.objectID.utf8.elementsEqual(reference.nativeObjectID.utf8),
              snapshot.native.spaceID.utf8.elementsEqual(reference.scope.spaceID.utf8),
              !snapshot.nativeVersion.isEmpty else {
            throw ManagedAnyEditorError.wrongDocument
        }
    }

    func read(_ reference: UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot {
        try await validate()
        let value = try await readBody(reference)
        try requireSnapshot(value, reference: reference)
        try await validate()
        return value
    }

    /// The production callback MUST reserve the complete original intention in
    /// the already-owned native journal/outbox before dispatch. Failure after
    /// possible dispatch remains uncertain; the callback must not refresh CAS,
    /// replace the UUID, or retry an absent operation as a fresh write.
    func save(_ edit: ManagedAnyPendingTextEdit) async throws -> UnifiedEditResult {
        try requireSnapshot(edit.base, reference: edit.base.reference)
        try await validate()
        let result = try await saveBody(edit.base, edit.blockID, edit.inlineSource, edit.operationID)
        try requireReceipt(result, for: edit, historicalOnly: false)
        // The owner's real callback performs its final ownership check. Do not
        // discard a returned historical ACK merely because cancellation arrived
        // after that callback completed. The document retains it before refresh.
        return result
    }

    /// Explicit status lookup for the ORIGINAL intention. The factory must use
    /// typed reconcileTextEdit (or the same journal's original attempted body),
    /// never apply, drain a captured intention, or manufacture a fresh CAS.
    func reconcile(_ edit: ManagedAnyPendingTextEdit) async throws -> UnifiedEditResult {
        guard let reconcileBody else {
            throw ManagedAnyEditorError.unsupportedOperation("readOnlyWriteReconciliation")
        }
        try requireSnapshot(edit.base, reference: edit.base.reference)
        try await validate()
        let result = try await reconcileBody(edit.base, edit.blockID, edit.inlineSource, edit.operationID)
        try requireReceipt(result, for: edit, historicalOnly: true)
        return result
    }

    private func requireReceipt(_ result: UnifiedEditResult, for edit: ManagedAnyPendingTextEdit,
                                historicalOnly: Bool) throws {
        guard result.acknowledgement.document == edit.base.reference,
              result.acknowledgement.operationID == edit.operationID else {
            throw ManagedAnyEditorError.invalidReceipt
        }
        switch result.acknowledgement.strength {
        case .historicalMutation:
            break
        case .nativeReadbackVerified where !historicalOnly:
            break
        default:
            throw ManagedAnyEditorError.invalidReceipt
        }
        if let current = result.currentSnapshot {
            try requireSnapshot(current, reference: edit.base.reference)
        }
    }
}

/// One immutable UI intention. The native journal remains its durable owner.
/// A failed/uncertain request is exposed for host recovery, never silently
/// replaced by the next keystroke or by a newly read CAS.
struct ManagedAnyPendingTextEdit: Sendable {
    let operationID: UUID
    let base: UnifiedDocumentSnapshot
    let blockID: String
    let inlineSource: String
}

/// Newer original UI input that has never been dispatched. Keeping it separate
/// prevents an earlier native ACK/read from replacing a later visible draft.
struct ManagedAnyUndispatchedTextDraft: Sendable {
    let base: UnifiedDocumentSnapshot
    let blockID: String
    let value: MiddlewareString
}
#endif
