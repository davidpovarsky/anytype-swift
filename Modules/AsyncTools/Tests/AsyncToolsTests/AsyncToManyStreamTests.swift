import Testing
@testable import AsyncTools

@Suite("Original multi-subscriber stream termination", .timeLimit(.minutes(1)))
struct AsyncToManyStreamTests {
    @Test
    func finishDrainsLatestValueAndClosesEveryExistingSubscriber() async {
        let source = AsyncToManyStream<Int>()
        let first = source.subscribe(), second = source.subscribe()
        source.send(1)
        source.send(2)

        source.finish()
        source.finish()

        var firstIterator = first.makeAsyncIterator()
        var secondIterator = second.makeAsyncIterator()
        #expect(await firstIterator.next() == 2)
        #expect(await secondIterator.next() == 2)
        #expect(await firstIterator.next() == nil)
        #expect(await secondIterator.next() == nil)
        #expect(source.value == nil)
    }

    @Test
    func cancellingOneSubscriberPreservesTheSurvivorAndItsFinish() async {
        let source = AsyncToManyStream<Int>()
        let cancelledStream = source.subscribe(1), survivor = source.subscribe()
        let ready = StreamStartGate(participants: 2)
        let consumer = Task {
            var iterator = cancelledStream.makeAsyncIterator()
            let first = await iterator.next()
            await ready.wait()
            let last = await iterator.next()
            return (first, last)
        }
        await ready.wait()
        consumer.cancel()
        let cancelled = await consumer.value
        #expect(cancelled.0 == 1)
        #expect(cancelled.1 == nil)

        source.send(3)
        source.finish()
        var iterator = survivor.makeAsyncIterator()
        #expect(await iterator.next() == 3)
        #expect(await iterator.next() == nil)
    }

    @Test
    func finishClearsReplayAndAllowsAnIndependentNewSubscription() async {
        let source = AsyncToManyStream<Int>()
        source.send(17)
        let old = source.subscribe()
        source.finish()

        var oldIterator = old.makeAsyncIterator()
        #expect(await oldIterator.next() == 17)
        #expect(await oldIterator.next() == nil)
        #expect(source.value == nil)

        let fresh = source.subscribe(42)
        var freshIterator = fresh.makeAsyncIterator()
        #expect(await freshIterator.next() == 42)
        source.send(84)
        #expect(await freshIterator.next() == 84)
        source.finish()
        #expect(await freshIterator.next() == nil)
    }

    @Test
    func valueSnapshotsRemainSynchronizedWithConcurrentMutations() async {
        let source = AsyncToManyStream<Int>()
        let start = StreamStartGate(participants: 2)
        let iterations = 10_000
        let observedTotal = await withTaskGroup(of: Int.self, returning: Int.self) { group in
            group.addTask {
                await start.wait()
                for value in 0..<iterations {
                    source.send(value)
                    if value.isMultiple(of: 64) { await Task.yield() }
                }
                return 0
            }
            group.addTask {
                await start.wait()
                var total = 0
                for index in 0..<iterations {
                    total += source.value ?? 0
                    if index.isMultiple(of: 64) { await Task.yield() }
                }
                return total
            }
            var total = 0
            for await value in group { total += value }
            return total
        }
        #expect(observedTotal >= 0)
        #expect(observedTotal <= (iterations - 1) * iterations)
        #expect(source.value == iterations - 1)
    }
}

private actor StreamStartGate {
    private let participants: Int
    private var arrivals = 0
    private var waiters: [CheckedContinuation<Void, Never>] = []

    init(participants: Int) { self.participants = participants }

    func wait() async {
        arrivals += 1
        if arrivals == participants {
            let pending = waiters
            waiters.removeAll()
            for waiter in pending { waiter.resume() }
        } else {
            await withCheckedContinuation { waiters.append($0) }
        }
    }
}
