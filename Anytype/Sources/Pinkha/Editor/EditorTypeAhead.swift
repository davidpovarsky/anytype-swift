import UIKit

/// Keeps what is typed while Enter, a merging Backspace or a markdown shortcut is still running,
/// then types it into the row that ends up with the caret.
///
/// The split is asynchronous. Without this, letters typed in between land in the old row, and our
/// check that the row did not change since Enter was pressed cancels the Enter itself.
/// One instance per editor: the keys move from one row's handler to another's.
@MainActor
final class EditorTypeAhead {
    private enum Key {
        case insert(String)
        case deleteBackward
    }

    private(set) var isHolding = false
    private var keys: [Key] = []
    private var command = UUID()
    private var isCommandRunning = false
    private weak var source: UITextView?
    private weak var focused: UITextView?

    private let focusTimeout: TimeInterval
    private let commandTimeout: TimeInterval

    init(focusTimeout: TimeInterval = 1, commandTimeout: TimeInterval = 3) {
        self.focusTimeout = focusTimeout
        self.commandTimeout = commandTimeout
    }

    func begin(in textView: UITextView) -> UUID {
        command = UUID()
        source = textView
        focused = textView
        isCommandRunning = true
        isHolding = true
        // A command that never returns must not swallow the keyboard.
        release(command, after: commandTimeout)
        return command
    }

    /// True when the key was taken and UIKit must not apply it.
    func hold(_ text: String, range: NSRange, in textView: UITextView) -> Bool {
        guard isHolding, !Self.composes(textView) else { return false }
        if text.isEmpty {
            keys.append(.deleteBackward)
        } else if range.length == 0 || range == textView.selectedRange {
            keys.append(.insert(text))
        }
        // Anything else is autocorrection of a word in the row being left; dropping it loses no typing.
        return true
    }

    func finish(_ id: UUID, movesFocus: Bool) {
        guard id == command, isHolding else { return }
        isCommandRunning = false
        if !movesFocus || focused !== source {
            release(id, after: 0)
        } else {
            release(id, after: focusTimeout)
        }
    }

    func didFocus(_ textView: UITextView) {
        focused = textView
        guard isHolding, !isCommandRunning, textView !== source else { return }
        release(command, after: 0)
    }

    private func release(_ id: UUID, after delay: TimeInterval) {
        // Even without a delay this waits for the next turn: the caret is placed after focus arrives.
        DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self] in
            guard let self, isHolding, command == id else { return }
            replay()
        }
    }

    private func replay() {
        isHolding = false
        isCommandRunning = false
        while !isHolding, !keys.isEmpty {
            guard let textView = focused ?? source else {
                keys.removeAll()
                return
            }
            // A held Enter starts the next command, and the remaining keys wait for that one.
            type(keys.removeFirst(), in: textView)
        }
    }

    /// Programmatic edits skip shouldChangeTextIn, where Enter, Backspace and markdown are handled.
    private func type(_ key: Key, in textView: UITextView) {
        switch key {
        case .insert(let text):
            guard allows(text, range: textView.selectedRange, in: textView) else { return }
            textView.insertText(text)
        case .deleteBackward:
            var range = textView.selectedRange
            if range.length == 0, range.location > 0 {
                range = (textView.text as NSString).rangeOfComposedCharacterSequence(at: range.location - 1)
            }
            guard allows("", range: range, in: textView) else { return }
            textView.deleteBackward()
        }
    }

    private func allows(_ text: String, range: NSRange, in textView: UITextView) -> Bool {
        textView.delegate?.textView?(textView, shouldChangeTextIn: range, replacementText: text) ?? true
    }

    /// These keyboards build a character out of several keys inside the text view itself.
    private static func composes(_ textView: UITextView) -> Bool {
        if textView.markedTextRange != nil { return true }
        guard let language = textView.textInputMode?.primaryLanguage else { return false }
        return ["zh", "ja", "ko"].contains { language.hasPrefix($0) }
    }
}
