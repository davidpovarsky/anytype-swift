import Foundation
import XCTest
import SwiftUI
import Services
@testable import Anytype

@MainActor
final class SelectPropertyListSubscriptionLifetimeTests: XCTestCase {
    func testOriginalSearchUsesExactUnicodeQueryKeyAndSpace() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            f.model.searchText = "  עברית e\u{0301} 👩🏽‍💻  "
            let task = f.startSearch()
            let call = try await f.search.waitForCall(0)
            XCTAssertEqual(Array(call.text.utf8), Array(f.model.searchText.utf8))
            XCTAssertEqual(call.key, "property-A")
            XCTAssertEqual(call.spaceID, "space-A")
            XCTAssertEqual(call.excludedIDs, [])
            try await f.search.complete(0, options: [])
            await task.value
        }
    }

    func testNewQueryInvalidatesRowsBeforeNextAsyncSearchStarts() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            f.model.searchText = "חדש"
            XCTAssertFalse(f.model.hasCurrentSearch)
            XCTAssertFalse(f.model.optionSelected("a"))
            XCTAssertFalse(f.model.onClear())
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testOlderSuccessCannotReplaceLatestQueryResults() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            f.model.searchText = "A"
            let older = f.startSearch()
            _ = try await f.search.waitForCall(0)
            f.model.searchText = "B"
            let latest = f.startSearch()
            _ = try await f.search.waitForCall(1)
            try await f.search.complete(1, options: [statusTagOption("b")])
            await latest.value
            try await f.search.complete(0, options: [statusTagOption("a")])
            await older.value
            XCTAssertEqual(f.model.options.map(\.id), ["b"])
            XCTAssertTrue(f.model.hasCurrentSearch)
        }
    }

    func testABAQueryDoesNotAcceptFirstAAfterSecondA() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            f.model.searchText = "A"
            let first = f.startSearch()
            _ = try await f.search.waitForCall(0)
            f.model.searchText = "B"
            let middle = f.startSearch()
            _ = try await f.search.waitForCall(1)
            f.model.searchText = "A"
            let last = f.startSearch()
            _ = try await f.search.waitForCall(2)
            try await f.search.complete(2, options: [statusTagOption("new-A")])
            await last.value
            try await f.search.complete(0, options: [statusTagOption("old-A")])
            try await f.search.complete(1, options: [statusTagOption("B")])
            await first.value
            await middle.value
            XCTAssertEqual(f.model.options.map(\.id), ["new-A"])
        }
    }

    func testDuplicateSameRequestUsesLatestActualSearchInvocation() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            let older = f.startSearch()
            _ = try await f.search.waitForCall(0)
            let newer = f.startSearch()
            _ = try await f.search.waitForCall(1)
            try await f.search.complete(1, options: [statusTagOption("new")])
            await newer.value
            try await f.search.complete(0, options: [statusTagOption("old")])
            await older.value
            XCTAssertEqual(f.model.options.map(\.id), ["new"])
            XCTAssertFalse(f.model.isSearching)
        }
    }

    func testOlderFailureCannotReplaceCurrentSuccessfulResult() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            let older = f.startSearch()
            _ = try await f.search.waitForCall(0)
            f.model.searchText = "new"
            let newer = f.startSearch()
            _ = try await f.search.waitForCall(1)
            try await f.search.complete(1, options: [statusTagOption("new")])
            await newer.value
            try await f.search.fail(0)
            await older.value
            XCTAssertFalse(f.model.searchFailed)
            XCTAssertTrue(f.model.hasCurrentSearch)
            XCTAssertEqual(f.model.options.map(\.id), ["new"])
        }
    }

    func testCurrentFailureIsNotAnEmptyCatalogAndSafeRetryUsesOriginalRead() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            let failed = f.startSearch()
            _ = try await f.search.waitForCall(0)
            try await f.search.fail(0)
            await failed.value
            XCTAssertTrue(f.model.searchFailed)
            XCTAssertFalse(f.model.isEmpty)
            XCTAssertFalse(f.model.hasCurrentSearch)
            f.model.retrySearch()
            let retry = f.startSearch()
            let call = try await f.search.waitForCall(1)
            XCTAssertEqual(call.text, "")
            try await f.search.complete(1, options: [])
            await retry.value
            try await waitForStatusTag("genuine empty catalog with selected snapshot") { f.model.isEmpty }
            XCTAssertFalse(f.model.searchFailed)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testReadOnlySearchThenSelectedEmissionReprojectsOriginalRows() async throws {
        try await withStatusTagFixture(editable: false, selectedIDs: ["b"]) { f in
            f.model.onAppear()
            let search = f.startSearch()
            _ = try await f.search.waitForCall(0)
            try await f.search.complete(0, options: [statusTagOption("a"), statusTagOption("b")])
            await search.value
            XCTAssertTrue(f.model.options.isEmpty)
            XCTAssertFalse(f.model.isEmpty)
            _ = f.appear()
            try await waitForStatusTag("readonly selected row") { f.model.options.map(\.id) == ["b"] }
            XCTAssertFalse(f.model.canMutate)
        }
    }

    func testMultiSelectionOrderTracksOriginalPublisherWithoutAnotherSearch() async throws {
        try await withStatusTagFixture(selectedIDs: ["b", "a"]) { f in
            try await f.load([statusTagOption("a"), statusTagOption("b"), statusTagOption("c")])
            XCTAssertEqual(f.model.options.map(\.id), ["b", "a", "c"])
            f.selected.publish(["c", "b"])
            try await waitForStatusTag("new selected order") { f.model.options.map(\.id) == ["c", "b", "a"] }
            let count = await f.search.count
            XCTAssertEqual(count, 1)
        }
    }

    func testSingleSelectionPreservesOriginalCatalogOrder() async throws {
        try await withStatusTagFixture(mode: .single, selectedIDs: ["b"]) { f in
            try await f.load()
            XCTAssertEqual(f.model.options.map(\.id), ["a", "b"])
            f.selected.publish(["a"])
            try await waitForStatusTag("single original selected value") { f.model.selectedOptionsIds == ["a"] }
            XCTAssertEqual(f.model.options.map(\.id), ["a", "b"])
        }
    }

    func testReadonlySelectionChangesRemainReadableWithoutEditPermission() async throws {
        try await withStatusTagFixture(editable: false, selectedIDs: ["a"]) { f in
            try await f.load()
            f.selected.publish(["b"])
            try await waitForStatusTag("readonly original update") { f.model.options.map(\.id) == ["b"] }
            XCTAssertFalse(f.model.canClear)
            XCTAssertFalse(f.model.canMutate)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testReplacingOwnedReaderDrainsOldSubscriptionBeforeNewOne() async throws {
        try await withStatusTagFixture { f in
            let old = f.appear()
            try await waitForStatusTag("first reader") { f.model.hasSelectedSnapshot }
            let replacement = f.appear()
            await old.value
            try await waitForStatusTag("replacement reader") { f.model.hasSelectedSnapshot && f.selected.activeReaders == 1 }
            XCTAssertEqual(f.selected.maximumReaders, 1)
            replacement.cancel()
            await replacement.value
            XCTAssertEqual(f.selected.activeReaders, 0)
        }
    }

    func testRetiredQueuedPublisherValueCannotUpdateHiddenParent() async throws {
        try await withStatusTagFixture(selectedIDs: ["a"]) { f in
            let read = f.appear()
            try await waitForStatusTag("first selected snapshot") { f.model.selectedOptionsIds == ["a"] }
            f.selected.publish(["queued-old"])
            f.model.onDisappear()
            await read.value
            XCTAssertEqual(f.model.selectedOptionsIds, ["a"])
            XCTAssertFalse(f.model.hasSelectedSnapshot)
        }
    }

    func testNewReaderReadsLatestOriginalValueAfterOldDeliveryWasRetired() async throws {
        try await withStatusTagFixture(selectedIDs: ["a"]) { f in
            let old = f.appear()
            try await waitForStatusTag("first selected snapshot") { f.model.hasSelectedSnapshot }
            f.selected.publish(["b"])
            f.model.onDisappear()
            await old.value
            _ = f.appear()
            try await waitForStatusTag("fresh publisher snapshot") { f.model.selectedOptionsIds == ["b"] }
            XCTAssertTrue(f.model.hasSelectedSnapshot)
            XCTAssertEqual(f.selected.maximumReaders, 1)
        }
    }

    func testPublisherCompletionRetiresOnlyConsumerAndPreventsFurtherMutation() async throws {
        try await withStatusTagFixture { f in
            let read = f.appear()
            try await waitForStatusTag("live original publisher") { f.model.hasSelectedSnapshot }
            f.selected.finishPublisher()
            await read.value
            XCTAssertEqual(f.selected.activeReaders, 0)
            XCTAssertFalse(f.model.hasSelectedSnapshot)
            XCTAssertFalse(f.model.optionSelected("a"))
        }
    }

    func testCancelledSearchResultCannotBecomeCurrentAndStopsLoadingAtReturn() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            let task = f.startSearch()
            _ = try await f.search.waitForCall(0)
            task.cancel()
            try await f.search.complete(0, options: [statusTagOption("old")])
            await task.value
            XCTAssertFalse(f.model.hasCurrentSearch)
            XCTAssertTrue(f.model.options.isEmpty)
            XCTAssertFalse(f.model.isSearching)
        }
    }

    func testStaleCapturedSearchRequestDoesNotCallOriginalService() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            let old = f.model.searchRequest
            f.model.searchText = "new"
            await f.model.searchTextChanged(request: old)
            let count = await f.search.count
            XCTAssertEqual(count, 0)
        }
    }

    func testOldPresentationSearchCannotPopulateReturnedParent() async throws {
        try await withStatusTagFixture { f in
            _ = f.appear()
            let old = f.startSearch()
            _ = try await f.search.waitForCall(0)
            f.model.onDisappear()
            _ = f.appear()
            let fresh = f.startSearch()
            _ = try await f.search.waitForCall(1)
            try await f.search.complete(1, options: [statusTagOption("new")])
            await fresh.value
            try await f.search.complete(0, options: [statusTagOption("old")])
            await old.value
            XCTAssertEqual(f.model.options.map(\.id), ["new"])
        }
    }

    func testSearchAndPublisherUpdatesDoNotClearMutationUncertainty() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            try f.selected.fail(0)
            try await f.waitForIdle()
            f.model.retrySearch()
            let read = f.startSearch()
            _ = try await f.search.waitForCall(1)
            try await f.search.complete(1, options: [statusTagOption("a"), statusTagOption("b")])
            await read.value
            f.selected.publish([])
            try await waitForStatusTag("new optimistic emission") { f.model.selectedOptionsIds.isEmpty }
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertTrue(f.model.hasCurrentSearch)
            XCTAssertFalse(f.model.optionSelected("b"))
        }
    }

    func testReappearanceAndNewReaderDoNotPretendAuthoritativeRecovery() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            try f.selected.fail(0)
            try await f.waitForIdle()
            f.model.onDisappear()
            try await f.load()
            XCTAssertTrue(f.model.hasCurrentSearch)
            XCTAssertTrue(f.model.hasSelectedSnapshot)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertFalse(f.model.canMutate)
        }
    }

    func testReadSearchCanContinueDuringRetainedMutationWithoutAdmittingAnotherWrite() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            f.model.searchText = "b"
            let task = f.startSearch()
            _ = try await f.search.waitForCall(1)
            try await f.search.complete(1, options: [statusTagOption("b")])
            await task.value
            XCTAssertEqual(f.model.options.map(\.id), ["b"])
            XCTAssertFalse(f.model.optionSelected("b"))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.calls, [.select("a")])
        }
    }

    func testChangedOriginalConfigRejectsLateSearchAndPublisherValues() async throws {
        try await withStatusTagFixture(selectedIDs: ["a"]) { f in
            _ = f.appear()
            try await waitForStatusTag("selected source") { f.model.hasSelectedSnapshot }
            let task = f.startSearch()
            _ = try await f.search.waitForCall(0)
            f.selected.config = statusTagConfiguration(objectID: "another-object")
            f.selected.publish(["foreign"])
            try await f.search.complete(0, options: [statusTagOption("foreign")])
            await task.value
            XCTAssertFalse(f.model.hasCurrentSearch)
            XCTAssertEqual(f.model.selectedOptionsIds, ["a"])
            XCTAssertFalse(f.model.canMutate)
        }
    }
}
