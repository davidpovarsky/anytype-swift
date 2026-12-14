import Foundation
import XCTest
import PinkhaKit

final class PinkhaDocumentSearchResultBindingTests: XCTestCase {
    private typealias State = PinkhaDocumentSearchState

    private func pending(query: String = "needle") throws -> (state: State, request: State.Request) {
        var state = State()
        XCTAssertTrue(state.updateQuery(query))
        let request = try XCTUnwrap(state.begin())
        return (state, request)
    }

    private func complete(_ state: inout State, request: State.Request, text: String) {
        XCTAssertTrue(state.finish(request, candidates: [
            .init(blockID: "native-block", excerpt: text, highlights: [])
        ], liveTextBlockIDs: ["native-block"]))
    }

    func testSameQueryForeignResultDoesNotConsumePendingTicket() throws {
        var own = try pending()
        var foreign = try pending()
        XCTAssertNotEqual(own.request.id, foreign.request.id)
        XCTAssertTrue(own.request.query.utf8.elementsEqual(foreign.request.query.utf8))
        var review = PinkhaDocumentSectionSearch()
        let ticket = try XCTUnwrap(review.begin(own.request))
        complete(&foreign.state, request: foreign.request, text: "foreign result")

        XCTAssertFalse(review.complete(ticket, state: foreign.state))
        XCTAssertTrue(review.isCurrent(ticket))
        XCTAssertFalse(review.hasAcceptedResults)
        XCTAssertTrue(review.matches.isEmpty)

        complete(&own.state, request: own.request, text: "original result")
        XCTAssertTrue(review.complete(ticket, state: own.state))
        XCTAssertEqual(review.matches.map(\.excerpt), ["original result"])
        XCTAssertTrue(review.accepts(query: "needle"))
        XCTAssertFalse(review.complete(ticket, state: own.state))
    }

    func testCompletedOldRequestCannotSupplyANewerSameQueryTicket() throws {
        var own = try pending()
        var review = PinkhaDocumentSectionSearch()
        let oldTicket = try XCTUnwrap(review.begin(own.request))
        complete(&own.state, request: own.request, text: "old result")
        XCTAssertTrue(review.complete(oldTicket, state: own.state))
        let oldResults = own.state

        let nextRequest = try XCTUnwrap(own.state.begin())
        XCTAssertNotEqual(nextRequest.id, own.request.id)
        let nextTicket = try XCTUnwrap(review.begin(nextRequest))
        XCTAssertFalse(review.complete(nextTicket, state: oldResults))
        XCTAssertTrue(review.isCurrent(nextTicket))
        XCTAssertFalse(review.hasAcceptedResults)

        complete(&own.state, request: nextRequest, text: "new result")
        XCTAssertTrue(review.complete(nextTicket, state: own.state))
        XCTAssertEqual(review.matches.map(\.excerpt), ["new result"])
    }

    func testForeignEmptyResultIsNotAnAcceptedEmptyOriginalSearch() throws {
        var own = try pending()
        var foreign = try pending()
        var review = PinkhaDocumentSectionSearch()
        let ticket = try XCTUnwrap(review.begin(own.request))
        XCTAssertTrue(foreign.state.finish(foreign.request, candidates: [], liveTextBlockIDs: []))

        XCTAssertFalse(review.complete(ticket, state: foreign.state))
        XCTAssertFalse(review.hasAcceptedResults)
        XCTAssertTrue(review.isCurrent(ticket))
        XCTAssertTrue(own.state.finish(own.request, candidates: [], liveTextBlockIDs: []))
        XCTAssertTrue(review.complete(ticket, state: own.state))
        XCTAssertTrue(review.hasAcceptedResults)
        XCTAssertTrue(review.matches.isEmpty)
        XCTAssertNil(review.selectedIndex)
    }

    func testCopiedOriginalResultIsAcceptedOnceAndRetirementRejectsItsAction() throws {
        var own = try pending(query: "שָׁלוֹם")
        var review = PinkhaDocumentSectionSearch()
        let ticket = try XCTUnwrap(review.begin(own.request))
        complete(&own.state, request: own.request, text: "שָׁלוֹם 👩🏽‍💻 e\u{0301}")
        let copied = own.state
        XCTAssertEqual(copied, own.state)
        XCTAssertTrue(review.complete(ticket, state: copied))
        XCTAssertEqual(review.matches, own.state.matches)
        XCTAssertFalse(review.complete(ticket, state: copied))
        let action = try XCTUnwrap(review.action(for: try XCTUnwrap(review.matches.first).id))
        review.retireResults()
        XCTAssertFalse(review.complete(ticket, state: copied))
        XCTAssertFalse(review.select(action))
        XCTAssertFalse(review.hasAcceptedResults)
    }

    func testCompletedValueIdentityAndRetirementEqualityFollowOriginalRequests() throws {
        var first = try pending()
        var second = try pending()
        complete(&first.state, request: first.request, text: "identical excerpt")
        complete(&second.state, request: second.request, text: "identical excerpt")
        XCTAssertEqual(first.state.matches, second.state.matches)
        XCTAssertNotEqual(first.state, second.state)
        let copied = first.state
        XCTAssertFalse(first.state.updateQuery("needle"))
        XCTAssertEqual(first.state, copied)

        var changedA = first.state
        var changedB = second.state
        XCTAssertTrue(changedA.updateQuery("replacement"))
        XCTAssertTrue(changedB.updateQuery("replacement"))
        XCTAssertEqual(changedA, changedB)

        var invalidatedA = first.state
        var invalidatedB = second.state
        invalidatedA.invalidateResults()
        invalidatedB.invalidateResults()
        XCTAssertEqual(invalidatedA.phase, .refreshRequired)
        XCTAssertEqual(invalidatedA, invalidatedB)

        var resetA = first.state
        var resetB = second.state
        resetA.reset()
        resetB.reset()
        XCTAssertEqual(resetA, State())
        XCTAssertEqual(resetA, resetB)

        var failedA = first.state
        var failedB = second.state
        let requestA = try XCTUnwrap(failedA.begin())
        let requestB = try XCTUnwrap(failedB.begin())
        XCTAssertTrue(failedA.fail(requestA))
        XCTAssertTrue(failedB.fail(requestB))
        XCTAssertEqual(failedA.phase, .failed)
        XCTAssertEqual(failedA, failedB)
    }

    func testRejectedLateCallbacksPreserveAcceptedOriginalResultBinding() throws {
        var own = try pending()
        let foreign = try pending()
        var review = PinkhaDocumentSectionSearch()
        let ticket = try XCTUnwrap(review.begin(own.request))
        complete(&own.state, request: own.request, text: "preserved original")
        let original = own.state

        XCTAssertFalse(own.state.fail(foreign.request))
        XCTAssertFalse(own.state.finish(foreign.request, candidates: [], liveTextBlockIDs: []))
        XCTAssertFalse(own.state.finish(own.request, candidates: [], liveTextBlockIDs: []))
        XCTAssertEqual(own.state, original)
        XCTAssertTrue(review.complete(ticket, state: own.state))
        XCTAssertEqual(review.matches, original.matches)
    }
}
