#if canImport(UIKit)
import Foundation
import HanlinAgentCore
import HanlinExternalBridge
import HanlinExternalBridgeUI
import HanlinHostContracts
import HanlinPlatformContracts
import XCTest
@testable import PinkhaHanlinCore
@testable import PinkhaHanlinUI

/// The actual Pinkha owner, original P3 scene/client and original native router.
/// No network, credential, mounted editor, OAuth principal or native consent is
/// qualified by these deterministic lifetime controls. Native app runs remain separate.
@MainActor
final class PinkhaHanlinExternalOwnershipTests: XCTestCase {
    func testChangingEditorWithinSameSourceOwnerDrainsPreviousScene() async throws {
        try await assertSourceReplacementDrains(replacingEditor: true)
    }

    func testChangingAttachmentWithinSameEditorDrainsPreviousScene() async throws {
        try await assertSourceReplacementDrains(replacingEditor: false)
    }

    func testAttachmentReplacementCannotPublishAfterOriginalAccountClose() async throws {
        let accounts = PinkhaHanlinAccountOwner()
        let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Closing source window")
        let source = NSObject(), editor = NSObject()
        defer { withExtendedLifetime((source, editor)) { } }
        let window = UUID(), configuration = UUID()
        let first = PinkhaHanlinExternalSceneKey(accountID: "fixture-account", windowID: window,
            sourceOwner: ObjectIdentifier(source), configurationGeneration: configuration,
            sourceEditor: ObjectIdentifier(editor), sourceAttachment: UUID())
        let next = PinkhaHanlinExternalSceneKey(accountID: "fixture-account", windowID: window,
            sourceOwner: ObjectIdentifier(source), configurationGeneration: configuration,
            sourceEditor: ObjectIdentifier(editor), sourceAttachment: UUID())
        XCTAssertNotEqual(first, next)
        let revoked = ExternalOwnershipGate(), drain = ExternalOwnershipGate()
        let observed = ExternalOwnershipObservedLifetime(owner: owner, revoked: revoked)
        try accounts.registerExternalLifetime(observed, account: "fixture-account")
        let state = ExternalOwnershipState()
        state.drainGate = drain
        try await owner.mount(first, makeInstallation: { try externalOwnershipInstallation(state) }).value
        await owner.recordVisibility(true).value
        await rejectExternalOwnershipConnection(owner.scene)
        var successorFactories = 0
        let replacement = owner.mount(next, makeInstallation: {
            successorFactories += 1
            throw HanlinExternalBridgeError.denied
        })
        await drain.waitUntilEntered()
        let closing = Task { try await accounts.closeAccount("fixture-account", removeData: false) }
        await revoked.waitUntilEntered()
        XCTAssertFalse(accounts.isAvailable(account: "fixture-account"))
        XCTAssertNil(owner.currentScene(matching: next))
        XCTAssertNil(owner.scene.settingsActions.connect)
        XCTAssertEqual(successorFactories, 0)
        await drain.release()
        try await closing.value
        switch await replacement.result {
        case .success: XCTFail("Attachment replacement published after account close")
        case .failure: break
        }
        await owner.recordVisibility(true).value
        XCTAssertFalse(accounts.isAvailable(account: "fixture-account"))
        XCTAssertNil(owner.currentScene(matching: next))
        XCTAssertNil(owner.scene.settingsActions.connect)
        XCTAssertEqual(successorFactories, 0)
        XCTAssertEqual(state.drains, 1)
        XCTAssertThrowsError(try accounts.registerExternalLifetime(owner, account: "fixture-account"))
    }

    func testForegroundAndRemountRestoreSameOriginalSceneWithoutReplayingFactory() async throws {
        let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Foreground window")
        let key = externalOwnershipKey()
        var factories = 0
        try await owner.mount(key, makeInstallation: {
            factories += 1
            throw HanlinExternalBridgeError.denied
        }).value
        let original = owner.scene
        await owner.recordVisibility(true).value
        XCTAssertEqual(factories, 0)
        do { try await XCTUnwrap(original.settingsActions.connect)(); XCTFail("Fixture cannot connect") }
        catch { XCTAssertEqual(error as? HanlinExternalBridgeError, .denied) }
        XCTAssertEqual(factories, 1)

        await owner.recordVisibility(false).value
        do { try await XCTUnwrap(original.settingsActions.connect)(); XCTFail("Background window admitted Connect") }
        catch { XCTAssertEqual(error as? HanlinExternalBridgeError, .offline) }
        await owner.recordVisibility(true).value
        XCTAssertTrue(owner.currentScene(matching: key) === original)
        XCTAssertEqual(factories, 1) // Foreground alone does not invoke a factory.
        do { try await XCTUnwrap(original.settingsActions.connect)(); XCTFail("Fixture cannot connect") }
        catch { XCTAssertEqual(error as? HanlinExternalBridgeError, .denied) }
        XCTAssertEqual(factories, 2)

        owner.suspend() // Temporary original surface disappearance.
        await owner.recordVisibility(true).value // Its actual onAppear phase witness.
        XCTAssertTrue(owner.currentScene(matching: key) === original)
        XCTAssertEqual(factories, 2)
        do { try await XCTUnwrap(original.settingsActions.connect)(); XCTFail("Fixture cannot connect") }
        catch { XCTAssertEqual(error as? HanlinExternalBridgeError, .denied) }
        XCTAssertEqual(factories, 3)
        try await owner.dispose().value
    }

    func testHeldForegroundCannotResumeBackgroundReplacementOrDisposedWindow() async throws {
        let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Held window")
        let factory = ExternalOwnershipGate()
        let state = ExternalOwnershipState()
        var originalFactories = 0, successorFactories = 0
        try await owner.mount(externalOwnershipKey(), makeInstallation: {
            originalFactories += 1
            await factory.pause() // Returns after cancellation to exercise the original P3 join.
            return try externalOwnershipInstallation(state)
        }).value
        await owner.recordVisibility(true).value
        let connect = try XCTUnwrap(owner.scene.settingsActions.connect)
        let connecting = Task { try await connect() }
        await factory.waitUntilEntered()
        let background = owner.recordVisibility(false)
        let obsoleteForeground = owner.recordVisibility(true)
        let inactive = owner.recordVisibility(false)
        let successorKey = externalOwnershipKey()
        let replacement = owner.mount(successorKey, makeInstallation: {
            successorFactories += 1
            throw HanlinExternalBridgeError.denied
        })
        XCTAssertNil(owner.currentScene(matching: successorKey))
        XCTAssertEqual(successorFactories, 0)
        await factory.release()
        _ = await connecting.result
        await background.value
        await obsoleteForeground.value
        await inactive.value
        try await replacement.value
        XCTAssertEqual(originalFactories, 1)
        XCTAssertEqual(state.drains, 1)
        XCTAssertEqual(successorFactories, 0)
        do { try await XCTUnwrap(owner.scene.settingsActions.connect)(); XCTFail("Old foreground resumed replacement") }
        catch { XCTAssertEqual(error as? HanlinExternalBridgeError, .offline) }

        let queuedForeground = owner.recordVisibility(true)
        let disposal = owner.dispose()
        await queuedForeground.value
        try await disposal.value
        XCTAssertNil(owner.scene.settingsActions.connect)
        XCTAssertEqual(successorFactories, 0)
    }

    func testConfigurationRemovalRevokesWindowsSynchronouslyWithoutSelfJoin() async throws {
        let accounts = PinkhaHanlinAccountOwner()
        let configuration = ExternalOwnershipConfigurationLifetime()
        let first = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "First window")
        let second = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Second window")
        let wrapped = ExternalOwnershipObservedLifetime(owner: first, revoked: ExternalOwnershipGate())
        try accounts.registerExternalLifetime(configuration, account: "fixture-account")
        try accounts.registerExternalLifetime(wrapped, account: "fixture-account")
        try accounts.registerExternalLifetime(second, account: "fixture-account")
        let stateA = ExternalOwnershipState(), stateB = ExternalOwnershipState()
        let drain = ExternalOwnershipGate()
        stateA.drainGate = drain
        try await first.mount(externalOwnershipKey(), makeInstallation: { try externalOwnershipInstallation(stateA) }).value
        try await second.mount(externalOwnershipKey(), makeInstallation: { try externalOwnershipInstallation(stateB) }).value
        await rejectExternalOwnershipConnection(first.scene)
        await rejectExternalOwnershipConnection(second.scene)
        var reentrant: Task<Void, any Error>?
        wrapped.onRevoke = {
            reentrant = accounts.retireExternalConfiguration(account: "fixture-account", excluding: configuration)
        }
        let retirement = accounts.retireExternalConfiguration(account: "fixture-account", excluding: configuration)
        // These assertions are BEFORE any suspension or SwiftUI observation.
        XCTAssertNil(first.scene.settingsActions.connect)
        XCTAssertNil(second.scene.settingsActions.connect)
        XCTAssertEqual(configuration.revocations, 0)
        XCTAssertEqual(configuration.drains, 0)
        XCTAssertNotNil(reentrant)
        var completed = false
        let completion = Task { try await retirement.value; completed = true }
        await drain.waitUntilEntered()
        XCTAssertFalse(completed)
        await drain.release()
        try await completion.value
        try await XCTUnwrap(reentrant).value
        XCTAssertEqual(stateA.drains, 1)
        XCTAssertEqual(stateB.drains, 1)
        XCTAssertEqual(configuration.drains, 0)
        XCTAssertTrue(accounts.isAvailable(account: "fixture-account"))
        XCTAssertTrue(accounts.ownsExternalLifetime(configuration))
        wrapped.onRevoke = nil
    }

    func testConfigurationFailureSurvivesRemovedWindowAndBlocksAccountReopen() async throws {
        let accounts = PinkhaHanlinAccountOwner()
        let configuration = ExternalOwnershipConfigurationLifetime()
        let window = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Failing window")
        try accounts.registerExternalLifetime(configuration, account: "fixture-account")
        try accounts.registerExternalLifetime(window, account: "fixture-account")
        let state = ExternalOwnershipState()
        state.failDrain = true
        try await window.mount(externalOwnershipKey(), makeInstallation: { try externalOwnershipInstallation(state) }).value
        await rejectExternalOwnershipConnection(window.scene)
        for _ in 0..<2 {
            switch await accounts.retireExternalConfiguration(account: "fixture-account", excluding: configuration).result {
            case .success: XCTFail("Configuration replacement hid the original failed native barrier")
            case .failure: break
            }
            accounts.unregisterExternalLifetime(window)
        }
        XCTAssertEqual(state.drains, 1)
        XCTAssertEqual(configuration.drains, 0)
        XCTAssertThrowsError(try accounts.accountDidOpen("fixture-account"))
        XCTAssertThrowsError(try accounts.registerExternalLifetime(
            PinkhaHanlinExternalSceneOwner(deviceDisplayName: "New window"), account: "fixture-account"))
    }

    func testAccountCloseJoinsFactoryReturnedAfterHomeRemoval() async throws {
        let accounts = PinkhaHanlinAccountOwner()
        let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Pinkha fixture")
        let revoked = ExternalOwnershipGate()
        let observed = ExternalOwnershipObservedLifetime(owner: owner, revoked: revoked)
        try accounts.registerExternalLifetime(observed, account: "fixture-account")
        let factory = ExternalOwnershipGate(), drain = ExternalOwnershipGate()
        let state = ExternalOwnershipState()
        state.drainGate = drain
        let installation = try externalOwnershipInstallation(state)
        try await owner.mount(externalOwnershipKey(), makeInstallation: {
            await factory.pause()
            return installation
        }).value
        await owner.scene.setAvailability(.visible)
        let action = try XCTUnwrap(owner.scene.settingsActions.connect)
        let connecting = Task { try await action() }
        await factory.waitUntilEntered()
        var closed = false
        let closing = Task {
            try await accounts.closeAccount("fixture-account", removeData: false)
            closed = true
        }
        await revoked.waitUntilEntered()
        // Account close revokes synchronously inside its task, then waits for
        // the late factory. No view disappearance can manufacture completion.
        await factory.release()
        await drain.waitUntilEntered()
        XCTAssertFalse(closed)
        XCTAssertFalse(accounts.isAvailable(account: "fixture-account"))
        await drain.release()
        try await closing.value
        _ = await connecting.result
        XCTAssertTrue(closed)
        XCTAssertEqual(state.drains, 1)
        XCTAssertNil(owner.scene.settingsActions.connect)
    }

    func testFailedWindowDrainBlocksAccountReopenAndNewConfiguration() async throws {
        let accounts = PinkhaHanlinAccountOwner()
        let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Pinkha fixture")
        try accounts.registerExternalLifetime(owner, account: "fixture-account")
        let state = ExternalOwnershipState()
        state.failDrain = true
        try await owner.mount(externalOwnershipKey(), makeInstallation: {
            try externalOwnershipInstallation(state)
        }).value
        await rejectExternalOwnershipConnection(owner.scene)
        switch await accounts.retireExternalLifetime(owner).result {
        case .success: XCTFail("Unsettled native drain was accepted")
        case .failure: break
        }
        XCTAssertThrowsError(try accounts.accountDidOpen("fixture-account"))
        accounts.unregisterExternalLifetime(owner)
        XCTAssertThrowsError(try accounts.registerExternalLifetime(
            PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Replacement window"), account: "fixture-account"))
        var factories = 0
        for _ in 0..<2 {
            let replacement = owner.mount(externalOwnershipKey(), makeInstallation: {
                factories += 1
                throw HanlinExternalBridgeError.denied
            })
            switch await replacement.result {
            case .success: XCTFail("Configuration replacement erased failed native drain")
            case .failure: break
            }
        }
        XCTAssertEqual(factories, 0)
        XCTAssertEqual(state.drains, 1)
        XCTAssertTrue(owner.retirementFailed)
    }

    func testLatestConfigurationWaitsForOriginalDrainAndRejectsObsoleteCompletion() async throws {
        let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Pinkha fixture")
        let state = ExternalOwnershipState(), drain = ExternalOwnershipGate()
        state.drainGate = drain
        try await owner.mount(externalOwnershipKey(), makeInstallation: {
            try externalOwnershipInstallation(state)
        }).value
        await rejectExternalOwnershipConnection(owner.scene)
        let original = owner.scene
        var obsoleteCalls = 0, latestCalls = 0
        let obsolete = owner.mount(externalOwnershipKey(), makeInstallation: {
            obsoleteCalls += 1
            throw HanlinExternalBridgeError.denied
        })
        await drain.waitUntilEntered()
        let key = externalOwnershipKey()
        let latest = owner.mount(key, makeInstallation: {
            latestCalls += 1
            throw HanlinExternalBridgeError.denied
        })
        XCTAssertTrue(owner.scene === original)
        XCTAssertNil(owner.currentScene(matching: key))
        await drain.release()
        try await latest.value
        switch await obsolete.result {
        case .success: XCTFail("Obsolete generation published")
        case .failure: break
        }
        XCTAssertTrue(owner.currentScene(matching: key) === owner.scene)
        XCTAssertFalse(owner.scene === original)
        await rejectExternalOwnershipConnection(owner.scene)
        XCTAssertEqual(obsoleteCalls, 0)
        XCTAssertEqual(latestCalls, 1)
        try await owner.dispose().value
    }

    func testTemporaryDisappearanceSuspendsButFinalWindowDisposalIsTerminal() async throws {
        let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Pinkha fixture")
        let key = externalOwnershipKey()
        var calls = 0
        try await owner.mount(key, makeInstallation: {
            calls += 1
            throw HanlinExternalBridgeError.denied
        }).value
        let original = owner.scene
        owner.suspend()
        await owner.recordVisibility(false).value
        XCTAssertTrue(owner.currentScene(matching: key) === original)
        XCTAssertNotNil(original.settingsActions.connect)
        await owner.recordVisibility(true).value
        await rejectExternalOwnershipConnection(original)
        XCTAssertEqual(calls, 1)
        try await owner.dispose().value
        XCTAssertNil(original.settingsActions.connect)
        switch await owner.mount(externalOwnershipKey(), makeInstallation: nil).result {
        case .success: XCTFail("Disposed receiving window was reused")
        case .failure: break
        }
    }

    func testIndependentWindowsKeepDistinctClientsUntilOriginalAccountClose() async throws {
        let accounts = PinkhaHanlinAccountOwner()
        let first = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "First window")
        let second = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Second window")
        try accounts.registerExternalLifetime(first, account: "fixture-account")
        try accounts.registerExternalLifetime(second, account: "fixture-account")
        let stateA = ExternalOwnershipState(), stateB = ExternalOwnershipState()
        try await first.mount(externalOwnershipKey(), makeInstallation: { try externalOwnershipInstallation(stateA) }).value
        try await second.mount(externalOwnershipKey(), makeInstallation: { try externalOwnershipInstallation(stateB) }).value
        await rejectExternalOwnershipConnection(first.scene)
        await rejectExternalOwnershipConnection(second.scene)
        first.suspend()
        XCTAssertNotNil(second.scene.settingsActions.connect)
        XCTAssertFalse(first.scene === second.scene)
        try await accounts.closeAccount("fixture-account", removeData: false)
        XCTAssertEqual(stateA.drains, 1)
        XCTAssertEqual(stateB.drains, 1)
        XCTAssertNil(first.scene.settingsActions.connect)
        XCTAssertNil(second.scene.settingsActions.connect)
    }

    func testAccountTargetPreservesNativeEngineAndRejectsForeignHost() throws {
        let app = "io.anytype.app.NA6HPWARQ2"
        let device = try HanlinBridgeDeviceIdentity(deviceID: "test-device", deviceName: "Test", appName: "Pinkha")
        func session(_ engine: String) throws -> HanlinHostSession {
            let namespace = try HanlinConversationNamespace(app: engine, account: "native-account",
                                                            workspace: "workspace", space: "space")
            return .init(conversationID: UUID(), context: .init(namespace: namespace, sceneID: UUID(), generation: UUID()))
        }
        for name in ["anytype", "anytype-any"] {
            let original = try session(name)
            let target = try PinkhaHanlinExternalSessionOwner.target(original, bundleID: app, device: device)
            XCTAssertEqual(target.service, "pinkha")
            XCTAssertEqual(target.namespace, original.context.namespace)
            XCTAssertEqual(target.generation, original.context.generation)
            XCTAssertEqual(target.sceneID, original.context.sceneID)
            XCTAssertThrowsError(try PinkhaHanlinExternalSessionOwner.target(
                original, bundleID: app + ".dev", device: device))
        }
        let other = try session("pinkha")
        XCTAssertThrowsError(try PinkhaHanlinExternalSessionOwner.target(other, bundleID: app, device: device))
    }

    func testExternalReadAdmissionRequiresTheSameSessionAliasAndExpiry() async throws {
        let context = HanlinHostContext(namespace: try .init(app: "anytype", account: "fixture-account",
            workspace: "fixture-space", space: "fixture-space"), sceneID: UUID(), generation: UUID(),
            objectReference: "fixture-document", sourceRevision: "fixture-revision")
        let session = HanlinHostSession(conversationID: UUID(), context: context)
        let native = try PinkhaHanlinHostAdapter(access: ExternalOwnershipReadFixture(session: session))
        let catalog = try await native.catalog(for: session.context)
        let now = Date(), expiry = now.addingTimeInterval(1_200)
        let alias = "anytype_read_context_text"
        let access = HanlinExternalAccess(session: session, allowedAliases: [alias, "other"],
                                          allowsWrites: true, expiresAt: expiry)
        let result = try PinkhaHanlinExternalSessionOwner.readAccess(access, session: session,
                                                                      catalog: catalog, now: now)
        XCTAssertEqual(result.allowedAliases, [alias])
        XCTAssertEqual(result.expiresAt, expiry)
        XCTAssertFalse(result.allowsWrites)
        let other = HanlinHostSession(conversationID: session.conversationID, context: session.context)
        for invalid in [HanlinExternalAccess(session: other, allowedAliases: [alias], expiresAt: expiry),
                        .init(session: session, allowedAliases: ["other"], expiresAt: expiry),
                        .init(session: session, allowedAliases: [alias], expiresAt: now)] {
            XCTAssertThrowsError(try PinkhaHanlinExternalSessionOwner.readAccess(
                invalid, session: session, catalog: catalog, now: now))
        }
    }

    func testReconnectCreatesFreshOriginalRouterSessionAndRejectsOldSession() async throws {
        let conversation = UUID()
        var created: [ExternalOwnershipNativeSession] = []
        let owner = PinkhaHanlinExternalSessionOwner {
            externalOwnershipPreparation(conversation: conversation) {
                let native = try ExternalOwnershipNativeSession(conversation: conversation)
                created.append(native)
                return native
            }
        }
        let dispatcher = HanlinHostDispatcher(host: owner)
        try owner.bindOriginalDispatcher(dispatcher)
        defer { withExtendedLifetime(dispatcher) { } }
        let first = try await owner.nextActivation()
        let second = try await owner.nextActivation()
        XCTAssertNotEqual(first.session.id, second.session.id)
        XCTAssertEqual(first.session.conversationID, second.session.conversationID)
        XCTAssertEqual(created.count, 2)
        XCTAssertEqual(created[0].drains, 1)
        XCTAssertEqual(created[0].releases, 1)
        XCTAssertTrue(created[0].revoked)
        do { _ = try await owner.context(for: first.session); XCTFail("Strict original session equality was weakened") }
        catch { }
        let context = try await owner.context(for: second.session)
        XCTAssertEqual(context, second.session.context)
        XCTAssertFalse(second.access.allowsWrites)
        XCTAssertEqual(second.access.allowedAliases, ["anytype_read_context_text"])
        try await owner.retire().value
        XCTAssertEqual(created[1].drains, 1)
    }

    func testFailedOriginalNativeSessionDrainPreventsSuccessorFactory() async throws {
        let conversation = UUID()
        var factories = 0
        let native = try ExternalOwnershipNativeSession(conversation: conversation)
        native.failDrain = true
        let owner = PinkhaHanlinExternalSessionOwner {
            externalOwnershipPreparation(conversation: conversation) {
                factories += 1
                return native
            }
        }
        let dispatcher = HanlinHostDispatcher(host: owner)
        try owner.bindOriginalDispatcher(dispatcher)
        defer { withExtendedLifetime(dispatcher) { } }
        _ = try await owner.nextActivation()
        for _ in 0..<2 {
            do { _ = try await owner.nextActivation(); XCTFail("Failed original drain admitted a successor") }
            catch { }
        }
        XCTAssertEqual(factories, 1)
        XCTAssertEqual(native.drains, 1)
        XCTAssertEqual(native.releases, 0)
        switch await owner.retire().result {
        case .success: XCTFail("Retirement hid failed native drain")
        case .failure: break
        }
    }

    func testLateNativeFactoryIsRevokedAndJoinedBeforeWindowRetirement() async throws {
        let conversation = UUID(), factory = ExternalOwnershipGate(), drain = ExternalOwnershipGate()
        let native = try ExternalOwnershipNativeSession(conversation: conversation)
        native.drainGate = drain
        let owner = PinkhaHanlinExternalSessionOwner {
            externalOwnershipPreparation(conversation: conversation) {
                await factory.pause() // Deliberately returns despite cancellation.
                return native
            }
        }
        let dispatcher = HanlinHostDispatcher(host: owner)
        try owner.bindOriginalDispatcher(dispatcher)
        defer { withExtendedLifetime(dispatcher) { } }
        let activation = Task { try await owner.nextActivation() }
        await factory.waitUntilEntered()
        let retirement = owner.retire()
        var finished = false
        let joined = Task { try await retirement.value; finished = true }
        await factory.release()
        await drain.waitUntilEntered()
        XCTAssertTrue(native.revoked)
        XCTAssertFalse(finished)
        XCTAssertEqual(native.releases, 0)
        await drain.release()
        try await joined.value
        switch await activation.result {
        case .success: XCTFail("Late native factory granted activation")
        case .failure: break
        }
        XCTAssertEqual(native.preparations, 0)
        XCTAssertEqual(native.drains, 1)
        XCTAssertEqual(native.releases, 1)
    }

    func testOriginalPresentationDrainFailureRemainsWithoutPublishedSession() async throws {
        var factories = 0
        let owner = PinkhaHanlinExternalSessionOwner {
            externalOwnershipPreparation(conversation: UUID()) {
                factories += 1
                throw PinkhaHanlinExternalSessionError.originalNativeDrainFailed
            }
        }
        let dispatcher = HanlinHostDispatcher(host: owner)
        try owner.bindOriginalDispatcher(dispatcher)
        defer { withExtendedLifetime(dispatcher) { } }
        for _ in 0..<2 {
            do { _ = try await owner.nextActivation(); XCTFail("Original presentation failure was discarded") }
            catch { }
        }
        XCTAssertEqual(factories, 1)
        switch await owner.retire().result {
        case .success: XCTFail("No published session was mistaken for completed original handoff")
        case .failure: break
        }
    }
}

@MainActor private final class ExternalOwnershipState {
    var drains = 0
    var failDrain = false
    var drainGate: ExternalOwnershipGate?
}

@MainActor private final class ExternalOwnershipObservedLifetime: PinkhaHanlinOwnedExternalLifetime {
    let owner: PinkhaHanlinExternalSceneOwner
    let revoked: ExternalOwnershipGate
    var onRevoke: (@MainActor () -> Void)?
    init(owner: PinkhaHanlinExternalSceneOwner, revoked: ExternalOwnershipGate) {
        self.owner = owner; self.revoked = revoked
    }
    func revokeExternalLifetime() {
        owner.revokeExternalLifetime()
        onRevoke?()
        Task { await revoked.signal() }
    }
    func drainExternalLifetime() async throws { try await owner.drainExternalLifetime() }
}

/// Only the exclusion/retention boundary is exercised here. This is not an
/// OAuth client, an authenticated configuration producer or a credential proof.
@MainActor private final class ExternalOwnershipConfigurationLifetime: PinkhaHanlinOwnedExternalLifetime {
    var revocations = 0
    var drains = 0
    func revokeExternalLifetime() { revocations += 1 }
    func drainExternalLifetime() async throws { drains += 1 }
}

@MainActor private func externalOwnershipKey() -> PinkhaHanlinExternalSceneKey {
    .init(accountID: "fixture-account", windowID: UUID(), sourceOwner: nil, configurationGeneration: UUID())
}

/// Exercises the original owner/P3 retirement with one changed native source
/// dimension, keeping the account, window, owner and configuration identical.
@MainActor private func assertSourceReplacementDrains(replacingEditor: Bool) async throws {
    let owner = PinkhaHanlinExternalSceneOwner(deviceDisplayName: "Replacement source window")
    let source = NSObject(), firstEditor = NSObject(), nextEditor = NSObject()
    defer { withExtendedLifetime((source, firstEditor, nextEditor)) { } }
    let window = UUID(), configuration = UUID(), attachment = UUID()
    let first = PinkhaHanlinExternalSceneKey(accountID: "fixture-account", windowID: window,
        sourceOwner: ObjectIdentifier(source), configurationGeneration: configuration,
        sourceEditor: ObjectIdentifier(firstEditor), sourceAttachment: attachment)
    let next = PinkhaHanlinExternalSceneKey(accountID: "fixture-account", windowID: window,
        sourceOwner: ObjectIdentifier(source), configurationGeneration: configuration,
        sourceEditor: ObjectIdentifier(replacingEditor ? nextEditor : firstEditor),
        sourceAttachment: replacingEditor ? attachment : UUID())
    XCTAssertNotEqual(first, next)
    let state = ExternalOwnershipState(), drain = ExternalOwnershipGate()
    state.drainGate = drain
    try await owner.mount(first, makeInstallation: { try externalOwnershipInstallation(state) }).value
    await owner.recordVisibility(true).value
    await rejectExternalOwnershipConnection(owner.scene)
    let original = owner.scene
    var successorFactories = 0
    owner.suspend() // Same original source callback ordering as the host.
    let replacement = owner.mount(next, makeInstallation: {
        successorFactories += 1
        throw HanlinExternalBridgeError.denied
    })
    await drain.waitUntilEntered()
    XCTAssertTrue(owner.scene === original)
    XCTAssertNil(owner.currentScene(matching: first))
    XCTAssertNil(owner.currentScene(matching: next))
    XCTAssertNil(original.settingsActions.connect)
    XCTAssertEqual(successorFactories, 0)
    await drain.release()
    try await replacement.value
    XCTAssertEqual(state.drains, 1)
    XCTAssertFalse(owner.scene === original)
    XCTAssertTrue(owner.currentScene(matching: next) === owner.scene)
    XCTAssertEqual(successorFactories, 0) // Remount/visibility grants no connection.
    await rejectExternalOwnershipConnection(owner.scene)
    XCTAssertEqual(successorFactories, 1)
    try await owner.dispose().value
}

@MainActor private func rejectExternalOwnershipConnection(_ scene: HanlinBridgeHostScene) async {
    await scene.setAvailability(.visible)
    do {
        let connect = try XCTUnwrap(scene.settingsActions.connect)
        try await connect()
        XCTFail("Fixture cannot authorize transport")
    } catch { }
}

@MainActor private func externalOwnershipInstallation(_ state: ExternalOwnershipState) throws -> HanlinBridgeHostInstallation {
    let host = ExternalOwnershipUnusedHost()
    let dispatcher = HanlinHostDispatcher(host: host)
    let bridge = HanlinExternalHostBridge(host: host, dispatcher: dispatcher)
    let transport = try HanlinBridgeHTTPTransport(gatewayURL: XCTUnwrap(URL(string: "https://pinkha-boundary.invalid")),
                                                 credentials: ExternalOwnershipNoCredentials())
    let device = try HanlinBridgeDeviceIdentity(deviceID: UUID().uuidString, deviceName: "Fixture", appName: "Pinkha")
    let client = HanlinExternalBridgeClient(bridge: bridge, transport: transport, device: device)
    return .init(client: client, sessionProvider: { throw HanlinExternalBridgeError.denied },
        validateHost: { }, invalidateExternalAuthority: { }, drainExternalAuthority: {
            state.drains += 1
            if let gate = state.drainGate { await gate.pause() }
            if state.failDrain { throw HanlinExternalBridgeError.unresolvedWrite }
        }, authorizeConnection: { throw HanlinExternalBridgeError.denied })
}

private actor ExternalOwnershipNoCredentials: HanlinBridgeCredentialProvider {
    func accessToken(for resource: URL) throws -> String { throw HanlinExternalBridgeError.unauthenticated }
    func revoke() { }
}

private actor ExternalOwnershipUnusedHost: HanlinHostIntegration {
    nonisolated let apiVersion = HanlinAPIVersion(major: 1, minor: 0)
    func context(for session: HanlinHostSession) throws -> HanlinHostContext { throw HanlinHostError.staleContext }
    func catalog(for context: HanlinHostContext) throws -> HanlinHostCatalog { throw HanlinHostError.staleContext }
    func execute(_ invocation: HanlinHostInvocation, progress: @escaping HanlinHostProgressHandler) throws -> HanlinHostExecutionResult {
        throw HanlinHostError.staleContext
    }
    func cancel(_ id: HanlinToolInvocationID) { }
    func open(_ destination: HanlinHostDestination) throws -> HanlinHostNavigationResult { throw HanlinHostError.staleContext }
}

private actor ExternalOwnershipGate {
    private var entered = false
    private var released = false
    private var enteredWaiters: [CheckedContinuation<Void, Never>] = []
    private var releaseWaiters: [CheckedContinuation<Void, Never>] = []
    func signal() {
        entered = true
        enteredWaiters.forEach { $0.resume() }
        enteredWaiters.removeAll()
    }
    func pause() async {
        signal()
        if !released { await withCheckedContinuation { releaseWaiters.append($0) } }
    }
    func waitUntilEntered() async {
        if !entered { await withCheckedContinuation { enteredWaiters.append($0) } }
    }
    func release() {
        released = true
        releaseWaiters.forEach { $0.resume() }
        releaseWaiters.removeAll()
    }
}

@MainActor private func externalOwnershipPreparation(conversation: UUID,
    make: @escaping @MainActor @Sendable () async throws -> any PinkhaHanlinExternalNativeSession)
    -> PinkhaHanlinExternalSourcePreparation {
    .init(validate: { }, makeSession: make, validateSession: {
        guard $0.conversationID == conversation else { throw HanlinHostError.staleContext }
    }, retire: { })
}

@MainActor private final class ExternalOwnershipNativeSession: PinkhaHanlinExternalNativeSession {
    let session: HanlinHostSession
    let router: PinkhaHanlinHostRouter
    var integration: any HanlinHostIntegration { router }
    private let access: ExternalOwnershipReadFixture
    var preparations = 0
    var drains = 0
    var revoked = false
    var releases = 0
    var failDrain = false
    var drainGate: ExternalOwnershipGate?
    private var invalidated: (@MainActor @Sendable () -> Void)?
    private var draining: Task<Void, any Error>?

    init(conversation: UUID) throws {
        let context = HanlinHostContext(namespace: try .init(app: "anytype", account: "fixture-account",
            workspace: "fixture-space", space: "fixture-space"), sceneID: UUID(), generation: UUID(),
            objectReference: "fixture-document", selectionReferences: [], sourceRevision: "fixture-revision", localeIdentifier: "en")
        session = .init(conversationID: conversation, context: context)
        access = ExternalOwnershipReadFixture(session: session)
        router = try .init(read: PinkhaHanlinHostAdapter(access: access), session: session, write: nil)
    }
    func validate() throws { try router.validateCurrentSession(session) }
    func prepareRead() async throws -> HanlinExternalAccess {
        try validate()
        preparations += 1
        return .init(session: session, allowedAliases: ["anytype_read_context_text"],
                                   expiresAt: .now.addingTimeInterval(120))
    }
    func observeInvalidation(_ callback: @escaping @MainActor @Sendable () -> Void) { invalidated = callback }
    func revoke() { revoked = true; router.revokePresentation(); invalidated?() }
    func drainForHandoff() async throws {
        if let draining { return try await draining.value }
        let task = Task { @MainActor in
            self.drains += 1
            if let gate = self.drainGate { await gate.pause() }
            try await self.router.invalidateAndDrainForHandoff()
            if self.failDrain { throw HanlinExternalBridgeError.unresolvedWrite }
        }
        draining = task
        try await task.value
    }
    func releaseAfterCheckedHandoff() { releases += 1 }
}

/// No native permission is claimed: this fixture exposes one original read
/// descriptor solely so the real router/SDK Session identity path is exercised.
@MainActor private final class ExternalOwnershipReadFixture: PinkhaHanlinHostAccess {
    let session: HanlinHostSession
    init(session: HanlinHostSession) { self.session = session }
    func validate(_ context: HanlinHostContext) throws {
        guard context == session.context else { throw HanlinHostError.staleContext }
    }
    func validateRead(_ context: HanlinHostContext) throws { try validate(context) }
    func read(_ context: HanlinHostContext) async throws -> PinkhaHanlinTextSnapshot { throw HanlinHostError.denied }
    func navigate(_ destination: HanlinHostDestination) throws -> HanlinHostNavigationResult { throw HanlinHostError.denied }
}
#endif
