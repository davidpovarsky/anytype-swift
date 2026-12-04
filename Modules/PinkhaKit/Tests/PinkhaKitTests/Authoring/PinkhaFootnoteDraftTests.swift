import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaFootnoteDraftTests: XCTestCase {
    func testAcknowledgedOriginalDraftClearsAndReleasesDismissal() throws {
        var draft = PinkhaFootnoteDraft(text: "הערת שׁוּלַיִם 😀")
        let request = try XCTUnwrap(draft.beginSave())
        XCTAssertTrue(draft.isSubmitting)
        XCTAssertTrue(draft.finish(request, acknowledged: true))
        XCTAssertEqual(draft.text, "")
        XCTAssertFalse(draft.isSubmitting)
    }

    func testNewTextTypedDuringSaveSurvivesPreviousAcknowledgement() throws {
        var draft = PinkhaFootnoteDraft(text: "הערה ראשונה")
        let original = try XCTUnwrap(draft.beginSave())
        let newer = "הערה חדשה — English e\u{0301} 😀"
        draft.text = newer
        XCTAssertTrue(draft.finish(original, acknowledged: true))
        XCTAssertEqual(Data(draft.text.utf8), Data(newer.utf8))
        XCTAssertFalse(draft.isSubmitting)
        let next = try XCTUnwrap(draft.beginSave())
        XCTAssertTrue(draft.finish(next, acknowledged: true))
        XCTAssertEqual(draft.text, "")
    }

    func testUncertainSaveAndFailedReadbackKeepDraftAndAllowDismissal() throws {
        let body = "טקסט שלא אומת"
        var draft = PinkhaFootnoteDraft(text: body)
        let save = try XCTUnwrap(draft.beginSave())
        XCTAssertTrue(draft.finish(save, acknowledged: false))
        XCTAssertEqual(draft.text, body)
        XCTAssertFalse(draft.isSubmitting)
        let check = try XCTUnwrap(draft.beginConfirmation())
        XCTAssertTrue(draft.isSubmitting)
        XCTAssertTrue(draft.finish(check, acknowledged: false))
        XCTAssertEqual(draft.text, body)
        XCTAssertFalse(draft.isSubmitting)
        let retryRead = try XCTUnwrap(draft.beginConfirmation())
        XCTAssertTrue(draft.finish(retryRead, acknowledged: true))
        XCTAssertEqual(draft.text, "")
    }

    func testCheckingPreviousSaveDoesNotClearANewerDraft() throws {
        var draft = PinkhaFootnoteDraft(text: "old submission")
        let save = try XCTUnwrap(draft.beginSave())
        XCTAssertTrue(draft.finish(save, acknowledged: false))
        draft.text = "new draft"
        let check = try XCTUnwrap(draft.beginConfirmation())
        draft.text += " typed during readback"
        XCTAssertTrue(draft.finish(check, acknowledged: true))
        XCTAssertEqual(draft.text, "new draft typed during readback")
        XCTAssertFalse(draft.isSubmitting)
    }

    func testConfirmationWithoutOriginalSubmissionDoesNotClearForm() throws {
        var draft = PinkhaFootnoteDraft(text: "נוסח שלא נשלח מהטופס הזה")
        let check = try XCTUnwrap(draft.beginConfirmation())
        XCTAssertTrue(draft.finish(check, acknowledged: true))
        XCTAssertEqual(draft.text, "נוסח שלא נשלח מהטופס הזה")
        XCTAssertFalse(draft.isSubmitting)
    }

    func testUnicodeEquivalentButByteDifferentDraftIsRetained() throws {
        let original = "עִיּוּן e\u{0301}"
        let changed = "עִיּוּן \u{00E9}"
        XCTAssertEqual(original, changed)
        XCTAssertNotEqual(Data(original.utf8), Data(changed.utf8))
        var draft = PinkhaFootnoteDraft(text: original)
        let request = try XCTUnwrap(draft.beginSave())
        draft.text = changed
        XCTAssertTrue(draft.finish(request, acknowledged: true))
        XCTAssertEqual(Data(draft.text.utf8), Data(changed.utf8))
    }

    func testStaleCompletionCannotClearOrReleaseAnotherSubmission() throws {
        var draft = PinkhaFootnoteDraft(text: "first")
        let first = try XCTUnwrap(draft.beginSave())
        XCTAssertTrue(draft.finish(first, acknowledged: false))
        draft.text = "second"
        let second = try XCTUnwrap(draft.beginSave())
        XCTAssertFalse(draft.finish(first, acknowledged: true))
        XCTAssertTrue(draft.isSubmitting)
        XCTAssertEqual(draft.text, "second")
        XCTAssertTrue(draft.finish(second, acknowledged: true))
        draft.text = "third"
        XCTAssertFalse(draft.finish(second, acknowledged: true))
        XCTAssertEqual(draft.text, "third")
    }

    func testSubmissionAdmissionIsSynchronousBeforeAnyTaskStarts() throws {
        var draft = PinkhaFootnoteDraft(text: "first")
        let first = try XCTUnwrap(draft.beginSave())
        draft.text = "newer"
        XCTAssertNil(draft.beginSave())
        XCTAssertNil(draft.beginConfirmation())
        XCTAssertTrue(draft.finish(first, acknowledged: false))
        let check = try XCTUnwrap(draft.beginConfirmation())
        XCTAssertNil(draft.beginSave())
        XCTAssertTrue(draft.finish(check, acknowledged: true))
        XCTAssertEqual(draft.text, "newer")
        XCTAssertFalse(draft.isSubmitting)
    }
}
