#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyNative
import UnifiedDocumentsSDK

/// No new runtime/session/journal. Every call re-enters the same original owner,
/// resolves the complete logical reference and borrows its existing Store.
@MainActor
final class ManagedAnyCompleteOperationProvider {
    enum Mode: Sendable, Equatable { case keyboard, rich }
    let reference: UnifiedDocumentReference
    let mode: Mode
    private let workspace: AnyNativeManagedWorkspace
    private let generation: UUID
    private let startedAt: String
    #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
    private(set) var completeNativeAdmission: ManagedAnyCompleteNativeAdmission?
    #endif

    init(workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference,
         mode: Mode = .keyboard) throws {
        self.mode = mode
        self.workspace = workspace; self.reference = reference
        generation = workspace.scope.generation; startedAt = workspace.scope.engineStartedAt
        try requireCurrent()
    }

    #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
    convenience init(workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference,
                     nativeAdmission: ManagedAnyCompleteNativeAdmission) throws {
        try self.init(workspace: workspace, reference: reference)
        try nativeAdmission.requireScope(reference: reference, workspace: workspace)
        completeNativeAdmission = nativeAdmission
    }
    #endif

    func validate() async throws {
        try requireCurrent()
        try await workspace.validate()
        try requireCurrent()
    }

    func read() async throws -> ManagedAnyCompleteReadObservation {
        if mode == .rich { return try await readRich() }
        try requireCurrent()
        let reference = reference, generation = generation, startedAt = startedAt
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let nativeAdmission = completeNativeAdmission
        #endif
        let result: ManagedAnyCompleteReadObservation = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            let capabilities = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                try nativeAdmission.requireCapabilities(capabilities, reference: reference)
            } else {
                try ManagedAnyCompleteEvidence.requireWriter(capabilities)
            }
            #else
            try ManagedAnyCompleteEvidence.requireWriter(capabilities)
            #endif
            let operation: @Sendable (AnyStructuralDocumentStore) async throws -> ManagedAnyCompleteReadObservation = { store in
                let pending: AnyStructuralCompleteRetainedInput?
                if let id = try await store.retainedPendingOperation() {
                    // A different retained kind refuses; it is never adopted as complete.
                    pending = try await store.retainedCompleteKeyboardInput(operationID: id)
                } else { pending = nil }
                let read = try await store.readTorahQuoteInsertions()
                let after = try await adapter.editorMode(reference)
                return try Self.join(read: read, pending: pending, capabilities: capabilities,
                    before: before, after: after, reference: reference, generation: generation,
                    startedAt: startedAt, networkID: service.networkID, requiresSameBefore: true)
            }
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                return try await nativeAdmission.borrow(service: service, journal: journal, operation)
            }
            #endif
            return try await service.withStructuralDocument(
                objectID: reference.nativeObjectID, journal: journal,
                authorize: { try await service.validate() }, operation)
        }
        try requireCurrent()
        return result
    }

    #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
    convenience init(workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference,
                     richNativeAdmission: ManagedAnyCompleteNativeAdmission) throws {
        try self.init(workspace: workspace, reference: reference, mode: .rich)
        try richNativeAdmission.requireRichScope(reference: reference, workspace: workspace)
        completeNativeAdmission = richNativeAdmission
    }
    #endif

    private func readRich() async throws -> ManagedAnyCompleteReadObservation {
        try requireCurrent()
        let reference = reference, generation = generation, startedAt = startedAt
        #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
        let nativeAdmission = completeNativeAdmission
        #endif
        let result: ManagedAnyCompleteReadObservation = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            let complete = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            let rich = try await service.structuralRichCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                try nativeAdmission.requireRichCapabilities(rich, complete: complete, reference: reference)
            } else { try ManagedAnyCompleteRichEvidence.requireWriter(rich) }
            #else
            try ManagedAnyCompleteRichEvidence.requireWriter(rich)
            #endif
            let operation: @Sendable (AnyStructuralDocumentStore) async throws -> ManagedAnyCompleteReadObservation = { store in
                let pending: AnyStructuralRichRetainedInput?
                if let id = try await store.retainedPendingOperation() {
                    pending = try await store.retainedRichInput(operationID: id)
                } else { pending = nil }
                let read = try await store.readRich()
                let after = try await adapter.editorMode(reference)
                return try Self.joinRich(read: read, pending: pending, complete: complete, rich: rich,
                    before: before, after: after, reference: reference, generation: generation,
                    startedAt: startedAt, networkID: service.networkID, requiresSameBefore: true)
            }
            #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                return try await nativeAdmission.borrowRich(service: service, journal: journal, operation)
            }
            #endif
            return try await service.withStructuralDocument(objectID: reference.nativeObjectID,
                journal: journal, authorize: { try await service.validate() }, operation)
        }
        try requireCurrent()
        return result
    }

    func saveRich(_ input: AnyStructuralRichCaptureRequest,
                  base: ManagedAnyCompleteReadObservation) async throws -> ManagedAnyCompleteRichWriteObservation {
        try requireCurrent()
        guard mode == .rich, base.reference == reference, base.ownerGeneration == generation,
              ManagedAnyCompleteEvidence.exact(base.engineStartedAt, startedAt), base.richRead != nil,
              input.request["ObjectID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID) }) == true else {
            throw UnifiedDocumentFailure.wrongOwner
        }
        return try await richObservation(request: input.request, preparing: input, base: base)
    }

    func richStatus(request: AnyJSON) async throws -> ManagedAnyCompleteRichWriteObservation {
        try requireCurrent()
        guard mode == .rich else { throw AnyManagedCompleteEditorFailure.unavailable }
        return try await richObservation(request: request, preparing: nil, base: nil)
    }

    /// A nil prepare input performs status on the SAME retained native intent.
    /// It never captures again, allocates a new operation or calls commit.
    private func richObservation(request: AnyJSON, preparing input: AnyStructuralRichCaptureRequest?,
                                 base: ManagedAnyCompleteReadObservation?) async throws -> ManagedAnyCompleteRichWriteObservation {
        guard let operationID = request["OperationID"]?.string,
              request["Contract"]?.string == AnyStructuralRichContract.contract else {
            throw AnyManagedCompleteEditorFailure.unresolvedInput
        }
        let reference = reference, generation = generation, startedAt = startedAt
        #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
        let nativeAdmission = completeNativeAdmission
        #endif
        let result: ManagedAnyCompleteRichWriteObservation = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            if let base {
                guard ManagedAnyCompleteEvidence.exact(service.networkID, base.networkID),
                      try ManagedAnyCompleteEvidence.frontier(before.nativeFrontier) ==
                          ManagedAnyCompleteEvidence.frontier(base.read.editor.frontier) else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
            let complete = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            let rich = try await service.structuralRichCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                try nativeAdmission.requireRichCapabilities(rich, complete: complete, reference: reference)
            } else { try ManagedAnyCompleteRichEvidence.requireWriter(rich) }
            #else
            try ManagedAnyCompleteRichEvidence.requireWriter(rich)
            #endif
            let operation: @Sendable (AnyStructuralDocumentStore) async throws -> ManagedAnyCompleteRichWriteObservation = { store in
                let observed: AnyStructuralRichOperationObservation
                if let input {
                    let prepared = try await store.prepareRich(input)
                    if prepared.phase == .prepared {
                        observed = try await store.commitRich(operationID: operationID)
                    } else { observed = prepared }
                } else {
                    let retained = try await store.retainedRichInput(operationID: operationID)
                    try ManagedAnyCompleteRichEvidence.requireRetained(retained, request: request)
                    observed = try await store.richStatus(operationID: operationID)
                }
                let retained = try await store.retainedRichInput(operationID: operationID)
                try ManagedAnyCompleteRichEvidence.requireRetained(retained, request: request)
                let current: ManagedAnyCompleteReadObservation?
                if let nativeCurrent = observed.current {
                    let read = try await store.readRich(epochCID: nativeCurrent.editor.epochCID)
                    // A second current observation may not silently replace the
                    // exact snapshot that verified this immutable native record.
                    try read.requireSameWindow(nativeCurrent)
                    let after = try await adapter.editorMode(reference)
                    current = try Self.joinRich(read: read, pending: retained, complete: complete, rich: rich,
                        before: before, after: after, reference: reference, generation: generation,
                        startedAt: startedAt, networkID: service.networkID, requiresSameBefore: false)
                } else {
                    let after = try await adapter.editorMode(reference)
                    try Self.requireMode(after, reference: reference, generation: generation, startedAt: startedAt)
                    current = nil
                }
                return .init(native: observed, retained: retained, current: current)
            }
            #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                return try await nativeAdmission.borrowRich(service: service, journal: journal, operation)
            }
            #endif
            return try await service.withStructuralDocument(objectID: reference.nativeObjectID,
                journal: journal, authorize: { try await service.validate() }, operation)
        }
        try requireCurrent()
        return result
    }

    private nonisolated static func joinRich(
        read: AnyStructuralRichReadObservation, pending: AnyStructuralRichRetainedInput?,
        complete: AnyStructuralCompleteWindowCapabilities, rich: AnyStructuralRichCapabilities,
        before: UnifiedDocumentEditorModeObservation, after: UnifiedDocumentEditorModeObservation,
        reference: UnifiedDocumentReference, generation: UUID, startedAt: String,
        networkID: String, requiresSameBefore: Bool
    ) throws -> ManagedAnyCompleteReadObservation {
        let original = try join(read: read.window, pending: nil, capabilities: complete,
            before: before, after: after, reference: reference, generation: generation,
            startedAt: startedAt, networkID: networkID, requiresSameBefore: requiresSameBefore)
        if let pending {
            guard pending.request["ObjectID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID) }) == true else {
                throw UnifiedDocumentFailure.wrongOwner
            }
            try ManagedAnyCompleteRichEvidence.requireRetained(pending, request: pending.request)
        }
        return .init(reference: original.reference, ownerGeneration: original.ownerGeneration,
            engineStartedAt: original.engineStartedAt, networkID: original.networkID,
            capabilities: original.capabilities, read: original.read, pending: nil,
            richRead: read, richCapabilities: rich, richPending: pending)
    }

    func save(_ input: AnyStructuralCompleteKeyboardInput,
              base: ManagedAnyCompleteReadObservation) async throws -> ManagedAnyCompleteWriteObservation {
        try requireCurrent()
        guard base.reference == reference, base.ownerGeneration == generation,
              ManagedAnyCompleteEvidence.exact(base.engineStartedAt, startedAt),
              input.request["Request"]?["ObjectID"]?.string.map({
                  ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID)
              }) == true else { throw UnifiedDocumentFailure.wrongOwner }
        let reference = reference, generation = generation, startedAt = startedAt
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let nativeAdmission = completeNativeAdmission
        #endif
        let result: ManagedAnyCompleteWriteObservation = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope,
                  ManagedAnyCompleteEvidence.exact(service.networkID, base.networkID) else {
                throw UnifiedDocumentFailure.wrongOwner
            }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            guard try ManagedAnyCompleteEvidence.frontier(before.nativeFrontier) ==
                ManagedAnyCompleteEvidence.frontier(base.read.editor.frontier) else {
                throw AnyStructuralEditorError.staleInput
            }
            let capabilities = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                try nativeAdmission.requireCapabilities(capabilities, reference: reference)
            } else {
                try ManagedAnyCompleteEvidence.requireWriter(capabilities)
            }
            #else
            try ManagedAnyCompleteEvidence.requireWriter(capabilities)
            #endif
            let operation: @Sendable (AnyStructuralDocumentStore) async throws -> ManagedAnyCompleteWriteObservation = { store in
                let prepared = try await store.prepareCompleteKeyboard(input)
                let observed: AnyStructuralCompleteOperationObservation
                if prepared.phase == .prepared {
                    observed = try await store.commitCompleteKeyboard(operationID: input.operationID)
                } else {
                    // Unknown/pending/refused preparation is not an instruction
                    // to append again. Terminal native evidence is retained.
                    observed = prepared
                }
                let retained = try await store.retainedCompleteKeyboardInput(operationID: input.operationID)
                try ManagedAnyCompleteEvidence.requireRetained(retained, request: input.request)
                let after = try await adapter.editorMode(reference)
                try Self.requireMode(after, reference: reference, generation: generation, startedAt: startedAt)
                let current = try observed.current.map {
                    try Self.join(read: $0, pending: retained, capabilities: capabilities,
                        before: before, after: after, reference: reference, generation: generation,
                        startedAt: startedAt, networkID: service.networkID, requiresSameBefore: false)
                }
                return .init(native: observed, retained: retained, current: current)
            }
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                return try await nativeAdmission.borrow(service: service, journal: journal, operation)
            }
            #endif
            return try await service.withStructuralDocument(
                objectID: reference.nativeObjectID, journal: journal,
                authorize: { try await service.validate() }, operation)
        }
        try requireCurrent()
        return result
    }

    /// Status only for the SAME durable request. No capture, prepare, commit,
    /// operation allocation, source refresh or retry of a mutation is hidden here.
    func status(request: AnyJSON) async throws -> ManagedAnyCompleteWriteObservation {
        try requireCurrent()
        guard let operationID = request["Request"]?["OperationID"]?.string else {
            throw AnyManagedCompleteEditorFailure.unresolvedInput
        }
        let reference = reference, generation = generation, startedAt = startedAt
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let nativeAdmission = completeNativeAdmission
        #endif
        let result: ManagedAnyCompleteWriteObservation = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            let capabilities = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            // The existing Store still enforces production connect/current writer
            // gates. A recovery call cannot manufacture a writer capability.
            let operation: @Sendable (AnyStructuralDocumentStore) async throws -> ManagedAnyCompleteWriteObservation = { store in
                let original = try await store.retainedCompleteKeyboardInput(operationID: operationID)
                try ManagedAnyCompleteEvidence.requireRetained(original, request: request)
                let observed = try await store.completeKeyboardStatus(operationID: operationID)
                let retained = try await store.retainedCompleteKeyboardInput(operationID: operationID)
                try ManagedAnyCompleteEvidence.requireRetained(retained, request: request)
                let after = try await adapter.editorMode(reference)
                try Self.requireMode(after, reference: reference, generation: generation, startedAt: startedAt)
                let current = try observed.current.map {
                    try Self.join(read: $0, pending: retained, capabilities: capabilities,
                        before: before, after: after, reference: reference, generation: generation,
                        startedAt: startedAt, networkID: service.networkID, requiresSameBefore: false)
                }
                return .init(native: observed, retained: retained, current: current)
            }
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                return try await nativeAdmission.borrow(service: service, journal: journal, operation)
            }
            #endif
            return try await service.withStructuralDocument(
                objectID: reference.nativeObjectID, journal: journal,
                authorize: { try await service.validate() }, operation)
        }
        try requireCurrent()
        return result
    }

    func observe(
        onChange: @escaping @Sendable (UnifiedDocumentEditorModeObservation) async throws -> Void
    ) async throws {
        try requireCurrent()
        let reference = reference, generation = generation, startedAt = startedAt
        try await workspace.performEditorOperation { service, _ in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            try await adapter.observeEditorModes(documents: [reference]) { observed in
                try Self.requireMode(observed, reference: reference, generation: generation, startedAt: startedAt)
                try await onChange(observed)
            }
        }
        try requireCurrent()
    }

    nonisolated static func join(
        read: AnyTorahQuoteRead, pending: AnyStructuralCompleteRetainedInput?,
        capabilities: AnyStructuralCompleteWindowCapabilities,
        before: UnifiedDocumentEditorModeObservation, after: UnifiedDocumentEditorModeObservation,
        reference: UnifiedDocumentReference, generation: UUID, startedAt: String,
        networkID: String, requiresSameBefore: Bool
    ) throws -> ManagedAnyCompleteReadObservation {
        try requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
        try requireMode(after, reference: reference, generation: generation, startedAt: startedAt)
        guard !networkID.isEmpty, networkID.utf8.count <= 1024, !networkID.utf8.contains(0),
              read.editor.original["SpaceID"]?.string.map({
                  ManagedAnyCompleteEvidence.exact($0, reference.scope.spaceID)
              }) == true,
              read.editor.original["ObjectID"]?.string.map({
                  ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID)
              }) == true else { throw UnifiedDocumentFailure.wrongOwner }
        let frontier = try ManagedAnyCompleteEvidence.frontier(read.editor.frontier)
        guard try ManagedAnyCompleteEvidence.frontier(after.nativeFrontier) == frontier else {
            throw AnyStructuralEditorError.staleInput
        }
        if requiresSameBefore,
           try ManagedAnyCompleteEvidence.frontier(before.nativeFrontier) != frontier {
            throw AnyStructuralEditorError.staleInput
        }
        if let pending {
            guard pending.request["Request"]?["ObjectID"]?.string.map({
                ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID)
            }) == true else { throw UnifiedDocumentFailure.wrongOwner }
            try ManagedAnyCompleteEvidence.requireRetained(pending, request: pending.request)
        }
        return .init(reference: reference, ownerGeneration: generation, engineStartedAt: startedAt,
            networkID: networkID, capabilities: capabilities, read: read, pending: pending)
    }

    private nonisolated static func requireMode(
        _ value: UnifiedDocumentEditorModeObservation, reference: UnifiedDocumentReference,
        generation: UUID, startedAt: String
    ) throws {
        guard value.document == reference, value.ownerGeneration == generation,
              !startedAt.isEmpty, ManagedAnyCompleteEvidence.exact(value.engineStartedAt, startedAt) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
        guard value.mode == .structuralRequired else { throw AnyStructuralEditorError.unavailable }
    }

    private func requireCurrent() throws {
        try Task.checkCancellation()
        guard workspace.isCurrent, workspace.scope.generation == generation,
              ManagedAnyCompleteEvidence.exact(workspace.scope.engineStartedAt, startedAt),
              ManagedAnyCompleteEvidence.exact(workspace.scope.accountID, reference.scope.accountID),
              ManagedAnyCompleteEvidence.exact(workspace.scope.spaceID, reference.scope.spaceID) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
    }
}
#endif
