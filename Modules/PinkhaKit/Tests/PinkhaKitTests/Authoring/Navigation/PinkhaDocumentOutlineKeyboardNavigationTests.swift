import Foundation
import XCTest
@testable import PinkhaKit

/// Uses the original Outline, Filter and Focus projections. The new value only
/// chooses a local operation; it never changes native folds or document content.
final class PinkhaDocumentOutlineKeyboardNavigationTests: XCTestCase {
    func testLeftToRightUsesTheFirstOriginalDirectChildAcrossSkippedLevels() throws {
        let outline = try fixture()
        let value = try navigation(outline)
        XCTAssertEqual(value.operation(from: "a", key: .right, direction: .leftToRight), .focus("b"))
        XCTAssertEqual(value.operation(from: "b", key: .right, direction: .leftToRight), .focus("c"))
        XCTAssertNil(value.operation(from: "c", key: .right, direction: .leftToRight))
        XCTAssertEqual(value.fullRows, outline.rows)
        XCTAssertEqual(value.visibleRows, outline.rows)
    }

    func testExpandedParentReturnsDisclosureBeforeMovingToItsOwnParent() throws {
        let outline = try fixture()
        let value = try navigation(outline)
        XCTAssertEqual(value.operation(from: "b", key: .left, direction: .leftToRight), .collapse("b"))
        XCTAssertEqual(value.operation(from: "a", key: .left, direction: .leftToRight), .collapse("a"))
        XCTAssertEqual(value.operation(from: "c", key: .left, direction: .leftToRight), .focus("b"))
        XCTAssertEqual(outline.rows.map(\.id), ["a", "b", "c", "d", "other", "last"])
        XCTAssertTrue(value.collapsedHeadingIDs.isEmpty)
    }

    func testCollapsedParentExpandsAndCannotAddressItsHiddenChild() throws {
        let outline = try fixture()
        let value = try navigation(outline, collapsed: ["b"])
        XCTAssertEqual(value.visibleRows.map(\.id), ["a", "b", "d", "other", "last"])
        XCTAssertEqual(value.operation(from: "b", key: .right, direction: .leftToRight), .expand("b"))
        XCTAssertEqual(value.operation(from: "b", key: .left, direction: .leftToRight), .focus("a"))
        XCTAssertNil(value.operation(from: "c", key: .left, direction: .leftToRight))
        XCTAssertFalse(value.contains("c"))
        XCTAssertEqual(value.collapsedHeadingIDs, ["b"])
    }

    func testCollapsedRootAndSeparateRootDoNotWrapToAnotherBranch() throws {
        let value = try navigation(fixture(), collapsed: ["a"])
        XCTAssertEqual(value.visibleRows.map(\.id), ["a", "other", "last"])
        XCTAssertNil(value.operation(from: "a", key: .left, direction: .leftToRight))
        XCTAssertEqual(value.operation(from: "a", key: .right, direction: .leftToRight), .expand("a"))
        XCTAssertNil(value.operation(from: "other", key: .left, direction: .leftToRight))
        XCTAssertNil(value.operation(from: "last", key: .right, direction: .leftToRight))
        XCTAssertNil(value.operation(from: "missing", key: .right, direction: .leftToRight))
    }

    func testRightToLeftMirrorsOnlyTheHorizontalParentChildMeaning() throws {
        let outline = try fixture()
        let expanded = try navigation(outline)
        let collapsed = try navigation(outline, collapsed: ["b"])
        XCTAssertEqual(expanded.operation(from: "a", key: .left, direction: .rightToLeft), .focus("b"))
        XCTAssertEqual(expanded.operation(from: "b", key: .right, direction: .rightToLeft), .collapse("b"))
        XCTAssertEqual(expanded.operation(from: "c", key: .right, direction: .rightToLeft), .focus("b"))
        XCTAssertEqual(collapsed.operation(from: "b", key: .left, direction: .rightToLeft), .expand("b"))
        XCTAssertEqual(collapsed.operation(from: "b", key: .right, direction: .rightToLeft), .focus("a"))
        XCTAssertEqual(expanded.visibleRows, collapsed.fullRows)
    }

    func testOriginalFilterKeepsAncestorNavigationWithoutChangingCollapsePreferences() throws {
        let outline = try fixture()
        let value = try navigation(outline, collapsed: ["a", "b"], query: "needle")
        XCTAssertTrue(value.isFiltering)
        XCTAssertEqual(value.visibleRows.map(\.id), ["a", "b", "c", "other"])
        XCTAssertEqual(value.operation(from: "a", key: .right, direction: .leftToRight), .focus("b"))
        XCTAssertEqual(value.operation(from: "b", key: .left, direction: .leftToRight), .focus("a"))
        XCTAssertEqual(value.operation(from: "c", key: .left, direction: .leftToRight), .focus("b"))
        XCTAssertNil(value.operation(from: "a", key: .left, direction: .leftToRight))
        XCTAssertEqual(value.collapsedHeadingIDs, ["a", "b"])
    }

    func testFilterWithOnlyAParentMatchDoesNotInventAVisibleChild() throws {
        let outline = try fixture()
        let value = try navigation(outline, query: "Root")
        XCTAssertEqual(value.visibleRows.map(\.id), ["a"])
        XCTAssertTrue(value.visibleRows[0].hasChildren)
        XCTAssertNil(value.operation(from: "a", key: .right, direction: .leftToRight))
        XCTAssertNil(value.operation(from: "a", key: .left, direction: .leftToRight))
        XCTAssertFalse(value.contains("b"))
    }

    func testFocusedBranchCannotNavigateToItsHiddenOutsideParent() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "b", in: outline, query: "",
            fullOutlineCollapsed: ["a"], presentedBy: focus.presentationID))
        let projection = try XCTUnwrap(focus.projection)
        let value = try navigation(outline, collapsed: focus.collapsedHeadingIDs,
            focused: focus.headingID, rows: projection.rows)
        XCTAssertEqual(value.visibleRows.map(\.id), ["b", "c"])
        XCTAssertEqual(value.operation(from: "b", key: .right, direction: .leftToRight), .focus("c"))
        XCTAssertEqual(value.operation(from: "b", key: .left, direction: .leftToRight), .collapse("b"))
        XCTAssertFalse(value.contains("a"))
        XCTAssertEqual(value.fullRows, outline.rows)
    }

    func testFocusedCollapsedRootDoesNotEscapeThroughTheOriginalAncestor() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "b", in: outline, query: "",
            fullOutlineCollapsed: ["a"], presentedBy: focus.presentationID))
        XCTAssertTrue(focus.toggle("b", in: outline, presentedBy: focus.presentationID))
        let projection = try XCTUnwrap(focus.projection)
        let value = try navigation(outline, collapsed: focus.collapsedHeadingIDs,
            focused: focus.headingID, rows: projection.rows)
        XCTAssertEqual(value.visibleRows.map(\.id), ["b"])
        XCTAssertNil(value.operation(from: "b", key: .left, direction: .leftToRight))
        XCTAssertEqual(value.operation(from: "b", key: .right, direction: .leftToRight), .expand("b"))
        XCTAssertEqual(projection.breadcrumbs.map(\.id), ["a", "b"])
    }

    func testFocusedFilteredRowsRetainTheFullOutsideWitnessWithoutExposingIt() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "b", in: outline, query: "needle",
            fullOutlineCollapsed: ["a"], presentedBy: focus.presentationID))
        let projection = try XCTUnwrap(focus.projection)
        let value = try navigation(outline, collapsed: focus.collapsedHeadingIDs,
            query: focus.query, focused: focus.headingID, rows: projection.rows)
        XCTAssertEqual(value.visibleRows.map(\.id), ["b", "c"])
        XCTAssertNil(value.operation(from: "b", key: .left, direction: .leftToRight))
        XCTAssertEqual(value.operation(from: "b", key: .right, direction: .leftToRight), .focus("c"))
        XCTAssertFalse(value.contains("other"))
        XCTAssertEqual(value.fullRows.count, 6)
    }

    func testNestedCollapsedPreferencesDoNotExposeGrandchildrenOnParentExpansionPlan() throws {
        let outline = try fixture()
        let closed = try navigation(outline, collapsed: ["a", "b"])
        XCTAssertEqual(closed.operation(from: "a", key: .right, direction: .leftToRight), .expand("a"))
        let afterOriginalDisclosure = try navigation(outline, collapsed: ["b"])
        XCTAssertEqual(afterOriginalDisclosure.operation(from: "a", key: .right, direction: .leftToRight), .focus("b"))
        XCTAssertFalse(afterOriginalDisclosure.contains("c"))
        XCTAssertEqual(closed.collapsedHeadingIDs, ["a", "b"])
        XCTAssertEqual(afterOriginalDisclosure.collapsedHeadingIDs, ["b"])
    }

    func testOpaqueRowIdentityAndOperationEqualityUseRawUTF8() throws {
        let exact = "e\u{0301}"
        let alias = "\u{00E9}"
        let outline = try PinkhaDocumentOutline(headings: [
            .init(id: exact, title: "Parent", level: 1),
            .init(id: "child", title: "Child", level: 3)
        ])
        let value = try navigation(outline)
        XCTAssertTrue(value.contains(exact))
        XCTAssertFalse(value.contains(alias))
        XCTAssertNil(value.operation(from: alias, key: .right, direction: .leftToRight))
        XCTAssertEqual(value.operation(from: "child", key: .left, direction: .leftToRight), .focus(exact))
        XCTAssertNotEqual(PinkhaDocumentOutlineKeyboardNavigation.Operation.focus(exact), .focus(alias))
        XCTAssertNotEqual(PinkhaDocumentOutlineKeyboardNavigation.Operation.expand(exact), .expand(alias))
        XCTAssertNotEqual(PinkhaDocumentOutlineKeyboardNavigation.Operation.collapse(exact), .collapse(alias))
    }

    func testCompleteWitnessRejectsAHiddenOutsideTitleChange() throws {
        let original = try fixture()
        let value = try navigation(original, collapsed: ["a"])
        let changed = try fixture(lastTitle: "Changed outside the collapsed branch")
        XCTAssertFalse(value.matches(outline: changed,
            visibleRows: changed.visibleRows(collapsed: ["a"]), collapsedHeadingIDs: ["a"],
            isFiltering: false, query: "", focusedHeadingID: nil))
        XCTAssertTrue(value.matches(outline: original,
            visibleRows: original.visibleRows(collapsed: ["a"]), collapsedHeadingIDs: ["a"],
            isFiltering: false, query: "", focusedHeadingID: nil))
    }

    func testCompleteWitnessRejectsHiddenReparentingEvenWithTheSameVisibleRows() throws {
        let original = try fixture()
        let value = try navigation(original, collapsed: ["a"])
        let changed = try PinkhaDocumentOutline(headings: original.rows.map {
            .init(id: $0.id, title: $0.heading.title, level: $0.id == "c" ? 2 : $0.heading.level)
        })
        XCTAssertEqual(original.visibleRows(collapsed: ["a"]).map(\.id),
            changed.visibleRows(collapsed: ["a"]).map(\.id))
        XCTAssertFalse(value.matches(outline: changed, visibleRows: changed.visibleRows(collapsed: ["a"]),
            collapsedHeadingIDs: ["a"], isFiltering: false, query: "", focusedHeadingID: nil))
    }

    func testMatchingRejectsChangedQueryBytesEvenWhenTheOriginalMatcherShowsTheSameRows() throws {
        let outline = try fixture()
        let value = try navigation(outline, query: "needle")
        let sameRows = PinkhaDocumentOutlineFilter(outline: outline, query: " needle ").rows
        XCTAssertEqual(value.visibleRows, sameRows)
        XCTAssertFalse(value.matches(outline: outline, visibleRows: sameRows,
            collapsedHeadingIDs: [], isFiltering: true, query: " needle ", focusedHeadingID: nil))
        XCTAssertFalse(value.matches(outline: outline, visibleRows: value.visibleRows,
            collapsedHeadingIDs: [], isFiltering: false, query: "needle", focusedHeadingID: nil))
    }

    func testMatchingRejectsCanonicalTitleAndCollapseIdentityAliases() throws {
        let exact = "e\u{0301}"
        let alias = "\u{00E9}"
        let outline = try PinkhaDocumentOutline(headings: [
            .init(id: exact, title: "Cafe\u{0301}", level: 1),
            .init(id: "child", title: "Child", level: 2)
        ])
        let value = try navigation(outline, collapsed: [exact])
        XCTAssertFalse(value.matches(outline: outline, visibleRows: value.visibleRows,
            collapsedHeadingIDs: [alias], isFiltering: false, query: "", focusedHeadingID: nil))
        let renamed = try PinkhaDocumentOutline(headings: [
            .init(id: exact, title: "Café", level: 1), .init(id: "child", title: "Child", level: 2)
        ])
        XCTAssertFalse(value.matches(outline: renamed, visibleRows: renamed.visibleRows(collapsed: [exact]),
            collapsedHeadingIDs: [exact], isFiltering: false, query: "", focusedHeadingID: nil))
    }

    func testProjectionRejectsDuplicateReorderedAndForeignVisibleRows() throws {
        let outline = try fixture()
        let other = try PinkhaDocumentOutline(headings: [.init(id: "foreign", title: "Outside", level: 1)])
        for rows in [[outline.rows[0], outline.rows[0]], Array(outline.rows.reversed()), other.rows] {
            XCTAssertNil(PinkhaDocumentOutlineKeyboardNavigation(outline: outline, visibleRows: rows,
                collapsedHeadingIDs: [], isFiltering: false, query: "", focusedHeadingID: nil))
        }
        XCTAssertEqual(outline.rows.count, 6)
    }

    func testProjectionRejectsAVisibleRowWithAlteredOriginalContent() throws {
        let outline = try fixture()
        let changed = try fixture(lastTitle: "Changed")
        XCTAssertNil(PinkhaDocumentOutlineKeyboardNavigation(outline: outline, visibleRows: changed.rows,
            collapsedHeadingIDs: [], isFiltering: false, query: "", focusedHeadingID: nil))
        XCTAssertEqual(outline.rows.last?.heading.title, "Last")
    }

    func testProjectionRejectsAChildHiddenByAnActuallyVisibleCollapsedAncestor() throws {
        let outline = try fixture()
        XCTAssertNil(PinkhaDocumentOutlineKeyboardNavigation(outline: outline, visibleRows: outline.rows,
            collapsedHeadingIDs: ["a"], isFiltering: false, query: "", focusedHeadingID: nil))
        let filter = PinkhaDocumentOutlineFilter(outline: outline, query: "needle", collapsed: ["a"])
        XCTAssertNotNil(PinkhaDocumentOutlineKeyboardNavigation(outline: outline, visibleRows: filter.rows,
            collapsedHeadingIDs: ["a"], isFiltering: true, query: "needle", focusedHeadingID: nil))
    }

    func testProjectionRejectsAnUnknownFocusAndRowsOutsideTheFocusedBranch() throws {
        let outline = try fixture()
        XCTAssertNil(PinkhaDocumentOutlineKeyboardNavigation(outline: outline, visibleRows: outline.rows,
            collapsedHeadingIDs: [], isFiltering: false, query: "", focusedHeadingID: "missing"))
        XCTAssertNil(PinkhaDocumentOutlineKeyboardNavigation(outline: outline, visibleRows: outline.rows,
            collapsedHeadingIDs: [], isFiltering: false, query: "", focusedHeadingID: "b"))
        let focused = try navigation(outline, focused: "b", rows: Array(outline.rows[1...2]))
        XCTAssertFalse(focused.matches(outline: outline, visibleRows: focused.visibleRows,
            collapsedHeadingIDs: [], isFiltering: false, query: "", focusedHeadingID: "a"))
    }

    func testEmptyOriginalInputHasNoSelectionOrDisclosureOperation() throws {
        let outline = try PinkhaDocumentOutline(headings: [])
        let value = try navigation(outline)
        XCTAssertTrue(value.fullRows.isEmpty)
        XCTAssertTrue(value.visibleRows.isEmpty)
        XCTAssertNil(value.operation(from: "", key: .left, direction: .leftToRight))
        XCTAssertNil(value.operation(from: "missing", key: .right, direction: .rightToLeft))
        XCTAssertTrue(value.matches(outline: outline, visibleRows: [],
            collapsedHeadingIDs: [], isFiltering: false, query: "", focusedHeadingID: nil))
    }

    func testOriginalVisibleOrderStillFeedsVerticalNavigationWithoutHorizontalWrapping() throws {
        let value = try navigation(fixture(), collapsed: ["b"])
        let ids = value.visibleRows.map(\.id)
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "b", direction: .next, orderedIDs: ids), "d")
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "d", direction: .previous, orderedIDs: ids), "b")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "last", direction: .next, orderedIDs: ids))
        XCTAssertEqual(value.operation(from: "d", key: .left, direction: .leftToRight), .focus("a"))
        XCTAssertNil(value.operation(from: "d", key: .right, direction: .leftToRight))
    }

    func testWideOriginalOutlineKeepsItsLastBranchAndHasNoArbitraryHeadingCap() throws {
        let headings = (0..<2_100).flatMap { index in [
            PinkhaDocumentOutline.Heading(id: "root-\(index)", title: "Root \(index)", level: 1),
            PinkhaDocumentOutline.Heading(id: "child-\(index)", title: "Child \(index)", level: 4)
        ] }
        let outline = try PinkhaDocumentOutline(headings: headings)
        let value = try navigation(outline)
        XCTAssertEqual(value.fullRows.count, 4_200)
        XCTAssertEqual(value.visibleRows.count, 4_200)
        XCTAssertEqual(value.operation(from: "root-2099", key: .right, direction: .leftToRight), .focus("child-2099"))
        XCTAssertEqual(value.operation(from: "child-2099", key: .left, direction: .leftToRight), .focus("root-2099"))
        XCTAssertNil(value.operation(from: "child-2099", key: .right, direction: .leftToRight))
    }

    private func navigation(_ outline: PinkhaDocumentOutline, collapsed: Set<String> = [],
                            query: String = "", focused: String? = nil,
                            rows: [PinkhaDocumentOutline.Row]? = nil) throws
        -> PinkhaDocumentOutlineKeyboardNavigation {
        let filter = PinkhaDocumentOutlineFilter(outline: outline, query: query, collapsed: collapsed)
        return try XCTUnwrap(PinkhaDocumentOutlineKeyboardNavigation(outline: outline,
            visibleRows: rows ?? filter.rows, collapsedHeadingIDs: collapsed,
            isFiltering: filter.isFiltering, query: query, focusedHeadingID: focused))
    }

    private func fixture(lastTitle: String = "Last") throws -> PinkhaDocumentOutline {
        try PinkhaDocumentOutline(headings: [
            .init(id: "a", title: "Root", level: 1),
            .init(id: "b", title: "הלכה Café", level: 3),
            .init(id: "c", title: "needle", level: 4),
            .init(id: "d", title: "Sibling", level: 2),
            .init(id: "other", title: "Other needle", level: 1),
            .init(id: "last", title: lastTitle, level: 1)
        ])
    }
}
