import XCTest
@testable import PinkhaKit

final class PinkhaReferenceInteractionTests: XCTestCase {
    func testExternalRecognitionRemainsCancellable() throws {
        var state = PinkhaReferenceInteraction()
        XCTAssertTrue(state.canDismiss)
        let read = try XCTUnwrap(state.beginRecognition())
        XCTAssertTrue(state.isRecognizing)
        XCTAssertTrue(state.isBusy)
        XCTAssertTrue(state.canDismiss)
        XCTAssertTrue(state.cancelRecognition())
        XCTAssertFalse(state.isBusy)
        XCTAssertTrue(state.canDismiss)
        XCTAssertFalse(state.finish(read))
    }

    func testConfirmationAdmissionImmediatelyProtectsDismissal() throws {
        var state = PinkhaReferenceInteraction()
        let write = try XCTUnwrap(state.beginConfirmation())
        XCTAssertTrue(state.isConfirming)
        XCTAssertTrue(state.isBusy)
        XCTAssertFalse(state.canDismiss)
        // These events may arrive before the first Task begins executing.
        XCTAssertNil(state.beginConfirmation())
        XCTAssertNil(state.beginRecognition())
        XCTAssertFalse(state.cancelRecognition())
        XCTAssertTrue(state.isConfirming)
        XCTAssertFalse(state.canDismiss)
        XCTAssertTrue(state.finish(write))
        XCTAssertFalse(state.isBusy)
        XCTAssertTrue(state.canDismiss)
    }

    func testLateRecognitionCompletionCannotClearNewConfirmation() throws {
        var state = PinkhaReferenceInteraction()
        let read = try XCTUnwrap(state.beginRecognition())
        XCTAssertTrue(state.cancelRecognition())
        let write = try XCTUnwrap(state.beginConfirmation())
        XCTAssertFalse(state.finish(read))
        XCTAssertTrue(state.isConfirming)
        XCTAssertFalse(state.canDismiss)
        XCTAssertTrue(state.finish(write))
        XCTAssertTrue(state.canDismiss)
    }

    func testSettledConfirmationAllowsDismissalAndAnotherExplicitAction() throws {
        var state = PinkhaReferenceInteraction()
        let write = try XCTUnwrap(state.beginConfirmation())
        // The View invokes the same release after an error or cancellation.
        // This transient model cannot turn either into a saved link or a retry.
        XCTAssertTrue(state.finish(write))
        XCTAssertTrue(state.canDismiss)
        XCTAssertFalse(state.isBusy)
        XCTAssertFalse(state.isRecognizing)
        XCTAssertFalse(state.isConfirming)
        let explicitRead = try XCTUnwrap(state.beginRecognition())
        XCTAssertTrue(state.canDismiss)
        XCTAssertTrue(state.finish(explicitRead))
    }

    func testDuplicateConfirmationCompletionCannotReleaseNextOperation() throws {
        var state = PinkhaReferenceInteraction()
        let first = try XCTUnwrap(state.beginConfirmation())
        XCTAssertTrue(state.finish(first))
        let second = try XCTUnwrap(state.beginConfirmation())
        XCTAssertFalse(state.finish(first))
        XCTAssertTrue(state.isConfirming)
        XCTAssertFalse(state.canDismiss)
        XCTAssertTrue(state.finish(second))
        XCTAssertFalse(state.finish(second))
        XCTAssertFalse(state.isBusy)
        XCTAssertTrue(state.canDismiss)
    }
}
