import Foundation
import XCTest
import PinkhaKit
@testable import Anytype

/// Tests the actual parent presentation slot with real original Study/Editor
/// values. No fake native writer, mounted host or save-acknowledgement hook.
final class PinkhaBlockQuestionStudyPresentationTests: XCTestCase {
    @MainActor
    func testOriginalStudyReservationPreventsConcurrentParentActions() throws {
        let state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        XCTAssertEqual(slot.studySessionID, state.id)
        XCTAssertNil(slot.beginRead())
        XCTAssertFalse(slot.present(.create))
        XCTAssertFalse(slot.present(.review(state.current.question)))
        XCTAssertFalse(slot.beginStudy(try study()))
        XCTAssertTrue(slot.ownsStudyReview(state, hidingReviewID: nil))
    }

    @MainActor
    func testPendingReadOrActualChildPreventsStudyReservation() throws {
        let state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertFalse(slot.beginStudy(state))
        XCTAssertTrue(slot.finishRead(read))
        XCTAssertTrue(slot.present(.create))
        let child = try XCTUnwrap(slot.child)
        slot.hide(child.id)
        XCTAssertFalse(slot.beginStudy(state), "A hide request is not an actual dismissal.")
        XCTAssertFalse(slot.didDismiss(UUID()))
        XCTAssertFalse(slot.beginStudy(state))
        XCTAssertTrue(slot.didDismiss(child.id))
        XCTAssertTrue(slot.beginStudy(state))
    }

    @MainActor
    func testRetiredOrBusyOriginalStudyCannotClaimAParentSlot() throws {
        var retired = try study()
        retired.retire()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertFalse(slot.beginStudy(retired))
        var checking = try study()
        _ = try XCTUnwrap(checking.begin(.edit))
        XCTAssertFalse(slot.beginStudy(checking))
        var refreshing = try study()
        _ = try XCTUnwrap(refreshing.beginRefresh())
        XCTAssertFalse(slot.beginStudy(refreshing))
        XCTAssertNil(slot.studySessionID)
    }

    @MainActor
    func testNativeModalPredicateFollowsOnlyOriginalVisibleAndDismissalLifetimes() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        XCTAssertTrue(slot.ownsStudyReview(state, hidingReviewID: nil))
        let edit = try XCTUnwrap(state.begin(.edit))
        try validate(edit, state: state)
        XCTAssertTrue(slot.ownsStudyReview(state, hidingReviewID: nil), "The visible review owns its original checking phase.")
        XCTAssertTrue(state.accept(edit))
        XCTAssertEqual(state.phase, .dismissingReview)
        XCTAssertTrue(slot.ownsStudyReview(state, hidingReviewID: nil))
        let afterDismiss = try XCTUnwrap(state.reviewDidDismiss(state.reviewID))
        XCTAssertEqual(state.phase, .checkingEditor)
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: nil),
                       "An arbitrary retained session cannot admit another host modal after actual dismissal.")
        try validate(afterDismiss, state: state)
        let editor = try XCTUnwrap(state.admitEditor(afterDismiss))
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: nil))
        XCTAssertTrue(slot.presentStudyEditor(editor, from: state))
        XCTAssertEqual(slot.child?.id, editor.id, "The exact original editor now owns the actual child slot.")
    }

    @MainActor
    func testUserHideRetainsOnlyItsMatchingPendingActualDismissal() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        let review = state.reviewID
        state.hideReview(review)
        XCTAssertEqual(state.phase, .retired)
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: nil))
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: UUID()))
        XCTAssertTrue(slot.ownsStudyReview(state, hidingReviewID: review))
        XCTAssertNil(state.reviewDidDismiss(review))
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: nil),
                       "The consumer clears its matching hide latch at actual onDismiss.")
        XCTAssertTrue(slot.finishStudy(state.id))
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: review))
    }

    @MainActor
    func testOtherSessionOrRetiredParentCannotSupplyAModalLifetime() throws {
        let state = try study()
        let other = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: state.reviewID))
        XCTAssertTrue(slot.beginStudy(state))
        XCTAssertFalse(slot.ownsStudyReview(other, hidingReviewID: other.reviewID))
        slot.retire()
        XCTAssertFalse(slot.ownsStudyReview(state, hidingReviewID: state.reviewID))
        XCTAssertFalse(slot.finishStudy(state.id))
        XCTAssertNil(slot.studySessionID)
    }

    @MainActor
    func testEditorRequiresActualOriginalDismissalAndSecondValidatedTicket() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        let request = try XCTUnwrap(state.begin(.edit))
        try validate(request, state: state)
        XCTAssertTrue(state.accept(request))
        state.hideReview(state.reviewID)
        XCTAssertNil(state.admitEditor(request), "A binding write does not admit an editor.")
        XCTAssertNil(state.reviewDidDismiss(UUID()))
        XCTAssertNil(state.editor)
        let afterDismiss = try XCTUnwrap(state.reviewDidDismiss(state.reviewID))
        try validate(afterDismiss, state: state)
        let editor = try XCTUnwrap(state.admitEditor(afterDismiss))
        XCTAssertTrue(slot.presentStudyEditor(editor, from: state))
        XCTAssertFalse(slot.presentStudyEditor(editor, from: state), "The same callback cannot present twice.")
        XCTAssertEqual(slot.child?.id, editor.id)
    }

    @MainActor
    func testEditorFromAnotherOriginalSessionCannotBorrowThisReservation() throws {
        var first = try study()
        var second = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(first))
        let otherEditor = try originalEditor(&second)
        XCTAssertFalse(slot.presentStudyEditor(otherEditor, from: second))
        let expected = try originalEditor(&first)
        XCTAssertFalse(slot.presentStudyEditor(otherEditor, from: first))
        XCTAssertTrue(slot.presentStudyEditor(expected, from: first))
    }

    @MainActor
    func testActualEditorDismissalPreservesOriginalCohortAndWaitsForFreshRead() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        let memberIDs = state.entries.map(\.id)
        let editor = try originalEditor(&state)
        XCTAssertTrue(slot.presentStudyEditor(editor, from: state))
        slot.hide(editor.id)
        XCTAssertFalse(slot.finishStudy(state.id))
        XCTAssertNil(slot.beginRead())
        XCTAssertFalse(slot.didDismiss(UUID()))
        XCTAssertTrue(slot.didDismiss(editor.id))
        let refresh = try XCTUnwrap(state.editorDidDismiss(editor.id))
        XCTAssertEqual(state.phase, .refreshing)
        XCTAssertEqual(slot.studySessionID, state.id)
        XCTAssertNil(slot.beginRead(), "The parent cannot race the original hidden refresh.")
        XCTAssertFalse(slot.presentStudyEditor(editor, from: state))
        var question = state.current.question
        question.resolution = "תירוץ שנקרא מהמאגר המקורי"
        XCTAssertTrue(try state.complete(refresh, questions: [question], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(state.entries.map(\.id), memberIDs)
        XCTAssertEqual(state.current.question.resolution, question.resolution)
        XCTAssertTrue(slot.ownsStudyReview(state, hidingReviewID: nil))
    }

    @MainActor
    func testOldEditorTokenCannotReopenAfterANewerOriginalReadAndEdit() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        let old = try originalEditor(&state)
        XCTAssertTrue(slot.presentStudyEditor(old, from: state))
        XCTAssertTrue(slot.didDismiss(old.id))
        let refresh = try XCTUnwrap(state.editorDidDismiss(old.id))
        var changed = state.current.question
        changed.text = "נוסח חדש שהתקבל בקריאה"
        XCTAssertTrue(try state.complete(refresh, questions: [changed], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        let current = try originalEditor(&state)
        XCTAssertNotEqual(old.id, current.id)
        XCTAssertFalse(slot.presentStudyEditor(old, from: state))
        XCTAssertTrue(slot.presentStudyEditor(current, from: state))
        guard case .edit(let expected) = try XCTUnwrap(slot.child).destination else {
            return XCTFail("The original expected edit payload must be retained.")
        }
        XCTAssertEqual(expected, changed)
    }

    @MainActor
    func testParentRetirementRejectsLateOriginalEditorAndDismissal() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        let editor = try originalEditor(&state)
        slot.retire()
        XCTAssertFalse(slot.presentStudyEditor(editor, from: state))
        XCTAssertFalse(slot.didDismiss(editor.id))
        XCTAssertFalse(slot.finishStudy(state.id))
        XCTAssertNil(slot.beginRead())
        XCTAssertFalse(slot.present(.create))
        XCTAssertTrue(slot.isRetired)
    }

    @MainActor
    func testWrongStudyCompletionAndVisibleEditorCannotReleaseTheReservation() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        XCTAssertFalse(slot.finishStudy(UUID()))
        let editor = try originalEditor(&state)
        XCTAssertTrue(slot.presentStudyEditor(editor, from: state))
        XCTAssertFalse(slot.finishStudy(state.id))
        slot.hide(editor.id)
        XCTAssertFalse(slot.finishStudy(state.id))
        XCTAssertEqual(slot.studySessionID, state.id)
        XCTAssertEqual(slot.child?.id, editor.id)
    }

    @MainActor
    func testOldActualChildDismissalCannotAffectTheNextStudyEditor() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        let first = try originalEditor(&state)
        XCTAssertTrue(slot.presentStudyEditor(first, from: state))
        XCTAssertTrue(slot.didDismiss(first.id))
        let refresh = try XCTUnwrap(state.editorDidDismiss(first.id))
        XCTAssertTrue(try state.complete(refresh, questions: state.entries.map(\.question),
            snapshotID: UUID(), spaceID: "space", objectID: "document"))
        let next = try originalEditor(&state)
        XCTAssertTrue(slot.presentStudyEditor(next, from: state))
        slot.hide(first.id)
        XCTAssertFalse(slot.didDismiss(first.id))
        XCTAssertEqual(slot.presentedChild?.id, next.id)
        XCTAssertEqual(slot.studySessionID, state.id)
    }

    @MainActor
    func testClosedOriginalStudyReturnsTheExistingOrdinaryPresentationFlow() throws {
        var state = try study()
        var slot = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(slot.beginStudy(state))
        let reviewID = state.reviewID
        state.hideReview(reviewID)
        XCTAssertNil(state.reviewDidDismiss(reviewID))
        XCTAssertTrue(slot.finishStudy(state.id))
        XCTAssertFalse(slot.finishStudy(state.id))
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertTrue(slot.finishRead(read))
        XCTAssertTrue(slot.present(.create))
        let child = try XCTUnwrap(slot.child)
        slot.hide(child.id)
        XCTAssertTrue(slot.didDismiss(child.id))
        XCTAssertNil(slot.child)
    }

    @MainActor
    private func study() throws -> PinkhaResearchQuestionStudy {
        let date = Date(timeIntervalSince1970: 1_700_000_000)
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "document", blockID: "selected",
            text: "קושיה מלאה e\u{0301}", kind: .unfinishedAnswer, state: .resolved,
            resolution: "תירוץ מקורי \u{00e9}", createdAt: date, updatedAt: date.addingTimeInterval(1))
        let scope = try PinkhaResearchBlockQuestions.Scope(spaceID: "space", objectID: "document", blockID: "selected")
        let old = try PinkhaResearchBlockQuestions(scope: scope, questions: [question], snapshotID: UUID())
        let request = try old.prepareStudy()
        return try PinkhaResearchBlockQuestions(scope: scope, questions: [question], snapshotID: UUID()).study(for: request)
    }

    /// These are the real production state transitions and payload validators,
    /// not a claim that a native read, UIKit dismissal or save ran in this test.
    @MainActor
    private func originalEditor(_ state: inout PinkhaResearchQuestionStudy) throws -> PinkhaResearchQuestionStudy.Editor {
        let request = try XCTUnwrap(state.begin(.edit))
        try validate(request, state: state)
        XCTAssertTrue(state.accept(request))
        let afterDismiss = try XCTUnwrap(state.reviewDidDismiss(state.reviewID))
        try validate(afterDismiss, state: state)
        return try XCTUnwrap(state.admitEditor(afterDismiss))
    }

    @MainActor
    private func validate(_ action: PinkhaResearchQuestionStudy.Action, state: PinkhaResearchQuestionStudy) throws {
        try action.validate(questions: state.entries.map(\.question), spaceID: "space", objectID: "document")
    }
}
