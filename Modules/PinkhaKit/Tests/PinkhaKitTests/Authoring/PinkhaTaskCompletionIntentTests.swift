import XCTest
@testable import PinkhaKit

final class PinkhaTaskCompletionIntentTests: XCTestCase {
    func testCompleteAndReopenKeepTheExplicitCapturedValue() throws {
        let open = snapshot(checked: false)
        let completed = snapshot(checked: true)
        let complete = try PinkhaTaskCompletionIntent(expected: open, checked: true)
        let reopen = try PinkhaTaskCompletionIntent(expected: completed, checked: false)
        XCTAssertEqual(try complete.decision(current: open), .submit(checked: true))
        XCTAssertEqual(try reopen.decision(current: completed), .submit(checked: false))
        XCTAssertEqual(complete.expected, open)
        XCTAssertEqual(reopen.expected, completed)
    }

    func testNewerDesiredStateDoesNotInvertOrDispatchAgain() throws {
        let complete = try PinkhaTaskCompletionIntent(expected: snapshot(checked: false), checked: true)
        let reopen = try PinkhaTaskCompletionIntent(expected: snapshot(checked: true), checked: false)
        for _ in 0..<3 {
            XCTAssertEqual(try complete.decision(current: snapshot(checked: true)), .alreadyMatches)
            XCTAssertEqual(try reopen.decision(current: snapshot(checked: false)), .alreadyMatches)
        }
    }

    func testAlreadySatisfiedCaptureCannotReverseANewerNativeState() throws {
        for checked in [false, true] {
            let intent = try PinkhaTaskCompletionIntent(expected: snapshot(checked: checked), checked: checked)
            XCTAssertEqual(try intent.decision(current: snapshot(checked: checked)), .alreadyMatches)
            XCTAssertThrowsError(try intent.decision(current: snapshot(checked: !checked))) {
                XCTAssertEqual($0 as? PinkhaTaskCompletionIntent.Failure, .changedState)
            }
        }
    }

    func testScopeBlockAndContentMustMatchBeforeAlreadyDesiredNoOp() throws {
        let expected = snapshot(checked: false)
        let intent = try PinkhaTaskCompletionIntent(expected: expected, checked: true)
        let changed = [
            snapshot(spaceID: "other-space", checked: true),
            snapshot(objectID: "other-document", checked: true),
            snapshot(blockID: "other-block", checked: true),
            snapshot(text: "Renamed task", checked: true),
            snapshot(spaceID: "", checked: true),
            snapshot(objectID: "", checked: true),
            snapshot(blockID: "", checked: true)
        ]
        for current in changed {
            XCTAssertThrowsError(try intent.decision(current: current)) {
                XCTAssertEqual($0 as? PinkhaTaskCompletionIntent.Failure, .changedTask)
            }
        }
    }

    func testCanonicalEquivalentScopeIdentityAndTextRemainByteDistinct() throws {
        let composed = "é", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let expected = snapshot(spaceID: composed, objectID: composed,
                                blockID: composed, text: composed, checked: false)
        let intent = try PinkhaTaskCompletionIntent(expected: expected, checked: true)
        let changed = [
            snapshot(spaceID: decomposed, objectID: composed, blockID: composed, text: composed, checked: true),
            snapshot(spaceID: composed, objectID: decomposed, blockID: composed, text: composed, checked: true),
            snapshot(spaceID: composed, objectID: composed, blockID: decomposed, text: composed, checked: true),
            snapshot(spaceID: composed, objectID: composed, blockID: composed, text: decomposed, checked: true)
        ]
        for current in changed {
            let sameState = PinkhaTaskCompletionIntent.Snapshot(
                spaceID: current.spaceID, objectID: current.objectID, blockID: current.blockID,
                text: current.text, isChecked: expected.isChecked)
            XCTAssertNotEqual(expected, sameState)
            XCTAssertThrowsError(try intent.decision(current: current)) {
                XCTAssertEqual($0 as? PinkhaTaskCompletionIntent.Failure, .changedTask)
            }
        }
    }

    func testEmptyTaskTextIsValidButEmptyNativeIdentityIsRejected() throws {
        let text = "שָׁלוֹם English 123 👩🏽‍💻\nבדיקה"
        for content in ["", text] {
            let expected = snapshot(text: content, checked: false)
            let intent = try PinkhaTaskCompletionIntent(expected: expected, checked: true)
            XCTAssertEqual(try intent.decision(current: expected), .submit(checked: true))
            XCTAssertEqual(Array(intent.expected.text.utf8), Array(content.utf8))
        }
        for invalid in [
            snapshot(spaceID: "", checked: false),
            snapshot(objectID: "", checked: false),
            snapshot(blockID: "", checked: false)
        ] {
            XCTAssertThrowsError(try PinkhaTaskCompletionIntent(expected: invalid, checked: true)) {
                XCTAssertEqual($0 as? PinkhaTaskCompletionIntent.Failure, .invalidIdentity)
            }
        }
    }

    private func snapshot(spaceID: String = "space", objectID: String = "document",
                          blockID: String = "task", text: String = "לבדוק את המקור",
                          checked: Bool) -> PinkhaTaskCompletionIntent.Snapshot {
        .init(spaceID: spaceID, objectID: objectID, blockID: blockID, text: text, isChecked: checked)
    }
}
