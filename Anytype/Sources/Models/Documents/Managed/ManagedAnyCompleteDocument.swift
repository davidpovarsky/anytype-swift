#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Combine
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import Services
import SwiftProtobuf
import UnifiedDocumentsSDK

/// Local cleanup ownership only. An attempt is never a native operation ID,
/// document identity, writer lease or acknowledgment. The original write owner
/// and Store still decide whether an operation may run and whether it saved.
struct ManagedAnyCompleteOperationAdmission {
    enum Kind: Equatable, Sendable { case dispatch, reconciliation }

    struct Attempt: Equatable, Sendable {
        let kind: Kind
        private let identity = UUID()
        init(_ kind: Kind) { self.kind = kind }
    }

    private struct Held {
        let attempt: Attempt
        let sequence: UInt64
    }
    private var held: Held?

    var isDispatching: Bool { held?.attempt.kind == .dispatch }
    var isReconciling: Bool { held?.attempt.kind == .reconciliation }

    mutating func admit(_ attempt: Attempt, sequence: UInt64) throws {
        guard held == nil else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        held = .init(attempt: attempt, sequence: sequence)
    }

    func owns(_ attempt: Attempt) -> Bool { held?.attempt == attempt }

    func sequence(for attempt: Attempt) throws -> UInt64 {
        guard let held, held.attempt == attempt else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        return held.sequence
    }

    mutating func finish(_ attempt: Attempt) -> Bool {
        guard owns(attempt) else { return false }
        held = nil
        return true
    }
}

/// A BaseDocument adapter for the original EditorPage. The full native complete
/// read remains authoritative; this object owns no persistent document or engine.
final class ManagedAnyCompleteDocument: BaseDocumentProtocol,
    EditorDocumentWriteLifetimeProviding, EditorTextRowReadOnlyProviding, @unchecked Sendable {
    let reference: UnifiedDocumentReference
    let objectId: String
    let spaceId: String
    let mode: DocumentMode = .handling
    let infoContainer: any InfoContainerProtocol = InfoContainer()
    let detailsStorage = ObjectDetailsStorage()
    let editorWriteLifetime = EditorDocumentWriteLifetime()

    private struct State {
        var opened = false
        var retired = false
        var refreshRequired = false
        var resolutionRequired = false
        var observation: ManagedAnyCompleteReadObservation?
        var children: [BlockInformation] = []
        var modelIDs: Set<String> = []
        var editableIDs: Set<String> = []
        var drafts: [String: ManagedAnyCompleteCapture] = [:]
        var richDraft: ManagedAnyCompleteRichCapture?
        var assetDraft: ManagedAnyCompleteAssetCapture?
        var lastAssetAppend: AnyStructuralManagedAssetAppendObservation?
        var lastAssetReference: AnyStructuralManagedAssetReferenceObservation?
        var lastRichObservation: AnyStructuralRichOperationObservation?
        var revision: UInt64 = 0
        var pending: ManagedAnyCompletePending?
        var operation = ManagedAnyCompleteOperationAdmission()
        var invalidationFrontier: [String]?
        var lastNativeObservation: AnyStructuralCompleteOperationObservation?
        var checkpointPause: UUID?
        var checkpointVersion: UInt64 = 0
    }

    /// Local delivery fencing only. These values contain no native authority,
    /// receipt constructor or alternate document/owner. The same production
    /// fence is exercised directly by the synchronous-publication unit tests.
    struct SavedDeliveryState {
        let opened: Bool
        let retired: Bool
        let operation: ManagedAnyCompleteOperationAdmission
        let invalidationSequence: UInt64
        let pendingOperationID: String?
    }

    @MainActor
    struct SavedDeliveryFence {
        private let token: EditorDocumentWriteLifetime.Token
        private let attempt: ManagedAnyCompleteOperationAdmission.Attempt
        private let sequence: UInt64
        private let invalidationSequence: UInt64
        private let operationID: String

        init(lifetime: EditorDocumentWriteLifetime, state: SavedDeliveryState,
             attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws {
            try Task.checkCancellation()
            guard state.opened, !state.retired, let token = lifetime.token(),
                  let operationID = state.pendingOperationID else {
                throw AnyManagedCompleteEditorFailure.retired
            }
            self.token = token; self.attempt = attempt
            sequence = try state.operation.sequence(for: attempt)
            invalidationSequence = state.invalidationSequence
            self.operationID = operationID
        }

        func requireCurrent(lifetime: EditorDocumentWriteLifetime,
                            state: SavedDeliveryState, retainedPending: Bool = true) throws {
            try Task.checkCancellation()
            guard lifetime.isCurrent(token), state.opened, !state.retired else {
                throw AnyManagedCompleteEditorFailure.retired
            }
            guard try state.operation.sequence(for: attempt) == sequence,
                  state.invalidationSequence == invalidationSequence,
                  retainedPending
                    ? state.pendingOperationID.map({ ManagedAnyCompleteEvidence.exact($0, operationID) }) == true
                    : state.pendingOperationID == nil else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
        }

        func publishThenComplete<Value>(lifetime: EditorDocumentWriteLifetime,
            publish: () throws -> Void, current: () -> SavedDeliveryState,
            complete: () throws -> Value) throws -> Value {
            try publish()
            // Combine/InfoContainer publication can synchronously revoke the
            // owner or replace local attempt/invalidation state. Keep pending
            // input and its retained native ACK until this exact recheck passes.
            try requireCurrent(lifetime: lifetime, state: current())
            return try complete()
        }
    }

    @MainActor
    private func savedDeliveryState() -> SavedDeliveryState {
        withState { .init(opened: $0.opened, retired: $0.retired,
            operation: $0.operation, invalidationSequence: invalidationSequence,
            pendingOperationID: $0.pending?.operationID) }
    }

    private let stateLock = NSLock()
    private var state = State()
    private let provider: ManagedAnyCompleteOperationProvider
    let isRichMode: Bool
    let isAssetMode: Bool
    let assetPolicy: AnyManagedOriginalAssetPolicy
    let selectedWriterPolicy: AnyManagedStructuralWriterPolicy?
    #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
    private let completeNativeAdmission: ManagedAnyCompleteNativeAdmission?
    #endif
    private let displayTitle: String
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    @MainActor private let onSaved: (AnyManagedCompleteEditorSaved) -> Void
    @MainActor private let onAssetEvent: (AnyManagedOriginalAssetEvent) -> Void
    @MainActor private var onVerifiedKeyboardFocus: (@MainActor (String, NSRange) throws -> Void)?
    @MainActor private var invalidationSequence: UInt64 = 0
    private struct AdmittedRead {
        let id: UUID
        let sequence: UInt64
        let task: Task<Void, any Error>
    }
    @MainActor private var readTask: AdmittedRead?
    @MainActor private var textTasks: [UUID: Task<Void, any Error>] = [:]
    #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
    // Observation-only references to the original mounted owners. These do not
    // construct controls, dispatch commands or grant native write authority.
    @MainActor private weak var mountedRichMarkup: MarkupAccessoryViewModel?
    @MainActor private weak var mountedRichSelection: SelectionOptionsViewModel?

    @MainActor func observeMountedRichMarkup(_ model: MarkupAccessoryViewModel?) {
        guard isRichMode, isOpened else { return }
        mountedRichMarkup = model
    }
    @MainActor func observeMountedRichSelection(_ model: SelectionOptionsViewModel?) {
        guard isRichMode, isOpened else { return }
        mountedRichSelection = model
    }
    @MainActor func mountedRichControls() throws
        -> (markup: MarkupAccessoryViewModel, selection: SelectionOptionsViewModel) {
        guard isRichMode, isOpened, let markup = mountedRichMarkup,
              let selection = mountedRichSelection else {
            throw AnyManagedCompleteEditorFailure.retired
        }
        return (markup, selection)
    }
    #endif

    @MainActor
    init(reference: UnifiedDocumentReference, provider: ManagedAnyCompleteOperationProvider,
         displayTitle: String, onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
         onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void = { _ in }) throws {
        guard provider.reference == reference else { throw AnyManagedCompleteEditorFailure.wrongDocument }
        guard displayTitle.utf8.count <= 16_384 else { throw AnyManagedCompleteEditorFailure.inputLimit }
        self.reference = reference; self.provider = provider; self.displayTitle = displayTitle
        isRichMode = provider.mode.includesRich
        isAssetMode = provider.mode.includesAssets; assetPolicy = provider.assetPolicy
        selectedWriterPolicy = provider.selectedWriterPolicy
        self.onAssetEvent = onAssetEvent
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        completeNativeAdmission = provider.completeNativeAdmission
        #endif
        objectId = reference.nativeObjectID; spaceId = reference.scope.spaceID; self.onSaved = onSaved
    }

    var children: [BlockInformation] { withState { $0.children } }
    var isOpened: Bool { withState { $0.opened && !$0.retired } }
    var isLocked: Bool {
        withState { $0.retired || (!$0.operation.isDispatching && !$0.operation.isReconciling &&
            ($0.pending != nil || $0.resolutionRequired || $0.refreshRequired)) }
    }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var parsedProperties: ParsedProperties { .empty }
    var syncStatus: SpaceSyncStatus? { nil }
    var isEmpty: Bool { withState { $0.observation?.read.editor.blocks.isEmpty ?? true } }
    var editableBlockIDs: Set<String> { withState { $0.editableIDs } }
    var pendingOperationID: String? { withState { $0.pending?.operationID } }
    var hasDrafts: Bool { withState { !$0.drafts.isEmpty || $0.richDraft != nil || $0.assetDraft != nil } }
    var hasRefreshFailure: Bool { withState { $0.refreshRequired } }
    var boundNetworkID: String? { withState { $0.observation?.networkID } }

    @MainActor
    func assetReadObservation() throws -> ManagedAnyCompleteReadObservation {
        try Task.checkCancellation()
        return try withState { value in
            guard isAssetMode, value.opened, !value.retired, !value.refreshRequired,
                  let observed = value.observation, observed.assetRead != nil else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
            return observed
        }
    }

    @MainActor
    func assetSelectionBase(append: Bool) throws -> ManagedAnyCompleteReadObservation {
        try requireCaptureAvailable()
        guard isAssetMode, assetPolicy == .originalNativeCapabilities, readTask == nil else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        return try withState { value in
            guard value.opened, !value.retired, !value.refreshRequired, !value.resolutionRequired,
                  value.pending == nil, value.assetDraft == nil, value.richDraft == nil, value.drafts.isEmpty,
                  !value.operation.isDispatching, !value.operation.isReconciling,
                  let observed = value.observation, observed.assetRead != nil,
                  observed.assetJournalInspected else {
                throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
            }
            let ready: Bool
            if let selectedWriterPolicy {
                ready = (try? ManagedAnyCompleteSelectedWriterEvidence.requireWriter(observed,
                    family: append ? .assetAppend : .assetReference, selected: selectedWriterPolicy)) != nil
            } else {
                ready = append ? observed.assetAppendCapabilities?.mutationQualified == true
                               : observed.assetReferenceCapabilities?.mutationQualified == true
            }
            guard ready else { throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution }
            return observed
        }
    }

    @MainActor
    func captureAssetAppend(source: AnyManagedAssetSource, name: String, mime: String, consent: Bool,
                            base: ManagedAnyCompleteReadObservation) throws -> ManagedAnyCompleteAssetCapture {
        let current = try assetSelectionBase(append: true)
        guard let original = base.assetRead else { throw AnyManagedCompleteEditorFailure.staleCapture }
        try original.requireSameWindow(current.read)
        let input = try AnyStructuralManagedAssetAppendCapture(read: base.read, objectID: objectId,
            source: source, name: name, mime: mime, consent: consent)
        return try captureAsset(.append(input, source), base: base)
    }

    @MainActor
    func captureAssetReference(_ operation: AnyStructuralManagedAssetReferenceOperation) throws
        -> ManagedAnyCompleteAssetCapture {
        let base = try assetSelectionBase(append: false)
        let input = try AnyStructuralManagedAssetReferenceCapture(read: base.read,
            objectID: objectId, operation: operation)
        if operation.kind != .insert {
            let key = operation.kind == .move ? "Move" : "Remove"
            guard let id = operation.original[key]?["BlockID"]?.string,
                  base.assetRead?.reference(for: id)?.supported == true else {
                throw AnyManagedCompleteEditorFailure.unsupportedAction("managedAssetSingleLeaf")
            }
        }
        return try captureAsset(.reference(input), base: base)
    }

    @MainActor
    private func captureAsset(_ input: ManagedAnyCompleteAssetCapture.Input,
                              base: ManagedAnyCompleteReadObservation) throws -> ManagedAnyCompleteAssetCapture {
        try requireCaptureAvailable()
        return try withState(changing: true) { value in
            guard value.opened, !value.retired, !value.refreshRequired, !value.resolutionRequired,
                  value.pending == nil, value.assetDraft == nil, value.richDraft == nil, value.drafts.isEmpty,
                  !value.operation.isDispatching, !value.operation.isReconciling,
                  value.revision < UInt64(Int64.max) - 1,
                  let current = value.observation, let read = base.assetRead,
                  base.reference == reference, base.ownerGeneration == current.ownerGeneration,
                  ManagedAnyCompleteEvidence.exact(base.engineStartedAt, current.engineStartedAt) else {
                throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
            }
            try read.requireSameWindow(current.read)
            try ManagedAnyCompleteSelectedWriterEvidence.requireRead(base, selected: selectedWriterPolicy)
            try ManagedAnyCompleteSelectedWriterEvidence.requireRead(current, selected: selectedWriterPolicy)
            if let selectedWriterPolicy {
                let family: AnyManagedStructuralWriterContract
                switch input { case .append: family = .assetAppend; case .reference: family = .assetReference }
                try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(base, family: family, selected: selectedWriterPolicy)
                try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(current, family: family, selected: selectedWriterPolicy)
            }
            value.revision += 1
            let capture = ManagedAnyCompleteAssetCapture(base: base, revision: value.revision, input: input)
            value.assetDraft = capture
            return capture
        }
    }

    @MainActor
    func dispatchAsset(_ capture: ManagedAnyCompleteAssetCapture,
                       attempt: ManagedAnyCompleteOperationAdmission.Attempt) async throws
        -> ManagedAnyCompleteAssetWriteObservation {
        guard isAssetMode, attempt.kind == .dispatch, readTask == nil else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        let admission = try admit(); defer { admission.cancel() }
        try Task.checkCancellation()
        try withState(changing: true) { value in
            guard value.opened, !value.retired, !value.refreshRequired, !value.resolutionRequired,
                  value.pending == nil, value.assetDraft?.revision == capture.revision,
                  value.richDraft == nil, value.drafts.isEmpty,
                  let current = value.observation, let read = capture.base.assetRead else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            try read.requireSameWindow(current.read)
            try value.operation.admit(attempt, sequence: invalidationSequence)
            value.pending = .init(request: capture.request, capture: nil, assetCapture: capture)
            value.assetDraft = nil
        }
        do {
            let observed = try await provider.saveAsset(capture)
            try retainAsset(observed, attempt: attempt)
            return observed
        } catch {
            withState(changing: true) { if $0.operation.owns(attempt) { $0.resolutionRequired = true } }
            throw error
        }
    }

    @MainActor
    private func retainAsset(_ observed: ManagedAnyCompleteAssetWriteObservation,
                             attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws {
        try withState(changing: true) { value in
            _ = try value.operation.sequence(for: attempt)
            guard var pending = value.pending else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
            try ManagedAnyCompleteAssetEvidence.requireRetained(observed.retained, request: pending.request)
            pending.assetRetained = observed.retained
            switch observed {
            case .append(let native, _): pending.assetAppend = native; value.lastAssetAppend = native
            case .reference(let native, _, _): pending.assetReference = native; value.lastAssetReference = native
            }
            value.pending = pending
        }
    }

    /// Runs only after the original owner's awaited postflight. Appended bytes
    /// remain unreferenced until a separate user action captures a fresh anchor.
    @MainActor
    func acceptAsset(_ observed: ManagedAnyCompleteAssetWriteObservation,
                     attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws -> Bool {
        try Task.checkCancellation()
        let deliveryFence = try SavedDeliveryFence(lifetime: editorWriteLifetime,
            state: savedDeliveryState(), attempt: attempt)
        let pending = try withState { value -> ManagedAnyCompletePending in
            guard value.opened, !value.retired, let pending = value.pending else {
                throw AnyManagedCompleteEditorFailure.retired
            }
            _ = try value.operation.sequence(for: attempt)
            return pending
        }
        switch observed {
        case .append(let native, let retained):
            let stored = try ManagedAnyCompleteAssetEvidence.storedAppend(native, retained: retained,
                request: pending.request, reference: reference)
            if stored != nil {
                withState(changing: true) { $0.pending = nil; $0.resolutionRequired = false; $0.refreshRequired = true }
            } else { withState(changing: true) { $0.resolutionRequired = true } }
            onAssetEvent(.init(reference: reference, operationID: retained.operationID,
                append: native, referenceOperation: nil, storedUnreferenced: stored))
            if (try? deliveryFence.requireCurrent(lifetime: editorWriteLifetime,
                state: savedDeliveryState(), retainedPending: stored == nil)) != nil {
                updates.send([.permissions])
            }
            return stored != nil // Explicitly no onSaved, no placeholder row.
        case .reference(let native, let retained, let current):
            guard native.phase == .verifiedProvisional, native.nativeFailure == nil,
                  native.currentReadError == nil else {
                withState(changing: true) { $0.resolutionRequired = true }
                onAssetEvent(.init(reference: reference, operationID: retained.operationID,
                    append: nil, referenceOperation: native, storedUnreferenced: nil))
                return false
            }
            guard let capture = pending.assetCapture, let current else {
                // Reopened history is status DATA, not a lost UI draft/ACK.
                throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
            }
            try withState { value in
                if try value.operation.sequence(for: attempt) != invalidationSequence {
                    guard let invalidated = value.invalidationFrontier,
                          try ManagedAnyCompleteEvidence.frontier(invalidated) ==
                              ManagedAnyCompleteEvidence.frontier(current.read.editor.frontier) else {
                        throw AnyManagedCompleteEditorFailure.staleCapture
                    }
                }
            }
            let verified = try ManagedAnyCompleteAssetEvidence.requireSaved(native, retained: retained,
                current: current, capture: capture, reference: reference, selectedWriterPolicy: selectedWriterPolicy)
            return try deliveryFence.publishThenComplete(lifetime: editorWriteLifetime,
                publish: { try install(current, resolving: retained.operationID, publish: true) },
                current: savedDeliveryState) {
                    withState(changing: true) { $0.pending = nil; $0.resolutionRequired = false }
                    onSaved(.init(reference: reference, operationID: retained.operationID,
                        historicalChangeID: verified.0, nativeReceipt: verified.1,
                        currentRead: verified.2, hasUndispatchedInput: false))
                    if (try? deliveryFence.requireCurrent(lifetime: editorWriteLifetime,
                        state: savedDeliveryState(), retainedPending: false)) != nil {
                        onAssetEvent(.init(reference: reference, operationID: retained.operationID,
                            append: nil, referenceOperation: native, storedUnreferenced: nil))
                    }
                    return true
                }
        }
    }

    @MainActor
    func beginAssetRecovery(operationID: String, attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws {
        guard isAssetMode, assetPolicy == .originalNativeCapabilities, attempt.kind == .reconciliation,
              readTask == nil else { throw AnyManagedCompleteEditorFailure.unavailable }
        try withState(changing: true) { value in
            guard value.opened, !value.retired, let pending = value.pending,
                  pending.operationID == operationID,
                  [AnyStructuralManagedAssetContract.append, AnyStructuralManagedAssetContract.reference]
                    .contains(pending.request["Contract"]?.string ?? ""),
                  value.assetDraft == nil, value.richDraft == nil, value.drafts.isEmpty else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            try value.operation.admit(attempt, sequence: invalidationSequence)
        }
    }

    @MainActor
    func recoverAsset(operationID: String, action: AnyManagedOriginalAssetRecovery,
                      attempt: ManagedAnyCompleteOperationAdmission.Attempt) async throws
        -> ManagedAnyCompleteAssetWriteObservation {
        guard isAssetMode, assetPolicy == .originalNativeCapabilities, attempt.kind == .reconciliation else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        let admission = try admit(); defer { admission.cancel() }
        let request = try withState { value -> AnyJSON in
            guard let pending = value.pending, pending.operationID == operationID,
                  value.assetDraft == nil, value.richDraft == nil, value.drafts.isEmpty else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            _ = try value.operation.sequence(for: attempt)
            return pending.request
        }
        let observed = try await provider.recoverAsset(request: request, action: action)
        try retainAsset(observed, attempt: attempt)
        return observed
    }

    private func requireWriter(_ capabilities: AnyStructuralCompleteWindowCapabilities) throws {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        if let completeNativeAdmission {
            try completeNativeAdmission.requireCapabilities(capabilities, reference: reference)
            return
        }
        #endif
        try ManagedAnyCompleteEvidence.requireWriter(capabilities)
    }

    private func requireObservationWriter(_ observed: ManagedAnyCompleteReadObservation) throws {
        // Aggregate original view permissions only. Captures below still check
        // their own feature; one capability never authorizes the other grammar.
        if isRichMode {
            if isAssetMode, (try? requireRichObservationWriter(observed)) == nil {
                return try requireAssetObservationWriter(observed)
            }
            return try requireRichObservationWriter(observed)
        }
        if isAssetMode { return try requireAssetObservationWriter(observed) }
        try requireWriter(observed.capabilities)
    }

    private func requireAssetObservationWriter(_ observed: ManagedAnyCompleteReadObservation) throws {
        if let selectedWriterPolicy {
            guard assetPolicy == .originalNativeCapabilities else { throw AnyStructuralEditorError.unqualifiedRuntime }
            if (try? ManagedAnyCompleteSelectedWriterEvidence.requireWriter(observed,
                family: .assetAppend, selected: selectedWriterPolicy)) != nil { return }
            return try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(observed,
                family: .assetReference, selected: selectedWriterPolicy)
        }
        guard assetPolicy == .originalNativeCapabilities, observed.assetRead != nil,
              observed.assetAppendCapabilities?.mutationQualified == true ||
                observed.assetReferenceCapabilities?.mutationQualified == true else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }

    private func requireRichObservationWriter(_ observed: ManagedAnyCompleteReadObservation) throws {
        if let selectedWriterPolicy {
            return try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(observed,
                family: .rich, selected: selectedWriterPolicy)
        }
        guard let rich = observed.richCapabilities, observed.richRead != nil else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
        if let completeNativeAdmission {
            try completeNativeAdmission.requireRichCapabilities(rich, complete: observed.capabilities,
                                                               reference: reference)
            return
        }
        #endif
        try ManagedAnyCompleteRichEvidence.requireWriter(rich)
    }

    @MainActor
    func permitsRichCommand(_ command: EditorCapturedRichCommand, blockIDs: [String]) -> Bool {
        guard isRichMode, blockIDs.count == 1, let id = blockIDs.first,
              !isTextRowReadOnly(id), !hasDrafts, readTask == nil,
              let current = withState({ $0.observation }), let rich = current.richRead,
              let block = current.read.editor.block(id) else { return false }
        if case .format(let markup) = command { return (try? ManagedAnyCompleteRichInput.trait(markup)) != nil }
        return (try? ManagedAnyCompleteRichInput.operation(command, block: block,
            base: rich, reference: reference, visible: nil)) != nil
    }

    @MainActor
    func captureRichBody(_ input: EditorCapturedTextInput) throws -> ManagedAnyCompleteRichCapture {
        try ManagedAnyCompleteRichInput.requireVisible(input)
        return try captureRich(blockID: input.blockID, visible: input, command: nil)
    }

    @MainActor
    func captureRichCommand(_ command: EditorCapturedRichCommand, blockIDs: [String],
                            visibleInput: EditorCapturedTextInput?) throws -> ManagedAnyCompleteRichCapture {
        guard blockIDs.count == 1, let blockID = blockIDs.first else {
            throw AnyManagedCompleteEditorFailure.unsupportedAction("richSingleBlockOnly")
        }
        if let visibleInput {
            try ManagedAnyCompleteRichInput.requireVisible(visibleInput)
            guard !visibleInput.isComposing else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        }
        return try captureRich(blockID: blockID, visible: visibleInput, command: command)
    }

    @MainActor
    private func captureRich(blockID: String, visible: EditorCapturedTextInput?,
                             command: EditorCapturedRichCommand?) throws -> ManagedAnyCompleteRichCapture {
        try requireCaptureAvailable()
        guard isRichMode, readTask == nil else { throw AnyManagedCompleteEditorFailure.unavailable }
        if let visible {
            guard ManagedAnyCompleteEvidence.exact(visible.contextID, objectId),
                  ManagedAnyCompleteEvidence.exact(visible.blockID, blockID) else {
                throw AnyManagedCompleteEditorFailure.wrongDocument
            }
        }
        let isBodyInput = command.map { _ in false } ?? true
        return try withState(changing: true) { value in
            guard value.opened, !value.retired, !value.refreshRequired, !value.resolutionRequired,
                  value.pending == nil, !value.operation.isDispatching, !value.operation.isReconciling,
                  value.drafts.isEmpty, value.assetDraft == nil, value.editableIDs.contains(blockID),
                  let current = value.observation, current.richRead != nil,
                  value.revision < UInt64(Int64.max) - 1 else {
                throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
            }
            // A mandatory command must never supersede a queued body. Only
            // coalescing input on that same actual row may replace its draft.
            if let retained = value.richDraft {
                guard isBodyInput, retained.isBodyInput,
                      ManagedAnyCompleteEvidence.exact(retained.blockID, blockID) else {
                    throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
                }
            }
            let base = value.richDraft?.base ?? current
            guard let rich = base.richRead, let block = base.read.editor.block(blockID) else {
                throw AnyManagedCompleteEditorFailure.wrongDocument
            }
            try requireRichObservationWriter(base)
            if let selectedWriterPolicy {
                // A coalesced local draft retains its original base; that base
                // cannot override a newly observed family refusal for this row.
                try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(current,
                    family: .rich, selected: selectedWriterPolicy)
            }
            try rich.requireSameWindow(current.read)
            let operation: AnyStructuralRichOperation?
            if let command {
                if let visible {
                    let actual = try ManagedAnyInlineCodec.read(source: block.rawText, literal: block.literal,
                        spaceID: reference.scope.spaceID, objectID: objectId)
                    guard try ManagedAnyCompleteRichInput.sameVisible(actual, visible.value, reference: reference) else {
                        throw AnyManagedCompleteEditorFailure.staleCapture
                    }
                }
                operation = try ManagedAnyCompleteRichInput.operation(command, block: block,
                    base: rich, reference: reference, visible: visible)
            } else if let visible, !visible.isComposing {
                guard !(try ManagedAnyCompleteRichInput.protectedIDs(base.read)).contains(Data(block.id.utf8)) ||
                    block.type == "quote" else {
                    throw AnyManagedCompleteEditorFailure.unsupportedAction("richProtectedBody")
                }
                operation = try ManagedAnyCompleteRichInput.inlineOperation(block: block, input: visible,
                                                                           reference: reference)
            } else { operation = nil }
            let request = try operation.map { try AnyStructuralRichCaptureRequest(read: base.read,
                objectID: objectId, operation: $0) }
            // All synchronous refusal paths above precede revision/draft mutation.
            value.revision += 1
            let capture = ManagedAnyCompleteRichCapture(base: base, revision: value.revision,
                blockID: blockID, visibleInput: visible, isBodyInput: isBodyInput, request: request)
            value.richDraft = capture
            return capture
        }
    }

    @MainActor
    func dispatchRich(_ capture: ManagedAnyCompleteRichCapture,
                      attempt: ManagedAnyCompleteOperationAdmission.Attempt) async throws -> ManagedAnyCompleteRichDispatch {
        guard isRichMode, attempt.kind == .dispatch else { throw AnyManagedCompleteEditorFailure.unavailable }
        if capture.isComposing { return .deferred }
        let admission = try admit(); defer { admission.cancel() }
        try Task.checkCancellation()
        let base = try withState { value -> ManagedAnyCompleteReadObservation in
            guard !value.retired, value.opened, !value.refreshRequired, !value.resolutionRequired,
                  value.pending == nil, !value.operation.isDispatching, !value.operation.isReconciling,
                  value.drafts.isEmpty, value.assetDraft == nil, value.richDraft?.revision == capture.revision,
                  let current = value.observation else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            return current
        }
        guard readTask == nil, let capturedRead = capture.base.richRead else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        try capturedRead.requireSameWindow(base.read)
        guard let request = capture.request else { return .unchanged(capture) }
        try withState(changing: true) { value in
            guard value.pending == nil, value.assetDraft == nil, value.richDraft?.revision == capture.revision else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
            try value.operation.admit(attempt, sequence: invalidationSequence)
            value.pending = .init(request: request.request, capture: nil, richCapture: capture)
            value.richDraft = nil
        }
        do {
            let observed = try await provider.saveRich(request, base: capture.base)
            try retainRich(observed, attempt: attempt)
            return .observed(observed)
        } catch {
            withState(changing: true) { if $0.operation.owns(attempt) { $0.resolutionRequired = true } }
            throw error
        }
    }

    @MainActor
    private func retainRich(_ observed: ManagedAnyCompleteRichWriteObservation,
                            attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws {
        try withState(changing: true) { value in
            _ = try value.operation.sequence(for: attempt)
            guard var pending = value.pending else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
            try ManagedAnyCompleteRichEvidence.requireRetained(observed.retained, request: pending.request)
            pending.richRetained = observed.retained; pending.richObservation = observed.native
            value.pending = pending; value.lastRichObservation = observed.native
        }
    }

    @MainActor
    func acceptRich(_ delivery: ManagedAnyCompleteRichDispatch,
                    attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws -> Bool {
        try Task.checkCancellation()
        guard !withState({ $0.retired }) else { throw AnyManagedCompleteEditorFailure.retired }
        switch delivery {
        case .deferred: return false
        case .unchanged(let capture):
            try withState(changing: true) { value in
                guard value.pending == nil, value.assetDraft == nil, value.richDraft?.revision == capture.revision,
                      let current = value.observation, let rich = capture.base.richRead else {
                    throw AnyManagedCompleteEditorFailure.staleCapture
                }
                try rich.requireSameWindow(current.read)
                value.richDraft = nil
            }
            return true // local no-op, never onSaved
        case .observed(let observed):
            let deliveryFence = try SavedDeliveryFence(lifetime: editorWriteLifetime,
                state: savedDeliveryState(), attempt: attempt)
            let capture = try withState { value -> ManagedAnyCompleteRichCapture in
                guard !value.retired, let pending = value.pending, let capture = pending.richCapture else {
                    // Reopened historical pending input stays visible/status-only.
                    // It cannot synthesize a lost UIKit draft or saved callback.
                    throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
                }
                let sequence = try value.operation.sequence(for: attempt)
                if sequence != invalidationSequence {
                    guard let invalidated = value.invalidationFrontier, let current = observed.current,
                          try ManagedAnyCompleteEvidence.frontier(invalidated) ==
                              ManagedAnyCompleteEvidence.frontier(current.read.editor.frontier) else {
                        throw AnyManagedCompleteEditorFailure.staleCapture
                    }
                }
                return capture
            }
            let verified: (String, AnyJSON, AnyTorahQuoteRead)
            #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
            if let completeNativeAdmission {
                verified = try completeNativeAdmission.requireRichSaved(observed,
                    capture: capture, reference: reference)
            } else {
                verified = try ManagedAnyCompleteRichEvidence.requireSaved(observed,
                    capture: capture, reference: reference, selectedWriterPolicy: selectedWriterPolicy)
            }
            #else
            verified = try ManagedAnyCompleteRichEvidence.requireSaved(observed,
                capture: capture, reference: reference, selectedWriterPolicy: selectedWriterPolicy)
            #endif
            guard let current = observed.current, let request = capture.request,
                  !withState({ $0.retired || $0.richDraft != nil || $0.assetDraft != nil || !$0.drafts.isEmpty }) else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            // The current native row identities/positions are installed directly.
            // Rich native focus has no UTF16 offset; none is fabricated here.
            return try deliveryFence.publishThenComplete(lifetime: editorWriteLifetime,
                publish: { try install(current, resolving: request.operationID, publish: true) },
                current: savedDeliveryState) {
                    withState(changing: true) { $0.pending = nil; $0.resolutionRequired = false }
                    onSaved(.init(reference: reference, operationID: request.operationID,
                        historicalChangeID: verified.0, nativeReceipt: verified.1,
                        currentRead: verified.2, hasUndispatchedInput: false))
                    return true
                }
        }
    }

    @MainActor
    func reconcilePendingRich(operationID: String, attempt: ManagedAnyCompleteOperationAdmission.Attempt)
        async throws -> ManagedAnyCompleteRichWriteObservation {
        guard isRichMode, attempt.kind == .reconciliation else { throw AnyManagedCompleteEditorFailure.unavailable }
        let admission = try admit(); defer { admission.cancel() }
        let request = try withState(changing: true) { value -> AnyJSON in
            guard !value.operation.isDispatching, !value.operation.isReconciling, let pending = value.pending,
                  value.richDraft == nil, value.assetDraft == nil, value.drafts.isEmpty,
                  pending.operationID.map({ ManagedAnyCompleteEvidence.exact($0, operationID) }) == true,
                  pending.request["Contract"]?.string == AnyStructuralRichContract.contract else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            try value.operation.admit(attempt, sequence: invalidationSequence)
            return pending.request
        }
        let observed = try await provider.richStatus(request: request)
        try retainRich(observed, attempt: attempt)
        return observed
    }

    var permissions: ObjectPermissions {
        let ready = withState { value in
            value.opened && !value.retired && (isAssetMode || !value.editableIDs.isEmpty) &&
                (value.operation.isDispatching || value.operation.isReconciling ||
                    (!value.refreshRequired && !value.resolutionRequired && value.pending == nil)) &&
                value.observation.map { (try? requireObservationWriter($0)) != nil } == true
        }
        var result = ObjectPermissions()
        if ready { result.canEditBlocks = true; result.editBlocks = .edit }
        return result
    }

    @MainActor
    func isTextRowReadOnly(_ blockID: String) -> Bool {
        if isAssetMode && !isRichMode { return true }
        if isRichMode, !withState({ value in
            value.observation.map { (try? requireRichObservationWriter($0)) != nil } == true
        }) { return true }
        return !permissions.canEditBlocks || !editableBlockIDs.contains(blockID) ||
            withState { $0.pending != nil || $0.operation.isDispatching || $0.operation.isReconciling ||
                $0.assetDraft != nil ||
                $0.richDraft.map { !$0.isBodyInput } == true ||
                $0.drafts.values.contains { $0.action != .edit } }
    }

    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? [.general] : []))
            .filter { !$0.isEmpty }.eraseToAnyPublisher()
    }
    func subscibeFor(update requested: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? requested : []))
            .map { change in change.contains(.general) ? requested : requested.filter { change.contains($0) } }
            .filter { !$0.isEmpty }.eraseToAnyPublisher()
    }

    @MainActor func open() async throws { if !isOpened { try await refreshFromNative() } }
    @MainActor func update() async throws { try await refreshFromNative() }

    @MainActor
    func capture(_ input: EditorCapturedTextInput,
                 action: AnyStructuralKeyboardAction = .edit) throws -> ManagedAnyCompleteCapture {
        try requireCaptureAvailable()
        guard !isRichMode, !isAssetMode else { throw AnyManagedCompleteEditorFailure.unsupportedAction("separateCapturedGrammar") }
        guard ManagedAnyCompleteEvidence.exact(input.contextID, objectId) else {
            throw AnyManagedCompleteEditorFailure.wrongDocument
        }
        // Retention is bounded before accepting even an unsupported visible draft.
        guard input.value.text.utf8.count <= 65_536, input.value.marks.marks.count <= 4096,
              try input.value.marks.serializedData().count <= 1 << 20 else {
            throw AnyManagedCompleteEditorFailure.inputLimit
        }
        if action != .edit {
            try ManagedAnyCompleteEvidence.validateVisibleInput(input, allowComposition: false)
            guard readTask == nil else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        }
        let capture = try withState(changing: true) { value -> ManagedAnyCompleteCapture in
            // An accepted structural key cannot be coalesced away by another
            // row, a second key or a defocus callback carrying pre-split text.
            guard !value.drafts.values.contains(where: { $0.action != .edit }),
                  value.pending?.request["Request"]?["Action"]?.string != "return",
                  value.pending?.request["Request"]?["Action"]?.string != "backspace" else {
                throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
            }
            guard let current = value.observation,
                  current.read.editor.block(input.blockID) != nil,
                  value.revision < UInt64(Int64.max) - 1 else {
                throw AnyManagedCompleteEditorFailure.unavailable
            }
            // The first unsent draft's actual base is immutable. A later UI value
            // does not silently receive a different CAS after an older ACK.
            let base = value.drafts[input.blockID]?.base ?? current
            if action != .edit {
                // Mandatory keyboard ordering preserves the preceding body
                // submission. Refuse before replacing that unsent draft; its
                // original capture must drain before a fresh user key can run.
                guard value.opened, !value.retired, !value.refreshRequired, !value.resolutionRequired,
                      value.pending == nil, !value.operation.isDispatching, !value.operation.isReconciling,
                      value.drafts.isEmpty,
                      value.editableIDs.contains(input.blockID),
                      try ManagedAnyCompleteEvidence.sameBase(base.read, current.read),
                      let block = base.read.editor.block(input.blockID), block.type == "paragraph" else {
                    throw AnyManagedCompleteEditorFailure.unsupportedAction("completeParagraphKeyboard")
                }
                if action == .backspace {
                    guard input.selection == NSRange(location: 0, length: 0),
                          let index = base.read.editor.blocks.firstIndex(where: {
                              ManagedAnyCompleteEvidence.exact($0.id, input.blockID)
                          }), index > 0 else {
                        throw AnyManagedCompleteEditorFailure.unsupportedAction("completeParagraphBoundary")
                    }
                    let previous = base.read.editor.blocks[index - 1]
                    guard previous.type == "paragraph", previous.supportsPlainKeyboard,
                          value.editableIDs.contains(previous.id) else {
                        throw AnyManagedCompleteEditorFailure.unsupportedAction("completeParagraphBoundary")
                    }
                }
            }
            value.revision += 1
            let capture = ManagedAnyCompleteCapture(input: input, base: base,
                revision: value.revision, action: action)
            value.drafts[input.blockID] = capture
            return capture
        }
        do {
            guard !withState({ $0.retired }), isOpened,
                  editableBlockIDs.contains(input.blockID) else {
                throw AnyManagedCompleteEditorFailure.unsupportedBody(input.blockID)
            }
            try requireWriter(capture.base.capabilities)
            try ManagedAnyCompleteEvidence.validateVisibleInput(input, allowComposition: true)
            return capture
        } catch {
            withState(changing: true) { $0.resolutionRequired = true }
            updates.send([.permissions])
            throw error
        }
    }

    /// Called only by the original row queue inside its original write owner.
    /// The receiver retains dispatching until that owner's postflight completes.
    @MainActor
    func dispatch(_ capture: ManagedAnyCompleteCapture,
                  attempt: ManagedAnyCompleteOperationAdmission.Attempt) async throws -> ManagedAnyCompleteDispatch {
        guard attempt.kind == .dispatch else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        if capture.input.isComposing { return .deferred }
        let admission = try admit()
        defer { admission.cancel() }
        try Task.checkCancellation()
        try ManagedAnyCompleteEvidence.validateVisibleInput(capture.input, allowComposition: false)
        let base = try withState { value -> ManagedAnyCompleteReadObservation in
            guard !value.retired, value.opened, !value.refreshRequired, !value.resolutionRequired,
                  value.pending == nil, !value.operation.isDispatching, !value.operation.isReconciling,
                  let current = value.observation,
                  value.drafts[capture.input.blockID]?.revision == capture.revision,
                  value.editableIDs.contains(capture.input.blockID) else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            return current
        }
        guard readTask == nil, try ManagedAnyCompleteEvidence.sameBase(capture.base.read, base.read) else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        guard let block = base.read.editor.block(capture.input.blockID) else {
            throw AnyManagedCompleteEditorFailure.wrongDocument
        }
        if capture.action == .edit, ManagedAnyCompleteEvidence.exact(block.rawText, capture.input.value.text) {
            // A local no-op can clear only this exact retained draft, never an ACK.
            return .unchanged(capture)
        }
        let input = try capture.keyboardInput(objectID: objectId)
        try withState(changing: true) { value in
            guard !value.retired, value.pending == nil,
                  value.drafts[capture.input.blockID]?.revision == capture.revision else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
            try value.operation.admit(attempt, sequence: invalidationSequence)
            value.pending = .init(request: input.request, capture: capture)
            value.drafts.removeValue(forKey: capture.input.blockID)
        }
        do {
            let observed = try await provider.save(input, base: capture.base)
            try retain(observed, attempt: attempt)
            return .observed(observed)
        } catch {
            withState(changing: true) { if $0.operation.owns(attempt) { $0.resolutionRequired = true } }
            throw error
        }
    }

    /// Runs synchronously AFTER the original write owner's awaited postflight.
    /// Matching local display or a prepared response never invokes this callback.
    @MainActor
    func accept(_ delivery: ManagedAnyCompleteDispatch,
                attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws -> Bool {
        try Task.checkCancellation()
        guard !withState({ $0.retired }) else { throw AnyManagedCompleteEditorFailure.retired }
        switch delivery {
        case .deferred:
            return false
        case .unchanged(let capture):
            try withState(changing: true) { value in
                guard value.pending == nil, let current = value.observation,
                      try ManagedAnyCompleteEvidence.sameBase(current.read, capture.base.read),
                      value.drafts[capture.input.blockID]?.revision == capture.revision else {
                    throw AnyManagedCompleteEditorFailure.staleCapture
                }
                value.drafts.removeValue(forKey: capture.input.blockID)
            }
            return true
        case .observed(let observed):
            return try acceptVerified(observed, attempt: attempt)
        }
    }

    @MainActor
    private func retain(_ observed: ManagedAnyCompleteWriteObservation,
                        attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws {
        try withState(changing: true) { value in
            _ = try value.operation.sequence(for: attempt)
            guard var pending = value.pending else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
            try ManagedAnyCompleteEvidence.requireRetained(observed.retained, request: pending.request)
            pending.retained = observed.retained; pending.observation = observed.native
            value.pending = pending; value.lastNativeObservation = observed.native
        }
    }

    @MainActor
    private func acceptVerified(_ observed: ManagedAnyCompleteWriteObservation,
                                attempt: ManagedAnyCompleteOperationAdmission.Attempt) throws -> Bool {
        let deliveryFence = try SavedDeliveryFence(lifetime: editorWriteLifetime,
            state: savedDeliveryState(), attempt: attempt)
        let pending = try withState { value -> ManagedAnyCompletePending in
            guard !value.retired, let pending = value.pending else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
            let sequence = try value.operation.sequence(for: attempt)
            if sequence != invalidationSequence {
                // An event never supplies an ACK or a new CAS. Only the
                // independently verified current Store read may cover an
                // event that arrived while this exact operation was in flight.
                guard let invalidated = value.invalidationFrontier,
                      let current = observed.current,
                      try ManagedAnyCompleteEvidence.frontier(invalidated) ==
                          ManagedAnyCompleteEvidence.frontier(current.read.editor.frontier) else {
                    throw AnyManagedCompleteEditorFailure.staleCapture
                }
            }
            return pending
        }
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let verified: (String, AnyJSON, AnyTorahQuoteRead)
        if let completeNativeAdmission {
            verified = try completeNativeAdmission.requireSaved(observed,
                request: pending.request, reference: reference)
        } else {
            verified = try ManagedAnyCompleteEvidence.requireSaved(observed,
                request: pending.request, reference: reference)
        }
        let (changeID, receipt, currentRead) = verified
        #else
        let (changeID, receipt, currentRead) = try ManagedAnyCompleteEvidence.requireSaved(
            observed, request: pending.request, reference: reference)
        #endif
        guard let current = observed.current, let operationID = pending.operationID else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        // Keep every later draft; its original base is not changed to this read.
        let hasLater = withState { !$0.drafts.isEmpty }
        // Store focus is derived from its immutable proposal and actual native
        // receipt (including a real birth ID), never a locally allocated row.
        var keyboardFocus: (String, NSRange)?
        if !hasLater, pending.request["Request"]?["Action"]?.string != AnyStructuralKeyboardAction.edit.rawValue {
            guard let blockID = observed.native.focusID, let offset = observed.native.focusUTF16,
                  let block = currentRead.editor.block(blockID), offset >= 0,
                  offset <= block.displayText.utf16.count else {
                throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
            }
            let range = NSRange(location: offset, length: 0)
            _ = try AnyInlineMarkdown(literal: block.displayText).sourceRange(for: range)
            keyboardFocus = (blockID, range)
        }
        if let keyboardFocus {
            // Keep the original pending row through focus delivery: synchronous
            // defocus must not recapture the old pre-split buffer as a new edit.
            try onVerifiedKeyboardFocus?(keyboardFocus.0, keyboardFocus.1)
        }
        try Task.checkCancellation()
        guard !withState({ $0.retired }) else { throw AnyManagedCompleteEditorFailure.retired }
        return try deliveryFence.publishThenComplete(lifetime: editorWriteLifetime,
            publish: { try install(current, resolving: operationID, publish: !hasLater) },
            current: savedDeliveryState) {
                withState(changing: true) { value in
                    value.pending = nil
                    value.resolutionRequired = hasLater
                }
                onSaved(.init(reference: reference, operationID: operationID,
                    historicalChangeID: changeID, nativeReceipt: receipt, currentRead: currentRead,
                    hasUndispatchedInput: hasLater))
                return !hasLater
            }
    }

    @MainActor
    func setVerifiedKeyboardFocus(_ handler: @escaping @MainActor (String, NSRange) throws -> Void) {
        onVerifiedKeyboardFocus = handler
    }

    @MainActor
    func finishDispatch(_ attempt: ManagedAnyCompleteOperationAdmission.Attempt, failed: Bool) {
        guard attempt.kind == .dispatch else { return }
        let finished = withState(changing: true) { value -> Bool in
            guard value.operation.finish(attempt) else { return false }
            if failed { value.resolutionRequired = true }
            return true
        }
        if finished { updates.send([.permissions]) }
    }

    @MainActor
    func reconcilePending(operationID: String,
                          attempt: ManagedAnyCompleteOperationAdmission.Attempt) async throws -> ManagedAnyCompleteWriteObservation {
        guard attempt.kind == .reconciliation else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        let admission = try admit()
        defer { admission.cancel() }
        let request = try withState(changing: true) { value -> AnyJSON in
            guard !value.operation.isDispatching, !value.operation.isReconciling, let pending = value.pending,
                  pending.operationID.map({ ManagedAnyCompleteEvidence.exact($0, operationID) }) == true else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            try value.operation.admit(attempt, sequence: invalidationSequence)
            return pending.request
        }
        let observed = try await provider.status(request: request)
        try retain(observed, attempt: attempt)
        // Return through the original read owner's postflight before delivering
        // a saved callback. The caller always finishes reconciliation.
        return observed
    }

    @MainActor
    func finishReconciliation(_ attempt: ManagedAnyCompleteOperationAdmission.Attempt) {
        guard attempt.kind == .reconciliation else { return }
        if withState(changing: true, { $0.operation.finish(attempt) }) { updates.send([.permissions]) }
    }

    @MainActor
    func refreshFromNative() async throws {
        try requireCaptureAvailable()
        guard withState({ $0.pending == nil && $0.drafts.isEmpty && $0.richDraft == nil && $0.assetDraft == nil && !$0.operation.isDispatching && !$0.operation.isReconciling }) else {
            throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
        }
        while true {
            try Task.checkCancellation()
            guard !withState({ $0.retired }) else { throw AnyManagedCompleteEditorFailure.retired }
            let admitted: AdmittedRead
            if let existing = readTask {
                admitted = existing
            } else {
                let id = UUID(), sequence = invalidationSequence
                let task = Task { @MainActor [self] in
                    defer { if readTask?.id == id { readTask = nil } }
                    let admission = try admit(); defer { admission.cancel() }
                    do {
                        let observed = try await provider.read()
                        try Task.checkCancellation()
                        guard sequence == invalidationSequence else { return }
                        guard withState({ $0.pending == nil && $0.drafts.isEmpty && $0.richDraft == nil && $0.assetDraft == nil }) else {
                            throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
                        }
                        try install(observed, resolving: nil, publish: true)
                    } catch {
                        withState(changing: true) { $0.refreshRequired = true }
                        updates.send([.permissions])
                        throw error
                    }
                }
                admitted = .init(id: id, sequence: sequence, task: task); readTask = admitted
            }
            try await admitted.task.value
            try Task.checkCancellation()
            guard !withState({ $0.retired }) else { throw AnyManagedCompleteEditorFailure.retired }
            if admitted.sequence == invalidationSequence { return }
        }
    }

    @MainActor
    func receiveMode(_ observed: UnifiedDocumentEditorModeObservation) async throws {
        guard observed.document == reference, observed.mode == .structuralRequired else {
            retire(); throw AnyManagedCompleteEditorFailure.wrongDocument
        }
        if let current = withState({ $0.observation }) {
            guard current.ownerGeneration == observed.ownerGeneration,
                  ManagedAnyCompleteEvidence.exact(current.engineStartedAt, observed.engineStartedAt) else {
                retire(); throw UnifiedDocumentFailure.wrongOwner
            }
            if try ManagedAnyCompleteEvidence.frontier(current.read.editor.frontier) ==
                ManagedAnyCompleteEvidence.frontier(observed.nativeFrontier) { return }
        }
        guard !withState({ $0.retired }), invalidationSequence < UInt64.max else {
            throw AnyManagedCompleteEditorFailure.retired
        }
        invalidationSequence += 1
        let mayRead = withState(changing: true) { value -> Bool in
            value.refreshRequired = true
            value.invalidationFrontier = observed.nativeFrontier
            return value.checkpointPause == nil && value.pending == nil && value.drafts.isEmpty && value.richDraft == nil && value.assetDraft == nil && !value.operation.isDispatching && !value.operation.isReconciling
        }
        if mayRead { try await refreshFromNative() }
        else { updates.send([.permissions]) }
    }

    /// Retain the ACTUAL task returned by the original row queue, even before it
    /// enters its native admission. Superseded submissions still drain normally.
    @MainActor
    func trackTextTask(_ task: Task<Void, any Error>) {
        let id = UUID(); textTasks[id] = task
        Task { @MainActor [weak self] in
            _ = await task.result
            self?.textTasks.removeValue(forKey: id)
        }
    }

    func retire() {
        withState(changing: true) { $0.retired = true }
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        completeNativeAdmission?.retire()
        #endif
        editorWriteLifetime.markUnavailable()
    }

    @MainActor
    func drain() async {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
        if !isOpened { mountedRichMarkup = nil; mountedRichSelection = nil }
        #endif
        let queued = Array(textTasks.values), read = readTask
        for task in queued { _ = await task.result }
        if let read { _ = await read.task.result }
        await editorWriteLifetime.waitForOperationsToDrain()
    }

    @MainActor
    func close() async throws {
        guard withState({ $0.pending == nil && $0.drafts.isEmpty && $0.richDraft == nil && $0.assetDraft == nil }) else {
            throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
        }
        retire(); readTask?.task.cancel()
        await drain()
        withState(changing: true) { $0.opened = false }
        updates.send([.permissions])
    }

    @MainActor
    func retainedState() throws -> AnyManagedCompleteEditorRetainedState {
        try withState { value in
            .init(reference: reference, currentRead: value.observation?.read,
                nativeCapabilities: value.observation?.capabilities,
                pendingRequest: value.pending?.request, retainedNativeInput: value.pending?.retained,
                lastNativeObservation: value.lastNativeObservation,
                drafts: try value.drafts.values.sorted { $0.revision < $1.revision }.map { try $0.publicDraft() },
                refreshRequired: value.refreshRequired, richRead: value.observation?.richRead,
                richCapabilities: value.observation?.richCapabilities,
                richDraft: try value.richDraft.map { capture in
                    .init(base: capture.base.read, nativeBlockID: capture.blockID, revision: capture.revision,
                        request: capture.request?.request, displayedText: capture.visibleInput?.value.text,
                        originalMarks: try capture.visibleInput?.value.marks.serializedData(),
                        selectionUTF16: capture.visibleInput?.selection, isComposing: capture.isComposing)
                }, retainedRichInput: value.pending?.richRetained,
                lastRichObservation: value.lastRichObservation,
                assetRead: value.observation?.assetRead, assetDraft: value.assetDraft?.publicDraft,
                retainedAssetInput: value.pending?.assetRetained,
                lastAssetAppend: value.lastAssetAppend, lastAssetReference: value.lastAssetReference,
                assetJournalInspected: value.observation?.assetJournalInspected ?? false)
        }
    }

    struct CheckpointPause: Sendable {
        let id: UUID
        let token: EditorDocumentWriteLifetime.Token
        let invalidation: UInt64
    }

    @MainActor
    private func requireCaptureAvailable() throws {
        guard withState({ $0.checkpointPause == nil }) else {
            throw AnyManagedCompleteEditorFailure.unresolvedInput
        }
    }

    /// Entry-only check of the existing task set, not another task owner. A
    /// selected asset may still be reading before its first capture exists.
    /// Even a completed task awaiting original cleanup conservatively refuses.
    @MainActor
    static func requireCheckpointTasksDrained(_ tracked: [UUID: Task<Void, any Error>]) throws {
        guard tracked.isEmpty else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
    }

    /// Pause capture only after all tracked row/media tasks have left the
    /// original set. Refusal neither cancels them nor changes capture state.
    @MainActor
    func beginCheckpointPause() throws -> CheckpointPause {
        try Task.checkCancellation()
        try Self.requireCheckpointTasksDrained(textTasks)
        guard let token = editorWriteLifetime.token() else { throw AnyManagedCompleteEditorFailure.retired }
        let id = UUID()
        try withState { value in
            guard value.opened, !value.retired, value.checkpointPause == nil,
                  !value.drafts.values.contains(where: { $0.input.isComposing }),
                  value.richDraft?.isComposing != true,
                  value.pending?.capture?.input.isComposing != true,
                  value.pending?.richCapture?.isComposing != true else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            value.checkpointPause = id
        }
        return .init(id: id, token: token, invalidation: invalidationSequence)
    }

    @MainActor
    func requireCheckpointPause(_ pause: CheckpointPause) throws {
        try Task.checkCancellation()
        guard editorWriteLifetime.isCurrent(pause.token),
              pause.invalidation == invalidationSequence,
              withState({ $0.opened && !$0.retired && $0.checkpointPause == pause.id }) else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
    }

    @MainActor
    func endCheckpointPause(_ pause: CheckpointPause) {
        withState { value in
            if value.checkpointPause == pause.id { value.checkpointPause = nil }
        }
    }

    @MainActor
    func drainForCheckpoint(_ pause: CheckpointPause) async throws {
        try requireCheckpointPause(pause)
        // Each entry is the actual Task returned by the original queue/media.
        // Removing it only after result avoids depending on the cleanup Task's
        // scheduling; a cancellation cannot manufacture an empty queue.
        while !textTasks.isEmpty {
            let queued = textTasks
            for (id, task) in queued {
                _ = await task.result
                textTasks.removeValue(forKey: id)
            }
            try requireCheckpointPause(pause)
        }
        if let read = readTask { _ = await read.task.result }
        await editorWriteLifetime.waitForOperationsToDrain()
        try requireCheckpointPause(pause)
    }

    @MainActor
    func checkpointSnapshot(_ pause: CheckpointPause)
        throws -> (ManagedAnyCompleteCheckpointPayload, ManagedAnyCompleteCheckpointFence) {
        try requireCheckpointPause(pause)
        guard textTasks.isEmpty, readTask == nil else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        let retained = try retainedState()
        let result = try withState { value -> (ManagedAnyCompleteCheckpointPayload, ManagedAnyCompleteCheckpointFence) in
            guard !value.operation.isDispatching, !value.operation.isReconciling,
                  let observed = value.observation else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
            try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(
                observed: observed.selectedWriterPolicy, selected: selectedWriterPolicy)
            let payload = ManagedAnyCompleteCheckpointPayload(reference: reference, title: displayTitle,
                mode: provider.mode, assetPolicy: assetPolicy, observed: observed,
                drafts: value.drafts, richDraft: value.richDraft, assetDraft: value.assetDraft,
                pending: value.pending, revision: value.revision,
                resolutionRequired: value.resolutionRequired, invalidationFrontier: value.invalidationFrontier,
                retained: retained)
            let fence = try ManagedAnyCompleteCheckpointFence(lifetime: editorWriteLifetime,
                version: value.checkpointVersion, invalidation: invalidationSequence)
            return (payload, fence)
        }
        try result.0.requireBounded()
        try requireCheckpoint(result.1, pause: pause)
        return result
    }

    @MainActor
    func requireCheckpoint(_ fence: ManagedAnyCompleteCheckpointFence, pause: CheckpointPause) throws {
        try requireCheckpointPause(pause)
        try withState { value in
            guard !value.operation.isDispatching, !value.operation.isReconciling else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            try fence.requireCurrent(lifetime: editorWriteLifetime,
                version: value.checkpointVersion, invalidation: invalidationSequence)
        }
    }

    /// Local DATA adoption after an ordinary current read, never dispatch or
    /// recapture. A different pending operation refuses; changed native content
    /// retains the original inputs as unresolved without overlaying new rows.
    @MainActor
    func restoreCheckpoint(_ payload: ManagedAnyCompleteCheckpointPayload) throws {
        try Task.checkCancellation(); try payload.requireBounded()
        guard reference == payload.reference, provider.mode == payload.mode,
              assetPolicy == payload.assetPolicy, selectedWriterPolicy == payload.selectedWriterPolicy,
              textTasks.isEmpty, readTask == nil else {
            throw AnyManagedCompleteEditorFailure.wrongDocument
        }
        let token = try checkpointLifetimeToken()
        let sameWindow = try withState(changing: true) { value -> Bool in
            guard value.opened, !value.retired, value.drafts.isEmpty,
                  value.richDraft == nil, value.assetDraft == nil,
                  !value.operation.isDispatching, !value.operation.isReconciling,
                  let current = value.observation,
                  current.reference == payload.reference,
                  current.ownerGeneration == payload.observed.ownerGeneration,
                  ManagedAnyCompleteEvidence.exact(current.engineStartedAt, payload.observed.engineStartedAt),
                  ManagedAnyCompleteEvidence.exact(current.networkID, payload.observed.networkID) else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
            let restoration = try payload.restoration(over: current, currentPending: value.pending)
            let same = restoration.sameWindow
            value.drafts = payload.drafts; value.richDraft = payload.richDraft
            value.assetDraft = payload.assetDraft; value.pending = restoration.pending
            value.revision = payload.revision
            value.lastNativeObservation = payload.retained.lastNativeObservation
            value.lastRichObservation = payload.retained.lastRichObservation
            value.lastAssetAppend = payload.retained.lastAssetAppend
            value.lastAssetReference = payload.retained.lastAssetReference
            value.resolutionRequired = payload.resolutionRequired || value.pending != nil || !same
            value.refreshRequired = payload.retained.refreshRequired || !same
            value.invalidationFrontier = same ? payload.invalidationFrontier : current.read.editor.frontier
            return same
        }
        if sameWindow {
            // Presentation-only overlay on the original current row. Native
            // canonical content/positions/read stay exactly as observed above.
            let children = try payload.presentationChildren(afterExactWindowJoin: withState { $0.children })
            try requireCheckpointLifetime(token)
            withState(changing: true) { value in
                for child in children { infoContainer.add(child) }
                value.children = children
            }
        }
        try requireCheckpointLifetime(token)
        updates.send([.general])
        // Publication may synchronously revoke the mount; no ticket is consumed
        // until the original owner and caller also pass their postflight.
        try requireCheckpointLifetime(token)
    }

    @MainActor
    func restoreCheckpointSelection(_ payload: ManagedAnyCompleteCheckpointPayload) throws {
        try Task.checkCancellation()
        let token = try checkpointLifetimeToken()
        guard let current = withState({ $0.observation }),
              try ManagedAnyCompleteEvidence.same(current.read.editor.original, payload.observed.read.editor.original),
              !withState({ $0.refreshRequired || $0.resolutionRequired }),
              let input = payload.visibleCaptures.last else { return }
        guard current.read.editor.block(input.blockID) != nil else { throw AnyManagedCompleteEditorFailure.staleCapture }
        // This is the retained LOCAL UIKit selection, not native focus evidence.
        // The same original cursor closure validates the presentation owner and
        // retains pending focus for a row whose view is not on screen yet.
        try onVerifiedKeyboardFocus?(input.blockID, input.selection)
        try requireCheckpointLifetime(token)
    }

    @MainActor
    private func checkpointLifetimeToken() throws -> EditorDocumentWriteLifetime.Token {
        try Task.checkCancellation()
        guard isOpened, let token = editorWriteLifetime.token() else { throw AnyManagedCompleteEditorFailure.retired }
        return token
    }

    @MainActor
    private func requireCheckpointLifetime(_ token: EditorDocumentWriteLifetime.Token) throws {
        try Task.checkCancellation()
        guard isOpened, editorWriteLifetime.isCurrent(token) else { throw AnyManagedCompleteEditorFailure.retired }
    }

    private func admit() throws -> EditorDocumentWriteLifetime.Observation {
        guard let token = editorWriteLifetime.token(),
              let admitted = editorWriteLifetime.admitOperation(token) else {
            throw AnyManagedCompleteEditorFailure.retired
        }
        guard !withState({ $0.retired }) else { admitted.cancel(); throw AnyManagedCompleteEditorFailure.retired }
        return admitted
    }

    @MainActor
    private func install(_ observed: ManagedAnyCompleteReadObservation,
                         resolving operationID: String?, publish: Bool) throws {
        guard observed.reference == reference else { throw AnyManagedCompleteEditorFailure.wrongDocument }
        try ManagedAnyCompleteSelectedWriterEvidence.requireRead(observed, selected: selectedWriterPolicy)
        let projection = try ManagedAnyCompleteProjection(read: observed.read,
            reference: reference, title: displayTitle, richRead: observed.richRead, assetRead: observed.assetRead)
        try withState(changing: true) { value in
            guard !value.retired else { throw AnyManagedCompleteEditorFailure.retired }
            if let old = value.observation {
                guard old.ownerGeneration == observed.ownerGeneration,
                      ManagedAnyCompleteEvidence.exact(old.engineStartedAt, observed.engineStartedAt),
                      ManagedAnyCompleteEvidence.exact(old.networkID, observed.networkID) else {
                    throw UnifiedDocumentFailure.wrongOwner
                }
            }
            if let operationID {
                guard value.pending?.operationID == operationID else {
                    throw AnyManagedCompleteEditorFailure.unresolvedInput
                }
            } else if let retained = observed.assetPending {
                value.pending = .init(request: retained.capture, capture: nil, assetRetained: retained)
                value.resolutionRequired = true
            } else if let retained = observed.richPending {
                value.pending = .init(request: retained.request, capture: nil, richRetained: retained)
                value.resolutionRequired = true
            } else if let retained = observed.pending {
                value.pending = .init(request: retained.request, capture: nil, retained: retained)
                value.resolutionRequired = true
            }
            value.observation = observed
            value.editableIDs = isAssetMode && !isRichMode
                ? (observed.assetReferenceCapabilities?.mutationQualified == true ? projection.assetIDs : [])
                : projection.editableIDs
            value.opened = true; value.refreshRequired = false; value.invalidationFrontier = nil
            if publish {
                let ids = Set(projection.information.map(\.id))
                for item in projection.information { infoContainer.add(item) }
                for old in value.modelIDs.subtracting(ids) { infoContainer.remove(id: old) }
                detailsStorage.removeAll(); detailsStorage.add(details: projection.details)
                value.children = projection.children; value.modelIDs = ids
            }
        }
        if publish { updates.send([.general]) }
    }

    private func withState<Value>(changing: Bool = false,
                                  _ body: (inout State) throws -> Value) rethrows -> Value {
        stateLock.lock()
        defer {
            // Saturation refuses future checkpoints without changing any old
            // native operation, lifetime, admission or failed-write semantics.
            if changing, state.checkpointVersion < UInt64.max { state.checkpointVersion += 1 }
            stateLock.unlock()
        }
        return try body(&state)
    }
}
#endif
