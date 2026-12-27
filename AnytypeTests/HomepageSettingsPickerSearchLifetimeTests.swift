import Foundation
import XCTest
import Services
@testable import Anytype

/// Component coverage of the original Home picker VM and SearchService.
/// The controlled middle-service boundary supplies completion order only.
/// This does not claim real-network, mounted App, or device acceptance.
@MainActor
final class HomepageSettingsPickerSearchLifetimeTests: XCTestCase {

    func testCurrentSuccessPreservesOriginalRequestAndArchiveFiltering() async throws {
        try await withFixture { fixture in
            let attempt = fixture.startSearch("בְּרָכוֹת 23 / עמוד")
            let request = try await fixture.waitForRequest(at: 0)
            XCTAssertEqual(request.fullText, "בְּרָכוֹת 23 / עמוד")
            XCTAssertEqual(request.spaceId, fixture.spaceID)
            XCTAssertEqual(request.limit, 100)
            XCTAssertEqual(request.offset, 0)
            XCTAssertTrue(request.keys.isEmpty)
            XCTAssertFalse(request.filters.isEmpty)
            XCTAssertFalse(request.sorts.isEmpty)

            let first = fixture.details("first")
            let archived = fixture.details("archived", archived: true)
            let deleted = fixture.details("deleted", deleted: true)
            let last = fixture.details("last")
            try await fixture.middle.complete(0, with: [first, archived, deleted, last])
            try await fixture.waitForSearch(attempt)

            XCTAssertEqual(fixture.model.objects, [first, last])
            XCTAssertTrue(fixture.model.isSearchCompleted)
            XCTAssertEqual(fixture.model.searchText, request.fullText)
            XCTAssertFalse(fixture.model.dismiss)
        }
    }

    func testCurrentFailurePreservesOriginalEmptyCompletedState() async throws {
        try await withFixture { fixture in
            fixture.model.objects = [fixture.details("previous")]
            fixture.model.isSearchCompleted = false
            let attempt = fixture.startSearch("current")
            _ = try await fixture.waitForRequest(at: 0)
            try await fixture.middle.fail(0)
            try await fixture.waitForSearch(attempt)

            XCTAssertTrue(fixture.model.objects.isEmpty)
            XCTAssertTrue(fixture.model.isSearchCompleted)
            XCTAssertFalse(fixture.model.dismiss)
        }
    }

    func testOlderSuccessCannotReplaceNewerResultsWithoutTaskCancellation() async throws {
        try await withFixture { fixture in
            let old = fixture.startSearch("first query")
            _ = try await fixture.waitForRequest(at: 0)
            let current = fixture.startSearch("second query")
            _ = try await fixture.waitForRequest(at: 1)
            let expected = [fixture.details("second-result")]
            try await fixture.middle.complete(1, with: expected)
            try await fixture.waitForSearch(current)

            XCTAssertFalse(fixture.isCancelled(old))
            try await fixture.middle.complete(0, with: [fixture.details("first-result")])
            try await fixture.waitForSearch(old)
            XCTAssertEqual(fixture.model.objects, expected)
            XCTAssertTrue(fixture.model.isSearchCompleted)
            XCTAssertEqual(fixture.model.searchText, "second query")
        }
    }

    func testOlderFailureCannotClearNewerResultsWithoutTaskCancellation() async throws {
        try await withFixture { fixture in
            let old = fixture.startSearch("old")
            _ = try await fixture.waitForRequest(at: 0)
            let current = fixture.startSearch("new")
            _ = try await fixture.waitForRequest(at: 1)
            let expected = [fixture.details("new-result")]
            try await fixture.middle.complete(1, with: expected)
            try await fixture.waitForSearch(current)

            XCTAssertFalse(fixture.isCancelled(old))
            try await fixture.middle.fail(0)
            try await fixture.waitForSearch(old)
            XCTAssertEqual(fixture.model.objects, expected)
            XCTAssertTrue(fixture.model.isSearchCompleted)
        }
    }

    func testChangedInputRejectsSuccessBeforeReplacementSearchStarts() async throws {
        try await withFixture { fixture in
            let retained = [fixture.details("retained")]
            fixture.model.objects = retained
            fixture.model.isSearchCompleted = false
            let old = fixture.startSearch("old input")
            _ = try await fixture.waitForRequest(at: 0)
            fixture.model.searchText = "new input"

            XCTAssertFalse(fixture.isCancelled(old))
            try await fixture.middle.complete(0, with: [fixture.details("obsolete")])
            try await fixture.waitForSearch(old)
            XCTAssertEqual(fixture.model.objects, retained)
            XCTAssertFalse(fixture.model.isSearchCompleted)
            let count = await fixture.middle.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testChangedInputRejectsFailureBeforeReplacementSearchStarts() async throws {
        try await withFixture { fixture in
            let retained = [fixture.details("retained")]
            fixture.model.objects = retained
            fixture.model.isSearchCompleted = false
            let old = fixture.startSearch("old input")
            _ = try await fixture.waitForRequest(at: 0)
            fixture.model.searchText = "new input"

            XCTAssertFalse(fixture.isCancelled(old))
            try await fixture.middle.fail(0)
            try await fixture.waitForSearch(old)
            XCTAssertEqual(fixture.model.objects, retained)
            XCTAssertFalse(fixture.model.isSearchCompleted)
        }
    }

    func testSameQueryNewAttemptRetiresEarlierCompletion() async throws {
        try await withFixture { fixture in
            let old = fixture.startSearch("same query")
            _ = try await fixture.waitForRequest(at: 0)
            let current = fixture.startSearch("same query")
            _ = try await fixture.waitForRequest(at: 1)
            let expected = [fixture.details("fresh-same-query-result")]
            try await fixture.middle.complete(1, with: expected)
            try await fixture.waitForSearch(current)

            XCTAssertFalse(fixture.isCancelled(old))
            try await fixture.middle.complete(0, with: [fixture.details("older-same-query-result")])
            try await fixture.waitForSearch(old)
            XCTAssertEqual(fixture.model.objects, expected)
            XCTAssertTrue(fixture.model.isSearchCompleted)
        }
    }

    func testReturningToEarlierQueryRetainsOnlyTheLatestAttempt() async throws {
        try await withFixture { fixture in
            let firstA = fixture.startSearch("א")
            _ = try await fixture.waitForRequest(at: 0)
            let middleB = fixture.startSearch("ב")
            _ = try await fixture.waitForRequest(at: 1)
            let currentA = fixture.startSearch("א")
            _ = try await fixture.waitForRequest(at: 2)
            let expected = [fixture.details("latest-A")]
            try await fixture.middle.complete(2, with: expected)
            try await fixture.waitForSearch(currentA)

            XCTAssertFalse(fixture.isCancelled(firstA))
            XCTAssertFalse(fixture.isCancelled(middleB))
            try await fixture.middle.complete(0, with: [fixture.details("obsolete-A")])
            try await fixture.waitForSearch(firstA)
            XCTAssertEqual(fixture.model.objects, expected)
            try await fixture.middle.fail(1)
            try await fixture.waitForSearch(middleB)
            XCTAssertEqual(fixture.model.objects, expected)
            XCTAssertTrue(fixture.model.isSearchCompleted)
            XCTAssertEqual(fixture.model.searchText, "א")
        }
    }

    func testCancelledSuccessCannotPublishCompletion() async throws {
        try await withFixture { fixture in
            let retained = [fixture.details("retained")]
            fixture.model.objects = retained
            fixture.model.isSearchCompleted = false
            let attempt = fixture.startSearch("unchanged")
            _ = try await fixture.waitForRequest(at: 0)
            fixture.cancel(attempt)
            try await fixture.middle.complete(0, with: [fixture.details("cancelled-result")])
            try await fixture.waitForSearch(attempt)

            XCTAssertTrue(fixture.isCancelled(attempt))
            XCTAssertEqual(fixture.model.objects, retained)
            XCTAssertFalse(fixture.model.isSearchCompleted)
        }
    }

    func testCancelledGenericErrorCannotPublishEmptyCompletion() async throws {
        try await withFixture { fixture in
            let retained = [fixture.details("retained")]
            fixture.model.objects = retained
            fixture.model.isSearchCompleted = false
            let attempt = fixture.startSearch("unchanged")
            _ = try await fixture.waitForRequest(at: 0)
            fixture.cancel(attempt)
            try await fixture.middle.fail(0)
            try await fixture.waitForSearch(attempt)

            XCTAssertTrue(fixture.isCancelled(attempt))
            XCTAssertEqual(fixture.model.objects, retained)
            XCTAssertFalse(fixture.model.isSearchCompleted)
        }
    }

    func testCancellationDuringOriginalDebounceDoesNotCallService() async throws {
        try await withFixture { fixture in
            let retained = [fixture.details("retained")]
            fixture.model.objects = retained
            let attempt = fixture.startSearch("cancel before service")
            try await fixture.waitForSearchEntry(attempt)
            fixture.cancel(attempt)
            try await fixture.waitForSearch(attempt)

            let count = await fixture.middle.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertEqual(fixture.model.objects, retained)
            XCTAssertFalse(fixture.model.isSearchCompleted)
        }
    }

    func testInputChangeDuringDebounceDoesNotSendNewQueryFromOldAttempt() async throws {
        try await withFixture { fixture in
            await fixture.middle.returnFutureRequestsImmediately(with: [fixture.details("unexpected-request")])
            let retained = [fixture.details("retained")]
            fixture.model.objects = retained
            let old = fixture.startSearch("captured-old")
            try await fixture.waitForSearchEntry(old)
            fixture.model.searchText = "replacement-not-yet-started"
            try await fixture.waitForSearch(old)

            let count = await fixture.middle.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertEqual(fixture.model.objects, retained)
            XCTAssertFalse(fixture.model.isSearchCompleted)
            XCTAssertFalse(fixture.isCancelled(old))
        }
    }

    func testCancelledBeforeActorEntryCannotRetireCurrentSameQueryRequest() async throws {
        try await withFixture { fixture in
            let current = fixture.startSearch("same query")
            _ = try await fixture.waitForRequest(at: 0)

            // Both operations run synchronously on this MainActor. The new
            // task is cancelled before its first actor entry or suspension.
            let cancelled = fixture.startSearch("same query")
            fixture.cancel(cancelled)
            try await fixture.waitForSearch(cancelled)
            XCTAssertTrue(fixture.isCancelled(cancelled))
            XCTAssertFalse(fixture.isCancelled(current))

            let expected = [fixture.details("still-current-result")]
            try await fixture.middle.complete(0, with: expected)
            try await fixture.waitForSearch(current)

            let count = await fixture.middle.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertEqual(fixture.model.objects, expected)
            XCTAssertTrue(fixture.model.isSearchCompleted)
            XCTAssertEqual(fixture.model.searchText, "same query")
        }
    }

    /// The engine knows a built-in type only by its stored name, not by the name on the screen.
    func testTypeIsAlsoFoundByTheNameItShows() async throws {
        try await withFixture { fixture in
            let task = ObjectDetails(id: "task", values: [
                BundledPropertyKey.name.rawValue: "Task".protobufValue,
                BundledPropertyKey.pluralName.rawValue: "Tasks".protobufValue,
                BundledPropertyKey.uniqueKey.rawValue: "ot-task".protobufValue,
                BundledPropertyKey.resolvedLayout.rawValue: DetailsLayout.objectType.rawValue.protobufValue
            ])
            let type = ObjectType(details: task)
            Container.shared.objectTypeProvider.register {
                ObjectTypeSelectorControlledProvider(defaultType: type, types: [type])
            }
            let found = fixture.details("found")
            let attempt = fixture.startSearch(task.homePickerTitle)
            _ = try await fixture.waitForRequest(at: 0)
            try await fixture.middle.complete(0, with: [found])
            _ = try await fixture.waitForRequest(at: 1)
            try await fixture.middle.complete(1, with: [task])
            try await fixture.waitForSearch(attempt)
            XCTAssertEqual(fixture.model.objects, [found, task])

            // When the types cannot be read, the engine's results stay.
            let second = fixture.startSearch(task.homePickerTitle)
            _ = try await fixture.waitForRequest(at: 2)
            try await fixture.middle.complete(2, with: [found])
            _ = try await fixture.waitForRequest(at: 3)
            try await fixture.middle.fail(3)
            try await fixture.waitForSearch(second)
            XCTAssertEqual(fixture.model.objects, [found])
        }
    }

    private func withFixture(
        _ body: @MainActor (HomepageSearchLifetimeFixture) async throws -> Void
    ) async throws {
        let fixture = HomepageSearchLifetimeFixture()
        do {
            try await body(fixture)
            await fixture.close()
        } catch {
            await fixture.close()
            throw error
        }
    }
}

private enum HomepageSearchFixtureError: Error {
    case requestTimeout(Int)
    case searchEntryTimeout(Int)
    case searchCompletionTimeout(Int)
    case unknownOrAlreadyCompletedRequest(Int)
    case originalServiceFailure
}

@MainActor
private final class HomepageSearchLifetimeFixture {
    let spaceID = "home-search-component-" + UUID().uuidString
    let middle: HomepageSearchControlledMiddleService
    let model: HomepageSettingsPickerViewModel

    private var tasks: [Task<Void, Never>] = []
    private var entered: Set<Int> = []
    private var completed: Set<Int> = []
    private var closed = false

    init() {
        let middle = HomepageSearchControlledMiddleService()
        self.middle = middle

        // The existing Factory push/pop preserves the original shared factories
        // and their caches. Do not reset or override singleton/account storage.
        Container.shared.manager.push()
        Container.shared.searchMiddleService.register { middle }
        Container.shared.searchService.register { SearchService() }
        model = HomepageSettingsPickerViewModel(spaceId: spaceID, onHomepageSet: nil)
    }

    func startSearch(_ query: String) -> Int {
        precondition(!closed)
        model.searchText = query
        let index = tasks.count
        let model = model
        let task = Task { @MainActor [weak self] in
            self?.entered.insert(index)
            await model.search()
            self?.completed.insert(index)
        }
        tasks.append(task)
        return index
    }

    func cancel(_ attempt: Int) {
        tasks[attempt].cancel()
    }

    func isCancelled(_ attempt: Int) -> Bool {
        tasks[attempt].isCancelled
    }

    func waitForSearchEntry(_ attempt: Int) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !entered.contains(attempt) {
            guard clock.now < deadline else {
                throw HomepageSearchFixtureError.searchEntryTimeout(attempt)
            }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForRequest(at index: Int) async throws -> SearchRequest {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let request = await middle.request(at: index) { return request }
            guard clock.now < deadline else {
                throw HomepageSearchFixtureError.requestTimeout(index)
            }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForSearch(_ attempt: Int) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !completed.contains(attempt) {
            guard clock.now < deadline else {
                throw HomepageSearchFixtureError.searchCompletionTimeout(attempt)
            }
            try await Task.sleep(for: .milliseconds(5))
        }
        await tasks[attempt].value
    }

    func details(_ suffix: String, archived: Bool = false, deleted: Bool = false) -> ObjectDetails {
        ObjectDetails(
            id: spaceID + "-" + suffix,
            values: [
                BundledPropertyKey.name.rawValue: ("מקור " + suffix).protobufValue,
                BundledPropertyKey.isArchived.rawValue: archived.protobufValue,
                BundledPropertyKey.isDeleted.rawValue: deleted.protobufValue
            ]
        )
    }

    func close() async {
        guard !closed else { return }
        closed = true
        for task in tasks { task.cancel() }
        await middle.retire()
        for task in tasks { await task.value }
        Container.shared.manager.pop()
    }
}

/// Only the existing middle-service boundary is controlled. This deliberately
/// permits a completed response/error to outlive caller cancellation so the VM
/// publication contract is exercised independently of RPC cancellation timing.
private actor HomepageSearchControlledMiddleService: SearchMiddleServiceProtocol {
    private var requests: [SearchRequest] = []
    private var pending: [Int: CheckedContinuation<[ObjectDetails], Error>] = [:]
    private var retired = false
    private var immediateResponse: [ObjectDetails]?

    var requestCount: Int { requests.count }

    func search(data: SearchRequest) async throws -> [ObjectDetails] {
        guard !retired else { throw CancellationError() }
        let index = requests.count
        requests.append(data)
        if let immediateResponse { return immediateResponse }
        return try await withCheckedThrowingContinuation { continuation in
            pending[index] = continuation
        }
    }

    func request(at index: Int) -> SearchRequest? {
        requests.indices.contains(index) ? requests[index] : nil
    }

    func complete(_ index: Int, with details: [ObjectDetails]) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw HomepageSearchFixtureError.unknownOrAlreadyCompletedRequest(index)
        }
        continuation.resume(returning: details)
    }

    func fail(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw HomepageSearchFixtureError.unknownOrAlreadyCompletedRequest(index)
        }
        continuation.resume(throwing: HomepageSearchFixtureError.originalServiceFailure)
    }

    func returnFutureRequestsImmediately(with details: [ObjectDetails]) {
        immediateResponse = details
    }

    func retire() {
        retired = true
        let continuations = Array(pending.values)
        pending.removeAll()
        for continuation in continuations {
            continuation.resume(throwing: CancellationError())
        }
    }
}
