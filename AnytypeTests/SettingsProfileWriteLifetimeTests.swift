import Foundation
import Combine
import XCTest
import Services
import AnytypeCore
import ProtobufMessages
import AsyncTools
@testable import Anytype

/// Exercises the original Settings view model and real AccountManager lifetime.
/// Only the original storage/service boundaries are finite, isolated probes.
@MainActor
final class SettingsProfileWriteLifetimeTests: XCTestCase {
    func testCurrentProfileWritesOriginalTargetAndUnicodeTextOnce() async throws {
        let fixture = try SettingsProfileFixture()
        await fixture.load()
        XCTAssertEqual(fixture.model.profileName, "Original name")
        try await fixture.wait(fixture.edit("שִׁירָה 👩🏽‍💻"))
        let requests = await fixture.service.requests
        XCTAssertEqual(requests, [.init(objectID: "profile-a", names: ["שִׁירָה 👩🏽‍💻"])])
    }

    func testRapidEditsKeepOriginalDebounceAndOnlyLatestText() async throws {
        let fixture = try SettingsProfileFixture()
        await fixture.load()
        let first = fixture.edit("older")
        let second = fixture.edit("latest")
        try await fixture.wait(first)
        try await fixture.wait(second)
        let requests = await fixture.service.requests
        XCTAssertEqual(requests, [.init(objectID: "profile-a", names: ["latest"])])
    }

    func testAccountReplacementDuringDebounceCannotWriteAnotherProfile() async throws {
        let fixture = try SettingsProfileFixture()
        await fixture.load()
        let pending = fixture.edit("old account draft")
        fixture.account.account = try SettingsProfileFixture.accountData(
            id: "account-b", profileID: "profile-b", spaceID: "tech-b")
        try await fixture.wait(pending)
        let requests = await fixture.service.requests
        XCTAssertTrue(requests.isEmpty)
    }

    func testAccountAwayAndBackCannotRevivePendingEdit() async throws {
        let fixture = try SettingsProfileFixture()
        await fixture.load()
        let original = fixture.account.account
        let pending = fixture.edit("retired session")
        fixture.account.account = .empty
        fixture.account.account = original
        try await fixture.wait(pending)
        let requests = await fixture.service.requests
        XCTAssertTrue(requests.isEmpty)
    }

    func testRetainedSettingsCannotAdoptReplacementAccountBeforeEdit() async throws {
        let fixture = try SettingsProfileFixture()
        await fixture.load()
        fixture.account.account = try SettingsProfileFixture.accountData(
            id: "account-b", profileID: "profile-b", spaceID: "tech-b")
        try await fixture.wait(fixture.edit("retained old settings"))
        let requests = await fixture.service.requests
        XCTAssertTrue(requests.isEmpty)
    }

    func testSameAccountWithDifferentRawProfileIdentityCannotAdoptPendingEdit() async throws {
        let composed = "profil\u{00e9}"
        let decomposed = "profile\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let fixture = try SettingsProfileFixture(profileID: composed)
        await fixture.load()
        let pending = fixture.edit("raw identity changed")
        fixture.account.account = try SettingsProfileFixture.accountData(
            id: "account-a", profileID: decomposed, spaceID: "tech-a")
        try await fixture.wait(pending)
        let requests = await fixture.service.requests
        XCTAssertTrue(requests.isEmpty)
    }

    func testEmptyInitialProfileDoesNotPreventRealProfileFromLoading() async throws {
        let fixture = try SettingsProfileFixture(emptyProfileFirst: true)
        await fixture.load()
        XCTAssertEqual(fixture.model.profileName, "Original name")
        try await fixture.wait(fixture.edit("loaded name"))
        let requests = await fixture.service.requests
        XCTAssertEqual(requests, [.init(objectID: "profile-a", names: ["loaded name"])])
    }

    func testForeignProfileEmissionDoesNotAuthorizeOriginalAccountWrite() async throws {
        let fixture = try SettingsProfileFixture(emittedProfileID: "another-profile")
        await fixture.load()
        XCTAssertEqual(fixture.model.profileName, "")
        try await fixture.wait(fixture.edit("foreign profile content"))
        let requests = await fixture.service.requests
        XCTAssertTrue(requests.isEmpty)
    }
}

private enum SettingsProfileFixtureError: Error { case timeout, unexpectedService }
private enum SettingsProfileTaskScope {
    @TaskLocal static var lifetime: SettingsProfileTaskLifetime?
}
private final class SettingsProfileTaskLifetime: Sendable {
    private let completion: SettingsProfileCompletion
    init(_ completion: SettingsProfileCompletion) { self.completion = completion }
    deinit { completion.finish() }
}
private final class SettingsProfileCompletion: @unchecked Sendable {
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
private final class SettingsProfileFixture {
    let account: AccountManager
    let service: SettingsProfileActions
    let output: SettingsProfileOutput
    let model: SettingsViewModel

    init(profileID: String = "profile-a", emptyProfileFirst: Bool = false,
         emittedProfileID: String? = nil) throws {
        let account = AccountManager()
        let service = SettingsProfileActions()
        let output = SettingsProfileOutput()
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
        let storage = SettingsProfileStorage(profiles)
        let membership = SettingsProfileMembership()
        let notifications = SettingsProfileNotifications()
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

    func edit(_ value: String) -> SettingsProfileCompletion {
        model.profileName = value
        let completion = SettingsProfileCompletion()
        SettingsProfileTaskScope.$lifetime.withValue(SettingsProfileTaskLifetime(completion)) {
            model.onProfileNameChange()
        }
        return completion
    }

    func wait(_ completion: SettingsProfileCompletion) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !completion.isFinished {
            guard clock.now < deadline else { throw SettingsProfileFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(10))
        }
    }
}

private final class SettingsProfileStorage: ProfileStorageProtocol, @unchecked Sendable {
    private let values: [Profile]
    init(_ values: [Profile]) { self.values = values }
    var profile: Profile { values.last! }
    var profilePublisher: AnyPublisher<Profile, Never> { values.publisher.eraseToAnyPublisher() }
    func startSubscription() async { }
    func stopSubscription() async { }
}
@MainActor
private final class SettingsProfileMembership: MembershipStatusStorageProtocol {
    var currentStatus: MembershipStatus { .empty }
    var statusPublisher: AnyPublisher<MembershipStatus, Never> { Just(.empty).eraseToAnyPublisher() }
    func startSubscription() async { }
    func stopSubscriptionAndClean() async { }
}
private final class SettingsProfileNotifications: PushNotificationsSystemSettingsBroadcasterProtocol, Sendable {
    var statusStream: AnyAsyncSequence<PushNotificationsPermissionStatus> {
        AsyncStream<PushNotificationsPermissionStatus> { $0.finish() }.eraseToAnyAsyncSequence()
    }
}
@MainActor
private final class SettingsProfileOutput: SettingsModuleOutput {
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
private actor SettingsProfileActions: ObjectActionsServiceProtocol {
    struct Request: Equatable, Sendable {
        let objectID: String
        let names: [String]
    }
    private(set) var requests: [Request] = []
    func updateBundledDetails(contextID: String, details: [BundledDetails]) async throws {
        requests.append(.init(objectID: contextID, names: details.compactMap {
            guard case let .name(name) = $0 else { return nil }
            return name
        }))
    }
    func createObject(name: String, typeUniqueKey: ObjectTypeUniqueKey,
        shouldDeleteEmptyObject: Bool, shouldSelectType: Bool, shouldSelectTemplate: Bool,
        spaceId: String, origin: ObjectOrigin, templateId: String?,
        createdInContext: String, createdInContextRef: String,
        additionalDetails: [BundledDetails]) async throws -> ObjectDetails { throw SettingsProfileFixtureError.unexpectedService }
    func delete(objectIds: [String]) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setArchive(objectIds: [String], _ isArchived: Bool) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setPin(objectIds: [String], _ isPinned: Bool) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setLocked(_ isLocked: Bool, objectId: String) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func updateLayout(contextID: String, value: Int) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func duplicate(objectId: String) async throws -> String { throw SettingsProfileFixtureError.unexpectedService }
    func applyTemplate(objectId: String, templateId: String) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setInternalFlags(contextId: String, internalFlags: [Int]) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func addObjectsToCollection(contextId: String, objectIds: [String]) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setObjectType(objectId: String, typeUniqueKey: ObjectTypeUniqueKey) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setObjectSetType(objectId: String) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setObjectCollectionType(objectId: String) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func setSource(objectId: String, source: [String]) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func undo(objectId: String) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func redo(objectId: String) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func move(dashboadId: String, blockId: String, dropPositionblockId: String,
              position: Anytype_Model_Block.Position) async throws { throw SettingsProfileFixtureError.unexpectedService }
    func createSet(name: String, iconEmoji: Emoji?, setOfObjectType: String,
                   spaceId: String) async throws -> ObjectDetails { throw SettingsProfileFixtureError.unexpectedService }
}
