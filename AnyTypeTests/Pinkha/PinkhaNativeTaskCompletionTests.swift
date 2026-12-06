import PinkhaKit
import Services
import XCTest
@testable import Anytype

final class PinkhaNativeTaskCompletionTests: XCTestCase {
    @MainActor
    func testOriginalCheckboxProducesExplicitCompleteAndReopenDecisions() throws {
        for checked in [false, true] {
            let native = block("task", .text(checkbox("שָׁלוֹם mixed 123", checked: checked)))
            let intent = try request(text: "שָׁלוֹם mixed 123", checked: checked, desired: !checked)
            XCTAssertEqual(try PinkhaNativeTaskCompletion.decision(for: intent,
                spaceID: "space", objectID: "document", block: native), .submit(checked: !checked))
            guard case .text(let unchanged) = native.content else { return XCTFail("Original checkbox lost") }
            XCTAssertEqual(unchanged.checked, checked)
            XCTAssertEqual(Array(unchanged.text.utf8), Array("שָׁלוֹם mixed 123".utf8))
        }
    }

    @MainActor
    func testNewerNativeCheckedPublicationDoesNotBecomeAToggle() throws {
        let complete = try request(checked: false, desired: true)
        let reopen = try request(checked: true, desired: false)
        XCTAssertEqual(try PinkhaNativeTaskCompletion.decision(for: complete,
            spaceID: "space", objectID: "document", block: block("task", .text(checkbox(checked: true)))),
            .alreadyMatches)
        XCTAssertEqual(try PinkhaNativeTaskCompletion.decision(for: reopen,
            spaceID: "space", objectID: "document", block: block("task", .text(checkbox(checked: false)))),
            .alreadyMatches)
    }

    @MainActor
    func testMissingChangedTypeOrRenamedNativeTaskIsRejected() throws {
        let intent = try request(checked: false, desired: true)
        let unsupported: [BlockInformation?] = [
            nil,
            block("task", .text(.plain("Task", contentType: .text))),
            block("task", .text(.plain("Task", contentType: .header))),
            block("task", .link(.empty(targetBlockID: "other-object"))),
            block("task", .text(checkbox("Changed task", checked: true))),
            block("another-task", .text(checkbox(checked: true)))
        ]
        for native in unsupported {
            XCTAssertThrowsError(try PinkhaNativeTaskCompletion.decision(for: intent,
                spaceID: "space", objectID: "document", block: native))
        }
    }

    @MainActor
    func testOriginalCheckedStateDoesNotBypassExactScopeAndContent() throws {
        let composed = "é", decomposed = "e\u{0301}"
        let intent = try PinkhaTaskCompletionIntent(expected: .init(
            spaceID: composed, objectID: composed, blockID: composed,
            text: composed, isChecked: false), checked: true)
        let variants: [(String, String, String, String)] = [
            (decomposed, composed, composed, composed),
            (composed, decomposed, composed, composed),
            (composed, composed, decomposed, composed),
            (composed, composed, composed, decomposed)
        ]
        for (space, object, id, text) in variants {
            XCTAssertThrowsError(try PinkhaNativeTaskCompletion.decision(for: intent,
                spaceID: space, objectID: object, block: block(id, .text(checkbox(text, checked: true)))))
        }
    }

    @MainActor
    func testOriginalEmptyCheckboxRemainsActionableWithoutInventingText() throws {
        let native = block("task", .text(.empty(contentType: .checkbox)))
        let intent = try request(text: "", checked: false, desired: true)
        XCTAssertEqual(try PinkhaNativeTaskCompletion.decision(for: intent,
            spaceID: "space", objectID: "document", block: native), .submit(checked: true))
        guard case .text(let content) = native.content else { return XCTFail("Original checkbox lost") }
        XCTAssertTrue(content.text.isEmpty)
        XCTAssertFalse(content.checked)
    }

    @MainActor
    func testNativeProjectionByteChangesRetireTheDisplayedTask() throws {
        func project(_ id: String, _ text: String, _ checked: Bool) throws
            -> PinkhaNativeSidebarItems.TaskItem {
            let items = PinkhaNativeSidebarItems(blocks: [block(id, .text(checkbox(text, checked: checked)))],
                fileName: { _ in XCTFail("Task projection must not fetch files"); return nil })
            return try XCTUnwrap(items.tasks.first)
        }
        let composed = "é", decomposed = "e\u{0301}"
        let expected = try project(composed, composed, false)
        XCTAssertTrue(PinkhaNativeTaskCompletion.sameTask(expected, try project(composed, composed, false)))
        for current in [
            try project(decomposed, composed, false),
            try project(composed, decomposed, false),
            try project(composed, composed, true)
        ] {
            XCTAssertFalse(PinkhaNativeTaskCompletion.sameTask(expected, current))
        }
    }

    private func request(text: String = "Task", checked: Bool, desired: Bool) throws
        -> PinkhaTaskCompletionIntent {
        try .init(expected: .init(spaceID: "space", objectID: "document", blockID: "task",
                                  text: text, isChecked: checked), checked: desired)
    }

    private func checkbox(_ text: String = "Task", checked: Bool) -> BlockText {
        var value = BlockText.plain(text, contentType: .checkbox)
        value.checked = checked
        return value
    }

    private func block(_ id: String, _ content: BlockContent) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: [], configurationData: .init(backgroundColor: nil), fields: [:])
    }
}
