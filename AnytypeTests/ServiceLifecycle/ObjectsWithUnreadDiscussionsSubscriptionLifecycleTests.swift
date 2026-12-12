import XCTest
import Foundation
import Services
import AsyncTools
import AnytypeCore
import SwiftProtobuf
import ProtobufMessages
@testable import Anytype

/// Uses the original consumer, SubscriptionStorage, builder, aggregator and
/// value types. Only the participant sequence and RPC-facing toggler are
/// controlled to expose actual acknowledgement and suspension boundaries.
@MainActor
final class ObjectsWithUnreadDiscussionsSubscriptionLifecycleTests: XCTestCase {
    func testInitialSnapshotAndLateSubscriberRemainEmpty() async throws {
        let h = makeContext(initial: nil)
        let value = await h.consumer.snapshot
        XCTAssertTrue(value.isEmpty)
        let replay = try await snapshot(h, matching: { $0.isEmpty }) {}
        XCTAssertTrue(replay.isEmpty)
        XCTAssertEqual(h.participants.sequenceReadCount, 0)
        let calls = await h.toggler.snapshot()
        XCTAssertTrue(calls.starts.isEmpty)
        XCTAssertEqual(h.participants.providerLifecycleCalls, 0)
    }

    func testInitialEmptyParticipantsKeepOriginalNoRPCBehavior() async throws {
        let h = makeContext(initial: [], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        let emptyCalls = await h.toggler.snapshot()
        XCTAssertTrue(emptyCalls.starts.isEmpty)
        try h.participants.send([participant("p1")], to: 0)
        try await settled(h, request: 3)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.starts.count, 1)
        XCTAssertEqual(value["space"]?.unreadMessageCount, 4)
    }

    func testFailedRegistrationRetriesUnchangedParticipantIDs() async throws {
        let same = [participant("p1")]
        let h = makeContext(initial: same, records: standardRecords())
        await h.toggler.failNextStart()
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        let failed = await h.consumer.snapshot
        XCTAssertTrue(failed.isEmpty)

        try h.participants.send(same, to: 0)
        try await settled(h, request: 3)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(calls.starts.first, calls.starts.last)
        XCTAssertEqual(value["space"]?.parents.map(\.id), ["parent"])
        XCTAssertEqual(value["space"]?.unreadMessageCount, 4)
    }

    func testRepeatedRegistrationFailuresRemainRetryable() async throws {
        let same = [participant("p1")]
        let h = makeContext(initial: same, records: standardRecords())
        await h.toggler.failNextStart()
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        for request in 3...4 {
            await h.toggler.failNextStart()
            try h.participants.send(same, to: 0)
            try await settled(h, request: request)
            let value = await h.consumer.snapshot
            XCTAssertTrue(value.isEmpty)
        }
        try h.participants.send(same, to: 0)
        try await settled(h, request: 5)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.starts.count, 4)
        XCTAssertEqual(value["space"]?.unreadMessageCount, 4)
    }

    func testChangedParticipantSetRetriesAfterRegistrationFailure() async throws {
        let records = [
            parent("parent", messages: 7, mentions: 0),
            discussion("discussion", subscribers: ["p2"])
        ]
        let h = makeContext(initial: [participant("p1")], records: records)
        await h.toggler.failNextStart()
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        try h.participants.send([participant("p2")], to: 0)
        try await settled(h, request: 3)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(value["space"]?.unreadMessageCount, 7)
    }

    func testAcknowledgedEqualIDSetsKeepOriginalRPCAndBuilderContract() async throws {
        let first = participant("p1")
        let second = participant("p2")
        let h = makeContext(initial: [second, first, second], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        let before = await h.consumer.snapshot
        try h.participants.send([first, second], to: 0)
        try await settled(h, request: 3)
        let calls = await h.toggler.snapshot()
        let after = await h.consumer.snapshot
        XCTAssertEqual(calls.starts, [h.builder.build()])
        XCTAssertEqual(after, before)
        let replay = try await snapshot(h, matching: { $0["space"] != nil }) {}
        XCTAssertEqual(replay, before, "The original late-subscriber replay remains intact")
        guard case .crossSpaceSearch(let data) = try XCTUnwrap(calls.starts.first) else {
            XCTFail("The existing unread builder must use the original cross-Space subscription")
            return
        }
        XCTAssertEqual(data.identifier, "SubscriptionId.ObjectsWithUnreadDiscussions")
        XCTAssertTrue(data.noDepSubscription)
        XCTAssertEqual(data.keys, BundledPropertyKey.discussionParentKeys.map(\.rawValue))
        XCTAssertEqual(h.participants.providerLifecycleCalls, 0)
    }

    func testParticipantChangesReaggregateOriginalRecordsCountsAndOrder() async throws {
        let records = [
            parent("a", discussion: "da", messages: 5, mentions: 2, at: 100),
            parent("b", discussion: "db", messages: 9, mentions: 3, at: 200),
            parent("hidden", discussion: "dc", messages: 7, mentions: 0, at: 300),
            discussion("da", subscribers: ["p1"], at: 100),
            discussion("db", subscribers: ["p2"], at: 200),
            discussion("dc", subscribers: ["p3"], at: 300)
        ]
        let h = makeContext(initial: [participant("p1")], records: records)
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        let firstSnapshot = await h.consumer.snapshot
        let first = try XCTUnwrap(firstSnapshot["space"])
        XCTAssertEqual(first.parents.map(\.id), ["b", "a"])
        XCTAssertEqual(first.unreadMessageCount, 5)
        XCTAssertEqual(first.unsubscribedMentionCount, 3)
        XCTAssertEqual(first.totalMentionCount, 5)

        try h.participants.send([participant("p2")], to: 0)
        try await settled(h, request: 3)
        let changedSnapshot = await h.consumer.snapshot
        let changed = try XCTUnwrap(changedSnapshot["space"])
        XCTAssertEqual(changed.parents.map(\.id), ["b", "a"])
        XCTAssertEqual(changed.unreadMessageCount, 9)
        XCTAssertEqual(changed.unsubscribedMentionCount, 2)
        XCTAssertEqual(changed.totalMentionCount, 5)
        let calls = await h.toggler.snapshot()
        XCTAssertEqual(calls.starts.count, 1)
    }

    func testStopClearsSnapshotAndRejectsActualLateStorageEvent() async throws {
        let h = makeContext(initial: [participant("p1")], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        let populated = await h.consumer.snapshot
        XCTAssertFalse(populated.isEmpty)
        await h.consumer.stopSubscription()
        await sendDetails(parent("parent", messages: 99, mentions: 17), subID: h.builder.subscriptionId)
        let value = await h.consumer.snapshot
        XCTAssertTrue(value.isEmpty)
        let replay = try await snapshot(h, matching: { $0.isEmpty }) {}
        XCTAssertTrue(replay.isEmpty)
        let calls = await h.toggler.snapshot()
        XCTAssertEqual(calls.stops, [h.builder.subscriptionId])
        XCTAssertEqual(h.participants.terminatedSessionCount, 1)
    }

    func testStopDrainsSuspendedRegistrationBeforeUnsubscribe() async throws {
        let h = makeContext(initial: [participant("p1")], records: standardRecords())
        let entered = expectation(description: "original subscribe is suspended")
        await h.toggler.holdNextStart(entered: entered)
        await h.consumer.startSubscription()
        try await wait(entered)

        var stop: Task<Void, Never>?
        _ = try await snapshot(h, skipInitial: true, matching: { $0.isEmpty }) {
            stop = Task { await h.consumer.stopSubscription() }
        }
        let before = await h.toggler.snapshot()
        XCTAssertTrue(before.stops.isEmpty, "Unsubscribe must wait for the issued original subscribe")
        await h.toggler.releaseHeldStart()
        try await drain(try XCTUnwrap(stop))
        let after = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(after.events, ["start", "stop"])
        XCTAssertEqual(after.maximumActiveRPCs, 1)
        XCTAssertTrue(value.isEmpty, "A late acknowledged initial callback belongs to the retired consumer")
    }

    func testSameParticipantsRestartWithFreshOriginalRecordsAfterStop() async throws {
        let h = makeContext(initial: [participant("p1")], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        await h.consumer.stopSubscription()
        await h.toggler.setRecords([
            parent("new-parent", messages: 6, mentions: 2),
            discussion("discussion", subscribers: ["p1"])
        ])
        await h.consumer.startSubscription()
        try await settled(h, session: 1, request: 2)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(value["space"]?.parents.map(\.id), ["new-parent"])
        XCTAssertEqual(value["space"]?.unreadMessageCount, 6)
        XCTAssertEqual(h.participants.sequenceReadCount, 2)
    }

    func testRestartWaitsForSuspendedStopAndRejectsRetiredEvents() async throws {
        let h = makeContext(initial: [participant("p1")], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        let entered = expectation(description: "original unsubscribe is suspended")
        await h.toggler.holdNextStop(entered: entered)
        let stop = Task { await h.consumer.stopSubscription() }
        try await wait(entered)

        let early = expectation(description: "new participant consumer cannot enter before old stop")
        early.isInverted = true
        h.participants.observeSession(1, entered: early)
        let restart = Task { await h.consumer.startSubscription() }
        let negative = await XCTWaiter.fulfillment(of: [early], timeout: 0.05)
        XCTAssertEqual(negative, .completed)
        h.participants.clearSessionObservation(1)
        await sendDetails(parent("parent", messages: 90, mentions: 9), subID: h.builder.subscriptionId)
        let retired = await h.consumer.snapshot
        XCTAssertTrue(retired.isEmpty)

        await h.toggler.setRecords(standardRecords())
        await h.toggler.releaseHeldStop()
        try await drain(stop)
        try await drain(restart)
        try await settled(h, session: 1, request: 2)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.events, ["start", "stop", "start"])
        XCTAssertEqual(calls.maximumActiveRPCs, 1)
        XCTAssertEqual(value["space"]?.unreadMessageCount, 4)
    }

    func testFailedStopBlocksReplacementUntilExplicitSuccessfulStopRetry() async throws {
        let h = makeContext(initial: [participant("p1")], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        await h.toggler.failNextStop()
        await h.consumer.stopSubscription()
        await h.consumer.startSubscription()
        let blocked = await h.consumer.snapshot
        XCTAssertTrue(blocked.isEmpty)
        XCTAssertEqual(h.participants.sequenceReadCount, 1)
        await sendDetails(parent("parent", messages: 80, mentions: 8), subID: h.builder.subscriptionId)
        let late = await h.consumer.snapshot
        XCTAssertTrue(late.isEmpty)

        await h.consumer.stopSubscription()
        await h.consumer.startSubscription()
        try await settled(h, session: 1, request: 2)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.stops, [h.builder.subscriptionId, h.builder.subscriptionId])
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(value["space"]?.unreadMessageCount, 4)
    }

    func testDuplicateStartRetainsOnlyOneOwnedParticipantConsumer() async throws {
        let h = makeContext(initial: [participant("p1")], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        await h.consumer.startSubscription()
        let extra = expectation(description: "duplicate start must not replace an unretired consumer")
        extra.isInverted = true
        h.participants.observeSession(1, entered: extra)
        let observation = await XCTWaiter.fulfillment(of: [extra], timeout: 0.05)
        XCTAssertEqual(observation, .completed)
        h.participants.clearSessionObservation(1)
        XCTAssertEqual(h.participants.sequenceReadCount, 1)
        await h.consumer.stopSubscription()
        XCTAssertEqual(h.participants.terminatedSessionCount, 1)
        let calls = await h.toggler.snapshot()
        XCTAssertEqual(calls.starts.count, 1)
    }

    func testDuplicateStopJoinsOneOriginalUnsubscribe() async throws {
        let h = makeContext(initial: [participant("p1")], records: standardRecords())
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        let entered = expectation(description: "first stop is suspended")
        await h.toggler.holdNextStop(entered: entered)
        let first = Task { await h.consumer.stopSubscription() }
        try await wait(entered)
        let secondEntered = expectation(description: "second stop caller entered")
        let second = Task {
            secondEntered.fulfill()
            await h.consumer.stopSubscription()
        }
        try await wait(secondEntered)
        await h.toggler.releaseHeldStop()
        try await drain(first)
        try await drain(second)
        let calls = await h.toggler.snapshot()
        XCTAssertEqual(calls.stops, [h.builder.subscriptionId])
        XCTAssertEqual(calls.maximumActiveRPCs, 1)
        let value = await h.consumer.snapshot
        XCTAssertTrue(value.isEmpty)
    }

    func testOriginalCancellationErrorLeavesTheSameParticipantSetRetryable() async throws {
        let same = [participant("p1")]
        let h = makeContext(initial: same, records: standardRecords())
        await h.toggler.cancelNextStart()
        await h.consumer.startSubscription()
        try await settled(h, request: 2)
        try h.participants.send(same, to: 0)
        try await settled(h, request: 3)
        let calls = await h.toggler.snapshot()
        let value = await h.consumer.snapshot
        XCTAssertEqual(calls.starts.count, 2)
        XCTAssertEqual(value["space"]?.unreadMessageCount, 4)
    }

    private func makeContext(initial: [Participant]?, records: [ObjectDetails] = []) -> UnreadFixtureContext {
        let builder = ObjectsWithUnreadDiscussionsSubscriptionBuilder()
        let participants = UnreadFixtureParticipants(initial: initial)
        let toggler = UnreadFixtureToggler(records: records)
        let storage = SubscriptionStorage(
            subId: builder.subscriptionId, detailsStorage: ObjectDetailsStorage(), toggler: toggler
        )
        let consumer = ObjectsWithUnreadDiscussionsSubscription(
            subscriptionBuilder: builder, subscriptionStorage: storage, participantsStorage: participants
        )
        let h = UnreadFixtureContext(consumer: consumer, participants: participants, toggler: toggler, builder: builder)
        addTeardownBlock {
            participants.finishAll()
            await toggler.releaseAll()
            await consumer.stopSubscription()
        }
        return h
    }

    private func participant(_ id: String) -> Participant {
        Participant(
            id: id, localName: "משתתף \(id)", globalName: "", icon: nil,
            status: .active, permission: .reader, identity: "identity-\(id)",
            identityProfileLink: "", spaceId: "space", type: "participant"
        )
    }

    private func standardRecords() -> [ObjectDetails] {
        [
            parent("parent", messages: 4, mentions: 1),
            discussion("discussion", subscribers: ["p1"])
        ]
    }

    private func parent(
        _ id: String, discussion: String = "discussion",
        messages: Int, mentions: Int, at: Double = 100
    ) -> ObjectDetails {
        ObjectDetails(id: id, values: [
            BundledPropertyKey.name.rawValue: Google_Protobuf_Value(stringValue: "מקור \(id)"),
            BundledPropertyKey.spaceId.rawValue: Google_Protobuf_Value(stringValue: "space"),
            BundledPropertyKey.resolvedLayout.rawValue: Google_Protobuf_Value(numberValue: Double(DetailsLayout.basic.rawValue)),
            BundledPropertyKey.discussionId.rawValue: Google_Protobuf_Value(stringValue: discussion),
            BundledPropertyKey.unreadMessageCount.rawValue: Google_Protobuf_Value(numberValue: Double(messages)),
            BundledPropertyKey.unreadMentionCount.rawValue: Google_Protobuf_Value(numberValue: Double(mentions)),
            BundledPropertyKey.lastMessageDate.rawValue: Google_Protobuf_Value(numberValue: at)
        ])
    }

    private func discussion(_ id: String, subscribers: [String], at: Double = 100) -> ObjectDetails {
        var list = Google_Protobuf_ListValue()
        list.values = subscribers.map { Google_Protobuf_Value(stringValue: $0) }
        return ObjectDetails(id: id, values: [
            BundledPropertyKey.resolvedLayout.rawValue: Google_Protobuf_Value(numberValue: Double(DetailsLayout.discussion.rawValue)),
            BundledPropertyKey.notificationSubscribers.rawValue: Google_Protobuf_Value(listValue: list),
            BundledPropertyKey.lastMessageDate.rawValue: Google_Protobuf_Value(numberValue: at)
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

    private func settled(_ h: UnreadFixtureContext, session: Int = 0, request: Int) async throws {
        let next = expectation(description: "original consumer finished prior item and requested the next one")
        h.participants.observeNextRequest(session: session, number: request, reached: next)
        try await wait(next)
    }

    private func wait(_ expectation: XCTestExpectation) async throws {
        let result = await XCTWaiter.fulfillment(of: [expectation], timeout: 2)
        guard result == .completed else {
            XCTFail("The actual fixture boundary was not reached")
            throw UnreadFixtureError.boundaryNotReached
        }
    }

    private func drain(_ task: Task<Void, Never>) async throws {
        let finished = expectation(description: "retained original operation returned")
        let observer = Task {
            await task.value
            finished.fulfill()
        }
        do {
            try await wait(finished)
            await observer.value
        } catch {
            task.cancel()
            // Controlled RPC holds expire after five seconds. Retain and join
            // both original tasks even when the two-second assertion fails.
            await task.value
            observer.cancel()
            await observer.value
            throw error
        }
    }

    private func snapshot(
        _ h: UnreadFixtureContext,
        skipInitial: Bool = false,
        matching predicate: @escaping @Sendable ([String: SpaceDiscussionsUnreadInfo]) -> Bool,
        perform: () async throws -> Void
    ) async throws -> [String: SpaceDiscussionsUnreadInfo] {
        let firstRead = expectation(description: "original unread stream initial value was consumed")
        let matched = expectation(description: "original unread stream emitted the required snapshot")
        let result = UnreadFixtureSnapshot()
        let observation = Task {
            var first = true
            for await value in await h.consumer.unreadBySpaceSequence {
                if first {
                    first = false
                    firstRead.fulfill()
                    if skipInitial { continue }
                }
                if predicate(value) {
                    result.store(value)
                    matched.fulfill()
                    return
                }
            }
        }
        do {
            try await wait(firstRead)
            try await perform()
            try await wait(matched)
            observation.cancel()
            await observation.value
            return try XCTUnwrap(result.value)
        } catch {
            observation.cancel()
            await observation.value
            throw error
        }
    }
}

private struct UnreadFixtureContext: Sendable {
    let consumer: ObjectsWithUnreadDiscussionsSubscription
    let participants: UnreadFixtureParticipants
    let toggler: UnreadFixtureToggler
    let builder: ObjectsWithUnreadDiscussionsSubscriptionBuilder
}

private enum UnreadFixtureError: Error {
    case boundaryNotReached
    case missingSession
    case requested
    case heldRPCDeadline
}

/// The real AsyncStream carries real Participant values. Its iterator records
/// the NEXT request, after the consumer has returned from handling the prior
/// item, so retry assertions do not depend on sleeps or private-method calls.
private struct UnreadParticipantSequence: AsyncSequence {
    typealias Element = [Participant]
    let stream: AsyncStream<[Participant]>
    let requested: @Sendable (Int) -> Void

    func makeAsyncIterator() -> Iterator {
        Iterator(base: stream.makeAsyncIterator(), requested: requested)
    }

    struct Iterator: AsyncIteratorProtocol {
        var base: AsyncStream<[Participant]>.Iterator
        let requested: @Sendable (Int) -> Void
        private var count = 0

        init(base: AsyncStream<[Participant]>.Iterator, requested: @escaping @Sendable (Int) -> Void) {
            self.base = base
            self.requested = requested
        }

        mutating func next() async -> [Participant]? {
            count += 1
            requested(count)
            return await base.next()
        }
    }
}

private final class UnreadFixtureParticipants: ParticipantsStorageProtocol, @unchecked Sendable {
    private struct Session {
        let continuation: AsyncStream<[Participant]>.Continuation
        var requests = 0
        var terminated = false
    }
    private struct RequestObservation {
        let session: Int
        let number: Int
        let reached: XCTestExpectation
    }
    private let lock = NSLock()
    private let initial: [Participant]?
    private var sessions: [Session] = []
    private var requestObservations: [RequestObservation] = []
    private var sessionObservations: [Int: XCTestExpectation] = [:]
    private var lifecycleCalls = 0

    init(initial: [Participant]?) { self.initial = initial }
    var participants: [Participant] { initial ?? [] }
    var sequenceReadCount: Int { withLock { sessions.count } }
    var terminatedSessionCount: Int { withLock { sessions.filter(\.terminated).count } }
    var providerLifecycleCalls: Int { withLock { lifecycleCalls } }

    var participantsSequence: AnyAsyncSequence<[Participant]> {
        var index = -1
        let stream = AsyncStream<[Participant]> { continuation in
            let captured = withLock { () -> (Int, XCTestExpectation?) in
                let current = sessions.count
                sessions.append(Session(continuation: continuation))
                return (current, sessionObservations.removeValue(forKey: current))
            }
            index = captured.0
            let current = captured.0
            continuation.onTermination = { [weak self] _ in self?.terminated(current) }
            if let initial { continuation.yield(initial) }
            captured.1?.fulfill()
        }
        let current = index
        return UnreadParticipantSequence(stream: stream) { [weak self] number in
            self?.requested(session: current, number: number)
        }.eraseToAnyAsyncSequence()
    }

    func startSubscription() async { withLock { lifecycleCalls += 1 } }
    func stopSubscription() async { withLock { lifecycleCalls += 1 } }

    func send(_ value: [Participant], to index: Int) throws {
        let continuation = withLock {
            sessions.indices.contains(index) ? sessions[index].continuation : nil
        }
        guard let continuation else { throw UnreadFixtureError.missingSession }
        continuation.yield(value)
    }

    func observeNextRequest(session: Int, number: Int, reached: XCTestExpectation) {
        let complete = withLock { () -> Bool in
            if sessions.indices.contains(session), sessions[session].requests >= number { return true }
            requestObservations.append(RequestObservation(session: session, number: number, reached: reached))
            return false
        }
        if complete { reached.fulfill() }
    }

    func observeSession(_ index: Int, entered: XCTestExpectation) {
        let present = withLock { () -> Bool in
            if sessions.indices.contains(index) { return true }
            sessionObservations[index] = entered
            return false
        }
        if present { entered.fulfill() }
    }

    func clearSessionObservation(_ index: Int) {
        withLock { _ = sessionObservations.removeValue(forKey: index) }
    }

    func finishAll() {
        let continuations = withLock { sessions.map(\.continuation) }
        for continuation in continuations { continuation.finish() }
    }

    private func requested(session: Int, number: Int) {
        let ready = withLock { () -> [XCTestExpectation] in
            guard sessions.indices.contains(session) else { return [] }
            sessions[session].requests = number
            let ready = requestObservations.filter { $0.session == session && $0.number <= number }
            requestObservations.removeAll { $0.session == session && $0.number <= number }
            return ready.map(\.reached)
        }
        for expectation in ready { expectation.fulfill() }
    }

    private func terminated(_ index: Int) {
        withLock {
            guard sessions.indices.contains(index) else { return }
            sessions[index].terminated = true
        }
    }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private actor UnreadFixtureToggler: SubscriptionTogglerProtocol {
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
    func failNextStart() { startFailure = UnreadFixtureError.requested }
    func cancelNextStart() { startFailure = CancellationError() }
    func failNextStop() { stopFailure = UnreadFixtureError.requested }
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
        continuation?.resume(throwing: UnreadFixtureError.heldRPCDeadline)
    }

    private func expireStop() {
        let continuation = heldStop
        heldStop = nil
        continuation?.resume(throwing: UnreadFixtureError.heldRPCDeadline)
    }
}

private final class UnreadFixtureSnapshot: @unchecked Sendable {
    private let lock = NSLock()
    private var stored: [String: SpaceDiscussionsUnreadInfo]?

    var value: [String: SpaceDiscussionsUnreadInfo]? {
        lock.lock()
        defer { lock.unlock() }
        return stored
    }

    func store(_ value: [String: SpaceDiscussionsUnreadInfo]) {
        lock.lock()
        stored = value
        lock.unlock()
    }
}
