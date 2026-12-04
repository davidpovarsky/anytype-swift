import XCTest
@testable import PinkhaKit

final class PinkhaRevisionHistoryPageTests: XCTestCase {
    private func row(_ id: String, time: TimeInterval = 1_700_000_000) -> PinkhaRevisionHistoryEntry {
        .init(id: id, date: Date(timeIntervalSince1970: time))
    }

    func testFirstPageKeepsNativeOrderAndDeduplicatesExactRevisionIDs() throws {
        let newest = row("newest", time: 30)
        let middle = row("middle", time: 20)
        let oldest = row("oldest", time: 10)
        var history = PinkhaRevisionHistoryPage()
        try history.replace(with: [newest, middle, row("newest", time: 999), oldest])

        XCTAssertEqual(history.entries, [newest, middle, oldest])
        XCTAssertEqual(history.nextCursor, "oldest")
        XCTAssertEqual(history.choices(bookmarks: []).map(\.id), ["newest", "middle", "oldest"])
    }

    func testOlderPageExtendsThreeHundredNativeRowsWithoutLosingOverlapOrSelection() throws {
        let first = (1...300).reversed().map { row("revision-\($0)", time: TimeInterval($0)) }
        let older = row("revision-0", time: 0)
        var history = PinkhaRevisionHistoryPage()
        try history.replace(with: first)
        let selected = "revision-175"
        let selectionBefore = history.choices(bookmarks: []).first { $0.id == selected }

        XCTAssertTrue(try history.append([first.last!, older, older], after: "revision-1"))
        XCTAssertEqual(history.entries, first + [older])
        XCTAssertEqual(history.nextCursor, "revision-0")
        XCTAssertEqual(history.choices(bookmarks: [], selectedIDs: [selected]).first { $0.id == selected },
                       selectionBefore)
    }

    func testEmptyAndNonprogressPagesEndPagingAndKeepAcceptedRows() throws {
        let accepted = [row("second"), row("first")]
        var emptyPage = PinkhaRevisionHistoryPage()
        try emptyPage.replace(with: accepted)
        XCTAssertTrue(try emptyPage.append([], after: "first"))
        XCTAssertEqual(emptyPage.entries, accepted)
        XCTAssertNil(emptyPage.nextCursor)

        var repeatedPage = PinkhaRevisionHistoryPage()
        try repeatedPage.replace(with: accepted)
        XCTAssertTrue(try repeatedPage.append([row("first"), row("second")], after: "first"))
        XCTAssertEqual(repeatedPage.entries, accepted)
        XCTAssertNil(repeatedPage.nextCursor)
        XCTAssertFalse(try repeatedPage.append([row("older")], after: "second"))
        XCTAssertEqual(repeatedPage.entries, accepted)
    }

    func testPageThatLoopsToAnAcceptedCursorCannotCauseRepeatedLoads() throws {
        let accepted = [row("new"), row("cursor")]
        let older = row("older")
        var history = PinkhaRevisionHistoryPage()
        try history.replace(with: accepted)

        XCTAssertTrue(try history.append([older, row("new")], after: "cursor"))
        XCTAssertEqual(history.entries, accepted + [older])
        XCTAssertNil(history.nextCursor)
    }

    func testInvalidPagePreservesAcceptedRowsAndCursorForRetry() throws {
        let accepted = [row("new"), row("cursor")]
        var history = PinkhaRevisionHistoryPage()
        try history.replace(with: accepted)
        XCTAssertThrowsError(try history.append([row("older"), row("")], after: "cursor")) {
            XCTAssertEqual($0 as? PinkhaRevisionError, .invalidRevision)
        }
        XCTAssertEqual(history.entries, accepted)
        XCTAssertEqual(history.nextCursor, "cursor")
        XCTAssertThrowsError(try history.replace(with: [row("")])) {
            XCTAssertEqual($0 as? PinkhaRevisionError, .invalidRevision)
        }
        XCTAssertEqual(history.entries, accepted)
        XCTAssertEqual(history.nextCursor, "cursor")

        XCTAssertTrue(try history.append([row("older")], after: "cursor"))
        XCTAssertEqual(history.entries, accepted + [row("older")])
    }

    func testStaleCursorResponseAfterRefreshDoesNotAlterTheNewPage() throws {
        var history = PinkhaRevisionHistoryPage()
        try history.replace(with: [row("old-cursor")])
        let refreshed = [row("latest"), row("new-cursor")]
        try history.replace(with: refreshed)

        XCTAssertFalse(try history.append([row("stale-older")], after: "old-cursor"))
        XCTAssertEqual(history.entries, refreshed)
        XCTAssertEqual(history.nextCursor, "new-cursor")
    }

    func testAllNamedEditionsRemainSelectableWithoutFabricatingNativeDates() throws {
        var history = PinkhaRevisionHistoryPage()
        try history.replace(with: [row("loaded", time: 321)])
        let first = PinkhaRevisionBookmark(id: "name-1", nativeRevisionID: "not-loaded",
            name: "לפני שינוי המהלך", createdAt: Date(timeIntervalSince1970: 100))
        let alias = PinkhaRevisionBookmark(id: "name-2", nativeRevisionID: "not-loaded",
            name: "מהדורה נוספת לאותו נוסח", createdAt: Date(timeIntervalSince1970: 200))
        let namedLoaded = PinkhaRevisionBookmark(id: "name-3", nativeRevisionID: "loaded",
            name: "נוסח חדש", createdAt: Date(timeIntervalSince1970: 999))
        let remaining = (0..<253).map {
            PinkhaRevisionBookmark(id: "bookmark-\($0)", nativeRevisionID: "older-\($0)", name: "מהדורה \($0)")
        }
        let bookmarks = [first, alias, namedLoaded] + remaining
        let choices = history.choices(bookmarks: bookmarks, selectedIDs: ["not-loaded"])

        XCTAssertEqual(choices.count, 255)
        XCTAssertEqual(choices.first?.id, "not-loaded")
        XCTAssertEqual(choices.first?.names, [first.name, alias.name])
        XCTAssertNil(choices.first?.nativeDate)
        XCTAssertEqual(choices.first { $0.id == "loaded" }?.nativeDate, Date(timeIntervalSince1970: 321))
        XCTAssertEqual(Set(choices.map(\.id)), Set(bookmarks.map(\.nativeRevisionID)))
        XCTAssertEqual(bookmarks.count, 256)
        XCTAssertEqual(first.createdAt, Date(timeIntervalSince1970: 100))
    }

    func testSelectedOlderRevisionKeepsItsRealDateAcrossRefreshAndReturnsToLoadedPages() throws {
        let older = row("selected-older", time: 100)
        var history = PinkhaRevisionHistoryPage()
        try history.replace(with: [row("current"), row("cursor")])
        try history.append([older], after: "cursor")
        let selection = history.choices(bookmarks: []).first { $0.id == older.id }

        try history.replace(with: [row("newest"), row("next-cursor")],
                            preservingSelection: [older.id, "unknown"])
        XCTAssertFalse(history.entries.contains { $0.id == older.id })
        XCTAssertEqual(history.choices(bookmarks: [], selectedIDs: [older.id]).first { $0.id == older.id },
                       selection)
        XCTAssertFalse(history.choices(bookmarks: [], selectedIDs: ["unknown"]).contains { $0.id == "unknown" })
        XCTAssertFalse(history.choices(bookmarks: []).contains { $0.id == older.id })

        try history.append([older], after: "next-cursor")
        XCTAssertEqual(history.entries.filter { $0.id == older.id }, [older])
        XCTAssertEqual(history.choices(bookmarks: [], selectedIDs: [older.id]).filter { $0.id == older.id }.count, 1)

        try history.replace(with: [row("replacement")], preservingSelection: [])
        XCTAssertFalse(history.choices(bookmarks: [], selectedIDs: [older.id]).contains { $0.id == older.id })
    }
}
