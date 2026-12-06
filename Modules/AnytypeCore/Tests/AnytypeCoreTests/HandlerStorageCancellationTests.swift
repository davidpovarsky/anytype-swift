import Foundation
@preconcurrency import Combine
import XCTest
@testable import AnytypeCore

/// Exercise the original actor and native Combine cancellation tokens.
/// No replacement subscription store or copied private cell is used.
@MainActor
final class HandlerStorageCancellationTests: XCTestCase {
    func testExplicitCancellationIsSynchronousForFutureSnapshots() async {
        let storage = HandlerStorage<CancellationHandler>()
        let token = await storage.addHandler(handler: { 41 })
        let before = await storage.handlers()
        XCTAssertEqual(before.map { $0() }, [41])
        token.cancel()
        let after = await storage.handlers()
        XCTAssertTrue(after.isEmpty)
        token.cancel()
        let repeated = await storage.handlers()
        XCTAssertTrue(repeated.isEmpty)
        withExtendedLifetime(token) {}
    }

    func testTokenDeinitializationCancelsOnlyItsOwnHandler() async {
        let storage = HandlerStorage<CancellationHandler>()
        var first: AnyCancellable? = await storage.addHandler(handler: { 1 })
        let second = await storage.addHandler(handler: { 2 })
        XCTAssertNotNil(first)
        let before = await storage.handlers()
        XCTAssertEqual(before.map { $0() }, [1, 2])
        first = nil
        let after = await storage.handlers()
        XCTAssertEqual(after.map { $0() }, [2])
        second.cancel()
        let empty = await storage.handlers()
        XCTAssertTrue(empty.isEmpty)
    }

    func testCapturedSnapshotSurvivesLaterCancellation() async {
        let storage = HandlerStorage<CancellationHandler>()
        let releases = CancellationCounter()
        let token = await registerTrackedHandler(storage, id: 73) { releases.increment() }
        var captured = await storage.handlers()
        XCTAssertEqual(captured.count, 1)
        token.cancel()
        let future = await storage.handlers()
        XCTAssertTrue(future.isEmpty)
        XCTAssertEqual(releases.value, 0, "A previously returned snapshot still owns its original handler")
        XCTAssertEqual(captured.map { $0() }, [73])
        captured.removeAll()
        XCTAssertEqual(releases.value, 1)
        token.cancel()
        XCTAssertEqual(releases.value, 1)
        withExtendedLifetime(token) {}
    }

    func testCancelledHandlersArePrunedWithoutReorderingLiveHandlers() async {
        let storage = HandlerStorage<CancellationHandler>()
        var tokens: [AnyCancellable] = []
        for id in 1...3 {
            tokens.append(await storage.addHandler(handler: { id }))
        }
        tokens[1].cancel()
        tokens.append(await storage.addHandler(handler: { 4 }))
        let afterFirstPrune = await storage.handlers()
        XCTAssertEqual(afterFirstPrune.map { $0() }, [1, 3, 4])
        tokens[2].cancel()
        tokens.append(await storage.addHandler(handler: { 5 }))
        let afterSecondPrune = await storage.handlers()
        XCTAssertEqual(afterSecondPrune.map { $0() }, [1, 4, 5])
        tokens.forEach { $0.cancel() }
        let final = await storage.handlers()
        XCTAssertTrue(final.isEmpty)
    }

    func testConcurrentCancellationAndSnapshotsConvergeWithoutDuplicateHandlers() async {
        // Distinct tokens each have one cancelling worker. The real actor reads
        // the cells concurrently; no test lock serializes that original access.
        for round in 0..<16 {
            let storage = HandlerStorage<CancellationHandler>()
            let base = round * 64
            var registered: [NativeCancellationToken] = []
            for id in base..<(base + 64) {
                registered.append(NativeCancellationToken(await storage.addHandler(handler: { id })))
            }
            let tokens = registered
            let start = DispatchSemaphore(value: 0)
            let workersFinished = XCTestExpectation(description: "Original cancellation workers \(round)")
            workersFinished.expectedFulfillmentCount = 4
            let gateFailures = CancellationCounter()
            let readerStart = CancellationAsyncStartGate()
            let reader = Task.detached {
                await readerStart.wait()
                var invalidSnapshots = 0
                for _ in 0..<128 {
                    let handlers = await storage.handlers()
                    let values = handlers.map { $0() }
                    if Set(values).count != values.count || values.contains(where: { !(base..<(base + 64)).contains($0) }) {
                        invalidSnapshots += 1
                    }
                    await Task.yield()
                }
                return invalidSnapshots
            }
            for worker in 0..<4 {
                DispatchQueue.global(qos: .userInitiated).async {
                    defer { workersFinished.fulfill() }
                    guard start.wait(timeout: .now() + 5) == .success else {
                        gateFailures.increment()
                        return
                    }
                    for index in stride(from: worker, to: tokens.count, by: 4) {
                        tokens[index].cancel()
                    }
                }
            }
            await readerStart.open()
            for _ in 0..<4 { start.signal() }
            let completion = await XCTWaiter.fulfillment(of: [workersFinished], timeout: 10)
            XCTAssertEqual(completion, .completed)
            let invalidSnapshots = await reader.value
            XCTAssertEqual(invalidSnapshots, 0)
            XCTAssertEqual(gateFailures.value, 0)
            let final = await storage.handlers()
            XCTAssertTrue(final.isEmpty)
            withExtendedLifetime(tokens) {}
        }
    }

    func testCancellationReleasesCapturedHandlerOutsideTheCellLock() async {
        let storage = HandlerStorage<CancellationHandler>()
        let release = XCTestExpectation(description: "Captured original handler released")
        let cancellationReturned = XCTestExpectation(description: "Native cancellation returned")
        let observation = CancellationReentryObservation()
        let native = await registerTrackedHandler(storage, id: 99) {
            // Re-enter the real actor from another executor during destruction.
            // A cell lock held while destroying the capture blocks this read.
            let readReturned = DispatchSemaphore(value: 0)
            Task.detached {
                let handlers = await storage.handlers()
                observation.recordCount(handlers.count)
                readReturned.signal()
            }
            observation.recordWait(readReturned.wait(timeout: .now() + 3) == .success)
            release.fulfill()
        }
        let token = NativeCancellationToken(native)
        DispatchQueue.global(qos: .userInitiated).async {
            token.cancel()
            cancellationReturned.fulfill()
        }
        let completion = await XCTWaiter.fulfillment(of: [release, cancellationReturned], timeout: 8)
        XCTAssertEqual(completion, .completed)
        XCTAssertEqual(observation.completedDuringDeinit, true,
                       "Captured user state must be destroyed only after the private cell lock is released")
        XCTAssertEqual(observation.snapshotCount, 0)
        let final = await storage.handlers()
        XCTAssertTrue(final.isEmpty)
        withExtendedLifetime(token) {}
    }

    func testConcurrentAddAndCancellationPreserveUncancelledRegistrations() async {
        let storage = HandlerStorage<CancellationHandler>()
        var initial: [NativeCancellationToken] = []
        for id in 0..<128 {
            initial.append(NativeCancellationToken(await storage.addHandler(handler: { id })))
        }
        let oldTokens = initial
        let start = DispatchSemaphore(value: 0)
        let cancelled = XCTestExpectation(description: "Prior native tokens cancelled")
        let gateFailures = CancellationCounter()
        let additionsStart = CancellationAsyncStartGate()
        let additions = Task.detached {
            await additionsStart.wait()
            var retained: [NativeCancellationToken] = []
            for id in 1_000..<1_128 {
                retained.append(NativeCancellationToken(await storage.addHandler(handler: { id })))
                await Task.yield()
            }
            return retained
        }
        DispatchQueue.global(qos: .userInitiated).async {
            defer { cancelled.fulfill() }
            guard start.wait(timeout: .now() + 5) == .success else {
                gateFailures.increment()
                return
            }
            oldTokens.forEach { $0.cancel() }
        }
        await additionsStart.open()
        start.signal()
        let completion = await XCTWaiter.fulfillment(of: [cancelled], timeout: 10)
        XCTAssertEqual(completion, .completed)
        let newTokens = await additions.value
        XCTAssertEqual(newTokens.count, 128)
        XCTAssertEqual(gateFailures.value, 0)
        let live = await storage.handlers()
        XCTAssertEqual(live.map { $0() }, Array(1_000..<1_128))
        newTokens.forEach { $0.cancel() }
        let final = await storage.handlers()
        XCTAssertTrue(final.isEmpty)
        withExtendedLifetime(oldTokens) {}
        withExtendedLifetime(newTokens) {}
    }
}

private typealias CancellationHandler = @Sendable () -> Int

/// Only transport an immutable native token to its one cancelling worker.
/// This does not synchronize or replace the original actor/private handler cell.
private final class NativeCancellationToken: @unchecked Sendable {
    private let token: AnyCancellable
    init(_ token: AnyCancellable) { self.token = token }
    func cancel() { token.cancel() }
}

private final class CancellationCapture: Sendable {
    let id: Int
    private let onRelease: @Sendable () -> Void
    init(id: Int, onRelease: @escaping @Sendable () -> Void) {
        self.id = id
        self.onRelease = onRelease
    }
    deinit { onRelease() }
}

private func registerTrackedHandler(
    _ storage: HandlerStorage<CancellationHandler>,
    id: Int,
    onRelease: @escaping @Sendable () -> Void
) async -> AnyCancellable {
    let capture = CancellationCapture(id: id, onRelease: onRelease)
    return await storage.addHandler(handler: { capture.id })
}

private final class CancellationCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var count = 0
    func increment() {
        lock.lock()
        count += 1
        lock.unlock()
    }
    var value: Int {
        lock.lock()
        defer { lock.unlock() }
        return count
    }
}

private final class CancellationReentryObservation: @unchecked Sendable {
    private let lock = NSLock()
    private var count: Int?
    private var completed: Bool?
    func recordCount(_ value: Int) {
        lock.lock()
        count = value
        lock.unlock()
    }
    func recordWait(_ value: Bool) {
        lock.lock()
        completed = value
        lock.unlock()
    }
    var snapshotCount: Int? {
        lock.lock()
        defer { lock.unlock() }
        return count
    }
    var completedDuringDeinit: Bool? {
        lock.lock()
        defer { lock.unlock() }
        return completed
    }
}

/// Suspend Swift Tasks without blocking a cooperative executor. Only the
/// synchronous Dispatch workers use the separate bounded semaphore barrier.
private actor CancellationAsyncStartGate {
    private var isOpen = false
    private var waiters: [CheckedContinuation<Void, Never>] = []

    func wait() async {
        guard !isOpen else { return }
        await withCheckedContinuation { continuation in
            waiters.append(continuation)
        }
    }

    func open() {
        guard !isOpen else { return }
        isOpen = true
        let pending = waiters
        waiters.removeAll()
        for waiter in pending { waiter.resume() }
    }
}
