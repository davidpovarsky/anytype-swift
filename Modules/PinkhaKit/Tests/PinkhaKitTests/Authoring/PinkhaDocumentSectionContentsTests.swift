import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentSectionContentsTests: XCTestCase {
    private typealias Contents = PinkhaDocumentSectionContents
    private typealias Input = Contents.Input
    private typealias Heading = PinkhaDocumentOutline.Heading

    private func input() throws -> Input {
        try Input(outline: .init(headings: [
            .init(id: "a", title: "פרק א", level: 1),
            .init(id: "b", title: "Skipped level", level: 3),
            .init(id: "c", title: "Child", level: 4),
            .init(id: "d", title: "Sibling", level: 3),
            .init(id: "z", title: "Next chapter", level: 1)
        ]), orderedBlockIDs: ["root", "pre", "a", "ta", "fa", "la", "b", "tb", "fb", "lb",
                             "c", "tc", "lc", "d", "td", "z", "tz", "fz", "lz"],
            taskIDs: ["ta", "tb", "tc", "td", "tz"], attachmentIDs: ["fa", "fb", "fz"],
            linkIDs: ["la", "lb", "lc", "lz"])
    }

    private func selected(_ id: String, in input: Input) throws -> Contents {
        var state = Contents()
        XCTAssertTrue(state.begin(on: id, input: input, presentedBy: state.presentationID))
        return state
    }

    func testRootSectionUsesCompleteOriginalOrderAndStopsBeforeNextPeerHeading() throws {
        let original = try input()
        let state = try selected("a", in: original)
        let scope = try XCTUnwrap(state.projection)
        XCTAssertEqual(scope.orderedBlockIDs, ["a", "ta", "fa", "la", "b", "tb", "fb", "lb", "c", "tc", "lc", "d", "td"])
        XCTAssertEqual(scope.taskIDs, ["ta", "tb", "tc", "td"])
        XCTAssertEqual(scope.attachmentIDs, ["fa", "fb"])
        XCTAssertEqual(scope.linkIDs, ["la", "lb", "lc"])
        XCTAssertFalse(scope.orderedBlockIDs.contains("pre"))
        XCTAssertFalse(scope.contains("tz", facet: .tasks))
        XCTAssertEqual(original.orderedBlockIDs.last, "lz")
        XCTAssertEqual(original.taskIDs, ["ta", "tb", "tc", "td", "tz"])
    }

    func testNestedSectionUsesOriginalDepthForSkippedLevelsAndExactBreadcrumbs() throws {
        let state = try selected("b", in: input())
        let scope = try XCTUnwrap(state.projection)
        XCTAssertEqual(scope.breadcrumbs.map(\.id), ["a", "b"])
        XCTAssertEqual(scope.root.heading.level, 3)
        XCTAssertEqual(scope.root.depth, 1)
        XCTAssertEqual(scope.orderedBlockIDs, ["b", "tb", "fb", "lb", "c", "tc", "lc"])
        XCTAssertEqual(scope.taskIDs, ["tb", "tc"])
        XCTAssertEqual(scope.linkIDs, ["lb", "lc"])
        XCTAssertFalse(scope.contains("td", facet: .tasks))
    }

    func testLastSectionExtendsToTheActualEndOfTheCompleteTraversal() throws {
        let scope = try XCTUnwrap(try selected("z", in: input()).projection)
        XCTAssertEqual(scope.orderedBlockIDs, ["z", "tz", "fz", "lz"])
        XCTAssertEqual(scope.taskIDs, ["tz"])
        XCTAssertEqual(scope.attachmentIDs, ["fz"])
        XCTAssertEqual(scope.linkIDs, ["lz"])
        XCTAssertEqual(scope.breadcrumbs.map(\.id), ["z"])
    }

    func testCollapsedOutlineRowsDoNotTruncateLogicalSectionMembership() throws {
        let original = try input()
        XCTAssertEqual(original.outline.visibleRows(collapsed: ["a"]).map(\.id), ["a", "z"])
        let scope = try XCTUnwrap(try selected("a", in: original).projection)
        XCTAssertEqual(scope.taskIDs, ["ta", "tb", "tc", "td"])
        XCTAssertTrue(scope.orderedBlockIDs.contains("c"))
        XCTAssertEqual(original.outline.rows.map(\.id), ["a", "b", "c", "d", "z"])
    }

    func testHeadingWithNoFacetItemsStillHasAnHonestEmptyProjection() throws {
        let empty = try Input(outline: .init(headings: [.init(id: "h", title: "", level: 4)]),
            orderedBlockIDs: ["root", "h", "ordinary"], taskIDs: [], attachmentIDs: [], linkIDs: [])
        let scope = try XCTUnwrap(try selected("h", in: empty).projection)
        XCTAssertEqual(scope.orderedBlockIDs, ["h", "ordinary"])
        XCTAssertTrue(scope.taskIDs.isEmpty)
        XCTAssertTrue(scope.attachmentIDs.isEmpty)
        XCTAssertTrue(scope.linkIDs.isEmpty)
        XCTAssertEqual(scope.root.heading.title, "")
    }

    func testRawHeadingAndFacetIdentityDoesNotAcceptCanonicalUnicodeAliases() throws {
        let exact = "e\u{0301}"
        let alias = "\u{00E9}"
        let original = try Input(outline: .init(headings: [.init(id: exact, title: "Café", level: 1)]),
            orderedBlockIDs: ["root", exact, "task-e\u{0301}"], taskIDs: ["task-e\u{0301}"], attachmentIDs: [], linkIDs: [])
        var state = Contents()
        XCTAssertEqual(exact, alias)
        XCTAssertFalse(state.begin(on: alias, input: original, presentedBy: state.presentationID))
        XCTAssertNil(state.projection)
        XCTAssertTrue(state.begin(on: exact, input: original, presentedBy: state.presentationID))
        XCTAssertEqual(Data(try XCTUnwrap(state.headingID).utf8), Data(exact.utf8))
        XCTAssertFalse(try XCTUnwrap(state.projection).contains("task-é", facet: .tasks))
        XCTAssertFalse(state.rememberScrollAnchor("task-é", facet: .tasks, presentedBy: state.presentationID))
        XCTAssertNil(state.scrollAnchor(for: .tasks))
    }

    func testOriginalNativeDuplicateAndEmptyKeysFailBeforeAnyProjection() throws {
        let outline = try PinkhaDocumentOutline(headings: [])
        for ids in [["root", "root"], ["root", ""], ["root", "e\u{0301}", "\u{00E9}"]] {
            XCTAssertThrowsError(try Input(outline: outline, orderedBlockIDs: ids,
                taskIDs: [], attachmentIDs: [], linkIDs: [])) {
                XCTAssertEqual($0 as? Contents.InvalidInput, .nativeIdentities)
            }
        }
    }

    func testMissingReorderedOrByteAliasedOutlineRowsCannotDefineASection() throws {
        let outline = try PinkhaDocumentOutline(headings: [
            .init(id: "a", title: "A", level: 1), .init(id: "b", title: "B", level: 2)])
        for order in [["root", "a"], ["root", "b", "a"]] {
            XCTAssertThrowsError(try Input(outline: outline, orderedBlockIDs: order,
                taskIDs: [], attachmentIDs: [], linkIDs: [])) {
                XCTAssertEqual($0 as? Contents.InvalidInput, .outlineOrder)
            }
        }
        XCTAssertThrowsError(try Input(outline: .init(headings: [.init(id: "é", title: "H", level: 1)]),
            orderedBlockIDs: ["root", "e\u{0301}"], taskIDs: [], attachmentIDs: [], linkIDs: [])) {
            XCTAssertEqual($0 as? Contents.InvalidInput, .outlineOrder)
        }
    }

    func testFacetProjectionRejectsForeignDuplicateOutOfOrderAndCrossKindIDs() throws {
        let outline = try PinkhaDocumentOutline(headings: [.init(id: "h", title: "H", level: 1)])
        for tasks in [["outside"], ["t1", "t1"], ["t2", "t1"]] {
            XCTAssertThrowsError(try Input(outline: outline, orderedBlockIDs: ["root", "h", "t1", "t2"],
                taskIDs: tasks, attachmentIDs: [], linkIDs: [])) {
                XCTAssertEqual($0 as? Contents.InvalidInput, .facetIdentities)
            }
        }
        XCTAssertThrowsError(try Input(outline: outline, orderedBlockIDs: ["root", "h", "t1", "t2"],
            taskIDs: ["t1"], attachmentIDs: ["t1"], linkIDs: [])) {
            XCTAssertEqual($0 as? Contents.InvalidInput, .facetIdentities)
        }
    }

    func testUnknownHeadingAndRetiredSelectionCannotReplaceTheCurrentScope() throws {
        let original = try input()
        var state = Contents()
        let old = state.presentationID
        XCTAssertTrue(state.begin(on: "a", input: original, presentedBy: old))
        let current = state.presentationID
        XCTAssertFalse(state.begin(on: "b", input: original, presentedBy: old))
        XCTAssertFalse(state.begin(on: "absent", input: original, presentedBy: current))
        XCTAssertEqual(state.headingID, "a")
        XCTAssertEqual(state.presentationID, current)
        XCTAssertEqual(state.projection?.taskIDs, ["ta", "tb", "tc", "td"])
    }

    func testScopedScrollIsIndependentPerFacetAndRejectsNilForeignAndWrongKindRows() throws {
        var state = try selected("b", in: input())
        let token = state.presentationID
        XCTAssertTrue(state.rememberScrollAnchor("tc", facet: .tasks, presentedBy: token))
        XCTAssertTrue(state.rememberScrollAnchor("fb", facet: .attachments, presentedBy: token))
        XCTAssertTrue(state.rememberScrollAnchor("lc", facet: .links, presentedBy: token))
        XCTAssertFalse(state.rememberScrollAnchor(nil, facet: .tasks, presentedBy: token))
        XCTAssertFalse(state.rememberScrollAnchor("tb", facet: .attachments, presentedBy: token))
        XCTAssertFalse(state.rememberScrollAnchor("ta", facet: .tasks, presentedBy: token))
        XCTAssertFalse(state.rememberScrollAnchor("b", facet: .outline, presentedBy: token))
        XCTAssertFalse(state.rememberScrollAnchor("tc", facet: .search, presentedBy: token))
        XCTAssertFalse(state.rememberScrollAnchor("lc", facet: .sources, presentedBy: token))
        XCTAssertEqual(state.scrollAnchor(for: .tasks), "tc")
        XCTAssertEqual(state.scrollAnchor(for: .attachments), "fb")
        XCTAssertEqual(state.scrollAnchor(for: .links), "lc")
        state.retirePresentation()
        XCTAssertFalse(state.rememberScrollAnchor("tb", facet: .tasks, presentedBy: token))
        XCTAssertEqual(state.scrollAnchor(for: .tasks), "tc")
    }

    func testSameOutlineRefreshChangesCountsRetiresOldCallbacksAndPrunesOnlyDeadAnchors() throws {
        let old = try input()
        var state = try selected("b", in: old)
        let token = state.presentationID
        XCTAssertTrue(state.rememberScrollAnchor("tb", facet: .tasks, presentedBy: token))
        XCTAssertTrue(state.rememberScrollAnchor("fb", facet: .attachments, presentedBy: token))
        let updated = try Input(outline: old.outline, orderedBlockIDs: old.orderedBlockIDs,
            taskIDs: ["ta", "tc", "td", "tz"], attachmentIDs: old.attachmentIDs, linkIDs: old.linkIDs)
        state.refresh(input: updated)
        XCTAssertNotEqual(state.presentationID, token)
        XCTAssertEqual(state.projection?.taskIDs, ["tc"])
        XCTAssertEqual(state.projection?.attachmentIDs, ["fb"])
        XCTAssertNil(state.scrollAnchor(for: .tasks))
        XCTAssertEqual(state.scrollAnchor(for: .attachments), "fb")
        XCTAssertFalse(state.rememberScrollAnchor("tc", facet: .tasks, presentedBy: token))
        XCTAssertFalse(state.scopeWasRemoved)
    }

    func testRenameReparentAndReorderUseTheCurrentOriginalOutlineAndTraversal() throws {
        var state = try selected("b", in: input())
        let old = state.presentationID
        let updated = try Input(outline: .init(headings: [
            .init(id: "z", title: "Parent", level: 1),
            .init(id: "b", title: "שם e\u{0301}", level: 2),
            .init(id: "c", title: "Child", level: 4),
            .init(id: "a", title: "Next", level: 1)]),
            orderedBlockIDs: ["root", "z", "b", "tc", "c", "tb", "a", "ta"],
            taskIDs: ["tc", "tb", "ta"], attachmentIDs: [], linkIDs: [])
        state.refresh(input: updated)
        let scope = try XCTUnwrap(state.projection)
        XCTAssertEqual(scope.breadcrumbs.map(\.id), ["z", "b"])
        XCTAssertEqual(scope.taskIDs, ["tc", "tb"])
        XCTAssertEqual(Data(scope.root.heading.title.utf8), Data("שם e\u{0301}".utf8))
        XCTAssertNotEqual(state.presentationID, old)
        XCTAssertEqual(state.headingID, "b")
    }

    func testDeletionAndLossOfHeadingStyleRetireTheScopeWithAVisibleFallbackNotice() throws {
        let original = try input()
        for order in [original.orderedBlockIDs, original.orderedBlockIDs.filter { $0 != "b" }] {
            var state = try selected("b", in: original)
            let replacement = try Input(outline: .init(headings: [
                .init(id: "a", title: "A", level: 1), .init(id: "z", title: "Z", level: 1)]),
                orderedBlockIDs: order, taskIDs: original.taskIDs,
                attachmentIDs: original.attachmentIDs, linkIDs: original.linkIDs)
            state.refresh(input: replacement)
            XCTAssertNil(state.headingID)
            XCTAssertNil(state.projection)
            XCTAssertTrue(state.scopeWasRemoved)
            XCTAssertNil(state.scrollAnchor(for: .tasks))
        }
    }

    func testCanonicalNativeHeadingReplacementDoesNotRebindThePreviousSection() throws {
        let exact = "e\u{0301}"
        var state = try selected(exact, in: Input(outline: .init(headings: [
            .init(id: exact, title: "Title", level: 1)]),
            orderedBlockIDs: ["root", exact, "task"], taskIDs: ["task"], attachmentIDs: [], linkIDs: []))
        let updated = try Input(outline: .init(headings: [.init(id: "é", title: "Title", level: 1)]),
            orderedBlockIDs: ["root", "é", "task"], taskIDs: ["task"], attachmentIDs: [], linkIDs: [])
        state.refresh(input: updated)
        XCTAssertNil(state.projection)
        XCTAssertTrue(state.scopeWasRemoved)
    }

    func testInvalidTraversalAndCurrentOwnerRetirementHaveDistinctPresentationOutcomes() throws {
        var state = try selected("a", in: input())
        state.refresh(input: nil)
        XCTAssertTrue(state.scopeWasRemoved)
        XCTAssertNil(state.projection)
        state.invalidate()
        XCTAssertFalse(state.scopeWasRemoved)
        XCTAssertNil(state.headingID)
        XCTAssertNil(state.scrollAnchor(for: .links))
    }

    func testReturningToWholeDocumentConsumesTheCurrentPresentationAndClearsTransientState() throws {
        var state = try selected("b", in: input())
        let token = state.presentationID
        XCTAssertTrue(state.rememberScrollAnchor("tb", facet: .tasks, presentedBy: token))
        XCTAssertTrue(state.returnToFullDocument(presentedBy: token))
        XCTAssertNil(state.projection)
        XCTAssertNil(state.headingID)
        XCTAssertNil(state.scrollAnchor(for: .tasks))
        XCTAssertFalse(state.scopeWasRemoved)
        XCTAssertFalse(state.returnToFullDocument(presentedBy: token))
        XCTAssertFalse(state.begin(on: "a", input: try input(), presentedBy: token))
    }

    func testUnscopedNativeRefreshStillRetiresOldWholeDocumentPresentationTickets() throws {
        var state = Contents()
        let old = state.presentationID
        state.refresh(input: try input())
        XCTAssertNil(state.projection)
        XCTAssertNil(state.headingID)
        XCTAssertFalse(state.scopeWasRemoved)
        XCTAssertNotEqual(state.presentationID, old)
        XCTAssertFalse(state.begin(on: "a", input: try input(), presentedBy: old))
    }
}
