#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import XCTest
import SwiftUI
import PinkhaSharing
import Combine
import Observation
import Services
import ProtobufMessages
@testable import Anytype

@MainActor
final class PinkhaEngineSettingsRoutingTests: XCTestCase {
    func testNestedNonemptySetterCannotReopenOuterSelection() throws {
        let manager = AccountManager()
        var message = Anytype_Model_Account()
        message.status.statusType = .active
        message.id = "inner"
        let inner = try message.asModel()
        manager.account = inner
        let stale = try PinkhaHeartAdmission.Source(manager: manager)
        var nested = false
        // A `try` written directly in the sink makes Swift infer a throwing closure.
        func assertAdmissionIsRefused() {
            XCTAssertThrowsError(try PinkhaHeartAdmission.Source(manager: manager))
        }
        let observation = manager.accountPublisher.dropFirst().sink { value in
            guard value.id == "outer", !nested else { return }
            nested = true
            manager.account = inner
            XCTAssertNotNil(manager.editorWriteLifetime?.token())
            assertAdmissionIsRefused()
        }
        defer { observation.cancel() }
        message.id = "outer"
        manager.account = try message.asModel()
        XCTAssertTrue(nested)
        XCTAssertThrowsError(try PinkhaHeartAdmission().publish(stale.account))
        let valid = try PinkhaHeartAdmission.Source(manager: manager)
        XCTAssertEqual(valid.id, inner.id)
        try PinkhaHeartAdmission().publish(valid.account).cancel()
        let closing = manager.engineSelectionLifetime.beginClosing()
        defer { closing.cancel() }
        XCTAssertNotNil(manager.editorWriteLifetime?.token())
        XCTAssertThrowsError(try PinkhaHeartAdmission().publish(valid.account))
    }

    func testSignedOutAdmissionRetiresBeforeSynchronousAccountPublication() throws {
        let manager = AccountManager()
        let source = try PinkhaHeartAdmission.Source(manager: manager)
        XCTAssertTrue(source.id.isEmpty)
        let decision = PinkhaHeartAdmission()
        var observed = false
        func assertPublicationIsRefused() {
            XCTAssertThrowsError(try decision.publish(source.account))
        }
        let observation = manager.accountPublisher.dropFirst().sink { _ in
            observed = true
            assertPublicationIsRefused()
        }
        defer { observation.cancel() }
        var message = Anytype_Model_Account()
        message.id = "account"
        message.status.statusType = .active
        manager.account = try message.asModel()
        XCTAssertTrue(observed)
        XCTAssertFalse(decision.published)
        let signedIn = try PinkhaHeartAdmission.Source(manager: manager)
        manager.account = .empty
        manager.account = try message.asModel()
        XCTAssertThrowsError(try PinkhaHeartAdmission().publish(signedIn.account))
        manager.account = .empty
        XCTAssertThrowsError(try PinkhaHeartAdmission().publish(source.account))
        let fresh = try PinkhaHeartAdmission.Source(manager: manager)
        let operation = try PinkhaHeartAdmission().publish(fresh.account)
        operation.cancel()
    }

    @MainActor @Observable
    fileprivate final class CallbackActivity { // The Observable macro extends it from file scope.
        var opening = true
        var draining = true
        var ready: Bool { !opening && !draining }
    }

    func testReadinessRearmsAfterMutationAndRetiresWithHolder() async {
        let activity = CallbackActivity()
        let windows = PinkhaEngineWindows()
        let receiver = windows.register("receiver", phase: .active)
        let holder = windows.register("origin", phase: .active)
        windows.anyWindow = holder.scene
        let relay = windows.callbacks
        relay.retain(.heart, for: receiver.scene, receiver: receiver, origin: holder)
        let intent = relay.intent
        let rearmed = XCTestExpectation(description: "Opening completed but still draining")
        let ready = XCTestExpectation(description: "Drained")
        XCTAssertFalse(relay.readyForOrigin(holder, readiness: { activity.ready }) {
            XCTAssertFalse(activity.opening)
            XCTAssertEqual(relay.intent, intent)
            XCTAssertFalse(relay.readyForOrigin(holder, readiness: { activity.ready }) {
                XCTAssertTrue(activity.ready)
                XCTAssertEqual(relay.intent, intent)
                ready.fulfill()
            })
            rearmed.fulfill()
        })
        activity.opening = false
        let first = await XCTWaiter.fulfillment(of: [rearmed], timeout: 1)
        XCTAssertEqual(first, .completed)
        activity.draining = false
        let second = await XCTWaiter.fulfillment(of: [ready], timeout: 1)
        XCTAssertEqual(second, .completed)
        XCTAssertNotNil(relay.pending)
        activity.opening = true
        XCTAssertFalse(relay.readyForOrigin(holder, readiness: { activity.ready }) {
            XCTFail("Retired registration received readiness")
        })
        activity.opening = false
        _ = windows.register(holder.scene, phase: .active)
        await Task.yield()
        XCTAssertNil(relay.pending)
    }

    func testURLReplacementDuringNativeDrainCannotConsumeOrDeactivateForOldIntent() async throws {
        let windows = PinkhaEngineWindows()
        let request = windows.register("request", phase: .active)
        let holder = windows.register("holder", phase: .active)
        windows.anyWindow = holder.scene
        let relay = windows.callbacks
        relay.retain(.heart, for: request.scene, receiver: request, origin: holder)
        let old = try XCTUnwrap(relay.intent)
        // Deliver a second URL to the exact same registrations before
        // returning the hold, without relying on scheduler timing.
        let replacement: UUID? = await withCheckedContinuation { drain in
            Task { @MainActor in
                relay.retain(.heart, for: request.scene, receiver: request, origin: holder)
                drain.resume(returning: relay.intent)
            }
        }
        let current = try XCTUnwrap(replacement)
        XCTAssertNotEqual(old, current)
        XCTAssertFalse(windows.consumeAfterDrain(old, request: request, holder: holder))
        XCTAssertEqual(relay.intent, current)
        windows.beginRestore(holder)
        XCTAssertFalse(windows.callbackReady(for: request.scene, engine: .any))
        windows.finishRestore(holder, succeeded: true)
        XCTAssertTrue(windows.callbackReady(for: request.scene, engine: .any))
        XCTAssertTrue(windows.consumeAfterDrain(current, request: request, holder: holder))
        XCTAssertNil(relay.pending)
    }

    func testURLAfterLegalConsumptionRemainsPendingForNextTransition() throws {
        let windows = PinkhaEngineWindows()
        let request = windows.register("request", phase: .active)
        let holder = windows.register("holder", phase: .active)
        windows.anyWindow = holder.scene
        let relay = windows.callbacks
        relay.retain(.heart, for: request.scene, receiver: request, origin: holder)
        let old = try XCTUnwrap(relay.intent)
        XCTAssertFalse(windows.consumeAfterDrain(old, request: holder, holder: holder))
        XCTAssertFalse(windows.consumeAfterDrain(old, request: request, holder: request))
        XCTAssertTrue(windows.consumeAfterDrain(old, request: request, holder: holder))
        XCTAssertNil(relay.pending)
        relay.retain(.any, for: request.scene, receiver: request)
        let next = try XCTUnwrap(relay.intent)
        XCTAssertTrue(relay.transitionFinished(succeeded: true, cancelled: false))
        XCTAssertFalse(windows.consumeAfterDrain(old, request: request, holder: holder))
        XCTAssertEqual(relay.intent, next)
        XCTAssertEqual(relay.pending?.engine, .any)
    }

    func testCallbackWaitsForBothActiveWindowsAndConsumesOnlyOnce() async {
        let windows = PinkhaEngineWindows()
        let receiver = windows.register("destination", phase: .inactive)
        let origin = windows.register("holder", phase: .background)
        windows.anyWindow = origin.scene
        let relay = windows.callbacks
        relay.retain(.heart, for: receiver.scene, receiver: receiver, origin: origin)
        var selections = 0
        @MainActor func drain() async {
            await relay.drain(transitionBusy: { false },
                sceneVisible: { windows.callbackReady(for: $0, engine: .any) },
                select: { _, _ in selections += 1 })
        }
        await drain()
        windows.updatePhase(.active, for: receiver)
        await drain()
        XCTAssertEqual(selections, 0)
        XCTAssertNotNil(relay.pending)
        windows.updatePhase(.active, for: origin)
        await drain()
        await drain()
        XCTAssertEqual(selections, 1)
        XCTAssertNil(relay.pending)
        relay.retain(.heart, for: receiver.scene, receiver: receiver, origin: origin)
        _ = windows.register(origin.scene, phase: .active)
        await drain()
        XCTAssertNil(relay.pending)
        XCTAssertEqual(selections, 1)
    }

    func testColdCallbackBindsFirstAppearanceAndRetiresOnReplacement() {
        let windows = PinkhaEngineWindows()
        windows.callbacks.retain(.heart, for: "cold")
        let cold = windows.register("cold", phase: .inactive)
        XCTAssertFalse(windows.callbackReady(for: cold.scene, engine: .any))
        windows.updatePhase(.active, for: cold)
        XCTAssertTrue(windows.callbackReady(for: cold.scene, engine: .any))
        _ = windows.register("cold", phase: .active)
        XCTAssertNil(windows.callbacks.pending)
    }

    func testFailedRestoreFencesInactiveHolderUntilExplicitRetryOrReplacement() {
        for phase in [ScenePhase.inactive, .background] {
            let windows = PinkhaEngineWindows()
            let holder = windows.register("holder", phase: .active)
            windows.anyWindow = holder.scene
            windows.beginRestore(holder)
            XCTAssertFalse(windows.allowsForeground(holder))
            windows.updatePhase(phase, for: holder)
            windows.finishRestore(holder, succeeded: false)
            windows.updatePhase(.active, for: holder)
            XCTAssertFalse(windows.allowsForeground(holder))
            XCTAssertEqual(windows.failedRestore, holder)
            let replacement = windows.register(holder.scene, phase: .active)
            XCTAssertTrue(windows.allowsForeground(replacement))
            XCTAssertNil(windows.failedRestore)
            windows.beginRestore(replacement)
            let newer = windows.register(holder.scene, phase: .active)
            windows.finishRestore(replacement, succeeded: false)
            XCTAssertTrue(windows.allowsForeground(newer))
            XCTAssertNil(windows.failedRestore)
        }
    }

    func testDismissedSettingsCannotFollowReplacedWindowOrBackground() async {
        let windows = PinkhaEngineWindows()
        let first = windows.register("scene", phase: .active)
        let dismissed = Task { @MainActor in windows.isActive(first) }
        let replacement = windows.register("scene", phase: .active)
        let admitted = await dismissed.value
        XCTAssertFalse(admitted)
        XCTAssertTrue(windows.isActive(replacement))
        windows.updatePhase(.background, for: replacement)
        XCTAssertFalse(windows.isActive(replacement))
    }

    func testRetiredAccountCannotPublishAnArmedDecision() throws {
        let lifetime = EditorDocumentWriteLifetime()
        let token = try XCTUnwrap(lifetime.token())
        let account = PinkhaHeartAdmission.Account(lifetime: lifetime, token: token,
            selection: .init(lifetime: lifetime, token: token))
        let decision = PinkhaHeartAdmission()
        lifetime.markUnavailable()
        lifetime.confirmOpened()
        XCTAssertThrowsError(try decision.publish(account))
        XCTAssertFalse(decision.published)
    }

    func testSharingCannotEnterBeforePublicationOrRevokeAfterwards() async throws {
        let owner = PinkhaSharingAccountOwner()
        let decision = PinkhaHeartAdmission()
        let scope = try PinkhaSharingScope(engine: .heart, accountID: "account", spaceID: "space")
        let reservation = try await owner.reserveForEngineChange(engine: .heart, accountID: scope.accountID,
            published: { decision.published }, revoke: { decision.revoke() })
        do {
            try await owner.perform(scope: scope) { XCTFail("Premature sharing work") }
            XCTFail("An armed opening admitted work")
        } catch { XCTAssertEqual(error as? PinkhaSharingError, .busy) }
        let lifetime = EditorDocumentWriteLifetime()
        let token = try XCTUnwrap(lifetime.token())
        let account = PinkhaHeartAdmission.Account(lifetime: lifetime, token: token,
            selection: .init(lifetime: lifetime, token: token))
        let operation = try XCTUnwrap(decision.publish(account))
        defer { operation.cancel() }
        decision.revoke()
        XCTAssertTrue(decision.published)
        XCTAssertThrowsError(try decision.publish(account))
        try await owner.perform(scope: scope) {}
        await owner.finishEngineChange(reservation)
        try await owner.perform(scope: scope) {}
    }

    func testCloseBeforeDecisionPreventsPublicationButFreshReservationMayRetry() async throws {
        let owner = PinkhaSharingAccountOwner()
        let scope = try PinkhaSharingScope(engine: .heart, accountID: "account", spaceID: "space")
        let first = PinkhaHeartAdmission()
        let expired = try await owner.reserveForEngineChange(engine: .heart, accountID: scope.accountID,
            published: { first.published }, revoke: { first.revoke() })
        await owner.closeAndDrain(engine: .heart)
        let expiredSource = try PinkhaHeartAdmission.Source(manager: AccountManager())
        XCTAssertThrowsError(try first.publish(expiredSource.account))
        let retry = PinkhaHeartAdmission()
        let current = try await owner.reserveForEngineChange(engine: .heart, accountID: scope.accountID,
            published: { retry.published }, revoke: { retry.revoke() })
        await owner.finishEngineChange(expired)
        let lifetime = EditorDocumentWriteLifetime()
        let token = try XCTUnwrap(lifetime.token())
        let account = PinkhaHeartAdmission.Account(lifetime: lifetime, token: token,
            selection: .init(lifetime: lifetime, token: token))
        let operation = try XCTUnwrap(retry.publish(account))
        defer { operation.cancel() }
        await owner.finishEngineChange(current)
        try await owner.perform(scope: scope) {}
    }

    func testAccountAdoptionAndReplacementWhileArmed() async throws {
        let owner = PinkhaSharingAccountOwner()
        let scope = try PinkhaSharingScope(engine: .heart, accountID: "account", spaceID: "space")
        let first = PinkhaHeartAdmission()
        let provisional = try await owner.reserveForEngineChange(engine: .heart, accountID: scope.accountID,
            published: { first.published }, revoke: { first.revoke() })
        try await owner.didOpen(engine: .heart, accountID: scope.accountID)
        first.revoke()
        await owner.finishEngineChange(provisional)
        try await owner.perform(scope: scope) {}
        let second = PinkhaHeartAdmission()
        let existing = try await owner.reserveForEngineChange(engine: .heart, accountID: scope.accountID,
            published: { second.published }, revoke: { second.revoke() })
        await owner.closeAndDrain(engine: .heart)
        try await owner.didOpen(engine: .heart, accountID: scope.accountID)
        let replacedSource = try PinkhaHeartAdmission.Source(manager: AccountManager())
        XCTAssertThrowsError(try second.publish(replacedSource.account))
        await owner.finishEngineChange(existing)
        try await owner.perform(scope: scope) {}
    }

    func testRequestIsBoundToItsOriginalEngineSceneAndGeneration() {
        let generation = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nil,
            action: .select(.any), source: nil)
        XCTAssertTrue(request.matches(engine: .heart, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-B", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: UUID()))
    }

    func testReturningToHeartIsASeparateAnyOriginRequest() {
        let generation = UUID()
        let nativeGeneration = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nativeGeneration,
            action: .select(.heart), source: nil)
        XCTAssertTrue(request.matches(engine: .any, scene: "window-A", generation: generation,
                                      nativeGeneration: nativeGeneration))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                       nativeGeneration: nativeGeneration))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: UUID(),
                                       nativeGeneration: nativeGeneration))
    }

    func testDeferredHeartRequestRejectsAChangedOrClosedNativeAccount() {
        let generation = UUID()
        let account = Data("account-A".utf8)
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            generation: generation, heartAccount: account, nativeGeneration: nil,
            action: .select(.any), source: nil)
        XCTAssertTrue(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                      heartAccount: account))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                       heartAccount: Data("account-B".utf8)))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation))
        // Returning to the same account cannot revive a pre-transition request.
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: UUID(),
                                       heartAccount: account))
    }

    func testHeartAccountIdentityIsByteExact() {
        let generation = UUID()
        let account = Data("caf\u{00e9}".utf8)
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            generation: generation, heartAccount: account, nativeGeneration: nil,
            action: .select(.any), source: nil)
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                       heartAccount: Data("cafe\u{0301}".utf8)))
    }

    func testDeferredAnyRequestRejectsMissingOrReplacedNativeLifetime() {
        let generation = UUID()
        let nativeGeneration = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nativeGeneration,
            action: .importedDocuments, source: nil)
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: generation,
                                       nativeGeneration: UUID()))
        let unbound = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nil,
            action: .select(.heart), source: nil)
        XCTAssertFalse(unbound.matches(engine: .any, scene: "window-A", generation: generation))
    }
}
#endif
