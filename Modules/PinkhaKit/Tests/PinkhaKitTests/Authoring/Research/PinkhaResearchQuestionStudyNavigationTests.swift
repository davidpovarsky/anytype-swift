import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaResearchQuestionStudyNavigationTests: XCTestCase {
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

    func testDirectSelectionUsesCapturedUUIDAndOriginalFilteredOrder() throws {
        let a = try question(7), b = try question(2), c = try question(9)
        let unrelated = try question(50, kind: .proofToCheck, state: .resolved)
        var value = try study([a, b, c], at: b.id)
        let reviewID = value.reviewID
        let originalContent = value.reviewContentID
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertEqual(ticket.originQuestionID, b.id)
        XCTAssertEqual(ticket.snapshotID, value.snapshotID)
        XCTAssertEqual(value.visibleReviewID, reviewID)
        XCTAssertNotEqual(value.reviewContentID, originalContent)
        XCTAssertEqual(value.phase, .selecting)
        let selected = try XCTUnwrap(value.beginSelection(c.id, from: ticket))
        XCTAssertEqual(selected.kind, .select(c.id))
        XCTAssertEqual(selected.source.id, b.id)
        XCTAssertEqual(selected.target.id, c.id)
        XCTAssertEqual(value.current.id, b.id, "Selection remains pending until the original read accepts.")
        try selected.validate(questions: [unrelated, c, a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(selected))
        XCTAssertEqual(value.current.id, c.id)
        XCTAssertEqual(value.index, 2)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id, c.id])
        XCTAssertEqual(value.visibleReviewID, reviewID)
        XCTAssertNil(value.navigationIndex)
        XCTAssertNil(value.position(of: unrelated.id))
    }

    func testIdenticalLabelsAndUnicodePayloadsKeepDistinctOriginalIDs() throws {
        let label = String(repeating: "מַדּוּעַ? אבג English 123 — é\n", count: 128)
        let a = try question(1, text: label, resolution: "תירוץ ראשון")
        let b = try question(2, text: label, kind: .proofToCheck, resolution: "תירוץ שני")
        let c = try question(3, text: label.replacingOccurrences(of: "é", with: "e\u{301}"))
        var value = try study([b, c, a])
        XCTAssertEqual(value.entries.count, 3)
        for (id,expectedIndex) in [(a.id, 2), (b.id, 0), (c.id, 1)] {
            let ticket = try XCTUnwrap(value.beginNavigationIndex())
            let action = try XCTUnwrap(value.beginSelection(id, from: ticket))
            try action.validate(questions: [a, b, c], spaceID: "space", objectID: "document")
            XCTAssertTrue(value.accept(action))
            XCTAssertEqual(value.index, expectedIndex)
            let expected = try XCTUnwrap([a, b, c].first(where: { $0.id == id }))
            XCTAssertEqual(Data(value.current.question.text.utf8), Data(expected.text.utf8))
            XCTAssertEqual(Data(value.current.question.resolution.utf8), Data(expected.resolution.utf8))
            XCTAssertEqual(value.current.question.kind, expected.kind)
        }
        XCTAssertEqual(value.entries.map(\.id), [b.id, c.id, a.id])
    }

    func testIndexTicketIsConsumedBeforeReadAndCannotAffectReplacement() throws {
        let questions = try [question(1), question(2), question(3)]
        var value = try study(questions)
        var foreign = try study(questions)
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let foreignTicket = try XCTUnwrap(foreign.beginNavigationIndex())
        XCTAssertNil(value.beginSelection(questions[2].id, from: foreignTicket))
        XCTAssertEqual(value.navigationIndex?.id, ticket.id)
        let first = try XCTUnwrap(value.beginSelection(questions[2].id, from: ticket))
        XCTAssertEqual(value.phase, .checking)
        XCTAssertNotNil(value.navigationIndex, "Keep the disabled index visible until the read returns.")
        XCTAssertNil(value.beginSelection(questions[1].id, from: ticket))
        XCTAssertNil(value.beginNavigationIndex())
        XCTAssertNil(value.begin(.next))
        XCTAssertTrue(value.accept(first))
        XCTAssertFalse(value.accept(first))
        let replacement = try XCTUnwrap(value.beginNavigationIndex())
        let next = try XCTUnwrap(value.beginSelection(questions[1].id, from: replacement))
        XCTAssertNil(value.beginSelection(questions[0].id, from: ticket))
        XCTAssertFalse(value.fail(first))
        XCTAssertFalse(value.accept(first))
        XCTAssertEqual(value.navigationIndex?.id, replacement.id)
        XCTAssertEqual(value.phase, .checking)
        try next.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(next))
        XCTAssertEqual(value.current.id, questions[1].id)
    }

    func testDirectSelectionValidatesEveryHiddenCapturedPayloadAndDuplicate() throws {
        let a = try question(1), hidden = try question(2, text: "é אבג", resolution: "תירוץ"), c = try question(3)
        var value = try study([a, hidden, c])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let action = try XCTUnwrap(value.beginSelection(c.id, from: ticket))
        var variants: [PinkhaOpenQuestion] = []
        var changed = hidden; changed.text = "e\u{301} אבג"; variants.append(changed)
        changed = hidden; changed.resolution += "\nעוד"; variants.append(changed)
        changed = hidden; changed.blockID = "retargeted"; variants.append(changed)
        changed = hidden; changed.kind = .question; variants.append(changed)
        changed = hidden; changed.state = .resolved; variants.append(changed)
        changed = hidden; changed.updatedAt += 0.25; variants.append(changed)
        for changed in variants {
            XCTAssertThrowsError(try action.validate(questions: [a, changed, c], spaceID: "space", objectID: "document"))
        }
        XCTAssertThrowsError(try action.validate(questions: [a, c], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try action.validate(questions: [a, hidden, hidden, c], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try action.validate(questions: [a, hidden, c], spaceID: "space", objectID: "other"))
        try action.validate(questions: [c, hidden, a, question(4)], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.fail(action))
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertTrue(value.needsRefresh)
        XCTAssertNil(value.navigationIndex)
        XCTAssertNil(value.beginNavigationIndex())
        XCTAssertEqual(value.entries.map(\.id), [a.id, hidden.id, c.id])
    }

    func testUnknownUUIDCannotBypassIndexOrConsumeValidTicket() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        XCTAssertNil(value.begin(.select(b.id)), "Direct actions require their actual index ticket.")
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertNil(value.beginSelection(UUID(), from: ticket))
        XCTAssertEqual(value.navigationIndex?.id, ticket.id)
        XCTAssertEqual(value.phase, .selecting)
        XCTAssertNil(value.begin(.select(a.id)))
        let action = try XCTUnwrap(value.beginSelection(b.id, from: ticket))
        try action.validate(questions: [a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(action))
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertNil(value.beginSelection(a.id, from: ticket))
    }

    func testReturnToOriginUsesSameFreshValidationAndRetainsOuterContext() throws {
        let a = try question(1), b = try question(2), c = try question(3)
        var value = try study([a, b, c], at: b.id)
        let outerReview = value.reviewID
        let oldContent = value.reviewContentID
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let returning = try XCTUnwrap(value.beginSelection(ticket.originQuestionID, from: ticket))
        XCTAssertEqual(returning.source.id, b.id)
        XCTAssertEqual(returning.target.id, b.id)
        var hiddenChanged = c; hiddenChanged.text += " changed while choosing"
        XCTAssertThrowsError(try returning.validate(questions: [a, b, hiddenChanged], spaceID: "space", objectID: "document"))
        try returning.validate(questions: [a, b, c], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(returning))
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.visibleReviewID, outerReview)
        XCTAssertNotEqual(value.reviewContentID, oldContent)
        let later = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertTrue(value.invalidateNavigationIndex(later))
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.visibleReviewID, outerReview)
        XCTAssertTrue(value.needsRefresh)
        XCTAssertEqual(value.phase, .reviewing)
        XCTAssertFalse(value.invalidateNavigationIndex(ticket))
        XCTAssertNil(value.begin(.open))
    }

    func testInteractiveCloseRetiresIndexAndPendingReadWithoutLateSelection() throws {
        let questions = try [question(1), question(2)]
        for checking in [false, true] {
            for bindingFirst in [false, true] {
                var value = try study(questions)
                let presentation = value.reviewID
                let ticket = try XCTUnwrap(value.beginNavigationIndex())
                let action = checking ? value.beginSelection(questions[1].id, from: ticket) : nil
                if bindingFirst { value.hideReview(presentation) }
                XCTAssertNil(value.reviewDidDismiss(presentation))
                XCTAssertEqual(value.phase, .retired)
                XCTAssertNil(value.visibleReviewID)
                XCTAssertNil(value.navigationIndex)
                XCTAssertEqual(value.current.id, questions[0].id)
                XCTAssertNil(value.beginSelection(questions[1].id, from: ticket))
                XCTAssertFalse(value.invalidateNavigationIndex(ticket))
                if let action {
                    XCTAssertFalse(value.accept(action))
                    XCTAssertFalse(value.fail(action))
                }
            }
        }
    }

    func testRefreshKeepsLookupAndMissingRowsButRetiresOldIndexEpoch() throws {
        let a = try question(1, text: "הטקסט האחרון"), b = try question(2), c = try question(3)
        var value = try study([c, a, b])
        let oldTicket = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertTrue(value.invalidateNavigationIndex(oldTicket))
        let refresh = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(refresh, questions: [b, c, question(9)], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.entries.map(\.id), [c.id, a.id, b.id])
        XCTAssertEqual(value.position(of: a.id), 1)
        XCTAssertNil(value.position(of: try question(9).id))
        XCTAssertNil(value.beginSelection(a.id, from: oldTicket))
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let missing = try XCTUnwrap(value.beginSelection(a.id, from: ticket))
        try missing.validate(questions: [b, c], spaceID: "space", objectID: "document")
        XCTAssertThrowsError(try missing.validate(questions: [a, b, c], spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.accept(missing))
        XCTAssertTrue(value.current.isMissing)
        XCTAssertEqual(value.current.question.text, a.text)
        XCTAssertNil(value.begin(.open))
        XCTAssertNil(value.begin(.edit))
        let restore = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(restore, questions: [a, b, c], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertFalse(value.current.isMissing)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.position(of: c.id), 0)
        XCTAssertEqual(value.position(of: b.id), 2)
        XCTAssertNil(value.beginSelection(c.id, from: ticket))
    }

    func testSelectedQuestionStillUsesOriginalDismissalEditorAndRefreshRoute() throws {
        let a = try question(1), b = try question(2, resolution: "תירוץ מקורי")
        var value = try study([a, b])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let chosen = try XCTUnwrap(value.beginSelection(b.id, from: ticket))
        try chosen.validate(questions: [a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(chosen))
        let originalReviewID = value.reviewID
        let edit = try XCTUnwrap(value.begin(.edit))
        try edit.validate(questions: [a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(edit))
        XCTAssertNil(value.admitEditor(edit))
        XCTAssertNil(value.beginNavigationIndex())
        let dismissed = try XCTUnwrap(value.reviewDidDismiss(originalReviewID))
        try dismissed.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let editor = try XCTUnwrap(value.admitEditor(dismissed))
        XCTAssertEqual(editor.input.question.id, b.id)
        let reloaded = try XCTUnwrap(value.editorDidDismiss(editor.id))
        value.hideReview(originalReviewID)
        XCTAssertNil(value.reviewDidDismiss(originalReviewID))
        XCTAssertEqual(value.phase, .refreshing)
        XCTAssertTrue(try value.complete(reloaded, questions: [a, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.current.question.resolution, b.resolution, "Dismissal does not claim a write.")
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertNotEqual(value.visibleReviewID, originalReviewID)
        XCTAssertNil(value.navigationIndex)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
    }

    func testLargeCapturedGroupHasDirectStableLookupWithoutDeduplicationOrReordering() throws {
        let questions = try (1...8_192).map { n in
            try question(n, text: n.isMultiple(of: 2) ? "קושיה זהה אבג — é" : "קושיה זהה אבג — e\u{301}")
        }
        var value = try study(questions)
        for (position,question) in questions.enumerated() {
            XCTAssertEqual(value.position(of: question.id), position)
        }
        let originalIDs = value.entries.map(\.id)
        for position in [8_191, 4_096, 0, 8_190, 1] {
            let ticket = try XCTUnwrap(value.beginNavigationIndex())
            let chosen = try XCTUnwrap(value.beginSelection(questions[position].id, from: ticket))
            try chosen.validate(questions: questions, spaceID: "space", objectID: "document")
            XCTAssertTrue(value.accept(chosen))
            XCTAssertEqual(value.index, position)
            XCTAssertEqual(value.current.id, questions[position].id)
        }
        XCTAssertEqual(value.entries.count, 8_192)
        XCTAssertEqual(value.entries.map(\.id), originalIDs)
        XCTAssertEqual(Set(originalIDs).count, 8_192)
        XCTAssertNil(value.position(of: UUID()))
    }
}
