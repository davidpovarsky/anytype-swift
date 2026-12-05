import XCTest
@testable import PinkhaKit

final class PinkhaDocumentOutlineFilterTests: XCTestCase {
    func testClearingQueryRestoresOriginalCollapsedOutline() throws {
        let outline = try outline([
            ("first", "ראשון", 1), ("child", "מבוקש", 2),
            ("sibling", "אחר", 2), ("last", "אחרון", 1)
        ])
        let collapsed: Set<String> = ["first"]
        let empty = PinkhaDocumentOutlineFilter(outline: outline, query: " \n ", collapsed: collapsed)
        XCTAssertFalse(empty.isFiltering)
        XCTAssertEqual(empty.rows, outline.visibleRows(collapsed: collapsed))
        XCTAssertEqual(empty.rows.map(\.id), ["first", "last"])
        let filtered = PinkhaDocumentOutlineFilter(outline: outline, query: "מבוקש", collapsed: collapsed)
        XCTAssertEqual(filtered.rows.map(\.id), ["first", "child"])
        let cleared = PinkhaDocumentOutlineFilter(outline: outline, query: "", collapsed: collapsed)
        XCTAssertEqual(cleared.rows, empty.rows)
        XCTAssertEqual(collapsed, ["first"])
    }

    func testHiddenMatchesKeepOnlyTheirOriginalAncestorsAndExactRows() throws {
        let outline = try outline([
            ("root-a", "Root A", 1), ("a-two", "Context A", 2),
            ("a-three", "Context B", 3), ("a-four", "Wanted first", 4),
            ("other-child", "Unrelated", 2), ("root-b", "Root B", 1),
            ("b-three", "Wanted second", 3), ("other-root", "Other", 1)
        ])
        let value = PinkhaDocumentOutlineFilter(outline: outline, query: "wanted",
            collapsed: ["root-a", "a-two", "a-three", "root-b"])
        XCTAssertEqual(value.rows.map(\.id), ["root-a", "a-two", "a-three", "a-four", "root-b", "b-three"])
        XCTAssertEqual(value.matchCount, 2)
        XCTAssertTrue(value.isMatch("a-four"))
        XCTAssertTrue(value.isMatch("b-three"))
        XCTAssertFalse(value.isMatch("a-three"))
        XCTAssertEqual(value.rows[3], outline.rows[3])
        XCTAssertEqual(value.rows.last?.parentID, "root-b")
        XCTAssertEqual(value.rows.last?.depth, 1)
    }

    func testMatchingAParentDoesNotInventMatchesInItsChildren() throws {
        let outline = try outline([
            ("root", "Wanted root", 1), ("child", "Unrelated child", 2),
            ("next", "Wanted next", 1), ("leaf", "Unrelated leaf", 4)
        ])
        let value = PinkhaDocumentOutlineFilter(outline: outline, query: "Wanted")
        XCTAssertEqual(value.rows.map(\.id), ["root", "next"])
        XCTAssertEqual(value.matchCount, 2)
        XCTAssertTrue(value.rows.allSatisfy { value.isMatch($0.id) })
        XCTAssertEqual(value.rows.first?.hasChildren, true)
    }

    func testHebrewAndLatinMatchingRetainsLiteralTitleAndIdentityBytes() throws {
        let title = "עִיּוּן Café e\u{0301} 👨‍👩‍👧‍👦"
        let identity = "block-e\u{0301}"
        let outline = try outline([(identity, title, 1), ("other", "שונה", 1)])
        let hebrew = PinkhaDocumentOutlineFilter(outline: outline, query: "עיון")
        let latin = PinkhaDocumentOutlineFilter(outline: outline, query: "CAFE")
        XCTAssertEqual(hebrew.rows, latin.rows)
        XCTAssertEqual(hebrew.matchCount, 1)
        XCTAssertEqual(Data(hebrew.rows[0].heading.title.utf8), Data(title.utf8))
        XCTAssertEqual(Data(hebrew.rows[0].id.utf8), Data(identity.utf8))
        XCTAssertTrue(hebrew.isMatch(identity))
        XCTAssertFalse(hebrew.isMatch("block-é"))
        XCTAssertEqual(PinkhaDocumentOutlineFilter(outline: outline, query: "👨‍👩‍👧‍👦").rows, hebrew.rows)
    }

    func testLiveRenameMoveAndRemovalUseCurrentOriginalHierarchy() throws {
        let first = try outline([("a", "First", 1), ("item", "Needle", 2), ("b", "Second", 1)])
        let moved = try outline([("a", "First", 1), ("b", "Second", 1), ("item", "Needle", 3)])
        XCTAssertEqual(PinkhaDocumentOutlineFilter(outline: first, query: "needle").rows.map(\.id), ["a", "item"])
        let movedRows = PinkhaDocumentOutlineFilter(outline: moved, query: "needle").rows
        XCTAssertEqual(movedRows.map(\.id), ["b", "item"])
        XCTAssertEqual(movedRows.last?.parentID, "b")
        let renamed = try outline([("a", "First", 1), ("b", "Second", 1), ("item", "Changed", 3)])
        XCTAssertTrue(PinkhaDocumentOutlineFilter(outline: renamed, query: "needle").rows.isEmpty)
        let removed = try outline([("a", "First", 1), ("b", "Second", 1)])
        XCTAssertTrue(PinkhaDocumentOutlineFilter(outline: removed, query: "needle").rows.isEmpty)
        XCTAssertEqual(PinkhaDocumentOutlineFilter(outline: first, query: "needle").rows.map(\.id), ["a", "item"])
    }

    func testNoMatchAndRetiredOutlineRemainEmpty() throws {
        let outline = try outline([("a", "First", 1), ("b", "Second", 2)])
        let absent = PinkhaDocumentOutlineFilter(outline: outline, query: "missing")
        XCTAssertTrue(absent.isFiltering)
        XCTAssertEqual(absent.matchCount, 0)
        XCTAssertTrue(absent.rows.isEmpty)
        let retired = PinkhaDocumentOutlineFilter(outline: nil, query: "First")
        XCTAssertTrue(retired.rows.isEmpty)
        XCTAssertFalse(retired.isMatch("a"))
        XCTAssertEqual(retired.matchCount, 0)
    }

    func testTenThousandHeadingsRetainOrderedFourLevelContext() throws {
        let headings = (0..<10_000).map { index in
            PinkhaDocumentOutline.Heading(id: "heading-\(index)",
                title: index == 9_999 ? "עיון אחרון" : "Heading \(index)", level: index % 4 + 1)
        }
        let outline = try PinkhaDocumentOutline(headings: headings)
        let started = Date()
        let value = PinkhaDocumentOutlineFilter(outline: outline, query: "אחרון",
            collapsed: Set(headings.filter { $0.level == 1 }.map(\.id)))
        let elapsed = Date().timeIntervalSince(started)
        XCTAssertEqual(value.rows.map(\.id), ["heading-9996", "heading-9997", "heading-9998", "heading-9999"])
        XCTAssertEqual(value.rows.map(\.depth), [0, 1, 2, 3])
        XCTAssertEqual(value.matchCount, 1)
        XCTAssertEqual(value.rows.last, outline.rows.last)
        print("OutlineFilter local Debug 10000 headings seconds=\(elapsed); diagnostic, not a device latency gate")
    }

    private func outline(_ values: [(String, String, Int)]) throws -> PinkhaDocumentOutline {
        try .init(headings: values.map { .init(id: $0.0, title: $0.1, level: $0.2) })
    }
}
