import Foundation
import XCTest
import PinkhaKit
@testable import Anytype

/// Exercises the actual value boundary used by PinkhaDocumentAssociationsView.
/// NSObject supplies only a UI-lifetime identity. No fake editor, account,
/// provider acknowledgement or native navigation authority is introduced.
final class PinkhaDocumentSourceOccurrenceReviewTests: XCTestCase {
    private typealias Locations = PinkhaDocumentSourceLocations
    private typealias Presentation = PinkhaDocumentSourceOccurrencePresentation
    private let scope = try! Locations.Scope(spaceID: "space", objectID: "doc")
    private let owner = NSObject()

    func testReadyOriginalProjectionIsAcceptedWithoutInventingSelection() throws {
        let context = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation()
        XCTAssertNil(model.snapshot(current: context))
        model.accept(context)
        let snapshot = try XCTUnwrap(model.snapshot(current: context))
        XCTAssertEqual(snapshot.review.rows.map(\.record.item.id), ["a"])
        XCTAssertNil(snapshot.review.selectedRow)
        XCTAssertNil(snapshot.review.position)
        XCTAssertTrue(snapshot.review.projection.input.matches(try XCTUnwrap(context.accepted).input))
    }

    func testIdleLoadingAndFailedStatesNeverExposeCachedText() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a", text: "original")])
        var model = Presentation(); model.accept(ready)
        var state = Locations.LoadState()
        let idle = context(state: state)
        XCTAssertNil(model.snapshot(current: idle))
        model.accept(idle)
        XCTAssertNil(model.snapshot(current: ready))
        model.accept(ready)
        let request = state.begin(scope: scope)
        let loading = context(state: state)
        XCTAssertNil(model.snapshot(current: loading))
        model.accept(loading)
        XCTAssertNil(model.snapshot(current: ready))
        XCTAssertTrue(state.fail(request))
        let failed = context(state: state)
        model.accept(failed)
        XCTAssertNil(model.snapshot(current: failed))
    }

    func testFailureAndUnsupportedCurrentInputBlockActionsBeforeReconciliation() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[0].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        let failure = context(state: ready.locations, failure: "original read failed")
        let unsupported = context(state: ready.locations, supported: false)
        for current in [failure, unsupported] {
            XCTAssertNil(model.snapshot(current: current))
            XCTAssertNil(model.takeReveal(ticket: selected.ticket, current: current))
            XCTAssertFalse(model.move(.next, ticket: selected.ticket, current: current))
        }
        XCTAssertEqual(model.snapshot(current: ready)?.review.selectedRowID, first.review.rows[0].id)
    }

    func testChangedOwnerHidesAcceptedRowsBeforeOnChangeAndClearsOnAcceptance() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        let otherOwner = NSObject()
        let replacement = context(state: ready.locations, owner: otherOwner)
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[0].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertNil(model.snapshot(current: replacement))
        XCTAssertNil(model.takeReveal(ticket: selected.ticket, current: replacement))
        model.accept(replacement)
        let next = try XCTUnwrap(model.snapshot(current: replacement))
        XCTAssertNil(next.review.selectedRow)
        XCTAssertNotEqual(selected.ticket, next.ticket)
        XCTAssertNil(model.snapshot(current: ready))
    }

    func testFullRawScopeIsRequiredEvenForCanonicallyEquivalentOwnerDocumentNames() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        let wrongScope = try Locations.Scope(spaceID: "other", objectID: "doc")
        let wrong = Presentation.Context(owner: ObjectIdentifier(owner), scope: wrongScope,
            locations: ready.locations, supported: true, failure: nil)
        var model = Presentation(); model.accept(wrong)
        XCTAssertNil(model.snapshot(current: wrong))
        XCTAssertNil(wrong.accepted)
        let composed = try Locations.Scope(spaceID: "caf\u{E9}", objectID: "doc")
        let decomposed = try Locations.Scope(spaceID: "cafe\u{301}", objectID: "doc")
        let projection = try Locations.Projection(input: .init(scope: composed, records: [], blocks: []))
        var state = Locations.LoadState()
        let request = state.begin(scope: composed)
        XCTAssertTrue(state.complete(request, projection: projection))
        let current = Presentation.Context(owner: ObjectIdentifier(owner), scope: decomposed,
            locations: state, supported: true, failure: nil)
        XCTAssertNil(current.accepted)
        model.accept(current)
        XCTAssertNil(model.snapshot(current: current))
    }

    func testRepeatedAcceptanceOfSameCompleteInputPreservesIndexesAndSelectionIdentity() throws {
        let ready = try context(records: [record("a", block: "a"), record("b", block: "b")],
                                blocks: [block("a"), block("b")])
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[1].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        for _ in 0..<12 { model.accept(ready) }
        let again = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(again.ticket, selected.ticket)
        XCTAssertEqual(again.review.rows.map(\.id), selected.review.rows.map(\.id))
        XCTAssertEqual(again.review.selectedRowID, selected.review.selectedRowID)
        XCTAssertEqual(again.review.position?.ordinal, 2)
    }

    func testHiddenRecordReplacementHidesOldTextAndRetiresLocalSelection() throws {
        var hidden = record("hidden", block: nil); hidden.item.providerPayload = "{\"v\":1}"
        let records = [record("a", block: "a"), hidden]
        let ready = try context(records: records, blocks: [block("a", text: "shown")])
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[0].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        hidden.item.providerPayload = "{\"v\":2}"
        let replacement = try context(records: [records[0], hidden], blocks: [block("a", text: "shown")])
        XCTAssertNotEqual(ready, replacement)
        XCTAssertNil(model.snapshot(current: replacement))
        XCTAssertNil(model.takeReveal(ticket: selected.ticket, current: replacement))
        model.accept(replacement)
        let next = try XCTUnwrap(model.snapshot(current: replacement))
        XCTAssertNil(next.review.selectedRow)
        XCTAssertNotEqual(next.ticket, selected.ticket)
        XCTAssertEqual(next.review.projection.input.records[1].item.providerPayload, "{\"v\":2}")
    }

    func testUnselectedBlockTextReplacementAlsoInvalidatesTheCompletePresentation() throws {
        let ready = try context(records: [record("a", block: "a")],
                                blocks: [block("a"), block("unselected", text: "old")])
        var model = Presentation(); model.accept(ready)
        let snapshot = try XCTUnwrap(model.snapshot(current: ready))
        let changed = try context(records: [record("a", block: "a")],
                                  blocks: [block("a"), block("unselected", text: "new")])
        XCTAssertNotEqual(ready, changed)
        XCTAssertFalse(model.select(snapshot.review.rows[0].id, ticket: snapshot.ticket, current: changed))
        XCTAssertNil(model.snapshot(current: changed))
    }

    func testSourceFocusAndUnavailableDirectSelectionUseTheProductionBoundary() throws {
        let ready = try context(records: [
            record("a", block: "a"), record("missing", block: "deleted"),
            record("other-provider", block: "b", provider: "other")
        ], blocks: [block("a"), block("b")])
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(first.review.groups.count, 2)
        XCTAssertTrue(model.focus(first.review.groups[0].id, ticket: first.ticket, current: ready))
        let focused = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(focused.review.rows.count, 2)
        let missing = try XCTUnwrap(focused.review.rows.first { !$0.canReveal })
        XCTAssertTrue(model.select(missing.id, ticket: focused.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(selected.review.position?.ordinal, 2)
        XCTAssertEqual(selected.review.position?.count, 2)
        XCTAssertEqual(selected.review.selectedRow?.unavailable, .missingBlock)
        XCTAssertNil(model.takeReveal(ticket: selected.ticket, current: ready))
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
    }

    func testPreviousNextButtonsTraverseOriginalGroupOrderIncludingUnavailableLastRow() throws {
        let ready = try context(records: [record("missing", block: "gone"), record("a", block: "a")],
                                blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        var snapshot = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.move(.next, ticket: snapshot.ticket, current: ready))
        snapshot = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(snapshot.review.selectedRow?.record.item.id, "a")
        XCTAssertTrue(model.move(.next, ticket: snapshot.ticket, current: ready))
        snapshot = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(snapshot.review.selectedRow?.record.item.id, "missing")
        XCTAssertFalse(model.move(.next, ticket: snapshot.ticket, current: ready))
        XCTAssertTrue(model.move(.previous, ticket: snapshot.ticket, current: ready))
        XCTAssertEqual(model.snapshot(current: ready)?.review.selectedRow?.record.item.id, "a")
    }

    func testOldGroupCallbackCannotChangeOrRetireNewerSelection() throws {
        let ready = try context(records: [record("a", block: "a"), record("b", block: "b", provider: "other")],
                                blocks: [block("a"), block("b")])
        var model = Presentation(); model.accept(ready)
        let old = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.focus(old.review.groups[1].id, ticket: old.ticket, current: ready))
        let focused = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(focused.review.rows[0].id, ticket: focused.ticket, current: ready))
        let current = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertFalse(model.focus(nil, ticket: old.ticket, current: ready))
        XCTAssertFalse(model.select(old.review.rows[0].id, ticket: old.ticket, current: ready))
        XCTAssertNil(model.takeReveal(ticket: old.ticket, current: ready))
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, current.ticket)
        XCTAssertEqual(model.snapshot(current: ready)?.review.selectedRowID, current.review.selectedRowID)
    }

    func testUnknownAndHiddenDirectSelectionsDoNotReplaceTheActiveSelection() throws {
        let ready = try context(records: [record("a", block: "a"), record("b", block: "b", provider: "other")],
                                blocks: [block("a"), block("b")])
        var model = Presentation(); model.accept(ready)
        let initial = try XCTUnwrap(model.snapshot(current: ready))
        let hidden = initial.review.rows[1].id
        XCTAssertTrue(model.focus(initial.review.groups[0].id, ticket: initial.ticket, current: ready))
        let focused = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(focused.review.rows[0].id, ticket: focused.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertFalse(model.select(hidden, ticket: selected.ticket, current: ready))
        XCTAssertFalse(model.select("invented-id", ticket: selected.ticket, current: ready))
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
        XCTAssertEqual(model.snapshot(current: ready)?.review.selectedRowID, selected.review.selectedRowID)
    }

    func testSynchronousLoadRetirementBlocksOldReadyValueUntilNewAcceptance() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[0].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        model.retire() // Actual View calls this before invoking its original Load callback.
        XCTAssertNil(model.snapshot(current: ready))
        XCTAssertNil(model.takeReveal(ticket: selected.ticket, current: ready))
        model.accept(ready)
        let replacement = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertNil(replacement.review.selectedRowID)
        XCTAssertNotEqual(replacement.ticket, selected.ticket)
        XCTAssertFalse(model.move(.next, ticket: selected.ticket, current: ready))
    }

    func testStopAndOriginalFailedLateCompletionCannotReviveRetiredRows() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let old = try XCTUnwrap(model.snapshot(current: ready))
        var state = Locations.LoadState()
        let request = state.begin(scope: scope)
        model.retire()
        state.invalidate()
        XCTAssertFalse(state.complete(request, projection: try XCTUnwrap(ready.accepted)))
        let stopped = context(state: state)
        model.accept(stopped)
        XCTAssertNil(model.snapshot(current: stopped))
        XCTAssertNil(model.snapshot(current: ready))
        XCTAssertFalse(model.select(old.review.rows[0].id, ticket: old.ticket, current: ready))
    }

    func testDisappearanceRetiresEvenSameOwnerAndSameCompleteInputTickets() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let old = try XCTUnwrap(model.snapshot(current: ready))
        model.retire() // Actual View's onDisappear boundary.
        model.accept(ready)
        let returned = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertNotEqual(old.ticket, returned.ticket)
        XCTAssertFalse(model.select(old.review.rows[0].id, ticket: old.ticket, current: ready))
        XCTAssertTrue(model.select(returned.review.rows[0].id, ticket: returned.ticket, current: ready))
    }

    func testRevealTicketIsConsumedBeforeExactOriginalCallbackCanBeInvoked() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[0].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        var callbackIDs: [String] = []
        if let id = model.takeReveal(ticket: selected.ticket, current: ready) { callbackIDs.append(id) }
        if let id = model.takeReveal(ticket: selected.ticket, current: ready) { callbackIDs.append(id) }
        XCTAssertEqual(callbackIDs, [first.review.rows[0].id])
        XCTAssertEqual(model.snapshot(current: ready)?.review.selectedRowID, first.review.rows[0].id)
        XCTAssertNotEqual(model.snapshot(current: ready)?.ticket, selected.ticket)
        XCTAssertEqual(try XCTUnwrap(ready.accepted).selection(rowID: callbackIDs[0])
            .resolve(current: try XCTUnwrap(ready.accepted).input), "a")
    }

    func testFullInputChangeBetweenSelectionAndRevealNeverCallsOriginalCallback() throws {
        var row = record("a", block: "a"); row.item.unknownFields = ["providerID": .string("original-shadow")]
        let ready = try context(records: [row], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[0].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        row.item.unknownFields["providerID"] = .string("changed-shadow")
        let changed = try context(records: [row], blocks: [block("a")])
        var called = false
        if model.takeReveal(ticket: selected.ticket, current: changed) != nil { called = true }
        XCTAssertFalse(called)
        XCTAssertNil(model.snapshot(current: changed))
        model.accept(changed)
        XCTAssertNil(model.snapshot(current: changed)?.review.selectedRowID)
    }

    func testProviderUnicodeAliasesStaySeparateInActualPickerData() throws {
        let ready = try context(records: [
            record("a", block: "a", provider: "caf\u{E9}"),
            record("b", block: "b", provider: "cafe\u{301}")
        ], blocks: [block("a"), block("b")])
        var model = Presentation(); model.accept(ready)
        let initial = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(initial.review.groups.count, 2)
        XCTAssertTrue(model.focus(initial.review.groups[1].id, ticket: initial.ticket, current: ready))
        let focused = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(focused.review.rows.map(\.record.item.id), ["b"])
        XCTAssertTrue(focused.review.rows[0].record.item.providerID.utf8.elementsEqual("cafe\u{301}".utf8))
    }

    func testOriginalUnavailableReasonsAndPreviewRemainVisibleInSelectedSnapshot() throws {
        let long = String(repeating: "מקור ", count: 100)
        let ready = try context(records: [record("a", block: "a"), record("missing", block: "gone")],
                                blocks: [block("a", text: long)])
        var model = Presentation(); model.accept(ready)
        var snapshot = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(snapshot.review.rows[0].preview, String(long.prefix(240)))
        XCTAssertTrue(model.select(snapshot.review.rows[1].id, ticket: snapshot.ticket, current: ready))
        snapshot = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(snapshot.review.selectedRow?.unavailable, .missingBlock)
        XCTAssertEqual(snapshot.review.position?.count, 2)
        XCTAssertFalse(try XCTUnwrap(snapshot.review.selectedRow).canReveal)
        XCTAssertNil(model.takeReveal(ticket: snapshot.ticket, current: ready))
    }

    func testContextEqualityRetainsFullHiddenWitnessAndRawFailureBytes() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        let left = context(state: ready.locations, failure: "caf\u{E9}")
        let right = context(state: ready.locations, failure: "cafe\u{301}")
        XCTAssertNotEqual(left, right)
        XCTAssertEqual(ready, context(state: ready.locations))
        let changed = try context(records: [record("a", block: "a")], blocks: [block("a", text: "new")])
        XCTAssertNotEqual(ready, changed)
        let noScope = Presentation.Context(owner: ObjectIdentifier(owner), scope: nil,
            locations: ready.locations, supported: true, failure: nil)
        XCTAssertNil(noScope.accepted)
    }

    func testCancelledOldObserverCannotRetireCurrentPresentation() async throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let initial = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(initial.review.rows[0].id, ticket: initial.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        let retained = model
        let cancelledContext = context(state: Locations.LoadState())
        let task = Task { () -> Presentation in
            var copy = retained
            withUnsafeCurrentTask { $0?.cancel() }
            copy.accept(cancelledContext)
            return copy
        }
        let after = await task.value
        XCTAssertEqual(after.snapshot(current: ready)?.ticket, selected.ticket)
        XCTAssertEqual(after.snapshot(current: ready)?.review.selectedRowID, selected.review.selectedRowID)
    }

    func testCancelledActionDoesNotConsumeOrReplaceCurrentSelection() async throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation(); model.accept(ready)
        let initial = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(initial.review.rows[0].id, ticket: initial.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        let retained = model
        let task = Task { () -> (Presentation, String?) in
            var copy = retained
            withUnsafeCurrentTask { $0?.cancel() }
            let id = copy.takeReveal(ticket: selected.ticket, current: ready)
            return (copy, id)
        }
        let (after, id) = await task.value
        XCTAssertNil(id)
        XCTAssertEqual(after.snapshot(current: ready)?.ticket, selected.ticket)
    }

    func testCoalescedLoadToIdenticalReadyUsesChangedProductionObservationKey() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation()
        let appeared = model.observation(current: ready)
        model.accept(appeared, current: ready)
        let first = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertTrue(model.select(first.review.rows[0].id, ticket: first.ticket, current: ready))
        let selected = try XCTUnwrap(model.snapshot(current: ready))
        let beforeLoad = model.observation(current: ready)

        model.retire() // The actual Load button retires before its original callback.
        // No intervening .loading Context or artificial accept(context) call.
        // This is precisely the ready value SwiftUI can see after coalescing.
        let afterLoad = model.observation(current: ready)
        XCTAssertEqual(beforeLoad.context, afterLoad.context)
        XCTAssertNotEqual(beforeLoad, afterLoad)
        XCTAssertNil(model.snapshot(current: ready))
        if beforeLoad != afterLoad { // The actual onChange equality boundary.
            model.accept(afterLoad, current: ready)
        }
        let reaccepted = try XCTUnwrap(model.snapshot(current: ready))
        XCTAssertEqual(reaccepted.review.rows.map(\.id), first.review.rows.map(\.id))
        XCTAssertNil(reaccepted.review.selectedRowID)
        XCTAssertNotEqual(reaccepted.ticket, selected.ticket)
        XCTAssertNil(model.takeReveal(ticket: selected.ticket, current: ready))
        XCTAssertEqual(model.observation(current: ready), afterLoad)
    }

    func testInvalidObservationAcceptanceDoesNotGenerateAReacceptanceLoop() throws {
        var model = Presentation()
        var state = Locations.LoadState()
        let idle = context(state: state)
        var key = model.observation(current: idle)
        model.accept(key, current: idle)
        XCTAssertEqual(model.observation(current: idle), key)
        let request = state.begin(scope: scope)
        let loading = context(state: state)
        key = model.observation(current: loading)
        model.accept(key, current: loading)
        XCTAssertEqual(model.observation(current: loading), key)
        XCTAssertTrue(state.fail(request))
        let failed = context(state: state, failure: "actual failure")
        key = model.observation(current: failed)
        for _ in 0..<3 {
            model.accept(key, current: failed)
            XCTAssertEqual(model.observation(current: failed), key)
            XCTAssertNil(model.snapshot(current: failed))
        }
    }

    func testOldReadyObservationCannotReadmitAfterCurrentFailureOrFullReplacement() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a", text: "old")])
        var model = Presentation()
        let oldKey = model.observation(current: ready)
        model.accept(oldKey, current: ready)
        let failed = context(state: ready.locations, failure: "real failure")
        let failureKey = model.observation(current: failed)
        model.accept(failureKey, current: failed)
        model.accept(oldKey, current: failed)
        XCTAssertNil(model.snapshot(current: failed))
        XCTAssertNil(model.snapshot(current: ready))

        let replacement = try context(records: [record("a", block: "a")],
                                      blocks: [block("a", text: "replacement")])
        let replacementKey = model.observation(current: replacement)
        model.accept(replacementKey, current: replacement)
        let current = try XCTUnwrap(model.snapshot(current: replacement))
        model.accept(oldKey, current: replacement)
        XCTAssertEqual(model.snapshot(current: replacement)?.ticket, current.ticket)
        XCTAssertEqual(model.snapshot(current: replacement)?.review.rows[0].preview, "replacement")
        XCTAssertNil(model.snapshot(current: ready))
    }

    func testOldObserverAfterExplicitRetirementCannotAcceptEvenIdenticalReadyInput() throws {
        let ready = try context(records: [record("a", block: "a")], blocks: [block("a")])
        var model = Presentation()
        let oldKey = model.observation(current: ready)
        model.accept(oldKey, current: ready)
        model.retire()
        let currentKey = model.observation(current: ready)
        model.accept(oldKey, current: ready)
        XCTAssertNil(model.snapshot(current: ready))
        model.accept(currentKey, current: ready)
        let current = try XCTUnwrap(model.snapshot(current: ready))
        model.accept(oldKey, current: ready)
        XCTAssertEqual(model.snapshot(current: ready)?.ticket, current.ticket)
        XCTAssertEqual(model.observation(current: ready), currentKey)
    }

    private func record(_ id: String, block: String?, provider: String = "original") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: scope.spaceID,
            target: block.map { .block(objectId: scope.objectID, blockId: $0) } ?? .object(objectId: scope.objectID)),
            item: .init(id: id, kind: .ref, role: .context, providerID: provider,
                        externalID: "reference", canonicalKey: "canonical", labelHe: "מקור"))
    }

    private func block(_ id: String, text: String = "קטע") throws -> PinkhaSemanticTextAnchorResolver.Block {
        .init(id: id, content: try .init(text: text))
    }

    private func context(records: [TorahStoredAssociationRecord],
                         blocks: [PinkhaSemanticTextAnchorResolver.Block]) throws -> Presentation.Context {
        let projection = try Locations.Projection(input: .init(scope: scope, records: records, blocks: blocks))
        var state = Locations.LoadState()
        let request = state.begin(scope: scope)
        XCTAssertTrue(state.complete(request, projection: projection))
        return context(state: state)
    }

    private func context(state: Locations.LoadState, owner alternate: NSObject? = nil,
                         supported: Bool = true, failure: String? = nil) -> Presentation.Context {
        .init(owner: ObjectIdentifier(alternate ?? owner), scope: scope,
              locations: state, supported: supported, failure: failure)
    }
}
