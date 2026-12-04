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
    enum Mode: Sendable, Equatable {
        case keyboard, rich, assets, richAssets
        var includesRich: Bool { self == .rich || self == .richAssets }
        var includesAssets: Bool { self == .assets || self == .richAssets }
    }
    let reference: UnifiedDocumentReference
    let mode: Mode
    let assetPolicy: AnyManagedOriginalAssetPolicy
    let selectedWriterPolicy: AnyManagedStructuralWriterPolicy?
    private let authorizeSelectedWriter: (@Sendable () async throws -> Void)?
    private let assetEpochCID: String?
    private let workspace: AnyNativeManagedWorkspace
    private let generation: UUID
    private let startedAt: String
    #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
    private(set) var completeNativeAdmission: ManagedAnyCompleteNativeAdmission?
    #endif

    init(workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference,
         mode: Mode = .keyboard, assetEpochCID: String? = nil,
         assetPolicy: AnyManagedOriginalAssetPolicy = .readOnly,
         selectedWriterPolicy: AnyManagedStructuralWriterPolicy? = nil,
         authorizeSelectedWriter: (@Sendable () async throws -> Void)? = nil) throws {
        if let selectedWriterPolicy {
            guard mode == .richAssets, selectedWriterPolicy == .experimentalV1,
                  authorizeSelectedWriter != nil else { throw AnyStructuralEditorError.unqualifiedRuntime }
        } else if authorizeSelectedWriter != nil { throw AnyStructuralEditorError.unqualifiedRuntime }
        self.selectedWriterPolicy = selectedWriterPolicy
        self.authorizeSelectedWriter = authorizeSelectedWriter
        self.mode = mode
        self.assetEpochCID = assetEpochCID; self.assetPolicy = assetPolicy
        if mode.includesAssets {
            guard let assetEpochCID, !assetEpochCID.isEmpty, assetEpochCID.utf8.count <= 1024,
                  !assetEpochCID.utf8.contains(0) else { throw AnyManagedCompleteEditorFailure.unavailable }
        } else if assetEpochCID != nil { throw AnyManagedCompleteEditorFailure.unavailable }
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

    /// Both routes borrow the same service and journal. The opaque selected
    /// owner exists only in this fully awaited callback; it is never a field,
    /// capture, checkpoint value or detached task.
    private func performFeatureOperation<Value: Sendable>(
        _ body: @escaping @Sendable (AnyManagedWorkspaceService, AnyStructuralIntentJournal,
                                    AnyManagedExperimentalStructuralOwner?) async throws -> Value
    ) async throws -> Value {
        if let selectedWriterPolicy {
            guard let authorizeSelectedWriter else { throw AnyStructuralEditorError.unqualifiedRuntime }
            return try await workspace.performSelectedEditorOperation(authorize: authorizeSelectedWriter) {
                service, journal, selectedOwner in
                guard selectedOwner.policy == selectedWriterPolicy else {
                    throw AnyStructuralEditorError.unqualifiedRuntime
                }
                return try await body(service, journal, selectedOwner)
            }
        }
        return try await workspace.performEditorOperation { service, journal in
            try await body(service, journal, nil)
        }
    }

    private enum StoreFeature: Sendable { case combinedRead, rich, assets }

    private nonisolated static func withFeatureStore<Value: Sendable>(
        _ feature: StoreFeature, adapter: ManagedDocumentsAdapter, service: AnyManagedWorkspaceService,
        reference: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        selectedOwner: AnyManagedExperimentalStructuralOwner?,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        if let selectedOwner {
            switch feature {
            case .combinedRead:
                return try await adapter.withNativeExperimentalStructuralDocument(reference, journal: journal,
                    experimentalOwner: selectedOwner, body)
            case .rich:
                return try await adapter.withNativeRichDocument(reference, journal: journal,
                    experimentalOwner: selectedOwner, body)
            case .assets:
                return try await adapter.withNativeStructuralAssets(reference, journal: journal,
                    experimentalOwner: selectedOwner, body)
            }
        }
        switch feature {
        case .combinedRead, .rich:
            return try await service.withStructuralDocument(objectID: reference.nativeObjectID,
                journal: journal, authorize: { try await service.validate() }, body)
        case .assets:
            return try await adapter.withNativeStructuralAssets(reference, journal: journal, body)
        }
    }

    /// Reobserve capability DATA before returning from the SAME selected Store
    /// borrow. A changed response refuses delivery while its actual native ACK
    /// and intent remain in the original journal. It never retries the operation.
    private nonisolated static func requireSelectedCapabilitiesUnchanged(
        service: AnyManagedWorkspaceService, adapter: ManagedDocumentsAdapter,
        reference: UnifiedDocumentReference, complete: AnyStructuralCompleteWindowCapabilities,
        rich: AnyStructuralRichCapabilities?, append: AnyStructuralManagedAssetAppendCapabilities?,
        references: AnyStructuralManagedAssetReferenceCapabilities?,
        selected: AnyManagedStructuralWriterPolicy?
    ) async throws {
        guard let selected else { return }
        _ = try ManagedAnyCompleteSelectedWriterEvidence.requireCapabilities(complete: complete,
            rich: rich, append: append, references: references, selected: selected)
        let freshComplete = try await service.structuralCompleteWindowCapabilities(
            objectID: reference.nativeObjectID, authorize: { try await service.validate() })
        let freshRich = rich != nil ? try await service.structuralRichCapabilities(
            objectID: reference.nativeObjectID, authorize: { try await service.validate() }) : nil
        let freshAppend = append != nil ? try await adapter.nativeStructuralAssetAppendCapabilities(reference) : nil
        let freshReferences = references != nil ? try await adapter.nativeStructuralAssetReferenceCapabilities(reference) : nil
        _ = try ManagedAnyCompleteSelectedWriterEvidence.requireCapabilities(complete: freshComplete,
            rich: freshRich, append: freshAppend, references: freshReferences, selected: selected)
        guard try ManagedAnyCompleteEvidence.same(complete.original, freshComplete.original) else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }

    func read() async throws -> ManagedAnyCompleteReadObservation {
        if mode == .richAssets { return try await readRichAssets() }
        if mode == .assets { return try await readAssets() }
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

    /// The combined entry uses one ordinary Store borrow and its one protected
    /// journal. The two native read roles must describe the entire same window;
    /// they are never merged by epoch/frontier alone or retried after a race.
    private func readRichAssets() async throws -> ManagedAnyCompleteReadObservation {
        try requireCurrent()
        guard let epoch = assetEpochCID else { throw AnyManagedCompleteEditorFailure.unavailable }
        let reference = reference, generation = generation, startedAt = startedAt, policy = assetPolicy
        let selectedPolicy = selectedWriterPolicy
        let result: ManagedAnyCompleteReadObservation = try await performFeatureOperation { service, journal, selectedOwner in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            let complete = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            let rich = try await service.structuralRichCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            let append = policy == .originalNativeCapabilities
                ? try await adapter.nativeStructuralAssetAppendCapabilities(reference) : nil
            let references = policy == .originalNativeCapabilities
                ? try await adapter.nativeStructuralAssetReferenceCapabilities(reference) : nil
            // The selected branch uses the existing base SDK borrow for reads.
            // Feature mutation admission remains separate inside later borrows.
            return try await Self.withFeatureStore(.combinedRead, adapter: adapter, service: service,
                reference: reference, journal: journal, selectedOwner: selectedOwner) { store in
                var richPending: AnyStructuralRichRetainedInput?
                var assetPending: AnyStructuralManagedAssetRetainedInput?
                if let id = try await store.retainedPendingOperation() {
                    // These are read-only typed checks of the same original row.
                    // Unknown/invalid kinds refuse; no journal reset or recapture.
                    if let retained = try? await store.retainedRichInput(operationID: id) {
                        richPending = retained
                    } else if let retained = try? await store.retainedAssetInput(operationID: id) {
                        assetPending = retained
                    } else {
                        assetPending = try await store.retainedAssetReferenceInput(operationID: id)
                    }
                }
                let richRead = try await store.readRich(epochCID: epoch)
                let assetRead = try await store.readAssetReferences(epochCID: epoch)
                try assetRead.requireSameWindow(richRead.window)
                let after = try await adapter.editorMode(reference)
                let richObservation = try Self.joinRich(read: richRead, pending: richPending,
                    complete: complete, rich: rich, before: before, after: after,
                    reference: reference, generation: generation, startedAt: startedAt,
                    networkID: service.networkID, requiresSameBefore: true, selectedWriterPolicy: selectedPolicy)
                let assetObservation = try Self.joinAssets(read: assetRead, pending: assetPending,
                    complete: complete, append: append, references: references, inspected: true,
                    before: before, after: after, reference: reference, generation: generation,
                    startedAt: startedAt, networkID: service.networkID, requiresSameBefore: true, selectedWriterPolicy: selectedPolicy)
                try await Self.requireSelectedCapabilitiesUnchanged(service: service, adapter: adapter,
                    reference: reference, complete: complete, rich: rich, append: append,
                    references: references, selected: selectedPolicy)
                return try Self.joinRichAssets(richObservation, assets: assetObservation)
            }
        }
        try requireCurrent(); return result
    }

    /// Shared production join, also exercised directly by source unit coverage.
    /// A typed observation is DATA, never a promotion of either writer capability.
    nonisolated static func joinRichAssets(_ rich: ManagedAnyCompleteReadObservation,
                                          assets: ManagedAnyCompleteReadObservation) throws
        -> ManagedAnyCompleteReadObservation {
        guard rich.reference == assets.reference, rich.ownerGeneration == assets.ownerGeneration,
              rich.selectedWriterPolicy == assets.selectedWriterPolicy,
              ManagedAnyCompleteEvidence.exact(rich.engineStartedAt, assets.engineStartedAt),
              ManagedAnyCompleteEvidence.exact(rich.networkID, assets.networkID),
              rich.pending == nil, assets.pending == nil,
              rich.assetRead == nil, assets.richRead == nil,
              rich.assetPending == nil, assets.richPending == nil,
              rich.richPending == nil || assets.assetPending == nil,
              let richRead = rich.richRead, let assetRead = assets.assetRead,
              rich.richCapabilities != nil, assets.assetJournalInspected,
              try ManagedAnyCompleteEvidence.same(rich.capabilities.original, assets.capabilities.original) else {
            throw AnyManagedCompleteEditorFailure.unresolvedInput
        }
        try richRead.requireSameWindow(rich.read)
        try assetRead.requireSameWindow(assets.read)
        try assetRead.requireSameWindow(rich.read)
        return .init(reference: rich.reference, ownerGeneration: rich.ownerGeneration,
            engineStartedAt: rich.engineStartedAt, networkID: rich.networkID,
            capabilities: rich.capabilities, read: rich.read, pending: nil,
            richRead: richRead, richCapabilities: rich.richCapabilities, richPending: rich.richPending,
            assetRead: assetRead, assetAppendCapabilities: assets.assetAppendCapabilities,
            assetReferenceCapabilities: assets.assetReferenceCapabilities,
            assetPending: assets.assetPending, assetJournalInspected: true,
            selectedWriterPolicy: rich.selectedWriterPolicy)
    }

    func saveRich(_ input: AnyStructuralRichCaptureRequest,
                  base: ManagedAnyCompleteReadObservation) async throws -> ManagedAnyCompleteRichWriteObservation {
        try requireCurrent()
        guard mode.includesRich, base.reference == reference, base.ownerGeneration == generation,
              base.selectedWriterPolicy == selectedWriterPolicy,
              ManagedAnyCompleteEvidence.exact(base.engineStartedAt, startedAt), base.richRead != nil,
              input.request["ObjectID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID) }) == true else {
            throw UnifiedDocumentFailure.wrongOwner
        }
        return try await richObservation(request: input.request, preparing: input, base: base)
    }

    func richStatus(request: AnyJSON) async throws -> ManagedAnyCompleteRichWriteObservation {
        try requireCurrent()
        guard mode.includesRich else { throw AnyManagedCompleteEditorFailure.unavailable }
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
        let combined = mode == .richAssets, policy = assetPolicy
        let selectedPolicy = selectedWriterPolicy
        #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
        let nativeAdmission = completeNativeAdmission
        #endif
        let result: ManagedAnyCompleteRichWriteObservation = try await performFeatureOperation { service, journal, selectedOwner in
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
            let append = combined && policy == .originalNativeCapabilities
                ? try await adapter.nativeStructuralAssetAppendCapabilities(reference) : nil
            let references = combined && policy == .originalNativeCapabilities
                ? try await adapter.nativeStructuralAssetReferenceCapabilities(reference) : nil
            if let selectedPolicy {
                try ManagedAnyCompleteSelectedWriterEvidence.requireFamily(.rich, complete: complete,
                    rich: rich, append: append, references: references, selected: selectedPolicy)
            } else {
                #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
                if let nativeAdmission {
                    try nativeAdmission.requireRichCapabilities(rich, complete: complete, reference: reference)
                } else { try ManagedAnyCompleteRichEvidence.requireWriter(rich) }
                #else
                try ManagedAnyCompleteRichEvidence.requireWriter(rich)
                #endif
            }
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
                    let assetRead = combined
                        ? try await store.readAssetReferences(epochCID: nativeCurrent.editor.epochCID) : nil
                    try assetRead?.requireSameWindow(nativeCurrent)
                    let after = try await adapter.editorMode(reference)
                    let joined = try Self.joinRich(read: read, pending: retained, complete: complete, rich: rich,
                        before: before, after: after, reference: reference, generation: generation,
                        startedAt: startedAt, networkID: service.networkID, requiresSameBefore: false, selectedWriterPolicy: selectedPolicy)
                    if let assetRead {
                        let assets = try Self.joinAssets(read: assetRead, pending: nil, complete: complete,
                            append: append, references: references, inspected: true,
                            before: before, after: after, reference: reference, generation: generation,
                            startedAt: startedAt, networkID: service.networkID, requiresSameBefore: false, selectedWriterPolicy: selectedPolicy)
                        current = try Self.joinRichAssets(joined, assets: assets)
                    } else { current = joined }
                } else {
                    let after = try await adapter.editorMode(reference)
                    try Self.requireMode(after, reference: reference, generation: generation, startedAt: startedAt)
                    current = nil
                }
                try await Self.requireSelectedCapabilitiesUnchanged(service: service, adapter: adapter,
                    reference: reference, complete: complete, rich: rich, append: append,
                    references: references, selected: selectedPolicy)
                return .init(native: observed, retained: retained, current: current)
            }
            #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
            if let nativeAdmission {
                return try await nativeAdmission.borrowRich(service: service, journal: journal, operation)
            }
            #endif
            return try await Self.withFeatureStore(.rich, adapter: adapter, service: service,
                reference: reference, journal: journal, selectedOwner: selectedOwner, operation)
        }
        try requireCurrent()
        return result
    }

    private nonisolated static func joinRich(
        read: AnyStructuralRichReadObservation, pending: AnyStructuralRichRetainedInput?,
        complete: AnyStructuralCompleteWindowCapabilities, rich: AnyStructuralRichCapabilities,
        before: UnifiedDocumentEditorModeObservation, after: UnifiedDocumentEditorModeObservation,
        reference: UnifiedDocumentReference, generation: UUID, startedAt: String,
        networkID: String, requiresSameBefore: Bool,
        selectedWriterPolicy: AnyManagedStructuralWriterPolicy? = nil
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
            richRead: read, richCapabilities: rich, richPending: pending,
            selectedWriterPolicy: selectedWriterPolicy)
    }

    private func readAssets() async throws -> ManagedAnyCompleteReadObservation {
        try requireCurrent()
        guard let epoch = assetEpochCID else { throw AnyManagedCompleteEditorFailure.unavailable }
        let reference = reference, generation = generation, startedAt = startedAt, policy = assetPolicy
        let result: ManagedAnyCompleteReadObservation = try await workspace.performEditorOperation { service, journal in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            let complete = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            // This is the mutation-independent SDK entry, not Store.connect.
            let read = try await adapter.readNativeStructuralAssetReferences(reference, epochCID: epoch)
            var append: AnyStructuralManagedAssetAppendCapabilities?
            var references: AnyStructuralManagedAssetReferenceCapabilities?
            var pending: AnyStructuralManagedAssetRetainedInput?
            var inspected = false
            if policy == .originalNativeCapabilities {
                append = try await adapter.nativeStructuralAssetAppendCapabilities(reference)
                references = try await adapter.nativeStructuralAssetReferenceCapabilities(reference)
                if append?.mutationQualified == true || references?.mutationQualified == true {
                    pending = try await adapter.withNativeStructuralAssets(reference, journal: journal) { store in
                        guard let id = try await store.retainedPendingOperation() else { return nil }
                        if let retained = try? await store.retainedAssetInput(operationID: id) { return retained }
                        // A different journal kind remains a refusal, never a
                        // fabricated asset pending row or a journal reset.
                        return try await store.retainedAssetReferenceInput(operationID: id)
                    }
                    inspected = true
                }
            }
            let after = try await adapter.editorMode(reference)
            return try Self.joinAssets(read: read, pending: pending, complete: complete,
                append: append, references: references, inspected: inspected,
                before: before, after: after, reference: reference, generation: generation,
                startedAt: startedAt, networkID: service.networkID, requiresSameBefore: true)
        }
        try requireCurrent(); return result
    }

    private nonisolated static func joinAssets(
        read: AnyStructuralManagedAssetReferenceRead, pending: AnyStructuralManagedAssetRetainedInput?,
        complete: AnyStructuralCompleteWindowCapabilities,
        append: AnyStructuralManagedAssetAppendCapabilities?, references: AnyStructuralManagedAssetReferenceCapabilities?,
        inspected: Bool, before: UnifiedDocumentEditorModeObservation, after: UnifiedDocumentEditorModeObservation,
        reference: UnifiedDocumentReference, generation: UUID, startedAt: String,
        networkID: String, requiresSameBefore: Bool,
        selectedWriterPolicy: AnyManagedStructuralWriterPolicy? = nil
    ) throws -> ManagedAnyCompleteReadObservation {
        let original = try join(read: read.window, pending: nil, capabilities: complete,
            before: before, after: after, reference: reference, generation: generation,
            startedAt: startedAt, networkID: networkID, requiresSameBefore: requiresSameBefore)
        if let pending {
            guard pending.capture["ObjectID"]?.string.map({ ManagedAnyCompleteEvidence.exact($0, reference.nativeObjectID) }) == true else {
                throw UnifiedDocumentFailure.wrongOwner
            }
            try ManagedAnyCompleteAssetEvidence.requireRetained(pending, request: pending.capture)
        }
        return .init(reference: reference, ownerGeneration: generation, engineStartedAt: startedAt,
            networkID: original.networkID, capabilities: complete, read: read.window, pending: nil,
            assetRead: read, assetAppendCapabilities: append, assetReferenceCapabilities: references,
            assetPending: pending, assetJournalInspected: inspected, selectedWriterPolicy: selectedWriterPolicy)
    }

    func readAssetContent(_ record: AnyStructuralManagedAssetRecord) async throws -> Data {
        try requireCurrent()
        guard mode.includesAssets else { throw AnyManagedCompleteEditorFailure.unavailable }
        let reference = reference
        try ManagedAnyCompleteAssetEvidence.requireScope(record, reference: reference)
        let result: Data = try await workspace.performEditorOperation { service, _ in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            return try await adapter.readAsset(record.asset, in: reference)
        }
        try requireCurrent()
        guard Int64(result.count) == record.asset.size, AnyContentDigest.sha256(result) == record.asset.sha256 else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        return result
    }

    func saveAsset(_ capture: ManagedAnyCompleteAssetCapture) async throws -> ManagedAnyCompleteAssetWriteObservation {
        try await assetObservation(request: capture.request, capture: capture, recovery: nil)
    }

    func recoverAsset(request: AnyJSON, action: AnyManagedOriginalAssetRecovery) async throws
        -> ManagedAnyCompleteAssetWriteObservation {
        try await assetObservation(request: request, capture: nil, recovery: action)
    }

    private func assetObservation(request: AnyJSON, capture: ManagedAnyCompleteAssetCapture?,
                                  recovery: AnyManagedOriginalAssetRecovery?) async throws
        -> ManagedAnyCompleteAssetWriteObservation {
        try requireCurrent()
        guard mode.includesAssets, assetPolicy == .originalNativeCapabilities,
              let operationID = request["OperationID"]?.string,
              let contract = request["Contract"]?.string,
              [AnyStructuralManagedAssetContract.append, AnyStructuralManagedAssetContract.reference].contains(contract) else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        let reference = reference, generation = generation, startedAt = startedAt
        let combined = mode == .richAssets, selectedPolicy = selectedWriterPolicy
        if let capture {
            guard capture.base.reference == reference, capture.base.ownerGeneration == generation,
                  capture.base.selectedWriterPolicy == selectedPolicy,
                  ManagedAnyCompleteEvidence.exact(capture.base.engineStartedAt, startedAt),
                  capture.base.assetRead != nil else { throw UnifiedDocumentFailure.wrongOwner }
        }
        let result: ManagedAnyCompleteAssetWriteObservation = try await performFeatureOperation { service, journal, selectedOwner in
            let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else { throw UnifiedDocumentFailure.wrongOwner }
            let before = try await adapter.editorMode(reference)
            try Self.requireMode(before, reference: reference, generation: generation, startedAt: startedAt)
            if let capture {
                guard ManagedAnyCompleteEvidence.exact(service.networkID, capture.base.networkID),
                      try ManagedAnyCompleteEvidence.frontier(before.nativeFrontier) ==
                          ManagedAnyCompleteEvidence.frontier(capture.base.read.editor.frontier) else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
            let complete = try await service.structuralCompleteWindowCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() })
            let append = try await adapter.nativeStructuralAssetAppendCapabilities(reference)
            let references = try await adapter.nativeStructuralAssetReferenceCapabilities(reference)
            let rich = combined ? try await service.structuralRichCapabilities(
                objectID: reference.nativeObjectID, authorize: { try await service.validate() }) : nil
            if let selectedPolicy {
                try ManagedAnyCompleteSelectedWriterEvidence.requireFamily(
                    contract == AnyStructuralManagedAssetContract.append ? .assetAppend : .assetReference,
                    complete: complete, rich: rich, append: append, references: references, selected: selectedPolicy)
            }
            let value: ManagedAnyCompleteAssetWriteObservation = try await Self.withFeatureStore(.assets,
                adapter: adapter, service: service, reference: reference, journal: journal,
                selectedOwner: selectedOwner) { store in
                if contract == AnyStructuralManagedAssetContract.append {
                    let observed: AnyStructuralManagedAssetAppendObservation
                    if let capture, case .append(let input, let source) = capture.input {
                        let prepared = try await store.prepareAssetAppend(capture: input, source: source)
                        if prepared.state == "prepared", !prepared.nativeRecordObserved, prepared.nativeFailure == nil {
                            observed = try await store.commitAssetAppend(operationID: operationID)
                        } else { observed = prepared }
                    } else {
                        let retained = try await store.retainedAssetInput(operationID: operationID)
                        try ManagedAnyCompleteAssetEvidence.requireRetained(retained, request: request)
                        switch recovery {
                        case .status: observed = try await store.assetAppendStatus(operationID: operationID)
                        case .resumePreparation: observed = try await store.resumeAssetPrepare(operationID: operationID)
                        case .commit: observed = try await store.commitAssetAppend(operationID: operationID)
                        case nil: throw AnyManagedCompleteEditorFailure.unresolvedInput
                        }
                    }
                    let retained = try await store.retainedAssetInput(operationID: operationID)
                    try ManagedAnyCompleteAssetEvidence.requireRetained(retained, request: request)
                    try await Self.requireSelectedCapabilitiesUnchanged(service: service, adapter: adapter,
                        reference: reference, complete: complete, rich: rich, append: append,
                        references: references, selected: selectedPolicy)
                    return .append(observed, retained)
                }
                let observed: AnyStructuralManagedAssetReferenceObservation
                if let capture, case .reference(let input) = capture.input {
                    let prepared = try await store.prepareAssetReference(input)
                    if prepared.phase == .prepared { observed = try await store.commitAssetReference(operationID: operationID) }
                    else { observed = prepared }
                } else {
                    let retained = try await store.retainedAssetReferenceInput(operationID: operationID)
                    try ManagedAnyCompleteAssetEvidence.requireRetained(retained, request: request)
                    switch recovery {
                    case .status: observed = try await store.assetReferenceStatus(operationID: operationID)
                    case .resumePreparation: observed = try await store.resumeAssetReferencePrepare(operationID: operationID)
                    case .commit: observed = try await store.commitAssetReference(operationID: operationID)
                    case nil: throw AnyManagedCompleteEditorFailure.unresolvedInput
                    }
                }
                let retained = try await store.retainedAssetReferenceInput(operationID: operationID)
                try ManagedAnyCompleteAssetEvidence.requireRetained(retained, request: request)
                let current: ManagedAnyCompleteReadObservation?
                if let nativeCurrent = observed.current {
                    let read = try await store.readAssetReferences(epochCID: nativeCurrent.editor.epochCID)
                    try read.requireSameWindow(nativeCurrent)
                    let richRead = combined ? try await store.readRich(epochCID: nativeCurrent.editor.epochCID) : nil
                    try richRead?.requireSameWindow(nativeCurrent)
                    let after = try await adapter.editorMode(reference)
                    let joined = try Self.joinAssets(read: read, pending: retained, complete: complete,
                        append: append, references: references, inspected: true, before: before, after: after,
                        reference: reference, generation: generation, startedAt: startedAt,
                        networkID: service.networkID, requiresSameBefore: false, selectedWriterPolicy: selectedPolicy)
                    if let richRead, let rich {
                        let richObservation = try Self.joinRich(read: richRead, pending: nil,
                            complete: complete, rich: rich, before: before, after: after,
                            reference: reference, generation: generation, startedAt: startedAt,
                            networkID: service.networkID, requiresSameBefore: false, selectedWriterPolicy: selectedPolicy)
                        current = try Self.joinRichAssets(richObservation, assets: joined)
                    } else { current = joined }
                } else { current = nil }
                try await Self.requireSelectedCapabilitiesUnchanged(service: service, adapter: adapter,
                    reference: reference, complete: complete, rich: rich, append: append,
                    references: references, selected: selectedPolicy)
                return .reference(observed, retained, current)
            }
            let after = try await adapter.editorMode(reference)
            try Self.requireMode(after, reference: reference, generation: generation, startedAt: startedAt)
            return value
        }
        try requireCurrent(); return result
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
