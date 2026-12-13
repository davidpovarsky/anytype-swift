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

    func testLinksKeepNativeOrderAndSeparateBlocksForRepeatedTargets() {
        let shared = BlockLink.empty(targetBlockID: "shared-object")
        let other = BlockLink.empty(targetBlockID: "other-object")
        var resolved: [BlockLink] = []
        let items = PinkhaNativeSidebarItems(blocks: [
            block("link-second", .link(shared)),
            block("ordinary", .text(.plain("Not a link", contentType: .text))),
            block("link-first", .link(shared)),
            block("link-other", .link(other))
        ], linkLabel: { link in
            resolved.append(link)
            return .init(title: link.targetBlockID == "shared-object" ? "מקור mixed 123" : "Other",
                archived: false, deleted: false)
        }, fileName: { _ in XCTFail("Link projection must not fetch files"); return nil })
        XCTAssertEqual(resolved, [shared, shared, other])
        XCTAssertEqual(items.links.map(\.id), ["link-second", "link-first", "link-other"])
        XCTAssertEqual(items.links.map(\.title), ["מקור mixed 123", "מקור mixed 123", "Other"])
        XCTAssertEqual(items.links.map(\.targetState), [.available, .available, .available])
        XCTAssertTrue(items.tasks.isEmpty)
        XCTAssertTrue(items.attachments.isEmpty)
    }

    func testLinksKeepEmptyUnavailableArchivedAndDeletedTargetStatesExplicit() {
        let targets = ["", "unavailable", "archived", "deleted", "both"]
        var lookups: [String] = []
        let items = PinkhaNativeSidebarItems(blocks: targets.enumerated().map { index, target in
            block("link-\(index)", .link(.empty(targetBlockID: target)))
        }, linkLabel: { link in
            let target = link.targetBlockID
            lookups.append(target)
            guard target != "unavailable" else { return nil }
            return .init(title: target == "archived" ? "Archived title" : "Original deleted placeholder",
                archived: target == "archived" || target == "both",
                deleted: target == "deleted" || target == "both")
        }, fileName: { _ in XCTFail("Link projection must not fetch files"); return nil })
        XCTAssertEqual(lookups, Array(targets.dropFirst()))
        XCTAssertEqual(items.links.map(\.targetState), [.empty, .unavailable, .archived, .deleted, .deleted])
        XCTAssertEqual(items.links.map(\.title),
            [nil, nil, "Archived title", "Original deleted placeholder", "Original deleted placeholder"])
        XCTAssertEqual(items.links.map(\.id), ["link-0", "link-1", "link-2", "link-3", "link-4"])
    }

    func testNativeLinkAndMetadataUpdatesReplaceTheCurrentProjection() {
        let same = BlockContent.link(.empty(targetBlockID: "same-object"))
        let before = PinkhaNativeSidebarItems(blocks: [block("a", same), block("b", same)],
            linkLabel: { _ in .init(title: "Before", archived: false, deleted: false) },
            fileName: { _ in nil })
        let renamed = PinkhaNativeSidebarItems(blocks: [block("b", same)],
            linkLabel: { _ in .init(title: "אַחֲרֵי English", archived: true, deleted: false) },
            fileName: { _ in nil })
        let retargeted = PinkhaNativeSidebarItems(blocks: [
            block("b", .link(.empty(targetBlockID: "not-cached")))
        ], linkLabel: { _ in nil }, fileName: { _ in nil })
        XCTAssertEqual(before.links.map(\.id), ["a", "b"])
        XCTAssertEqual(renamed.links.map(\.id), ["b"])
        XCTAssertEqual(renamed.links.first?.title, "אַחֲרֵי English")
        XCTAssertEqual(renamed.links.first?.targetState, .archived)
        XCTAssertEqual(retargeted.links.first?.id, "b")
        XCTAssertNil(retargeted.links.first?.title)
        XCTAssertEqual(retargeted.links.first?.targetState, .unavailable)
        XCTAssertNotEqual(before, renamed)
        XCTAssertNotEqual(renamed, retargeted)
    }

    func testLinksRetainOriginalTargetIdentityAndOpeningAvailability() {
        let targets = ["", "uncached", "live", "archived", "deleted"]
        let projection = PinkhaNativeSidebarItems(blocks: targets.enumerated().map { index, target in
            block("link-\(index)", .link(.empty(targetBlockID: target)))
        }, linkLabel: { link in
            guard link.targetBlockID != "uncached" else { return nil }
            return .init(title: "Same title", archived: link.targetBlockID == "archived",
                         deleted: link.targetBlockID == "deleted")
        }, fileName: { _ in XCTFail("Link projection must not fetch files"); return nil })
        XCTAssertEqual(projection.links.map(\.targetObjectID), targets)
        XCTAssertEqual(projection.links.map(\.canOpenTarget), [false, false, true, true, false])
        XCTAssertEqual(projection.links.map(\.id), targets.indices.map { "link-\($0)" })
    }

    func testRetargetingCannotHideBehindUnchangedLabelsOrCanonicalEquivalentIDs() {
        func projection(_ blockID: String, _ target: String) -> PinkhaNativeSidebarItems {
            .init(blocks: [block(blockID, .link(.empty(targetBlockID: target)))],
                  linkLabel: { _ in .init(title: "Same title", archived: false, deleted: false) },
                  fileName: { _ in nil })
        }
        XCTAssertNotEqual(projection("link", "before"), projection("link", "after"))
        let composed = "é", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(projection("link", composed), projection("link", decomposed))
        XCTAssertNotEqual(projection(composed, "target"), projection(decomposed, "target"))
    }

    private func block(_ id: String, _ content: BlockContent) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: [], configurationData: .init(backgroundColor: nil), fields: [:])
    }
}
