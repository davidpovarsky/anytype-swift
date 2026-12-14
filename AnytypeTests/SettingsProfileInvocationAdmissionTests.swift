import Foundation
import Combine
import XCTest
import Services
import AnytypeCore
@testable import ProtobufMessages
import AsyncTools
@testable import Anytype

/// Exercises the original Settings model, AccountManager lifetime and Invocation
/// admission. The service pauses before invoke(); only the synchronous middleware
/// body is an isolated effect recorder. No Heart/native transport is dispatched.
@MainActor
final class SettingsProfileInvocationAdmissionTests: XCTestCase {
    func testCurrentAccountAdmitsOriginalInvocationAfterServiceSuspension() async throws {
        let fixture = try SettingsInvocationFixture()
        try await fixture.run {
            await fixture.load()
            let name = "שִׁירָה 👩🏽‍💻"
            let completion = fixture.edit(name)
            try await fixture.waitForServiceEntry()
            XCTAssertTrue(fixture.service.effects.requests.isEmpty)
            fixture.model.profileName = "Later visible text"
            await fixture.service.release()
            try await fixture.wait(completion)
            let requests = fixture.service.effects.requests
            XCTAssertEqual(requests, [.init(objectID: "profile-a", names: [name])])
            let recorded = try XCTUnwrap(requests.first)
            XCTAssertEqual(recorded.names.map { Array($0.utf8) }, [Array(name.utf8)])
            let outcomes = await fixture.service.outcomes
            XCTAssertEqual(outcomes, [.completed])
        }
    }

    func testReplacementAfterServiceEntryRejectsBeforeOriginalInvocationEffect() async throws {
        let fixture = try SettingsInvocationFixture()
        try await fixture.run {
            await fixture.load()
            let completion = fixture.edit("Draft from account A")
            try await fixture.waitForServiceEntry()
            fixture.account.account = try SettingsInvocationFixture.accountData(
                id: "account-b", profileID: "profile-b", spaceID: "tech-b")
            await fixture.service.release()
            try await fixture.wait(completion)
            let entries = await fixture.service.entries
            XCTAssertEqual(entries, [.init(objectID: "profile-a", names: ["Draft from account A"])])
            XCTAssertTrue(fixture.service.effects.requests.isEmpty)
            let outcomes = await fixture.service.outcomes
            XCTAssertEqual(outcomes, [.retired])
        }
    }

    func testAwayAndBackAfterServiceEntryCannotReviveOriginalInvocation() async throws {
        let fixture = try SettingsInvocationFixture()
        try await fixture.run {
            await fixture.load()
            let original = fixture.account.account
            let completion = fixture.edit("Retired account generation")
            try await fixture.waitForServiceEntry()
            fixture.account.account = .empty
            fixture.account.account = original
            await fixture.service.release()
            try await fixture.wait(completion)
            let entries = await fixture.service.entries
            XCTAssertEqual(entries, [.init(objectID: "profile-a", names: ["Retired account generation"])])
            XCTAssertTrue(fixture.service.effects.requests.isEmpty)
            let outcomes = await fixture.service.outcomes
            XCTAssertEqual(outcomes, [.retired])
        }
    }
}

private enum SettingsInvocationFixtureError: Error { case timeout, unexpectedService }
private enum SettingsInvocationTaskScope {
    @TaskLocal static var lifetime: SettingsInvocationTaskLifetime?
}
private final class SettingsInvocationTaskLifetime: Sendable {
    private let completion: SettingsInvocationCompletion
    init(_ completion: SettingsInvocationCompletion) { self.completion = completion }
    deinit { completion.finish() }
}
private final class SettingsInvocationCompletion: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    var isFinished: Bool {
        lock.lock(); defer { lock.unlock() }
        return finished
    }
    func finish() {
        lock.lock(); defer { lock.unlock() }
        finished = true
    }
}

@MainActor
private final class SettingsInvocationFixture {
    let account: AccountManager
    let service: SettingsInvocationActions
    let output: SettingsInvocationOutput
    let model: SettingsViewModel

    init(profileID: String = "profile-a", emptyProfileFirst: Bool = false,
         emittedProfileID: String? = nil) throws {
        let account = AccountManager()
        let service = SettingsInvocationActions()
        let output = SettingsInvocationOutput()
        self.account = account
        self.service = service
        self.output = output
        account.account = try Self.accountData(id: "account-a", profileID: profileID, spaceID: "tech-a")
        var profiles: [Profile] = []
        if emptyProfileFirst {
            profiles.append(Profile(id: "", name: "", icon: .object(.profile(.placeholder)),
                                    sharedSpacesLimit: nil))
        }
        profiles.append(Profile(id: emittedProfileID ?? profileID, name: "Original name",
                                icon: .object(.profile(.placeholder)), sharedSpacesLimit: nil))
        let storage = SettingsInvocationStorage(profiles)
        let membership = SettingsInvocationMembership()
        let notifications = SettingsInvocationNotifications()
        // Factory 2.3.1 resolves these injected values eagerly. Restore the
        // complete original container before the first suspension.
        Container.shared.manager.push()
        defer { Container.shared.manager.pop() }
        Container.shared.accountManager.register { account }
        Container.shared.objectActionsService.register { service }
        Container.shared.profileStorage.register { storage }
        Container.shared.membershipStatusStorage.register { membership }
        Container.shared.pushNotificationsSystemSettingsBroadcaster.register { notifications }
        model = SettingsViewModel(output: output)
    }

    static func accountData(id: String, profileID: String, spaceID: String) throws -> AccountData {
        var value = Anytype_Model_Account()
        value.id = id
        value.status.statusType = .active
        value.info.profileObjectID = profileID
        value.info.techSpaceID = spaceID
        value.info.networkID = "settings-profile-test-network"
        return try value.asModel()
    }

    func load() async { await model.startSubscriptions() }

    private var pending: [SettingsInvocationCompletion] = []

    func run(_ body: @MainActor () async throws -> Void) async throws {
        do {
            try await body()
        } catch {
            await service.release()
            for completion in pending { try? await wait(completion) }
            throw error
        }
        await service.release()
        for completion in pending { try await wait(completion) }
    }

    func waitForServiceEntry() async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !(await service.hasEntered) {
            guard clock.now < deadline else { throw SettingsInvocationFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(10))
        }
    }

    func edit(_ value: String) -> SettingsInvocationCompletion {
        model.profileName = value
        let completion = SettingsInvocationCompletion()
        pending.append(completion)
        SettingsInvocationTaskScope.$lifetime.withValue(SettingsInvocationTaskLifetime(completion)) {
            model.onProfileNameChange()
        }
        return completion
    }

    func wait(_ completion: SettingsInvocationCompletion) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !completion.isFinished {
            guard clock.now < deadline else { throw SettingsInvocationFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(10))
        }
    }
}

private final class SettingsInvocationStorage: ProfileStorageProtocol, @unchecked Sendable {
    private let values: [Profile]
    init(_ values: [Profile]) { self.values = values }
    var profile: Profile { values.last! }
    var profilePublisher: AnyPublisher<Profile, Never> { values.publisher.eraseToAnyPublisher() }
    func startSubscription() async { }
    func stopSubscription() async { }
}
@MainActor
private final class SettingsInvocationMembership: MembershipStatusStorageProtocol {
    var currentStatus: MembershipStatus { .empty }
    var statusPublisher: AnyPublisher<MembershipStatus, Never> { Just(.empty).eraseToAnyPublisher() }
    func startSubscription() async { }
    func stopSubscriptionAndClean() async { }
}
private final class SettingsInvocationNotifications: PushNotificationsSystemSettingsBroadcasterProtocol, Sendable {
    var statusStream: AnyAsyncSequence<PushNotificationsPermissionStatus> {
        AsyncStream<PushNotificationsPermissionStatus> { $0.finish() }.eraseToAnyAsyncSequence()
    }
}
@MainActor
private final class SettingsInvocationOutput: SettingsModuleOutput {
    func onDebugMenuSelected() { }
    func onAppearanceSelected() { }
    func onNotificationsSelected() { }
    func onFileStorageSelected() { }
    func onMySitesSelected() { }
    func onExperimentalSelected() { }
    func onAboutSelected() { }
    func onAccountDataSelected() { }
    func onChangeIconSelected(objectId: String, spaceId: String) { }
    func onSpacesSelected() { }
    func onMembershipSelected() { }
    func onAnyIdBadgeTapped() { }
    func onProfileQRCodeSelected() { }
    func onLogoutSelected() { }
    func onDeleteAccountSelected() { }
}
private actor SettingsInvocationActions: ObjectActionsServiceProtocol {
    struct Request: Equatable, Sendable {
        let objectID: String
        let names: [String]
    }
    enum Outcome: Equatable, Sendable { case completed, retired, otherFailure }
    nonisolated let effects = SettingsInvocationEffects()
    private let gate = SettingsInvocationGate()
    private(set) var entries: [Request] = []
    private(set) var outcomes: [Outcome] = []

    var hasEntered: Bool { !entries.isEmpty }
    func release() async { await gate.open() }

    func updateBundledDetails(contextID: String, details: [BundledDetails]) async throws {
        entries.append(.init(objectID: contextID, names: details.compactMap {
            guard case let .name(name) = $0 else { return nil }
            return name
        }))
        await gate.hold()
        // Preserve the name request bytes and original Invocation machinery.
        // The testable initializer replaces only Lib.ServiceObjectSetDetails.
        var request = Anytype_Rpc.Object.SetDetails.Request()
        request.contextID = contextID
        // Settings sends the public .name case. Match that original request
        // representation without accessing Services-internal key/value helpers.
        request.details = try details.map { detail in
            guard case let .name(name) = detail else {
                throw SettingsInvocationFixtureError.unexpectedService
            }
            var value = Anytype_Model_Detail()
            value.key = "name"
            value.value.stringValue = name
            return value
        }
        let effects = effects
        let invocation = Invocation(messageName: "ObjectSetDetails", request: request) {
            request -> Anytype_Rpc.Object.SetDetails.Response in
            effects.record(request)
            return .init()
        }
        do {
            try await invocation.invoke()
            outcomes.append(.completed)
        } catch {
            if let original = error as? EditorDocumentWriteError,
               original == .rejected(.retired) {
                outcomes.append(.retired)
            } else {
                outcomes.append(.otherFailure)
            }
            throw error
        }
    }
    func createObject(name: String, typeUniqueKey: ObjectTypeUniqueKey,
        shouldDeleteEmptyObject: Bool, shouldSelectType: Bool, shouldSelectTemplate: Bool,
        spaceId: String, origin: ObjectOrigin, templateId: String?,
        createdInContext: String, createdInContextRef: String,
        additionalDetails: [BundledDetails]) async throws -> ObjectDetails { throw SettingsInvocationFixtureError.unexpectedService }
    func delete(objectIds: [String]) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setArchive(objectIds: [String], _ isArchived: Bool) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setPin(objectIds: [String], _ isPinned: Bool) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setLocked(_ isLocked: Bool, objectId: String) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func updateLayout(contextID: String, value: Int) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func duplicate(objectId: String) async throws -> String { throw SettingsInvocationFixtureError.unexpectedService }
    func applyTemplate(objectId: String, templateId: String) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setInternalFlags(contextId: String, internalFlags: [Int]) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func addObjectsToCollection(contextId: String, objectIds: [String]) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setObjectType(objectId: String, typeUniqueKey: ObjectTypeUniqueKey) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setObjectSetType(objectId: String) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setObjectCollectionType(objectId: String) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func setSource(objectId: String, source: [String]) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func undo(objectId: String) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func redo(objectId: String) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func move(dashboadId: String, blockId: String, dropPositionblockId: String,
              position: Anytype_Model_Block.Position) async throws { throw SettingsInvocationFixtureError.unexpectedService }
    func createSet(name: String, iconEmoji: Emoji?, setOfObjectType: String,
                   spaceId: String) async throws -> ObjectDetails { throw SettingsInvocationFixtureError.unexpectedService }
}

private actor SettingsInvocationGate {
    private var isOpen = false
    private var waiters: [CheckedContinuation<Void, Never>] = []
    func hold() async {
        guard !isOpen else { return }
        await withCheckedContinuation { waiters.append($0) }
    }
    func open() {
        isOpen = true
        let pending = waiters
        waiters.removeAll()
        for waiter in pending { waiter.resume() }
    }
}

/// Invocation executes its unchanged synchronous body on its original queue.
private final class SettingsInvocationEffects: @unchecked Sendable {
    private let lock = NSLock()
    private var stored: [SettingsInvocationActions.Request] = []
    var requests: [SettingsInvocationActions.Request] {
        lock.lock(); defer { lock.unlock() }
        return stored
    }
    func record(_ request: Anytype_Rpc.Object.SetDetails.Request) {
        let value = SettingsInvocationActions.Request(
            objectID: request.contextID,
            names: request.details.compactMap {
                $0.key == "name" ? $0.value.stringValue : nil
            })
        lock.lock(); defer { lock.unlock() }
        stored.append(value)
    }
}
