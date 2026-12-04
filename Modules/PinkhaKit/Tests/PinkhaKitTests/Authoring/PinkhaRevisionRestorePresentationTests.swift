import Foundation
import XCTest
@testable import PinkhaKit

/// Exercises the exact transient state used by the real History View. Held
/// completions model timing only; they are not a native owner/history service
/// and establish no original restore, persistence, Undo or mounted acceptance.
final class PinkhaRevisionRestorePresentationTests: XCTestCase {
    private typealias Presentation = PinkhaRevisionRestorePresentation

    func testPreparedPlanKeepsExactNativeIDsAndRejectsAnotherTarget() throws {
        let composed = "revision-\u{00E9}"
        let decomposed = "revision-e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))

        var value = Presentation()
        XCTAssertNil(value.beginPreparation(targetID: ""))
        let preparation = try XCTUnwrap(value.beginPreparation(targetID: decomposed))
        XCTAssertTrue(value.isPreparing)
        XCTAssertFalse(value.acceptPrepared(preparation, targetID: composed, currentID: "current"))
        XCTAssertFalse(value.acceptPrepared(preparation, targetID: decomposed, currentID: ""))
        XCTAssertTrue(value.acceptPrepared(preparation, targetID: decomposed, currentID: composed))
        let plan = try XCTUnwrap(value.plan)
        XCTAssertTrue(plan.matches(targetID: decomposed, currentID: composed))
        XCTAssertFalse(plan.matches(targetID: composed, currentID: decomposed))
        XCTAssertEqual(Data(plan.targetID.utf8), Data(decomposed.utf8))
        XCTAssertTrue(value.isConfirmationPresented)
        XCTAssertNil(value.beginPreparation(targetID: "replacement"))
        XCTAssertNil(value.outcome)
    }

    func testRetiredPreparationCannotShowAnObsoleteConfirmation() throws {
        var value = Presentation()
        let old = try XCTUnwrap(value.beginPreparation(targetID: "old-target"))
        XCTAssertTrue(value.retirePreparation())
        let fresh = try XCTUnwrap(value.beginPreparation(targetID: "fresh-target"))
        XCTAssertFalse(value.acceptPrepared(old, targetID: "old-target", currentID: "old-current"))
        XCTAssertFalse(value.failPreparation(old))
        XCTAssertTrue(value.isPreparing)
        XCTAssertTrue(value.acceptPrepared(fresh, targetID: "fresh-target", currentID: "fresh-current"))
        XCTAssertTrue(value.cancelConfirmation())
        XCTAssertFalse(value.isConfirmationPresented)
        XCTAssertNil(value.beginRestoration())
        XCTAssertFalse(value.acceptPrepared(fresh, targetID: "fresh-target", currentID: "fresh-current"))
    }

    func testActiveRequestFreezesConsentAndCannotBeDismissedOrDuplicated() throws {
        var value = Presentation()
        let request = try prepareAndBegin(&value)
        XCTAssertTrue(value.isRestoring)
        XCTAssertFalse(value.isConfirmationPresented)
        XCTAssertFalse(value.cancelConfirmation())
        XCTAssertFalse(value.retirePreparation())
        XCTAssertNil(value.beginRestoration())
        XCTAssertNil(value.beginPreparation(targetID: "another"))
        XCTAssertFalse(value.acknowledge(request), "A scheduled Task is not an original acknowledgement")
        XCTAssertTrue(value.markOriginalOperationStarted(request))
        XCTAssertFalse(value.markOriginalOperationStarted(request))
        XCTAssertEqual(value.plan, request.plan)
        XCTAssertTrue(value.acknowledge(request))
        XCTAssertEqual(value.outcome, .acknowledged)
        XCTAssertFalse(value.isRestoring)
        XCTAssertNil(value.beginRestoration(), "A settled request cannot automatically be repeated")
    }

    @MainActor
    func testHeldOriginalFailureAndCancellationKeepAnUnconfirmedExactPlan() async throws {
        let errors: [any Error] = [Failure.readback, CancellationError()]
        for error in errors {
            let box = Box()
            let request = try prepareAndBegin(&box.value)
            let gate = HeldResult()
            let operation = Task { @MainActor in
                do {
                    guard box.value.markOriginalOperationStarted(request) else { return false }
                    try await gate.receive()
                    return box.value.acknowledge(request)
                } catch {
                    return box.value.fail(request)
                }
            }
            await gate.waitUntilEntered()
            XCTAssertTrue(box.value.isRestoring)
            XCTAssertFalse(box.value.retirePreparation())
            XCTAssertNil(box.value.beginRestoration())
            gate.finish(.failure(error))
            let settled = await operation.value
            XCTAssertTrue(settled)
            XCTAssertEqual(gate.calls, 1)
            XCTAssertEqual(box.value.outcome, .unconfirmed)
            XCTAssertEqual(box.value.plan, request.plan)
            XCTAssertFalse(box.value.isRestoring)
            XCTAssertTrue(box.value.retirePreparation())
            XCTAssertEqual(box.value.plan, request.plan, "Settled uncertainty remains visible")
            XCTAssertNil(box.value.beginRestoration(), "Retry requires a new real plan and consent")
        }
    }

    @MainActor
    func testActualAcknowledgementSurvivesAnAlreadyCancelledConsumerTask() async throws {
        let box = Box()
        let request = try prepareAndBegin(&box.value)
        let gate = HeldResult()
        let operation = Task { @MainActor in
            guard box.value.markOriginalOperationStarted(request) else { return false }
            try await gate.receive()
            XCTAssertTrue(Task.isCancelled)
            return box.value.acknowledge(request)
        }
        await gate.waitUntilEntered()
        operation.cancel()
        XCTAssertFalse(box.value.retirePreparation())
        gate.finish(.success(()))
        let acknowledged = try await operation.value
        XCTAssertTrue(acknowledged)
        XCTAssertEqual(box.value.outcome, .acknowledged)
        XCTAssertFalse(box.value.fail(request))
        XCTAssertEqual(box.value.outcome, .acknowledged)
    }

    func testPreCallFailureIsNotStartedAndOldCompletionCannotSettleANewAttempt() throws {
        var value = Presentation()
        let old = try prepareAndBegin(&value)
        XCTAssertTrue(value.fail(old))
        XCTAssertEqual(value.outcome, .notStarted)
        XCTAssertEqual(value.plan, old.plan)
        XCTAssertNil(value.beginRestoration())

        let preparation = try XCTUnwrap(value.beginPreparation(targetID: "new-target"))
        XCTAssertNil(value.outcome)
        XCTAssertFalse(value.acknowledge(old))
        XCTAssertTrue(value.acceptPrepared(preparation, targetID: "new-target", currentID: "new-current"))
        let fresh = try XCTUnwrap(value.beginRestoration())
        XCTAssertNotEqual(old, fresh)
        XCTAssertTrue(value.markOriginalOperationStarted(fresh))
        XCTAssertFalse(value.fail(old))
        XCTAssertFalse(value.acknowledge(old))
        XCTAssertTrue(value.isRestoring)
        XCTAssertTrue(value.acknowledge(fresh))
        XCTAssertEqual(value.plan, fresh.plan)
        XCTAssertEqual(value.outcome, .acknowledged)
    }

    private func prepareAndBegin(_ value: inout Presentation) throws -> Presentation.Request {
        let preparation = try XCTUnwrap(value.beginPreparation(targetID: "target-e\u{0301}"))
        XCTAssertTrue(value.acceptPrepared(preparation, targetID: "target-e\u{0301}", currentID: "current-\u{00E9}"))
        return try XCTUnwrap(value.beginRestoration())
    }

    private enum Failure: Error { case readback }

    @MainActor
    private final class Box {
        var value = Presentation()
    }

    @MainActor
    private final class HeldResult {
        private var continuation: CheckedContinuation<Void, Error>?
        private var entryWaiters: [CheckedContinuation<Void, Never>] = []
        private var entered = false
        private(set) var calls = 0

        func receive() async throws {
            calls += 1
            try await withCheckedThrowingContinuation { continuation in
                self.continuation = continuation
                entered = true
                let waiters = entryWaiters
                entryWaiters = []
                for waiter in waiters { waiter.resume() }
            }
        }

        func waitUntilEntered() async {
            if entered { return }
            await withCheckedContinuation { entryWaiters.append($0) }
        }

        func finish(_ result: Result<Void, Error>) {
            let pending = continuation
            continuation = nil
            pending?.resume(with: result)
        }
    }
}
