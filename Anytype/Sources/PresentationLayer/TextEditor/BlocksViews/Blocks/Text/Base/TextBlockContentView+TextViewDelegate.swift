import AnytypeCore
import PinkhaKit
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
        // The engine does the cutting, without should-change, and may refuse.
        if isWholeTitle(range) { titleReplacement = .cutting }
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
        placeReplacedTitle(editingEnded: true)
    }

    func textViewDidChangeText(_ textView: UITextView) {
        actions?.textViewDidChangeText(textView)
        refreshParagraphDirection()
        placeReplacedTitle(editingEnded: false)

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
            if titleReplacement == .cutting {
                titleReplacement = textView.textView.textStorage.length == 0 ? .waiting : .none
            }
            if isWholeTitle(range) { titleReplacement = .waiting }
            PinkhaStage1AcceptanceDiagnostics.recordAcceptedInsertion(
                in: textView.textView, range: range, replacement: replacementText
            )
        }
        return accepted
    }

    private func isWholeTitle(_ range: NSRange) -> Bool {
        let input = textView.textView
        return input.textStorage.length > 0
            && range == NSRange(location: 0, length: input.textStorage.length)
            && PinkhaTextDirectionUIKitAdapter.isTitle(input)
    }

    /// Alignment is otherwise applied only when the row is displayed again, so an English
    /// title replaced by a Hebrew one stayed on the left until the page was reopened.
    /// A Hebrew first letter decides at once. Other text waits for a whole word, because
    /// language detection on a single letter only guesses, and is settled when editing ends.
    private func placeReplacedTitle(editingEnded: Bool) {
        let input = textView.textView
        guard titleReplacement != .none, input.markedTextRange == nil else { return }
        let text = input.text ?? ""
        if editingEnded {
            titleReplacement = .none
        } else if titleReplacement != .waiting {
            return
        } else if PinkhaWritingDirectionPolicy.beginsWithHebrewLetter(text) {
            titleReplacement = .none
        } else {
            guard let letter = text.firstIndex(where: \.isLetter),
                  text[letter...].contains(where: \.isWhitespace) else { return }
            titleReplacement = .placed
        }
        PinkhaTextDirectionUIKitAdapter.refreshAfterAttachment(in: input)
    }
}
