import Combine
import Foundation
import Testing
@testable import AsyncTools

@Suite("Original async sequence publisher demand and lifecycle", .timeLimit(.minutes(1)))
struct AsyncSequencePublisherTests {
    @Test
    func waitsForDemandAndKeepsAtMostOneUndeliveredElement() async throws {
        let tracker = PullTracker()
        let sequence = TrackedSequence(stream: finiteStream([1, 2]), tracker: tracker)
        let probe = PublisherProbe()
        sequence.publisher().subscribe(probe)
        try #require(await eventually { tracker.pulls >= 1 })
        try await Task.sleep(for: .milliseconds(75))
        #expect(probe.events == ["subscription"])
        #expect(tracker.pulls == 1)

        probe.request(.max(1))
        try #require(await eventually { probe.values.count >= 1 })
        try await Task.sleep(for: .milliseconds(75))
        #expect(probe.values == [1])
        #expect(tracker.pulls == 2)
        #expect(probe.completionCount == 0)

        probe.request(.max(1))
        try #require(await eventually { probe.completionCount == 1 })
        #expect(probe.values == [1, 2])
        #expect(probe.finishedCount == 1)
        #expect(tracker.pulls == 3)
        #expect(!probe.receivedBeforeSubscription)
    }

    @Test
    func separateFiniteRequestsAreAdditive() async throws {
        let probe = PublisherProbe()
        finiteStream([1, 2, 3]).publisher().subscribe(probe)
        probe.request(.max(1))
        probe.request(.max(1))
        try #require(await eventually { probe.values.count >= 2 })
        try await Task.sleep(for: .milliseconds(75))
        #expect(probe.values == [1, 2])
        #expect(probe.completionCount == 0)
        probe.request(.max(1))
        try #require(await eventually { probe.completionCount == 1 })
        #expect(probe.values == [1, 2, 3])
        #expect(probe.finishedCount == 1)
    }

    @Test
    func returnedDemandAddsToReentrantRequest() async throws {
        let probe = PublisherProbe(
            initialDemand: .max(1),
            reentrantFirstDemand: .max(1),
            returnedFirstDemand: .max(1)
        )
        finiteStream([1, 2, 3, 4]).publisher().subscribe(probe)
        try #require(await eventually { probe.values.count >= 3 })
        try await Task.sleep(for: .milliseconds(75))
        #expect(probe.values == [1, 2, 3])
        #expect(probe.completionCount == 0)
        probe.request(.max(1))
        try #require(await eventually { probe.completionCount == 1 })
        #expect(probe.values == [1, 2, 3, 4])
        #expect(probe.finishedCount == 1)
        probe.request(.unlimited)
        #expect(probe.completionCount == 1)
    }

    @Test
    func reentrantCancellationStopsValuesAndCompletion() async throws {
        let probe = PublisherProbe(initialDemand: .unlimited, cancelOnFirst: true)
        finiteStream([1, 2, 3]).publisher().subscribe(probe)
        try #require(await eventually { !probe.values.isEmpty })
        try await Task.sleep(for: .milliseconds(75))
        #expect(probe.values == [1])
        #expect(probe.completionCount == 0)
        probe.cancel()
        probe.request(.unlimited)
        try await Task.sleep(for: .milliseconds(25))
        #expect(probe.values == [1])
        #expect(probe.completionCount == 0)
    }

    @Test(arguments: [false, true])
    func cancellationReleasesValueAndDemandWaits(prefilled: Bool) async throws {
        let references = try await cancelledReferences(prefilled: prefilled)
        #expect(await eventually { references.subscriber.value == nil })
        #expect(await eventually { references.subscription.value == nil })
    }

    @Test
    func failureAfterLastDemandCompletesExactlyOnce() async throws {
        let stream = AsyncThrowingStream<Int, Error> { continuation in
            continuation.yield(7)
            continuation.finish(throwing: PublisherFixtureError.expected)
        }
        let probe = PublisherProbe(initialDemand: .max(1))
        stream.publisher().subscribe(probe)
        try #require(await eventually { probe.completionCount == 1 })
        #expect(probe.values == [7])
        #expect(probe.expectedFailures == 1)
        #expect(probe.finishedCount == 0)
        probe.request(.unlimited)
        probe.cancel()
        #expect(probe.completionCount == 1)
    }

    @Test
    func emptySequenceCompletesWithoutDemandAndReleasesSubscriber() async throws {
        let references = try await completedEmptyReferences()
        #expect(await eventually { references.subscriber.value == nil })
        #expect(await eventually { references.subscription.value == nil })
    }
}

private func finiteStream(_ values: [Int]) -> AsyncStream<Int> {
    AsyncStream { continuation in
        for value in values { continuation.yield(value) }
        continuation.finish()
    }
}

private func eventually(_ condition: @escaping @Sendable () -> Bool) async -> Bool {
    let clock = ContinuousClock()
    let deadline = clock.now.advanced(by: .seconds(2))
    while clock.now < deadline {
        if condition() { return true }
        if Task.isCancelled { return false }
        try? await Task.sleep(for: .milliseconds(5))
    }
    return condition()
}

private enum PublisherFixtureError: Error {
    case expected
}

private final class PullTracker: @unchecked Sendable {
    private let lock = NSLock()
    private var pullCount = 0
    private var cancellationCount = 0

    var pulls: Int { lock.withLock { pullCount } }
    var cancellations: Int { lock.withLock { cancellationCount } }
    func didPull() { lock.withLock { pullCount += 1 } }
    func didCancel() { lock.withLock { cancellationCount += 1 } }
}

private struct TrackedSequence: AsyncSequence, Sendable {
    let stream: AsyncStream<Int>
    let tracker: PullTracker

    func makeAsyncIterator() -> Iterator {
        Iterator(base: stream.makeAsyncIterator(), tracker: tracker)
    }

    struct Iterator: AsyncIteratorProtocol {
        var base: AsyncStream<Int>.Iterator
        let tracker: PullTracker

        mutating func next() async -> Int? {
            tracker.didPull()
            return await base.next()
        }
    }
}

private final class PublisherProbe: Subscriber, @unchecked Sendable {
    typealias Input = Int
    typealias Failure = Error

    private let lock = NSRecursiveLock()
    private let initialDemand: Subscribers.Demand
    private let reentrantFirstDemand: Subscribers.Demand
    private let returnedFirstDemand: Subscribers.Demand
    private let cancelOnFirst: Bool
    private var subscription: (any Subscription)?
    private var storedValues: [Int] = []
    private var storedEvents: [String] = []
    private var storedFinished = 0
    private var storedFailures = 0
    private var earlyValue = false

    init(
        initialDemand: Subscribers.Demand = .none,
        reentrantFirstDemand: Subscribers.Demand = .none,
        returnedFirstDemand: Subscribers.Demand = .none,
        cancelOnFirst: Bool = false
    ) {
        self.initialDemand = initialDemand
        self.reentrantFirstDemand = reentrantFirstDemand
        self.returnedFirstDemand = returnedFirstDemand
        self.cancelOnFirst = cancelOnFirst
    }

    var values: [Int] { lock.withLock { storedValues } }
    var events: [String] { lock.withLock { storedEvents } }
    var finishedCount: Int { lock.withLock { storedFinished } }
    var expectedFailures: Int { lock.withLock { storedFailures } }
    var completionCount: Int { lock.withLock { storedFinished + storedFailures } }
    var receivedBeforeSubscription: Bool { lock.withLock { earlyValue } }
    var subscriptionObject: AnyObject? { lock.withLock { subscription as AnyObject? } }

    func receive(subscription: any Subscription) {
        lock.withLock {
            self.subscription = subscription
            storedEvents.append("subscription")
        }
        if initialDemand > .none { subscription.request(initialDemand) }
    }

    func receive(_ input: Int) -> Subscribers.Demand {
        let action = lock.withLock { () -> ((any Subscription)?, Bool) in
            earlyValue = earlyValue || subscription == nil
            storedValues.append(input)
            storedEvents.append("value:\(input)")
            return (subscription, storedValues.count == 1)
        }
        guard action.1 else { return .none }
        if cancelOnFirst { action.0?.cancel() }
        if reentrantFirstDemand > .none { action.0?.request(reentrantFirstDemand) }
        return returnedFirstDemand
    }

    func receive(completion: Subscribers.Completion<Error>) {
        lock.withLock {
            switch completion {
            case .finished:
                storedFinished += 1
                storedEvents.append("finished")
            case .failure(let error):
                if error is PublisherFixtureError { storedFailures += 1 }
                storedEvents.append("failure")
            }
        }
    }

    func request(_ demand: Subscribers.Demand) {
        let current = lock.withLock { subscription }
        current?.request(demand)
    }

    func cancel() {
        let current = lock.withLock { subscription }
        current?.cancel()
    }
}

private final class WeakReference<T: AnyObject>: @unchecked Sendable {
    weak var value: T?
    init(_ value: T) { self.value = value }
}

private struct PublisherReferences: Sendable {
    let subscriber: WeakReference<PublisherProbe>
    let subscription: WeakReference<AnyObject>
}

private func cancelledReferences(prefilled: Bool) async throws -> PublisherReferences {
    let pair = AsyncStream<Int>.makeStream()
    let tracker = PullTracker()
    pair.continuation.onTermination = { reason in
        if case .cancelled = reason { tracker.didCancel() }
    }
    if prefilled { pair.continuation.yield(7) }
    let probe = PublisherProbe()
    TrackedSequence(stream: pair.stream, tracker: tracker).publisher().subscribe(probe)
    try #require(await eventually { tracker.pulls >= 1 })
    try await Task.sleep(for: .milliseconds(25))
    let subscription = try #require(probe.subscriptionObject)
    let references = PublisherReferences(
        subscriber: WeakReference(probe),
        subscription: WeakReference(subscription)
    )
    probe.cancel()
    probe.request(.unlimited)
    pair.continuation.yield(99)
    try await Task.sleep(for: .milliseconds(25))
    #expect(probe.values.isEmpty)
    #expect(probe.completionCount == 0)
    if !prefilled { #expect(await eventually { tracker.cancellations == 1 }) }
    pair.continuation.finish()
    return references
}

private func completedEmptyReferences() async throws -> PublisherReferences {
    let probe = PublisherProbe()
    finiteStream([]).publisher().subscribe(probe)
    try #require(await eventually { probe.completionCount == 1 })
    #expect(probe.values.isEmpty)
    #expect(probe.finishedCount == 1)
    let subscription = try #require(probe.subscriptionObject)
    return PublisherReferences(
        subscriber: WeakReference(probe),
        subscription: WeakReference(subscription)
    )
}
