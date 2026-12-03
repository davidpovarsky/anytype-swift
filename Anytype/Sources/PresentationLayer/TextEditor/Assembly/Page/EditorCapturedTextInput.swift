import Foundation
import Services
import UIKit

/// Captured in UIKit's accepted-input turn. Selection is measured in the actual
/// visible UTF-16 buffer; composition is never inferred after a queued await.
struct EditorCapturedTextInput: Sendable {
    let contextID: String
    let blockID: String
    let value: MiddlewareString
    let selection: NSRange
    let isComposing: Bool

    @MainActor
    static func capture(contextID: String, blockID: String, textView: UITextView) -> Self {
        .init(contextID: contextID, blockID: blockID,
              value: AttributedTextConverter.asMiddleware(attributedText: textView.attributedText),
              selection: textView.selectedRange, isComposing: textView.markedTextRange != nil)
    }
}

/// A structural key observed before UIKit changes the buffer. The value owns
/// no native ID or authority; native capture still validates the complete base.
struct EditorCapturedKeyboardInput: Sendable {
    enum Action: Sendable, Equatable { case returnKey, backspace }
    let input: EditorCapturedTextInput
    let action: Action

    @MainActor
    static func capture(contextID: String, blockID: String,
                        action: CustomTextView.KeyboardAction, textView: UITextView) throws -> Self {
        let input = EditorCapturedTextInput.capture(
            contextID: contextID, blockID: blockID, textView: textView)
        let capturedAction: Action
        switch action {
        case .enterForEmpty:
            guard input.value.text.isEmpty, input.selection == NSRange(location: 0, length: 0) else {
                throw EditorDocumentWriteError.rejected(.documentChanged)
            }
            capturedAction = .returnKey
        case .enterAtTheBegining:
            guard input.selection.location == 0 else {
                throw EditorDocumentWriteError.rejected(.documentChanged)
            }
            capturedAction = .returnKey
        case let .enterInside(text, range), let .enterAtTheEnd(text, range):
            guard text.string.utf8.elementsEqual(input.value.text.utf8), range == input.selection else {
                throw EditorDocumentWriteError.rejected(.documentChanged)
            }
            capturedAction = .returnKey
        case .delete:
            guard input.selection == NSRange(location: 0, length: 0) else {
                throw EditorDocumentWriteError.rejected(.documentChanged)
            }
            capturedAction = .backspace
        }
        return .init(input: input, action: capturedAction)
    }
}

/// A typed adapter can retain a richer native intent without changing the
/// legacy text service. The closure borrows no native Store or journal.
@MainActor
struct EditorCapturedTextSubmission {
    let input: EditorCapturedTextInput
    let perform: @MainActor () async throws -> Bool

    func dispatchAcceptedInput() async throws -> Bool {
        // The native adapter is not entered for an ACTUAL marked UIKit buffer.
        guard !input.isComposing else { return false }
        return try await perform()
    }
}

@MainActor
protocol EditorCapturedTextInputHandling: EditorLocalTextDraftReceiving {
    func captureAcceptedText(_ input: EditorCapturedTextInput) throws -> EditorCapturedTextSubmission
    func captureKeyboardAction(_ input: EditorCapturedKeyboardInput) throws -> EditorCapturedTextSubmission
    func setVerifiedKeyboardFocus(_ handler: @escaping @MainActor (String, NSRange) -> Void)
    func trackAcceptedTextTask(_ task: Task<Void, any Error>)
    func permitsAcceptedText(contextID: String, blockID: String) -> Bool
    func refuseTextAction(_ action: String)
}

/// Presentation restriction only. It can narrow a row's original UI admission;
/// it does not replace the document owner or grant native writer authority.
@MainActor
protocol EditorTextRowReadOnlyProviding: AnyObject {
    func isTextRowReadOnly(_ blockID: String) -> Bool
}

/// A command selected by the original UI. These values contain no native
/// request/Group, caller-provided receipt, writer lease or new block identifier.
enum EditorCapturedRichCommand: Sendable {
    case format(MarkupType)
    case style(BlockText.Style)
    case checked(Bool)
    case alignment(LayoutAlignment)
    case insertParagraph
    case move(targetContextID: String, targetID: String, position: BlockPosition)
    case remove
}

@MainActor
struct EditorCapturedRichSubmission {
    let contextID: String
    let blockID: String
    let perform: @MainActor () async throws -> Bool
}

/// Optional route used only by the explicitly selected original rich mount.
/// Nil/default callers keep the original services and callback behavior.
@MainActor
protocol EditorCapturedRichCommandHandling: AnyObject {
    var usesCapturedRichCommands: Bool { get }
    func permitsRichCommand(_ command: EditorCapturedRichCommand, blockIDs: [String]) -> Bool
    func captureRichCommand(_ command: EditorCapturedRichCommand, blockIDs: [String],
                            visibleInput: EditorCapturedTextInput?) throws -> EditorCapturedRichSubmission
    func trackRichCommandTask(_ task: Task<Void, any Error>)
    func refuseRichCommand(_ action: String)
}

/// The accessory invokes this synchronously in its real UITextView action turn;
/// the original row queue, not a later Task, receives the immutable submission.
@MainActor
protocol EditorCapturedRichAccessoryHandling: AnyObject {
    var usesCapturedRichAccessory: Bool { get }
    func permitsCapturedRichMarkup(_ markup: MarkupType) -> Bool
    func enqueueCapturedRichMarkup(_ markup: MarkupType, textView: UITextView)
    func refuseCapturedRichAccessory(_ action: String)
}
