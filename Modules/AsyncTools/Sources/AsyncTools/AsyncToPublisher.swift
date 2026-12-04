import Combine
import Foundation

struct AsyncSequencePublisher<Upstream: AsyncSequence>: Publisher where Upstream: Sendable {

    typealias Output = Upstream.Element
    typealias Failure = Error

    private let sequence: Upstream

    init(_ sequence: Upstream) {
        self.sequence = sequence
    }

    func receive<S>(subscriber: S) where
        S: Subscriber,
        S: Sendable,
        S.Input == Output,
        S.Failure == Failure
    {
        let subscription = AsyncSequenceSubscription(subscriber: subscriber, sequence: sequence)
        subscriber.receive(subscription: subscription)
        subscription.activate()
    }
}

private final class AsyncSequenceSubscription<Upstream: AsyncSequence, S: Subscriber & Sendable>: Subscription,
    @unchecked Sendable where S.Input == Upstream.Element, S.Failure == Error, Upstream: Sendable
{
    // Downstream callbacks are serialized with request/cancel. A subscriber may
    // synchronously request or cancel from receive, so this lock is recursive.
    private let lock = NSRecursiveLock()
    private var sequence: Upstream?
    private var subscriber: S?
    private var task: Task<Void, Never>?
    private var demand: Subscribers.Demand = .none
    private var demandContinuation: CheckedContinuation<Bool, Never>?

    init(subscriber: S, sequence: Upstream) {
        self.sequence = sequence
        self.subscriber = subscriber
    }

    func activate() {
        lock.lock()
        defer { lock.unlock() }
        guard subscriber != nil, task == nil, let sequence else { return }
        self.sequence = nil

        task = Task.detached { [weak self, sequence] in
            do {
                var iterator = sequence.makeAsyncIterator()
                while !Task.isCancelled {
                    // Keep at most one prefetched element in this worker. This
                    // also discovers terminal nil/error without further demand.
                    guard let element = try await iterator.next() else {
                        self?.complete(.finished)
                        return
                    }
                    guard !Task.isCancelled,
                          await self?.waitForDemand() == true,
                          self?.deliver(element) == true else { return }
                }
            } catch {
                self?.complete(.failure(error))
            }
        }
    }

    func request(_ additionalDemand: Subscribers.Demand) {
        guard additionalDemand > .none else { return }
        let continuation = lock.withLock { () -> CheckedContinuation<Bool, Never>? in
            guard subscriber != nil else { return nil }
            demand += additionalDemand
            let continuation = demandContinuation
            demandContinuation = nil
            return continuation
        }
        continuation?.resume(returning: true)
    }

    func cancel() {
        let detached = lock.withLock { () -> (
            Task<Void, Never>?, CheckedContinuation<Bool, Never>?, S?, Upstream?
        ) in
            let detached = (task, demandContinuation, subscriber, sequence)
            task = nil
            demandContinuation = nil
            subscriber = nil
            sequence = nil
            demand = .none
            return detached
        }
        detached.0?.cancel()
        detached.1?.resume(returning: false)
        // Release subscriber/upstream resources after leaving the state lock.
        withExtendedLifetime(detached) {}
    }

    private func waitForDemand() async -> Bool {
        await withCheckedContinuation { continuation in
            let ready = lock.withLock { () -> Bool? in
                guard subscriber != nil else { return false }
                guard demand > .none else {
                    demandContinuation = continuation
                    return nil
                }
                return true
            }
            if let ready { continuation.resume(returning: ready) }
        }
    }

    private func deliver(_ element: Upstream.Element) -> Bool {
        lock.withLock {
            guard let subscriber, demand > .none else { return false }
            demand -= .max(1)
            let additionalDemand = subscriber.receive(element)
            guard self.subscriber != nil else { return false }
            demand += additionalDemand
            return true
        }
    }

    private func complete(_ completion: Subscribers.Completion<Error>) {
        lock.lock()
        guard let subscriber else {
            lock.unlock()
            return
        }
        self.subscriber = nil
        task = nil
        sequence = nil
        demand = .none
        let continuation = demandContinuation
        demandContinuation = nil
        subscriber.receive(completion: completion)
        lock.unlock()
        continuation?.resume(returning: false)
    }
}

extension AsyncSequence where Self: Sendable {
    public func publisher() -> some Publisher<Element, Error> {
        AsyncSequencePublisher(self)
    }
}
