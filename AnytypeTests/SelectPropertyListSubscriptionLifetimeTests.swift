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

    func testOverlappingSameIDReplacementsKeepOneReaderAndDrainWithoutCancellation() async throws {
        try await withStatusTagReaderOverlapFixture { f in
            try await f.loadOriginalSource()
            f.startOverlappingReplacements()
            try await f.requireObservedOverlap()
            try await f.waitForCurrentReplacement()

            XCTAssertEqual(f.selected.activeReaders, 1)
            XCTAssertEqual(f.selected.maximumReaders, 1)
            XCTAssertTrue(f.finished.contains(f.replacementEntries[0]))
            XCTAssertFalse(f.finished.contains(f.replacementEntries[1]))
            XCTAssertFalse(f.wasCancelled("R0"))
            XCTAssertFalse(f.wasCancelled(f.replacementEntries[0]))
            XCTAssertFalse(f.wasCancelled(f.replacementEntries[1]))
            XCTAssertFalse(f.mutationAdmittedDuringOverlap)
            XCTAssertTrue(f.selected.calls.isEmpty)

            f.selected.publish(["b"])
            try await waitForStatusTag("current replacement consumes original publisher") {
                f.model.selectedOptionsIds == ["b"] && f.model.canMutate
            }
            // Both calls are synchronous on MainActor. The queued delivery must
            // encounter a retired reader before it can update the consumer.
            f.selected.publish(["queued-after-retirement"])
            f.model.onDisappear()
            try await f.waitForAllReadersWithoutCancellation()
            await Task.yield()

            XCTAssertEqual(f.model.selectedOptionsIds, ["b"])
            XCTAssertFalse(f.model.hasSelectedSnapshot)
            XCTAssertFalse(f.model.canMutate)
            XCTAssertFalse(f.workflow.parentReadReady)
            XCTAssertEqual(f.selected.activeReaders, 0)
            XCTAssertEqual(f.selected.maximumReaders, 1)
            XCTAssertTrue(f.allReadersFinished)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testCancellingSupersededStartDuringRealOverlapCannotRetireCurrentReader() async throws {
        try await withStatusTagReaderOverlapFixture { f in
            try await f.loadOriginalSource()
            f.startOverlappingReplacements {
                f.cancelFirstReplacement()
            }
            try await f.requireObservedOverlap()
            try await f.waitForCurrentReplacement()

            XCTAssertTrue(f.wasCancelled(f.replacementEntries[0]))
            XCTAssertFalse(f.wasCancelled(f.replacementEntries[1]))
            XCTAssertTrue(f.finished.contains(f.replacementEntries[0]))
            XCTAssertEqual(f.selected.activeReaders, 1)
            XCTAssertEqual(f.selected.maximumReaders, 1)
            XCTAssertFalse(f.mutationAdmittedDuringOverlap)

            f.selected.publish(["current-after-cancelled-start"])
            try await waitForStatusTag("superseded cleanup preserves current readiness") {
                f.model.selectedOptionsIds == ["current-after-cancelled-start"]
                    && f.model.hasSelectedSnapshot && f.workflow.parentReadReady
            }
            f.model.onDisappear()
            try await f.waitForAllReadersWithoutCancellation()
            XCTAssertEqual(f.selected.activeReaders, 0)
            XCTAssertFalse(f.model.hasSelectedSnapshot)
            XCTAssertFalse(f.workflow.parentReadReady)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testParentIdentityChangeDuringRealOverlapRejectsBothCapturedStarts() async throws {
        try await withStatusTagReaderOverlapFixture { f in
            try await f.loadOriginalSource()
            let oldID = try XCTUnwrap(f.model.readerID)
            f.startOverlappingReplacements {
                f.model.onDisappear()
                f.model.onAppear()
            }
            try await f.requireObservedOverlap()
            try await f.waitForAllReadersWithoutCancellation()

            let newID = try XCTUnwrap(f.model.readerID)
            XCTAssertNotEqual(newID, oldID)
            XCTAssertEqual(f.selected.activeReaders, 0)
            XCTAssertEqual(f.selected.maximumReaders, 1)
            XCTAssertFalse(f.model.hasSelectedSnapshot)
            XCTAssertFalse(f.model.hasCurrentSearch)
            XCTAssertFalse(f.model.optionSelected("a"))
            XCTAssertFalse(f.workflow.parentReadReady)
            XCTAssertFalse(f.wasCancelled("R0"))
            XCTAssertFalse(f.wasCancelled(f.replacementEntries[0]))
            XCTAssertFalse(f.wasCancelled(f.replacementEntries[1]))
            XCTAssertTrue(f.selected.calls.isEmpty)

            f.selected.publish(["fresh-parent"])
            f.startFreshCurrentReader()
            try await waitForStatusTag("fresh identity alone may subscribe") {
                f.model.selectedOptionsIds == ["fresh-parent"] && f.model.hasSelectedSnapshot
            }
            XCTAssertEqual(f.selected.activeReaders, 1)
            XCTAssertEqual(f.selected.maximumReaders, 1)
            XCTAssertFalse(f.model.canMutate) // A new original catalog read is still required.
            f.model.onDisappear()
            try await f.waitForAllReadersWithoutCancellation()
            XCTAssertEqual(f.selected.activeReaders, 0)
            XCTAssertTrue(f.allReadersFinished)
        }
    }
}


/// Uses the existing original-protocol publisher/counters and the real VM.
/// Priority only arranges the attempt: each test must observe R0 cancelled
/// while its real owner still holds the snapshot, or fail without qualification.
@MainActor
private final class StatusTagReaderOverlapFixture {
    let selected: StatusTagSelectedModel
    let search: StatusTagSearchService
    let output: StatusTagOutput
    let workflow: SelectPropertyWorkflow
    let model: SelectPropertyListViewModel
    private(set) var replacementEntries: [String] = []
    private(set) var finished: Set<String> = []
    private(set) var observedOverlap = false
    private(set) var mutationAdmittedDuringOverlap = false
    private var readers: [String: Task<Void, Never>] = [:]
    private var capturedReaderID: UUID?
    private var onSecondEntry: (@MainActor () -> Void)?

    init() {
        let config = statusTagConfiguration()
        let selected = StatusTagSelectedModel(config: config, ids: ["a"])
        let search = StatusTagSearchService()
        let output = StatusTagOutput()
        let workflow = SelectPropertyWorkflow(configuration: config)
        self.selected = selected
        self.search = search
        self.output = output
        self.workflow = workflow
        model = SelectPropertyListViewModel(
            style: .tag,
            configuration: config,
            relationSelectedOptionsModel: selected,
            searchService: search,
            output: output,
            workflow: workflow
        )
    }

    var allReadersFinished: Bool { finished.count == readers.count }

    func wasCancelled(_ label: String) -> Bool {
        readers[label]?.isCancelled ?? false
    }

    func loadOriginalSource() async throws {
        model.onAppear()
        capturedReaderID = try XCTUnwrap(model.readerID)
        start("R0", readerID: capturedReaderID, priority: .background)
        try await waitForStatusTag("R0 original publisher snapshot") {
            self.model.hasSelectedSnapshot && self.selected.activeReaders == 1
        }
        let request = model.searchRequest
        let task = Task { @MainActor [model] in await model.searchTextChanged(request: request) }
        _ = try await search.waitForCall(0)
        try await search.complete(0, options: [statusTagOption("a"), statusTagOption("b")])
        await task.value
        XCTAssertTrue(model.canMutate)
        XCTAssertEqual(selected.activeReaders, 1)
    }

    func startOverlappingReplacements(onSecondEntry: (@MainActor () -> Void)? = nil) {
        self.onSecondEntry = onSecondEntry
        // Enqueue both actual calls before yielding this MainActor turn. No
        // fabricated reader, finish event or replacement implementation is used.
        start("A", readerID: capturedReaderID, priority: .userInitiated)
        start("B", readerID: capturedReaderID, priority: .userInitiated)
    }

    func startFreshCurrentReader() {
        start("fresh", readerID: model.readerID, priority: .userInitiated)
    }

    func cancelFirstReplacement() {
        guard let first = replacementEntries.first else { return }
        readers[first]?.cancel()
    }

    private func start(_ label: String, readerID: UUID?, priority: TaskPriority) {
        precondition(readers[label] == nil)
        readers[label] = Task(priority: priority) { @MainActor [self] in
            if label == "A" || label == "B" {
                replacementEntries.append(label)
                if replacementEntries.count == 2 {
                    // retire() has cancelled the real Combine subscription, but
                    // R0's owner defer has not cleared its original snapshot.
                    observedOverlap = selected.activeReaders == 0
                        && model.hasSelectedSnapshot && !finished.contains("R0")
                    if observedOverlap {
                        mutationAdmittedDuringOverlap = model.optionSelected("a")
                        let action = onSecondEntry
                        onSecondEntry = nil
                        action?()
                    }
                }
            }
            await model.startSelectedOptionsSubscription(readerID: readerID)
            finished.insert(label)
        }
    }

    func requireObservedOverlap() async throws {
        try await waitForStatusTag("two real replacement entries") {
            self.replacementEntries.count == 2
        }
        XCTAssertTrue(observedOverlap, "The required R0-owner overlap must actually occur.")
        guard observedOverlap else {
            throw StatusTagFixtureError.timeout("required real R0-owner overlap was not established")
        }
        XCTAssertFalse(mutationAdmittedDuringOverlap)
        XCTAssertTrue(selected.calls.isEmpty)
    }

    func waitForCurrentReplacement() async throws {
        let superseded = try XCTUnwrap(replacementEntries.first)
        try await waitForStatusTag("superseded start returns and one current reader remains") {
            self.finished.contains("R0") && self.finished.contains(superseded)
                && self.selected.activeReaders == 1 && self.model.hasSelectedSnapshot
        }
        XCTAssertEqual(selected.maximumReaders, 1)
        XCTAssertTrue(model.canMutate)
        XCTAssertTrue(workflow.parentReadReady)
    }

    func waitForAllReadersWithoutCancellation() async throws {
        // Success is established before the emergency cleanup below. An
        // orphaned losing task times out; cleanup cancellation cannot pass it.
        try await waitForStatusTag("all real reader invocations return without extra cancellation") {
            self.allReadersFinished
        }
        for task in readers.values { await task.value }
        XCTAssertEqual(selected.activeReaders, 0)
    }

    func cleanupAfterResult() async {
        onSecondEntry = nil
        model.onDisappear()
        for task in readers.values { task.cancel() }
        selected.close()
        await search.close()
        for task in readers.values { await task.value }
    }
}

@MainActor
private func withStatusTagReaderOverlapFixture(
    _ body: @MainActor (StatusTagReaderOverlapFixture) async throws -> Void
) async throws {
    let fixture = StatusTagReaderOverlapFixture()
    do {
        try await body(fixture)
        await fixture.cleanupAfterResult()
    } catch {
        await fixture.cleanupAfterResult()
        throw error
    }
}
