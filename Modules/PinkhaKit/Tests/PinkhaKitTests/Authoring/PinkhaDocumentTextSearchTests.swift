import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentTextSearchTests: XCTestCase {
    private func find(_ query: String, _ texts: String...) throws -> [PinkhaDocumentSearchState.Candidate] {
        try PinkhaDocumentTextSearch.matches(for: query,
            in: texts.enumerated().map { .init(id: "\($0.offset)", text: $0.element) })
    }

    private func highlighted(_ candidates: [PinkhaDocumentSearchState.Candidate]) -> [[String]] {
        candidates.map { row in row.highlights.map { (row.excerpt as NSString).substring(with: $0) } }
    }

    /// The engine's search returns one best match for each document, which hid the rest.
    func testEveryParagraphWithTheWordIsFoundInDocumentOrder() throws {
        let result = try find("דברים", "דברים בעניין", "פסקה חדשה", "עוד דברים")
        XCTAssertEqual(result.map(\.blockID), ["0", "2"])
        XCTAssertEqual(highlighted(result), [["דברים"], ["דברים"]])
        XCTAssertEqual(result.map(\.excerpt), ["דברים בעניין", "עוד דברים"])
    }

    func testAWordTwiceInOneParagraphIsMarkedTwice() throws {
        XCTAssertEqual(highlighted(try find("דין", "דין אוכל ודין פסולת")), [["דין", "דין"]])
    }

    func testPointsDoNotMatterOnEitherSideAndAreHighlightedWithTheirLetters() throws {
        let pointed = "אֵת הַשַּׁבָּת בְּרָכָה"
        XCTAssertEqual(highlighted(try find("השבת", pointed)), [["הַשַּׁבָּת"]])
        XCTAssertEqual(highlighted(try find("הַשַּׁבָּת", "את השבת")), [["השבת"]])
        // The same letters stored as presentation forms.
        XCTAssertEqual(highlighted(try find("שבת", "\u{FB2A}\u{05B7}\u{FB31}\u{05B8}ת")).map(\.count), [1])
    }

    func testQuotesMaqafSpacesAndCase() throws {
        XCTAssertEqual(highlighted(try find("שו\"ע", "עיין שו״ע שם")), [["שו״ע"]])
        XCTAssertEqual(highlighted(try find("על כן", "עַל־כֵּן יעזב")), [["עַל־כֵּן"]])
        XCTAssertEqual(highlighted(try find("  על   כן ", "על\u{00A0}כן")), [["על\u{00A0}כן"]])
        XCTAssertEqual(highlighted(try find("CAFE", "Le Café")), [["Café"]])
    }

    func testWordsApartAreFoundOnlyWhenAllAreInTheParagraph() throws {
        let result = try find("מלאכת שבת", "מלאכת בורר בשבת", "מלאכת בורר", "מלאכת שבת ועוד שבת")
        XCTAssertEqual(result.map(\.blockID), ["0", "2"])
        XCTAssertEqual(highlighted(result), [["מלאכת", "שבת"], ["מלאכת שבת"]])
    }

    func testNothingToSearchFindsNothing() throws {
        XCTAssertTrue(try find(" \n", "טקסט").isEmpty)
        XCTAssertTrue(try find("\u{05B7}", "טַקסט").isEmpty)
        XCTAssertTrue(try find("אין", "", "טקסט").isEmpty)
    }

    func testFarOccurrencesInALongParagraphGetTheirOwnRows() throws {
        let filler = Array(repeating: "מילים", count: 80).joined(separator: " ")
        let text = "תחילה סוגיה \(filler) סוגיה \(filler) סוגיה"
        let result = try find("סוגיה", text)
        XCTAssertEqual(highlighted(result), [["סוגיה"], ["סוגיה"], ["סוגיה"]])
        XCTAssertTrue(result.allSatisfy { $0.excerpt.count <= PinkhaDocumentTextSearch.excerptLength + 2 })
        XCTAssertFalse(result[0].excerpt.hasPrefix("…"))
        XCTAssertTrue(result[0].excerpt.hasSuffix("…"))
        XCTAssertTrue(result[1].excerpt.hasPrefix("…מילים"))
        XCTAssertFalse(result[2].excerpt.hasSuffix("…"))
    }

    /// Row ends fall in different places for each distance; none may drop a match.
    func testNoOccurrenceIsLostAtTheEndOfARow() throws {
        for gap in 0...200 {
            let text = "אב גד" + String(repeating: "x", count: gap) + "אב גד 👩🏽‍💻" + String(repeating: "y ", count: 90) + "אב גד"
            XCTAssertEqual(highlighted(try find("אב גד", text)).flatMap { $0 }, ["אב גד", "אב גד", "אב גד"], "\(gap)")
        }
    }

    func testStateAcceptsEveryRowWithItsHighlights() async throws {
        var state = PinkhaDocumentSearchState()
        state.updateQuery("השבת")
        let request = try XCTUnwrap(state.begin())
        let rows = try await PinkhaDocumentTextSearch.candidates(for: request.query, in: [
            .init(id: "a", text: "👩🏽‍💻 הַשַּׁבָּת"), .init(id: "b", text: "השבת והשבת")
        ])
        XCTAssertTrue(state.finish(request, candidates: rows, liveTextBlockIDs: ["a", "b"]))
        XCTAssertEqual(state.matches.map(\.blockID), ["a", "b"])
        XCTAssertEqual(state.matches.map(\.highlights.count), [1, 2])
    }
}
