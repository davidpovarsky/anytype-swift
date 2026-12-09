import Foundation
import XCTest
@testable import PinkhaKit

/// Exercises the real captured Study state machine and original full-question
/// witnesses. It does not replace the Workspace/native save or claim App execution.
final class PinkhaResearchQuestionStudyStateChangeTests: XCTestCase {
    private typealias Study = PinkhaResearchQuestionStudy

    private func question(_ number: Int, text: String? = nil,
                          state: PinkhaQuestionState = .open,
                          resolution: String = "", anchor: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaOpenQuestion {
        try .init(id: UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", number))!,
                  spaceID: "space", objectID: "document", blockID: "block-\(number)", anchor: anchor,
                  text: text ?? "קושיה \(number) — Question", kind: .proofToCheck, state: state,
                  resolution: resolution, createdAt: Date(timeIntervalSince1970: 100 + Double(number)))
    }

    private func study(_ questions: [PinkhaOpenQuestion], at id: UUID? = nil) throws -> Study {
        try .init(questions: questions, spaceID: "space", objectID: "document",
                  snapshotID: UUID(), startingAt: id)
    }

    private func payload(_ value: PinkhaOpenQuestion) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    func testResolveChangesOnlyStateAndTimestampAfterFullOriginalValidation() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let text = String(repeating: "מַדּוּעַ? e\u{0301} — אבג English 123\n", count: 64)
        let a = try question(1, text: text, resolution: "תירוץ שנשמר\nללא שינוי", anchor: anchor)
        let b = try question(2)
        var value = try study([b, a], at: a.id)
        let before = value.entries, presentation = value.reviewID, card = value.reviewContentID
        let request = try XCTUnwrap(value.beginStateChange(from: card))
        XCTAssertEqual(request.kind, .changeState)
        XCTAssertEqual(request.source, before[1])
        XCTAssertEqual(request.target, before[1])
        XCTAssertEqual(value.phase, .checking)
        XCTAssertNil(value.completeStateWrite(request), "A read or button press is not a save acknowledgement.")
        XCTAssertFalse(value.accept(request), "Navigation acceptance cannot acknowledge a state write.")
        try request.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let date = Date(timeIntervalSince1970: 2000.25)
        let submitted = try XCTUnwrap(value.beginStateWrite(request, at: date))
        var expected = a
        expected.state = .resolved
        expected.updatedAt = date
        XCTAssertEqual(try payload(submitted), try payload(expected))
        XCTAssertEqual(Data(submitted.text.utf8), Data(text.utf8))
        XCTAssertEqual(submitted.anchor, a.anchor)
        XCTAssertEqual(submitted.resolution, a.resolution)
        XCTAssertEqual(submitted.createdAt, a.createdAt)
        XCTAssertEqual(value.phase, .savingState)
        XCTAssertEqual(value.entries, before)
        XCTAssertEqual(value.current.question, a)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertEqual(value.reviewContentID, card)
        XCTAssertNil(value.beginStateWrite(request, at: date.addingTimeInterval(1)))
        XCTAssertNil(value.begin(.next))
        XCTAssertNil(value.begin(.edit))
        XCTAssertNil(value.beginNavigationIndex())
        XCTAssertNil(value.beginRefreshAfterRemoval(of: value.current, from: card))
    }

    func testReopenRetainsResolutionAnchorAndRawPayloadUntilFreshRead() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let a = try question(1, text: "\u{00e9} קושיה", state: .resolved,
                             resolution: "e\u{0301} תירוץ מקורי", anchor: anchor)
        var value = try study([a])
        let presentation = value.reviewID
        let request = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        try request.validate(questions: [a], spaceID: "space", objectID: "document")
        let date = Date(timeIntervalSince1970: 3000)
        let submitted = try XCTUnwrap(value.beginStateWrite(request, at: date))
        var expected = a
        expected.state = .open
        expected.updatedAt = date
        XCTAssertEqual(try payload(submitted), try payload(expected))
        XCTAssertEqual(Data(submitted.resolution.utf8), Data(a.resolution.utf8))
        let read = try XCTUnwrap(value.completeStateWrite(request))
        XCTAssertEqual(value.current.question.state, .resolved)
        XCTAssertEqual(value.phase, .refreshing)
        XCTAssertTrue(value.needsRefresh)
        XCTAssertTrue(try value.complete(read, questions: [submitted], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(try payload(value.current.question), try payload(submitted))
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertEqual(value.entries.map(\.id), [a.id])
        XCTAssertEqual(value.index, 0)
        XCTAssertFalse(value.needsRefresh)
    }

    func testStateActionValidatesEveryHiddenCapturedQuestionAndMissingWitness() throws {
        let a = try question(1)
        let hidden = try question(2, text: "\u{00e9} hidden", state: .resolved, resolution: "retained")
        let extra = try question(3)
        var value = try study([a, hidden])
        let request = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        var changed = hidden
        changed.text = "e\u{0301} hidden"
        XCTAssertEqual(changed.text, hidden.text)
        XCTAssertNotEqual(Data(changed.text.utf8), Data(hidden.text.utf8))
        XCTAssertThrowsError(try request.validate(questions: [a, changed], spaceID: "space", objectID: "document"))
        changed = hidden; changed.resolution += " changed"
        XCTAssertThrowsError(try request.validate(questions: [a, changed], spaceID: "space", objectID: "document"))
        changed = hidden; changed.state = .open
        XCTAssertThrowsError(try request.validate(questions: [a, changed], spaceID: "space", objectID: "document"))
        changed = hidden; changed.updatedAt.addTimeInterval(1)
        XCTAssertThrowsError(try request.validate(questions: [a, changed], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try request.validate(questions: [a], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try request.validate(questions: [a, hidden, hidden], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try request.validate(questions: [a, hidden], spaceID: "other", objectID: "document"))
        try request.validate(questions: [extra, hidden, a], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.fail(request))

        let refresh = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(refresh, questions: [a], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.missingCount, 1)
        let current = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        try current.validate(questions: [a], spaceID: "space", objectID: "document")
        XCTAssertThrowsError(try current.validate(questions: [a, hidden], spaceID: "space", objectID: "document"),
                             "A reappearing hidden row invalidates the captured missing witness.")
    }

    func testOnlyCurrentVisibleNonmissingCardCanAdmitStateChange() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let oldCard = value.reviewContentID
        XCTAssertNil(value.begin(.changeState))
        XCTAssertNil(value.beginStateChange(from: UUID()))
        XCTAssertEqual(value.phase, .reviewing)
        let index = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertNil(value.beginStateChange(from: oldCard))
        XCTAssertNil(value.beginStateChange(from: value.reviewContentID))
        let selection = try XCTUnwrap(value.beginSelection(a.id, from: index))
        try selection.validate(questions: [a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(selection))
        XCTAssertNil(value.beginStateChange(from: oldCard), "Returning to the same UUID retires its old card.")
        let request = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        XCTAssertNil(value.beginStateChange(from: value.reviewContentID))
        XCTAssertTrue(value.fail(request))
        XCTAssertNil(value.beginStateChange(from: value.reviewContentID))
        let refresh = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(refresh, questions: [b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.current.isMissing)
        XCTAssertNil(value.beginStateChange(from: value.reviewContentID))
        XCTAssertEqual(value.current.question, a)
    }

    func testAcknowledgementRetiresCardButPreservesCaptureUntilActualRead() throws {
        let a = try question(1), b = try question(2), extra = try question(3)
        var value = try study([b, a], at: a.id)
        let original = value.entries, oldCard = value.reviewContentID
        let presentation = value.reviewID, oldSnapshot = value.snapshotID
        let request = try XCTUnwrap(value.beginStateChange(from: oldCard))
        try request.validate(questions: [a, b], spaceID: "space", objectID: "document")
        _ = try XCTUnwrap(value.beginStateWrite(request, at: Date(timeIntervalSince1970: 3000)))
        let refresh = try XCTUnwrap(value.completeStateWrite(request))
        XCTAssertEqual(value.entries, original)
        XCTAssertEqual(value.snapshotID, oldSnapshot)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertNotEqual(value.reviewContentID, oldCard)
        XCTAssertNil(value.completeStateWrite(request))
        XCTAssertFalse(value.fail(request))
        XCTAssertNil(value.beginStateChange(from: value.reviewContentID))
        var actual = a
        actual.text += " fresh authorized value"
        actual.resolution += " actual"
        actual.state = .open
        actual.updatedAt.addTimeInterval(30)
        XCTAssertTrue(try value.complete(refresh, questions: [actual, extra, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.current.question, actual, "The reread may differ from the submitted value.")
        XCTAssertEqual(value.entries.map(\.id), [b.id, a.id])
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.visibleReviewID, presentation)
        XCTAssertNil(value.beginStateChange(from: oldCard))
    }

    func testFailureBeforeOrDuringWriteRequiresExplicitRefreshAndNeverRetries() throws {
        let a = try question(1), b = try question(2)
        for writeWasAdmitted in [false, true] {
            var value = try study([a, b])
            let original = value.entries, card = value.reviewContentID, presentation = value.reviewID
            let request = try XCTUnwrap(value.beginStateChange(from: card))
            try request.validate(questions: [a, b], spaceID: "space", objectID: "document")
            if writeWasAdmitted {
                _ = try XCTUnwrap(value.beginStateWrite(request, at: Date(timeIntervalSince1970: 4000)))
            }
            XCTAssertTrue(value.fail(request))
            XCTAssertEqual(value.phase, .reviewing)
            XCTAssertTrue(value.needsRefresh)
            XCTAssertEqual(value.entries, original)
            XCTAssertEqual(value.visibleReviewID, presentation)
            XCTAssertNil(value.beginStateChange(from: card))
            XCTAssertNil(value.begin(.next))
            XCTAssertNil(value.begin(.edit))
            XCTAssertNil(value.beginStateWrite(request, at: Date()))
            XCTAssertNil(value.completeStateWrite(request))
            XCTAssertFalse(value.fail(request))
            let refresh = try XCTUnwrap(value.beginRefresh())
            var actual = a
            actual.state = writeWasAdmitted ? .resolved : .open
            XCTAssertTrue(try value.complete(refresh, questions: [actual, b], snapshotID: UUID(),
                                             spaceID: "space", objectID: "document"))
            XCTAssertEqual(value.current.question.state, actual.state,
                           "A failed acknowledgement does not decide what is currently stored.")
            let next = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
            XCTAssertNotEqual(next.id, request.id)
            XCTAssertNil(value.beginStateWrite(request, at: Date()))
            XCTAssertFalse(value.fail(request))
            XCTAssertTrue(value.fail(next))
        }
    }

    func testDismissalAtReadWriteOrRefreshRetiresLateCallbacksWithoutReopening() throws {
        let a = try question(1), b = try question(2)
        for stage in ["checking", "saving", "refreshing"] {
            for bindingClosesFirst in [false, true] {
                var value = try study([a, b])
                let presentation = value.reviewID, original = value.entries, card = value.reviewContentID
                let request = try XCTUnwrap(value.beginStateChange(from: card))
                try request.validate(questions: [a, b], spaceID: "space", objectID: "document")
                if stage != "checking" {
                    _ = try XCTUnwrap(value.beginStateWrite(request, at: Date(timeIntervalSince1970: 5000)))
                }
                let refresh = stage == "refreshing" ? value.completeStateWrite(request) : nil
                if bindingClosesFirst { value.hideReview(presentation) }
                XCTAssertNil(value.reviewDidDismiss(presentation))
                XCTAssertEqual(value.phase, .retired)
                XCTAssertNil(value.visibleReviewID)
                XCTAssertEqual(value.entries, original)
                XCTAssertNil(value.beginStateWrite(request, at: Date()))
                XCTAssertNil(value.completeStateWrite(request))
                XCTAssertFalse(value.fail(request))
                if let refresh {
                    XCTAssertFalse(try value.complete(refresh, questions: [a, b], snapshotID: UUID(),
                                                      spaceID: "space", objectID: "document"))
                    XCTAssertFalse(value.fail(refresh))
                }
                XCTAssertNil(value.beginRefresh())
                XCTAssertNil(value.beginStateChange(from: card))
                XCTAssertNil(value.visibleReviewID)
            }
        }
    }

    func testForeignNavigationAndRetiredGenerationTicketsCannotWrite() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        var foreign = try study([a, b])
        let foreignRequest = try XCTUnwrap(foreign.beginStateChange(from: foreign.reviewContentID))
        let open = try XCTUnwrap(value.begin(.open))
        XCTAssertNil(value.beginStateWrite(open, at: Date()))
        XCTAssertNil(value.completeStateWrite(open))
        try open.validate(questions: [a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(open))
        let request = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        XCTAssertNil(value.beginStateWrite(foreignRequest, at: Date()))
        XCTAssertNil(value.completeStateWrite(foreignRequest))
        XCTAssertFalse(value.fail(foreignRequest))
        XCTAssertTrue(value.fail(request))
        let refresh = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(refresh, questions: [a, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        let next = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        XCTAssertNil(value.beginStateWrite(request, at: Date()))
        try next.validate(questions: [a, b], spaceID: "space", objectID: "document")
        _ = try XCTUnwrap(value.beginStateWrite(next, at: Date()))
        value.retire()
        XCTAssertNil(value.completeStateWrite(next))
        XCTAssertFalse(value.fail(next))
        XCTAssertEqual(value.phase, .retired)
        XCTAssertEqual(value.current.question, a)
    }

    func testInvalidOrFailedRereadCannotPartiallyPublishOrPermitAnotherWrite() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let before = value.entries, snapshot = value.snapshotID, presentation = value.reviewID
        let request = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        try request.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let submitted = try XCTUnwrap(value.beginStateWrite(request, at: Date()))
        let refresh = try XCTUnwrap(value.completeStateWrite(request))
        XCTAssertThrowsError(try value.complete(refresh, questions: [submitted, b, b], snapshotID: UUID(),
                                               spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try value.complete(refresh, questions: [submitted, b], snapshotID: snapshot,
                                               spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try value.complete(refresh, questions: [submitted, b], snapshotID: UUID(),
                                               spaceID: "other", objectID: "document"))
        XCTAssertEqual(value.entries, before)
        XCTAssertEqual(value.snapshotID, snapshot)
        XCTAssertTrue(value.fail(refresh))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertNil(value.beginStateChange(from: value.reviewContentID))
        XCTAssertEqual(value.visibleReviewID, presentation)
        let retry = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(retry, questions: [b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.current.isMissing)
        XCTAssertEqual(value.current.question, a)
        XCTAssertNil(value.beginStateChange(from: value.reviewContentID))
        let next = try XCTUnwrap(value.begin(.next))
        try next.validate(questions: [b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(next))
        XCTAssertEqual(value.current.id, b.id)
    }

    func testRepeatedResolveReopenKeepsLargeCapturedUUIDOrderAndOriginalNavigation() throws {
        let questions = try (1...512).map { try question($0, text: "קושיה \($0)", resolution: "תירוץ \($0)") }
        var value = try study(questions, at: questions[255].id)
        let captured = questions.map(\.id), presentation = value.reviewID
        var currentQuestions = questions
        for round in 0..<2 {
            let request = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
            try request.validate(questions: currentQuestions, spaceID: "space", objectID: "document")
            let submitted = try XCTUnwrap(value.beginStateWrite(request, at: Date(timeIntervalSince1970: 6000 + Double(round))))
            XCTAssertEqual(submitted.state, round == 0 ? .resolved : .open)
            XCTAssertEqual(submitted.resolution, questions[255].resolution)
            currentQuestions[255] = submitted
            let refresh = try XCTUnwrap(value.completeStateWrite(request))
            XCTAssertTrue(try value.complete(refresh, questions: Array(currentQuestions.reversed()) + [question(513)],
                                             snapshotID: UUID(), spaceID: "space", objectID: "document"))
            XCTAssertEqual(value.entries.map(\.id), captured)
            XCTAssertEqual(value.index, 255)
            XCTAssertEqual(value.visibleReviewID, presentation)
            XCTAssertEqual(value.current.question, submitted)
            XCTAssertEqual(value.missingCount, 0)
        }
        let index = try XCTUnwrap(value.beginNavigationIndex())
        let select = try XCTUnwrap(value.beginSelection(questions[511].id, from: index))
        try select.validate(questions: currentQuestions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(select))
        XCTAssertEqual(value.index, 511)
        let previous = try XCTUnwrap(value.begin(.previous))
        try previous.validate(questions: currentQuestions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(previous))
        XCTAssertEqual(value.index, 510)
        XCTAssertEqual(value.entries.map(\.id), captured)
        XCTAssertEqual(value.visibleReviewID, presentation)
        // Values, identity and lifecycle are exercised; no elapsed-time claim.
    }
}
