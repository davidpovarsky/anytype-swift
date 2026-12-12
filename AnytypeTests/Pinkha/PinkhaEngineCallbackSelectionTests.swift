#if DEBUG && PINKHA_DUAL_ENGINE_RUNTIME && targetEnvironment(simulator)
import Foundation
import PinkhaHanlinCore
import PinkhaHanlinUI
import Testing
@testable import Anytype

/// Component coverage for the production engine-navigation relay. The driver
/// parks only the engine transition boundary; it does not create a native
/// account, apply a MiniApp result or acknowledge a bridge request.
@Suite("MiniApps callback engine navigation", .serialized)
@MainActor
struct PinkhaEngineCallbackSelectionTests {
    @Test("An opposite-engine callback waits for the existing transition")
    func oppositeEngineCallbackWaitsForDrain() async throws {
        let driver = EngineCallbackBoundaryDriver()
        let gate = EngineCallbackBoundaryGate()
        try await driver.run {
            driver.startManualTransition(to: .any, gate: gate)
            await gate.waitUntilEntered()
            await driver.receive(.heart)
            #expect(driver.busy)
            #expect(driver.relay.pending?.engine == .heart)
            #expect(driver.transitions == [.any])
            gate.release()
            await driver.join()
            #expect(driver.engine == .heart)
            #expect(driver.transitions == [.any, .heart])
            #expect(driver.maximumActive == 1)
            #expect(driver.relay.pending == nil)
        }
    }

    @Test("A callback for the completing engine does not repeat its transition")
    func sameEngineCallbackDoesNotRepeatTransition() async throws {
        let driver = EngineCallbackBoundaryDriver()
        let gate = EngineCallbackBoundaryGate()
        try await driver.run {
            driver.startManualTransition(to: .any, gate: gate)
            await gate.waitUntilEntered()
            await driver.receive(.any)
            #expect(driver.relay.pending?.engine == .any)
            gate.release()
            await driver.join()
            #expect(driver.engine == .any)
            #expect(driver.transitions == [.any])
            #expect(driver.selections == [.any, .any])
            #expect(driver.relay.pending == nil)
        }
    }

    @Test("Callbacks during a callback transition retain the latest engine intent")
    func callbackDuringCallbackTransitionResumesAfterCompletion() async throws {
        let driver = EngineCallbackBoundaryDriver()
        let gate = EngineCallbackBoundaryGate()
        try await driver.run {
            driver.nextGate = gate
            driver.startCallback(.any)
            await gate.waitUntilEntered()
            await driver.receive(.any)
            await driver.receive(.heart)
            #expect(driver.transitions == [.any])
            #expect(driver.relay.pending?.engine == .heart)
            gate.release()
            await driver.join()
            #expect(driver.transitions == [.any, .heart])
            #expect(driver.maximumActive == 1)
            #expect(driver.relay.pending == nil)
        }
    }

    @Test("A failed transition never retries a queued callback automatically")
    func failedTransitionRequiresANewExplicitAction() async throws {
        let driver = EngineCallbackBoundaryDriver()
        let gate = EngineCallbackBoundaryGate()
        try await driver.run {
            driver.startManualTransition(to: .any, gate: gate, succeeds: false)
            await gate.waitUntilEntered()
            await driver.receive(.any)
            gate.release()
            await driver.join()
            #expect(driver.engine == .heart)
            #expect(driver.transitions == [.any])
            #expect(driver.relay.pending == nil)
            await driver.receive(.any)
            await driver.join()
            #expect(driver.engine == .any)
            #expect(driver.transitions == [.any, .any])
        }
    }

    @Test("Cancellation does not schedule a pending opposite-engine transition")
    func cancelledTransitionDoesNotResumePendingSelection() async throws {
        let driver = EngineCallbackBoundaryDriver()
        let gate = EngineCallbackBoundaryGate()
        try await driver.run {
            let task = driver.startManualTransition(to: .any, gate: gate)
            await gate.waitUntilEntered()
            await driver.receive(.heart)
            task.cancel()
            gate.release()
            await driver.join()
            #expect(driver.transitions == [.any])
            #expect(driver.relay.pending == nil)
            #expect(driver.maximumActive == 1)
        }
    }

    @Test("Account changes keep the original callback scoped and unconsumed")
    func accountChangeDoesNotTurnEngineSelectionIntoAccountSelection() async throws {
        let driver = EngineCallbackBoundaryDriver()
        let gate = EngineCallbackBoundaryGate()
        let returns = PinkhaMiniAppsReturnQueue()
        let engineID = PinkhaMiniAppsEngineScope.any.rawValue
        let target = PinkhaMiniAppsReturnQueue.Target(
            requestID: UUID(), engineID: engineID, accountID: "account-A",
            spaceID: "space-A", documentID: "document-A", sceneID: driver.scene)
        try #require(returns.retain(target))
        try await driver.run {
            driver.startManualTransition(to: .any, gate: gate)
            await gate.waitUntilEntered()
            returns.suspendNavigation()
            driver.currentAccount = "account-B"
            await driver.receive(.any)
            gate.release()
            await driver.join()
            #expect(driver.currentAccount == "account-B")
            #expect(returns.nextNavigation(engineID: engineID, accountID: "account-B",
                                           spaceID: "space-A", ready: true) == nil)
            #expect(returns.nextNavigation(engineID: engineID, accountID: "account-A",
                                           spaceID: "space-A", ready: true) == target)
            #expect(returns.pending(engineID: engineID, accountID: "account-A") == [target])
        }
    }

    @Test("A cold callback waits for its scene and a released scene is not selected")
    func coldAndReleasedSceneKeepTheirNavigationBoundary() async throws {
        let driver = EngineCallbackBoundaryDriver()
        try await driver.run {
            driver.visible.remove(driver.scene)
            await driver.receive(.any)
            #expect(driver.selections.isEmpty)
            #expect(driver.relay.pending?.scene == driver.scene)
            driver.visible.insert(driver.scene)
            await driver.drain()
            await driver.join()
            #expect(driver.engine == .any)

            driver.busy = true
            await driver.receive(.heart)
            driver.relay.discard(for: driver.scene)
            driver.visible.remove(driver.scene)
            driver.busy = false
            if driver.relay.transitionFinished(succeeded: true, cancelled: false) {
                await driver.drain()
            }
            #expect(driver.transitions == [.any])
            #expect(driver.relay.pending == nil)
        }
    }

    @Test("An explicit manual choice supersedes only the pending navigation")
    func manualSelectionSupersedesTheQueuedEngineHint() async throws {
        let driver = EngineCallbackBoundaryDriver()
        let gate = EngineCallbackBoundaryGate()
        try await driver.run {
            driver.startManualTransition(to: .any, gate: gate)
            await gate.waitUntilEntered()
            await driver.receive(.heart)
            await driver.manual(.any)
            #expect(driver.relay.pending == nil)
            gate.release()
            await driver.join()
            #expect(driver.engine == .any)
            #expect(driver.transitions == [.any])
            #expect(driver.maximumActive == 1)
        }
    }
}

@MainActor
private final class EngineCallbackBoundaryGate {
    private var entered = false
    private var released = false
    private var entryWaiters: [CheckedContinuation<Void, Never>] = []
    private var releaseWaiter: CheckedContinuation<Void, Never>?

    func wait() async {
        entered = true
        let waiters = entryWaiters
        entryWaiters.removeAll()
        for waiter in waiters { waiter.resume() }
        guard !released else { return }
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            releaseWaiter = continuation
        }
    }

    func waitUntilEntered() async {
        guard !entered else { return }
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            entryWaiters.append(continuation)
        }
    }

    func release() {
        released = true
        let waiter = releaseWaiter
        releaseWaiter = nil
        waiter?.resume()
    }
}

@MainActor
private final class EngineCallbackBoundaryDriver {
    let relay = PinkhaEngineCallbackSelection()
    let scene = "callback-scene"
    var visible: Set<String> = ["callback-scene"]
    var busy = false
    var engine = PinkhaAppEngine.heart
    var currentAccount = "account-A"
    var selections: [PinkhaAppEngine] = []
    var transitions: [PinkhaAppEngine] = []
    var nextGate: EngineCallbackBoundaryGate?
    var nextSucceeds = true
    private var active = 0
    private(set) var maximumActive = 0
    private var tasks: [Task<Void, Never>] = []
    private var gates: [EngineCallbackBoundaryGate] = []

    func receive(_ selected: PinkhaAppEngine) async {
        relay.retain(selected, for: scene)
        await drain()
    }

    func drain() async {
        await relay.drain(transitionBusy: { self.busy },
                          sceneVisible: { self.visible.contains($0) },
                          select: { selected, scene in await self.transition(selected, scene: scene) })
    }

    func manual(_ selected: PinkhaAppEngine) async {
        relay.discard()
        await transition(selected, scene: scene)
    }

    @discardableResult
    func startManualTransition(to selected: PinkhaAppEngine,
                               gate: EngineCallbackBoundaryGate, succeeds: Bool = true) -> Task<Void, Never> {
        nextGate = gate
        nextSucceeds = succeeds
        gates.append(gate)
        let task = Task { await self.manual(selected) }
        tasks.append(task)
        return task
    }

    func startCallback(_ selected: PinkhaAppEngine) {
        if let nextGate { gates.append(nextGate) }
        let task = Task { await self.receive(selected) }
        tasks.append(task)
    }

    private func transition(_ selected: PinkhaAppEngine, scene: String) async {
        guard !busy, !scene.isEmpty else { return }
        selections.append(selected)
        guard selected != engine else { return }
        busy = true
        active += 1
        maximumActive = max(maximumActive, active)
        transitions.append(selected)
        let gate = nextGate
        let succeeds = nextSucceeds
        nextGate = nil
        nextSucceeds = true
        if let gate { await gate.wait() }
        if succeeds { engine = selected }
        active -= 1
        busy = false
        if relay.transitionFinished(succeeded: succeeds, cancelled: Task.isCancelled) {
            let task = Task { await self.drain() }
            tasks.append(task)
        }
    }

    func join() async {
        var index = 0
        while index < tasks.count {
            let task = tasks[index]
            index += 1
            await task.value
        }
    }

    func run(_ operation: @MainActor () async throws -> Void) async throws {
        do {
            try await operation()
            for gate in gates { gate.release() }
            await join()
        } catch {
            for gate in gates { gate.release() }
            await join()
            throw error
        }
    }
}
#endif
