import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentOutlineFocusTests: XCTestCase {
    func testSkippedLevelsAndMultipleRootsRetainOriginalRowsAndRelativeIndentation() throws {
        let outline = try fixture()
        let original = outline.rows
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        let projection = try XCTUnwrap(focus.projection)
        XCTAssertEqual(projection.rows.map(\.id), ["section", "deep", "leaf", "sibling"])
        XCTAssertEqual(projection.rows.map(\.depth), [1, 2, 3, 2])
        XCTAssertEqual(projection.rows.map { projection.relativeDepth(of: $0) }, [0, 1, 2, 1])
        XCTAssertEqual(projection.breadcrumbs.map(\.id), ["root", "section"])
        XCTAssertEqual(projection.rows, Array(original[1...4]))
        XCTAssertEqual(outline.rows, original)
        XCTAssertTrue(focus.focus(on: "other", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        let skipped = try XCTUnwrap(focus.projection)
        XCTAssertEqual(skipped.rows.map(\.heading.level), [1, 4])
        XCTAssertEqual(skipped.rows.map { skipped.relativeDepth(of: $0) }, [0, 1])
    }

    func testNestedFocusMovesToActualAncestorsThenReturnsToFullOutline() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "leaf", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        XCTAssertEqual(focus.projection?.breadcrumbs.map(\.id), ["root", "section", "deep", "leaf"])
        for expected in ["deep", "section", "root"] {
            XCTAssertTrue(focus.moveUp(in: outline, fullOutlineCollapsed: [], presentedBy: focus.presentationID))
            XCTAssertEqual(focus.headingID, expected)
        }
        XCTAssertTrue(focus.moveUp(in: outline, fullOutlineCollapsed: [], presentedBy: focus.presentationID))
        XCTAssertNil(focus.headingID)
        XCTAssertNil(focus.projection)
        XCTAssertFalse(focus.focusWasRemoved)
    }

    func testFocusIgnoresCollapsedOutsideAncestorsWithoutChangingFullPreferences() throws {
        let outline = try fixture()
        let fullCollapsed: Set<String> = ["root", "section", "deep", "other"]
        let fullRows = outline.visibleRows(collapsed: fullCollapsed)
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: outline, query: "",
                                  fullOutlineCollapsed: fullCollapsed, presentedBy: focus.presentationID))
        XCTAssertEqual(focus.collapsedHeadingIDs, ["deep"])
        XCTAssertEqual(focus.projection?.rows.map(\.id), ["section", "deep", "sibling"])
        XCTAssertTrue(focus.toggle("deep", in: outline, presentedBy: focus.presentationID))
        XCTAssertEqual(focus.projection?.rows.map(\.id), ["section", "deep", "leaf", "sibling"])
        XCTAssertEqual(fullCollapsed, ["root", "section", "deep", "other"])
        XCTAssertEqual(outline.visibleRows(collapsed: fullCollapsed), fullRows)
    }

    func testOriginalTitleMatcherIsScopedAndKeepsOnlyCurrentBranchAncestors() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: outline, query: "  CAFE  ",
                                  fullOutlineCollapsed: ["section", "deep"], presentedBy: focus.presentationID))
        let originalFilter = PinkhaDocumentOutlineFilter(outline: outline, query: "  CAFE  ")
        let projection = try XCTUnwrap(focus.projection)
        XCTAssertEqual(originalFilter.matchCount, 2)
        XCTAssertEqual(projection.matchCount, 1)
        XCTAssertEqual(projection.rows.map(\.id), ["section", "deep", "leaf"])
        XCTAssertTrue(projection.isMatch("leaf"))
        XCTAssertFalse(projection.isMatch("section"))
        XCTAssertFalse(projection.isMatch("other-leaf"))
        XCTAssertTrue(focus.updateQuery("תורה", in: outline, presentedBy: focus.presentationID))
        XCTAssertEqual(focus.projection?.rows.map(\.id), ["section", "sibling"])
        XCTAssertEqual(focus.projection?.matchCount, 1)
        XCTAssertTrue(focus.updateQuery("does not exist", in: outline, presentedBy: focus.presentationID))
        XCTAssertEqual(focus.projection?.rows.count, 0)
        XCTAssertEqual(focus.projection?.breadcrumbs.map(\.id), ["root", "section"])
    }

    func testOpaqueUTF8IDsRejectCanonicalAliasesAndPreserveTheOriginalBytes() throws {
        let exact = "e\u{0301}"
        let alias = "\u{00E9}"
        XCTAssertEqual(exact, alias)
        XCTAssertNotEqual(Data(exact.utf8), Data(alias.utf8))
        let outline = try PinkhaDocumentOutline(headings: [
            .init(id: exact, title: "כותרת e\u{0301}", level: 1),
            .init(id: "child/\u{200F}א", title: "Child", level: 3)
        ])
        var focus = PinkhaDocumentOutlineFocus()
        let originalToken = focus.presentationID
        XCTAssertFalse(focus.focus(on: alias, in: outline, query: "", fullOutlineCollapsed: [],
                                   presentedBy: originalToken))
        XCTAssertEqual(focus.presentationID, originalToken)
        XCTAssertTrue(focus.focus(on: exact, in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: originalToken))
        XCTAssertEqual(Data(try XCTUnwrap(focus.headingID).utf8), Data(exact.utf8))
        XCTAssertFalse(focus.rememberScrollAnchor(alias, presentedBy: focus.presentationID))
        XCTAssertTrue(focus.rememberScrollAnchor(exact, presentedBy: focus.presentationID))
        XCTAssertEqual(Data(try XCTUnwrap(focus.scrollAnchorID).utf8), Data(exact.utf8))
    }

    func testOriginalOutlineStillRejectsMalformedAndDuplicateNativeHeadings() throws {
        for heading in [
            PinkhaDocumentOutline.Heading(id: "", title: "Empty ID", level: 1),
            .init(id: "bad", title: "Below supported level", level: 0),
            .init(id: "bad", title: "Above supported level", level: 5)
        ] {
            XCTAssertThrowsError(try PinkhaDocumentOutline(headings: [heading]))
        }
        XCTAssertThrowsError(try PinkhaDocumentOutline(headings: [
            .init(id: "same", title: "A", level: 1), .init(id: "same", title: "B", level: 2)
        ]))
        XCTAssertThrowsError(try PinkhaDocumentOutline(headings: [
            .init(id: "\u{00E9}", title: "A", level: 1),
            .init(id: "e\u{0301}", title: "B", level: 2)
        ]))
        let empty = try PinkhaDocumentOutline(headings: [])
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertFalse(focus.focus(on: "missing", in: empty, query: "", fullOutlineCollapsed: [],
                                   presentedBy: focus.presentationID))
    }

    func testBranchCollapseRetiresHiddenScrollButNeverAcceptsOutsideOrNilAnchors() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        XCTAssertTrue(focus.rememberScrollAnchor("leaf", presentedBy: focus.presentationID))
        XCTAssertFalse(focus.rememberScrollAnchor("other", presentedBy: focus.presentationID))
        XCTAssertFalse(focus.rememberScrollAnchor(nil, presentedBy: focus.presentationID))
        XCTAssertEqual(focus.scrollAnchorID, "leaf")
        XCTAssertTrue(focus.toggle("deep", in: outline, presentedBy: focus.presentationID))
        XCTAssertNil(focus.scrollAnchorID)
        XCTAssertFalse(focus.rememberScrollAnchor("leaf", presentedBy: focus.presentationID))
        XCTAssertFalse(focus.toggle("other", in: outline, presentedBy: focus.presentationID))
        XCTAssertFalse(focus.toggle("sibling", in: outline, presentedBy: focus.presentationID))
    }

    func testReplacedFocusAndQueryRefuseEveryLatePresentationAction() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        let oldFocus = focus.presentationID
        XCTAssertTrue(focus.focus(on: "deep", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: oldFocus))
        XCTAssertFalse(focus.returnToFullOutline(presentedBy: oldFocus))
        XCTAssertFalse(focus.moveUp(in: outline, fullOutlineCollapsed: [], presentedBy: oldFocus))
        XCTAssertFalse(focus.toggle("deep", in: outline, presentedBy: oldFocus))
        XCTAssertFalse(focus.rememberScrollAnchor("leaf", presentedBy: oldFocus))
        XCTAssertFalse(focus.updateQuery("wrong", in: outline, presentedBy: oldFocus))
        XCTAssertFalse(focus.focus(on: "other", in: outline, query: "", fullOutlineCollapsed: [],
                                   presentedBy: oldFocus))
        let oldQuery = focus.presentationID
        XCTAssertTrue(focus.updateQuery("cafe", in: outline, presentedBy: oldQuery))
        XCTAssertFalse(focus.rememberScrollAnchor("leaf", presentedBy: oldQuery))
        XCTAssertEqual(focus.headingID, "deep")
        XCTAssertEqual(focus.query, "cafe")
    }

    func testRemovedOrDemotedHeadingFallsBackWithoutInventingAReplacementFocus() throws {
        let original = try fixture()
        let removed = try PinkhaDocumentOutline(headings: original.rows
            .filter { $0.id != "section" }.map(\.heading))
        for current in [removed, try PinkhaDocumentOutline(headings: [])] {
            var focus = PinkhaDocumentOutlineFocus()
            XCTAssertTrue(focus.focus(on: "section", in: original, query: "cafe",
                                      fullOutlineCollapsed: ["deep"], presentedBy: focus.presentationID))
            let old = focus.presentationID
            focus.refresh(outline: current)
            XCTAssertNil(focus.headingID)
            XCTAssertNil(focus.projection)
            XCTAssertEqual(focus.query, "")
            XCTAssertTrue(focus.collapsedHeadingIDs.isEmpty)
            XCTAssertTrue(focus.focusWasRemoved)
            XCTAssertFalse(focus.returnToFullOutline(presentedBy: old))
            XCTAssertTrue(focus.returnToFullOutline(presentedBy: focus.presentationID))
            XCTAssertFalse(focus.focusWasRemoved)
        }
    }

    func testRenameAndReparentUseTheCurrentOriginalPathAndBranchMembers() throws {
        let original = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: original, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        XCTAssertTrue(focus.rememberScrollAnchor("leaf", presentedBy: focus.presentationID))
        let changed = try PinkhaDocumentOutline(headings: [
            .init(id: "new-root", title: "New parent", level: 1),
            .init(id: "section", title: "שם חדש e\u{0301}", level: 3),
            .init(id: "replacement", title: "Replacement descendant", level: 4),
            .init(id: "other", title: "Outside", level: 1)
        ])
        focus.refresh(outline: changed)
        let p = try XCTUnwrap(focus.projection)
        XCTAssertEqual(p.breadcrumbs.map(\.id), ["new-root", "section"])
        XCTAssertEqual(p.rows, Array(changed.rows[1...2]))
        XCTAssertEqual(Data(p.root.heading.title.utf8), Data("שם חדש e\u{0301}".utf8))
        XCTAssertNil(focus.scrollAnchorID)
        XCTAssertFalse(focus.focusWasRemoved)
    }

    func testQueryIdentityUsesRawBytesAndFilteringDoesNotChangeBranchDisclosure() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: outline, query: "", fullOutlineCollapsed: ["deep"],
                                  presentedBy: focus.presentationID))
        XCTAssertTrue(focus.updateQuery("\u{00E9}", in: outline, presentedBy: focus.presentationID))
        let sameToken = focus.presentationID
        XCTAssertFalse(focus.updateQuery("\u{00E9}", in: outline, presentedBy: sameToken))
        XCTAssertEqual(focus.presentationID, sameToken)
        XCTAssertTrue(focus.updateQuery("e\u{0301}", in: outline, presentedBy: sameToken))
        XCTAssertNotEqual(focus.presentationID, sameToken)
        XCTAssertFalse(focus.toggle("deep", in: outline, presentedBy: focus.presentationID))
        XCTAssertEqual(focus.collapsedHeadingIDs, ["deep"])
        XCTAssertTrue(focus.updateQuery(" \n ", in: outline, presentedBy: focus.presentationID))
        XCTAssertFalse(try XCTUnwrap(focus.projection).isFiltering)
        XCTAssertEqual(focus.projection?.rows.map(\.id), ["section", "deep", "sibling"])
    }

    func testPresentationRetirementAndInvalidationRejectOldCallbacks() throws {
        let outline = try fixture()
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "section", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        let old = focus.presentationID
        focus.retirePresentation()
        XCTAssertEqual(focus.headingID, "section")
        XCTAssertFalse(focus.rememberScrollAnchor("leaf", presentedBy: old))
        XCTAssertTrue(focus.rememberScrollAnchor("leaf", presentedBy: focus.presentationID))
        let beforeInvalidation = focus.presentationID
        focus.invalidate()
        XCTAssertNil(focus.headingID)
        XCTAssertNil(focus.scrollAnchorID)
        XCTAssertNil(focus.projection)
        XCTAssertFalse(focus.focusWasRemoved)
        XCTAssertFalse(focus.focus(on: "section", in: outline, query: "", fullOutlineCollapsed: [],
                                   presentedBy: beforeInvalidation))
    }

    func testLargeOutlineKeepsOnlyTheSelectedOriginalContiguousBranchWithoutRecursion() throws {
        var headings: [PinkhaDocumentOutline.Heading] = []
        for chapter in 0..<2_000 {
            headings.append(.init(id: "root-\(chapter)", title: "Chapter \(chapter)", level: 1))
            headings.append(.init(id: "child-\(chapter)", title: "Child", level: 3))
            headings.append(.init(id: "leaf-\(chapter)", title: "Leaf", level: 4))
        }
        let outline = try PinkhaDocumentOutline(headings: headings)
        var focus = PinkhaDocumentOutlineFocus()
        XCTAssertTrue(focus.focus(on: "root-1234", in: outline, query: "", fullOutlineCollapsed: [],
                                  presentedBy: focus.presentationID))
        XCTAssertEqual(focus.projection?.rows.map(\.id), ["root-1234", "child-1234", "leaf-1234"])
        XCTAssertEqual(focus.projection?.rows, Array(outline.rows[3702...3704]))
        XCTAssertEqual(outline.rows.count, 6_000)
        // This checks membership and exact original order, not elapsed performance.
    }

    private func fixture() throws -> PinkhaDocumentOutline {
        try PinkhaDocumentOutline(headings: [
            .init(id: "root", title: "Root", level: 1),
            .init(id: "section", title: "Chapter", level: 2),
            .init(id: "deep", title: "Nested", level: 3),
            .init(id: "leaf", title: "Café e\u{0301}", level: 4),
            .init(id: "sibling", title: "תורה מקור", level: 3),
            .init(id: "other", title: "Other root", level: 1),
            .init(id: "other-leaf", title: "CAFE outside", level: 4)
        ])
    }
}
