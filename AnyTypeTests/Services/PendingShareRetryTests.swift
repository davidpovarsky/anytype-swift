import XCTest
import Foundation
import Combine
@testable import Services
import ProtobufMessages
#if canImport(OriginalPendingShareValidation)
@testable import OriginalPendingShareValidation
#else
@testable import Anytype
#endif

/// Original service/defaults/model unit boundaries. Workspace responses below
/// are controlled protocol results, not middleware or mounted UI acceptance.
@MainActor
final class PendingShareRetryTests: XCTestCase {
    func testParticipantCleanupDuringMakeShareableDoesNotReappear() async throws {
        try await withFixture(paused: [.makeShareable]) { f in
            f.seed(["member-a", "member-b"], shareable: true, invite: true)
            let task = f.retry()
            try await f.waitForEntry(.makeShareable)
            // The original participant subscription's actual storage write:
            // an already-active member is no longer pending.
            f.seed(["member-b"], shareable: true, invite: true)
            await f.workspace.open(.makeShareable)
            try await f.join(task)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.filter(\.isAdd).flatMap(\.identities), ["member-b"])
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testRemovedRecordDuringMakeShareableIsNotResurrected() async throws {
        try await withFixture(paused: [.makeShareable]) { f in
            f.seed(["member-a"], shareable: true, invite: true)
            let task = f.retry()
            try await f.waitForEntry(.makeShareable)
            f.storage.removePendingState(for: f.space)
            await f.workspace.open(.makeShareable)
            try await f.join(task)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.map(\.step), [.makeShareable])
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testParticipantCleanupDuringCurrentInvitePreservesReduction() async throws {
        try await withFixture(paused: [.currentInvite]) { f in
            f.seed(["member-a", "member-b"], shareable: false, invite: true)
            let task = f.retry()
            try await f.waitForEntry(.currentInvite)
            f.seed(["member-b"], shareable: false, invite: true)
            await f.workspace.open(.currentInvite)
            try await f.join(task)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.filter(\.isAdd).flatMap(\.identities), ["member-b"])
            XCTAssertFalse(calls.contains { $0.step == .generateInvite })
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testRemovedRecordBeforeNoActiveInviteDoesNotGenerateAnInvite() async throws {
        try await withFixture(paused: [.currentInvite], noActiveInvite: true) { f in
            f.seed(["member-a"], shareable: false, invite: true)
            let task = f.retry()
            try await f.waitForEntry(.currentInvite)
            f.storage.removePendingState(for: f.space)
            await f.workspace.open(.currentInvite)
            try await f.join(task)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.map(\.step), [.currentInvite])
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testParticipantCleanupDuringWriterResponseRetiresTheReaderBatch() async throws {
        try await withFixture(writerSlots: 1, paused: [.writers]) { f in
            f.seed(["writer-a", "reader-b"], shareable: false, invite: false)
            let task = f.retry()
            try await f.waitForEntry(.writers)
            f.seed(["writer-a"], shareable: false, invite: false)
            await f.workspace.open(.writers)
            try await f.join(task)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.filter(\.isAdd).map(\.identities), [["writer-a"]])
            XCTAssertEqual(calls.filter(\.isAdd).map(\.step), [.writers])
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testOlderCompletionKeepsAReplacementPendingIntent() async throws {
        try await withFixture(writerSlots: 1, paused: [.writers]) { f in
            f.seed(["writer-a", "reader-b"], shareable: false, invite: false)
            let task = f.retry()
            try await f.waitForEntry(.writers)
            // Defensive storage/API replacement, not a claimed current UI action.
            f.seed(["new-member"], shareable: false, invite: false)
            await f.workspace.open(.writers)
            try await f.join(task)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.filter(\.isAdd).map(\.identities), [["writer-a"]])
            XCTAssertEqual(f.storage.pendingState(for: f.space)?.identities.map(\.identity), ["new-member"])
        }
    }

    func testReaderFailureRetainsOnlyUnconfirmedMembersAfterWriterSuccess() async throws {
        try await withFixture(writerSlots: 1, failing: [.readers]) { f in
            f.seed(["writer-a", "reader-b", "reader-c"], shareable: false, invite: false)
            try await f.join(f.retry())
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.filter(\.isAdd).map(\.step), [.writers, .readers])
            XCTAssertEqual(calls.filter(\.isAdd).map(\.identities), [["writer-a"], ["reader-b", "reader-c"]])
            let pending = try XCTUnwrap(f.storage.pendingState(for: f.space))
            XCTAssertEqual(pending.identities.map(\.identity), ["reader-b", "reader-c"])
            XCTAssertFalse(pending.needsMakeShareable)
            XCTAssertFalse(pending.needsGenerateInvite)
        }
    }

    func testOrdinarySuccessKeepsOriginalInvitePolicyAndMemberOrder() async throws {
        try await withFixture(writerSlots: 1, noActiveInvite: true) { f in
            f.seed(["writer-a", "reader-b", "reader-c"], shareable: true, invite: true)
            try await f.join(f.retry())
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.map(\.step), [.makeShareable, .currentInvite, .generateInvite, .writers, .readers])
            XCTAssertEqual(calls.filter(\.isAdd).map(\.identities), [["writer-a"], ["reader-b", "reader-c"]])
            let generation = try XCTUnwrap(calls.first { $0.step == .generateInvite })
            XCTAssertEqual(generation.inviteType, .member)
            XCTAssertNil(generation.invitePermissions)
            XCTAssertEqual(generation.shareWithinSpace, false)
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testTransientInviteErrorRetainsExactPendingBytesAndDoesNotGenerate() async throws {
        try await withFixture(failing: [.currentInvite]) { f in
            f.seed(["member-a", "member-b"], shareable: false, invite: true)
            let before = try XCTUnwrap(f.defaults.data(forKey: "PendingShareStates"))
            try await f.join(f.retry())
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.map(\.step), [.currentInvite])
            XCTAssertEqual(f.defaults.data(forKey: "PendingShareStates"), before)
        }
    }

    func testConcurrentRetryOfTheSameSpaceDoesNotDuplicateTheOriginalStep() async throws {
        try await withFixture(paused: [.currentInvite]) { f in
            f.seed(["member-a"], shareable: false, invite: true)
            let first = f.retry()
            try await f.waitForEntry(.currentInvite)
            let second = f.retry()
            try await f.join(second)
            let pausedCalls = await f.workspace.recorded()
            XCTAssertEqual(pausedCalls.count, 1)
            await f.workspace.open(.currentInvite)
            try await f.join(first)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.map(\.step), [.currentInvite, .readers])
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testOneSpaceAwaitDoesNotBlockAnotherSpace() async throws {
        try await withFixture(paused: [.makeShareable]) { f in
            f.seed(["first"], shareable: true, invite: true)
            f.seed(["second"], shareable: false, invite: false, space: f.otherSpace)
            let first = f.retry()
            try await f.waitForEntry(.makeShareable)
            try await f.join(f.retry(space: f.otherSpace))
            XCTAssertNil(f.storage.pendingState(for: f.otherSpace))
            XCTAssertNotNil(f.storage.pendingState(for: f.space))
            await f.workspace.open(.makeShareable)
            try await f.join(first)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.filter { $0.space == f.otherSpace && $0.isAdd }.flatMap(\.identities), ["second"])
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testRemovedRecordDuringInviteGenerationDoesNotDispatchMembers() async throws {
        try await withFixture(paused: [.generateInvite], noActiveInvite: true) { f in
            f.seed(["member-a"], shareable: false, invite: true)
            let task = f.retry()
            try await f.waitForEntry(.generateInvite)
            f.storage.removePendingState(for: f.space)
            await f.workspace.open(.generateInvite)
            try await f.join(task)
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.map(\.step), [.currentInvite, .generateInvite])
            XCTAssertNil(f.storage.pendingState(for: f.space))
        }
    }

    func testWriterFailureDoesNotRemoveAnyUnconfirmedIdentity() async throws {
        try await withFixture(writerSlots: 1, failing: [.writers]) { f in
            f.seed(["writer-a", "reader-b"], shareable: false, invite: false)
            let before = try XCTUnwrap(f.defaults.data(forKey: "PendingShareStates"))
            try await f.join(f.retry())
            let calls = await f.workspace.recorded()
            XCTAssertEqual(calls.map(\.step), [.writers])
            XCTAssertEqual(f.defaults.data(forKey: "PendingShareStates"), before)
        }
    }

    func testOriginalCodableSchemaAndFreshDefaultsInstanceArePreserved() async throws {
        try await withFixture { f in
            f.seed(["א", "ב"], shareable: true, invite: false)
            let bytes = try XCTUnwrap(f.defaults.data(forKey: "PendingShareStates"))
            let decoded = try JSONDecoder().decode([PendingShareState].self, from: bytes)
            XCTAssertEqual(decoded.count, 1)
            XCTAssertEqual(decoded[0].identities.map(\.identity), ["א", "ב"])
            let json = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes) as? [[String: Any]])
            XCTAssertEqual(Set(json[0].keys), ["spaceId", "identities", "needsMakeShareable", "needsGenerateInvite"])
            let freshDefaults = try XCTUnwrap(UserDefaults(suiteName: f.suiteName))
            let reopened = PendingShareStorage(defaults: freshDefaults)
            XCTAssertEqual(reopened.pendingState(for: f.space), decoded[0])
            // Fresh wrapper read, not a separate process/crash durability claim.
        }
    }

    private func withFixture(
        writerSlots: Int = 0,
        paused: Set<PendingShareFixtureStep> = [],
        failing: Set<PendingShareFixtureStep> = [],
        noActiveInvite: Bool = false,
        body: @MainActor (PendingShareFixture) async throws -> Void
    ) async throws {
        let fixture = try PendingShareFixture(
            writerSlots: writerSlots, paused: paused,
            failing: failing, noActiveInvite: noActiveInvite
        )
        let failures = testRun?.failureCount ?? 0
        var bodyError: Error?
        do { try await body(fixture) } catch { bodyError = error }
        let drained = await fixture.close()
        XCTAssertTrue(drained, "Every actual service Task and protocol call must finish before fixture cleanup")
        if drained && bodyError == nil && (testRun?.failureCount ?? 0) == failures {
            try fixture.removeOwnedDefaults()
        } else {
            PendingShareFixture.retained.append(fixture)
            print("RETAINED_PENDING_SHARE_FIXTURE \(fixture.suiteName)")
        }
        if let bodyError { throw bodyError }
    }
}

private enum PendingShareFixtureError: Error {
    case timeout
    case expectedRPCFailure
    case unexpectedRPC(String)
    case ownerMismatch
}

private enum PendingShareFixtureStep: String, Hashable, Sendable {
    case makeShareable, currentInvite, generateInvite, writers, readers
}

private struct PendingShareFixtureCall: Sendable {
    let step: PendingShareFixtureStep
    let space: String
    var identities: [String] = []
    var inviteType: InviteType?
    var invitePermissions: InvitePermissions?
    var shareWithinSpace: Bool?
    var isAdd: Bool { step == .writers || step == .readers }
}

@MainActor
private final class PendingShareFixture {
    static var retained: [PendingShareFixture] = []
    let suiteName: String
    let space: String
    let otherSpace: String
    let defaults: UserDefaults
    let storage: PendingShareStorage
    let workspace: PendingShareWorkspaceFixture
    let service: PendingShareService
    private let entries: [PendingShareFixtureStep: XCTestExpectation]
    private var tasks: [Task<Void, Never>] = []
    private var observers: [Task<Void, Never>] = []

    init(writerSlots: Int, paused: Set<PendingShareFixtureStep>, failing: Set<PendingShareFixtureStep>, noActiveInvite: Bool) throws {
        let suite = "Pinkha.PendingShare.Native.\(UUID().uuidString)"
        let firstSpace = "pending-space-\(UUID().uuidString)"
        let secondSpace = "other-space-\(UUID().uuidString)"
        let actualDefaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        actualDefaults.set(suite, forKey: "PinkhaPendingShareFixtureOwner")
        let actualStorage = PendingShareStorage(defaults: actualDefaults)
        let expectedEntries = Dictionary(uniqueKeysWithValues: paused.map { ($0, XCTestExpectation(description: "original \($0.rawValue) entered")) })
        let actualWorkspace = PendingShareWorkspaceFixture(entries: expectedEntries, failing: failing, noActiveInvite: noActiveInvite)
        self.suiteName = suite
        self.space = firstSpace
        self.otherSpace = secondSpace
        self.defaults = actualDefaults
        self.storage = actualStorage
        self.entries = expectedEntries
        self.workspace = actualWorkspace
        self.service = PendingShareService(
            storage: actualStorage,
            workspaceService: actualWorkspace,
            participantSpacesStorage: PendingShareParticipantFixture(spaces: [firstSpace, secondSpace], writerSlots: writerSlots)
        )
    }

    func seed(_ ids: [String], shareable: Bool, invite: Bool, space: String? = nil) {
        storage.savePendingState(PendingShareState(
            spaceId: space ?? self.space,
            identities: ids.map { PendingIdentity(identity: $0, name: "שם \($0)", globalName: "global-\($0)", icon: nil) },
            needsMakeShareable: shareable,
            needsGenerateInvite: invite
        ))
    }

    func retry(space: String? = nil) -> Task<Void, Never> {
        let target = space ?? self.space
        let task = Task { [service] in await service.retryIfNeeded(spaceId: target) }
        tasks.append(task)
        return task
    }

    func waitForEntry(_ step: PendingShareFixtureStep) async throws {
        let expected = try XCTUnwrap(entries[step])
        guard await XCTWaiter.fulfillment(of: [expected], timeout: 10) == .completed else {
            XCTFail("Original RPC entry did not arrive: \(step)")
            throw PendingShareFixtureError.timeout
        }
    }

    func join(_ task: Task<Void, Never>) async throws {
        let done = XCTestExpectation(description: "actual PendingShareService task value")
        observers.append(Task { await task.value; done.fulfill() })
        guard await XCTWaiter.fulfillment(of: [done], timeout: 10) == .completed else {
            XCTFail("Actual service Task.value did not return")
            throw PendingShareFixtureError.timeout
        }
    }

    func close() async -> Bool {
        // Open both already-registered and future protocol gates before waiting.
        await workspace.openAll()
        var drained = true
        for task in tasks {
            do { try await join(task) } catch { drained = false }
        }
        let outstanding = await workspace.inFlightCount()
        drained = drained && outstanding == 0
        if drained {
            tasks.removeAll()
            for observer in observers { await observer.value }
            observers.removeAll()
        }
        return drained
    }

    func removeOwnedDefaults() throws {
        guard suiteName.hasPrefix("Pinkha.PendingShare.Native."),
              defaults.string(forKey: "PinkhaPendingShareFixtureOwner") == suiteName else {
            throw PendingShareFixtureError.ownerMismatch
        }
        defaults.removePersistentDomain(forName: suiteName)
    }
}

private final class PendingShareParticipantFixture: ParticipantSpacesStorageProtocol, @unchecked Sendable {
    let allParticipantSpaces: [ParticipantSpaceViewData]
    var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        Just(allParticipantSpaces).eraseToAnyPublisher()
    }
    var spaceSharingInfo: SpaceSharingInfo? { nil }

    init(spaces: [String], writerSlots: Int) {
        allParticipantSpaces = spaces.map { id in
            let view = SpaceView(
                id: "view-\(id)", name: "Original pending-space fixture", description: "",
                objectIconImage: .url(URL(string: "https://example.invalid/pending-icon")!),
                targetSpaceId: id, createdDate: nil, joinDate: nil,
                accountStatus: .ok, localStatus: .ok, spaceAccessType: .shared,
                readersLimit: 100, writersLimit: writerSlots + 1,
                chatId: "", spaceOrder: "", spaceType: .regular,
                pushNotificationEncryptionKey: "", pushNotificationMode: .all,
                forceAllIds: [], forceMuteIds: [], forceMentionIds: [],
                oneToOneIdentity: "", homepage: .empty
            )
            return ParticipantSpaceViewData(
                spaceView: view, participant: nil,
                permissions: SpacePermissions(spaceView: view, participant: nil, isLocalMode: false)
            )
        }
    }
    func startSubscription() async {}
    func stopSubscription() async {}
}

private actor PendingShareWorkspaceFixture: WorkspaceServiceProtocol {
    private let entries: [PendingShareFixtureStep: XCTestExpectation]
    private let failing: Set<PendingShareFixtureStep>
    private let noActiveInvite: Bool
    private var calls: [PendingShareFixtureCall] = []
    private var opened: Set<PendingShareFixtureStep> = []
    private var allOpened = false
    private var waiters: [PendingShareFixtureStep: [CheckedContinuation<Void, Never>]] = [:]
    private var inFlight = 0
    private var announced: Set<PendingShareFixtureStep> = []

    init(entries: [PendingShareFixtureStep: XCTestExpectation], failing: Set<PendingShareFixtureStep>, noActiveInvite: Bool) {
        self.entries = entries
        self.failing = failing
        self.noActiveInvite = noActiveInvite
    }

    func recorded() -> [PendingShareFixtureCall] { calls }
    func inFlightCount() -> Int { inFlight }
    func open(_ step: PendingShareFixtureStep) {
        opened.insert(step)
        let pending = waiters.removeValue(forKey: step) ?? []
        for waiter in pending { waiter.resume() }
    }
    func openAll() {
        allOpened = true
        let pending = waiters.values.flatMap { $0 }
        waiters.removeAll()
        for waiter in pending { waiter.resume() }
    }
    private func visit(_ call: PendingShareFixtureCall) async throws {
        calls.append(call)
        inFlight += 1
        defer { inFlight -= 1 }
        if let entry = entries[call.step], !announced.contains(call.step) {
            announced.insert(call.step)
            entry.fulfill()
        }
        if entries[call.step] != nil && !allOpened && !opened.contains(call.step) {
            await withCheckedContinuation { waiters[call.step, default: []].append($0) }
        }
        if failing.contains(call.step) { throw PendingShareFixtureError.expectedRPCFailure }
    }
    func makeSharable(spaceId: String) async throws {
        try await visit(.init(step: .makeShareable, space: spaceId))
    }
    func getCurrentInvite(spaceId: String) async throws -> SpaceInvite {
        try await visit(.init(step: .currentInvite, space: spaceId))
        if noActiveInvite {
            var error = Anytype_Rpc.Space.InviteGetCurrent.Response.Error()
            error.code = .noActiveInvite
            throw error
        }
        return SpaceInvite(cid: "original-protocol-fixture", fileKey: "fixture-key", inviteType: .member, permissions: nil, heldByOwner: true)
    }
    func generateInvite(spaceId: String, inviteType: InviteType?, permissions: InvitePermissions?, shareWithinSpace: Bool) async throws -> SpaceInvite {
        try await visit(.init(step: .generateInvite, space: spaceId, inviteType: inviteType, invitePermissions: permissions, shareWithinSpace: shareWithinSpace))
        return SpaceInvite(cid: "original-generated-fixture", fileKey: "fixture-key", inviteType: inviteType, permissions: permissions, heldByOwner: !shareWithinSpace)
    }
    func participantsAdd(spaceId: String, identities: [String], permissions: ParticipantPermissions) async throws {
        guard permissions == .writer || permissions == .reader else {
            throw PendingShareFixtureError.unexpectedRPC("non-original member permissions")
        }
        try await visit(.init(step: permissions == .writer ? .writers : .readers, space: spaceId, identities: identities))
    }

    // Exact unused original protocol requirements. Any unexpected entry fails;
    // this fixture never substitutes a producer, network callback or RPC ACK.
    func installObjects(spaceId: String, objectIds: [String]) async throws -> [String] { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func installObject(spaceId: String, objectId: String) async throws -> ObjectDetails { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func createSpace(name: String, iconOption: Int, accessType: SpaceAccessType, useCase: UseCase, withChat: Bool, spaceType: SpaceType) async throws -> WorkspaceCreateResponse { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func createOneToOneSpace(oneToOneIdentity: String, metadataKey: String) async throws -> String { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func workspaceOpen(spaceId: String, withChat: Bool) async throws -> AccountInfo { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func workspaceSetDetails(spaceId: String, details: [WorkspaceSetDetails]) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func workspaceExport(spaceId: String, path: String) async throws -> String { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func deleteSpace(spaceId: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func inviteView(cid: String, key: String) async throws -> SpaceInviteView { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func join(spaceId: String, cid: String, key: String, networkId: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func joinCancel(spaceId: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func changeInvite(spaceId: String, permissions: InvitePermissions) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func revokeInvite(spaceId: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func stopSharing(spaceId: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func requestApprove(spaceId: String, identity: String, permissions: ParticipantPermissions) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func requestDecline(spaceId: String, identity: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func participantPermissionsChange(spaceId: String, identity: String, permissions: ParticipantPermissions) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func participantRemove(spaceId: String, identity: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func leaveApprove(spaceId: String, identity: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func pushNotificationSetSpaceMode(spaceId: String, mode: SpacePushNotificationsMode) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func pushNotificationResetIds(spaceId: String, chatIds: [String]) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func pushNotificationSetChatMode(spaceId: String, chatIds: [String], mode: SpacePushNotificationsMode) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
    func setHomepage(spaceId: String, homepage: String) async throws { throw PendingShareFixtureError.unexpectedRPC(#function) }
}
