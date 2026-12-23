#if PINKHA_DUAL_ENGINE_RUNTIME
import SwiftUI
import XCTest
@testable import Anytype

@MainActor
final class PinkhaEngineWindowRegistrationTests: XCTestCase {
    func testReplacementDuringCleanupPreservesWindowAndRoute() async throws {
        let windows = PinkhaEngineWindows()
        let old = windows.register("A", phase: .active)
        let other = windows.register("B", phase: .active)
        windows.anyWindow = "A"
        var next: PinkhaEngineWindows.Registration?
        var suspensions = 0

        let result = await windows.release(old, cleanup: {
            // The replacement cannot run on this actor until cleanup yields.
            await withCheckedContinuation { (resume: CheckedContinuation<Void, Never>) in
                Task { @MainActor in
                    next = windows.register("A", phase: .active)
                    windows.callbacks.retain(.heart, for: "A")
                    resume.resume()
                }
            }
        }, suspend: {
            suspensions += 1
        })
        guard case .skipped = result else { return XCTFail("Stale cleanup detached the replacement") }
        let current = try XCTUnwrap(next)
        XCTAssertNotEqual(old, current)
        XCTAssertFalse(windows.owns(old))
        XCTAssertTrue(windows.owns(current))
        XCTAssertTrue(windows.owns(other))
        XCTAssertEqual(windows.visible, ["A", "B"])
        XCTAssertEqual(windows.anyWindow, "A")
        XCTAssertEqual(suspensions, 0)

        _ = await windows.release(old, cleanup: { XCTFail("Repeated stale cleanup") },
                                  suspend: { XCTFail("Repeated stale suspension") })
        _ = await windows.release(other, cleanup: {},
                                  suspend: { XCTFail("Unrelated window suspended A") })
        XCTAssertEqual(windows.visible, ["A"])
        XCTAssertEqual(windows.anyWindow, "A")
        var routed: PinkhaEngineCallbackSelection.Selection?
        await windows.callbacks.drain(transitionBusy: { windows.switching },
                                      sceneVisible: { windows.visible.contains($0) },
                                      select: { routed = .init(engine: $0, scene: $1) })
        XCTAssertEqual(routed, PinkhaEngineCallbackSelection.Selection(engine: .heart, scene: "A"))

        windows.callbacks.retain(.any, for: "A")
        let final = await windows.release(current, cleanup: {}, suspend: {
            suspensions += 1
        })
        guard case .detached = final else { return XCTFail("Current release failed") }
        XCTAssertEqual(suspensions, 1)
        XCTAssertNil(windows.anyWindow)
        XCTAssertNil(windows.callbacks.pending)
        XCTAssertFalse(windows.owns(current))
        XCTAssertTrue(windows.visible.isEmpty)
    }

    func testReplacementClosesWhileFirstSuspensionOwnsTransition() async {
        let windows = PinkhaEngineWindows()
        let first = windows.register("A", phase: .active)
        windows.anyWindow = "A"
        var drains = 0
        var wantsForeground = false
        let result = await windows.release(first, cleanup: {}, suspend: {
            XCTAssertTrue(windows.switching)
            drains += 1
            wantsForeground = false
            guard drains == 1 else { return }
            await withCheckedContinuation { (resume: CheckedContinuation<Void, Never>) in
                Task { @MainActor in
                    let second = windows.register("A", phase: .active)
                    wantsForeground = true
                    windows.callbacks.retain(.any, for: "A")
                    let nested = await windows.release(second, cleanup: {}, suspend: {
                        XCTFail("The first drain still owns the transition")
                    })
                    XCTAssertTrue(windows.switching)
                    XCTAssertFalse(windows.owns(second))
                    XCTAssertFalse(windows.visible.contains("A"))
                    defer { resume.resume() }
                    guard case .skipped = nested else { return XCTFail("Concurrent suspension") }
                }
            }
        })
        guard case .detached = result else { return XCTFail("Orphaned association") }
        XCTAssertEqual(drains, 2)
        XCTAssertFalse(wantsForeground)
        XCTAssertFalse(windows.switching)
        XCTAssertNil(windows.anyWindow)
        XCTAssertNil(windows.callbacks.pending)
        XCTAssertTrue(windows.visible.isEmpty)
    }

    func testActivationAndCloseDuringSecondDrainRequiresFinalSuspension() async {
        await exerciseSecondDrain(then: .closed)
    }

    func testActivationAndBackgroundDuringSecondDrainKeepsLeaseButDrains() async {
        await exerciseSecondDrain(then: .background)
    }

    func testActivationDuringSecondDrainPreservesLiveReplacement() async {
        await exerciseSecondDrain(then: .active)
    }

    private enum ReplacementState { case closed, background, active }

    private func exerciseSecondDrain(then state: ReplacementState) async {
        let windows = PinkhaEngineWindows()
        let first = windows.register("A", phase: .active)
        windows.anyWindow = "A"
        var second: PinkhaEngineWindows.Registration?
        var drains = 0
        var wantsForeground = false
        let result = await windows.release(first, cleanup: {}, suspend: {
            XCTAssertTrue(windows.switching)
            drains += 1
            wantsForeground = false
            guard drains <= 2 else { return }
            await withCheckedContinuation { (resume: CheckedContinuation<Void, Never>) in
                Task { @MainActor in
                    defer { resume.resume() }
                    if drains == 1 {
                        second = windows.register("A", phase: .background)
                        return
                    }
                    guard let second else { return XCTFail("Replacement was never registered") }
                    XCTAssertTrue(windows.isBackground(second))
                    windows.updatePhase(.active, for: second)
                    wantsForeground = true
                    windows.callbacks.retain(.any, for: "A")
                    switch state {
                    case .closed:
                        let nested = await windows.release(second, cleanup: {}, suspend: {
                            XCTFail("Concurrent native suspension")
                        })
                        guard case .skipped = nested else { return XCTFail("Lost drain lock") }
                        XCTAssertFalse(windows.owns(second))
                    case .background:
                        windows.updatePhase(.background, for: second)
                    case .active:
                        break
                    }
                }
            }
        })
        XCTAssertFalse(windows.switching)
        guard let second else { return XCTFail("Missing second registration") }
        switch state {
        case .closed:
            guard case .detached = result else { return XCTFail("Closed holder retained") }
            XCTAssertEqual(drains, 3)
            XCTAssertFalse(wantsForeground)
            XCTAssertNil(windows.anyWindow)
            XCTAssertNil(windows.callbacks.pending)
            XCTAssertTrue(windows.visible.isEmpty)
        case .background, .active:
            guard case .replacedDuringSuspension = result else { return XCTFail("Live holder lost") }
            XCTAssertTrue(windows.owns(second))
            XCTAssertEqual(windows.anyWindow, "A")
            XCTAssertEqual(windows.callbacks.pending?.scene, "A")
            XCTAssertEqual(windows.isBackground(second), state == .background)
            XCTAssertEqual(drains, state == .active ? 2 : 3)
            XCTAssertEqual(wantsForeground, state == .active)
        }
    }

    func testReplacementStillCleaningUpWhenFirstDrainFinishes() async {
        let windows = PinkhaEngineWindows()
        let first = windows.register("A", phase: .active)
        windows.anyWindow = "A"
        var secondTask: Task<Void, Never>?
        var finishCleanup: CheckedContinuation<Void, Never>?
        var drains = 0
        let result = await windows.release(first, cleanup: {}, suspend: {
            drains += 1
            guard drains == 1 else { return }
            await withCheckedContinuation { (resumeFirst: CheckedContinuation<Void, Never>) in
                secondTask = Task { @MainActor in
                    let second = windows.register("A", phase: .active)
                    windows.callbacks.retain(.heart, for: "A")
                    _ = await windows.release(second, cleanup: {
                        await withCheckedContinuation { resumeSecond in
                            finishCleanup = resumeSecond
                            resumeFirst.resume()
                        }
                    }, suspend: { XCTFail("Already drained") })
                }
            }
        })
        finishCleanup?.resume()
        await secondTask?.value
        guard case .detached = result else { return XCTFail("Orphaned association") }
        XCTAssertEqual(drains, 2)
        XCTAssertFalse(windows.switching)
        XCTAssertNil(windows.anyWindow)
        XCTAssertNil(windows.callbacks.pending)
        XCTAssertTrue(windows.visible.isEmpty)
    }

    func testOldBackgroundWorkCannotFollowAReplacement() {
        let windows = PinkhaEngineWindows()
        let first = windows.register("A", phase: .background)
        XCTAssertTrue(windows.isBackground(first))
        let second = windows.register("A", phase: .active)
        windows.updatePhase(.background, for: first)
        XCTAssertFalse(windows.isBackground(first))
        XCTAssertFalse(windows.isBackground(second))
        windows.updatePhase(.background, for: second)
        XCTAssertTrue(windows.isBackground(second))
        windows.updatePhase(.active, for: second)
        XCTAssertFalse(windows.isBackground(second))
    }

    func testReplacementWhilePresentationIsDrainingKeepsAssociation() async {
        let windows = PinkhaEngineWindows()
        let old = windows.register("A", phase: .active)
        windows.anyWindow = "A"
        let result = await windows.release(old, cleanup: {}, suspend: {
            await withCheckedContinuation { (resume: CheckedContinuation<Void, Never>) in
                Task { @MainActor in
                    _ = windows.register("A", phase: .active)
                    windows.callbacks.retain(.any, for: "A")
                    resume.resume()
                }
            }
        })
        guard case .replacedDuringSuspension = result else { return XCTFail("Replacement lost") }
        XCTAssertEqual(windows.anyWindow, "A")
        XCTAssertEqual(windows.visible, ["A"])
        XCTAssertEqual(windows.callbacks.pending, PinkhaEngineCallbackSelection.Selection(engine: .any, scene: "A"))
    }
}
#endif
