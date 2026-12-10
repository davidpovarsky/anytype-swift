import Foundation
import XCTest
import SwiftUI
import PinkhaKit
@testable import Anytype

/// Exercises the actual chapter and original occurrence presentation states.
/// NSObject supplies UI identity only; no fake provider or native success.
final class PinkhaDocumentSectionSourceReviewTests: XCTestCase {
    private typealias Locations = PinkhaDocumentSourceLocations
    private typealias Review = PinkhaDocumentSectionSourceReview
    private typealias Presentation = PinkhaDocumentSectionSourcePresentation
    private typealias Occurrences = PinkhaDocumentSourceOccurrencePresentation
    private let owner = NSObject()
    private let sessionOwner = NSObject()
    private let visit = UUID()
    private let contentVisit = UUID()
    private let scope = try! Locations.Scope(spaceID: "space", objectID: "doc")

    func testCompleteReadyInputStartsWithoutChapterOrOccurrenceSelection() throws {
        let context = try context()
        var model = Presentation()
        XCTAssertNil(model.snapshot(current: context))
        model.accept(model.observation(current: context), current: context)
        let snapshot = try XCTUnwrap(model.snapshot(current: context))
        XCTAssertNil(snapshot.selectedSectionID)
        XCTAssertNil(snapshot.selectedSection)
        XCTAssertEqual(snapshot.review.input.projection.rows.count, 3)
        XCTAssertTrue(snapshot.review.input.matches(context.input))
    }

    func testChapterChoiceDoesNotChangeTheOriginalWholeDocumentReview() throws {
        let context = try context()
        var model = accepted(context)
        let occurrences = original(context)
        let before = try XCTUnwrap(occurrences.snapshot(current: context.occurrences))
        let first = try XCTUnwrap(model.snapshot(current: context))
        XCTAssertTrue(model.focus(.heading("a"), ticket: first.ticket, current: context))
        let selected = try XCTUnwrap(model.snapshot(current: context))
        XCTAssertEqual(selected.selectedSection?.occurrences.map(\.row.record.item.id), ["a-link"])
        let after = try XCTUnwrap(occurrences.snapshot(current: context.occurrences))
        XCTAssertEqual(before.ticket, after.ticket)
        XCTAssertEqual(after.review.rows.count, 3)
        XCTAssertNil(after.review.selectedRow)
        XCTAssertNil(after.review.focusedSource)
    }

    func testTransferUsesActualOriginalFocusAndSelectionWithoutNativeReveal() throws {
        let context = try context()
        var model = accepted(context)
        var occurrences = original(context)
        var old = try XCTUnwrap(occurrences.snapshot(current: context.occurrences))
        XCTAssertTrue(occurrences.focus(old.review.groups.last?.id, ticket: old.ticket, current: context.occurrences))
        old = try XCTUnwrap(occurrences.snapshot(current: context.occurrences))
        XCTAssertEqual(old.review.rows.count, 1)
        let snapshot = try focus("a", model: &model, current: context)
        let id = try XCTUnwrap(snapshot.selectedSection?.occurrences.first?.id)
        XCTAssertTrue(model.transferOccurrence(id, ticket: snapshot.ticket, current: context, to: &occurrences))
        let after = try XCTUnwrap(occurrences.snapshot(current: context.occurrences))
        XCTAssertNil(after.review.focusedSource)
        XCTAssertEqual(after.review.selectedRowID, id)
        XCTAssertEqual(after.review.rows.count, 3)
        XCTAssertEqual(after.review.selectedRow?.record.item.id, "a-link")
        XCTAssertNotEqual(model.snapshot(current: context)?.ticket, snapshot.ticket)
        // Transfer made no native call and did not consume the original Reveal.
        XCTAssertTrue(after.review.selectedRow?.canReveal == true)
    }

    func testUnassignedOccurrenceCanBeInspectedButOriginalRevealRemainsUnavailable() throws {
        let context = try context()
        var model = accepted(context)
        var occurrences = original(context)
        let first = try XCTUnwrap(model.snapshot(current: context))
        XCTAssertTrue(model.focus(.unassigned, ticket: first.ticket, current: context))
        let selected = try XCTUnwrap(model.snapshot(current: context))
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertTrue(model.transferOccurrence(id, ticket: selected.ticket, current: context, to: &occurrences))
        let original = try XCTUnwrap(occurrences.snapshot(current: context.occurrences))
        XCTAssertEqual(original.review.selectedRow?.unavailable, .missingBlock)
        XCTAssertNil(occurrences.takeReveal(ticket: original.ticket, current: context.occurrences))
        XCTAssertEqual(model.snapshot(current: context)?.review.unassignedCount, 1)
    }

    func testCapturedActionCannotActAfterAnotherChapterWasChosen() throws {
        let context = try context()
        var model = accepted(context)
        var occurrences = original(context)
        let a = try focus("a", model: &model, current: context)
        let id = try XCTUnwrap(a.selectedSection?.occurrences.first?.id)
        let retained = { model.transferOccurrence(id, ticket: a.ticket, current: context, to: &occurrences) }
        XCTAssertTrue(model.focus(.heading("b"), ticket: a.ticket, current: context))
        XCTAssertFalse(retained())
        XCTAssertNil(occurrences.snapshot(current: context.occurrences)?.review.selectedRow)
        XCTAssertEqual(model.snapshot(current: context)?.selectedSectionID, .heading("b"))
    }

    func testCapturedActionCannotActAfterCloseAndReopenVisit() throws {
        let first = try context()
        var current: Presentation.Context? = first
        var model = accepted(first)
        var occurrences = original(first)
        let selected = try focus("a", model: &model, current: first)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        let retained = { model.transferOccurrence(id, ticket: selected.ticket, current: current, to: &occurrences) }
        current = try context(visit: UUID())
        XCTAssertFalse(retained())
        XCTAssertNil(model.snapshot(current: current))
        XCTAssertNil(occurrences.snapshot(current: first.occurrences)?.review.selectedRow)
    }

    func testCoalescedFacetDepartureAndReturnStillRetiresCapturedAction() throws {
        let first = try context()
        var current: Presentation.Context? = first
        var model = accepted(first)
        var occurrences = original(first)
        let selected = try focus("a", model: &model, current: first)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        let retained = { model.transferOccurrence(id, ticket: selected.ticket, current: current, to: &occurrences) }
        // Original sectionContents.presentationID changes for each facet switch,
        // even if SwiftUI never delivers a separate intermediate disappearance.
        current = try context(contentVisit: UUID())
        XCTAssertFalse(retained())
        XCTAssertNil(model.snapshot(current: current))
        XCTAssertEqual(first.input.projection.rows.map(\.id), current?.input.projection.rows.map(\.id))
        XCTAssertEqual(first.visit, current?.visit)
    }

    func testDifferentLiveSidebarCannotAdmitCapturedOriginalAction() throws {
        let first = try context()
        let other = NSObject()
        let replacement = try context(owner: other)
        var model = accepted(first)
        var occurrences = original(first)
        let selected = try focus("a", model: &model, current: first)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: replacement, to: &occurrences))
        XCTAssertNil(model.snapshot(current: replacement))
        model.accept(model.observation(current: replacement), current: replacement)
        XCTAssertNil(model.snapshot(current: replacement)?.selectedSectionID)
        XCTAssertNil(model.snapshot(current: first))
    }

    func testDifferentOriginalTorahSessionRejectsOtherwiseIdenticalInput() throws {
        let first = try context()
        let otherSession = NSObject()
        let replacement = try context(session: otherSession)
        var model = accepted(first)
        var occurrences = original(first)
        let selected = try focus("a", model: &model, current: first)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertTrue(first.input.matches(replacement.input))
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: replacement, to: &occurrences))
        XCTAssertNil(model.snapshot(current: replacement))
        XCTAssertNotEqual(first.occurrences.owner, replacement.occurrences.owner)
    }

    func testRawHeadingTitleChangeBlocksBeforeObserverReconciliation() throws {
        let first = try context(headings: [.init(id: "a", title: "caf\u{E9}", level: 1),
                                          .init(id: "b", title: "B", level: 1)])
        let replacement = try context(headings: [.init(id: "a", title: "cafe\u{301}", level: 1),
                                                .init(id: "b", title: "B", level: 1)])
        var model = accepted(first)
        var occurrences = original(first)
        let selected = try focus("a", model: &model, current: first)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertEqual(first.input.outline.rows[0].heading.title, replacement.input.outline.rows[0].heading.title)
        XCTAssertNotEqual(first, replacement)
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: replacement, to: &occurrences))
        XCTAssertNil(model.snapshot(current: replacement))
    }

    func testHiddenRecordReplacementInvalidatesWholeCurrentContext() throws {
        var hidden = record("tag", block: nil)
        hidden.item.providerPayload = "{\"edition\":1}"
        let records = [record("a-link", block: "a-body"), hidden]
        let first = try context(records: records)
        hidden.item.providerPayload = "{\"edition\":2}"
        let replacement = try context(records: [records[0], hidden])
        var model = accepted(first)
        var occurrences = original(first)
        let selected = try focus("a", model: &model, current: first)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: replacement, to: &occurrences))
        XCTAssertNil(model.snapshot(current: replacement))
        XCTAssertEqual(first.input.projection.rows.count, 1)
        XCTAssertEqual(first.input.projection.input.records[1].item.providerPayload, "{\"edition\":1}")
    }

    func testUnsupportedFailureAndLoadingCannotExposeOrTransferCachedRows() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = original(ready)
        let selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        let variants = [try context(supported: false), try context(failure: "original read failed"),
                        try context(phase: .loading), try context(phase: .failed), try context(phase: .idle)]
        for current in variants {
            XCTAssertFalse(current.accepted)
            XCTAssertNil(model.snapshot(current: current))
            XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: current, to: &occurrences))
        }
        XCTAssertNil(occurrences.snapshot(current: ready.occurrences)?.review.selectedRow)
    }

    func testMissingLiveContextCannotSelectOrTransferAfterParentDeparture() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = original(ready)
        let selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertFalse(model.focus(.heading("b"), ticket: selected.ticket, current: nil))
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: nil, to: &occurrences))
        XCTAssertNil(model.snapshot(current: nil))
        model.retire()
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences))
        XCTAssertNil(model.snapshot(current: ready))
    }

    func testTransferRequiresTheActualOriginalOccurrenceStateToBeAccepted() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = Occurrences()
        let selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences))
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
        occurrences.accept(ready.occurrences)
        XCTAssertTrue(model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences))
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.review.selectedRowID, id)
    }

    func testOriginalOccurrenceReplacementCannotBeOverwrittenByChapterHandoff() throws {
        let ready = try context()
        let other = try context(records: [record("replacement", block: "b-body")])
        var model = accepted(ready)
        var occurrences = original(other)
        let before = try XCTUnwrap(occurrences.snapshot(current: other.occurrences))
        let selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertFalse(model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences))
        XCTAssertEqual(occurrences.snapshot(current: other.occurrences)?.ticket, before.ticket)
        XCTAssertEqual(occurrences.snapshot(current: other.occurrences)?.review.rows[0].record.item.id, "replacement")
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
    }

    func testSameCompleteAcceptancePreservesChapterAndTicket() throws {
        let ready = try context()
        var model = accepted(ready)
        let selected = try focus("a", model: &model, current: ready)
        for _ in 0..<8 { model.accept(model.observation(current: ready), current: ready) }
        let after = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(after.ticket, selected.ticket)
        XCTAssertEqual(after.selectedSectionID, .heading("a"))
        XCTAssertEqual(after.review.sections.map(\.id), selected.review.sections.map(\.id))
    }

    func testExplicitRetirementRejectsOldObservationAndFreshlyAcceptsIdenticalReady() throws {
        let ready = try context()
        var model = accepted(ready)
        let oldObservation = model.observation(current: ready)
        let selected = try focus("a", model: &model, current: ready)
        model.retire()
        let nextObservation = model.observation(current: ready)
        XCTAssertNotEqual(oldObservation, nextObservation)
        model.accept(oldObservation, current: ready)
        XCTAssertNil(model.snapshot(current: ready))
        model.accept(nextObservation, current: ready)
        let next = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertNil(next.selectedSectionID)
        XCTAssertNotEqual(next.ticket, selected.ticket)
        XCTAssertEqual(model.observation(current: ready), nextObservation)
    }

    func testStaleObservedContextCannotReviveReplacedHeadingOrFailure() throws {
        let ready = try context()
        let failed = try context(failure: "failed")
        var model = accepted(ready)
        let oldObservation = model.observation(current: ready)
        model.accept(oldObservation, current: failed)
        XCTAssertNil(model.snapshot(current: failed))
        let failedObservation = model.observation(current: failed)
        model.accept(failedObservation, current: failed)
        XCTAssertEqual(model.observation(current: failed), failedObservation)
        XCTAssertNil(model.snapshot(current: ready))
        model.accept(oldObservation, current: failed)
        XCTAssertNil(model.snapshot(current: ready))
    }

    func testSameUnavailableInputAcceptanceDoesNotRegenerateObservationLoop() throws {
        let failed = try context(phase: .failed)
        var model = Presentation()
        let observation = model.observation(current: failed)
        for _ in 0..<8 {
            model.accept(observation, current: failed)
            XCTAssertEqual(model.observation(current: failed), observation)
            XCTAssertNil(model.snapshot(current: failed))
        }
        XCTAssertFalse(failed.accepted)
    }

    func testWrongSectionAndUnknownRowNeverChangeOriginalSelection() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = original(ready)
        let selected = try focus("a", model: &model, current: ready)
        let bID = try XCTUnwrap(ready.input.projection.rows.first { $0.record.item.id == "b-link" }?.id)
        XCTAssertFalse(model.transferOccurrence(bID, ticket: selected.ticket, current: ready, to: &occurrences))
        XCTAssertFalse(model.transferOccurrence("unknown", ticket: selected.ticket, current: ready, to: &occurrences))
        XCTAssertFalse(model.focus(.heading("absent"), ticket: selected.ticket, current: ready))
        XCTAssertNil(occurrences.snapshot(current: ready.occurrences)?.review.selectedRow)
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
    }

    func testCapturedTransferIsConsumedBeforeAnyRepeatedInvocation() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = original(ready)
        let selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        let captured = { model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences) }
        XCTAssertTrue(captured())
        let originalTicket = try XCTUnwrap(occurrences.snapshot(current: ready.occurrences)).ticket
        XCTAssertFalse(captured())
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.ticket, originalTicket)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.review.selectedRowID, id)
    }

    func testReturningToWholeDocumentLeavesOriginalRecordsAndSelectionIntact() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = original(ready)
        var selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertTrue(model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences))
        selected = try XCTUnwrap(model.snapshot(current: ready))
        let original = try XCTUnwrap(occurrences.snapshot(current: ready.occurrences))
        XCTAssertTrue(model.focus(nil, ticket: selected.ticket, current: ready))
        XCTAssertNil(model.snapshot(current: ready)?.selectedSectionID)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.ticket, original.ticket)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.review.rows.count, 3)
        XCTAssertTrue(original.review.projection.input.matches(ready.input.projection.input))
    }

    func testOriginalRevealStillRequiresFullCurrentInputAfterChapterTransfer() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = original(ready)
        let selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertTrue(model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences))
        let original = try XCTUnwrap(occurrences.snapshot(current: ready.occurrences))
        var blocks = ready.input.projection.input.blocks
        blocks[blocks.count - 1] = try block("b-body", text: "changed outside selected chapter")
        let changed = try context(blocks: blocks)
        XCTAssertNil(occurrences.takeReveal(ticket: original.ticket, current: changed.occurrences))
        XCTAssertEqual(occurrences.takeReveal(ticket: original.ticket, current: ready.occurrences), id)
        XCTAssertNil(occurrences.takeReveal(ticket: original.ticket, current: ready.occurrences))
    }

    func testCancelledProductionAdmissionDoesNotMutateEitherPresentation() async throws {
        let ready = try context()
        let task = Task { () -> (Bool, Presentation, Occurrences) in
            var model = PinkhaDocumentSectionSourceReviewTests.buildAccepted(ready)
            var occurrences = Occurrences(); occurrences.accept(ready.occurrences)
            let initial = model.snapshot(current: ready)
            withUnsafeCurrentTask { $0?.cancel() }
            guard let ticket = initial?.ticket else { return (true, model, occurrences) }
            let changed = model.focus(.heading("a"), ticket: ticket, current: ready)
            return (changed, model, occurrences)
        }
        let (changed, model, occurrences) = await task.value
        XCTAssertFalse(changed)
        XCTAssertNil(model.snapshot(current: ready)?.selectedSectionID)
        XCTAssertNil(occurrences.snapshot(current: ready.occurrences)?.review.selectedRow)
        XCTAssertNotNil(model.snapshot(current: ready))
    }

    @MainActor
    func testRetainedWholeDocumentReturnDoesNotScrollAfterChapterReplacement() throws {
        let ready = try context()
        var model = accepted(ready)
        let occurrences = original(ready)
        let original = try XCTUnwrap(occurrences.snapshot(current: ready.occurrences))
        let selected = try focus("a", model: &model, current: ready)
        let binding = Binding(get: { model }, set: { model = $0 })
        let action = Presentation.ReturnToWholeDocumentAction(ticket: selected.ticket)
        var scrolls = 0
        let retained = { action.perform(on: binding, current: ready) { scrolls += 1 } }

        XCTAssertTrue(model.focus(.heading("b"), ticket: selected.ticket, current: ready))
        let replacement = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertFalse(retained())
        XCTAssertEqual(scrolls, 0)
        XCTAssertEqual(model.snapshot(current: ready)?.selectedSectionID, .heading("b"))
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, replacement.ticket)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.ticket, original.ticket)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.review.rows.count, 3)
    }

    @MainActor
    func testRetainedWholeDocumentReturnRejectsChangedContextAndRetirementBeforeObservation() throws {
        let ready = try context()
        var current: Presentation.Context? = ready
        var model = accepted(ready)
        let selected = try focus("a", model: &model, current: ready)
        let binding = Binding(get: { model }, set: { model = $0 })
        let action = Presentation.ReturnToWholeDocumentAction(ticket: selected.ticket)
        var scrolls = 0
        let retained = { action.perform(on: binding, current: current) { scrolls += 1 } }
        let replacementOwner = NSObject()
        let replacements: [Presentation.Context?] = [
            nil, try context(owner: replacementOwner), try context(visit: UUID()),
            try context(contentVisit: UUID()),
            try context(records: [record("replacement", block: "b-body")])
        ]
        for replacement in replacements {
            current = replacement
            XCTAssertFalse(retained())
            XCTAssertEqual(scrolls, 0)
            XCTAssertNil(model.snapshot(current: current))
            XCTAssertEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
            XCTAssertEqual(model.snapshot(current: ready)?.selectedSectionID, .heading("a"))
        }
        current = ready
        model.retire()
        XCTAssertFalse(retained())
        XCTAssertEqual(scrolls, 0)
        XCTAssertNil(model.snapshot(current: ready))
        model.accept(model.observation(current: ready), current: ready)
        XCTAssertFalse(retained())
        XCTAssertEqual(scrolls, 0)
        XCTAssertNotEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
    }

    @MainActor
    func testWholeDocumentReturnCommitsBeforeReentrantCallbackAndScrollsOnce() throws {
        let ready = try context()
        var model = accepted(ready)
        var occurrences = original(ready)
        var selected = try focus("a", model: &model, current: ready)
        let id = try XCTUnwrap(selected.selectedSection?.occurrences.first?.id)
        XCTAssertTrue(model.transferOccurrence(id, ticket: selected.ticket, current: ready, to: &occurrences))
        selected = try XCTUnwrap(model.snapshot(current: ready))
        let original = try XCTUnwrap(occurrences.snapshot(current: ready.occurrences))
        let binding = Binding(get: { model }, set: { model = $0 })
        let action = Presentation.ReturnToWholeDocumentAction(ticket: selected.ticket)
        var scrolls = 0
        var reentrantResult: Bool?
        let retained = {
            action.perform(on: binding, current: ready) {
                scrolls += 1
                XCTAssertNil(model.snapshot(current: ready)?.selectedSectionID)
                XCTAssertNotEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
                reentrantResult = action.perform(on: binding, current: ready) { scrolls += 1 }
            }
        }

        XCTAssertTrue(retained())
        XCTAssertEqual(reentrantResult, false)
        XCTAssertEqual(scrolls, 1)
        XCTAssertFalse(retained())
        XCTAssertEqual(scrolls, 1)
        XCTAssertNil(model.snapshot(current: ready)?.selectedSectionID)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.ticket, original.ticket)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.review.selectedRowID, id)
        XCTAssertEqual(occurrences.snapshot(current: ready.occurrences)?.review.rows.map(\.id), original.review.rows.map(\.id))
        XCTAssertTrue(original.review.projection.input.matches(ready.input.projection.input))
        let cleared = try XCTUnwrap(model.snapshot(current: ready))
        let noChapter = Presentation.ReturnToWholeDocumentAction(ticket: cleared.ticket)
        XCTAssertFalse(noChapter.perform(on: binding, current: ready) { scrolls += 1 })
        XCTAssertEqual(scrolls, 1)
    }

    private func accepted(_ current: Presentation.Context) -> Presentation { Self.buildAccepted(current) }

    private static func buildAccepted(_ current: Presentation.Context) -> Presentation {
        var result = Presentation()
        result.accept(result.observation(current: current), current: current)
        return result
    }

    private func original(_ current: Presentation.Context) -> Occurrences {
        var result = Occurrences(); result.accept(current.occurrences); return result
    }

    private func focus(_ heading: String, model: inout Presentation,
                       current: Presentation.Context) throws -> Presentation.Snapshot {
        let before = try XCTUnwrap(model.snapshot(current: current))
        XCTAssertTrue(model.focus(.heading(heading), ticket: before.ticket, current: current))
        return try XCTUnwrap(model.snapshot(current: current))
    }

    private func context(records: [TorahStoredAssociationRecord]? = nil,
                         blocks: [PinkhaSemanticTextAnchorResolver.Block]? = nil,
                         headings: [PinkhaDocumentOutline.Heading]? = nil,
                         owner: NSObject? = nil, session: NSObject? = nil,
                         visit: UUID? = nil, contentVisit: UUID? = nil,
                         supported: Bool = true, failure: String? = nil,
                         phase: Locations.LoadState.Phase = .ready) throws -> Presentation.Context {
        let rows = records ?? [record("a-link", block: "a-body"),
            record("b-link", block: "b-body", key: "other"), record("missing", block: "gone", key: "unavailable")]
        let completeBlocks = try blocks ?? [block("doc"), block("a"), block("a-body"), block("b"), block("b-body")]
        let outline = try PinkhaDocumentOutline(headings: headings
            ?? [.init(id: "a", title: "A", level: 1), .init(id: "b", title: "B", level: 1)])
        let projection = try Locations.Projection(input: .init(scope: scope, records: rows, blocks: completeBlocks))
        var state = Locations.LoadState()
        if phase != .idle {
            let request = state.begin(scope: scope)
            if phase == .ready { XCTAssertTrue(state.complete(request, projection: projection)) }
            if phase == .failed { XCTAssertTrue(state.fail(request)) }
        }
        let input = try Review.Input(projection: projection, outline: outline, orderedBlockIDs: completeBlocks.map(\.id))
        return .init(owner: ObjectIdentifier(owner ?? self.owner), visit: visit ?? self.visit,
            contentVisit: contentVisit ?? self.contentVisit,
            occurrences: .init(owner: ObjectIdentifier(session ?? sessionOwner), scope: scope,
                               locations: state, supported: supported, failure: failure), input: input)
    }

    private func record(_ id: String, block: String?, key: String = "canonical") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: scope.spaceID,
            target: block.map { .block(objectId: scope.objectID, blockId: $0) } ?? .object(objectId: scope.objectID)),
            item: .init(id: id, kind: .ref, role: .context, providerID: "original",
                        externalID: "reference", canonicalKey: key, labelHe: "מקור"))
    }

    private func block(_ id: String, text: String = "קטע") throws -> PinkhaSemanticTextAnchorResolver.Block {
        .init(id: id, content: try .init(text: text))
    }
}
