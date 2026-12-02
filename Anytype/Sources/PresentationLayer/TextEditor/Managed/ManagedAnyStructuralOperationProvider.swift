#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyNative
import UnifiedDocumentsSDK

/// A current structural observation for the original renderer. The complete
/// native read remains intact. This data is neither a writer lease nor an ACK;
/// a retained journal operation remains unresolved even when a read is present.
struct ManagedAnyStructuralReadObservation: Sendable {
    let reference: UnifiedDocumentReference
    let ownerGeneration: UUID
    let engineStartedAt: String
    let networkID: String
    let read: AnyStructuralRead
    let pendingOperationID: String?
    let pendingPhase: String?
}

/// Re-enters the existing presentation owner and its original protected journal
/// for every read. No raw service, journal, document store or task escapes the
/// callback. This provider only observes: opening it cannot activate an epoch,
/// resume an intention, prepare/commit a write or select a legacy fallback.
@MainActor
final class ManagedAnyStructuralOperationProvider {
    let reference: UnifiedDocumentReference
    private let workspace: AnyNativeManagedWorkspace
    private let ownerGeneration: UUID
    private let engineStartedAt: String

    init(workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference) throws {
        self.workspace = workspace
        self.reference = reference
        ownerGeneration = workspace.scope.generation
        engineStartedAt = workspace.scope.engineStartedAt
        try requireCurrent()
    }

    func validate() async throws {
        try requireCurrent()
        try await workspace.validate()
        try requireCurrent()
    }

    func read() async throws -> ManagedAnyStructuralReadObservation {
        try requireCurrent()
        let reference = reference, ownerGeneration = ownerGeneration
        let engineStartedAt = engineStartedAt
        let observation = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(
                service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            // editorMode resolves the complete logical/native reference through
            // the original managed identity route, including the workspace.
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference,
                                 ownerGeneration: ownerGeneration, engineStartedAt: engineStartedAt)
            guard before.mode == .structuralRequired else {
                throw AnyStructuralEditorError.unavailable
            }
            let networkID = service.networkID
            return try await service.withStructuralDocument(
                objectID: reference.nativeObjectID, journal: journal,
                authorize: { try await service.validate() }
            ) { store in
                let state = try await store.open()
                let after = try await adapter.editorMode(reference)
                return try Self.join(state: state, before: before, after: after,
                    reference: reference, ownerGeneration: ownerGeneration,
                    engineStartedAt: engineStartedAt, networkID: networkID)
            }
        }
        try requireCurrent()
        return observation
    }

    /// The SDK observer only reports authenticated mode/frontier changes.
    /// The original renderer must separately call read before publishing rows.
    /// The caller owns and awaits this operation until cancellation and drain.
    func observe(
        onChange: @escaping @Sendable (UnifiedDocumentEditorModeObservation) async throws -> Void
    ) async throws {
        try requireCurrent()
        let reference = reference, ownerGeneration = ownerGeneration
        let engineStartedAt = engineStartedAt
        try await workspace.performEditorOperation { service, _ in
            let adapter = try ManagedDocumentsAdapter(
                service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            try await adapter.observeEditorModes(documents: [reference]) { observed in
                try Self.requireMode(observed, reference: reference,
                    ownerGeneration: ownerGeneration, engineStartedAt: engineStartedAt)
                try await onChange(observed)
            }
        }
        try requireCurrent()
    }

    /// Joins observations, not authority. The production path above performs
    /// the original authenticated reads and capability/owner admission first.
    /// A changing frontier fails this read without publishing a stale view.
    nonisolated static func join(
        state: AnyStructuralOperationState,
        before: UnifiedDocumentEditorModeObservation,
        after: UnifiedDocumentEditorModeObservation,
        reference: UnifiedDocumentReference,
        ownerGeneration: UUID,
        engineStartedAt: String,
        networkID: String
    ) throws -> ManagedAnyStructuralReadObservation {
        try requireMode(before, reference: reference,
                        ownerGeneration: ownerGeneration, engineStartedAt: engineStartedAt)
        try requireMode(after, reference: reference,
                        ownerGeneration: ownerGeneration, engineStartedAt: engineStartedAt)
        guard before.mode == .structuralRequired, after.mode == .structuralRequired else {
            throw AnyStructuralEditorError.unavailable
        }
        guard !networkID.isEmpty, networkID.utf8.count <= 1024,
              !networkID.utf8.contains(0) else { throw UnifiedDocumentFailure.wrongOwner }
        let read: AnyStructuralRead
        let pendingID: String?
        let pendingPhase: String?
        switch state {
        case .current(let current):
            read = current; pendingID = nil; pendingPhase = nil
        case .pending(let operationID, let phase, let current):
            guard let current else { throw AnyStructuralEditorError.unresolvedOperation }
            guard operationID.utf8.count == 64,
                  operationID.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
                  !phase.isEmpty, phase.utf8.count <= 1024 else {
                throw AnyStructuralEditorError.invalidContract("retained operation identity")
            }
            read = current; pendingID = operationID; pendingPhase = phase
        case .absent:
            throw AnyStructuralEditorError.unavailable
        case .conflict, .verifiedProvisional:
            // open/discover cannot claim the outcome of a write.
            throw AnyStructuralEditorError.invalidContract("unexpected open outcome")
        }
        guard read.original["SpaceID"]?.string.map({
                  $0.utf8.elementsEqual(reference.scope.spaceID.utf8)
              }) == true,
              read.original["ObjectID"]?.string.map({
                  $0.utf8.elementsEqual(reference.nativeObjectID.utf8)
              }) == true else { throw UnifiedDocumentFailure.wrongOwner }
        func frontier(_ values: [String]) throws -> Set<Data> {
            let exact = values.map { Data($0.utf8) }
            guard !exact.isEmpty, exact.count <= 32,
                  Set(exact).count == exact.count else {
                throw AnyStructuralEditorError.invalidContract("observation frontier")
            }
            return Set(exact)
        }
        let nativeFrontier = try frontier(read.frontier)
        guard try frontier(before.nativeFrontier) == nativeFrontier,
              try frontier(after.nativeFrontier) == nativeFrontier else {
            throw AnyStructuralEditorError.staleInput
        }
        return .init(reference: reference, ownerGeneration: ownerGeneration,
            engineStartedAt: engineStartedAt, networkID: networkID, read: read,
            pendingOperationID: pendingID, pendingPhase: pendingPhase)
    }

    private nonisolated static func requireMode(
        _ value: UnifiedDocumentEditorModeObservation,
        reference: UnifiedDocumentReference, ownerGeneration: UUID, engineStartedAt: String
    ) throws {
        guard value.document == reference, value.ownerGeneration == ownerGeneration,
              !engineStartedAt.isEmpty,
              value.engineStartedAt.utf8.elementsEqual(engineStartedAt.utf8) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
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
