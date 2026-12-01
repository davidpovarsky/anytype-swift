#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import Services
import UIKit
import XCTest
@testable import PinkhaAnyOriginalEditor

/// Exercises the actual original CodeBlockView/UITextView boundary. These
/// fixtures do not claim a native write or a complete editor UI journey.
@MainActor
final class ManagedAnyCodeRowTests: XCTestCase {
    func testPreparedCodeRowCapturesLiteralInputAndPreservesPendingTextAndSelection() throws {
        let view = CodeBlockView(frame: CGRect(x: 0, y: 0, width: 600, height: 180))
        var captured: [String] = []
        var pending = false
        var ordinaryCalls = 0
        var errors: [any Error] = []
        let policy = CodeBlockContentConfiguration.PreparedLiteralText(
            blockID: "native-code",
            validateLiteral: { _ = try ManagedAnyCodeTextProjection.capture(literalText: $0) },
            validateUserInput: { _ = try ManagedAnyCodeTextProjection.capture(literalText: $0) },
            acceptInput: { text, _ in captured.append(text); pending = true },
            hasPendingInput: { pending }, reportError: { errors.append($0) })
        let initial = "let value = 1"
        view.update(with: configuration(initial, policy: policy, ordinary: { ordinaryCalls += 1 }))
        let textView = try XCTUnwrap(findTextView(in: view))
        let changed = "const value = \"שלום 😀\";\n// **literal** `tick` e\u{301}"
        XCTAssertTrue(view.textView(textView,
            shouldChangeTextIn: NSRange(location: 0, length: initial.utf16.count),
            replacementText: changed))
        // Highlighter/display attributes never become native content marks.
        textView.attributedText = NSAttributedString(string: changed,
            attributes: [.font: UIFont.boldSystemFont(ofSize: 17), .foregroundColor: UIColor.red])
        textView.selectedRange = NSRange(location: 8, length: 0)
        view.textViewDidChange(textView)
        XCTAssertEqual(captured.map { Data($0.utf8) }, [Data(changed.utf8)],
                       "The accepted literal is captured synchronously in the delegate turn")
        XCTAssertEqual(ordinaryCalls, 0)

        view.update(with: configuration(initial, policy: policy, ordinary: { ordinaryCalls += 1 }))
        XCTAssertEqual(Data(textView.text.utf8), Data(changed.utf8))
        XCTAssertEqual(textView.selectedRange, NSRange(location: 8, length: 0))
        XCTAssertEqual(captured.count, 1, "A native refresh is not an input callback")
        pending = false
        view.update(with: configuration(changed, policy: policy, ordinary: { ordinaryCalls += 1 }))
        XCTAssertEqual(textView.selectedRange, NSRange(location: 8, length: 0))
        XCTAssertTrue(errors.isEmpty)

        // The ordinary original row still invokes its original attributed route.
        view.update(with: configuration(initial, policy: nil, ordinary: { ordinaryCalls += 1 }))
        view.textViewDidChange(textView)
        XCTAssertEqual(ordinaryCalls, 1)
    }

    func testCodeInputRejectsBoundsBeforeAssignmentAndKeepsPriorDraftOnInvalidReplacement() throws {
        let view = CodeBlockView(frame: CGRect(x: 0, y: 0, width: 600, height: 180))
        var errors: [any Error] = []
        var accepted = 0
        let policy = CodeBlockContentConfiguration.PreparedLiteralText(
            blockID: "native-code",
            validateLiteral: { _ = try ManagedAnyCodeTextProjection.capture(literalText: $0) },
            validateUserInput: { _ = try ManagedAnyCodeTextProjection.capture(literalText: $0) },
            acceptInput: { _, _ in accepted += 1 },
            hasPendingInput: { false }, reportError: { errors.append($0) })
        let original = "שלום 😀\nlet exact = true"
        view.update(with: configuration(original, policy: policy))
        let textView = try XCTUnwrap(findTextView(in: view))
        textView.selectedRange = NSRange(location: 2, length: 0)
        view.textViewDidChangeSelection(textView)
        let whole = NSRange(location: 0, length: original.utf16.count)
        // A numeric UTF-16 range can still split the emoji surrogate pair.
        // Reject it before NSString can repair malformed text with U+FFFD.
        let emoji = (original as NSString).range(of: "😀")
        XCTAssertFalse(view.textView(textView,
            shouldChangeTextIn: NSRange(location: emoji.location + 1, length: 0),
            replacementText: "x"))
        XCTAssertFalse(view.textView(textView,
            shouldChangeTextIn: NSRange(location: emoji.location, length: 1),
            replacementText: "x"))
        XCTAssertEqual(Data(textView.text.utf8), Data(original.utf8))
        XCTAssertEqual(textView.selectedRange, NSRange(location: 2, length: 0))
        XCTAssertFalse(view.textView(textView, shouldChangeTextIn: whole,
            replacementText: String(repeating: "א", count: 32_769)))
        XCTAssertFalse(view.textView(textView, shouldChangeTextIn: whole,
            replacementText: "a\u{0000}b"))
        XCTAssertEqual(Data(textView.text.utf8), Data(original.utf8))
        XCTAssertEqual(textView.selectedRange, NSRange(location: 2, length: 0))

        view.update(with: configuration("invalid\u{0000}replacement", policy: policy))
        XCTAssertEqual(Data(textView.text.utf8), Data(original.utf8))
        XCTAssertEqual(textView.selectedRange, NSRange(location: 2, length: 0))
        XCTAssertEqual(accepted, 0)
        XCTAssertEqual(errors.count, 3)

        // A bypassed external delegate call also cannot submit or replace the
        // retained valid text with a value the model cannot safely retain.
        view.update(with: configuration(original, policy: policy))
        textView.text = "external\u{0000}value"
        view.textViewDidChange(textView)
        XCTAssertEqual(Data(textView.text.utf8), Data(original.utf8))
        XCTAssertEqual(accepted, 0)
        XCTAssertEqual(errors.count, 4)
    }

    private func configuration(_ text: String,
        policy: CodeBlockContentConfiguration.PreparedLiteralText?,
        ordinary: @escaping () -> Void = {}) -> CodeBlockContentConfiguration {
        .init(content: .plain(text, contentType: .code),
              anytypeText: UIKitAnytypeText(text: text, style: .codeBlock, lineBreakModel: .byWordWrapping),
              backgroundColor: nil, codeLanguage: .swift,
              actions: .init(becomeFirstResponder: {}, textDidChange: { _ in ordinary() },
                             showCodeSelection: {}, textBlockSetNeedsLayout: {}),
              preparedLiteralText: policy)
    }

    private func findTextView(in view: UIView) -> UITextView? {
        if let text = view as? UITextView { return text }
        for child in view.subviews {
            if let found = findTextView(in: child) { return found }
        }
        return nil
    }
}
#endif
