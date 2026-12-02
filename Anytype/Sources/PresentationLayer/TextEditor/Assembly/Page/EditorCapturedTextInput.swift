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
