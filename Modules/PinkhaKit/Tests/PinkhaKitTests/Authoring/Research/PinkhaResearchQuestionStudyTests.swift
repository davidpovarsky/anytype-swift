import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaResearchQuestionStudyTests: XCTestCase {
    private typealias Study = PinkhaResearchQuestionStudy

    private func question(_ n: Int, text: String? = nil, kind: PinkhaQuestionKind = .needsStudy,
                          state: PinkhaQuestionState = .open, resolution: String = "",
                          space: String = "space", object: String = "document",
                          anchor: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaOpenQuestion {
        try .init(id: UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", n))!,
                  spaceID: space, objectID: object, blockID: "block-\(n)", anchor: anchor,
                  text: text ?? "קושיה \(n) — Question", kind: kind, state: state,
                  resolution: resolution, createdAt: Date(timeIntervalSince1970: 100 + Double(n)))
    }

    private func study(_ questions: [PinkhaOpenQuestion], at id: UUID? = nil) throws -> Study {
        try .init(questions: questions, spaceID: "space", objectID: "document",
                  snapshotID: UUID(), startingAt: id)
    }

    func testCapturesOnlyOriginalFilteredOrderAndKeepsWholeHebrewText() throws {
        let text = String(repeating: "מַדּוּעַ? אמר רב — אבג English 123\n", count: 128)
        let first = try question(1, text: text)
        let resolved = try question(2, text: "מַדּוּעַ", state: .resolved)
        let otherKind = try question(3, text: "מַדּוּעַ", kind: .proofToCheck)
        let last = try question(4, text: "מדוע הסוגיה עדיין פתוחה?")
        let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [],
            questions: [first, resolved, otherKind, last], related: nil,
            query: "מדוע", includesResolved: false, questionKind: .needsStudy)
        var value = try study(board.questions, at: last.id)
        XCTAssertEqual(value.entries.map(\.id), [first.id, last.id])
        XCTAssertEqual(value.index, 1)
        XCTAssertFalse(value.hasNext)
        let previous = try XCTUnwrap(value.begin(.previous))
        try previous.validate(questions: [first, resolved, otherKind, last], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(previous))
        XCTAssertEqual(Data(value.current.question.text.utf8), Data(text.utf8))
        XCTAssertNil(value.begin(.previous))
    }

    func testActionUsesOriginalFullPayloadAndRejectsEveryRetargetedField() throws {
        let original = try question(1, text: "é אבג", resolution: "תירוץ מלא")
        var value = try study([original])
        let action = try XCTUnwrap(value.begin(.open))
        try action.validate(questions: [original], spaceID: "space", objectID: "document")
        var changes: [PinkhaOpenQuestion] = []
        var changed = original; changed.text = "e\u{301} אבג"; changes.append(changed)
        changed = original; changed.resolution += "\nעוד"; changes.append(changed)
        changed = original; changed.blockID = "other"; changes.append(changed)
        changed = original; changed.kind = .question; changes.append(changed)
        changed = original; changed.state = .resolved; changes.append(changed)
        changed = original; changed.updatedAt += 0.25; changes.append(changed)
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        changes.append(try .init(id: original.id, spaceID: "space", objectID: "document",
            blockID: original.blockID, anchor: anchor, text: original.text,
            kind: original.kind, resolution: original.resolution, createdAt: original.createdAt))
        for changed in changes {
            XCTAssertThrowsError(try action.validate(questions: [changed], spaceID: "space", objectID: "document"))
        }
        XCTAssertThrowsError(try action.validate(questions: [], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try action.validate(questions: [original, original], spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.fail(action))
        XCTAssertEqual(value.current.input.question.text.utf8.count, original.text.utf8.count)
    }

    func testDocumentScopeAndAmbiguousCapturedIDsCannotAlias() throws {
        let a = Study.Scope(spaceID: "é", objectID: "doc")
        let b = Study.Scope(spaceID: "e\u{301}", objectID: "doc")
        XCTAssertNotEqual(a, b)
        XCTAssertEqual(Set([a, b]).count, 2)
        let foreign = try question(1, space: "e\u{301}", object: "doc")
        XCTAssertThrowsError(try Study(questions: [foreign], spaceID: "é", objectID: "doc", snapshotID: UUID()))
        let q = try question(2)
        XCTAssertThrowsError(try study([q, q]))
        XCTAssertThrowsError(try study([], at: q.id))
        XCTAssertThrowsError(try study([q], at: UUID()))
        var value = try study([q])
        let action = try XCTUnwrap(value.begin(.edit))
        XCTAssertThrowsError(try action.validate(questions: [q], spaceID: "space", objectID: "other"))
        XCTAssertNil(value.admitEditor(action))
    }

    func testNavigationRejectsLateCompletionsAndInteractiveCloseCancelsPendingEdit() throws {
        let q = try [question(1), question(2), question(3)]
        var value = try study(q)
        let next = try XCTUnwrap(value.begin(.next))
        XCTAssertNil(value.begin(.next))
        XCTAssertTrue(value.fail(next))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertNil(value.begin(.next))
        let refresh = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(refresh, questions: q, snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertFalse(value.needsRefresh)
        let retry = try XCTUnwrap(value.begin(.next))
        XCTAssertFalse(value.accept(next))
        XCTAssertTrue(value.accept(retry))
        XCTAssertFalse(value.accept(retry))
        XCTAssertEqual(value.current.id, q[1].id)
        let edit = try XCTUnwrap(value.begin(.edit))
        let reviewID = value.reviewID
        value.hideReview(reviewID)
        XCTAssertEqual(value.phase, .retired)
        XCTAssertFalse(value.accept(edit))
        XCTAssertNil(value.reviewDidDismiss(reviewID))
        XCTAssertNil(value.admitEditor(edit))
        XCTAssertEqual(value.current.id, q[1].id)
    }

    func testOriginalEditorRequiresRealMatchingDismissalAndSecondReadAdmission() throws {
        let q = try question(1, resolution: "תירוץ שנשמר")
        var value = try study([q])
        let request = try XCTUnwrap(value.begin(.edit))
        try request.validate(questions: [q], spaceID: "space", objectID: "document")
        XCTAssertNil(value.admitEditor(request))
        XCTAssertTrue(value.accept(request))
        XCTAssertEqual(value.phase, .dismissingReview)
        XCTAssertNil(value.visibleReviewID)
        XCTAssertNil(value.admitEditor(request))
        XCTAssertNil(value.reviewDidDismiss(UUID()))
        let afterDismissal = try XCTUnwrap(value.reviewDidDismiss(value.reviewID))
        XCTAssertEqual(afterDismissal.id, request.id)
        XCTAssertNil(value.reviewDidDismiss(value.reviewID))
        XCTAssertEqual(value.phase, .checkingEditor)
        var changed = q; changed.resolution = "תירוץ של כותב אחר"
        XCTAssertThrowsError(try afterDismissal.validate(questions: [changed], spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.fail(afterDismissal))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertNil(value.begin(.edit))
        XCTAssertNotNil(value.visibleReviewID)
        XCTAssertNil(value.admitEditor(request))
        XCTAssertEqual(value.current.question.resolution, q.resolution)
    }

    func testEditorDismissalRefreshesActualValuesWithoutAssumingSaveOrChangingMembership() throws {
        let a = try question(1), b = try question(2)
        var value = try study([b, a])
        let request = try XCTUnwrap(value.begin(.edit))
        XCTAssertTrue(value.accept(request))
        let afterDismissal = try XCTUnwrap(value.reviewDidDismiss(value.reviewID))
        try afterDismissal.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let editor = try XCTUnwrap(value.admitEditor(afterDismissal))
        XCTAssertEqual(editor.input, request.target.input)
        XCTAssertNil(value.editorDidDismiss(UUID()))
        let cancelledEditorRead = try XCTUnwrap(value.editorDidDismiss(editor.id))
        XCTAssertNil(value.editorDidDismiss(editor.id))
        XCTAssertEqual(value.phase, .refreshing)
        XCTAssertTrue(try value.complete(cancelledEditorRead, questions: [a, b, question(3)],
                                         snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.entries.map(\.id), [b.id, a.id])
        XCTAssertEqual(value.current.question.resolution, "")
        XCTAssertEqual(value.current.question.state, .open)

        var persisted = b
        persisted.resolution = "התירוץ מן הקריאה המקורית החדשה"
        persisted.state = .resolved
        persisted.updatedAt += 10
        let refresh = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(refresh, questions: [a, persisted, question(4)],
                                         snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.entries.map(\.id), [b.id, a.id])
        XCTAssertEqual(value.current.question, persisted)
        XCTAssertFalse(try value.complete(cancelledEditorRead, questions: [a, b],
                                          snapshotID: UUID(), spaceID: "space", objectID: "document"))

        let lateEdit = try XCTUnwrap(value.begin(.edit))
        XCTAssertTrue(value.accept(lateEdit))
        let dismissed = try XCTUnwrap(value.reviewDidDismiss(value.reviewID))
        let lateEditor = try XCTUnwrap(value.admitEditor(dismissed))
        value.retire()
        XCTAssertNil(value.editorDidDismiss(lateEditor.id))
        XCTAssertNil(value.visibleReviewID)
    }

    func testDeletedQuestionRetainsTextButCannotOpenOrEditAndMayBeReconciledAgain() throws {
        let a = try question(1, text: "הטקסט האחרון המלא"), b = try question(2)
        var value = try study([a, b])
        let read = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(read, questions: [b, question(3)], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.missingCount, 1)
        XCTAssertEqual(value.current.question.text, a.text)
        XCTAssertTrue(value.current.isMissing)
        XCTAssertNil(value.begin(.open))
        XCTAssertNil(value.begin(.edit))
        let next = try XCTUnwrap(value.begin(.next))
        try next.validate(questions: [b], spaceID: "space", objectID: "document")
        XCTAssertThrowsError(try next.validate(questions: [a, b], spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.accept(next))
        let restored = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(restored, questions: [b, a], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.missingCount, 0)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
    }

    func testFailedAndAmbiguousRefreshPreservesLastTextAndRejectsReusedEpoch() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let original = value.entries
        let oldSnapshot = value.snapshotID
        let read = try XCTUnwrap(value.beginRefresh())
        XCTAssertThrowsError(try value.complete(read, questions: [a, b], snapshotID: oldSnapshot,
                                               spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try value.complete(read, questions: [a, a, b], snapshotID: UUID(),
                                               spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try value.complete(read, questions: [a, b], snapshotID: UUID(),
                                               spaceID: "other", objectID: "document"))
        XCTAssertThrowsError(try value.complete(read, questions: [question(1, space: "other"), b],
                                               snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.entries, original)
        XCTAssertEqual(value.snapshotID, oldSnapshot)
        XCTAssertTrue(value.fail(read))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertNil(value.begin(.open))
        let later = try XCTUnwrap(value.beginRefresh())
        XCTAssertFalse(try value.complete(read, questions: [a], snapshotID: UUID(),
                                          spaceID: "space", objectID: "document"))
        XCTAssertTrue(try value.complete(later, questions: [a, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        value.retire()
        XCTAssertNil(value.begin(.next))
        XCTAssertNil(value.beginRefresh())
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
    }


    func testClosingVisibleRefreshRetiresLateOutcomesButHiddenEditorRefreshSurvives() throws {
        let q = try question(1)
        for closesBindingFirst in [true, false] {
            var value = try study([q])
            let presentation = value.reviewID
            let refresh = try XCTUnwrap(value.beginRefresh())
            if closesBindingFirst { value.hideReview(presentation) }
            XCTAssertNil(value.reviewDidDismiss(presentation))
            XCTAssertEqual(value.phase, .retired)
            XCTAssertFalse(try value.complete(refresh, questions: [q], snapshotID: UUID(),
                                              spaceID: "space", objectID: "document"))
            XCTAssertFalse(value.fail(refresh))
            XCTAssertNil(value.visibleReviewID)
            XCTAssertNil(value.begin(.edit))
            XCTAssertEqual(value.current.question.text, q.text)
        }

        var value = try study([q])
        let reviewID = value.reviewID
        let edit = try XCTUnwrap(value.begin(.edit))
        XCTAssertTrue(value.accept(edit))
        let dismissed = try XCTUnwrap(value.reviewDidDismiss(reviewID))
        let editor = try XCTUnwrap(value.admitEditor(dismissed))
        let hiddenRefresh = try XCTUnwrap(value.editorDidDismiss(editor.id))
        value.hideReview(reviewID)
        XCTAssertNil(value.reviewDidDismiss(reviewID))
        XCTAssertEqual(value.phase, .refreshing)
        XCTAssertTrue(try value.complete(hiddenRefresh, questions: [q], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertNotEqual(value.visibleReviewID, reviewID)
        XCTAssertNotNil(value.visibleReviewID)
        XCTAssertEqual(value.phase, .reviewing)
    }

    func testLongWorkingSetNavigatesEveryCapturedQuestionWithoutAddingOrReordering() throws {
        let questions = try (1...2_048).map { try question($0, text: "קושיה \($0) אבג — exact \($0)") }
        var value = try study(questions)
        var forward = [value.current.id]
        while let next = value.begin(.next) {
            XCTAssertTrue(value.accept(next))
            forward.append(value.current.id)
        }
        XCTAssertEqual(forward, questions.map(\.id))
        let last = try XCTUnwrap(value.begin(.open))
        try last.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(last))
        var backward = [value.current.id]
        while let previous = value.begin(.previous) {
            XCTAssertTrue(value.accept(previous))
            backward.append(value.current.id)
        }
        XCTAssertEqual(backward, questions.reversed().map(\.id))
        let refresh = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(refresh, questions: Array(questions.reversed()) + [question(2_049)],
                                         snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.entries.map(\.id), questions.map(\.id))
        XCTAssertEqual(value.index, 0)
        XCTAssertEqual(value.entries.count, 2_048)
    }
}
