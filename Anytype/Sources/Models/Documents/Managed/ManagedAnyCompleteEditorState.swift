#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import Services
import ProtobufMessages
import SwiftProtobuf
import UnifiedDocumentsSDK

public enum AnyManagedCompleteEditorFailure: Error, Sendable {
    case retired, wrongDocument, unavailable, staleCapture, unresolvedInput
    case unsupportedBody(String), unsupportedAction(String), invalidSavedEvidence
    case retainedInputRequiresResolution, inputLimit
}

/// Exact accepted UIKit input and its original native base. This is a retained
/// local draft, not a prepared native operation or permission to write.
public struct AnyManagedCompleteEditorDraft: Sendable {
    public let base: AnyTorahQuoteRead
    public let nativeBlockID: String
    public let text: String
    public let originalMarks: Data
    public let selectionUTF16: NSRange
    public let isComposing: Bool
    public let action: AnyStructuralKeyboardAction
    public let revision: UInt64
}

/// A current verified local-native document save. Asset byte append alone is
/// never a document save. It does not claim remote/global
/// convergence or that a later visible draft has also been saved.
public struct AnyManagedCompleteEditorSaved: Sendable {
    public let reference: UnifiedDocumentReference
    public let operationID: String
    public let historicalChangeID: String
    public let nativeReceipt: AnyJSON
    public let currentRead: AnyTorahQuoteRead
    public let hasUndispatchedInput: Bool
}

public struct AnyManagedCompleteEditorRetainedState: Sendable {
    public let reference: UnifiedDocumentReference
    public let currentRead: AnyTorahQuoteRead?
    public let nativeCapabilities: AnyStructuralCompleteWindowCapabilities?
    public let pendingRequest: AnyJSON?
    public let retainedNativeInput: AnyStructuralCompleteRetainedInput?
    public let lastNativeObservation: AnyStructuralCompleteOperationObservation?
    public let drafts: [AnyManagedCompleteEditorDraft]
    public let refreshRequired: Bool
    public let richRead: AnyStructuralRichReadObservation?
    public let richCapabilities: AnyStructuralRichCapabilities?
    public let richDraft: AnyManagedCompleteRichEditorDraft?
    public let retainedRichInput: AnyStructuralRichRetainedInput?
    public let lastRichObservation: AnyStructuralRichOperationObservation?
    public let assetRead: AnyStructuralManagedAssetReferenceRead?
    public let assetDraft: AnyManagedCompleteAssetDraft?
    public let retainedAssetInput: AnyStructuralManagedAssetRetainedInput?
    public let lastAssetAppend: AnyStructuralManagedAssetAppendObservation?
    public let lastAssetReference: AnyStructuralManagedAssetReferenceObservation?
    /// False in read-only mode: no writable Store was borrowed to inspect it.
    public let assetJournalInspected: Bool
}

struct ManagedAnyCompleteReadObservation: Sendable {
    let reference: UnifiedDocumentReference
    let ownerGeneration: UUID
    let engineStartedAt: String
    let networkID: String
    let capabilities: AnyStructuralCompleteWindowCapabilities
    let read: AnyTorahQuoteRead
    let pending: AnyStructuralCompleteRetainedInput?
    let richRead: AnyStructuralRichReadObservation?
    let richCapabilities: AnyStructuralRichCapabilities?
    let richPending: AnyStructuralRichRetainedInput?
    let assetRead: AnyStructuralManagedAssetReferenceRead?
    let assetAppendCapabilities: AnyStructuralManagedAssetAppendCapabilities?
    let assetReferenceCapabilities: AnyStructuralManagedAssetReferenceCapabilities?
    let assetPending: AnyStructuralManagedAssetRetainedInput?
    let assetJournalInspected: Bool
    /// Immutable routing DATA from a successful selected Store borrow. This is
    /// neither its opaque owner nor authority to enter any later native phase.
    let selectedWriterPolicy: AnyManagedStructuralWriterPolicy?

    init(reference: UnifiedDocumentReference, ownerGeneration: UUID, engineStartedAt: String,
         networkID: String, capabilities: AnyStructuralCompleteWindowCapabilities,
         read: AnyTorahQuoteRead, pending: AnyStructuralCompleteRetainedInput?,
         richRead: AnyStructuralRichReadObservation? = nil,
         richCapabilities: AnyStructuralRichCapabilities? = nil,
         richPending: AnyStructuralRichRetainedInput? = nil,
         assetRead: AnyStructuralManagedAssetReferenceRead? = nil,
         assetAppendCapabilities: AnyStructuralManagedAssetAppendCapabilities? = nil,
         assetReferenceCapabilities: AnyStructuralManagedAssetReferenceCapabilities? = nil,
         assetPending: AnyStructuralManagedAssetRetainedInput? = nil,
         assetJournalInspected: Bool = false,
         selectedWriterPolicy: AnyManagedStructuralWriterPolicy? = nil) {
        self.reference = reference; self.ownerGeneration = ownerGeneration
        self.engineStartedAt = engineStartedAt; self.networkID = networkID
        self.capabilities = capabilities; self.read = read; self.pending = pending
        self.richRead = richRead; self.richCapabilities = richCapabilities; self.richPending = richPending
        self.assetRead = assetRead; self.assetAppendCapabilities = assetAppendCapabilities
        self.assetReferenceCapabilities = assetReferenceCapabilities; self.assetPending = assetPending
        self.assetJournalInspected = assetJournalInspected
        self.selectedWriterPolicy = selectedWriterPolicy
    }
}

/// Presentation/capture readiness for the explicit selected route only. These
/// pure checks never issue an owner, alter a capability or admit a Store. Each
/// operation still enters the original selected workspace and SDK family borrow.
enum ManagedAnyCompleteSelectedWriterEvidence {
    static func requireRoute(observed: AnyManagedStructuralWriterPolicy?,
                             selected: AnyManagedStructuralWriterPolicy?) throws {
        guard observed == selected, selected != .disabled else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }

    /// Called before the handoff's consumption state changes. A callback is
    /// supplied anew by the restoring caller; it is never retained in the ticket.
    /// Actual native owner admission happens independently in the later borrow.
    static func authorizeRestore(retained: AnyManagedStructuralWriterPolicy?,
        selected: AnyManagedStructuralWriterPolicy?,
        authorize: (@Sendable () async throws -> Void)?) async throws {
        try requireRoute(observed: retained, selected: selected)
        try Task.checkCancellation()
        if selected != nil {
            guard let authorize else { throw AnyStructuralEditorError.unqualifiedRuntime }
            try await authorize()
        } else if authorize != nil { throw AnyStructuralEditorError.unqualifiedRuntime }
        try Task.checkCancellation()
    }

    static func requireRead(_ observed: ManagedAnyCompleteReadObservation,
                            selected: AnyManagedStructuralWriterPolicy?) throws {
        try requireRoute(observed: observed.selectedWriterPolicy, selected: selected)
        guard let selected else { return } // Ordinary readiness stays unchanged.
        _ = try requireCapabilities(complete: observed.capabilities, rich: observed.richCapabilities,
            append: observed.assetAppendCapabilities, references: observed.assetReferenceCapabilities,
            selected: selected)
    }

    @discardableResult
    static func requireCapabilities(complete: AnyStructuralCompleteWindowCapabilities,
        rich: AnyStructuralRichCapabilities?, append: AnyStructuralManagedAssetAppendCapabilities?,
        references: AnyStructuralManagedAssetReferenceCapabilities?,
        selected: AnyManagedStructuralWriterPolicy) throws -> AnyManagedExperimentalStructuralCapabilities {
        let original = complete.original
        let declaration = try AnyManagedExperimentalStructuralCapabilities(original)
        guard selected == .experimentalV1, declaration.declared,
              declaration.policy == selected, declaration.admitted,
              declaration.contracts.contains(.keyboard),
              complete.serviceAvailable, complete.quoteReadServiceAvailable,
              !complete.originalRuntimeQualified, !complete.keyboardActivated,
              !complete.runtimeQualified, !complete.activated,
              original["activationContract"]?.string == AnyStructuralContract.activation,
              original["discoveryContract"]?.string == AnyStructuralContract.discovery,
              original["requiresExplicitEpoch"]?.bool == true,
              original["inverse"]?.bool == true else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
        // All family responses must be the same exact native capability DATA.
        // Missing family admission leaves that feature read-only; it cannot be
        // supplied by a different response or inferred from another feature.
        if let rich {
            guard !rich.runtimeQualified, !rich.activated,
                  try ManagedAnyCompleteEvidence.same(original, rich.original) else {
                throw AnyStructuralEditorError.unqualifiedRuntime
            }
        }
        if let append {
            guard !append.runtimeQualified, !append.activated,
                  try ManagedAnyCompleteEvidence.same(original, append.original) else {
                throw AnyStructuralEditorError.unqualifiedRuntime
            }
        }
        if let references {
            guard !references.runtimeQualified, !references.activated,
                  try ManagedAnyCompleteEvidence.same(original, references.original) else {
                throw AnyStructuralEditorError.unqualifiedRuntime
            }
        }
        return declaration
    }

    static func requireFamily(_ family: AnyManagedStructuralWriterContract,
        complete: AnyStructuralCompleteWindowCapabilities, rich: AnyStructuralRichCapabilities?,
        append: AnyStructuralManagedAssetAppendCapabilities?,
        references: AnyStructuralManagedAssetReferenceCapabilities?,
        selected: AnyManagedStructuralWriterPolicy) throws {
        let declaration = try requireCapabilities(complete: complete, rich: rich,
            append: append, references: references, selected: selected)
        guard declaration.contracts.contains(family) else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
        switch family {
        case .rich:
            guard rich?.serviceAvailable == true,
                  complete.original["completeRichReadContract"]?.string == AnyStructuralRichReadContract.contract,
                  complete.original["completeRichStyleContract"]?.string == AnyStructuralRichReadContract.styleContract,
                  complete.original["completeRichReadServiceAvailable"]?.bool == true else {
                throw AnyStructuralEditorError.unavailable
            }
        case .assetAppend:
            guard append?.serviceAvailable == true else { throw AnyStructuralEditorError.unavailable }
        case .assetReference:
            // The existing asset SDK entry requires append admission; a
            // reference phase also requires its own independent native family.
            guard declaration.contracts.contains(.assetAppend), append?.serviceAvailable == true,
                  references?.serviceAvailable == true else { throw AnyStructuralEditorError.unavailable }
        default: throw AnyStructuralEditorError.unavailable
        }
    }

    static func requireWriter(_ observed: ManagedAnyCompleteReadObservation,
        family: AnyManagedStructuralWriterContract, selected: AnyManagedStructuralWriterPolicy) throws {
        try requireRead(observed, selected: selected)
        switch family {
        case .rich:
            guard observed.richRead != nil else { throw AnyStructuralEditorError.unavailable }
        case .assetAppend, .assetReference:
            guard observed.assetRead != nil, observed.assetJournalInspected else {
                throw AnyStructuralEditorError.unavailable
            }
        default: throw AnyStructuralEditorError.unavailable
        }
        try requireFamily(family, complete: observed.capabilities, rich: observed.richCapabilities,
            append: observed.assetAppendCapabilities, references: observed.assetReferenceCapabilities,
            selected: selected)
    }
}

struct ManagedAnyCompleteWriteObservation: Sendable {
    let native: AnyStructuralCompleteOperationObservation
    let retained: AnyStructuralCompleteRetainedInput
    let current: ManagedAnyCompleteReadObservation?
}

struct ManagedAnyCompleteCapture: Sendable {
    let input: EditorCapturedTextInput
    let base: ManagedAnyCompleteReadObservation
    let revision: UInt64
    let action: AnyStructuralKeyboardAction

    func keyboardInput(objectID: String) throws -> AnyStructuralCompleteKeyboardInput {
        try .init(read: base.read, objectID: objectID, blockID: input.blockID,
            action: action, draft: input.value.text, selection: input.selection,
            revision: revision, isComposing: input.isComposing)
    }

    func publicDraft() throws -> AnyManagedCompleteEditorDraft {
        .init(base: base.read, nativeBlockID: input.blockID, text: input.value.text,
              originalMarks: try input.value.marks.serializedData(),
              selectionUTF16: input.selection, isComposing: input.isComposing, action: action, revision: revision)
    }
}

struct ManagedAnyCompletePending: Sendable {
    let request: AnyJSON
    let capture: ManagedAnyCompleteCapture?
    var retained: AnyStructuralCompleteRetainedInput?
    var observation: AnyStructuralCompleteOperationObservation?
    var richCapture: ManagedAnyCompleteRichCapture?
    var richRetained: AnyStructuralRichRetainedInput?
    var richObservation: AnyStructuralRichOperationObservation?
    var assetCapture: ManagedAnyCompleteAssetCapture?
    var assetRetained: AnyStructuralManagedAssetRetainedInput?
    var assetAppend: AnyStructuralManagedAssetAppendObservation?
    var assetReference: AnyStructuralManagedAssetReferenceObservation?

    var operationID: String? {
        [AnyStructuralRichContract.contract, AnyStructuralManagedAssetContract.append,
         AnyStructuralManagedAssetContract.reference].contains(request["Contract"]?.string ?? "")
            ? request["OperationID"]?.string : request["Request"]?["OperationID"]?.string
    }
}

enum ManagedAnyCompleteDispatch: Sendable {
    case deferred
    case unchanged(ManagedAnyCompleteCapture)
    case observed(ManagedAnyCompleteWriteObservation)
}

/// Pure identity/readback joins. These functions neither send nor observe an
/// ACK and cannot grant a capability. Live save delivery additionally requires
/// the provider's actual Store observation and current original owner.
enum ManagedAnyCompleteEvidence {
    static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }

    static func bytes(_ value: AnyJSON) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let data = try encoder.encode(value)
        guard data.count <= 16 << 20 else { throw AnyManagedCompleteEditorFailure.inputLimit }
        return data
    }

    static func same(_ a: AnyJSON, _ b: AnyJSON) throws -> Bool { try bytes(a) == bytes(b) }

    static func frontier(_ values: [String]) throws -> Set<Data> {
        let items = values.map { Data($0.utf8) }
        guard !items.isEmpty, items.count <= 32, Set(items).count == items.count else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        return Set(items)
    }

    static func sameBase(_ a: AnyTorahQuoteRead, _ b: AnyTorahQuoteRead) throws -> Bool {
        guard exact(a.editor.epochCID, b.editor.epochCID),
              exact(a.editor.seedCID, b.editor.seedCID),
              exact(a.editor.seedSHA256, b.editor.seedSHA256),
              exact(a.editor.projectionSHA256, b.editor.projectionSHA256) else { return false }
        return try frontier(a.editor.frontier) == frontier(b.editor.frontier)
    }

    static func requireWriter(_ value: AnyStructuralCompleteWindowCapabilities) throws {
        guard value.serviceAvailable, value.quoteReadServiceAvailable else {
            throw AnyStructuralEditorError.unavailable
        }
        guard value.originalRuntimeQualified, value.keyboardActivated,
              value.runtimeQualified, value.activated else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }

    static func validateVisibleInput(_ value: EditorCapturedTextInput, allowComposition: Bool) throws {
        guard value.value.text.utf8.count <= 65_536, !value.value.text.utf8.contains(0),
              value.selection.location >= 0, value.selection.length >= 0,
              value.selection.location <= value.value.text.utf16.count,
              value.selection.length <= value.value.text.utf16.count - value.selection.location,
              value.value.marks.marks.isEmpty, value.value.marks.unknownFields == .init() else {
            throw AnyManagedCompleteEditorFailure.unsupportedBody(value.blockID)
        }
        if value.isComposing {
            guard allowComposition else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
            return
        }
        _ = try AnyInlineMarkdown(literal: value.value.text).sourceRange(for: value.selection)
        let literal = AnyInlineMarkdown(value.value.text)
        guard literal.isEditable, exact(literal.display, value.value.text) else {
            throw AnyManagedCompleteEditorFailure.unsupportedBody(value.blockID)
        }
    }

    static func requireRetained(_ retained: AnyStructuralCompleteRetainedInput,
                                request: AnyJSON) throws {
        guard let operation = request["Request"]?["OperationID"]?.string,
              request["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
              request["Request"]?["Contract"]?.string == AnyStructuralContract.keyboard,
              request["Request"]?["Action"]?.string.flatMap(AnyStructuralKeyboardAction.init(rawValue:)) != nil,
              exact(operation, retained.operationID),
              try same(retained.request, request) else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
        if let proposal = retained.proposal {
            guard proposal["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
                  let echoed = proposal["Request"], try same(echoed, request),
                  let input = proposal["Input"]?["Input"],
                  proposal["Input"]?["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
                  input["Contract"]?.string == AnyStructuralContract.service,
                  input["Binding"]?["OperationID"]?.string == operation,
                  input["EpochCID"] == request["Request"]?["EpochCID"] else {
                throw AnyManagedCompleteEditorFailure.staleCapture
            }
        }
    }

    /// An actual signed/native-observed DATA record must join the same retained
    /// proposal and current native read. No synthetic transport envelope is made.
    static func requireRecordReadback(request: AnyJSON, proposal: AnyJSON,
                                      receipt: AnyJSON, read: AnyTorahQuoteRead,
                                      reference: UnifiedDocumentReference, focusID: String? = nil) throws -> String {
        guard request["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
              let keyboard = request["Request"],
              keyboard["Contract"]?.string == AnyStructuralContract.keyboard,
              let action = keyboard["Action"]?.string.flatMap(AnyStructuralKeyboardAction.init(rawValue:)),
              let operation = keyboard["OperationID"]?.string,
              proposal["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
              let echoed = proposal["Request"], try same(echoed, request),
              receipt["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
              let record = receipt["Record"], record["Contract"]?.string == AnyStructuralContract.service,
              record["NativeRecordObserved"]?.bool == true,
              let changeID = record["ChangeID"]?.string, !changeID.isEmpty,
              let binding = record["Binding"],
              binding["OperationID"]?.string == operation,
              binding["AccountID"]?.string.map({ exact($0, reference.scope.accountID) }) == true,
              binding["SpaceID"]?.string.map({ exact($0, reference.scope.spaceID) }) == true,
              binding["ObjectID"]?.string.map({ exact($0, reference.nativeObjectID) }) == true,
              let originalBinding = proposal["Input"]?["Input"]?["Binding"],
              try same(binding, originalBinding),
              record["EpochCID"] == keyboard["EpochCID"],
              record["SeedActivationCID"]?.string.map({ exact($0, read.editor.seedCID) }) == true,
              record["SeedSHA256"]?.string == read.editor.seedSHA256,
              let outcome = try read.editor.outcome(changeID),
              outcome["Status"]?.string == "applied-provisionally",
              try AnyStructuralKeyboardInput.matchesReadback(read.editor, request: keyboard,
                  focusID: action == .edit ? keyboard["BlockID"]?.string : focusID) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        return changeID
    }

    static func requireSaved(_ value: ManagedAnyCompleteWriteObservation,
                             request: AnyJSON, reference: UnifiedDocumentReference) throws
        -> (String, AnyJSON, AnyTorahQuoteRead) {
        try requireRetained(value.retained, request: request)
        guard value.native.phase == .verifiedProvisional,
              value.native.nativeFailure == nil, value.native.currentReadError == nil,
              exact(value.native.operationID, value.retained.operationID),
              let current = value.current, current.reference == reference,
              let nativeCurrent = value.native.current,
              try sameBase(current.read, nativeCurrent),
              let receipt = value.native.receipt, let proposal = value.retained.proposal else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        try requireWriter(current.capabilities)
        let changeID = try requireRecordReadback(request: request, proposal: proposal,
            receipt: receipt, read: current.read, reference: reference, focusID: value.native.focusID)
        guard value.native.historicalChangeID.map({ exact($0, changeID) }) == true,
              let expected = try current.read.editor.outcome(changeID),
              let observed = value.native.outcome, try same(expected, observed) else {
            throw AnyManagedCompleteEditorFailure.invalidSavedEvidence
        }
        return (changeID, receipt, current.read)
    }
}
#endif
