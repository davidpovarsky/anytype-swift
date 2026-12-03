import AnytypeCore
import UIKit
import Services

extension TextBlockContentView: CustomTextViewDelegate {

    func shouldPaste(range: NSRange) -> Bool {
        actions?.shouldPaste(range, textView.textView) ?? true
    }

    func copy(range: NSRange) {
        actions?.copy(range)
    }
    
    func cut(range: NSRange) {
        actions?.cut(range)
    }

    func changeFirstResponderState(_ change: CustomTextViewFirstResponderChange) {
        switch change {
        case .become:
            actions?.becomeFirstResponder()
        case .resign:
            actions?.resignFirstResponder()
        }
    }
    
    func willBeginEditing() {
        actions?.textViewWillBeginEditing(textView.textView)
    }

    func didBeginEditing() {
        didTakeNativeFocus()
        actions?.textViewDidBeginEditing(textView.textView)
        // Direct native taps do not pass through the editor's programmatic setFocus.
        if textView.textView.textStorage.length == 0 {
            PinkhaTextDirectionUIKitAdapter.prepareForEditing(in: textView.textView)
        }
    }
    
    func didEndEditing() {
        actions?.textViewDidEndEditing(textView.textView)
    }

    func textViewDidChangeText(_ textView: UITextView) {
        actions?.textViewDidChangeText(textView)
        refreshParagraphDirection()

        if textView.isLayoutNeeded {
            heightDidChanged?()
            actions?.textBlockSetNeedsLayout(textView)
        }
    }
    
    func keyboardAction(_ action: CustomTextView.KeyboardAction) {
        actions?.handleKeyboardAction(action, textView.textView)
    }

    func escalateToBlockSelection() {
        actions?.escalateToBlockSelection()
    }
    
    func showObject(objectId: String) {
        actions?.showObject(objectId)
    }
    
    func openURL(_ url: URL) {
        actions?.openURL(url)
    }
    
    func changeCaretPosition(_ range: NSRange) {
        actions?.textViewDidChangeCaretPosition(textView.textView, range)
    }
    
    func shouldChangeText(range: NSRange, replacementText: String) -> Bool {
        // UIKit may restore keyboard typing attributes after focus. Re-establish only
        // an empty row's presentation defaults at the actual insertion boundary.
        if textView.textView.textStorage.length == 0 {
            PinkhaTextDirectionUIKitAdapter.prepareForEditing(in: textView.textView)
        }
        let accepted = actions?.textViewShouldReplaceText(textView.textView, replacementText, range) ?? false
        if accepted {
            PinkhaStage1AcceptanceDiagnostics.recordAcceptedInsertion(
                in: textView.textView, range: range, replacement: replacementText
            )
        }
        return accepted
    }
}
