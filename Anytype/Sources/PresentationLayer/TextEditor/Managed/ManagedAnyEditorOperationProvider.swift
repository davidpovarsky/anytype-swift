#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyNative
import UnifiedDocumentsSDK

/// Re-enters the one existing Any presentation owner for every operation.
/// Neither a raw service, an adapter nor a second journal escapes a callback.
@MainActor
final class ManagedAnyEditorOperationProvider {
    let reference: UnifiedDocumentReference
    private let workspace: AnyNativeManagedWorkspace
    private let ownerGeneration: UUID
    private let engineStartedAt: String
    private let onAcknowledgement: @MainActor (UnifiedAcknowledgement) -> Void

    init(workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference,
         onAcknowledgement: @escaping @MainActor (UnifiedAcknowledgement) -> Void) throws {
        self.workspace = workspace
        self.reference = reference
        self.ownerGeneration = workspace.scope.generation
        self.engineStartedAt = workspace.scope.engineStartedAt
        self.onAcknowledgement = onAcknowledgement
        try requireCurrent()
    }

    func operations() throws -> ManagedAnyEditorOperations {
        try requireCurrent()
        return try ManagedAnyEditorOperations(
            ownerGeneration: ownerGeneration, engineStartedAt: engineStartedAt,
            permitsLiteralCodeText: true,
            read: { [self] in try await read($0) },
            save: { [self] in try await save($0, blockID: $1, source: $2, operationID: $3) },
            reconcile: { [self] in
                try await reconcile($0, blockID: $1, source: $2, operationID: $3)
            },
            validate: { [self] in try await validate() })
    }

    /// A fresh mount must surface an existing durable intention for this exact
    /// document instead of pretending its editor has no pending work.
    func requireNoPendingIntentionBeforeMount() async throws {
        try requireCurrent()
        let reference = reference
        let pending = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service,
                workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let queue = try ManagedDocumentsOfflineQueue(scope: reference.scope, journal: journal)
            return try await queue.pendingEdits().first { $0.document == reference }
        }
        try requireCurrent()
        if let pending { throw ManagedAnyEditorError.pendingWrite(pending.operationID) }
    }

    /// The SDK loop is awaited in this registered callback. Cancellation cannot
    /// release the borrowed service while a read or publication is still active.
    func observe(onChange: @escaping @Sendable (UnifiedDocumentChange) async throws -> Void) async throws {
        try requireCurrent()
        let reference = reference
        try await workspace.performEditorOperation { service, _ in
            let adapter = try ManagedDocumentsAdapter(service: service,
                workspaceID: reference.scope.workspaceID)
            try await adapter.observe(documents: [reference], onChange: onChange)
        }
    }

    private func read(_ requested: UnifiedDocumentReference) async throws -> UnifiedDocumentSnapshot {
        try requireCurrent()
        guard requested == reference else { throw UnifiedDocumentFailure.invalidReference }
        let snapshot = try await workspace.performEditorOperation { service, _ in
            let adapter = try ManagedDocumentsAdapter(service: service,
                workspaceID: requested.scope.workspaceID)
            return try await adapter.read(requested)
        }
        try requireCurrent()
        return snapshot
    }

    private func save(_ original: UnifiedDocumentSnapshot, blockID: String,
                      source: String, operationID: UUID) async throws -> UnifiedEditResult {
        try requireCurrent()
        guard original.reference == reference else { throw UnifiedDocumentFailure.invalidReference }
        let result = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service,
                workspaceID: original.reference.scope.workspaceID)
            let edit = try adapter.prepareTextEdit(in: original, blockID: blockID,
                text: source, operationID: operationID)
            let queue = try ManagedDocumentsOfflineQueue(scope: original.reference.scope,
                journal: journal)
            let retained = try await queue.enqueue(edit)
            switch retained.state {
            case .captured, .attempted:
                let outcomes = try await queue.drain(operationID: operationID, using: adapter)
                return try await Self.result(from: outcomes, edit: edit, adapter: adapter)
            case .nativeAccepted:
                // A prior callback may have been cancelled after the exact ACK
                // reached the original journal. Re-prove; never resend it.
                return try await adapter.reconcileTextEdit(edit)
            case .conflict:
                throw UnifiedDocumentFailure.conflict
            case .cancelledBeforeAttempt:
                throw UnifiedDocumentFailure.invalidInput("cancelled original editor intention")
            }
        }
        try requireCurrent()
        onAcknowledgement(result.acknowledgement)
        return result
    }

    private func reconcile(_ original: UnifiedDocumentSnapshot, blockID: String,
                           source: String, operationID: UUID) async throws -> UnifiedEditResult {
        try requireCurrent()
        guard original.reference == reference else { throw UnifiedDocumentFailure.invalidReference }
        // Reconciliation deliberately keeps the original generation/run/CAS.
        let edit = UnifiedTextEdit(operationID: operationID, original: original,
                                   blockID: blockID, text: source)
        let result = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service,
                workspaceID: original.reference.scope.workspaceID)
            let queue = try ManagedDocumentsOfflineQueue(scope: original.reference.scope,
                journal: journal)
            let entries = try await queue.pendingEdits(includeTerminal: true)
            guard let retained = entries.first(where: { $0.operationID == operationID }),
                  Self.matches(retained, edit) else {
                throw UnifiedDocumentFailure.unresolvedWrite(operationID)
            }
            switch retained.state {
            case .attempted:
                // Only this state can enter the queue's read-only status branch.
                // Captured intentions never enter drain from reconciliation.
                let outcomes = try await queue.drain(operationID: operationID, using: adapter)
                return try await Self.result(from: outcomes, edit: edit, adapter: adapter)
            case .nativeAccepted:
                return try await adapter.reconcileTextEdit(edit)
            case .captured, .cancelledBeforeAttempt:
                throw UnifiedDocumentFailure.unresolvedWrite(operationID)
            case .conflict:
                throw UnifiedDocumentFailure.conflict
            }
        }
        try requireCurrent()
        onAcknowledgement(result.acknowledgement)
        return result
    }

    private nonisolated static func result(
        from outcomes: [UnifiedQueueDrainOutcome], edit: UnifiedTextEdit,
        adapter: ManagedDocumentsAdapter
    ) async throws -> UnifiedEditResult {
        guard outcomes.count == 1, let outcome = outcomes.first else {
            throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID)
        }
        switch outcome {
        case .acknowledged(let operationID, let acknowledgement):
            guard operationID == edit.operationID,
                  acknowledgement.operationID == edit.operationID,
                  acknowledgement.document == edit.original.reference else {
                throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID)
            }
            return .init(acknowledgement: acknowledgement,
                currentSnapshot: try? await adapter.read(edit.original.reference))
        case .conflict(let operationID):
            guard operationID == edit.operationID else { throw UnifiedDocumentFailure.invalidReference }
            throw UnifiedDocumentFailure.conflict
        case .unresolved, .deferredBeforeDispatch:
            // The original journal distinguishes captured from attempted.
            // This layer does not manufacture a receipt or refresh its CAS.
            throw UnifiedDocumentFailure.unresolvedWrite(edit.operationID)
        }
    }

    private nonisolated static func matches(_ retained: UnifiedQueuedTextEdit,
                                            _ edit: UnifiedTextEdit) -> Bool {
        retained.operationID == edit.operationID &&
        retained.document == edit.original.reference &&
        retained.blockID.utf8.elementsEqual(edit.blockID.utf8) &&
        retained.text.utf8.elementsEqual(edit.text.utf8) &&
        retained.originalNativeVersion.utf8.elementsEqual(edit.original.nativeVersion.utf8) &&
        retained.originalResponses.identity == edit.original.responses.identity &&
        retained.originalResponses.object == edit.original.responses.object &&
        retained.originalResponses.blockQuery == edit.original.responses.blockQuery &&
        retained.originalResponses.markdown == edit.original.responses.markdown
    }

    private func validate() async throws {
        try requireCurrent()
        try await workspace.validate()
        try requireCurrent()
    }

    private func requireCurrent() throws {
        try Task.checkCancellation()
        guard workspace.isCurrent,
              workspace.scope.generation == ownerGeneration,
              workspace.scope.engineStartedAt.utf8.elementsEqual(engineStartedAt.utf8),
              workspace.scope.accountID.utf8.elementsEqual(reference.scope.accountID.utf8),
              workspace.scope.spaceID.utf8.elementsEqual(reference.scope.spaceID.utf8) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
    }
}
#endif
