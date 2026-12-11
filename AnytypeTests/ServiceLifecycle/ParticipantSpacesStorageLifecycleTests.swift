import AnytypeCore
import AsyncTools
import Combine
import Foundation
import Services
import XCTest
@testable import Anytype

/// Exercises the existing consumer with its original SpaceView/Participant
/// values, publishers and async-sequence boundary. No provider, Login, RPC or
/// account-authority implementation is replaced by this fixture.
@MainActor
final class ParticipantSpacesStorageLifecycleTests: XCTestCase {
    func testInitialSnapshotPublisherAndUnknownSharingLimitRemainEmpty() throws {
        let context = makeContext(sharedSpacesLimit: nil)
        defer { context.finishSources() }
        let values = ParticipantFixtureRecorder()
        let observation = context.storage.allParticipantSpacesPublisher.sink { values.append($0) }
        defer { observation.cancel() }

        XCTAssertTrue(context.storage.allParticipantSpaces.isEmpty)
        XCTAssertEqual(values.values.count, 1)
        XCTAssertTrue(try XCTUnwrap(values.values.first).isEmpty)
        XCTAssertNil(context.storage.spaceSharingInfo)
        XCTAssertEqual(context.participants.sequenceReadCount, 0)
        XCTAssertEqual(context.spaces.publisherReadCount, 0)
    }

    func testOriginalJoinPreservesSpaceOrderAndFirstMatchingParticipant() async throws {
        let secondSpace = space("view-b", target: "space-b")
        let firstSpace = space("view-a", target: "space-a")
        let first = participant("first-a", space: "space-a", permission: .reader)
        let duplicate = participant("second-a", space: "space-a", permission: .owner)
        let other = participant("b", space: "space-b", permission: .writer)
        let context = makeContext(
            spaces: [secondSpace, firstSpace],
            participants: [first, duplicate, other]
        )
        defer { context.finishSources() }

        let actual = try await snapshot(context.storage, matching: { $0.count == 2 }) {
            await context.storage.startSubscription()
        }
        XCTAssertEqual(actual.map(\.spaceView), [secondSpace, firstSpace])
        XCTAssertEqual(actual.map(\.participant), [other, first])
        XCTAssertEqual(actual[1].permissions, SpacePermissions(
            spaceView: firstSpace, participant: first, isLocalMode: false
        ))
        try await stop(context)
    }

    func testMissingParticipantKeepsOriginalSpaceAndPermissionCalculation() async throws {
        let view = space("unmatched", target: "space-without-participant")
        let context = makeContext(spaces: [view], participants: [])
        defer { context.finishSources() }

        let actual = try await snapshot(context.storage, matching: { $0.count == 1 }) {
            await context.storage.startSubscription()
        }
        XCTAssertEqual(actual[0].spaceView, view)
        XCTAssertNil(actual[0].participant)
        XCTAssertEqual(actual[0].permissions, SpacePermissions(
            spaceView: view, participant: nil, isLocalMode: false
        ))
        XCTAssertFalse(actual[0].isOwner)
        try await stop(context)
    }

    func testLocalModeUsesOriginalPermissionRules() async throws {
        let view = space("local", target: "space-local")
        let owner = participant("owner-local", space: "space-local", permission: .owner)
        let context = makeContext(
            spaces: [view], participants: [owner], configuration: .localOnly
        )
        defer { context.finishSources() }

        let actual = try await snapshot(context.storage, matching: { $0.count == 1 }) {
            await context.storage.startSubscription()
        }
        XCTAssertEqual(actual[0].permissions, SpacePermissions(
            spaceView: view, participant: owner, isLocalMode: true
        ))
        XCTAssertFalse(actual[0].canBeShared)
        XCTAssertFalse(actual[0].canStopSharing)
        XCTAssertFalse(actual[0].canLeave)
        try await stop(context)
    }

    func testOriginalSpaceLookupAndFilteredPublisherUseJoinedValues() async throws {
        let view = space("lookup", target: "space-lookup")
        let member = participant("member", space: "space-lookup", permission: .writer)
        let context = makeContext(spaces: [view], participants: [member])
        defer { context.finishSources() }
        let actual = try await snapshot(context.storage, matching: { $0.count == 1 }) {
            await context.storage.startSubscription()
        }

        XCTAssertEqual(context.storage.participantSpaceView(spaceId: "space-lookup"), actual[0])
        XCTAssertNil(context.storage.participantSpaceView(spaceId: "absent"))
        let received = ParticipantFixtureRecorder()
        let observed = expectation(description: "original space-specific publisher")
        let observation = context.storage.participantSpaceViewPublisher(spaceId: "space-lookup")
            .prefix(1)
            .sink {
                received.append([$0])
                observed.fulfill()
            }
        defer { observation.cancel() }
        let result = await XCTWaiter.fulfillment(of: [observed], timeout: 2)
        XCTAssertEqual(result, .completed)
        XCTAssertEqual(received.values.last, [actual[0]])
        try await stop(context)
    }

    func testStopRetiresPublishedSnapshotBeforeReturning() async throws {
        let context = populatedContext()
        defer { context.finishSources() }
        _ = try await snapshot(context.storage, matching: { !$0.isEmpty }) {
            await context.storage.startSubscription()
        }

        let cleared = try await snapshot(context.storage, matching: { $0.isEmpty }) {
            await context.storage.stopSubscription()
        }
        XCTAssertTrue(cleared.isEmpty)
        XCTAssertTrue(context.storage.allParticipantSpaces.isEmpty)
        XCTAssertTrue(context.storage.activeParticipantSpaces.isEmpty)
    }

    func testStopClearsSharingCountWithoutReplacingOriginalProfileLimit() async throws {
        let context = populatedContext(sharedSpacesLimit: 4)
        defer { context.finishSources() }
        _ = try await snapshot(context.storage, matching: { !$0.isEmpty }) {
            await context.storage.startSubscription()
        }
        XCTAssertEqual(context.storage.spaceSharingInfo?.sharedSpacesCount, 1)
        XCTAssertEqual(context.storage.spaceSharingInfo?.sharedSpacesLimit, 4)

        try await stop(context)
        XCTAssertEqual(context.storage.spaceSharingInfo?.sharedSpacesCount, 0)
        XCTAssertEqual(context.storage.spaceSharingInfo?.sharedSpacesLimit, 4)
        XCTAssertEqual(context.storage.spaceSharingInfo?.limitsAllowSharing, true)
    }

    func testRepeatedStartCannotLeaveAnEarlierConsumerPublishingAfterStop() async throws {
        let context = populatedContext()
        defer { context.finishSources() }
        _ = try await snapshot(context.storage, matching: { !$0.isEmpty }) {
            await context.storage.startSubscription()
        }
        await context.storage.startSubscription()
        try await stop(context)
        XCTAssertTrue(context.storage.allParticipantSpaces.isEmpty)

        // Retain and invoke the original first upstream continuation. This
        // catches the overwritten-task-handle/orphaned-consumer failure.
        try await noPublication(context.storage, matching: { !$0.isEmpty }) {
            try context.participants.send(
                [participant("late-old", space: "space-a", permission: .owner)],
                toSession: 0
            )
            context.spaces.send([space("view-a", target: "space-a")])
        }
        XCTAssertEqual(context.participants.sequenceReadCount, 1)
        XCTAssertEqual(context.spaces.publisherReadCount, 1)
        XCTAssertTrue(context.storage.allParticipantSpaces.isEmpty)
    }

    func testRestartReceivesFreshOriginalProviderValues() async throws {
        let context = populatedContext()
        defer { context.finishSources() }
        _ = try await snapshot(context.storage, matching: { !$0.isEmpty }) {
            await context.storage.startSubscription()
        }
        try await stop(context)

        let freshSpace = space("view-b", target: "space-b")
        let freshParticipant = participant("member-b", space: "space-b", permission: .reader)
        context.spaces.send([freshSpace])
        context.participants.setNextInitial([freshParticipant])
        let actual = try await snapshot(context.storage, matching: {
            $0.first?.participant?.id == "member-b"
        }) {
            await context.storage.startSubscription()
        }
        XCTAssertEqual(actual.map(\.spaceView), [freshSpace])
        XCTAssertEqual(actual.map(\.participant), [freshParticipant])
        XCTAssertEqual(context.participants.sequenceReadCount, 2)
        try await stop(context)
    }

    func testNextStartWithoutParticipantEmissionKeepsPreviousSnapshotRetired() async throws {
        let context = populatedContext()
        defer { context.finishSources() }
        _ = try await snapshot(context.storage, matching: { !$0.isEmpty }) {
            await context.storage.startSubscription()
        }
        try await stop(context)
        context.spaces.send([space("view-b", target: "space-b")])
        context.participants.setNextInitial(nil)
        let entered = expectation(description: "new original participant sequence requested")
        context.participants.observeSession(1, entered: entered)
        await context.storage.startSubscription()
        let result = await XCTWaiter.fulfillment(of: [entered], timeout: 2)
        XCTAssertEqual(result, .completed)
        XCTAssertTrue(context.storage.allParticipantSpaces.isEmpty)

        // An upstream that has not produced its first value cannot restore the
        // consumer's previous published snapshot. This is not an account-
        // authorization claim about either original provider's own cache.
        try await noPublication(context.storage, matching: { !$0.isEmpty }) {
            try context.participants.send(
                [participant("old", space: "space-a", permission: .owner)],
                toSession: 0
            )
        }
        try await stop(context)
    }

    func testRetiredUpstreamCannotOverwriteReplacementSnapshot() async throws {
        let context = populatedContext()
        defer { context.finishSources() }
        _ = try await snapshot(context.storage, matching: { !$0.isEmpty }) {
            await context.storage.startSubscription()
        }
        try await stop(context)

        context.spaces.send([space("view-new", target: "space-new")])
        context.participants.setNextInitial([
            participant("fresh", space: "space-new", permission: .reader)
        ])
        let current = try await snapshot(context.storage, matching: {
            $0.first?.participant?.id == "fresh"
        }) {
            await context.storage.startSubscription()
        }
        try await noPublication(context.storage, matching: {
            $0.contains { $0.participant?.id == "late-retired" }
        }) {
            try context.participants.send(
                [participant("late-retired", space: "space-new", permission: .owner)],
                toSession: 0
            )
        }
        XCTAssertEqual(context.storage.allParticipantSpaces, current)
        try await stop(context)
    }

    func testCancelledStartBeforeEntryDoesNotObserveOriginalProviders() async throws {
        let context = populatedContext()
        defer { context.finishSources() }
        let gate = ParticipantFixtureGate()
        let finished = expectation(description: "cancelled consumer startup returned")
        let task = Task {
            await gate.wait()
            await context.storage.startSubscription()
            finished.fulfill()
        }
        task.cancel()
        await gate.release()
        try await drain(task, finished: finished)

        XCTAssertEqual(context.participants.sequenceReadCount, 0)
        XCTAssertEqual(context.spaces.publisherReadCount, 0)
        XCTAssertTrue(context.storage.allParticipantSpaces.isEmpty)
        try await stop(context)
    }

    func testRepeatedStopDoesNotStartOrStopOriginalProviderServices() async throws {
        let context = populatedContext()
        defer { context.finishSources() }
        try await stop(context)
        _ = try await snapshot(context.storage, matching: { !$0.isEmpty }) {
            await context.storage.startSubscription()
        }
        try await stop(context)
        try await stop(context)

        XCTAssertTrue(context.storage.allParticipantSpaces.isEmpty)
        XCTAssertEqual(context.spaces.providerLifecycleCalls, 0)
        XCTAssertEqual(context.participants.providerLifecycleCalls, 0)
        XCTAssertEqual(context.profile.providerLifecycleCalls, 0)
    }

    func testExistingActiveJoiningAndLoadingPublisherSemanticsArePreserved() async throws {
        let active = space("active", target: "space-active")
        let joining = space("joining", target: "space-joining", accountStatus: .spaceJoining)
        let loading = space("loading", target: "space-loading", localStatus: .loading)
        let removed = space("removed", target: "space-removed", accountStatus: .spaceDeleted)
        let context = makeContext(
            spaces: [active, joining, loading, removed], participants: []
        )
        defer { context.finishSources() }
        _ = try await snapshot(context.storage, matching: { $0.count == 4 }) {
            await context.storage.startSubscription()
        }

        XCTAssertEqual(context.storage.activeParticipantSpaces.map(\.id), ["active"])
        let activeAndJoining = try await snapshot(
            context.storage.activeParticipantSpacesPublisher,
            matching: { $0.map(\.id) == ["active", "joining"] }
        ) {}
        let activeAndLoading = try await snapshot(
            context.storage.activeOrLoadingParticipantSpacesPublisher,
            matching: { $0.map(\.id) == ["active", "loading"] }
        ) {}
        XCTAssertEqual(activeAndJoining.map(\.id), ["active", "joining"])
        XCTAssertEqual(activeAndLoading.map(\.id), ["active", "loading"])
        try await stop(context)
    }

    func testWaitingConsumerDoesNotRetainStorageAndCancelsOnDeinit() async throws {
        let spaces = ParticipantFixtureSpaceViews([space("pending", target: "space-pending")])
        let participants = ParticipantFixtureParticipants(initial: nil)
        let profile = ParticipantFixtureProfile(sharedSpacesLimit: 3)
        let configuration = ParticipantFixtureConfiguration(.anytype)
        defer {
            participants.finishAll()
            spaces.finish()
        }
        let entered = expectation(description: "waiting original sequence entered")
        let terminated = expectation(description: "waiting upstream eventually cancelled")
        participants.observeSession(0, entered: entered, terminated: terminated)

        var storage: ParticipantSpacesStorage? = ParticipantSpacesStorage(
            spaceViewsStorage: spaces,
            participantsStorage: participants,
            serverConfigurationStorage: configuration,
            profileStorage: profile
        )
        weak var weakStorage = storage
        await storage?.startSubscription()
        let entryResult = await XCTWaiter.fulfillment(of: [entered], timeout: 2)
        XCTAssertEqual(entryResult, .completed)
        storage = nil
        let terminationResult = await XCTWaiter.fulfillment(of: [terminated], timeout: 2)
        XCTAssertEqual(terminationResult, .completed)
        XCTAssertNil(weakStorage)
        // This observes eventual original AsyncAlgorithms cancellation. It does
        // not claim stop joins every upstream provider/internal child.
    }

    private func populatedContext(sharedSpacesLimit: Int? = 3) -> ParticipantFixtureContext {
        makeContext(
            spaces: [space("view-a", target: "space-a")],
            participants: [participant("member-a", space: "space-a", permission: .owner)],
            sharedSpacesLimit: sharedSpacesLimit
        )
    }

    private func makeContext(
        spaces: [SpaceView] = [],
        participants: [Participant]? = [],
        configuration: NetworkServerConfig = .anytype,
        sharedSpacesLimit: Int? = 3
    ) -> ParticipantFixtureContext {
        let spaceProvider = ParticipantFixtureSpaceViews(spaces)
        let participantProvider = ParticipantFixtureParticipants(initial: participants)
        let config = ParticipantFixtureConfiguration(configuration)
        let profile = ParticipantFixtureProfile(sharedSpacesLimit: sharedSpacesLimit)
        return ParticipantFixtureContext(
            spaces: spaceProvider, participants: participantProvider, profile: profile,
            storage: ParticipantSpacesStorage(
                spaceViewsStorage: spaceProvider,
                participantsStorage: participantProvider,
                serverConfigurationStorage: config,
                profileStorage: profile
            )
        )
    }

    private func space(
        _ id: String,
        target: String,
        accountStatus: SpaceStatus = .spaceActive,
        localStatus: SpaceStatus = .ok
    ) -> SpaceView {
        SpaceView(
            id: id, name: "מרחב \(id)", description: "original description",
            objectIconImage: .object(.profile(.placeholder)), targetSpaceId: target,
            createdDate: nil, joinDate: nil,
            accountStatus: accountStatus, localStatus: localStatus,
            spaceAccessType: .shared, readersLimit: 8, writersLimit: 3,
            chatId: "", spaceOrder: "", spaceType: .regular,
            pushNotificationEncryptionKey: "", pushNotificationMode: .all,
            forceAllIds: [], forceMuteIds: [], forceMentionIds: [],
            oneToOneIdentity: "", homepage: SpaceHomepage(rawValue: "")
        )
    }

    private func participant(
        _ id: String, space: String, permission: ParticipantPermissions
    ) -> Participant {
        Participant(
            id: id, localName: "משתתף \(id)", globalName: "", icon: nil,
            status: .active, permission: permission,
            identity: "identity-\(id)", identityProfileLink: "",
            spaceId: space, type: "participant"
        )
    }

    private func snapshot(
        _ storage: ParticipantSpacesStorage,
        matching predicate: @escaping @Sendable ([ParticipantSpaceViewData]) -> Bool,
        perform: () async -> Void
    ) async throws -> [ParticipantSpaceViewData] {
        try await snapshot(storage.allParticipantSpacesPublisher, matching: predicate, perform: perform)
    }

    private func snapshot(
        _ publisher: AnyPublisher<[ParticipantSpaceViewData], Never>,
        matching predicate: @escaping @Sendable ([ParticipantSpaceViewData]) -> Bool,
        perform: () async -> Void
    ) async throws -> [ParticipantSpaceViewData] {
        let reached = expectation(description: "original joined snapshot")
        let values = ParticipantFixtureRecorder()
        let observation = publisher.filter(predicate).prefix(1).sink {
            values.append($0)
            reached.fulfill()
        }
        defer { observation.cancel() }
        await perform()
        let result = await XCTWaiter.fulfillment(of: [reached], timeout: 2)
        guard result == .completed else {
            XCTFail("The original joined publisher did not reach the specified event boundary")
            throw ParticipantFixtureError.boundaryNotReached
        }
        return try XCTUnwrap(values.values.last)
    }

    private func noPublication(
        _ storage: ParticipantSpacesStorage,
        matching predicate: @escaping @Sendable ([ParticipantSpaceViewData]) -> Bool,
        perform: () throws -> Void
    ) async throws {
        let forbidden = expectation(description: "retired consumer publication")
        forbidden.isInverted = true
        let observation = storage.allParticipantSpacesPublisher.filter(predicate).prefix(1)
            .sink { _ in forbidden.fulfill() }
        defer { observation.cancel() }
        try perform()
        let result = await XCTWaiter.fulfillment(of: [forbidden], timeout: 2)
        XCTAssertEqual(result, .completed)
        // Bounded negative observation after a real retained upstream yield;
        // no throughput, latency, or universal scheduling claim is made.
    }

    private func stop(_ context: ParticipantFixtureContext) async throws {
        let finished = expectation(description: "original consumer retirement returned")
        let task = Task {
            await context.storage.stopSubscription()
            finished.fulfill()
        }
        try await drain(task, finished: finished)
    }

    private func drain(_ task: Task<Void, Never>, finished: XCTestExpectation) async throws {
        let result = await XCTWaiter.fulfillment(of: [finished], timeout: 2)
        guard result == .completed else {
            task.cancel()
            XCTFail("The original consumer operation did not finish within the fixture boundary")
            throw ParticipantFixtureError.boundaryNotReached
        }
        await task.value
    }
}

private struct ParticipantFixtureContext {
    let spaces: ParticipantFixtureSpaceViews
    let participants: ParticipantFixtureParticipants
    let profile: ParticipantFixtureProfile
    let storage: ParticipantSpacesStorage

    func finishSources() {
        participants.finishAll()
        spaces.finish()
    }
}

private enum ParticipantFixtureError: Error {
    case boundaryNotReached
    case missingOriginalSession
}

private final class ParticipantFixtureSpaceViews: SpaceViewsStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private let subject: CurrentValueSubject<[SpaceView], Never>
    private var publisherReads = 0
    private var lifecycleCalls = 0

    init(_ values: [SpaceView]) { subject = CurrentValueSubject(values) }
    var allSpaceViews: [SpaceView] { subject.value }
    var allSpaceViewsPublisher: AnyPublisher<[SpaceView], Never> {
        withLock { publisherReads += 1 }
        return subject.eraseToAnyPublisher()
    }
    var publisherReadCount: Int { withLock { publisherReads } }
    var providerLifecycleCalls: Int { withLock { lifecycleCalls } }

    func startSubscription() async { withLock { lifecycleCalls += 1 } }
    func stopSubscription() async { withLock { lifecycleCalls += 1 } }
    func spaceView(spaceViewId: String) -> SpaceView? { allSpaceViews.first { $0.id == spaceViewId } }
    func spaceView(spaceId: String) -> SpaceView? { allSpaceViews.first { $0.targetSpaceId == spaceId } }
    func spaceInfo(spaceId: String) -> AccountInfo? { nil }
    func addSpaceInfo(spaceId: String, info: AccountInfo) {}
    func send(_ values: [SpaceView]) { subject.send(values) }
    func finish() { subject.send(completion: .finished) }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private final class ParticipantFixtureParticipants: ParticipantsStorageProtocol, @unchecked Sendable {
    private struct Session {
        let continuation: AsyncStream<[Participant]>.Continuation
    }
    private struct Observation {
        let entered: XCTestExpectation
        let terminated: XCTestExpectation?
    }
    private let lock = NSLock()
    private var initial: [Participant]?
    private var sessions: [Session] = []
    private var observations: [Int: Observation] = [:]
    private var lifecycleCalls = 0

    init(initial: [Participant]?) { self.initial = initial }
    var participants: [Participant] { withLock { initial ?? [] } }
    var sequenceReadCount: Int { withLock { sessions.count } }
    var providerLifecycleCalls: Int { withLock { lifecycleCalls } }
    var participantsSequence: AnyAsyncSequence<[Participant]> {
        AsyncStream<[Participant]>(bufferingPolicy: .bufferingNewest(1)) { continuation in
            let captured = withLock { () -> (Int, [Participant]?, Observation?) in
                let index = sessions.count
                sessions.append(Session(continuation: continuation))
                return (index, initial, observations[index])
            }
            let index = captured.0
            continuation.onTermination = { [weak self] _ in
                self?.didTerminate(index)
            }
            if let first = captured.1 { continuation.yield(first) }
            captured.2?.entered.fulfill()
        }.eraseToAnyAsyncSequence()
    }

    func startSubscription() async { withLock { lifecycleCalls += 1 } }
    func stopSubscription() async { withLock { lifecycleCalls += 1 } }
    func setNextInitial(_ value: [Participant]?) { withLock { initial = value } }

    func observeSession(
        _ index: Int, entered: XCTestExpectation, terminated: XCTestExpectation? = nil
    ) {
        withLock { observations[index] = Observation(entered: entered, terminated: terminated) }
    }

    func send(_ value: [Participant], toSession index: Int) throws {
        let continuation = withLock { () -> AsyncStream<[Participant]>.Continuation? in
            guard sessions.indices.contains(index) else { return nil }
            return sessions[index].continuation
        }
        guard let continuation else { throw ParticipantFixtureError.missingOriginalSession }
        continuation.yield(value)
    }

    func finishAll() {
        let retained = withLock { sessions.map(\.continuation) }
        for continuation in retained { continuation.finish() }
    }

    private func didTerminate(_ index: Int) {
        let observation = withLock { observations[index] }
        observation?.terminated?.fulfill()
    }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private final class ParticipantFixtureProfile: ProfileStorageProtocol, @unchecked Sendable {
    private let value: Profile
    private let lock = NSLock()
    private var lifecycleCalls = 0

    init(sharedSpacesLimit: Int?) {
        value = Profile(
            id: "profile-fixture", name: "מקור", icon: .object(.profile(.placeholder)),
            sharedSpacesLimit: sharedSpacesLimit
        )
    }
    var profile: Profile { value }
    var profilePublisher: AnyPublisher<Profile, Never> { Just(value).eraseToAnyPublisher() }
    var providerLifecycleCalls: Int { withLock { lifecycleCalls } }
    func startSubscription() async { withLock { lifecycleCalls += 1 } }
    func stopSubscription() async { withLock { lifecycleCalls += 1 } }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private final class ParticipantFixtureConfiguration: ServerConfigurationStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var current: NetworkServerConfig

    init(_ value: NetworkServerConfig) { current = value }
    var installedConfigurationsPublisher: AnyPublisher<Void, Never> {
        Empty<Void, Never>().eraseToAnyPublisher()
    }
    func addConfiguration(filePath: URL, setupAsCurrent: Bool) throws {}
    func addConfiguration(fileBase64Content: String, setupAsCurrent: Bool) throws {}
    func setupCurrentConfiguration(config: NetworkServerConfig) { withLock { current = config } }
    func configurations() -> [NetworkServerConfig] { [currentConfiguration()] }
    func currentConfiguration() -> NetworkServerConfig { withLock { current } }
    func currentConfigurationPath() throws -> URL? { nil }
    func installedConfigurations() -> [NetworkServerConfig] { configurations() }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private actor ParticipantFixtureGate {
    private var opened = false
    private var waiting: [CheckedContinuation<Void, Never>] = []

    func wait() async {
        guard !opened else { return }
        await withCheckedContinuation { waiting.append($0) }
    }

    func release() {
        opened = true
        let values = waiting
        waiting.removeAll()
        for continuation in values { continuation.resume() }
    }
}

private final class ParticipantFixtureRecorder: @unchecked Sendable {
    private let lock = NSLock()
    private var recorded: [[ParticipantSpaceViewData]] = []

    var values: [[ParticipantSpaceViewData]] {
        lock.lock()
        defer { lock.unlock() }
        return recorded
    }

    func append(_ value: [ParticipantSpaceViewData]) {
        lock.lock()
        recorded.append(value)
        lock.unlock()
    }
}
