import XCTest
import Combine
import Services
import AnytypeCore
import ProtobufMessages
@testable import Anytype

@MainActor
final class P2PStatusStorageLifecycleTests: XCTestCase {
    func testDefaultRegistrationReceivesImmediateOriginalDispatcherEvent() async {
        let store = P2PStatusStorage()
        let value = update("p2p-lifecycle-\(UUID().uuidString)")
        let recorder = ValueRecorder()
        let observation = observe(store, spaceId: value.spaceID, recorder: recorder)
        defer { observation.cancel() }

        await store.startSubscription()
        await EventBunchSubscribtion.default.sendEvent(events: bunch([value]))
        XCTAssertEqual(recorder.latest, value)
        XCTAssertEqual(current(store, spaceId: value.spaceID), value)

        await store.stopSubscriptionAndClean()
        XCTAssertNil(current(store, spaceId: value.spaceID))
        XCTAssertEqual(recorder.values, [value]) // Preserve compactMap's no-nil API.
    }

    func testStartWaitsAndAcceptsEventsRegisteredBeforeReturn() async {
        let registered = expectation(description: "registered boundary entered")
        let driver = RegistrationDriver(onRegistered: { _ in registered.fulfill() })
        let store = makeStore(driver)
        let value = update("registered-before-return")
        let recorder = ValueRecorder()
        let observation = observe(store, spaceId: value.spaceID, recorder: recorder)
        let start = beginStart(store)
        defer { observation.cancel(); start.task.cancel(); driver.releaseAll() }
        guard await wait(registered) else { return }

        XCTAssertFalse(start.didFinish.value)
        await driver.deliver(bunch([value]), to: 0)
        XCTAssertEqual(recorder.latest, value)

        driver.release(0)
        guard await join(start, driver: driver) else { return }
        XCTAssertEqual(driver.cancellationCount(0), 0)
        await store.stopSubscriptionAndClean()
        XCTAssertEqual(driver.cancellationCount(0), 1)
        XCTAssertNil(current(store, spaceId: value.spaceID))
    }

    func testCurrentGenerationPreservesSpacesAndLatestOriginalPayload() async {
        let driver = RegistrationDriver(immediate: true)
        let store = makeStore(driver)
        let first = update("  מרחב-א  ", connected: false)
        let other = update("space-b", connected: false)
        var latest = update(first.spaceID)
        latest.status = .UNRECOGNIZED(731)
        let emptyKey = update("")
        let recorder = ValueRecorder()
        let observation = observe(store, spaceId: first.spaceID, recorder: recorder)
        defer { observation.cancel(); driver.releaseAll() }
        await store.startSubscription()

        await driver.deliver(bunch([first, other, latest, emptyKey]), to: 0)
        XCTAssertEqual(current(store, spaceId: latest.spaceID), latest)
        XCTAssertEqual(current(store, spaceId: other.spaceID), other)
        XCTAssertEqual(current(store, spaceId: ""), emptyKey)
        XCTAssertNil(current(store, spaceId: "מרחב-א"))
        XCTAssertEqual(recorder.latest, latest)
        XCTAssertEqual(recorder.latest?.spaceID, "  מרחב-א  ")
        XCTAssertEqual(recorder.latest?.status, .UNRECOGNIZED(731))
        await store.stopSubscriptionAndClean()
    }

    func testStopClearsStoreAndRejectsAlreadyCapturedOldCallback() async {
        let driver = RegistrationDriver(immediate: true)
        let store = makeStore(driver)
        let first = update("space-a", connected: false)
        let recorder = ValueRecorder()
        let observation = observe(store, spaceId: first.spaceID, recorder: recorder)
        defer { observation.cancel(); driver.releaseAll() }
        await store.startSubscription()
        await driver.deliver(bunch([first]), to: 0)
        XCTAssertEqual(recorder.values, [first])

        await store.stopSubscriptionAndClean()
        let countAfterStop = recorder.values.count
        // The original dispatcher may already have copied a callback before stop.
        await driver.deliver(bunch([update("space-a"), update("old-space")]), to: 0)
        XCTAssertNil(current(store, spaceId: "space-a"))
        XCTAssertNil(current(store, spaceId: "old-space"))
        XCTAssertEqual(recorder.values.count, countAfterStop)
        XCTAssertEqual(recorder.values, [first])
        XCTAssertEqual(driver.cancellationCount(0), 1)
    }

    func testReplacementCancelsOnlyPreviousHandleAndRejectsItsEvents() async {
        let driver = RegistrationDriver(immediate: true)
        let store = makeStore(driver)
        defer { driver.releaseAll() }
        await store.startSubscription()
        await store.startSubscription()
        XCTAssertEqual(driver.registrationCount, 2)
        XCTAssertEqual(driver.cancellationCount(0), 1)
        XCTAssertEqual(driver.cancellationCount(1), 0)

        await driver.deliver(bunch([update("retired-space")]), to: 0)
        let value = update("current-space")
        await driver.deliver(bunch([value]), to: 1)
        XCTAssertNil(current(store, spaceId: "retired-space"))
        XCTAssertEqual(current(store, spaceId: value.spaceID), value)
        await store.stopSubscriptionAndClean()
        XCTAssertEqual(driver.cancellationCount(0), 1)
        XCTAssertEqual(driver.cancellationCount(1), 1)
    }

    func testStopDuringRegistrationCancelsLateHandleWithoutRestoringData() async {
        let registered = expectation(description: "registration suspended")
        let driver = RegistrationDriver(onRegistered: { _ in registered.fulfill() })
        let store = makeStore(driver)
        let start = beginStart(store)
        defer { start.task.cancel(); driver.releaseAll() }
        guard await wait(registered) else { return }

        await store.stopSubscriptionAndClean()
        await driver.deliver(bunch([update("after-stop-before-return")]), to: 0)
        driver.release(0)
        guard await join(start, driver: driver) else { return }
        await driver.deliver(bunch([update("after-late-return")]), to: 0)
        XCTAssertNil(current(store, spaceId: "after-stop-before-return"))
        XCTAssertNil(current(store, spaceId: "after-late-return"))
        XCTAssertEqual(driver.cancellationCount(0), 1)
    }

    func testLaterStartWinsWhenEarlierRegistrationReturnsLast() async {
        let firstRegistered = expectation(description: "first registration")
        let secondRegistered = expectation(description: "second registration")
        let driver = RegistrationDriver(onRegistered: { index in
            (index == 0 ? firstRegistered : secondRegistered).fulfill()
        })
        let store = makeStore(driver)
        let first = beginStart(store)
        defer { first.task.cancel(); driver.releaseAll() }
        guard await wait(firstRegistered) else { return }
        let second = beginStart(store)
        defer { second.task.cancel() }
        guard await wait(secondRegistered) else { return }
        driver.release(1)
        guard await join(second, driver: driver) else { return }
        let value = update("newer-registration")
        await driver.deliver(bunch([value]), to: 1)

        driver.release(0)
        guard await join(first, driver: driver) else { return }
        await driver.deliver(bunch([update("late-earlier-registration")]), to: 0)
        XCTAssertEqual(current(store, spaceId: value.spaceID), value)
        XCTAssertNil(current(store, spaceId: "late-earlier-registration"))
        XCTAssertEqual(driver.cancellationCount(0), 1)
        XCTAssertEqual(driver.cancellationCount(1), 0)
        await store.stopSubscriptionAndClean()
    }

    func testCancelledOldStartCannotClearNewRegistration() async {
        let firstRegistered = expectation(description: "first registration")
        let secondRegistered = expectation(description: "second registration")
        let driver = RegistrationDriver(onRegistered: { index in
            (index == 0 ? firstRegistered : secondRegistered).fulfill()
        })
        let store = makeStore(driver)
        let first = beginStart(store)
        defer { first.task.cancel(); driver.releaseAll() }
        guard await wait(firstRegistered) else { return }
        first.task.cancel()
        let second = beginStart(store)
        defer { second.task.cancel() }
        guard await wait(secondRegistered) else { return }
        driver.release(1)
        guard await join(second, driver: driver) else { return }
        let value = update("surviving-replacement")
        await driver.deliver(bunch([value]), to: 1)

        driver.release(0)
        guard await join(first, driver: driver) else { return }
        XCTAssertEqual(current(store, spaceId: value.spaceID), value)
        XCTAssertEqual(driver.cancellationCount(0), 1)
        XCTAssertEqual(driver.cancellationCount(1), 0)
        await store.stopSubscriptionAndClean()
    }

    func testCancellationDuringRegistrationRejectsEventsAndCancelsReturnedHandle() async {
        let registered = expectation(description: "registration suspended")
        let driver = RegistrationDriver(onRegistered: { _ in registered.fulfill() })
        let store = makeStore(driver)
        let start = beginStart(store)
        defer { start.task.cancel(); driver.releaseAll() }
        guard await wait(registered) else { return }
        let prior = update("snapshot-before-cancel")
        await driver.deliver(bunch([prior]), to: 0)

        start.task.cancel()
        await driver.deliver(bunch([update("cancelled-before-return")]), to: 0)
        XCTAssertNil(current(store, spaceId: "cancelled-before-return"))
        // Cancellation fences later callbacks; cleanup happens when this
        // pending registration returns, or on explicit stop.
        XCTAssertEqual(current(store, spaceId: prior.spaceID), prior)
        driver.release(0)
        guard await join(start, driver: driver) else { return }
        await driver.deliver(bunch([update("cancelled-after-return")]), to: 0)
        XCTAssertNil(current(store, spaceId: prior.spaceID))
        XCTAssertNil(current(store, spaceId: "cancelled-after-return"))
        XCTAssertEqual(driver.cancellationCount(0), 1)
        await store.stopSubscriptionAndClean()
    }

    func testAlreadyCancelledStartLeavesExistingSubscriptionUntouched() async {
        let driver = RegistrationDriver(immediate: true)
        let store = makeStore(driver)
        defer { driver.releaseAll() }
        await store.startSubscription()
        let entered = expectation(description: "cancel before storage entry")
        let finished = expectation(description: "cancelled start returned")
        let didFinish = AtomicStorage(false)
        let gate = AsyncStream<Void>.makeStream()
        let task = Task {
            entered.fulfill()
            for await _ in gate.stream { break }
            await store.startSubscription()
            didFinish.value = true
            finished.fulfill()
        }
        defer { task.cancel(); gate.continuation.finish() }
        guard await wait(entered) else { return }
        task.cancel()
        gate.continuation.finish()
        guard await join(Started(task: task, finished: finished, didFinish: didFinish), driver: driver) else { return }

        XCTAssertEqual(driver.registrationCount, 1)
        XCTAssertEqual(driver.cancellationCount(0), 0)
        let value = update("still-original-current")
        await driver.deliver(bunch([value]), to: 0)
        XCTAssertEqual(current(store, spaceId: value.spaceID), value)
        await store.stopSubscriptionAndClean()
    }

    func testSynchronousPublicationCancellationRejectsRemainingBunchEvents() async {
        let registered = expectation(description: "registration suspended")
        let driver = RegistrationDriver(onRegistered: { _ in registered.fulfill() })
        let store = makeStore(driver)
        let recorder = ValueRecorder()
        let startTask = AtomicStorage<Task<Void, Never>?>(nil)
        let observation = store.statusPublisher(spaceId: "cancel-on-first").sink { value in
            recorder.append(value)
            startTask.value?.cancel()
        }
        let start = beginStart(store)
        startTask.value = start.task
        defer {
            observation.cancel()
            start.task.cancel()
            driver.releaseAll()
            startTask.value = nil
        }
        guard await wait(registered) else { return }

        await driver.deliver(bunch([update("cancel-on-first"), update("must-not-publish")]), to: 0)
        XCTAssertEqual(recorder.values.map(\.spaceID), ["cancel-on-first"])
        XCTAssertNil(current(store, spaceId: "must-not-publish"))
        driver.release(0)
        guard await join(start, driver: driver) else { return }
        XCTAssertNil(current(store, spaceId: "cancel-on-first"))
        XCTAssertEqual(driver.cancellationCount(0), 1)
        await store.stopSubscriptionAndClean()
    }

    func testCleanupBeforeStartAndRepeatedCleanupAreEmptyAndSafe() async {
        let driver = RegistrationDriver(immediate: true)
        let store = makeStore(driver)
        defer { driver.releaseAll() }
        await store.stopSubscriptionAndClean()
        await store.stopSubscriptionAndClean()
        XCTAssertNil(current(store, spaceId: "then-live"))
        XCTAssertEqual(driver.registrationCount, 0)
        await store.startSubscription()
        await driver.deliver(bunch([update("then-live")]), to: 0)
        await store.stopSubscriptionAndClean()
        await store.stopSubscriptionAndClean()
        XCTAssertNil(current(store, spaceId: "then-live"))
        XCTAssertEqual(driver.cancellationCount(0), 1)
    }

    func testStoreDeallocationCancelsWithoutCycleThroughCapturedHandler() async {
        let cancelled = expectation(description: "original handle cancelled on deinit")
        let driver = RegistrationDriver(immediate: true, onCancelled: { _ in cancelled.fulfill() })
        defer { driver.releaseAll() }
        let weakStore = await startAndDropStore(driver)
        guard await wait(cancelled) else { return }
        XCTAssertNil(weakStore.value)
        XCTAssertEqual(driver.cancellationCount(0), 1)
        await driver.deliver(bunch([update("after-store-deinit")]), to: 0)
        XCTAssertNil(weakStore.value)
    }

    func testUnrelatedAndLocalEventsPreserveCurrentSnapshot() async {
        let driver = RegistrationDriver(immediate: true)
        let store = makeStore(driver)
        let value = update("unchanged")
        let recorder = ValueRecorder()
        let observation = observe(store, spaceId: value.spaceID, recorder: recorder)
        defer { observation.cancel(); driver.releaseAll() }
        await store.startSubscription()
        await driver.deliver(bunch([value]), to: 0)
        let count = recorder.values.count

        await driver.deliver(EventsBunch(contextId: "other-context", middlewareEvents: [MiddlewareEventMessage()]), to: 0)
        await driver.deliver(EventsBunch(contextId: "local-context", localEvents: []), to: 0)
        XCTAssertEqual(current(store, spaceId: value.spaceID), value)
        XCTAssertEqual(recorder.values.count, count)
        await store.stopSubscriptionAndClean()
    }

    func testCancellingCompletedStartDoesNotRetroactivelyStopSubscription() async {
        let driver = RegistrationDriver(immediate: true)
        let store = makeStore(driver)
        let start = beginStart(store)
        defer { start.task.cancel(); driver.releaseAll() }
        guard await join(start, driver: driver) else { return }

        start.task.cancel()
        let value = update("explicit-stop-still-required")
        await driver.deliver(bunch([value]), to: 0)
        XCTAssertEqual(current(store, spaceId: value.spaceID), value)
        XCTAssertEqual(driver.cancellationCount(0), 0)
        await store.stopSubscriptionAndClean()
        XCTAssertEqual(driver.cancellationCount(0), 1)
    }

    // MARK: - Original event values and bounded task witnesses

    private func makeStore(_ driver: RegistrationDriver) -> P2PStatusStorage {
        P2PStatusStorage(registerHandler: { handler in await driver.register(handler) })
    }

    private func update(_ spaceId: String, connected: Bool = true) -> P2PStatusInfo {
        var value = P2PStatusInfo()
        value.spaceID = spaceId
        value.status = connected ? .connected : .notConnected
        return value
    }

    private func bunch(_ values: [P2PStatusInfo]) -> EventsBunch {
        EventsBunch(contextId: "", middlewareEvents: values.map { value in
            var message = MiddlewareEventMessage()
            message.value = .p2PStatusUpdate(value)
            return message
        })
    }

    private func observe(_ store: P2PStatusStorage, spaceId: String, recorder: ValueRecorder) -> AnyCancellable {
        store.statusPublisher(spaceId: spaceId).sink { recorder.append($0) }
    }

    private func current(_ store: P2PStatusStorage, spaceId: String) -> P2PStatusInfo? {
        // The original CurrentValueSubject emits its current value synchronously.
        // A fresh subscriber sees no event after cleanup because compactMap keeps
        // the original public no-nil contract.
        let result = AtomicStorage<P2PStatusInfo?>(nil)
        let observation = store.statusPublisher(spaceId: spaceId).sink { result.value = $0 }
        observation.cancel()
        return result.value
    }

    private struct Started {
        let task: Task<Void, Never>
        let finished: XCTestExpectation
        let didFinish: AtomicStorage<Bool>
    }

    private func beginStart(_ store: P2PStatusStorage) -> Started {
        let finished = expectation(description: "owned start returned")
        let didFinish = AtomicStorage(false)
        let task = Task {
            await store.startSubscription()
            didFinish.value = true
            finished.fulfill()
        }
        return Started(task: task, finished: finished, didFinish: didFinish)
    }

    private func wait(_ expectation: XCTestExpectation, file: StaticString = #filePath, line: UInt = #line) async -> Bool {
        let result = await XCTWaiter.fulfillment(of: [expectation], timeout: 2)
        XCTAssertEqual(result, .completed, file: file, line: line)
        return result == .completed
    }

    private func join(_ start: Started, driver: RegistrationDriver,
                      file: StaticString = #filePath, line: UInt = #line) async -> Bool {
        let completed = await wait(start.finished, file: file, line: line)
        guard completed else {
            start.task.cancel()
            driver.releaseAll()
            // A timed-out owned task is a test failure, never a drained/PASS claim.
            return false
        }
        await start.task.value
        XCTAssertTrue(start.didFinish.value, file: file, line: line)
        return true
    }

    private func startAndDropStore(_ driver: RegistrationDriver) async -> WeakStore {
        let store = makeStore(driver)
        await store.startSubscription()
        return WeakStore(store)
    }
}

private final class WeakStore {
    weak var value: P2PStatusStorage?
    init(_ value: P2PStatusStorage) { self.value = value }
}

private final class ValueRecorder: @unchecked Sendable {
    private let recorded = AtomicStorage([P2PStatusInfo]())
    func append(_ value: P2PStatusInfo) { recorded.access { $0.append(value) } }
    var values: [P2PStatusInfo] { recorded.value }
    var latest: P2PStatusInfo? { recorded.value.last }
}

// This driver controls only the existing async registration boundary. It keeps
// real EventsBunch closures and real AnyCancellable handles. Captured callbacks
// deliberately remain available after cancellation to reproduce an original
// dispatcher callback already copied before stop/replacement.
private final class RegistrationDriver: @unchecked Sendable {
    typealias Handler = @Sendable (EventsBunch) async -> Void

    private struct Entry {
        let handler: Handler
        var continuation: CheckedContinuation<Void, Never>?
        var released = false
        var cancellations = 0
    }

    private struct State {
        var entries: [Entry] = []
        var releaseFuture = false
    }

    private let state: AtomicStorage<State>
    private let onRegistered: @Sendable (Int) -> Void
    private let onCancelled: @Sendable (Int) -> Void

    init(immediate: Bool = false,
         onRegistered: @escaping @Sendable (Int) -> Void = { _ in },
         onCancelled: @escaping @Sendable (Int) -> Void = { _ in }) {
        state = AtomicStorage(State(releaseFuture: immediate))
        self.onRegistered = onRegistered
        self.onCancelled = onCancelled
    }

    func register(_ handler: @escaping Handler) async -> AnyCancellable {
        let index = state.access { value in
            let index = value.entries.count
            value.entries.append(Entry(handler: handler, released: value.releaseFuture))
            return index
        }
        onRegistered(index)
        await withCheckedContinuation { continuation in
            let resumeNow = state.access { value in
                if value.entries[index].released { return true }
                value.entries[index].continuation = continuation
                return false
            }
            if resumeNow { continuation.resume() }
        }
        return AnyCancellable { [self] in
            state.access { $0.entries[index].cancellations += 1 }
            onCancelled(index)
        }
    }

    func release(_ index: Int) {
        let continuation = state.access { value -> CheckedContinuation<Void, Never>? in
            guard value.entries.indices.contains(index) else { return nil }
            value.entries[index].released = true
            let continuation = value.entries[index].continuation
            value.entries[index].continuation = nil
            return continuation
        }
        continuation?.resume()
    }

    func releaseAll() {
        let continuations = state.access { value -> [CheckedContinuation<Void, Never>] in
            value.releaseFuture = true
            return value.entries.indices.compactMap { index in
                value.entries[index].released = true
                let continuation = value.entries[index].continuation
                value.entries[index].continuation = nil
                return continuation
            }
        }
        continuations.forEach { $0.resume() }
    }

    func deliver(_ events: EventsBunch, to index: Int) async {
        let handler = state.access { value -> Handler? in
            guard value.entries.indices.contains(index) else { return nil }
            return value.entries[index].handler
        }
        guard let handler else {
            XCTFail("No captured original event handler for registration \(index)")
            return
        }
        await handler(events)
    }

    var registrationCount: Int { state.value.entries.count }

    func cancellationCount(_ index: Int) -> Int {
        state.access { value in
            guard value.entries.indices.contains(index) else { return 0 }
            return value.entries[index].cancellations
        }
    }
}
