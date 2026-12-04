#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyNative
import Services
import SwiftProtobuf
import UnifiedDocumentsSDK

/// An opaque, bounded, SAME-PROCESS snapshot of accepted local input. It is not
/// a native commit, writer lease, serialized backup or permission to replay.
/// The original editor remains open until releaseForSwitch explicitly succeeds.
@MainActor
public final class AnyManagedCompleteEditorCheckpoint {
    public var reference: UnifiedDocumentReference { payload.reference }
    public var retainedState: AnyManagedCompleteEditorRetainedState { payload.retained }
    public var selectedWriterPolicy: AnyManagedStructuralWriterPolicy? { payload.selectedWriterPolicy }
    /// Available after release starts, including when its caller is cancelled.
    /// isReleased becomes true only after the actual original presentation drains.
    public private(set) var releasedHandoff: AnyManagedCompleteEditorHandoff?

    let sourceMount: UUID
    let workspaceIdentity: ObjectIdentifier
    private weak var originalWorkspace: AnyNativeManagedWorkspace?
    let payload: ManagedAnyCompleteCheckpointPayload
    let fence: ManagedAnyCompleteCheckpointFence

    init(sourceMount: UUID, workspace: AnyNativeManagedWorkspace,
         payload: ManagedAnyCompleteCheckpointPayload, fence: ManagedAnyCompleteCheckpointFence) {
        self.sourceMount = sourceMount; workspaceIdentity = ObjectIdentifier(workspace)
        originalWorkspace = workspace
        self.payload = payload; self.fence = fence
    }

    func matches(workspace: AnyNativeManagedWorkspace) -> Bool { originalWorkspace === workspace }

    func retainRelease(_ handoff: AnyManagedCompleteEditorHandoff) throws {
        guard releasedHandoff == nil else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        releasedHandoff = handoff
    }
}

/// A once-consumed presentation handoff. It contains immutable local DATA only;
/// the authenticated workspace, protected journal and native Store stay in their
/// existing owner. Failure leaves this value available for explicit recovery.
@MainActor
public final class AnyManagedCompleteEditorHandoff {
    public var reference: UnifiedDocumentReference { payload.reference }
    public var retainedState: AnyManagedCompleteEditorRetainedState { payload.retained }
    public var selectedWriterPolicy: AnyManagedStructuralWriterPolicy? { payload.selectedWriterPolicy }
    public var isReleased: Bool { transfer.isReleased }
    public var isConsumed: Bool { transfer.isConsumed }

    let payload: ManagedAnyCompleteCheckpointPayload
    private weak var originalWorkspace: AnyNativeManagedWorkspace?
    private var transfer: ManagedAnyCompleteCheckpointTransfer

    init(workspace: AnyNativeManagedWorkspace, payload: ManagedAnyCompleteCheckpointPayload) {
        self.payload = payload
        originalWorkspace = workspace
        transfer = .init(workspaceIdentity: ObjectIdentifier(workspace))
    }
    func didDrain() throws { try transfer.didDrain() }
    func beginRestore(workspace: AnyNativeManagedWorkspace) throws -> UUID {
        // Weak identity prevents address reuse from accepting a different object
        // without retaining or exporting the original native workspace handle.
        guard originalWorkspace === workspace else { throw UnifiedDocumentFailure.wrongOwner }
        return try transfer.beginRestore(workspaceIdentity: ObjectIdentifier(workspace))
    }
    func failedRestore(_ attempt: UUID) { transfer.failedRestore(attempt) }
    func completedRestore(_ attempt: UUID) throws { try transfer.completedRestore(attempt) }
}

/// Local consumption bookkeeping, used by the public handoff itself. This
/// supplies no owner, RPC permission, native operation ID or saved observation.
@MainActor
struct ManagedAnyCompleteCheckpointTransfer {
    private enum Phase { case draining, ready, restoring(UUID), consumed }
    private let workspaceIdentity: ObjectIdentifier
    private var phase: Phase = .draining
    init(workspaceIdentity: ObjectIdentifier) { self.workspaceIdentity = workspaceIdentity }
    var isReleased: Bool { if case .draining = phase { return false }; return true }
    var isConsumed: Bool { if case .consumed = phase { return true }; return false }
    mutating func didDrain() throws {
        guard case .draining = phase else { throw AnyManagedCompleteEditorFailure.staleCapture }
        phase = .ready
    }
    mutating func beginRestore(workspaceIdentity: ObjectIdentifier) throws -> UUID {
        try Task.checkCancellation()
        guard self.workspaceIdentity == workspaceIdentity else { throw UnifiedDocumentFailure.wrongOwner }
        guard case .ready = phase else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        let attempt = UUID(); phase = .restoring(attempt); return attempt
    }
    mutating func failedRestore(_ attempt: UUID) {
        guard case .restoring(let current) = phase, current == attempt else { return }
        phase = .ready
    }
    mutating func completedRestore(_ attempt: UUID) throws {
        try Task.checkCancellation()
        guard case .restoring(let current) = phase, current == attempt else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        phase = .consumed
    }
}

/// Passive capture of the ORIGINAL document lifetime and local state version.
/// Every state mutation invalidates the version; this does not admit any work.
struct ManagedAnyCompleteCheckpointFence: Sendable {
    private let lifetimeToken: EditorDocumentWriteLifetime.Token
    private let version: UInt64
    private let invalidation: UInt64

    init(lifetime: EditorDocumentWriteLifetime, version: UInt64, invalidation: UInt64) throws {
        try Task.checkCancellation()
        guard version < UInt64.max, let token = lifetime.token() else {
            throw AnyManagedCompleteEditorFailure.retired
        }
        lifetimeToken = token; self.version = version; self.invalidation = invalidation
    }
    func requireCurrent(lifetime: EditorDocumentWriteLifetime, version: UInt64,
                        invalidation: UInt64) throws {
        try Task.checkCancellation()
        guard lifetime.isCurrent(lifetimeToken) else { throw AnyManagedCompleteEditorFailure.retired }
        guard version == self.version, invalidation == self.invalidation else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
    }
}

/// Exact internal captures, including the first immutable selected asset source.
/// No reduced DTO is converted back into a native capture. Error observations
/// remain the original retained values; no error is converted into a receipt.
struct ManagedAnyCompleteCheckpointPayload: Sendable {
    let reference: UnifiedDocumentReference
    let title: String
    let mode: ManagedAnyCompleteOperationProvider.Mode
    let assetPolicy: AnyManagedOriginalAssetPolicy
    let observed: ManagedAnyCompleteReadObservation
    let drafts: [String: ManagedAnyCompleteCapture]
    let richDraft: ManagedAnyCompleteRichCapture?
    let assetDraft: ManagedAnyCompleteAssetCapture?
    let pending: ManagedAnyCompletePending?
    let revision: UInt64
    let resolutionRequired: Bool
    let invalidationFrontier: [String]?
    let retained: AnyManagedCompleteEditorRetainedState
    /// Derived from the immutable original read DATA. No owner, authorization
    /// closure or captured native contract subset is exported by a handoff.
    var selectedWriterPolicy: AnyManagedStructuralWriterPolicy? { observed.selectedWriterPolicy }

    var visibleCaptures: [EditorCapturedTextInput] {
        var values = drafts.values.map { ($0.revision, $0.input) }
        if let richDraft, let input = richDraft.visibleInput { values.append((richDraft.revision, input)) }
        if let capture = pending?.capture { values.append((capture.revision, capture.input)) }
        if let capture = pending?.richCapture, let input = capture.visibleInput {
            values.append((capture.revision, input))
        }
        // An older pending request and a newer visible draft may share a row.
        // Both exact captures remain retained; only the newest is presented.
        var newest: [Data: (UInt64, EditorCapturedTextInput)] = [:]
        for value in values.sorted(by: { $0.0 < $1.0 }) { newest[Data(value.1.blockID.utf8)] = value }
        return newest.values.sorted { $0.0 < $1.0 }.map(\.1)
    }

    struct Restoration: Sendable {
        let sameWindow: Bool
        let pending: ManagedAnyCompletePending?
    }

    /// Shared production DATA join; it has no native call or saved callback.
    /// Different pending identity refuses rather than discarding either intent.
    func restoration(over current: ManagedAnyCompleteReadObservation,
                     currentPending: ManagedAnyCompletePending?) throws -> Restoration {
        try ManagedAnyCompleteSelectedWriterEvidence.requireRead(current, selected: selectedWriterPolicy)
        guard current.reference == reference, current.ownerGeneration == observed.ownerGeneration,
              ManagedAnyCompleteEvidence.exact(current.engineStartedAt, observed.engineStartedAt),
              ManagedAnyCompleteEvidence.exact(current.networkID, observed.networkID) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
        guard currentPending?.operationID == pending?.operationID else {
            throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
        }
        if let pending, let currentPending {
            guard try ManagedAnyCompleteEvidence.same(pending.request, currentPending.request) else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
        }
        if let selectedWriterPolicy {
            // A restored draft still needs its own current family. A revoked
            // family leaves the handoff and protected journal recoverable; it
            // never silently selects the ordinary route or replays the draft.
            // A journal row without its original UI capture remains status
            // DATA. Merely presenting that row does not require a writer family.
            if richDraft != nil || pending?.richCapture != nil {
                try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(current,
                    family: .rich, selected: selectedWriterPolicy)
            }
            if let request = assetDraft?.request ?? pending?.assetCapture?.request {
                let family: AnyManagedStructuralWriterContract
                switch request["Contract"]?.string {
                case AnyStructuralManagedAssetContract.append: family = .assetAppend
                case AnyStructuralManagedAssetContract.reference: family = .assetReference
                default: throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
                }
                guard assetPolicy == .originalNativeCapabilities else { throw AnyStructuralEditorError.unqualifiedRuntime }
                try ManagedAnyCompleteSelectedWriterEvidence.requireWriter(current,
                    family: family, selected: selectedWriterPolicy)
            }
        }
        let same = try ManagedAnyCompleteEvidence.same(current.read.native.original, observed.read.native.original)
            && ManagedAnyCompleteEvidence.same(current.read.editor.original, observed.read.editor.original)
        var merged = pending
        // The protected journal's newer row never loses its positive history to
        // the older local snapshot. The immutable captured request stays exact.
        if let now = currentPending {
            if let retained = now.retained { merged?.retained = retained }
            if let retained = now.richRetained { merged?.richRetained = retained }
            if let retained = now.assetRetained { merged?.assetRetained = retained }
        }
        return .init(sameWindow: same, pending: merged)
    }

    func presentationChildren(afterExactWindowJoin current: [BlockInformation]) throws -> [BlockInformation] {
        var byID: [Data: EditorCapturedTextInput] = [:]
        for input in visibleCaptures { byID[Data(input.blockID.utf8)] = input }
        let result = try current.map { old -> BlockInformation in
            guard let input = byID.removeValue(forKey: Data(old.id.utf8)) else { return old }
            guard case .text(var text) = old.content,
                  ManagedAnyCompleteEvidence.exact(input.contextID, reference.nativeObjectID) else {
                throw AnyManagedCompleteEditorFailure.unsupportedBody(old.id)
            }
            text.text = input.value.text; text.marks = input.value.marks
            return .init(id: old.id, content: .text(text), backgroundColor: old.backgroundColor,
                horizontalAlignment: old.horizontalAlignment, childrenIds: old.childrenIds,
                configurationData: old.configurationData, fields: old.fields)
        }
        guard byID.isEmpty else { throw AnyManagedCompleteEditorFailure.staleCapture }
        return result
    }

    /// Conservative sum of retained wire, marks, visible input and selected
    /// bytes, counting repeated bases again. Refuse before exporting a value.
    func requireBounded() throws {
        guard drafts.count <= 64, title.utf8.count <= 16_384 else {
            throw AnyManagedCompleteEditorFailure.inputLimit
        }
        try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(
            observed: observed.selectedWriterPolicy, selected: selectedWriterPolicy)
        if selectedWriterPolicy != nil {
            guard mode == .richAssets, drafts.isEmpty, pending?.capture == nil, pending?.retained == nil else {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
        }
        let bases = drafts.values.map(\.base) + [richDraft?.base, assetDraft?.base,
            pending?.capture?.base, pending?.richCapture?.base, pending?.assetCapture?.base].compactMap { $0 }
        for base in bases {
            try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(
                observed: base.selectedWriterPolicy, selected: selectedWriterPolicy)
        }
        var budget = ManagedAnyCompleteCheckpointBudget()
        try budget.bytes(title.utf8.count)
        try budget.observation(observed)
        for capture in drafts.values { try budget.body(capture) }
        if let richDraft { try budget.rich(richDraft) }
        if let assetDraft { try budget.asset(assetDraft) }
        if let pending { try budget.pending(pending) }
        try budget.complete(retained.lastNativeObservation)
        try budget.richResult(retained.lastRichObservation)
        try budget.append(retained.lastAssetAppend)
        try budget.referenceResult(retained.lastAssetReference)
        for input in visibleCaptures {
            guard !input.isComposing else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        }
    }
}

private struct ManagedAnyCompleteCheckpointBudget {
    private var remaining = 32 << 20
    mutating func bytes(_ count: Int) throws {
        guard count >= 0, count <= remaining else { throw AnyManagedCompleteEditorFailure.inputLimit }
        remaining -= count
    }
    mutating func json(_ values: AnyJSON?...) throws {
        for value in values { if let value { try bytes(ManagedAnyCompleteEvidence.bytes(value).count) } }
    }
    mutating func read(_ value: AnyTorahQuoteRead?) throws {
        if let value { try json(value.native.original, value.editor.original) }
    }
    mutating func history(_ values: [AnyJSON]) throws {
        guard values.count <= 64 else { throw AnyManagedCompleteEditorFailure.inputLimit }
        for value in values { try json(value) }
    }
    mutating func observation(_ value: ManagedAnyCompleteReadObservation) throws {
        try read(value.read)
        if let policy = value.selectedWriterPolicy { try bytes(policy.rawValue.utf8.count) }
        try json(value.capabilities.original, value.richRead?.original, value.richCapabilities?.original,
                 value.assetRead?.original, value.assetAppendCapabilities?.original,
                 value.assetReferenceCapabilities?.original)
        if let value = value.pending {
            try json(value.request, value.proposal); try history(value.nativeObservations)
        }
        if let value = value.richPending {
            try json(value.request, value.proposal); try history(value.nativeObservations)
        }
        if let value = value.assetPending {
            try json(value.capture, value.proposal); try history(value.nativeObservations)
        }
    }
    mutating func visible(_ value: EditorCapturedTextInput) throws {
        guard !value.isComposing, value.value.text.utf8.count <= 65_536,
              value.value.marks.marks.count <= 4096,
              value.selection.location != NSNotFound, value.selection.location >= 0,
              value.selection.length >= 0, value.selection.location <= value.value.text.utf16.count,
              value.selection.length <= value.value.text.utf16.count - value.selection.location else {
            throw AnyManagedCompleteEditorFailure.unresolvedInput
        }
        let marks = try value.value.marks.serializedData()
        guard marks.count <= 1 << 20 else { throw AnyManagedCompleteEditorFailure.inputLimit }
        try bytes(value.value.text.utf8.count); try bytes(marks.count)
        try bytes(value.contextID.utf8.count); try bytes(value.blockID.utf8.count)
    }
    mutating func body(_ value: ManagedAnyCompleteCapture) throws {
        try observation(value.base); try visible(value.input)
    }
    mutating func rich(_ value: ManagedAnyCompleteRichCapture) throws {
        try observation(value.base); try json(value.request?.request)
        if let input = value.visibleInput { try visible(input) }
    }
    mutating func asset(_ value: ManagedAnyCompleteAssetCapture) throws {
        try observation(value.base); try json(value.request)
        if case .append(_, let source) = value.input {
            guard (0...Int64(AnyManagedAssetSource.maximumBytes)).contains(source.size) else {
                throw AnyManagedCompleteEditorFailure.inputLimit
            }
            try bytes(Int(source.size))
        }
    }
    mutating func pending(_ value: ManagedAnyCompletePending) throws {
        try json(value.request)
        if let capture = value.capture { try body(capture) }
        if let capture = value.richCapture { try rich(capture) }
        if let capture = value.assetCapture { try asset(capture) }
        if let retained = value.retained {
            try json(retained.request, retained.proposal); try history(retained.nativeObservations)
        }
        if let retained = value.richRetained {
            try json(retained.request, retained.proposal); try history(retained.nativeObservations)
        }
        if let retained = value.assetRetained {
            try json(retained.capture, retained.proposal); try history(retained.nativeObservations)
        }
        try complete(value.observation); try richResult(value.richObservation)
        try append(value.assetAppend); try referenceResult(value.assetReference)
    }
    mutating func complete(_ value: AnyStructuralCompleteOperationObservation?) throws {
        guard let value else { return }
        try json(value.receipt, value.outcome, value.nativeFailure); try read(value.current)
    }
    mutating func richResult(_ value: AnyStructuralRichOperationObservation?) throws {
        guard let value else { return }
        try json(value.receipt, value.outcome, value.nativeFailure); try read(value.current)
    }
    mutating func append(_ value: AnyStructuralManagedAssetAppendObservation?) throws {
        guard let value else { return }
        try json(value.record?.original, value.receipt, value.nativeFailure, value.statusBeforePrepare)
    }
    mutating func referenceResult(_ value: AnyStructuralManagedAssetReferenceObservation?) throws {
        guard let value else { return }
        try json(value.receipt, value.outcome, value.nativeFailure, value.statusBeforePrepare)
        try read(value.current)
    }
}
#endif
