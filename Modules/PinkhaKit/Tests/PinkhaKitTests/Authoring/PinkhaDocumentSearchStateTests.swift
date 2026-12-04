import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentSearchStateTests: XCTestCase {
    func testExplicitAdmissionAndByteExactQueryRetirement() throws {
        var state = PinkhaDocumentSearchState()
        XCTAssertNil(state.begin())
        XCTAssertTrue(state.updateQuery("\u{00E9}"))
        let first = try XCTUnwrap(state.begin())
        XCTAssertEqual(state.phase, .loading)
        XCTAssertNil(state.begin())
        XCTAssertFalse(state.updateQuery("\u{00E9}"))
        XCTAssertTrue(state.isCurrent(first))
        XCTAssertTrue(state.updateQuery("e\u{0301}"))
        XCTAssertFalse(state.isCurrent(first))
        XCTAssertFalse(state.finish(first, candidates: [.init(blockID: "b", excerpt: "old", highlights: [])],
                                    liveTextBlockIDs: ["b"]))
        let second = try XCTUnwrap(state.begin())
        XCTAssertNotEqual(first.id, second.id)
        XCTAssertTrue(second.query.utf8.elementsEqual("e\u{0301}".utf8))
        XCTAssertTrue(state.finish(second, candidates: [], liveTextBlockIDs: []))
        XCTAssertEqual(state.phase, .results)
    }

    func testContentChangesRetirePendingAndDisplayedMatchesWithoutLosingQuery() throws {
        var state = PinkhaDocumentSearchState()
        state.updateQuery("שָׁלוֹם")
        let pending = try XCTUnwrap(state.begin())
        state.invalidateResults()
        XCTAssertEqual(state.phase, .refreshRequired)
        XCTAssertEqual(state.query, "שָׁלוֹם")
        XCTAssertFalse(state.finish(pending, candidates: [], liveTextBlockIDs: []))
        let current = try XCTUnwrap(state.begin())
        XCTAssertTrue(state.finish(current, candidates: [.init(blockID: "b", excerpt: "שָׁלוֹם", highlights: [])],
                                   liveTextBlockIDs: ["b"]))
        XCTAssertEqual(state.matches.count, 1)
        state.invalidateResults()
        XCTAssertTrue(state.matches.isEmpty)
        XCTAssertEqual(state.phase, .refreshRequired)
        XCTAssertEqual(state.query, "שָׁלוֹם")
        state.reset()
        XCTAssertEqual(state.query, "")
        XCTAssertEqual(state.phase, .idle)
        XCTAssertNil(state.activeRequest)
    }

    func testLateFailureCannotRetireNewerRequestAndBlankQueryDoesNotRun() throws {
        var state = PinkhaDocumentSearchState()
        state.updateQuery(" \n\t")
        XCTAssertNil(state.begin())
        state.updateQuery("first")
        let first = try XCTUnwrap(state.begin())
        state.updateQuery("second")
        let second = try XCTUnwrap(state.begin())
        XCTAssertFalse(state.fail(first))
        XCTAssertTrue(state.isCurrent(second))
        XCTAssertEqual(state.phase, .loading)
        XCTAssertTrue(state.fail(second))
        XCTAssertEqual(state.phase, .failed)
        let retry = try XCTUnwrap(state.begin())
        XCTAssertNotEqual(retry.id, second.id)
        XCTAssertFalse(state.fail(second))
        XCTAssertTrue(state.finish(retry, candidates: [], liveTextBlockIDs: []))
        XCTAssertFalse(state.finish(second, candidates: [], liveTextBlockIDs: []))
        XCTAssertEqual(state.phase, .results)
    }

    func testProjectionKeepsOriginalSnippetsAndRepeatedBlocksButRejectsUnknownAndByteAliasedIDs() throws {
        var state = PinkhaDocumentSearchState()
        state.updateQuery("מקור")
        let request = try XCTUnwrap(state.begin())
        let composed = "\u{00E9}"
        let decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let original = "שָׁלוֹם 👩🏽‍💻 — source"
        let candidates: [PinkhaDocumentSearchState.Candidate] = [
            .init(blockID: "native-b", excerpt: original, highlights: []),
            .init(blockID: "native-b", excerpt: "another returned excerpt", highlights: []),
            .init(blockID: "missing", excerpt: "discard", highlights: []),
            .init(blockID: "", excerpt: "not a native block", highlights: []),
            .init(blockID: decomposed, excerpt: "wrong native bytes", highlights: []),
            .init(blockID: composed, excerpt: "exact native bytes", highlights: []),
            .init(blockID: "native-b", excerpt: "", highlights: [])
        ]
        XCTAssertTrue(state.finish(request, candidates: candidates, liveTextBlockIDs: ["native-b", composed, ""]))
        XCTAssertEqual(state.matches.map(\.blockID), ["native-b", "native-b", composed])
        guard state.matches.count == 3 else { return }
        XCTAssertTrue(state.matches[0].excerpt.utf8.elementsEqual(original.utf8))
        XCTAssertEqual(state.matches[1].excerpt, "another returned excerpt")
        XCTAssertEqual(Set(state.matches.map(\.id)).count, 3)
        XCTAssertTrue(state.matches[2].blockID.utf8.elementsEqual(composed.utf8))
    }

    func testUTF16RangesRejectSurrogateSplitsAndInvalidBoundsWhileRetainingPointedHebrew() throws {
        var state = PinkhaDocumentSearchState()
        state.updateQuery("שלום")
        let request = try XCTUnwrap(state.begin())
        let text = "שָׁלוֹם 👩🏽‍💻 Latin"
        let original = text as NSString
        let hebrew = original.range(of: "שָׁלוֹם")
        let emoji = original.range(of: "👩🏽‍💻")
        let latin = original.range(of: "Latin")
        let invalid = [
            NSRange(location: NSNotFound, length: 1),
            NSRange(location: -1, length: 1),
            NSRange(location: 0, length: Int.max),
            NSRange(location: 0, length: 0),
            NSRange(location: original.length + 1, length: 1),
            NSRange(location: emoji.location, length: 1),
            NSRange(location: emoji.location + 1, length: 1)
        ]
        XCTAssertTrue(state.finish(request, candidates: [
            .init(blockID: "b", excerpt: text, highlights: [hebrew, emoji, latin] + invalid)
        ], liveTextBlockIDs: ["b"]))
        let match = try XCTUnwrap(state.matches.first)
        XCTAssertTrue(match.excerpt.utf8.elementsEqual(text.utf8))
        XCTAssertEqual(match.highlights, [hebrew, emoji, latin])
    }

    func testSearchFacetRoundTripPreservesLegacyDefaultsWithoutPersistingQuery() throws {
        var transient = PinkhaDocumentSearchState()
        transient.updateQuery("private search text")
        _ = transient.begin()
        let original = PinkhaSidebarState(lastVisitedBlockID: "original-block",
                                          documentFacet: .search, taskScrollAnchorID: "task")
        let data = try JSONEncoder().encode(original)
        let decoded = try JSONDecoder().decode(PinkhaSidebarState.self, from: data)
        XCTAssertEqual(decoded, original)
        XCTAssertEqual(decoded.documentFacet, .search)
        XCTAssertFalse(String(decoding: data, as: UTF8.self).contains(transient.query))
        let legacy = try JSONDecoder().decode(PinkhaSidebarState.self, from: Data("{}".utf8))
        XCTAssertEqual(legacy.page, .document)
        XCTAssertEqual(legacy.documentFacet, .outline)
        var unchanged = original
        unchanged.rememberFacetScrollAnchor("b", facet: .search, liveBlockIDs: ["b"])
        XCTAssertEqual(unchanged, original)
    }
}
