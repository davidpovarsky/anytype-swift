import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaResearchQuestionStudyFilteredNavigationTests: XCTestCase {
    private typealias Study = PinkhaResearchQuestionStudy
    private typealias Filter = Study.NavigationFilter
    private typealias Projection = Study.FilteredNavigationIndex

    private func question(_ n: Int, text: String? = nil, kind: PinkhaQuestionKind = .needsStudy,
                          state: PinkhaQuestionState = .open, resolution: String = "",
                          space: String = "space", object: String = "document") throws -> PinkhaOpenQuestion {
        try .init(id: UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", n))!,
                  spaceID: space, objectID: object, blockID: "block-\(n)",
                  text: text ?? "קושיה \(n) — Question", kind: kind, state: state,
                  resolution: resolution, createdAt: Date(timeIntervalSince1970: 100 + Double(n)))
    }

    private func study(_ questions: [PinkhaOpenQuestion], at id: UUID? = nil,
                       snapshot: UUID = UUID(), space: String = "space",
                       object: String = "document") throws -> Study {
        try .init(questions: questions, spaceID: space, objectID: object,
                  snapshotID: snapshot, startingAt: id)
    }

    private func refresh(_ value: inout Study, with questions: [PinkhaOpenQuestion]) throws {
        let request = try XCTUnwrap(value.beginRefresh())
        XCTAssertTrue(try value.complete(request, questions: questions, snapshotID: UUID(),
                                         spaceID: value.scope.spaceID, objectID: value.scope.objectID))
    }

    func testDefaultProjectionPreservesOriginalOrderUUIDsAndCompleteEntries() throws {
        let a = try question(8), b = try question(2), c = try question(5)
        var value = try study([a, b, c], at: b.id)
        let entries = value.entries
        let outer = value.reviewID
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let projection = try Projection(study: value, index: ticket, filter: Filter())
        XCTAssertEqual(projection.entries, entries)
        XCTAssertEqual(projection.entries.map(\.id), [a.id, b.id, c.id])
        XCTAssertEqual(projection.capturedCount, 3)
        XCTAssertEqual(projection.capturedMissingCount, 0)
        XCTAssertEqual(projection.index.originQuestionID, b.id)
        XCTAssertEqual(value.entries, entries)
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.reviewID, outer)
        XCTAssertFalse(projection.filter.isActive)
    }

    func testQueryKindAndStateAreExactlyTheExistingBoardProjection() throws {
        let questions = try [
            question(9, text: "Café אבג", kind: .question, resolution: "proof alpha"),
            question(3, text: "cafe proof", kind: .proofToCheck, state: .resolved),
            question(7, text: "סוגיה", kind: .unfinishedAnswer, resolution: "CAFÉ proof"),
            question(1, text: "other", resolution: "אבג")
        ]
        var value = try study(questions)
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        for query in ["", "  \n\t", "cafe", "CAFE proof", "אבג", "missing"] {
            for kind in [Optional<PinkhaQuestionKind>.none] + PinkhaQuestionKind.allCases.map(Optional.some) {
                for includesResolved in [false, true] {
                    let filter = Filter(query: query, questionKind: kind, includesResolved: includesResolved)
                    let projection = try Projection(study: value, index: ticket, filter: filter)
                    let original = PinkhaResearchBoardProjection(
                        spaceID: "space", sources: [], questions: questions, related: nil,
                        query: query, includesResolved: includesResolved, questionKind: kind)
                    XCTAssertEqual(projection.entries.map(\.question), original.questions)
                    XCTAssertEqual(value.entries.map(\.question), questions)
                    XCTAssertEqual(projection.capturedCount, questions.count)
                }
            }
        }
    }

    func testTermsMayMatchAcrossQuestionAndResolutionWithOriginalCaseAndDiacritics() throws {
        let a = try question(1, text: "Café discussion", resolution: "A RÉSUMÉ")
        let b = try question(2, text: "cafe only")
        let c = try question(3, text: "résumé only")
        var value = try study([c, a, b])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "  CAFE \n resume  ")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        XCTAssertEqual(projection.entries.map(\.id), [a.id])
        XCTAssertEqual(try projection.target(.question(a.id), in: value, currentFilter: filter), a.id)
        XCTAssertEqual(Data(projection.entries[0].question.text.utf8), Data(a.text.utf8))
        XCTAssertEqual(Data(projection.entries[0].question.resolution.utf8), Data(a.resolution.utf8))
        XCTAssertTrue(filter.isActive)
    }

    func testEveryOriginalKindAndOpenOnlyFilterKeepsCapturedOrder() throws {
        let questions = try PinkhaQuestionKind.allCases.enumerated().flatMap { offset, kind in
            [try question(offset * 2 + 1, kind: kind, state: .resolved),
             try question(offset * 2 + 2, kind: kind)]
        }
        var value = try study(Array(questions.reversed()))
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        for kind in PinkhaQuestionKind.allCases {
            let filter = Filter(questionKind: kind, includesResolved: false)
            let projection = try Projection(study: value, index: ticket, filter: filter)
            XCTAssertEqual(projection.entries.count, 1)
            XCTAssertEqual(projection.entries[0].question.kind, kind)
            XCTAssertEqual(projection.entries[0].question.state, .open)
            XCTAssertEqual(projection.capturedCount, 8)
        }
        XCTAssertEqual(value.entries.map(\.id), questions.reversed().map(\.id))
    }

    func testAvailabilityUsesOnlyTheOriginalAcceptedMissingWitness() throws {
        let a = try question(1), missing = try question(2, text: "retained missing text"), c = try question(3)
        var value = try study([a, missing, c])
        try refresh(&value, with: [c, a])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let all = try Projection(study: value, index: ticket, filter: Filter())
        let present = try Projection(study: value, index: ticket, filter: Filter(availability: .available))
        let absent = try Projection(study: value, index: ticket, filter: Filter(availability: .missing))
        XCTAssertEqual(all.entries.map(\.id), [a.id, missing.id, c.id])
        XCTAssertEqual(present.entries.map(\.id), [a.id, c.id])
        XCTAssertEqual(absent.entries.map(\.id), [missing.id])
        XCTAssertTrue(absent.entries[0].isMissing)
        XCTAssertEqual(Data(absent.entries[0].question.text.utf8), Data(missing.text.utf8))
        XCTAssertEqual(all.capturedMissingCount, 1)
        XCTAssertEqual(present.capturedMissingCount, 1)
        XCTAssertEqual(absent.capturedCount, 3)
    }

    func testMissingFilterCanSearchLastAcceptedResolutionWithoutInventingARead() throws {
        let a = try question(1), missing = try question(2, resolution: "התירוץ café")
        var value = try study([missing, a])
        try refresh(&value, with: [a])
        let snapshot = value.snapshotID
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "CAFE", availability: .missing)
        let projection = try Projection(study: value, index: ticket, filter: filter)
        XCTAssertEqual(projection.entries.map(\.id), [missing.id])
        XCTAssertEqual(projection.entries[0].question.resolution, missing.resolution)
        XCTAssertEqual(value.snapshotID, snapshot)
        XCTAssertEqual(value.phase, .selecting)
        XCTAssertEqual(value.entries.count, 2)
    }

    func testEmptyVisibleSliceKeepsWholeSetAndCanReturnToHiddenOrigin() throws {
        let a = try question(1), b = try question(2)
        var value = try study([a, b], at: b.id)
        let entries = value.entries
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "no-such-term")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        XCTAssertTrue(projection.entries.isEmpty)
        XCTAssertEqual(projection.capturedCount, 2)
        XCTAssertEqual(value.entries, entries)
        let id = try projection.target(.origin, in: value, currentFilter: filter)
        XCTAssertEqual(id, b.id)
        let request = try XCTUnwrap(value.beginSelection(id, from: ticket))
        XCTAssertEqual(value.phase, .checking)
        try request.validate(questions: [a, b], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(request))
        XCTAssertEqual(value.current.id, b.id)
        XCTAssertEqual(value.entries, entries)
    }

    func testFilteredOutUUIDCannotBeSelectedThroughTheRenderedProjection() throws {
        let a = try question(1, text: "visible"), hidden = try question(2, text: "hidden")
        var value = try study([a, hidden])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "visible")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        XCTAssertThrowsError(try projection.target(.question(hidden.id), in: value, currentFilter: filter))
        XCTAssertEqual(value.phase, .selecting)
        XCTAssertEqual(value.navigationIndex?.id, ticket.id)
        XCTAssertEqual(try projection.target(.question(a.id), in: value, currentFilter: filter), a.id)
    }

    func testUnknownUUIDCannotConsumeTheOriginalIndex() throws {
        var value = try study([question(1), question(2)])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let projection = try Projection(study: value, index: ticket, filter: Filter())
        XCTAssertThrowsError(try projection.target(.question(UUID()), in: value, currentFilter: Filter()))
        XCTAssertEqual(value.phase, .selecting)
        XCTAssertEqual(value.navigationIndex?.id, ticket.id)
        XCTAssertTrue(projection.matchesPresentation(in: value))
    }

    func testSelectedRowUsesOriginalFullPayloadAndOriginalPosition() throws {
        let a = try question(8, text: "other")
        let payload = String(repeating: "מַדּוּעַ é e\u{301} — long question\n", count: 128)
        let target = try question(3, text: payload, kind: .proofToCheck, resolution: "retained answer")
        var value = try study([a, target])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "long")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        let id = try projection.target(.question(target.id), in: value, currentFilter: filter)
        let request = try XCTUnwrap(value.beginSelection(id, from: ticket))
        XCTAssertEqual(request.target, value.entries[1])
        XCTAssertEqual(request.target.question.blockID, target.blockID)
        XCTAssertEqual(Data(request.target.question.text.utf8), Data(payload.utf8))
        XCTAssertEqual(Data(request.target.question.resolution.utf8), Data(target.resolution.utf8))
        XCTAssertEqual(value.position(of: id), 1)
        try request.validate(questions: [target, a], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(request))
        XCTAssertEqual(value.index, 1)
    }

    func testFilteredSelectionStillValidatesEveryHiddenPayloadField() throws {
        let shown = try question(1, text: "visible")
        let hidden = try question(2, text: "é hidden", resolution: "original resolution")
        var value = try study([shown, hidden])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "visible")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        let id = try projection.target(.question(shown.id), in: value, currentFilter: filter)
        let request = try XCTUnwrap(value.beginSelection(id, from: ticket))
        var variants: [PinkhaOpenQuestion] = []
        var changed = hidden; changed.text = "e\u{301} hidden"; variants.append(changed)
        changed = hidden; changed.resolution += " changed"; variants.append(changed)
        changed = hidden; changed.blockID = "different-block"; variants.append(changed)
        changed = hidden; changed.kind = .question; variants.append(changed)
        changed = hidden; changed.state = .resolved; variants.append(changed)
        changed = hidden; changed.updatedAt += 0.1; variants.append(changed)
        for changed in variants {
            XCTAssertThrowsError(try request.validate(questions: [shown, changed],
                                                     spaceID: "space", objectID: "document"))
        }
        XCTAssertEqual(value.current.id, shown.id)
        XCTAssertEqual(value.phase, .checking)
        try request.validate(questions: [shown, hidden], spaceID: "space", objectID: "document")
    }

    func testHiddenRemovalAndDuplicateStillRejectFilteredSelection() throws {
        let shown = try question(1, text: "visible"), hidden = try question(2, text: "hidden")
        var value = try study([shown, hidden])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "visible")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        let request = try XCTUnwrap(value.beginSelection(
            try projection.target(.question(shown.id), in: value, currentFilter: filter), from: ticket))
        XCTAssertThrowsError(try request.validate(questions: [shown], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try request.validate(questions: [shown, hidden, hidden],
                                                 spaceID: "space", objectID: "document"))
        XCTAssertTrue(value.fail(request))
        XCTAssertTrue(value.needsRefresh)
        XCTAssertNil(value.navigationIndex)
        XCTAssertEqual(value.entries.map(\.id), [shown.id, hidden.id])
    }

    func testHiddenMissingWitnessRejectsReappearanceDuringSelection() throws {
        let shown = try question(1, text: "visible"), missing = try question(2, text: "hidden")
        var value = try study([shown, missing])
        try refresh(&value, with: [shown])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(availability: .available)
        let projection = try Projection(study: value, index: ticket, filter: filter)
        let request = try XCTUnwrap(value.beginSelection(
            try projection.target(.question(shown.id), in: value, currentFilter: filter), from: ticket))
        XCTAssertThrowsError(try request.validate(questions: [shown, missing],
                                                 spaceID: "space", objectID: "document"))
        try request.validate(questions: [shown], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(request))
        XCTAssertTrue(value.entries[1].isMissing)
    }

    func testNativeReadExtrasNeverExpandOrReorderTheCapturedNavigationSet() throws {
        let a = try question(4, text: "visible"), b = try question(1, text: "visible")
        let unrelated = try question(90, text: "visible")
        var value = try study([a, b])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "visible")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        let request = try XCTUnwrap(value.beginSelection(
            try projection.target(.question(b.id), in: value, currentFilter: filter), from: ticket))
        try request.validate(questions: [unrelated, b, a], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(request))
        XCTAssertEqual(value.entries.map(\.id), [a.id, b.id])
        XCTAssertNil(value.position(of: unrelated.id))
        XCTAssertEqual(value.current.id, b.id)
    }

    func testReturnToHiddenOriginStillChecksOtherHiddenQuestions() throws {
        let origin = try question(1, text: "origin")
        let shown = try question(2, text: "visible")
        let hidden = try question(3, text: "hidden")
        var value = try study([origin, shown, hidden])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(query: "visible")
        let projection = try Projection(study: value, index: ticket, filter: filter)
        XCTAssertEqual(projection.entries.map(\.id), [shown.id])
        let request = try XCTUnwrap(value.beginSelection(
            try projection.target(.origin, in: value, currentFilter: filter), from: ticket))
        var changed = hidden; changed.resolution = "changed after rendering"
        XCTAssertThrowsError(try request.validate(questions: [origin, shown, changed],
                                                 spaceID: "space", objectID: "document"))
        try request.validate(questions: [origin, shown, hidden], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(request))
        XCTAssertEqual(value.current.id, origin.id)
    }

    func testEquivalentSearchTextStillHasRawUTF8ActionIdentity() throws {
        let q = try question(1, text: "café")
        var value = try study([q])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let composed = Filter(query: "é"), decomposed = Filter(query: "e\u{301}")
        XCTAssertEqual(composed.query, decomposed.query, "Swift display equality is not action authority.")
        XCTAssertNotEqual(composed, decomposed)
        let a = try Projection(study: value, index: ticket, filter: composed)
        let b = try Projection(study: value, index: ticket, filter: decomposed)
        XCTAssertEqual(a.entries, b.entries)
        XCTAssertThrowsError(try a.target(.question(q.id), in: value, currentFilter: decomposed))
        XCTAssertEqual(try b.target(.question(q.id), in: value, currentFilter: decomposed), q.id)
    }

    func testEveryFilterFieldParticipatesInActionIdentity() throws {
        let q = try question(1)
        var value = try study([q])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let projection = try Projection(study: value, index: ticket, filter: Filter())
        for changed in [Filter(query: " "), Filter(questionKind: .needsStudy),
                        Filter(includesResolved: false), Filter(availability: .available)] {
            XCTAssertThrowsError(try projection.target(.question(q.id), in: value, currentFilter: changed))
        }
        XCTAssertFalse(Filter(query: " \n\t").isActive)
        XCTAssertTrue(Filter(availability: .missing).isActive)
        XCTAssertTrue(Filter(includesResolved: false).isActive)
        XCTAssertTrue(Filter(questionKind: .question).isActive)
    }

    func testForeignSessionWithSameSnapshotAndPayloadCannotReuseProjection() throws {
        let questions = try [question(1), question(2)]
        let snapshot = UUID()
        var original = try study(questions, snapshot: snapshot)
        var replacement = try study(questions, snapshot: snapshot)
        let ticket = try XCTUnwrap(original.beginNavigationIndex())
        let projection = try Projection(study: original, index: ticket, filter: Filter())
        let replacementTicket = try XCTUnwrap(replacement.beginNavigationIndex())
        XCTAssertFalse(projection.matchesPresentation(in: replacement))
        XCTAssertThrowsError(try projection.target(.origin, in: replacement, currentFilter: Filter()))
        XCTAssertThrowsError(try Projection(study: replacement, index: ticket, filter: Filter()))
        XCTAssertEqual(replacement.navigationIndex?.id, replacementTicket.id)
        XCTAssertEqual(replacement.phase, .selecting)
    }

    func testSameOriginReentryRetiresTheOldFilteredIndex() throws {
        let questions = try [question(1), question(2)]
        var value = try study(questions)
        let first = try XCTUnwrap(value.beginNavigationIndex())
        let old = try Projection(study: value, index: first, filter: Filter())
        let action = try XCTUnwrap(value.beginSelection(
            try old.target(.origin, in: value, currentFilter: Filter()), from: first))
        try action.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(action))
        let second = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertEqual(first.originQuestionID, second.originQuestionID)
        XCTAssertNotEqual(first.id, second.id)
        XCTAssertThrowsError(try old.target(.origin, in: value, currentFilter: Filter()))
        let current = try Projection(study: value, index: second, filter: Filter())
        XCTAssertEqual(try current.target(.origin, in: value, currentFilter: Filter()), questions[0].id)
    }

    func testPendingOriginalReadDisablesSelectionButRetainsClosePresentationIdentity() throws {
        let questions = try [question(1), question(2)]
        var value = try study(questions)
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let projection = try Projection(study: value, index: ticket, filter: Filter())
        let action = try XCTUnwrap(value.beginSelection(
            try projection.target(.question(questions[1].id), in: value, currentFilter: Filter()), from: ticket))
        XCTAssertEqual(value.phase, .checking)
        XCTAssertTrue(projection.matchesPresentation(in: value))
        XCTAssertThrowsError(try projection.target(.origin, in: value, currentFilter: Filter()))
        XCTAssertNil(value.beginSelection(questions[0].id, from: ticket))
        XCTAssertEqual(value.current.id, questions[0].id)
        try action.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(action))
        XCTAssertFalse(projection.matchesPresentation(in: value))
    }

    func testCloseRetiresProjectionAndLateReadCannotSelect() throws {
        let questions = try [question(1), question(2)]
        var value = try study(questions)
        let review = value.reviewID
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let projection = try Projection(study: value, index: ticket, filter: Filter())
        let action = try XCTUnwrap(value.beginSelection(
            try projection.target(.question(questions[1].id), in: value, currentFilter: Filter()), from: ticket))
        value.hideReview(review)
        XCTAssertEqual(value.phase, .retired)
        XCTAssertFalse(projection.matchesPresentation(in: value))
        XCTAssertThrowsError(try projection.target(.origin, in: value, currentFilter: Filter()))
        XCTAssertFalse(value.accept(action))
        XCTAssertNil(value.reviewDidDismiss(review))
        XCTAssertEqual(value.current.id, questions[0].id)
    }

    func testRefreshWithUnchangedQuestionsStillRequiresANewSnapshotAndIndex() throws {
        let questions = try [question(1), question(2)]
        var value = try study(questions)
        let first = try XCTUnwrap(value.beginNavigationIndex())
        let old = try Projection(study: value, index: first, filter: Filter())
        XCTAssertTrue(value.invalidateNavigationIndex(first))
        try refresh(&value, with: questions)
        let second = try XCTUnwrap(value.beginNavigationIndex())
        XCTAssertNotEqual(second.snapshotID, first.snapshotID)
        XCTAssertThrowsError(try old.target(.origin, in: value, currentFilter: Filter()))
        let current = try Projection(study: value, index: second, filter: Filter())
        XCTAssertEqual(current.entries.map(\.id), questions.map(\.id))
        XCTAssertEqual(try current.target(.origin, in: value, currentFilter: Filter()), questions[0].id)
    }

    func testReturningToMissingOriginRetainsOriginalOpenAndEditRestrictions() throws {
        let missing = try question(1), present = try question(2)
        var value = try study([missing, present])
        try refresh(&value, with: [present])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let filter = Filter(availability: .available)
        let projection = try Projection(study: value, index: ticket, filter: filter)
        XCTAssertEqual(projection.entries.map(\.id), [present.id])
        let action = try XCTUnwrap(value.beginSelection(
            try projection.target(.origin, in: value, currentFilter: filter), from: ticket))
        try action.validate(questions: [present], spaceID: "space", objectID: "document")
        XCTAssertTrue(value.accept(action))
        XCTAssertTrue(value.current.isMissing)
        XCTAssertNil(value.begin(.open))
        XCTAssertNil(value.begin(.edit))
        XCTAssertEqual(value.entries.count, 2)
    }

    func testCancellationRejectsProjectionAdmissionWithoutChangingOriginalState() async throws {
        var value = try study([question(1), question(2)])
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let projection = try Projection(study: value, index: ticket, filter: Filter())
        let captured = value
        let rejected = await Task { () -> Bool in
            withUnsafeCurrentTask { $0?.cancel() }
            do {
                _ = try projection.target(.origin, in: captured, currentFilter: Filter())
                return false
            } catch is CancellationError {
                return true
            } catch {
                return false
            }
        }.value
        XCTAssertTrue(rejected)
        XCTAssertEqual(value.phase, .selecting)
        XCTAssertEqual(value.navigationIndex?.id, ticket.id)
    }

    func testRawSpaceAndDocumentScopeStayWithTheOriginalReadAuthority() throws {
        let composed = "spacé", decomposed = "space\u{301}"
        let a = try question(1, text: "visible", space: composed, object: "docé")
        var value = try study([a], space: composed, object: "docé")
        let ticket = try XCTUnwrap(value.beginNavigationIndex())
        let projection = try Projection(study: value, index: ticket, filter: Filter(query: "visible"))
        let action = try XCTUnwrap(value.beginSelection(
            try projection.target(.question(a.id), in: value, currentFilter: projection.filter), from: ticket))
        XCTAssertThrowsError(try action.validate(questions: [a], spaceID: decomposed, objectID: "docé"))
        XCTAssertThrowsError(try action.validate(questions: [a], spaceID: composed, objectID: "doce\u{301}"))
        try action.validate(questions: [a], spaceID: composed, objectID: "docé")
        XCTAssertTrue(value.accept(action))
        XCTAssertEqual(Data(value.scope.spaceID.utf8), Data(composed.utf8))
    }
}
