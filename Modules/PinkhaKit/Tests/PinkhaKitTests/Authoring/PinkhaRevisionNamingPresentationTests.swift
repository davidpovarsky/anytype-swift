import Foundation
import XCTest
@testable import PinkhaKit

/// The exact transient state used by the real naming form. Held results model
/// only asynchronous completion timing; they are not native owners, history
/// producers, persisted bookmarks or evidence of an App/native mutation.
final class PinkhaRevisionNamingPresentationTests: XCTestCase {
    private typealias Presentation = PinkhaRevisionNamingPresentation

    func testCurrentAndNativeTargetsKeepExactIdentityAndNeverReplaceAnExistingDraft() throws {
        let composed = Presentation.Target.revision("version-\u{00E9}")
        let decomposed = Presentation.Target.revision("version-e\u{0301}")
        XCTAssertNotEqual(composed, decomposed)
        XCTAssertEqual(Set([.current, composed, decomposed]).count, 3)

        var value = Presentation()
        XCTAssertFalse(value.present(.revision("")))
        XCTAssertFalse(value.present(.revision(String(repeating: "x", count: 1_025))))
        XCTAssertTrue(value.present(composed))
        XCTAssertTrue(value.updateName("לפני שינוי המהלך"))
        XCTAssertFalse(value.present(decomposed))
        XCTAssertEqual(value.target, composed)
        XCTAssertEqual(value.name, "לפני שינוי המהלך")
        let request = try XCTUnwrap(value.begin())
        XCTAssertEqual(request.target, composed)
        XCTAssertFalse(value.present(.current))
        XCTAssertEqual(value.target, composed)
    }

    @MainActor
    func testHeldFailureRetainsExactTargetAndUserTextWithoutAnotherSubmission() async throws {
        let box = Box()
        let target = Presentation.Target.revision("original-e\u{0301}")
        let text = "  לפני שִׁנּוּי 😀\n"
        XCTAssertTrue(box.value.present(target))
        XCTAssertTrue(box.value.updateName(text))
        let request = try XCTUnwrap(box.value.begin())
        let gate = HeldResult()
        let operation = Task { @MainActor in
            do {
                try await gate.receive()
                return box.value.complete(request)
            } catch {
                return box.value.fail(request)
            }
        }
        await gate.waitUntilEntered()
        XCTAssertTrue(box.value.isSubmitting)
        XCTAssertFalse(box.value.updateName("replacement"))
        XCTAssertFalse(box.value.dismiss())
        XCTAssertNil(box.value.begin())
        XCTAssertEqual(gate.calls, 1)
        gate.finish(.failure(Failure.readback))
        let didFail = await operation.value
        XCTAssertTrue(didFail)
        XCTAssertFalse(box.value.isSubmitting)
        XCTAssertTrue(box.value.isPresented)
        XCTAssertTrue(box.value.hasFailedAcknowledgement)
        XCTAssertEqual(box.value.target, target)
        XCTAssertEqual(Data(box.value.name.utf8), Data(text.utf8))
        XCTAssertEqual(Data(request.name.utf8), Data(text.utf8))
        XCTAssertEqual(gate.calls, 1, "A failed acknowledgement never schedules a retry")
    }

    @MainActor
    func testReturnedOriginalAcknowledgementCompletesOnceDespiteLaterCancellation() async throws {
        let box = Box()
        XCTAssertTrue(box.value.present(.current))
        XCTAssertTrue(box.value.updateName("מהדורה לפני עריכה"))
        let request = try XCTUnwrap(box.value.begin())
        let gate = HeldResult()
        let operation = Task { @MainActor in
            try await gate.receive()
            return box.value.complete(request)
        }
        await gate.waitUntilEntered()
        operation.cancel()
        // The held operation returns normally, as an already acknowledged
        // original call can do after cancellation. The actual UI uses this
        // same completion boundary without a post-return cancellation check.
        gate.finish(.success(()))
        let didComplete = try await operation.value
        XCTAssertTrue(didComplete)
        XCTAssertFalse(box.value.isSubmitting)
        XCTAssertFalse(box.value.isPresented)
        XCTAssertEqual(box.value.name, "")
        XCTAssertFalse(box.value.complete(request))
        XCTAssertFalse(box.value.fail(request))
        XCTAssertEqual(gate.calls, 1)
    }

    func testOriginalTrimAndCharacterLimitDoNotRewriteTheCapturedName() throws {
        var value = Presentation()
        XCTAssertTrue(value.present(.current))
        for name in ["", " \t\n", String(repeating: "א", count: 121)] {
            XCTAssertTrue(value.updateName(name))
            XCTAssertFalse(value.canSubmit)
            XCTAssertNil(value.begin())
        }
        let text = " \t" + String(repeating: "e\u{0301}", count: 120) + "\n"
        XCTAssertEqual(text.trimmingCharacters(in: .whitespacesAndNewlines).count, 120)
        XCTAssertTrue(value.updateName(text))
        XCTAssertTrue(value.canSubmit)
        let request = try XCTUnwrap(value.begin())
        XCTAssertEqual(Data(request.name.utf8), Data(text.utf8))
        XCTAssertEqual(request.target, .current)
        XCTAssertFalse(value.canSubmit)
        XCTAssertEqual(Data(value.name.utf8), Data(text.utf8))
    }

    func testOldResultsCannotDiscardAnotherDraftOrSettleAnExplicitNewAttempt() throws {
        var value = Presentation()
        XCTAssertTrue(value.present(.revision("first")))
        XCTAssertTrue(value.updateName("first name"))
        let first = try XCTUnwrap(value.begin())
        XCTAssertTrue(value.fail(first))
        XCTAssertTrue(value.dismiss())

        XCTAssertTrue(value.present(.revision("second")))
        XCTAssertTrue(value.updateName("second name"))
        XCTAssertFalse(value.complete(first))
        XCTAssertFalse(value.fail(first))
        XCTAssertEqual(value.target, .revision("second"))
        XCTAssertEqual(value.name, "second name")
        let second = try XCTUnwrap(value.begin())
        XCTAssertNotEqual(first, second)
        XCTAssertFalse(value.complete(first))
        XCTAssertTrue(value.fail(second))
        XCTAssertEqual(value.name, "second name")
        XCTAssertTrue(value.updateName("edited after the failure"))
        let manual = try XCTUnwrap(value.begin())
        XCTAssertFalse(value.fail(second))
        XCTAssertFalse(value.complete(second))
        XCTAssertTrue(value.isSubmitting)
        XCTAssertEqual(manual.name, "edited after the failure")
        XCTAssertTrue(value.complete(manual))
        XCTAssertFalse(value.isPresented)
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
