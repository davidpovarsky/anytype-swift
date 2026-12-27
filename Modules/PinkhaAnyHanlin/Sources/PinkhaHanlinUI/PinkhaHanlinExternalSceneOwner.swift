#if canImport(UIKit)
import Foundation
import HanlinExternalBridgeUI
import Observation
import PinkhaHanlinCore
import PinkhaKit

/// Native window/editor identity and attachment/configuration generations, never
/// an SDK session or grant. Reusing an owner does not reuse its retired source.
public struct PinkhaHanlinExternalSceneKey: Hashable, Sendable {
    private let account: Data
    public let windowID: UUID
    public let sourceOwner: ObjectIdentifier?
    public let configurationGeneration: UUID?
    public let sourceEditor: ObjectIdentifier?
    public let sourceAttachment: UUID?

    public init(accountID: String, windowID: UUID, sourceOwner: ObjectIdentifier?,
                configurationGeneration: UUID?, sourceEditor: ObjectIdentifier? = nil,
                sourceAttachment: UUID? = nil) {
        account = Data(accountID.utf8)
        self.windowID = windowID
        self.sourceOwner = sourceOwner
        self.configurationGeneration = configurationGeneration
        self.sourceEditor = sourceEditor
        self.sourceAttachment = sourceAttachment
    }
}

/// One real receiving window retains the ORIGINAL P3 scene above its Home tree.
/// Replacement joins P3's actual factory/native cleanup; cancelled waiters and
/// failed drains cannot silently admit a different account or configuration.
@MainActor @Observable
public final class PinkhaHanlinExternalSceneOwner: PinkhaHanlinOwnedExternalLifetime {
    public private(set) var scene: HanlinBridgeHostScene
    public private(set) var retirementFailed = false
    @ObservationIgnored private let deviceDisplayName: String
    @ObservationIgnored private var requested: PinkhaHanlinExternalSceneKey?
    @ObservationIgnored private var mounted: PinkhaHanlinExternalSceneKey?
    @ObservationIgnored private var epoch = UUID()
    @ObservationIgnored private var transition: Task<Void, any Error>?
    @ObservationIgnored private var availabilityEpoch = UUID()
    @ObservationIgnored private var availabilityTask: Task<Void, Never>?
    @ObservationIgnored private var active = false
    @ObservationIgnored private var disposed = false

    public init(deviceDisplayName: String) {
        self.deviceDisplayName = deviceDisplayName
        scene = .init(appDisplayName: PinkhaName.app.text, deviceDisplayName: deviceDisplayName)
    }

    @discardableResult
    public func mount(_ key: PinkhaHanlinExternalSceneKey,
                      makeInstallation: HanlinBridgeHostScene.InstallationFactory?) -> Task<Void, any Error> {
        guard !disposed else { return Task { throw CancellationError() } }
        if requested == key {
            if let transition { return transition }
            return Task { @MainActor in
                guard self.currentScene(matching: key) != nil else { throw CancellationError() }
                await self.recordVisibility(self.active).value
                guard self.currentScene(matching: key) != nil else { throw CancellationError() }
            }
        }
        requested = key
        mounted = nil
        let ticket = UUID()
        epoch = ticket
        transition?.cancel()
        let predecessor = retireCurrentScene() // Synchronous original revocation before suspension.
        guard requested == key, epoch == ticket, !disposed else {
            return Task { try await predecessor.value; throw CancellationError() }
        }
        let task = Task { @MainActor [self] in
            do { try await predecessor.value }
            catch { retirementFailed = true; throw error }
            try Task.checkCancellation()
            guard requested == key, epoch == ticket, !disposed else { throw CancellationError() }
            scene = .init(appDisplayName: PinkhaName.app.text, deviceDisplayName: deviceDisplayName,
                          makeInstallation: makeInstallation)
            mounted = key
            transition = nil
            await recordVisibility(active).value
            guard requested == key, mounted == key, epoch == ticket, !disposed else { throw CancellationError() }
        }
        transition = task
        return task
    }

    public func currentScene(matching key: PinkhaHanlinExternalSceneKey) -> HanlinBridgeHostScene? {
        guard !disposed, requested == key, mounted == key, transition == nil else { return nil }
        return scene
    }

    /// The real scene observer records this synchronously. Inactivity immediately
    /// revokes an older P3 visible transition, even while it awaits cleanup.
    @discardableResult
    public func recordVisibility(_ isActive: Bool) -> Task<Void, Never> {
        active = isActive
        guard isActive, !disposed else { return suspendAvailability() }
        let original = scene
        let key = mounted
        let ticket = UUID()
        availabilityEpoch = ticket
        let previous = availabilityTask
        previous?.cancel()
        let task = Task { @MainActor [self] in
            if let previous { await previous.value }
            guard !Task.isCancelled, active, !disposed, availabilityEpoch == ticket,
                  let key, currentScene(matching: key) === original else { return }
            // The original P3 owner performs its own epoch check around its
            // retained suspension. This schedules no source/factory work here.
            await original.setAvailability(.visible)
            guard !Task.isCancelled, active, !disposed, availabilityEpoch == ticket,
                  currentScene(matching: key) === original else { return }
        }
        availabilityTask = task
        return task
    }

    public func sourceChanged(matching key: PinkhaHanlinExternalSceneKey) async {
        guard let original = currentScene(matching: key) else { return }
        let visibility = availabilityEpoch
        await original.contextChanged()
        guard !Task.isCancelled, availabilityEpoch == visibility,
              currentScene(matching: key) === original else { return }
        await recordVisibility(active).value
    }

    public func suspend() { _ = suspendAvailability() }

    /// Keep the original suspension and every preceding availability waiter in
    /// one retained chain. A later active observation joins that same work;
    /// inactivity revokes P3 synchronously before this function returns.
    private func suspendAvailability() -> Task<Void, Never> {
        let ticket = UUID()
        availabilityEpoch = ticket
        let previous = availabilityTask
        previous?.cancel()
        let suspended = scene.suspend()
        let task = Task {
            if let previous { await previous.value }
            await suspended.value
        }
        // A synchronous native invalidation may already have supplied a newer
        // visibility/source intention. Do not overwrite that retained task.
        if availabilityEpoch == ticket { availabilityTask = task }
        return task
    }

    private func retireCurrentScene() -> Task<Void, any Error> {
        availabilityEpoch = UUID()
        let availability = availabilityTask
        availability?.cancel()
        let retirement = scene.retire()
        return Task {
            let result = await retirement.result
            if let availability { await availability.value }
            try result.get()
        }
    }

    /// Home removal is terminal for that scene, but the receiving window retains
    /// its checked predecessor so a later Home/account cannot evade it.
    @discardableResult
    public func leaveHome() -> Task<Void, any Error> {
        epoch = UUID()
        requested = nil
        mounted = nil
        transition?.cancel()
        transition = nil
        return retireCurrentScene()
    }

    /// Actual root/window disposal, distinct from temporary view disappearance.
    @discardableResult
    public func dispose() -> Task<Void, any Error> {
        disposed = true
        return leaveHome()
    }

    public func revokeExternalLifetime() { _ = leaveHome() }

    public func drainExternalLifetime() async throws {
        do { try await retireCurrentScene().value }
        catch { retirementFailed = true; throw error }
    }
}
#endif
