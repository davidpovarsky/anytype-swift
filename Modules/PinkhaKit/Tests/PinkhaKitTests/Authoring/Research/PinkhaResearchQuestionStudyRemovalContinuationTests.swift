import Foundation
import XCTest
@testable import PinkhaKit

/// Exercises the original Study and confirmed-removal boundaries. No replacement
/// repository or native write owner is introduced by this fixture.
final class PinkhaResearchQuestionStudyRemovalContinuationTests: XCTestCase {
    private typealias Study = PinkhaResearchQuestionStudy

    private func question(_ number: Int, text: String? = nil, resolution: String = "",
                          space: String = "space") throws -> PinkhaOpenQuestion {
        try .init(id: UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", number))!,
                  spaceID: space, objectID: "document", blockID: "block-\(number)",
                  text: text ?? "קושיה \(number) — Question", resolution: resolution,
                  createdAt: Date(timeIntervalSince1970: 100 + Double(number)))
    }

    private func study(_ questions: [PinkhaOpenQuestion], snapshot: UUID = UUID(),
                       at questionID: UUID? = nil) throws -> Study {
        try .init(questions: questions, spaceID: "space", objectID: "document",
                  snapshotID: snapshot, startingAt: questionID)
    }

    @MainActor
    func testAcknowledgedRemovalKeepsVisibleCapturedSetUntilAuthorizedRefresh() async throws {
        let text = String(repeating: "מַדּוּעַ? אבג — English 123\n", count: 96)
        let a = try question(1, text: text, resolution: "התירוץ האחרון המלא")
        let b = try question(2), extra = try question(3)
        var value = try study([a, b])
        let entry = value.current, card = value.reviewContentID
        let presentation = value.reviewID, snapshot = value.snapshotID
        let removal = PinkhaResearchQuestionRemoval()
        let confirmed = try PinkhaResearchQuestionRemoval.Request(question: a)
        XCTAssertTrue(removal.begin(confirmed))
        XCTAssertTrue(removal.confirm(confirmed))
        let acknowledged = await removal.perform(confirmed) { request in
            _ = try request.validatedQuestion(in: [a, b], spaceID: "space", objectID: "document")
        }
        XCTAssertTrue(acknowledged)
        guard acknowledged else { return }

        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: entry, from: card))
        XCTAssertEqual(value.phase, .refreshing)
        XCTAssertTrue(value.needsRefresh)
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertEqual(value.reviewID, presentation)
        XCTAssertNotEqual(value.reviewContentID, card)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
        XCTAssertEqual(value.index, 0)
        XCTAssertEqual(value.snapshotID, snapshot)
        XCTAssertEqual(value.current, entry)
        XCTAssertFalse(value.current.isMissing)
        XCTAssertNil(value.begin(.next))
        XCTAssertNil(value.begin(.edit))

        XCTAssertTrue(try value.complete(read, questions: [b, extra], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
        XCTAssertEqual(value.index, 0)
        XCTAssertTrue(value.current.isMissing)
        XCTAssertEqual(Data(value.current.question.text.utf8), Data(text.utf8))
        XCTAssertEqual(value.current.question.resolution, a.resolution)
        XCTAssertNil(value.begin(.open))
        XCTAssertNil(value.begin(.edit))
        let next = try XCTUnwrap(value.begin(.next))
        try next.validate(questions: [b, extra], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(next))
        XCTAssertEqual(value.current.id, b.id)
    }

    func testRefreshAcceptsActualRecreatedPayloadWithoutAssumingAbsenceOrAdvancing() throws {
        let a = try question(1), b = try question(2)
        var value = try study([b, a], at: a.id)
        let old = value.current
        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: old, from: value.reviewContentID))
        var recreated = a
        recreated.text = "קושיה שנמצאה מחדש בקריאה המורשית"
        recreated.resolution = "תירוץ מעודכן"
        recreated.state = .resolved
        recreated.kind = .proofToCheck
        recreated.updatedAt.addTimeInterval(9)
        let snapshot = UUID()
        XCTAssertTrue(try value.complete(read, questions: [recreated, b, question(3)], snapshotID: snapshot,
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.entries.map(\.id), [b.id, a.id])
        XCTAssertEqual(value.index, 1)
        XCTAssertFalse(value.current.isMissing)
        XCTAssertEqual(value.current.question, recreated)
        XCTAssertEqual(value.current.input.questionSnapshotID, snapshot)
        XCTAssertEqual(value.missingCount, 0)
        XCTAssertFalse(value.needsRefresh)
        let open = try XCTUnwrap(value.begin(.open))
        XCTAssertThrowsError(try open.validate(questions: [a, b], spaceID: "space", objectID: "document"))
        try open.validate(questions: [recreated, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(open))
    }

    func testContinuationRejectsDifferentEntryPayloadSnapshotCardAndMissingRow() throws {
        let a = try question(1, text: "\u{00e9} אבג"), b = try question(2)
        var value = try study([a, b])
        let card = value.reviewContentID, original = value.entries
        XCTAssertNil(value.beginRefreshAfterRemoval(of: value.entries[1], from: card))
        XCTAssertNil(value.beginRefreshAfterRemoval(of: value.current, from: UUID()))

        var normalized = a
        normalized.text = "e\u{0301} אבג"
        XCTAssertEqual(normalized.text, a.text)
        XCTAssertNotEqual(Data(normalized.text.utf8), Data(a.text.utf8))
        let changedPayload = try study([normalized, b], snapshot: value.snapshotID)
        let otherSnapshot = try study([a, b])
        XCTAssertNil(value.beginRefreshAfterRemoval(of: changedPayload.current, from: card))
        XCTAssertNil(value.beginRefreshAfterRemoval(of: otherSnapshot.current, from: card))
        XCTAssertEqual(value.entries, original)
        XCTAssertEqual(value.reviewContentID, card)
        XCTAssertEqual(value.phase, .reviewing)
        XCTAssertFalse(value.needsRefresh)

        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: value.current, from: card))
        XCTAssertTrue(try value.complete(read, questions: [b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.current.isMissing)
        XCTAssertNil(value.beginRefreshAfterRemoval(of: value.current, from: value.reviewContentID))
        XCTAssertEqual(value.phase, .reviewing)
    }

    func testOldCardAndDuplicateAcknowledgementCannotStartAnotherRefresh() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let old = value.current, card = value.reviewContentID
        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: old, from: card))
        let currentCard = value.reviewContentID
        XCTAssertNil(value.beginRefreshAfterRemoval(of: old, from: card))
        XCTAssertNil(value.beginRefreshAfterRemoval(of: old, from: currentCard))
        XCTAssertNil(value.beginNavigationIndex())
        XCTAssertTrue(try value.complete(read, questions: [a, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertNil(value.beginRefreshAfterRemoval(of: old, from: currentCard))
        XCTAssertNil(value.beginRefreshAfterRemoval(of: value.current, from: card))
        XCTAssertFalse(try value.complete(read, questions: [], snapshotID: UUID(),
                                          spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.reviewContentID, currentCard)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])

        let index = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertNil(value.beginRefreshAfterRemoval(of: value.current, from: value.reviewContentID))
        XCTAssertTrue(value.invalidateNavigationIndex(index))
        XCTAssertNil(value.beginRefreshAfterRemoval(of: old, from: card))
    }

    func testClosingDuringRemovalRefreshRetiresLateSuccessAndFailure() throws {
        let a = try question(1), b = try question(2)
        for bindingClosesFirst in [true, false] {
            var value = try study([a, b])
            let presentation = value.reviewID
            let entry = value.current, card = value.reviewContentID
            let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: entry, from: card))
            if bindingClosesFirst { value.hideReview(presentation) }
            XCTAssertNil(value.reviewDidDismiss(presentation))
            XCTAssertEqual(value.phase, .retired)
            XCTAssertNil(value.visibleReviewID)
            XCTAssertFalse(try value.complete(read, questions: [b], snapshotID: UUID(),
                                              spaceID: "space", objectID: "document"))
            XCTAssertFalse(value.fail(read))
            XCTAssertNil(value.beginRefreshAfterRemoval(of: entry, from: card))
            XCTAssertNil(value.beginRefresh())
            XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
            XCTAssertEqual(value.current, entry)
            XCTAssertNil(value.visibleReviewID)
        }
    }

    func testFailedRereadKeepsContextAndRequiresExplicitRefreshBeforeActions() throws {
        let a = try question(1, resolution: "התירוץ שנקרא לפני ההסרה"), b = try question(2)
        var value = try study([a, b])
        let presentation = value.reviewID, entry = value.current, card = value.reviewContentID
        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: entry, from: card))
        XCTAssertTrue(value.fail(read))
        XCTAssertEqual(value.phase, .reviewing)
        XCTAssertTrue(value.needsRefresh)
        XCTAssertEqual(value.current, entry)
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertNil(value.begin(.next))
        XCTAssertNil(value.begin(.open))
        XCTAssertNil(value.begin(.edit))
        XCTAssertNil(value.beginNavigationIndex())
        XCTAssertNil(value.beginRefreshAfterRemoval(of: entry, from: card))
        XCTAssertFalse(value.fail(read))
        let retry = try XCTUnwrap(value.beginRefresh())
        XCTAssertFalse(try value.complete(read, questions: [a, b], snapshotID: UUID(),
                                          spaceID: "space", objectID: "document"))
        XCTAssertTrue(try value.complete(retry, questions: [b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.current.isMissing)
        XCTAssertFalse(value.needsRefresh)
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertEqual(value.current.question.resolution, a.resolution)
    }

    func testInvalidHiddenRowsScopeAndSnapshotCannotPartiallyPublishRefresh() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let original = value.entries, snapshot = value.snapshotID, presentation = value.reviewID
        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: value.current, from: value.reviewContentID))
        var changed = a
        changed.text = "אין לפרסם חלק מתוצאה שגויה"
        let foreign = try question(2, space: "other")
        XCTAssertThrowsError(try value.complete(read, questions: [changed, b, b], snapshotID: UUID(),
                                               spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try value.complete(read, questions: [changed, foreign], snapshotID: UUID(),
                                               spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try value.complete(read, questions: [changed, b], snapshotID: snapshot,
                                               spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try value.complete(read, questions: [changed, b], snapshotID: UUID(),
                                               spaceID: "other", objectID: "document"))
        XCTAssertEqual(value.entries, original)
        XCTAssertEqual(value.snapshotID, snapshot)
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertEqual(value.phase, .refreshing)
        XCTAssertTrue(value.needsRefresh)
        XCTAssertTrue(value.fail(read))
        XCTAssertEqual(value.current.question, a)
    }

    @MainActor
    func testUnconfirmedFailedAndPreDispatchCancelledRemovalDoNotContinue() async throws {
        let a = try question(1), b = try question(2)
        for mode in ["unconfirmed", "failed", "cancelled"] {
            var value = try study([a, b])
            let entry = value.current, card = value.reviewContentID, presentation = value.reviewID
            let removal = PinkhaResearchQuestionRemoval()
            let request = try PinkhaResearchQuestionRemoval.Request(question: a)
            let calls = QuestionStudyRemovalContinuationCalls()
            XCTAssertTrue(removal.begin(request))
            let acknowledged: Bool
            if mode == "unconfirmed" {
                removal.cancelConfirmation()
                acknowledged = await removal.perform(request) { _ in calls.value += 1 }
            } else if mode == "failed" {
                XCTAssertTrue(removal.confirm(request))
                acknowledged = await removal.perform(request) { _ in
                    calls.value += 1
                    throw QuestionStudyRemovalContinuationFailure()
                }
            } else {
                XCTAssertTrue(removal.confirm(request))
                let operation = Task { @MainActor in
                    withUnsafeCurrentTask { $0?.cancel() }
                    return await removal.perform(request) { _ in calls.value += 1 }
                }
                acknowledged = await operation.value
            }
            if acknowledged { _ = value.beginRefreshAfterRemoval(of: entry, from: card) }
            XCTAssertFalse(acknowledged)
            XCTAssertEqual(calls.value, mode == "failed" ? 1 : 0)
            XCTAssertEqual(value.phase, .reviewing)
            XCTAssertFalse(value.needsRefresh)
            XCTAssertEqual(value.current, entry)
            XCTAssertEqual(value.reviewContentID, card)
            XCTAssertEqual(value.visibleReviewID, presentation)
            XCTAssertNil(value.editor)
        }
    }

    @MainActor
    func testCancellationAfterOriginalAcknowledgementStillContinuesExactlyOnce() async throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let entry = value.current, card = value.reviewContentID
        let removal = PinkhaResearchQuestionRemoval()
        let request = try PinkhaResearchQuestionRemoval.Request(question: a)
        let calls = QuestionStudyRemovalContinuationCalls()
        XCTAssertTrue(removal.begin(request))
        XCTAssertTrue(removal.confirm(request))
        let operation = Task { @MainActor in
            await removal.perform(request) { expected in
                calls.value += 1
                _ = try expected.validatedQuestion(in: [a, b], spaceID: "space", objectID: "document")
                // The original acknowledgement has arrived before cancellation.
                withUnsafeCurrentTask { $0?.cancel() }
            }
        }
        let acknowledged = await operation.value
        XCTAssertTrue(acknowledged)
        XCTAssertEqual(removal.phase, .succeeded)
        XCTAssertEqual(calls.value, 1)
        guard acknowledged else { return }
        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: entry, from: card))
        XCTAssertNil(value.beginRefreshAfterRemoval(of: entry, from: card))
        let duplicate = await removal.perform(request) { _ in calls.value += 1 }
        XCTAssertFalse(duplicate)
        XCTAssertEqual(calls.value, 1)
        XCTAssertTrue(try value.complete(read, questions: [b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.current.isMissing)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
        XCTAssertEqual(value.phase, .reviewing)
    }

    func testSuccessiveRemovalsPreserveLargeCapturedOrderAndOriginalNavigation() throws {
        let questions = try (1...512).map {
            try question($0, text: "קושיה \($0) אבג — full payload \($0)", resolution: "תירוץ \($0)")
        }
        var value = try study(questions, at: questions[255].id)
        let ids = questions.map(\.id), presentation = value.reviewID
        let first = value.current
        let firstRead = try XCTUnwrap(value.beginRefreshAfterRemoval(of: first, from: value.reviewContentID))
        let firstRemaining = questions.filter { $0.id != first.id }
        XCTAssertTrue(try value.complete(firstRead, questions: Array(firstRemaining.reversed()) + [question(513)],
                                         snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.index, 255)
        XCTAssertEqual(value.entries.map(\.id), ids)
        XCTAssertEqual(value.current.input, first.input)
        XCTAssertTrue(value.current.isMissing)
        let next = try XCTUnwrap(value.begin(.next))
        try next.validate(questions: firstRemaining, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(next))
        let second = value.current
        let secondRead = try XCTUnwrap(value.beginRefreshAfterRemoval(of: second, from: value.reviewContentID))
        let remaining = firstRemaining.filter { $0.id != second.id }
        XCTAssertTrue(try value.complete(secondRead, questions: remaining, snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.entries.count, 512)
        XCTAssertEqual(value.entries.map(\.id), ids)
        XCTAssertEqual(value.index, 256)
        XCTAssertEqual(value.missingCount, 2)
        XCTAssertEqual(value.visibleReviewID, presentation)
        for (entry, original) in zip(value.entries, questions) {
            XCTAssertEqual(Data(entry.question.text.utf8), Data(original.text.utf8))
            XCTAssertEqual(entry.question.resolution, original.resolution)
        }
        let index = try XCTUnwrap(value.beginNavigationIndex())
        let select = try XCTUnwrap(value.beginSelection(questions[511].id, from: index))
        try select.validate(questions: remaining, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(select))
        XCTAssertEqual(value.index, 511)
        XCTAssertEqual(value.current.id, questions[511].id)
    }
}

@MainActor
private final class QuestionStudyRemovalContinuationCalls { var value = 0 }

private struct QuestionStudyRemovalContinuationFailure: Error {}
