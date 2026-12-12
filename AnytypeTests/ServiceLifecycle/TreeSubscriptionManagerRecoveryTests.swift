import XCTest
import Foundation
import Services
import AnytypeCore
@preconcurrency import Combine
@testable import Anytype

/// Uses the original manager, data builder, storage and publisher. Only the
/// original RPC-facing toggler is controlled to expose acknowledged/failing work.
final class TreeSubscriptionManagerRecoveryTests: XCTestCase {
    private struct Harness: Sendable {
        let manager: TreeSubscriptionManager
        let toggler: ControlledTreeToggler
        let subscriptionID: String
    }

    private func makeHarness() -> Harness {
        let builder = TreeSubscriptionDataBuilder()
        let id = builder.subscriptionId
        let toggler = ControlledTreeToggler()
        let storage = SubscriptionStorage(
            subId: id, detailsStorage: ObjectDetailsStorage(), toggler: toggler
        )
        let manager = TreeSubscriptionManager(
            subscriptionDataBuilder: builder, subscriptionStorage: storage
        )
        return Harness(manager: manager, toggler: toggler, subscriptionID: id)
    }

    private func start(_ h: Harness, _ ids: [String], space: String = "space-original") async -> Bool {
        await h.manager.startOrUpdateSubscription(spaceId: space, objectIds: ids)
    }

    func testFailedFirstRequestCanRetryTheSameIDs() async {
        let h = makeHarness()
        await h.toggler.failNextStart()
        let failed = await start(h, ["first", "second"])
        let retried = await start(h, ["first", "second"])
        let calls = await h.toggler.snapshot()
        XCTAssertFalse(failed)
        XCTAssertTrue(retried)
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(calls.starts.first, calls.starts.last)
        await h.manager.stopAllSubscriptions()
    }

    func testFailedUpdateKeepsPriorAcknowledgedIDsAndAllowsLaterRetry() async {
        let h = makeHarness()
        let first = await start(h, ["old"])
        await h.toggler.failNextStart()
        let failed = await start(h, ["new"])
        let prior = await start(h, ["old"])
        let retried = await start(h, ["new"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(first)
        XCTAssertFalse(failed)
        XCTAssertFalse(prior)
        XCTAssertTrue(retried)
        XCTAssertEqual(calls.starts.compactMap(\.treeObjectIDs), [["old"], ["new"], ["new"]])
        await h.manager.stopAllSubscriptions()
    }

    func testRepeatedFailuresDoNotBecomeAnAcknowledgedSubscription() async {
        let h = makeHarness()
        for _ in 0..<3 {
            await h.toggler.failNextStart()
            let value = await start(h, ["מקור"])
            XCTAssertFalse(value)
        }
        let recovered = await start(h, ["מקור"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(recovered)
        XCTAssertEqual(calls.starts.count, 4)
        await h.manager.stopAllSubscriptions()
    }

    func testSuccessfulRequestPreservesOriginalIDSetDeduplicationAndSpace() async {
        let h = makeHarness()
        let original = await start(h, ["second", "first", "second"], space: "space-hebrew")
        let reordered = await start(h, ["first", "second"], space: "space-hebrew")
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(original)
        XCTAssertFalse(reordered)
        XCTAssertEqual(calls.starts.count, 1)
        guard case .objects(let data)? = calls.starts.first else {
            XCTFail("The original tree builder must use its object subscription")
            await h.manager.stopAllSubscriptions()
            return
        }
        XCTAssertEqual(data.identifier, h.subscriptionID)
        XCTAssertEqual(data.spaceId, "space-hebrew")
        XCTAssertEqual(data.objectIds, ["second", "first", "second"])
        XCTAssertTrue(data.keys.contains(BundledPropertyKey.links.rawValue))
        XCTAssertTrue(data.keys.contains(BundledPropertyKey.timestamp.rawValue))
        await h.manager.stopAllSubscriptions()
    }

    func testStopAllAllowsTheSameRequestToRegisterAgain() async {
        let h = makeHarness()
        let first = await start(h, ["same"])
        await h.manager.stopAllSubscriptions()
        let restarted = await start(h, ["same"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(first)
        XCTAssertTrue(restarted)
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(calls.stops, [h.subscriptionID])
        await h.manager.stopAllSubscriptions()
    }

    func testFailedStopAllRetainsOriginalResetAndPublisherReplayBehavior() async {
        let h = makeHarness()
        let received = AtomicStorage(0)
        let subscription = h.manager.detailsPublisher.sink { _ in received.value += 1 }
        let first = await start(h, ["same"])
        await h.toggler.failNextStop()
        await h.manager.stopAllSubscriptions()
        let restarted = await start(h, ["same"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(first)
        XCTAssertTrue(restarted)
        // The original storage still owns the acknowledged request after stop
        // failure. Its same-data path replays state without inventing another RPC.
        XCTAssertEqual(calls.starts.count, 1)
        XCTAssertEqual(calls.stops, [h.subscriptionID])
        XCTAssertEqual(received.value, 2)
        await h.manager.stopAllSubscriptions()
        subscription.cancel()
    }

    func testInitialEmptyRequestPublishesOnceAndRemainsDeduplicated() async {
        let h = makeHarness()
        let received = AtomicStorage<[Int]>([])
        let subscription = h.manager.detailsPublisher.sink { received.value.append($0.count) }
        let first = await start(h, [])
        let duplicate = await start(h, [])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(first)
        XCTAssertFalse(duplicate)
        XCTAssertEqual(received.value, [0])
        XCTAssertTrue(calls.starts.isEmpty)
        XCTAssertTrue(calls.stops.isEmpty)
        await h.manager.stopAllSubscriptions()
        subscription.cancel()
    }

    func testFailedEmptyRequestDoesNotPublishClearedStateAndCanRetry() async {
        let h = makeHarness()
        let received = AtomicStorage(0)
        let subscription = h.manager.detailsPublisher.sink { _ in received.value += 1 }
        let initial = await start(h, ["old"])
        let before = received.value
        await h.toggler.failNextStop()
        let failed = await start(h, [])
        XCTAssertTrue(initial)
        XCTAssertFalse(failed)
        XCTAssertEqual(received.value, before)
        let retried = await start(h, [])
        let duplicate = await start(h, [])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(retried)
        XCTAssertFalse(duplicate)
        XCTAssertEqual(calls.stops, [h.subscriptionID, h.subscriptionID])
        XCTAssertEqual(received.value, before + 1)
        await h.manager.stopAllSubscriptions()
        subscription.cancel()
    }

    func testCancelledRequestBeforeEntryDoesNotCallOriginalRPC() async {
        let h = makeHarness()
        let task = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return await h.manager.startOrUpdateSubscription(spaceId: "space", objectIds: ["cancelled"])
        }
        let value = await task.value
        let calls = await h.toggler.snapshot()
        XCTAssertFalse(value)
        XCTAssertTrue(calls.starts.isEmpty)
        let recovered = await start(h, ["cancelled"])
        XCTAssertTrue(recovered)
        await h.manager.stopAllSubscriptions()
    }

    func testCancellationErrorFromOriginalRPCLeavesTheRequestRetryable() async {
        let h = makeHarness()
        await h.toggler.cancelNextStart()
        let cancelled = await start(h, ["same"])
        let recovered = await start(h, ["same"])
        let calls = await h.toggler.snapshot()
        XCTAssertFalse(cancelled)
        XCTAssertTrue(recovered)
        XCTAssertEqual(calls.starts.count, 2)
        await h.manager.stopAllSubscriptions()
    }

    func testAcknowledgedRPCIsRememberedEvenWhenItsCallerWasCancelled() async {
        let h = makeHarness()
        let entered = expectation(description: "original start RPC entered")
        await h.toggler.holdNextStart(entered: entered)
        let task = Task { await h.manager.startOrUpdateSubscription(spaceId: "space-original", objectIds: ["same"]) }
        await fulfillment(of: [entered], timeout: 2)
        task.cancel()
        await h.toggler.releaseHeldStart()
        let value = await task.value
        let duplicate = await start(h, ["same"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(value, "The original RPC completed and published despite cancellation")
        XCTAssertFalse(duplicate)
        XCTAssertEqual(calls.starts.count, 1)
        await h.manager.stopAllSubscriptions()
    }

    func testSuspendedStartCannotBeOvertakenByStopAll() async {
        let h = makeHarness()
        let entered = expectation(description: "start is suspended at original RPC")
        let overlap = expectation(description: "stop must not overlap start")
        overlap.isInverted = true
        await h.toggler.holdNextStart(entered: entered, overlap: overlap)
        let first = Task { await h.manager.startOrUpdateSubscription(spaceId: "space-original", objectIds: ["old"]) }
        await fulfillment(of: [entered], timeout: 2)
        let requested = expectation(description: "stop caller entered")
        let stop = Task {
            requested.fulfill()
            await h.manager.stopAllSubscriptions()
        }
        await fulfillment(of: [requested], timeout: 2)
        await fulfillment(of: [overlap], timeout: 0.05)
        await h.toggler.releaseHeldStart()
        let firstResult = await first.value
        await stop.value
        let again = await start(h, ["old"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(firstResult)
        XCTAssertTrue(again)
        XCTAssertEqual(calls.events, ["start", "stop", "start"])
        XCTAssertEqual(calls.maximumActiveRPCs, 1)
        await h.manager.stopAllSubscriptions()
    }

    func testSuspendedStopCannotClearANewerAcknowledgedStart() async {
        let h = makeHarness()
        let initial = await start(h, ["old"])
        XCTAssertTrue(initial)
        let entered = expectation(description: "stop is suspended at original RPC")
        let overlap = expectation(description: "new start must not overlap stop")
        overlap.isInverted = true
        await h.toggler.holdNextStop(entered: entered, overlap: overlap)
        let stop = Task { await h.manager.stopAllSubscriptions() }
        await fulfillment(of: [entered], timeout: 2)
        let requested = expectation(description: "new start caller entered")
        let newer = Task {
            requested.fulfill()
            return await h.manager.startOrUpdateSubscription(spaceId: "space-original", objectIds: ["new"])
        }
        await fulfillment(of: [requested], timeout: 2)
        await fulfillment(of: [overlap], timeout: 0.05)
        await h.toggler.releaseHeldStop()
        await stop.value
        let newerResult = await newer.value
        let duplicate = await start(h, ["new"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(newerResult)
        XCTAssertFalse(duplicate)
        XCTAssertEqual(calls.events, ["start", "stop", "start"])
        XCTAssertEqual(calls.maximumActiveRPCs, 1)
        await h.manager.stopAllSubscriptions()
    }

    func testIdenticalRequestQueuedBehindFailedStartReallyRetries() async {
        let h = makeHarness()
        let entered = expectation(description: "first start is suspended")
        let overlap = expectation(description: "retry must wait for original failure")
        overlap.isInverted = true
        await h.toggler.holdNextStart(entered: entered, overlap: overlap)
        let first = Task { await h.manager.startOrUpdateSubscription(spaceId: "space-original", objectIds: ["same"]) }
        await fulfillment(of: [entered], timeout: 2)
        let requested = expectation(description: "retry caller entered")
        let retry = Task {
            requested.fulfill()
            return await h.manager.startOrUpdateSubscription(spaceId: "space-original", objectIds: ["same"])
        }
        await fulfillment(of: [requested], timeout: 2)
        await fulfillment(of: [overlap], timeout: 0.05)
        await h.toggler.releaseHeldStart(failing: true)
        let failed = await first.value
        let recovered = await retry.value
        let calls = await h.toggler.snapshot()
        XCTAssertFalse(failed)
        XCTAssertTrue(recovered)
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(calls.maximumActiveRPCs, 1)
        await h.manager.stopAllSubscriptions()
    }

    func testCancelledUpdateWhileAnEarlierRPCIsSuspendedDoesNotReplaceItsAcknowledgement() async {
        let h = makeHarness()
        let entered = expectation(description: "first start is suspended")
        let overlap = expectation(description: "cancelled update must not overlap")
        overlap.isInverted = true
        await h.toggler.holdNextStart(entered: entered, overlap: overlap)
        let first = Task { await h.manager.startOrUpdateSubscription(spaceId: "space-original", objectIds: ["kept"]) }
        await fulfillment(of: [entered], timeout: 2)
        let requested = expectation(description: "queued caller entered")
        let cancelled = Task {
            requested.fulfill()
            return await h.manager.startOrUpdateSubscription(spaceId: "space-original", objectIds: ["cancelled"])
        }
        await fulfillment(of: [requested], timeout: 2)
        await fulfillment(of: [overlap], timeout: 0.05)
        cancelled.cancel()
        await h.toggler.releaseHeldStart()
        let firstResult = await first.value
        let cancelledResult = await cancelled.value
        let duplicate = await start(h, ["kept"])
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(firstResult)
        XCTAssertFalse(cancelledResult)
        XCTAssertFalse(duplicate)
        XCTAssertEqual(calls.starts.count, 1)
        await h.manager.stopAllSubscriptions()
    }
}

private extension SubscriptionData {
    var treeObjectIDs: [String]? {
        guard case .objects(let value) = self else { return nil }
        return value.objectIds
    }
}

private actor ControlledTreeToggler: SubscriptionTogglerProtocol {
    enum Failure: Error { case requested, fixtureDeadline }
    struct Snapshot: Sendable {
        let starts: [SubscriptionData]
        let stops: [String]
        let events: [String]
        let maximumActiveRPCs: Int
    }

    private var starts: [SubscriptionData] = []
    private var stops: [String] = []
    private var events: [String] = []
    private var activeRPCs = 0
    private var maximumActiveRPCs = 0
    private var startFailure: Error?
    private var stopFailure: Error?
    private var startHeld = false
    private var stopHeld = false
    private var heldStart: CheckedContinuation<SubscriptionTogglerResult, Error>?
    private var heldStop: CheckedContinuation<Void, Error>?
    private var entered: XCTestExpectation?
    private var overlap: XCTestExpectation?

    func failNextStart() { startFailure = Failure.requested }
    func cancelNextStart() { startFailure = CancellationError() }
    func failNextStop() { stopFailure = Failure.requested }

    func holdNextStart(entered: XCTestExpectation, overlap: XCTestExpectation? = nil) {
        startHeld = true
        self.entered = entered
        self.overlap = overlap
    }

    func holdNextStop(entered: XCTestExpectation, overlap: XCTestExpectation? = nil) {
        stopHeld = true
        self.entered = entered
        self.overlap = overlap
    }

    func startSubscription(data: SubscriptionData) async throws -> SubscriptionTogglerResult {
        starts.append(data)
        events.append("start")
        activeRPCs += 1
        maximumActiveRPCs = max(maximumActiveRPCs, activeRPCs)
        if activeRPCs > 1 { overlap?.fulfill() }
        defer { activeRPCs -= 1 }
        if startHeld {
            startHeld = false
            let deadline = Task {
                try? await Task.sleep(nanoseconds: 5_000_000_000)
                guard !Task.isCancelled else { return }
                expireHeldStart()
            }
            do {
                let result: SubscriptionTogglerResult = try await withCheckedThrowingContinuation { continuation in
                    heldStart = continuation
                    entered?.fulfill()
                    entered = nil
                }
                deadline.cancel()
                await deadline.value
                return result
            } catch {
                deadline.cancel()
                await deadline.value
                throw error
            }
        }
        if let error = startFailure {
            startFailure = nil
            throw error
        }
        return emptyResult()
    }

    func stopSubscription(id: String) async throws {
        stops.append(id)
        events.append("stop")
        activeRPCs += 1
        maximumActiveRPCs = max(maximumActiveRPCs, activeRPCs)
        if activeRPCs > 1 { overlap?.fulfill() }
        defer { activeRPCs -= 1 }
        if stopHeld {
            stopHeld = false
            let deadline = Task {
                try? await Task.sleep(nanoseconds: 5_000_000_000)
                guard !Task.isCancelled else { return }
                expireHeldStop()
            }
            do {
                try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
                    heldStop = continuation
                    entered?.fulfill()
                    entered = nil
                }
                deadline.cancel()
                await deadline.value
                return
            } catch {
                deadline.cancel()
                await deadline.value
                throw error
            }
        }
        if let error = stopFailure {
            stopFailure = nil
            throw error
        }
    }

    func stopSubscriptions(ids: [String]) async throws {
        for id in ids { try await stopSubscription(id: id) }
    }

    func releaseHeldStart(failing: Bool = false) {
        startHeld = false
        let continuation = heldStart
        heldStart = nil
        if failing {
            continuation?.resume(throwing: Failure.requested)
        } else {
            continuation?.resume(returning: emptyResult())
        }
    }

    func releaseHeldStop() {
        stopHeld = false
        let continuation = heldStop
        heldStop = nil
        continuation?.resume()
    }

    func snapshot() -> Snapshot {
        Snapshot(starts: starts, stops: stops, events: events, maximumActiveRPCs: maximumActiveRPCs)
    }

    private func expireHeldStart() {
        let continuation = heldStart
        heldStart = nil
        continuation?.resume(throwing: Failure.fixtureDeadline)
    }

    private func expireHeldStop() {
        let continuation = heldStop
        heldStop = nil
        continuation?.resume(throwing: Failure.fixtureDeadline)
    }

    private func emptyResult() -> SubscriptionTogglerResult {
        SubscriptionTogglerResult(records: [], dependencies: [], total: 0, prevCount: 0, nextCount: 0)
    }
}
