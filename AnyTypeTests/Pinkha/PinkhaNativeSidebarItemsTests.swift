import Services
import XCTest
@testable import Anytype

final class PinkhaNativeSidebarItemsTests: XCTestCase {
    func testTasksKeepNativeOrderTextAndCheckedState() {
        var completed = BlockText.plain("בדיקה mixed English 123", contentType: .checkbox)
        completed.checked = true
        let items = PinkhaNativeSidebarItems(blocks: [
            block("heading", .text(.plain("Heading", contentType: .header))),
            block("task-second", .text(completed)),
            block("ordinary", .text(.plain("Not a task", contentType: .text))),
            block("task-first", .text(.empty(contentType: .checkbox)))
        ], fileName: { _ in XCTFail("Task projection must not fetch files"); return nil })
        XCTAssertEqual(items.tasks.map(\.id), ["task-second", "task-first"])
        XCTAssertEqual(items.tasks.map(\.text), ["בדיקה mixed English 123", ""])
        XCTAssertEqual(items.tasks.map(\.isChecked), [true, false])
        XCTAssertTrue(items.attachments.isEmpty)
    }

    func testFilesResolveOnlyCompletedNativeTargetsAndPreserveStates() {
        var lookups: [String] = []
        let files: [(String, FileContentType, BlockFileState, String)] = [
            ("empty", .file, .empty, ""),
            ("uploading", .image, .uploading, "pending"),
            ("error", .video, .error, "failed"),
            ("ready-audio", .audio, .done, "audio-object"),
            ("missing-target", .none, .done, ""),
            ("ready-file", .file, .done, "file-object")
        ]
        let items = PinkhaNativeSidebarItems(blocks: files.map { id, type, state, target in
            block(id, .file(.init(metadata: .init(targetObjectId: target), contentType: type, state: state)))
        }, fileName: { target in
            lookups.append(target)
            return target == "file-object" ? "מקור English.pdf" : nil
        })
        XCTAssertTrue(items.tasks.isEmpty)
        XCTAssertEqual(items.attachments.map(\.id), files.map { $0.0 })
        XCTAssertEqual(items.attachments.map(\.contentType), files.map { $0.1 })
        XCTAssertEqual(items.attachments.map(\.state), files.map { $0.2 })
        XCTAssertEqual(lookups, ["audio-object", "file-object"])
        XCTAssertEqual(items.attachments.map(\.name), [nil, nil, nil, nil, nil, "מקור English.pdf"])
    }

    func testSharedFileTargetKeepsSeparateBlockIdentityAcrossLiveSnapshots() {
        let file = BlockContent.file(.init(metadata: .init(targetObjectId: "same-object"),
            contentType: .file, state: .done))
        let first = PinkhaNativeSidebarItems(blocks: [block("a", file), block("b", file)],
            fileName: { _ in "Before.pdf" })
        let next = PinkhaNativeSidebarItems(blocks: [block("b", file)],
            fileName: { _ in "אחרי.pdf" })
        XCTAssertEqual(first.attachments.map(\.id), ["a", "b"])
        XCTAssertEqual(first.attachments.map(\.name), ["Before.pdf", "Before.pdf"])
        XCTAssertEqual(next.attachments.map(\.id), ["b"])
        XCTAssertEqual(next.attachments.first?.name, "אחרי.pdf")
        XCTAssertNotEqual(first, next)
    }

    private func block(_ id: String, _ content: BlockContent) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: [], configurationData: .init(backgroundColor: nil), fields: [:])
    }
}
