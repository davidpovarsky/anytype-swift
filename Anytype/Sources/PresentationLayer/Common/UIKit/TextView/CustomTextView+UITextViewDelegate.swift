import UIKit
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
import PinkhaKit
#endif

extension CustomTextView: UITextViewDelegate {    
    func textView(_ textView: UITextView, shouldChangeTextIn range: NSRange, replacementText text: String) -> Bool {
        guard let delegate = delegate else { return true }
        
        let range = textView.attributedText.rangeWithoutMention(range)
        let keyAction = CustomTextView.KeyboardAction
            .build(attributedText: textView.attributedText, range: range, replacement: text)

        if let keyAction = keyAction {
            delegate.keyboardAction(keyAction)
            return false
        } else {
            return delegate.shouldChangeText(range: range, replacementText: text)
        }
    }

    func textViewDidChangeSelection(_ textView: UITextView) {
        (textView as? TextViewWithPlaceholder)?.trackSelectionAnchor()
        if textView.isFirstResponder {
            delegate?.changeCaretPosition(textView.selectedRange)
            // The caret callback can restore host styling; resolve empty defaults
            // after it, at UIKit's documented typing-attribute reset boundary.
            PinkhaTextDirectionUIKitAdapter.restoreAfterNativeSelection(in: textView)
        }
    }

    func textViewShouldBeginEditing(_ textView: UITextView) -> Bool {
        PinkhaStage1AcceptanceDiagnostics.recordNativeFocus(.shouldBeginEntered, in: textView)
        delegate?.willBeginEditing()
        PinkhaStage1AcceptanceDiagnostics.recordNativeFocus(.shouldBeginAllowed, in: textView)
        return true
    }

    func textViewDidBeginEditing(_ textView: UITextView) {
        PinkhaStage1AcceptanceDiagnostics.recordNativeFocus(.delegateDidBegin, in: textView)
        delegate?.didBeginEditing()
    }

    func textViewDidChange(_ textView: UITextView) {
        delegate?.textViewDidChangeText(textView)
    }
    
    func textView(
        _ textView: UITextView,
        shouldInteractWith URL: URL,
        in characterRange: NSRange,
        interaction: UITextItemInteraction
    ) -> Bool {
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
        if PinkhaSemanticTextAnchor.isReservedMarkerURL(URL) {
            // Match ordinary link navigation: UIKit may also invoke a link
            // while a double tap is acquiring editing focus. Editing the
            // anchored text must not reopen its source sheet; the explicit
            // selected-text menu remains available while editing.
            if !textView.isFirstResponder && interaction == .invokeDefaultAction {
                (textView as? TextViewWithPlaceholder)?.pinkhaSemanticAnchorOpenURL?(URL)
            }
            return false
        }
#endif
        if !textView.isFirstResponder && interaction == .invokeDefaultAction {
            delegate?.openURL(URL)
        }
        return false
    }
    
    func textViewDidEndEditing(_ textView: UITextView) {
        PinkhaStage1AcceptanceDiagnostics.recordNativeFocus(.delegateDidEnd, in: textView)
        delegate?.didEndEditing()
    }

    func textView(_ textView: UITextView, willPresentEditMenuWith animator: any UIEditMenuInteractionAnimating) {
        (textView as? TextViewWithPlaceholder)?.editMenuWillPresent()
    }

    func textView(_ textView: UITextView, willDismissEditMenuWith animator: any UIEditMenuInteractionAnimating) {
        (textView as? TextViewWithPlaceholder)?.editMenuWillDismiss(with: animator)
    }

    func textView(_ textView: UITextView, editMenuForTextIn range: NSRange, suggestedActions: [UIMenuElement]) -> UIMenu? {
        // Keep only standard edit menu to avoid iOS 26 floating issue with "more" button
        let standardEdit = suggestedActions.first { ($0 as? UIMenu)?.identifier == .standardEdit }
        let ordinaryActions = standardEdit.map { [$0] } ?? suggestedActions
        var additionalActions: [UIMenuElement] = []
        if let share = PinkhaSelectionMenu.action(textView: textView, range: range) {
            additionalActions.append(share)
        }
        if let action = PinkhaMiniAppsEntry.selectionAction(textView: textView, range: range) {
            additionalActions.append(action)
        }
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
        if let action = (textView as? TextViewWithPlaceholder)?.pinkhaSemanticAnchorAction?(range) {
            additionalActions.append(action)
        }
#endif
        return UIMenu(children: ordinaryActions + (additionalActions.isEmpty ? [] :
            [UIMenu(options: .displayInline, children: additionalActions)]))
    }
}
