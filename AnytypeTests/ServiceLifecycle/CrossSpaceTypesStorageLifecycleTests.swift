import XCTest
import Foundation
import Services
import AsyncTools
import AnytypeCore
import ProtobufMessages
import SwiftProtobuf
@testable import Anytype

@MainActor
final class CrossSpaceTypesStorageLifecycleTests: XCTestCase {

    func testOriginalBuilderAndProviderKeepOneVaultWideSubscription() async throws {
        let h = makeContext(records: [record("p1", name: "אחד")])
        await h.consumer.startSubscription()
        await h.consumer.startSubscription()
        let actual = await h.toggler.snapshot()
        XCTAssertEqual(h.provider.requestedIDs, [h.builder.subscriptionId])
        XCTAssertEqual(actual.starts, [h.builder.build()])
        guard case let .crossSpaceSearch(data) = h.builder.build(),
              case let .crossSpaceSearch(original) = CrossSpaceTypesSubscriptionBuilder().build() else {
            return XCTFail("The original vault-wide search must remain a cross-space search")
        }
        XCTAssertEqual(data.filters, original.filters)
        XCTAssertEqual(data.sorts, original.sorts)
        XCTAssertEqual(data.keys, [
            BundledPropertyKey.id.rawValue, BundledPropertyKey.name.rawValue,
            BundledPropertyKey.pluralName.rawValue, BundledPropertyKey.uniqueKey.rawValue,
            BundledPropertyKey.spaceId.rawValue, BundledPropertyKey.resolvedLayout.rawValue,
            BundledPropertyKey.recommendedLayout.rawValue, BundledPropertyKey.iconEmoji.rawValue,
            BundledPropertyKey.iconName.rawValue, BundledPropertyKey.iconOption.rawValue,
            BundledPropertyKey.isHidden.rawValue, BundledPropertyKey.isDeleted.rawValue,
            BundledPropertyKey.lastUsedDate.rawValue
        ])
        XCTAssertEqual(data.source, original.source)
        XCTAssertEqual(data.collectionId, original.collectionId)
        XCTAssertTrue(data.noDepSubscription)
    }

    func testInitialSequenceIsEmpty() async throws {
        let h = makeContext(records: [])
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [])
        let actual = await h.toggler.snapshot()
        XCTAssertTrue(actual.starts.isEmpty)
    }

    func testCompleteTypeValuesAndOrderArePreserved() async throws {
        let records = [
            record("p2", name: "שני", space: "space-b", uniqueKey: "id-b"),
            record("p1", name: "first", space: "space-a", uniqueKey: "id-a")
        ]
        let h = makeContext(records: records)
        await h.consumer.startSubscription()
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, records)
        XCTAssertEqual(value.map(\.id), ["p2", "p1"])
    }

    func testLateSubscriberReplaysCurrentTypes() async throws {
        let records = [record("p1", name: "נוכחי")]
        let h = makeContext(records: records)
        await h.consumer.startSubscription()
        let first = try await firstSnapshot(h)
        let late = try await firstSnapshot(h)
        XCTAssertEqual(first, records)
        XCTAssertEqual(late, first)
    }

    func testStopClearsReplayForNewSubscriber() async throws {
        let h = makeContext(records: [record("p1", name: "חשבון קודם")])
        await h.consumer.startSubscription()
        let old = try await firstSnapshot(h)
        XCTAssertEqual(old.map(\.id), ["p1"])
        await h.consumer.stopSubscription()
        let after = try await firstSnapshot(h)
        XCTAssertEqual(after, [])
        let actual = await h.toggler.snapshot()
        XCTAssertEqual(actual.stops, [h.builder.subscriptionId])
    }

    func testStopPublishesEmptyToAttachedOriginalSequence() async throws {
        let h = makeContext(records: [record("p1", name: "attached")])
        await h.consumer.startSubscription()
        let value = try await nextSnapshot(h, matching: { $0.isEmpty }) {
            await h.consumer.stopSubscription()
        }
        XCTAssertEqual(value, [])
    }

    func testFailedNextAccountDoesNotReplayPreviousTypes() async throws {
        let h = makeContext(records: [record("p1", name: "old-account")])
        await h.consumer.startSubscription()
        await h.consumer.stopSubscription()
        await h.toggler.failNextStart()
        await h.consumer.startSubscription()
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [])
        let actual = await h.toggler.snapshot()
        XCTAssertEqual(actual.starts.count, 2)
        XCTAssertEqual(actual.stops.count, 1)
    }

    func testSameQueryRestartUsesFreshAccountRecords() async throws {
        let h = makeContext(records: [record("same-id", name: "old", space: "old-space")])
        await h.consumer.startSubscription()
        await h.consumer.stopSubscription()
        let fresh = record("same-id", name: "חדש", space: "new-space", uniqueKey: "new-identity")
        await h.toggler.setRecords([fresh])
        await h.consumer.startSubscription()
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [fresh])
        let actual = await h.toggler.snapshot()
        XCTAssertEqual(actual.starts, [h.builder.build(), h.builder.build()])
    }

    func testFailedRegistrationAllowsExplicitRetry() async throws {
        let records = [record("p1", name: "retry")]
        let h = makeContext(records: records)
        await h.toggler.failNextStart()
        await h.consumer.startSubscription()
        let failed = try await firstSnapshot(h)
        XCTAssertEqual(failed, [])
        let beforeRetry = await h.toggler.snapshot()
        XCTAssertEqual(beforeRetry.starts.count, 1)
        await h.consumer.startSubscription()
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, records)
        let afterRetry = await h.toggler.snapshot()
        XCTAssertEqual(afterRetry.starts.count, 2)
    }

    func testLateOriginalEventAfterStopCannotRefillReplay() async throws {
        let h = makeContext(records: [record("p1", name: "old")])
        await h.consumer.startSubscription()
        await h.consumer.stopSubscription()
        let late = record("p1", name: "late-callback")
        await sendDetails(late, subID: h.builder.subscriptionId)
        // The real SubscriptionStorage processed the event and called its
        // retained callback; the consumer's retired generation must reject it.
        XCTAssertEqual(h.storage.detailsStorage.get(id: "p1"), late)
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [])
    }

    func testCallbackIsRetiredBeforeSuspendedUnsubscribeCompletes() async throws {
        let h = makeContext(records: [record("p1", name: "old")])
        await h.consumer.startSubscription()
        let entered = expectation(description: "original unsubscribe RPC entered")
        await h.toggler.holdNextStop(entered: entered)
        let stopping = Task { await h.consumer.stopSubscription() }
        retain(stopping, in: h)
        try await wait(entered)
        let late = record("p1", name: "during-stop")
        await sendDetails(late, subID: h.builder.subscriptionId)
        XCTAssertEqual(h.storage.detailsStorage.get(id: "p1"), late)
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [])
        await h.toggler.releaseHeldStop()
        try await drain(stopping)
    }

    func testStopDrainsRegistrationBeforeUnsubscribe() async throws {
        let h = makeContext(records: [record("p1", name: "in-flight")])
        let entered = expectation(description: "original subscribe RPC entered")
        await h.toggler.holdNextStart(entered: entered)
        let starting = Task { await h.consumer.startSubscription() }
        retain(starting, in: h)
        try await wait(entered)

        let callerEntered = expectation(description: "stop caller entered")
        let early = expectation(description: "stop must not finish while registration is held")
        early.isInverted = true
        let completion = CrossSpaceTypesFixtureCompletion(early)
        defer { completion.disarm() }
        let stopping = Task {
            callerEntered.fulfill()
            await h.consumer.stopSubscription()
            completion.finish()
        }
        retain(stopping, in: h)
        try await wait(callerEntered)
        let boundedObservation = await XCTWaiter.fulfillment(of: [early], timeout: 0.05)
        completion.disarm()
        XCTAssertEqual(boundedObservation, .completed)

        await h.toggler.releaseHeldStart()
        try await drain(starting)
        try await drain(stopping)
        let actual = await h.toggler.snapshot()
        XCTAssertEqual(actual.events, ["start", "stop"])
        XCTAssertEqual(actual.maximumActiveRPCs, 1)
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [])
    }

    func testStartWaitsForSuspendedStopBeforeFreshRegistration() async throws {
        let h = makeContext(records: [record("p1", name: "old")])
        await h.consumer.startSubscription()
        let stopEntered = expectation(description: "original unsubscribe is held")
        await h.toggler.holdNextStop(entered: stopEntered)
        let stopping = Task { await h.consumer.stopSubscription() }
        retain(stopping, in: h)
        try await wait(stopEntered)

        let fresh = record("p2", name: "replacement")
        await h.toggler.setRecords([fresh])
        let callerEntered = expectation(description: "replacement caller entered")
        let early = expectation(description: "replacement must not complete before unsubscribe")
        early.isInverted = true
        let completion = CrossSpaceTypesFixtureCompletion(early)
        defer { completion.disarm() }
        let starting = Task {
            callerEntered.fulfill()
            await h.consumer.startSubscription()
            completion.finish()
        }
        retain(starting, in: h)
        try await wait(callerEntered)
        let boundedObservation = await XCTWaiter.fulfillment(of: [early], timeout: 0.05)
        completion.disarm()
        XCTAssertEqual(boundedObservation, .completed)
        let held = await h.toggler.snapshot()
        XCTAssertEqual(held.starts.count, 1)

        await h.toggler.releaseHeldStop()
        try await drain(stopping)
        try await drain(starting)
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [fresh])
        let actual = await h.toggler.snapshot()
        XCTAssertEqual(actual.events, ["start", "stop", "start"])
        XCTAssertEqual(actual.maximumActiveRPCs, 1)
    }

    func testFailedUnsubscribeRequiresExplicitStopRetry() async throws {
        let h = makeContext(records: [record("p1", name: "old")])
        await h.consumer.startSubscription()
        await h.toggler.failNextStop()
        await h.consumer.stopSubscription()
        let fresh = record("p2", name: "fresh")
        await h.toggler.setRecords([fresh])
        await h.consumer.startSubscription()
        let blocked = try await firstSnapshot(h)
        XCTAssertEqual(blocked, [])
        let held = await h.toggler.snapshot()
        XCTAssertEqual(held.starts.count, 1)

        await h.consumer.stopSubscription()
        await h.consumer.startSubscription()
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [fresh])
        let actual = await h.toggler.snapshot()
        XCTAssertEqual(actual.starts.count, 2)
        XCTAssertEqual(actual.stops, [h.builder.subscriptionId, h.builder.subscriptionId])
    }

    func testCancelledRegistrationCannotPublishOrBypassRequiredStop() async throws {
        let h = makeContext(records: [record("p1", name: "cancelled")])
        let entered = expectation(description: "original subscribe RPC entered before cancellation")
        await h.toggler.holdNextStart(entered: entered)
        let starting = Task { await h.consumer.startSubscription() }
        retain(starting, in: h)
        try await wait(entered)
        starting.cancel()
        // This controlled original RPC intentionally returns after cancellation.
        // The real storage still seeds its records and invokes the callback.
        await h.toggler.releaseHeldStart()
        try await drain(starting)
        let cancelled = try await firstSnapshot(h)
        XCTAssertEqual(cancelled, [])
        await h.consumer.startSubscription()
        let beforeStop = await h.toggler.snapshot()
        XCTAssertEqual(beforeStop.starts.count, 1)
        let stillEmpty = try await firstSnapshot(h)
        XCTAssertEqual(stillEmpty, [])

        await h.consumer.stopSubscription()
        let fresh = record("p2", name: "after-cancel")
        await h.toggler.setRecords([fresh])
        await h.consumer.startSubscription()
        let value = try await firstSnapshot(h)
        XCTAssertEqual(value, [fresh])
        let final = await h.toggler.snapshot()
        XCTAssertEqual(final.starts.count, 2)
        XCTAssertEqual(final.stops, [h.builder.subscriptionId])
    }

    private func makeContext(records: [ObjectDetails]) -> CrossSpaceTypesFixtureContext {
        let builder = CrossSpaceTypesFixtureBuilder()
        let toggler = CrossSpaceTypesFixtureToggler(records: records)
        let storage = SubscriptionStorage(
            subId: builder.subscriptionId, detailsStorage: ObjectDetailsStorage(), toggler: toggler
        )
        let provider = CrossSpaceTypesFixtureProvider(storage: storage)
        let consumer = CrossSpaceTypesStorage(
            subscriptionBuilder: builder, subscriptionStorageProvider: provider
        )
        let context = CrossSpaceTypesFixtureContext(
            consumer: consumer, storage: storage, provider: provider,
            toggler: toggler, builder: builder
        )
        addTeardownBlock {
            await toggler.releaseAll()
            await consumer.stopSubscription()
        }
        return context
    }

    private func record(
        _ id: String, name: String, space: String = "space",
        uniqueKey: String = "original-type"
    ) -> ObjectDetails {
        ObjectDetails(id: id, values: [
            BundledPropertyKey.id.rawValue: Google_Protobuf_Value(stringValue: id),
            BundledPropertyKey.name.rawValue: Google_Protobuf_Value(stringValue: name),
            BundledPropertyKey.pluralName.rawValue: Google_Protobuf_Value(stringValue: name + " plural"),
            BundledPropertyKey.uniqueKey.rawValue: Google_Protobuf_Value(stringValue: uniqueKey),
            BundledPropertyKey.spaceId.rawValue: Google_Protobuf_Value(stringValue: space),
            BundledPropertyKey.resolvedLayout.rawValue: Google_Protobuf_Value(numberValue: Double(DetailsLayout.objectType.rawValue)),
            BundledPropertyKey.recommendedLayout.rawValue: Google_Protobuf_Value(numberValue: 0),
            BundledPropertyKey.iconEmoji.rawValue: Google_Protobuf_Value(stringValue: "📘"),
            BundledPropertyKey.iconName.rawValue: Google_Protobuf_Value(stringValue: "book"),
            BundledPropertyKey.iconOption.rawValue: Google_Protobuf_Value(numberValue: 7),
            BundledPropertyKey.isHidden.rawValue: Google_Protobuf_Value(boolValue: false),
            BundledPropertyKey.isDeleted.rawValue: Google_Protobuf_Value(boolValue: false),
            BundledPropertyKey.lastUsedDate.rawValue: Google_Protobuf_Value(numberValue: 1234.5),
            "fixture.opaque.type.value": Google_Protobuf_Value(stringValue: "א/opaque")
        ])
    }

    private func sendDetails(_ details: ObjectDetails, subID: String) async {
        var changed = Anytype_Event.Object.Details.Set()
        changed.id = details.id
        changed.subIds = [subID]
        var fields = Google_Protobuf_Struct()
        fields.fields = details.values
        changed.details = fields
        var message = MiddlewareEventMessage()
        message.value = .objectDetailsSet(changed)
        await EventsBunch(contextId: "", middlewareEvents: [message]).send()
    }

    private func wait(_ expectation: XCTestExpectation) async throws {
        let result = await XCTWaiter.fulfillment(of: [expectation], timeout: 2)
        guard result == .completed else {
            XCTFail("The original event or RPC boundary was not reached")
            throw CrossSpaceTypesFixtureError.boundaryNotReached
        }
    }

    private func retain(_ task: Task<Void, Never>, in context: CrossSpaceTypesFixtureContext) {
        addTeardownBlock {
            await context.toggler.releaseAll()
            task.cancel()
            await task.value
        }
    }

    private func drain(_ task: Task<Void, Never>) async throws {
        let done = expectation(description: "retained operation returned")
        let observer = Task { await task.value; done.fulfill() }
        do {
            try await wait(done)
            await observer.value
        } catch {
            task.cancel()
            // Original held RPCs have a five-second fixture deadline. Join both
            // retained tasks even when the two-second assertion has failed.
            await task.value
            observer.cancel()
            await observer.value
            throw error
        }
    }

    private func firstSnapshot(_ h: CrossSpaceTypesFixtureContext) async throws -> [ObjectDetails] {
        let read = expectation(description: "original sequence produced its first replay value")
        let result = CrossSpaceTypesFixtureSnapshot()
        let observer = Task {
            for await value in await h.consumer.allTypesSequence {
                result.store(value)
                read.fulfill()
                return
            }
        }
        do {
            try await wait(read)
            observer.cancel()
            await observer.value
            return try XCTUnwrap(result.value)
        } catch {
            observer.cancel()
            await observer.value
            throw error
        }
    }

    private func nextSnapshot(
        _ h: CrossSpaceTypesFixtureContext,
        matching predicate: @escaping @Sendable ([ObjectDetails]) -> Bool,
        perform: () async throws -> Void
    ) async throws -> [ObjectDetails] {
        let initial = expectation(description: "attached original sequence consumed its current value")
        let matched = expectation(description: "attached original sequence produced the next matching value")
        let result = CrossSpaceTypesFixtureSnapshot()
        let observer = Task {
            var first = true
            for await value in await h.consumer.allTypesSequence {
                if first {
                    first = false
                    initial.fulfill()
                    continue
                }
                if predicate(value) {
                    result.store(value)
                    matched.fulfill()
                    return
                }
            }
        }
        do {
            try await wait(initial)
            try await perform()
            try await wait(matched)
            observer.cancel()
            await observer.value
            return try XCTUnwrap(result.value)
        } catch {
            observer.cancel()
            await observer.value
            throw error
        }
    }
}

private struct CrossSpaceTypesFixtureContext: Sendable {
    let consumer: CrossSpaceTypesStorage
    let storage: SubscriptionStorage
    let provider: CrossSpaceTypesFixtureProvider
    let toggler: CrossSpaceTypesFixtureToggler
    let builder: CrossSpaceTypesFixtureBuilder
}

private enum CrossSpaceTypesFixtureError: Error {
    case boundaryNotReached
    case requested
    case heldRPCDeadline
}

/// Only the fixture identifier is unique; all original query fields are copied
/// from the genuine CrossSpaceTypesSubscriptionBuilder.
private final class CrossSpaceTypesFixtureBuilder: CrossSpaceTypesSubscriptionBuilderProtocol {
    let subscriptionId = "CrossSpaceTypesFixture." + UUID().uuidString
    func build() -> SubscriptionData {
        guard case let .crossSpaceSearch(original) = CrossSpaceTypesSubscriptionBuilder().build() else {
            preconditionFailure("The original builder must remain vault-wide")
        }
        return .crossSpaceSearch(.init(
            identifier: subscriptionId, sorts: original.sorts, filters: original.filters,
            keys: original.keys, source: original.source,
            noDepSubscription: original.noDepSubscription, collectionId: original.collectionId
        ))
    }
}

private final class CrossSpaceTypesFixtureProvider: SubscriptionStorageProviderProtocol, @unchecked Sendable {
    private let storage: SubscriptionStorage
    private let lock = NSLock()
    private var requested: [String] = []
    init(storage: SubscriptionStorage) { self.storage = storage }
    var requestedIDs: [String] {
        lock.lock()
        defer { lock.unlock() }
        return requested
    }
    func createSubscriptionStorage(subId: String) -> any SubscriptionStorageProtocol {
        lock.lock()
        requested.append(subId)
        lock.unlock()
        return storage
    }
}

private final class CrossSpaceTypesFixtureSnapshot: @unchecked Sendable {
    private let lock = NSLock()
    private var stored: [ObjectDetails]?
    var value: [ObjectDetails]? {
        lock.lock()
        defer { lock.unlock() }
        return stored
    }
    func store(_ value: [ObjectDetails]) {
        lock.lock()
        stored = value
        lock.unlock()
    }
}

private final class CrossSpaceTypesFixtureCompletion: @unchecked Sendable {
    private let lock = NSLock()
    private var observation: XCTestExpectation?
    init(_ observation: XCTestExpectation) { self.observation = observation }
    func finish() {
        lock.lock()
        let current = observation
        observation = nil
        lock.unlock()
        current?.fulfill()
    }
    func disarm() {
        lock.lock()
        observation = nil
        lock.unlock()
    }
}

private actor CrossSpaceTypesFixtureToggler: SubscriptionTogglerProtocol {
    struct Snapshot: Sendable {
        let starts: [SubscriptionData]
        let stops: [String]
        let events: [String]
        let maximumActiveRPCs: Int
    }
    private var records: [ObjectDetails]
    private var starts: [SubscriptionData] = []
    private var stops: [String] = []
    private var events: [String] = []
    private var activeRPCs = 0
    private var maximumActiveRPCs = 0
    private var startFailure: Error?
    private var stopFailure: Error?
    private var nextStartEntered: XCTestExpectation?
    private var nextStopEntered: XCTestExpectation?
    private var heldStart: CheckedContinuation<SubscriptionTogglerResult, Error>?
    private var heldStop: CheckedContinuation<Void, Error>?

    init(records: [ObjectDetails]) { self.records = records }
    func setRecords(_ values: [ObjectDetails]) { records = values }
    func failNextStart() { startFailure = CrossSpaceTypesFixtureError.requested }
    func cancelNextStart() { startFailure = CancellationError() }
    func failNextStop() { stopFailure = CrossSpaceTypesFixtureError.requested }
    func holdNextStart(entered: XCTestExpectation) { nextStartEntered = entered }
    func holdNextStop(entered: XCTestExpectation) { nextStopEntered = entered }

    func startSubscription(data: SubscriptionData) async throws -> SubscriptionTogglerResult {
        starts.append(data)
        events.append("start")
        activeRPCs += 1
        maximumActiveRPCs = max(maximumActiveRPCs, activeRPCs)
        defer { activeRPCs -= 1 }
        if let entered = nextStartEntered {
            nextStartEntered = nil
            let deadline = Task {
                try? await Task.sleep(nanoseconds: 5_000_000_000)
                guard !Task.isCancelled else { return }
                expireStart()
            }
            do {
                let result: SubscriptionTogglerResult = try await withCheckedThrowingContinuation {
                    heldStart = $0
                    entered.fulfill()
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
        return result()
    }

    func stopSubscription(id: String) async throws {
        stops.append(id)
        events.append("stop")
        activeRPCs += 1
        maximumActiveRPCs = max(maximumActiveRPCs, activeRPCs)
        defer { activeRPCs -= 1 }
        if let entered = nextStopEntered {
            nextStopEntered = nil
            let deadline = Task {
                try? await Task.sleep(nanoseconds: 5_000_000_000)
                guard !Task.isCancelled else { return }
                expireStop()
            }
            do {
                try await withCheckedThrowingContinuation { (continuation: CheckedContinuation<Void, Error>) in
                    heldStop = continuation
                    entered.fulfill()
                }
                deadline.cancel()
                await deadline.value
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

    func releaseHeldStart() {
        let continuation = heldStart
        heldStart = nil
        continuation?.resume(returning: result())
    }

    func releaseHeldStop() {
        let continuation = heldStop
        heldStop = nil
        continuation?.resume()
    }

    func releaseAll() {
        nextStartEntered = nil
        nextStopEntered = nil
        releaseHeldStart()
        releaseHeldStop()
    }

    func snapshot() -> Snapshot {
        Snapshot(starts: starts, stops: stops, events: events, maximumActiveRPCs: maximumActiveRPCs)
    }

    private func result() -> SubscriptionTogglerResult {
        SubscriptionTogglerResult(
            records: records, dependencies: [], total: records.count, prevCount: 0, nextCount: 0
        )
    }

    private func expireStart() {
        let continuation = heldStart
        heldStart = nil
        continuation?.resume(throwing: CrossSpaceTypesFixtureError.heldRPCDeadline)
    }

    private func expireStop() {
        let continuation = heldStop
        heldStop = nil
        continuation?.resume(throwing: CrossSpaceTypesFixtureError.heldRPCDeadline)
    }
}

