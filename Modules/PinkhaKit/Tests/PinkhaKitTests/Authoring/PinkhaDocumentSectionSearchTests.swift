import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentSectionSearchTests: XCTestCase {
    private func input(branchID: String = "b", branchTitle: String = "Branch",
                       order: [String]? = nil) throws -> PinkhaDocumentSectionContents.Input {
        let outline = try PinkhaDocumentOutline(headings: [
            .init(id: "a", title: "Root", level: 1),
            .init(id: branchID, title: branchTitle, level: 2),
            .init(id: "c", title: "Nested", level: 4),
            .init(id: "d", title: "Sibling", level: 2),
            .init(id: "z", title: "Last", level: 1)
        ])
        return try .init(outline: outline,
            orderedBlockIDs: order ?? ["prefix", "a", "pa", branchID, "pb", "c", "pc", "d", "pd", "z", "pz"],
            taskIDs: ["pb"], attachmentIDs: [], linkIDs: [])
    }

    private func candidate(_ id: String, text: String = "needle",
                           ranges: [NSRange] = []) -> PinkhaDocumentSearchState.Candidate {
        .init(blockID: id, excerpt: text, highlights: ranges)
    }

    private func finish(_ review: inout PinkhaDocumentSectionSearch,
                        query: String = "needle",
                        candidates: [PinkhaDocumentSearchState.Candidate]) throws -> PinkhaDocumentSearchState {
        var state = PinkhaDocumentSearchState()
        XCTAssertTrue(state.updateQuery(query))
        let request = try XCTUnwrap(state.begin())
        let ticket = try XCTUnwrap(review.begin(request))
        XCTAssertTrue(state.finish(request, candidates: candidates,
                                   liveTextBlockIDs: Set(candidates.map(\.blockID))))
        XCTAssertTrue(review.complete(ticket, state: state))
        return state
    }

    func testChapterUsesOriginalNestedLogicalIntervalAndExcludesFollowingSibling() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        let state = try finish(&review, candidates: ["prefix", "pa", "b", "pb", "c", "pc", "d", "pd"].map { candidate($0) })
        XCTAssertEqual(review.section?.orderedBlockIDs, ["b", "pb", "c", "pc"])
        XCTAssertEqual(review.matches.map(\.blockID), ["b", "pb", "c", "pc"])
        XCTAssertEqual(state.matches.count, 8)
        XCTAssertEqual(review.section?.breadcrumbs.map(\.id), ["a", "b"])
    }

    func testRootAndFinalChapterUseTheOriginalFullBoundaries() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("a", presentedBy: review.presentationID))
        _ = try finish(&review, candidates: ["pa", "pc", "pd", "pz"].map { candidate($0) })
        XCTAssertEqual(review.matches.map(\.blockID), ["pa", "pc", "pd"])
        XCTAssertTrue(review.chooseChapter("z", presentedBy: review.presentationID))
        _ = try finish(&review, candidates: ["prefix", "z", "pz"].map { candidate($0) })
        XCTAssertEqual(review.section?.orderedBlockIDs, ["z", "pz"])
        XCTAssertEqual(review.matches.map(\.blockID), ["z", "pz"])
    }

    func testWholeDocumentKeepsOriginalOrderAndDoesNotRequireAnOutline() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: nil)
        let state = try finish(&review, candidates: [candidate("outside"), candidate("pb"), candidate("outside", text: "second")])
        XCTAssertTrue(review.isAvailable)
        XCTAssertFalse(review.isChapter)
        XCTAssertEqual(review.matches, state.matches)
        XCTAssertEqual(review.matches.map(\.blockID), ["outside", "pb", "outside"])
    }

    func testRepeatedOriginalExcerptsKeepIDsFullBytesAndUTF16Highlights() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        let text = "אב 😀 e\u{0301} needle"
        let range = NSRange(location: 3, length: 2)
        let state = try finish(&review, candidates: [
            candidate("pb", text: text, ranges: [range]), candidate("pa"),
            candidate("pb", text: "whole second excerpt", ranges: [NSRange(location: 6, length: 6)])
        ])
        XCTAssertEqual(review.matches.map(\.id), [state.matches[0].id, state.matches[2].id])
        XCTAssertEqual(Data(review.matches[0].excerpt.utf8), Data(text.utf8))
        XCTAssertEqual(review.matches[0].highlights, [range])
        XCTAssertEqual(review.matches[1], state.matches[2])
        XCTAssertEqual(review.matches.count, 2)
    }

    func testOriginalInvalidUTF16RangesAreNotReintroducedByFiltering() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        let state = try finish(&review, candidates: [
            candidate("pb", text: "😀x", ranges: [NSRange(location: 1, length: 1), NSRange(location: 0, length: 2)])
        ])
        XCTAssertEqual(review.matches, state.matches)
        XCTAssertEqual(review.matches.first?.highlights, [NSRange(location: 0, length: 2)])
    }

    func testRawNativeIdentityDoesNotFoldCanonicallyEquivalentMembership() throws {
        let nfd = "cafe\u{0301}"
        let nfc = "caf\u{00e9}"
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input(branchID: nfd))
        XCTAssertFalse(review.chooseChapter(nfc, presentedBy: review.presentationID))
        XCTAssertTrue(review.chooseChapter(nfd, presentedBy: review.presentationID))
        _ = try finish(&review, candidates: [candidate(nfc), candidate("pb")])
        XCTAssertEqual(review.matches.map(\.blockID), ["pb"])
        XCTAssertEqual(Data(try XCTUnwrap(review.headingID).utf8), Data(nfd.utf8))
    }

    func testOriginalDuplicateContainerIdentityRefusalIsPreserved() throws {
        XCTAssertThrowsError(try PinkhaDocumentOutline(headings: [
            .init(id: "é", title: "One", level: 1), .init(id: "e\u{0301}", title: "Two", level: 1)
        ]))
        let outline = try PinkhaDocumentOutline(headings: [.init(id: "a", title: "A", level: 1)])
        XCTAssertThrowsError(try PinkhaDocumentSectionContents.Input(outline: outline,
            orderedBlockIDs: ["a", "é", "e\u{0301}"], taskIDs: [], attachmentIDs: [], linkIDs: []))
    }

    func testReturnedEmptyIsDistinctFromNoAcceptedSearch() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        XCTAssertFalse(review.hasAcceptedResults)
        XCTAssertTrue(review.matches.isEmpty)
        _ = try finish(&review, candidates: [candidate("pa")])
        XCTAssertTrue(review.hasAcceptedResults)
        XCTAssertTrue(review.matches.isEmpty)
        XCTAssertNil(review.selectedIndex)
        XCTAssertTrue(review.accepts(query: "needle"))
        review.retireResults()
        XCTAssertFalse(review.hasAcceptedResults)
        XCTAssertFalse(review.accepts(query: "needle"))
    }

    func testMissingChapterNeverSilentlyBroadensToWholeDocument() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        _ = try finish(&review, candidates: [candidate("pb")])
        review.refresh(input: nil)
        XCTAssertTrue(review.isChapter)
        XCTAssertEqual(review.headingID, "b")
        XCTAssertFalse(review.isAvailable)
        XCTAssertNil(review.section)
        XCTAssertTrue(review.matches.isEmpty)
        var state = PinkhaDocumentSearchState()
        state.updateQuery("needle")
        XCTAssertNil(review.begin(try XCTUnwrap(state.begin())))
        XCTAssertTrue(review.showWholeDocument(presentedBy: review.presentationID))
        XCTAssertTrue(review.isAvailable)
        XCTAssertFalse(review.isChapter)
        _ = try finish(&review, candidates: [candidate("pa")])
        XCTAssertEqual(review.matches.map(\.blockID), ["pa"])
    }

    func testHeadingDemotionKeepsUnavailableScopeUntilExplicitChoice() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        let changed = try PinkhaDocumentSectionContents.Input(
            outline: .init(headings: [.init(id: "a", title: "Root", level: 1), .init(id: "z", title: "Last", level: 1)]),
            orderedBlockIDs: ["a", "b", "pb", "z"], taskIDs: [], attachmentIDs: [], linkIDs: [])
        review.refresh(input: changed)
        XCTAssertEqual(review.headingID, "b")
        XCTAssertFalse(review.isAvailable)
        XCTAssertTrue(review.chooseChapter("z", presentedBy: review.presentationID))
        XCTAssertTrue(review.isAvailable)
        XCTAssertEqual(review.section?.root.id, "z")
    }

    func testFullNativeRefreshRetiresResultsEvenWhenVisibleHeadingsAreEqual() throws {
        let original = try input()
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: original)
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        _ = try finish(&review, candidates: [candidate("pb")])
        let action = try XCTUnwrap(review.action(for: review.matches[0].id))
        let token = review.presentationID
        review.refresh(input: original)
        XCTAssertNotEqual(review.presentationID, token)
        XCTAssertTrue(review.matches.isEmpty)
        XCTAssertFalse(review.select(action))
        XCTAssertEqual(review.section?.orderedBlockIDs, ["b", "pb", "c", "pc"])
    }

    func testCompleteOrderReplacementRebuildsMembershipBeforeNextResult() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        review.refresh(input: try input(order: ["prefix", "a", "pa", "b", "c", "pc", "d", "pb", "pd", "z", "pz"]))
        _ = try finish(&review, candidates: [candidate("pb"), candidate("pc")])
        XCTAssertEqual(review.matches.map(\.blockID), ["pc"])
        XCTAssertEqual(review.section?.orderedBlockIDs, ["b", "c", "pc"])
    }

    func testOldReadCannotCompleteAfterScopeReplacement() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        var state = PinkhaDocumentSearchState()
        state.updateQuery("needle")
        let request = try XCTUnwrap(state.begin())
        let ticket = try XCTUnwrap(review.begin(request))
        XCTAssertTrue(review.chooseChapter("z", presentedBy: review.presentationID))
        XCTAssertTrue(state.finish(request, candidates: [candidate("pb")], liveTextBlockIDs: ["pb"]))
        XCTAssertFalse(review.complete(ticket, state: state))
        XCTAssertEqual(review.headingID, "z")
        XCTAssertFalse(review.hasAcceptedResults)
    }

    func testOriginalSameQueryNewRequestCannotReviveAnOldAction() throws {
        var review = PinkhaDocumentSectionSearch()
        let first = try finish(&review, candidates: [candidate("pb", text: "first")])
        let action = try XCTUnwrap(review.action(for: first.matches[0].id))
        let second = try finish(&review, candidates: [candidate("pb", text: "replacement")])
        XCTAssertEqual(first.matches[0].id, second.matches[0].id)
        XCTAssertFalse(review.select(action))
        XCTAssertEqual(review.matches[0].excerpt, "replacement")
    }

    func testRawQueryMismatchDoesNotAcceptEquivalentUnicodeSpelling() throws {
        var review = PinkhaDocumentSectionSearch()
        var first = PinkhaDocumentSearchState()
        first.updateQuery("é")
        let request = try XCTUnwrap(first.begin())
        let ticket = try XCTUnwrap(review.begin(request))
        var other = PinkhaDocumentSearchState()
        other.updateQuery("e\u{0301}")
        let otherRequest = try XCTUnwrap(other.begin())
        other.finish(otherRequest, candidates: [candidate("pb")], liveTextBlockIDs: ["pb"])
        XCTAssertFalse(review.complete(ticket, state: other))
        XCTAssertFalse(review.hasAcceptedResults)
        first.finish(request, candidates: [candidate("pb")], liveTextBlockIDs: ["pb"])
        XCTAssertTrue(review.complete(ticket, state: first))
        XCTAssertTrue(review.accepts(query: "é"))
        XCTAssertFalse(review.accepts(query: "e\u{0301}"))
    }

    func testLoadingFailedAndUnfinishedOriginalStatesAreNotResults() throws {
        var review = PinkhaDocumentSectionSearch()
        var state = PinkhaDocumentSearchState()
        state.updateQuery("needle")
        let request = try XCTUnwrap(state.begin())
        let ticket = try XCTUnwrap(review.begin(request))
        XCTAssertFalse(review.complete(ticket, state: state))
        XCTAssertTrue(state.fail(request))
        XCTAssertFalse(review.complete(ticket, state: state))
        XCTAssertFalse(review.hasAcceptedResults)
        review.retireResults()
        XCTAssertFalse(review.isCurrent(ticket))
    }

    func testRepeatedBeginDoesNotReplaceAnAdmittedRead() throws {
        var review = PinkhaDocumentSectionSearch()
        var first = PinkhaDocumentSearchState()
        first.updateQuery("first")
        let firstRequest = try XCTUnwrap(first.begin())
        let ticket = try XCTUnwrap(review.begin(firstRequest))
        var next = PinkhaDocumentSearchState()
        next.updateQuery("next")
        XCTAssertNil(review.begin(try XCTUnwrap(next.begin())))
        XCTAssertTrue(review.isCurrent(ticket))
        first.finish(firstRequest, candidates: [], liveTextBlockIDs: [])
        XCTAssertTrue(review.complete(ticket, state: first))
        XCTAssertTrue(review.hasAcceptedResults)
    }

    func testPreviousNextAndDirectSelectionKeepOriginalResultOrderWithoutWrapping() throws {
        var review = PinkhaDocumentSectionSearch()
        _ = try finish(&review, candidates: [candidate("pb"), candidate("pb", text: "second"), candidate("pc")])
        XCTAssertEqual(review.selectedIndex, 0)
        XCTAssertNil(review.adjacentAction(offset: -1))
        XCTAssertNil(review.adjacentAction(offset: 2))
        let next = try XCTUnwrap(review.adjacentAction(offset: 1))
        XCTAssertTrue(review.select(next))
        XCTAssertEqual(review.selectedIndex, 1)
        let last = try XCTUnwrap(review.action(for: review.matches[2].id))
        XCTAssertTrue(review.select(last))
        XCTAssertEqual(review.selectedIndex, 2)
        XCTAssertNil(review.adjacentAction(offset: 1))
        XCTAssertTrue(review.select(try XCTUnwrap(review.adjacentAction(offset: -1))))
        XCTAssertEqual(review.selectedIndex, 1)
        XCTAssertNil(review.action(for: "invented"))
    }

    func testStaleScopeButtonsCannotResetOrReplaceTheCurrentChapter() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input())
        let old = review.presentationID
        XCTAssertTrue(review.chooseChapter("b", presentedBy: old))
        XCTAssertFalse(review.showWholeDocument(presentedBy: old))
        XCTAssertFalse(review.chooseChapter("z", presentedBy: old))
        XCTAssertEqual(review.headingID, "b")
        XCTAssertFalse(review.chooseChapter("missing", presentedBy: review.presentationID))
        XCTAssertEqual(review.headingID, "b")
    }

    func testResetClearsAllPriorDocumentTextAndRequiresFreshInputForAChapter() throws {
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: try input(branchTitle: "private prior title"))
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        _ = try finish(&review, candidates: [candidate("pb", text: "private old excerpt")])
        let old = try XCTUnwrap(review.action(for: review.matches[0].id))
        review.reset()
        XCTAssertNil(review.headingID)
        XCTAssertNil(review.section)
        XCTAssertTrue(review.matches.isEmpty)
        XCTAssertFalse(review.hasAcceptedResults)
        XCTAssertFalse(review.select(old))
        XCTAssertFalse(review.chooseChapter("b", presentedBy: review.presentationID))
    }

    func testLargeLogicalChapterUsesCachedMembershipAndKeepsRepeatedOriginalExcerpts() throws {
        let ids = (0..<2_000).map { "block-\($0)" }
        let outline = try PinkhaDocumentOutline(headings: [
            .init(id: "a", title: "A", level: 1), .init(id: "z", title: "Z", level: 1)])
        let original = try PinkhaDocumentSectionContents.Input(outline: outline,
            orderedBlockIDs: ["a"] + ids + ["z", "outside"], taskIDs: [], attachmentIDs: [], linkIDs: [])
        var review = PinkhaDocumentSectionSearch()
        review.refresh(input: original)
        XCTAssertTrue(review.chooseChapter("a", presentedBy: review.presentationID))
        let rows = ids.map { candidate($0) } + [candidate("outside"), candidate("block-1999", text: "last repeated")]
        _ = try finish(&review, candidates: rows)
        XCTAssertEqual(review.matches.count, 2_001)
        XCTAssertEqual(review.section?.orderedBlockIDs.count, 2_001)
        let generation = review.presentationID
        for match in review.matches {
            XCTAssertNotNil(review.action(for: match.id))
        }
        XCTAssertEqual(review.presentationID, generation)
        XCTAssertEqual(review.matches.last?.excerpt, "last repeated")
    }

    func testSuspendedOriginalCompletionCannotReadmitAfterSameInputRefresh() async throws {
        var review = PinkhaDocumentSectionSearch()
        let original = try input()
        review.refresh(input: original)
        XCTAssertTrue(review.chooseChapter("b", presentedBy: review.presentationID))
        var state = PinkhaDocumentSearchState()
        state.updateQuery("needle")
        let request = try XCTUnwrap(state.begin())
        let ticket = try XCTUnwrap(review.begin(request))
        let gate = CompletionGate()
        let pending = Task { await gate.wait() }
        await gate.waitUntilSuspended()
        review.refresh(input: original)
        await gate.release()
        await pending.value
        XCTAssertTrue(state.finish(request, candidates: [candidate("pb")], liveTextBlockIDs: ["pb"]))
        XCTAssertFalse(review.complete(ticket, state: state))
        XCTAssertFalse(review.hasAcceptedResults)
        XCTAssertTrue(review.matches.isEmpty)
    }
}

private actor CompletionGate {
    private var continuation: CheckedContinuation<Void, Never>?
    private var admission: CheckedContinuation<Void, Never>?
    private var suspended = false
    func wait() async {
        await withCheckedContinuation { continuation in
            self.continuation = continuation
            suspended = true
            admission?.resume()
            admission = nil
        }
    }
    func waitUntilSuspended() async {
        if suspended { return }
        await withCheckedContinuation { admission = $0 }
    }
    func release() {
        continuation?.resume()
        continuation = nil
    }
}
