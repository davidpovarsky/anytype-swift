import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Explicit admission over the complete quote-aware window. The inner Group
/// stays original v2; this value never grants a native writer lease.
public enum AnyStructuralCompleteWindowContract {
    public static let contract = "pinkha-structural-editor-complete-window-v1"
    public static let groupGrammar = AnyStructuralContract.grammar
    public static let readGrammar = AnyTorahQuoteContract.contract

    static let proposalRole = "complete-window"
    static let observationRoles: Set<String> = ["complete/prepare", "complete/commit", "complete/status"]
}

/// A captured service declaration, separate from execution qualification and
/// activation. Missing or unrecognized fields throw; they never select v2.
public struct AnyStructuralCompleteWindowCapabilities: Sendable {
    public let serviceAvailable: Bool
    public let runtimeQualified: Bool
    public let activated: Bool
    public let originalRuntimeQualified: Bool
    public let keyboardActivated: Bool
    public let quoteReadServiceAvailable: Bool
    public let original: AnyJSON

    init(_ value: AnyJSON) throws {
        guard value["contract"]?.string == AnyStructuralContract.transport,
              value["serviceContract"]?.string == AnyStructuralContract.service,
              value["groupGrammar"]?.string == AnyStructuralContract.grammar,
              value["keyboardContract"]?.string == AnyStructuralContract.keyboard,
              value["completeWindowContract"]?.string == AnyStructuralCompleteWindowContract.contract,
              value["completeWindowGroupGrammar"]?.string == AnyStructuralCompleteWindowContract.groupGrammar,
              value["completeWindowReadGrammar"]?.string == AnyStructuralCompleteWindowContract.readGrammar,
              value["torahQuoteContract"]?.string == AnyTorahQuoteContract.contract,
              value["torahQuoteGrammar"]?.string == AnyTorahQuoteContract.contract,
              value["torahQuoteRuntimeQualified"]?.bool != nil,
              value["torahQuoteActivated"]?.bool != nil,
              let available = value["completeWindowServiceAvailable"]?.bool,
              let qualified = value["completeWindowRuntimeQualified"]?.bool,
              let activated = value["completeWindowActivated"]?.bool,
              let originalQualified = value["runtimeQualified"]?.bool,
              let keyboard = value["keyboardActivated"]?.bool,
              let quoteRead = value["torahQuoteServiceAvailable"]?.bool else {
            throw AnyStructuralEditorError.unavailable
        }
        serviceAvailable = available; runtimeQualified = qualified; self.activated = activated
        originalRuntimeQualified = originalQualified; keyboardActivated = keyboard
        quoteReadServiceAvailable = quoteRead; original = value
    }

    func requireService() throws {
        guard serviceAvailable, quoteReadServiceAvailable else { throw AnyStructuralEditorError.unavailable }
    }

    func requireMutation() throws {
        try requireService()
        guard originalRuntimeQualified, keyboardActivated, runtimeQualified, activated else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }
}

/// Reuses the original visible-input/scalar/IME/markup validation. Native
/// capture and preparation independently verify whole rows, quote ownership,
/// current ACL and the complete causal window. No Group is constructed here.
public struct AnyStructuralCompleteKeyboardInput: Sendable {
    public let original: AnyStructuralKeyboardInput
    public let request: AnyJSON
    public var operationID: String { original.operationID }

    public init(read: AnyTorahQuoteRead, objectID: String, blockID: String,
                action: AnyStructuralKeyboardAction, draft: String, selection: NSRange,
                previousDraft: String? = nil, revision: UInt64, isComposing: Bool) throws {
        guard read.editor.original["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true,
              let block = read.editor.block(blockID) else { throw AnyStructuralEditorError.wrongScope }
        if action == .edit {
            guard block.type == "paragraph" || block.type == "quote" else {
                throw AnyStructuralEditorError.unsupportedSelection("complete-window body type")
            }
        } else {
            guard block.type == "paragraph" else {
                throw AnyStructuralEditorError.unsupportedSelection("complete-window paragraph gesture")
            }
            if action == .backspace {
                guard let index = read.editor.blocks.firstIndex(where: { AnyStructuralContract.exact($0.id, blockID) }),
                      index > 0, read.editor.blocks[index - 1].type == "paragraph" else {
                    throw AnyStructuralEditorError.unsupportedSelection("complete-window paragraph boundary")
                }
            }
        }
        original = try .init(read: read.editor, objectID: objectID, blockID: blockID,
                             action: action, draft: draft, selection: selection,
                             previousDraft: previousDraft, revision: revision, isComposing: isComposing)
        request = .object(["Contract": .string(AnyStructuralCompleteWindowContract.contract),
                           "Request": original.request])
    }
}

/// Original protected journal DATA. The full native proposal is retained once;
/// its Input is the exact immutable request sent to prepare/commit/status.
public struct AnyStructuralCompleteRetainedInput: Sendable {
    public let operationID: String
    public let request: AnyJSON
    public let proposal: AnyJSON?
    public let state: String
    public let nativeObservations: [AnyJSON]
}

public enum AnyStructuralCompleteOperationPhase: String, Sendable {
    case captured, prepared, pending, verifiedProvisional, conflict, refusedBeforePrepare
}

/// The small historical receipt and the current complete window have separate
/// meanings. A missing/unavailable current read leaves the historical receipt
/// retained. Neither phase nor a signed record denotes a remote/global ACK.
public struct AnyStructuralCompleteOperationObservation: Sendable {
    public let operationID: String
    public let receipt: AnyJSON?
    public let historicalChangeID: String?
    public let phase: AnyStructuralCompleteOperationPhase
    public let current: AnyTorahQuoteRead?
    public let outcome: AnyJSON?
    public let focusID: String?
    public let focusUTF16: Int?
    public let nativeFailure: AnyJSON?
    public let currentReadError: (any Error)?
}
