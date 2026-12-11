import Foundation
import XCTest
@testable import PinkhaKit

/// Genuine original Core transitions. These tests preserve the complete captured
/// authority and exercise focus as navigation, never as a substitute repository.
final class PinkhaResearchQuestionStudyFocusedWorkingSetTests: XCTestCase {
    private typealias Study = PinkhaResearchQuestionStudy
    private typealias Filter = Study.NavigationFilter
    private typealias Projection = Study.FilteredNavigationIndex

    private func question(_ n: Int, text: String? = nil, kind: PinkhaQuestionKind = .needsStudy,
                          state: PinkhaQuestionState = .open, resolution: String = "") throws -> PinkhaOpenQuestion {
        try .init(id: UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", n))!,
                  spaceID: "space", objectID: "document", blockID: "block-\(n)",
                  text: text ?? "Question \(n) — קושיה", kind: kind, state: state,
                  resolution: resolution, createdAt: Date(timeIntervalSince1970: 100 + Double(n)))
    }

    private func study(_ questions: [PinkhaOpenQuestion], at id: UUID? = nil) throws -> Study {
        try .init(questions: questions, spaceID: "space", objectID: "document",
                  snapshotID: UUID(), startingAt: id)
    }

    private func projection(_ value: inout Study, filter: Filter) throws -> Projection {
        let index = try XCTUnwrap(value.beginNavigationIndex())
        return try Projection(study: value, index: index, filter: filter)
    }

    @discardableResult
    private func focus(_ value: inout Study, filter: Filter,
                       questions: [PinkhaOpenQuestion]) throws -> Study.Action {
        let rendered = try projection(&value, filter: filter)
        let request = try XCTUnwrap(try value.beginFocusedStudy(from: rendered, currentFilter: filter))
        try request.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(request))
        return request
    }

    private func refresh(_ value: inout Study, questions: [PinkhaOpenQuestion]) throws {
        let read = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(read, questions: questions, snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
    }

    func testUnfocusedOriginalPreviousNextStillVisitEveryCapturedQuestion() throws {
        let questions = try [question(8), question(2), question(5)]
        var value = try study(questions)
        let original = value.entries
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertFalse(value.hasPrevious)
        let next = try XCTUnwrap(value.begin(.next))
        XCTAssertEqual(next.target.id, questions[1].id)
        try next.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(next))
        XCTAssertTrue(value.hasPrevious)
        XCTAssertTrue(value.hasNext)
        let previous = try XCTUnwrap(value.begin(.previous))
        XCTAssertEqual(previous.target.id, questions[0].id)
        XCTAssertTrue(value.accept(previous))
        XCTAssertEqual(value.entries, original)
        XCTAssertEqual(value.index, 0)
        XCTAssertNil(value.focusedWorkingSet)
    }

    func testExplicitFocusAdoptsOnlyAfterOriginalFullInputReadAndKeepsMatchingCurrent() throws {
        let a = try question(1, text: "match"), b = try question(2, text: "hidden")
        let c = try question(3, text: "match")
        var value = try study([a, b, c], at: c.id)
        let outer = value.reviewID, entries = value.entries
        let filter = Filter(query: "match")
        let rendered = try projection(&value, filter: filter)
        let request = try XCTUnwrap(try value.beginFocusedStudy(from: rendered, currentFilter: filter))
        XCTAssertEqual(request.kind, .select(c.id))
        XCTAssertEqual(value.phase, .checking)
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertEqual(value.current.id, c.id)
        XCTAssertEqual(value.entries, entries)
        try request.validate(questions: [c, b, a], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(request))
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id, c.id])
        XCTAssertEqual(value.focusedWorkingSet?.capturedCount, 3)
        XCTAssertEqual(value.current.id, c.id)
        XCTAssertEqual(value.reviewID, outer)
        XCTAssertFalse(value.accept(request))
    }

    func testExplicitFocusStartsAtFirstDisplayedOriginalUUIDWhenCurrentDoesNotMatch() throws {
        let a = try question(9, text: "match"), b = try question(1, text: "outside")
        let c = try question(3, text: "match")
        var value = try study([a, b, c], at: b.id)
        let request = try focus(&value, filter: .init(query: "match"), questions: [a, b, c])
        XCTAssertEqual(request.source.id, b.id)
        XCTAssertEqual(request.target.id, a.id)
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertEqual(value.index, 0)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id, c.id])
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id, c.id])
    }

    func testFocusUsesOriginalBoardQueryKindStateAndAvailabilityWithoutReplacingEntries() throws {
        let a = try question(1, text: "Café", kind: .proofToCheck, resolution: "proof אבג")
        let b = try question(2, text: "CAFE proof", kind: .proofToCheck, state: .resolved)
        let c = try question(3, text: "CAFE proof", kind: .question)
        let missing = try question(4, text: "CAFE proof", kind: .proofToCheck)
        var value = try study([a, b, c, missing])
        try refresh(&value, questions: [a, b, c])
        let original = value.entries
        let filter = Filter(query: "cafe proof", questionKind: .proofToCheck,
                            includesResolved: false, availability: .available)
        try focus(&value, filter: filter, questions: [a, b, c])
        let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [],
            questions: original.map(\.question), related: nil, query: filter.query,
            includesResolved: filter.includesResolved, questionKind: filter.questionKind)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs,
                       board.questions.filter { $0.id != missing.id }.map(\.id))
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id])
        XCTAssertEqual(value.entries, original)
        XCTAssertEqual(value.focusedWorkingSet?.filter, filter)
        XCTAssertEqual(value.missingCount, 1)
    }

    func testDuplicateLookingTextKeepsDistinctUUIDsInCapturedOrder() throws {
        let a = try question(9, text: "same"), b = try question(2, text: "same")
        let c = try question(7, text: "same")
        var value = try study([a, b, c])
        try focus(&value, filter: .init(query: "same"), questions: [c, a, b])
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id, b.id, c.id])
        XCTAssertEqual(value.focusedWorkingSet?.position(of: b.id), 1)
        XCTAssertEqual(value.position(of: c.id), 2)
        XCTAssertEqual(Set(value.focusedWorkingSet?.questionIDs ?? []).count, 3)
    }

    func testCanonicallyEquivalentQueryCannotBorrowAnotherRenderedFilterIdentity() throws {
        let a = try question(1, text: "Caf\u{00e9}")
        var value = try study([a])
        let displayed = Filter(query: "Caf\u{00e9}")
        let replacement = Filter(query: "Cafe\u{0301}")
        XCTAssertEqual(displayed.query, replacement.query)
        XCTAssertNotEqual(displayed, replacement)
        let rendered = try projection(&value, filter: displayed)
        XCTAssertThrowsError(try value.beginFocusedStudy(from: rendered, currentFilter: replacement))
        XCTAssertEqual(value.phase, .selecting)
        XCTAssertNil(value.focusedWorkingSet)
    }

    func testEmptyMatchesDoNotStartAReadOrInventAnInitialTarget() throws {
        let a = try question(1, text: "actual")
        var value = try study([a])
        let filter = Filter(query: "no match")
        let rendered = try projection(&value, filter: filter)
        XCTAssertTrue(rendered.entries.isEmpty)
        XCTAssertNil(try value.beginFocusedStudy(from: rendered, currentFilter: filter))
        XCTAssertEqual(value.phase, .selecting)
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertNotNil(value.navigationIndex)
    }

    func testOldIndexProjectionCannotStartFocusAfterReturnAndReopen() throws {
        let a = try question(1)
        var value = try study([a])
        let old = try projection(&value, filter: .init())
        let returning = try XCTUnwrap(value.beginSelection(a.id, from: old.index))
        XCTAssertTrue(value.accept(returning))
        let current = try projection(&value, filter: .init())
        XCTAssertNotEqual(current.index.id, old.index.id)
        XCTAssertThrowsError(try value.beginFocusedStudy(from: old, currentFilter: .init()))
        XCTAssertEqual(value.navigationIndex?.id, current.index.id)
        XCTAssertNil(value.focusedWorkingSet)
    }

    func testFocusActivationValidatesHiddenFullPayloadNotJustDisplayedRows() throws {
        let a = try question(1, text: "match"), hidden = try question(2, text: "hidden \u{00e9}")
        var value = try study([a, hidden])
        let filter = Filter(query: "match")
        let rendered = try projection(&value, filter: filter)
        let request = try XCTUnwrap(try value.beginFocusedStudy(from: rendered, currentFilter: filter))
        var normalized = hidden
        normalized.text = "hidden e\u{0301}"
        XCTAssertEqual(normalized.text, hidden.text)
        XCTAssertThrowsError(try request.validate(questions: [a, normalized], spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.fail(request))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertEqual(value.entries.map(\.question), [a, hidden])
    }

    func testReappearingHiddenMissingQuestionInvalidatesFocusAdmission() throws {
        let a = try question(1), absent = try question(2)
        var value = try study([a, absent])
        try refresh(&value, questions: [a])
        let filter = Filter(availability: .available)
        let rendered = try projection(&value, filter: filter)
        XCTAssertEqual(rendered.entries.map(\.id), [a.id])
        let request = try XCTUnwrap(try value.beginFocusedStudy(from: rendered, currentFilter: filter))
        XCTAssertThrowsError(try request.validate(questions: [a, absent], spaceID: "space", objectID: "document"))
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertTrue(value.fail(request))
    }

    func testFocusedNextAndPreviousSkipNonmatchesUsingOriginalIndices() throws {
        let a = try question(1, text: "yes"), b = try question(2, text: "no")
        let c = try question(3, text: "yes"), d = try question(4, text: "no")
        let questions = [a, b, c, d]
        var value = try study(questions)
        try focus(&value, filter: .init(query: "yes"), questions: questions)
        XCTAssertFalse(value.hasPrevious)
        XCTAssertTrue(value.hasNext)
        let next = try XCTUnwrap(value.begin(.next))
        XCTAssertEqual(next.source.id, a.id)
        XCTAssertEqual(next.target.id, c.id)
        try next.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(next))
        XCTAssertEqual(value.index, 2)
        XCTAssertFalse(value.hasNext)
        XCTAssertNil(value.begin(.next))
        let previous = try XCTUnwrap(value.begin(.previous))
        XCTAssertEqual(previous.target.id, a.id)
        XCTAssertTrue(value.accept(previous))
        XCTAssertEqual(value.index, 0)
        XCTAssertEqual(value.entries.map(\.id), questions.map(\.id))
    }

    func testFocusedNeighborAndOpenRequestsValidateEveryHiddenCapturedEntry() throws {
        let a = try question(1, text: "yes"), hidden = try question(2, text: "hidden")
        let c = try question(3, text: "yes")
        let kinds: [Study.ActionKind] = [.next, .open, .edit]
        for kind in kinds {
            var value = try study([a, hidden, c])
            try focus(&value, filter: .init(query: "yes"), questions: [a, hidden, c])
            let request = try XCTUnwrap(value.begin(kind))
            var changed = hidden
            changed.resolution = "a new hidden resolution"
            XCTAssertThrowsError(try request.validate(questions: [a, changed, c],
                                                       spaceID: "space", objectID: "document"))
            XCTAssertThrowsError(try request.validate(questions: [a, c],
                                                       spaceID: "space", objectID: "document"))
            XCTAssertEqual(request.source.id, a.id)
            XCTAssertTrue(value.fail(request))
            XCTAssertEqual(value.current.id, a.id)
        }
    }

    func testFocusReadRejectsForeignScopeAndDuplicateHiddenUUID() throws {
        let a = try question(1, text: "yes"), hidden = try question(2, text: "hidden")
        var value = try study([a, hidden])
        let filter = Filter(query: "yes")
        let rendered = try projection(&value, filter: filter)
        let request = try XCTUnwrap(try value.beginFocusedStudy(from: rendered, currentFilter: filter))
        XCTAssertThrowsError(try request.validate(questions: [a, hidden], spaceID: "other", objectID: "document"))
        XCTAssertThrowsError(try request.validate(questions: [a, hidden, hidden], spaceID: "space", objectID: "document"))
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertEqual(value.phase, .checking)
    }

    func testAcceptedRefreshKeepsCurrentQuestionWhenItLeavesTheFocus() throws {
        let a = try question(1), b = try question(2), c = try question(3)
        var value = try study([a, b, c], at: b.id)
        try focus(&value, filter: .init(includesResolved: false), questions: [a, b, c])
        let revision = value.focusRevision, oldCard = value.renderedCard
        var resolved = b
        resolved.state = .resolved
        try refresh(&value, questions: [c, resolved, a])
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.current.question.state, .resolved)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id, c.id])
        XCTAssertFalse(try XCTUnwrap(value.focusedWorkingSet).contains(b.id))
        XCTAssertNil(value.focusedWorkingSet?.position(of: b.id))
        XCTAssertTrue(value.hasPrevious)
        XCTAssertTrue(value.hasNext)
        XCTAssertNotEqual(value.focusRevision, revision)
        XCTAssertFalse(value.acceptsRenderedCard(oldCard))
    }

    func testZeroMatchesAfterRefreshRetainsCardAndOffersNoInventedNeighbor() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b], at: b.id)
        try focus(&value, filter: .init(includesResolved: false), questions: [a, b])
        var ra = a, rb = b
        ra.state = .resolved
        rb.state = .resolved
        try refresh(&value, questions: [rb, ra])
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [])
        XCTAssertEqual(value.focusedWorkingSet?.capturedCount, 2)
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
        XCTAssertFalse(value.hasPrevious)
        XCTAssertFalse(value.hasNext)
        XCTAssertNil(value.begin(.previous))
        XCTAssertNil(value.begin(.next))
        XCTAssertFalse(value.needsRefresh)
        XCTAssertEqual(value.phase, .reviewing)
    }

    func testOneMatchDoesNotWrapOrDropTheRestOfTheCapturedSet() throws {
        let a = try question(1, text: "no"), b = try question(2, text: "yes"), c = try question(3, text: "no")
        var value = try study([a, b, c])
        try focus(&value, filter: .init(query: "yes"), questions: [a, b, c])
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [b.id])
        XCTAssertFalse(value.hasPrevious)
        XCTAssertFalse(value.hasNext)
        XCTAssertNil(value.begin(.previous))
        XCTAssertNil(value.begin(.next))
        XCTAssertEqual(value.entries.count, 3)
    }

    func testRefreshNeverAddsNewMatchingQuestionsOrReordersCapturedUUIDs() throws {
        let a = try question(8, text: "match"), b = try question(2, text: "match")
        let newlyFound = try question(1, text: "match")
        var value = try study([a, b])
        try focus(&value, filter: .init(query: "match"), questions: [a, b])
        try refresh(&value, questions: [newlyFound, b, a])
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id, b.id])
        XCTAssertNil(value.position(of: newlyFound.id))
        XCTAssertEqual(value.focusedWorkingSet?.capturedCount, 2)
        XCTAssertEqual(value.current.id, a.id)
    }

    func testMissingAvailabilityRecomputesFromAcceptedReadAndKeepsLastText() throws {
        let a = try question(1, text: "retained אבג"), b = try question(2)
        var value = try study([a, b])
        try refresh(&value, questions: [b])
        try focus(&value, filter: .init(availability: .missing), questions: [b])
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id])
        XCTAssertTrue(value.current.isMissing)
        XCTAssertEqual(value.current.question.text, a.text)
        XCTAssertNil(value.begin(.open))
        try refresh(&value, questions: [a, b])
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [])
        XCTAssertFalse(value.current.isMissing)
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
    }

    func testAvailableFocusKeepsRemovedCurrentOutsideMatchesAtItsOriginalPosition() throws {
        let a = try question(1), b = try question(2), c = try question(3)
        var value = try study([a, b, c], at: b.id)
        try focus(&value, filter: .init(availability: .available), questions: [a, b, c])
        try refresh(&value, questions: [a, c])
        XCTAssertTrue(value.current.isMissing)
        XCTAssertEqual(value.current.question, b)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id, c.id])
        XCTAssertTrue(value.hasPrevious)
        XCTAssertTrue(value.hasNext)
        XCTAssertNil(value.begin(.edit))
        let next = try XCTUnwrap(value.begin(.next))
        try next.validate(questions: [a, c], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(next))
        XCTAssertEqual(value.current.id, c.id)
    }

    func testFailedRefreshKeepsAcceptedFocusAndRequiresTheOriginalRetryRead() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        try focus(&value, filter: .init(), questions: [a, b])
        let old = try XCTUnwrap(value.focusedWorkingSet)
        let entries = value.entries, snapshot = value.snapshotID
        let read = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(value.fail(read))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertEqual(value.focusedWorkingSet?.id, old.id)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, old.questionIDs)
        XCTAssertEqual(value.entries, entries)
        XCTAssertEqual(value.snapshotID, snapshot)
        XCTAssertNil(value.begin(.next))
        XCTAssertNil(value.beginNavigationIndex())
        XCTAssertNotNil(value.beginRefresh())
    }

    func testRefreshScopeFailureCannotPartiallyReplaceFocusOrOriginalEntries() throws {
        let a = try question(1)
        var value = try study([a])
        try focus(&value, filter: .init(), questions: [a])
        let entries = value.entries, focusID = value.focusedWorkingSet?.id
        let read = try XCTUnwrap(value.beginRefresh())
        XCTAssertThrowsError(try value.complete(read, questions: [], snapshotID: UUID(),
                                                 spaceID: "foreign", objectID: "document"))
        XCTAssertEqual(value.entries, entries)
        XCTAssertEqual(value.focusedWorkingSet?.id, focusID)
        XCTAssertTrue(value.fail(read))
        XCTAssertTrue(value.needsRefresh)
    }

    func testRetirementRejectsPendingFocusSuccessAndFailureWithoutResurrection() throws {
        let a = try question(1)
        var value = try study([a])
        let rendered = try projection(&value, filter: .init())
        let request = try XCTUnwrap(try value.beginFocusedStudy(from: rendered, currentFilter: .init()))
        value.retire()
        try request.validate(questions: [a], spaceID: "space", objectID: "document")
        XCTAssertFalse(value.accept(request))
        XCTAssertFalse(value.fail(request))
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertEqual(value.phase, .retired)
        XCTAssertNil(value.visibleReviewID)
    }

    func testOldFocusActionCannotOverwriteARefreshedNewFocus() throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta")
        var value = try study([a, b])
        let oldProjection = try projection(&value, filter: .init(query: "alpha"))
        let old = try XCTUnwrap(try value.beginFocusedStudy(from: oldProjection, currentFilter: .init(query: "alpha")))
        XCTAssertTrue(value.fail(old))
        try refresh(&value, questions: [a, b])
        try focus(&value, filter: .init(query: "beta"), questions: [a, b])
        let latest = value.focusedWorkingSet?.id
        XCTAssertFalse(value.accept(old))
        XCTAssertFalse(value.fail(old))
        XCTAssertEqual(value.focusedWorkingSet?.id, latest)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [b.id])
        XCTAssertEqual(value.current.id, b.id)
    }

    func testOriginalStateWriteAcknowledgementDoesNotRecomputeBeforeItsAcceptedRead() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        try focus(&value, filter: .init(includesResolved: false), questions: [a, b])
        let originalFocus = value.focusedWorkingSet?.id
        let write = try XCTUnwrap(value.beginStateChange(from: value.reviewContentID))
        try write.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let submitted = try XCTUnwrap(value.beginStateWrite(write, at: Date(timeIntervalSince1970: 999)))
        XCTAssertEqual(submitted.state, .resolved)
        XCTAssertEqual(value.current.question.state, .open)
        XCTAssertEqual(value.focusedWorkingSet?.id, originalFocus)
        let read = try XCTUnwrap(value.completeStateWrite(write))
        XCTAssertEqual(value.focusedWorkingSet?.id, originalFocus)
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertTrue(try value.complete(read, questions: [submitted, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [b.id])
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertEqual(value.index, 0)
        XCTAssertFalse(value.hasPrevious)
        XCTAssertTrue(value.hasNext)
    }

    func testOriginalEditorRequiresActualDismissalAndRefreshBeforeUpdatingFocus() throws {
        let a = try question(1, text: "match"), b = try question(2, text: "match")
        var value = try study([a, b])
        try focus(&value, filter: .init(query: "match"), questions: [a, b])
        let card = value.renderedCard, outer = value.reviewID
        let edit = try XCTUnwrap(value.begin(.edit))
        try edit.validate(questions: [a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(edit))
        XCTAssertNil(value.admitEditor(edit))
        XCTAssertNil(value.reviewDidDismiss(UUID()))
        let afterDismiss = try XCTUnwrap(value.reviewDidDismiss(outer))
        XCTAssertEqual(afterDismiss.id, edit.id)
        try afterDismiss.validate(questions: [a, b], spaceID: "space", objectID: "document")
        let editor = try XCTUnwrap(value.admitEditor(afterDismiss))
        XCTAssertEqual(editor.input.question, a)
        XCTAssertNil(value.editorDidDismiss(UUID()))
        let read = try XCTUnwrap(value.editorDidDismiss(editor.id))
        var edited = a
        edited.text = "changed outside query"
        XCTAssertTrue(try value.complete(read, questions: [edited, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [b.id])
        XCTAssertNotEqual(value.reviewID, outer)
        XCTAssertTrue(value.reviewIsVisible)
        XCTAssertFalse(value.acceptsRenderedCard(card))
    }

    func testClearFocusPreservesCurrentOriginalPositionAndRetiresItsSavedCard() throws {
        let a = try question(1, text: "no"), b = try question(2, text: "yes"), c = try question(3, text: "no")
        var value = try study([a, b, c])
        try focus(&value, filter: .init(query: "yes"), questions: [a, b, c])
        let card = value.renderedCard, entries = value.entries, outer = value.reviewID
        XCTAssertTrue(value.clearFocusedWorkingSet(from: card))
        XCTAssertNil(value.focusedWorkingSet)
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.index, 1)
        XCTAssertEqual(value.entries, entries)
        XCTAssertEqual(value.reviewID, outer)
        XCTAssertTrue(value.hasPrevious)
        XCTAssertTrue(value.hasNext)
        XCTAssertFalse(value.acceptsRenderedCard(card))
        XCTAssertFalse(value.clearFocusedWorkingSet(from: card))
    }

    func testClearCannotInterruptAnAdmittedReadOrAdoptAReplacementFocus() throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta")
        var value = try study([a, b])
        try focus(&value, filter: .init(), questions: [a, b])
        let old = value.renderedCard
        let read = try XCTUnwrap(value.begin(.next))
        XCTAssertFalse(value.clearFocusedWorkingSet(from: old))
        XCTAssertTrue(value.accept(read))
        try focus(&value, filter: .init(query: "beta"), questions: [a, b])
        let focusID = value.focusedWorkingSet?.id
        XCTAssertFalse(value.clearFocusedWorkingSet(from: old))
        XCTAssertEqual(value.focusedWorkingSet?.id, focusID)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [b.id])
    }

    func testRenderedCardRejectsAToBToAWhileOriginalContentIDContractIsPreserved() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let saved = value.renderedCard, content = value.reviewContentID
        let next = try XCTUnwrap(value.begin(.next))
        XCTAssertFalse(value.acceptsRenderedCard(saved))
        XCTAssertTrue(value.accept(next))
        XCTAssertEqual(value.reviewContentID, content)
        XCTAssertFalse(value.acceptsRenderedCard(saved))
        let back = try XCTUnwrap(value.begin(.previous))
        XCTAssertTrue(value.accept(back))
        XCTAssertEqual(value.current.id, a.id)
        XCTAssertEqual(value.snapshotID, saved.snapshotID)
        XCTAssertEqual(value.reviewID, saved.reviewID)
        XCTAssertEqual(value.reviewContentID, saved.contentID)
        XCTAssertNotEqual(value.cardRevision, saved.cardRevision)
        XCTAssertFalse(value.acceptsRenderedCard(saved))
        XCTAssertTrue(value.acceptsRenderedCard(value.renderedCard))
    }

    func testAcceptedRemovalRefreshPreservesLegacyContentIDButRetiresRenderedSnapshot() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let saved = value.renderedCard
        let read = try XCTUnwrap(value.beginRefreshAfterRemoval(of: value.current, from: value.reviewContentID))
        let legacyContent = value.reviewContentID
        XCTAssertTrue(try value.complete(read, questions: [a, b], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(value.reviewContentID, legacyContent)
        XCTAssertNotEqual(value.snapshotID, saved.snapshotID)
        XCTAssertFalse(value.acceptsRenderedCard(saved))
        XCTAssertTrue(value.acceptsRenderedCard(value.renderedCard))
    }

    func testRenderedCardCannotTransferToAnotherSessionWithTheSameQuestion() throws {
        let a = try question(1)
        let original = try study([a])
        var replacement = try Study(questions: [a], spaceID: "space", objectID: "document",
                                    snapshotID: original.snapshotID)
        XCTAssertEqual(replacement.current.id, original.current.id)
        XCTAssertFalse(replacement.acceptsRenderedCard(original.renderedCard))
        let card = replacement.renderedCard
        replacement.retire()
        XCTAssertFalse(replacement.acceptsRenderedCard(card))
        XCTAssertNil(replacement.focusedWorkingSet)
    }

    func testOrdinaryIndexSelectionDoesNotSilentlyReplaceAnExistingFocus() throws {
        let a = try question(1, text: "alpha"), b = try question(2, text: "beta"), c = try question(3, text: "alpha")
        var value = try study([a, b, c])
        try focus(&value, filter: .init(query: "alpha"), questions: [a, b, c])
        let focusID = value.focusedWorkingSet?.id
        let rendered = try projection(&value, filter: .init(query: "beta"))
        let selected = try rendered.target(.question(b.id), in: value, currentFilter: .init(query: "beta"))
        let action = try XCTUnwrap(value.beginSelection(selected, from: rendered.index))
        try action.validate(questions: [a, b, c], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(action))
        XCTAssertEqual(value.focusedWorkingSet?.id, focusID)
        XCTAssertEqual(value.focusedWorkingSet?.filter.query, "alpha")
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.focusedWorkingSet?.questionIDs, [a.id, c.id])
        XCTAssertTrue(value.hasPrevious)
        XCTAssertTrue(value.hasNext)
    }

    func testFailedOriginalReadRetiresBothPriorAndBusyRenderedCardActions() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b])
        let prior = value.renderedCard
        let action = try XCTUnwrap(value.begin(.next))
        let busy = value.renderedCard
        XCTAssertNotEqual(prior.cardRevision, busy.cardRevision)
        XCTAssertTrue(value.fail(action))
        XCTAssertFalse(value.acceptsRenderedCard(prior))
        XCTAssertFalse(value.acceptsRenderedCard(busy))
        XCTAssertTrue(value.acceptsRenderedCard(value.renderedCard))
        let errorCard = value.renderedCard
        let read = try XCTUnwrap(value.beginRefresh())
        let refreshing = value.renderedCard
        XCTAssertTrue(value.fail(read))
        XCTAssertFalse(value.acceptsRenderedCard(errorCard))
        XCTAssertFalse(value.acceptsRenderedCard(refreshing))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertEqual(value.current.id, a.id)
    }
}
