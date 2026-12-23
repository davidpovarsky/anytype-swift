import UIKit
import XCTest
@testable import Anytype

@MainActor
final class EditorTypeAheadTests: XCTestCase {
    /// Letters typed while Enter is running belong to the new row, in order, including further Enters.
    func testFastTypingAcrossSeveralEntersKeepsEveryKeyInItsRow() async throws {
        let editor = FakeEditor(splitDelay: .milliseconds(40))
        editor.press("abc\ndef\n\nghi\nj")
        try await editor.settle()
        XCTAssertEqual(editor.texts, ["abc", "def", "", "ghi", "j"])
    }

    func testBackspaceTypedDuringEnterDeletesOnlyWhatWasTypedAfterIt() async throws {
        let editor = FakeEditor(splitDelay: .milliseconds(40))
        editor.press("abc\nxy")
        editor.pressBackspace()
        editor.press("z")
        try await editor.settle()
        XCTAssertEqual(editor.texts, ["abc", "xz"])
    }

    /// "- " rewrites the row and puts the caret at its start, which used to erase the next letters
    /// or carry them down with every Enter.
    func testLettersTypedDuringListConversionStayInThatRow() async throws {
        let editor = FakeEditor(splitDelay: .milliseconds(40))
        editor.press("abc\n- def\nghi")
        try await editor.settle()
        XCTAssertEqual(editor.texts, ["abc", "def", "ghi"])
    }

    /// When the split fails there is no new row; the letters must still appear.
    func testFailedEnterReturnsTheHeldLettersToTheSameRow() async throws {
        let editor = FakeEditor(splitDelay: .milliseconds(40), splits: false)
        editor.press("abc\ndef")
        try await editor.settle()
        XCTAssertEqual(editor.texts, ["abcdef"])
    }

    func testCommandThatNeverReturnsDoesNotSwallowTyping() async throws {
        let typeAhead = EditorTypeAhead(focusTimeout: 0.05, commandTimeout: 0.1)
        let row = UITextView()
        row.text = "abc"
        _ = typeAhead.begin(in: row)
        XCTAssertTrue(typeAhead.hold("d", range: NSRange(location: 3, length: 0), in: row))
        try await Task.sleep(for: .milliseconds(400))
        XCTAssertEqual(row.text, "abcd")
        XCTAssertFalse(typeAhead.isHolding)
    }
}

/// Rows made of real text views, with an Enter that is as asynchronous as the native split.
@MainActor
private final class FakeEditor: NSObject, UITextViewDelegate {
    private let typeAhead = EditorTypeAhead(focusTimeout: 0.2)
    private let splitDelay: Duration
    private let splits: Bool
    private var rows = [UITextView()]
    private var current: UITextView

    init(splitDelay: Duration, splits: Bool = true) {
        self.splitDelay = splitDelay
        self.splits = splits
        current = rows[0]
        super.init()
        current.delegate = self
    }

    var texts: [String] { rows.map { $0.text } }

    func press(_ text: String) {
        for key in text { send(String(key), range: current.selectedRange) }
    }

    func pressBackspace() {
        let caret = current.selectedRange.location
        send("", range: NSRange(location: max(0, caret - 1), length: min(1, caret)))
    }

    func settle() async throws {
        for _ in 0..<100 where typeAhead.isHolding { try await Task.sleep(for: .milliseconds(20)) }
        XCTAssertFalse(typeAhead.isHolding)
    }

    private func send(_ text: String, range: NSRange) {
        guard textView(current, shouldChangeTextIn: range, replacementText: text) else { return }
        if text.isEmpty { current.deleteBackward() } else { current.insertText(text) }
    }

    private func convertToList(_ textView: UITextView) {
        let id = typeAhead.begin(in: textView)
        Task {
            try await Task.sleep(for: splitDelay)
            textView.text = ""
            textView.selectedRange = NSRange(location: 0, length: 0)
            typeAhead.finish(id, movesFocus: false)
        }
    }

    func textView(_ textView: UITextView, shouldChangeTextIn range: NSRange, replacementText text: String) -> Bool {
        if typeAhead.hold(text, range: range, in: textView) { return false }
        if text == " ", textView.text == "-" {
            convertToList(textView)
            return false
        }
        guard text == "\n" else { return true }
        let id = typeAhead.begin(in: textView)
        Task {
            try await Task.sleep(for: splitDelay)
            if splits {
                let row = UITextView()
                row.delegate = self
                rows.append(row)
                current = row
                typeAhead.didFocus(row)
            }
            typeAhead.finish(id, movesFocus: splits)
        }
        return false
    }
}
