import XCTest
import Foundation
import Services
import AnytypeCore
import ProtobufMessages
@testable import Anytype

@MainActor
final class ObjectPropertyListOperationLifetimeTests: XCTestCase {
    func testReadonlyRejectsAllMutationsWithoutRemovingInspection() async {
        let h = ObjectRelationHarness(editable: false, preloaded: [objectRelationOption("a")])
        await h.ready()
        h.model.onClear()
        h.model.onObjectDuplicate(h.a)
        h.model.onOptionDelete(h.a)
        h.model.optionSelected(h.a)
        XCTAssertTrue(h.selected.calls.isEmpty)
        XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertEqual(h.output.opened, [h.a.screenData])
        await h.stopAndAssert()
    }

    func testOriginalDuplicateRestrictionIsEnforcedAtActionBoundary() async {
        let restricted = objectRelationOption("a", noDuplicate: true)
        let h = ObjectRelationHarness(rows: [restricted])
        await h.ready()
        h.model.onObjectDuplicate(restricted)
        XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        XCTAssertFalse(h.model.workflow.isWorking)
        await h.stopAndAssert()
    }

    func testOriginalDeletionRestrictionIsEnforcedAtActionBoundary() async {
        let restricted = objectRelationOption("a", noDelete: true)
        let h = ObjectRelationHarness(rows: [restricted])
        await h.ready()
        h.model.onOptionDelete(restricted)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertNil(h.model.workflow.confirmationID)
        await h.stopAndAssert()
    }

    func testPreCancelledCallerCannotAdmitSelection() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let caller = Task { @MainActor in h.model.optionSelected(h.b) }
        caller.cancel()
        await caller.value
        XCTAssertTrue(h.selected.calls.isEmpty)
        XCTAssertFalse(h.model.workflow.isWorking)
        await h.stopAndAssert()
    }

    func testOnePendingSelectionRejectsAllOtherMutationKinds() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.manual = true
        h.model.optionSelected(h.b)
        XCTAssertTrue(h.model.workflow.isWorking)
        await objectRelationWait { h.selected.writes.active == 1 }
        h.model.optionSelected(h.a)
        h.model.onClear()
        h.model.onObjectDuplicate(h.a)
        h.model.onOptionDelete(h.a)
        XCTAssertEqual(h.selected.calls, ["select:b"])
        XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertFalse(h.model.canDisplaySelection)
        h.selected.writes.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertTrue(h.model.workflow.originalOperationReturned)
        await h.stopAndAssert()
    }

    func testClearIsSingleAdmittedCallAndDoesNotCloseSingleSelection() async {
        let h = ObjectRelationHarness(mode: .single)
        await h.ready()
        h.selected.writes.manual = true
        h.model.onClear()
        await objectRelationWait { h.selected.writes.active == 1 }
        h.model.onClear()
        XCTAssertEqual(h.selected.calls, ["clear"])
        XCTAssertEqual(h.output.closeCount, 0)
        h.selected.writes.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.output.closeCount, 0)
        await h.stopAndAssert()
    }

    func testDuplicateIsSingleAdmittedCallWithExactOriginalID() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.actions.duplicateGate.manual = true
        h.model.onObjectDuplicate(h.a)
        await objectRelationWait { h.actions.duplicateGate.active == 1 }
        h.model.onObjectDuplicate(h.a)
        h.model.onClear()
        XCTAssertEqual(h.actions.duplicateCalls, ["a"])
        XCTAssertTrue(h.selected.calls.isEmpty)
        h.actions.duplicateGate.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.selected.calls, ["select:copy"])
        XCTAssertEqual(h.model.workflow.knownDuplicateID, "copy")
        await h.stopAndAssert()
    }

    func testDisappearanceRetainsAdmittedDuplicateUntilOriginalReturn() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.actions.duplicateGate.manual = true
        h.model.onObjectDuplicate(h.a)
        await objectRelationWait { h.actions.duplicateGate.active == 1 }
        h.model.presentationDidDisappear()
        XCTAssertTrue(h.model.workflow.isWorking)
        XCTAssertEqual(h.actions.duplicateGate.active, 1)
        XCTAssertFalse(h.actions.wasCancelledDuringDuplicate)
        h.actions.duplicateGate.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertFalse(h.actions.wasCancelledDuringDuplicate)
        XCTAssertEqual(h.model.workflow.knownDuplicateID, "copy")
        XCTAssertEqual(h.output.closeCount, 0)
        await h.stopAndAssert()
    }

    func testSelectionFailureDoesNotTreatOptimisticIDsAsSavedState() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.nextError = ObjectRelationTestFailure.failed
        h.model.optionSelected(h.b)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        await objectRelationWait { h.model.selectedOptionsIds.contains("b") }
        XCTAssertEqual(h.selected.ids, ["a", "b"])
        XCTAssertNotNil(h.model.workflow.operationError)
        XCTAssertNotNil(h.model.workflow.outcomeNotice)
        XCTAssertFalse(h.model.canDisplaySelection)
        XCTAssertFalse(h.model.canChangeOptions)
        XCTAssertFalse(h.model.canClear)
        XCTAssertEqual(h.output.closeCount, 0)
        await h.stopAndAssert()
    }

    func testClearFailureKeepsUncertaintyEvenAfterOptimisticEmptyValue() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.nextError = ObjectRelationTestFailure.failed
        h.model.onClear()
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        XCTAssertTrue(h.selected.ids.isEmpty)
        h.model.onClear()
        h.model.optionSelected(h.b)
        XCTAssertEqual(h.selected.calls, ["clear"])
        XCTAssertFalse(h.model.workflow.originalOperationReturned)
        await h.stopAndAssert()
    }

    func testKnownDuplicateIDSurvivesSelectionFailureWithoutRecreation() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.nextError = ObjectRelationTestFailure.failed
        h.model.onObjectDuplicate(h.a)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        XCTAssertEqual(h.model.workflow.knownDuplicateID, "copy")
        XCTAssertEqual(h.actions.duplicateCalls, ["a"])
        XCTAssertEqual(h.selected.calls, ["select:copy"])
        h.model.retrySearch()
        await h.model.searchTextChanged(h.model.searchKey)
        h.model.onObjectDuplicate(h.a)
        h.model.onClear()
        XCTAssertEqual(h.actions.duplicateCalls, ["a"])
        XCTAssertEqual(h.selected.calls, ["select:copy"])
        XCTAssertTrue(h.model.workflow.hasUncertainOutcome)
        await h.stopAndAssert()
    }

    func testThrownDuplicateHasNoInventedIDOrSelectionRetry() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.actions.duplicateGate.nextError = ObjectRelationTestFailure.failed
        h.model.onObjectDuplicate(h.a)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        XCTAssertNil(h.model.workflow.knownDuplicateID)
        XCTAssertTrue(h.selected.calls.isEmpty)
        h.model.onObjectDuplicate(h.a)
        XCTAssertEqual(h.actions.duplicateCalls.count, 1)
        await h.stopAndAssert()
    }

    func testEmptyDuplicateReturnCannotSelectAnInvalidID() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.actions.duplicateResult = ""
        h.model.onObjectDuplicate(h.a)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        XCTAssertNil(h.model.workflow.knownDuplicateID)
        XCTAssertTrue(h.selected.calls.isEmpty)
        XCTAssertEqual(h.actions.duplicateCalls.count, 1)
        await h.stopAndAssert()
    }

    func testSameObjectDuplicateReturnCannotToggleOriginalSelection() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.actions.duplicateResult = "a"
        h.model.onObjectDuplicate(h.a)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        XCTAssertEqual(h.selected.ids, ["a"])
        XCTAssertTrue(h.selected.calls.isEmpty)
        XCTAssertNil(h.model.workflow.knownDuplicateID)
        await h.stopAndAssert()
    }

    func testArchiveKeepsRowUntilArchiveAndUnlinkActuallyReturn() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.actions.archiveGate.manual = true
        h.selected.writes.manual = true
        h.model.onOptionDelete(h.a)
        XCTAssertEqual(h.output.deletions.count, 1)
        h.output.deletions[0](true)
        await objectRelationWait { h.actions.archiveGate.active == 1 }
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        XCTAssertTrue(h.selected.calls.isEmpty)
        h.actions.archiveGate.release()
        await objectRelationWait { h.selected.writes.active == 1 }
        XCTAssertEqual(h.model.workflow.knownArchivedID, "a")
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        h.selected.writes.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.model.options.map(\.id), ["b"])
        XCTAssertEqual(h.selected.calls, ["unlink:a"])
        XCTAssertEqual(h.actions.archiveCalls.first?.ids, ["a"])
        XCTAssertEqual(h.actions.archiveCalls.first?.value, true)
        await h.stopAndAssert()
    }

    func testArchiveThrowNeverInvokesUnlinkOrRemovesRow() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.actions.archiveGate.nextError = ObjectRelationTestFailure.failed
        h.model.onOptionDelete(h.a)
        h.output.deletions[0](true)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        XCTAssertTrue(h.selected.calls.isEmpty)
        XCTAssertNil(h.model.workflow.knownArchivedID)
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        await h.stopAndAssert()
    }

    func testArchiveReturnThenUnlinkFailureKeepsKnownPartialOutcome() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.nextError = ObjectRelationTestFailure.failed
        h.model.onOptionDelete(h.a)
        h.output.deletions[0](true)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        XCTAssertEqual(h.model.workflow.knownArchivedID, "a")
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        XCTAssertEqual(h.selected.calls, ["unlink:a"])
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        h.model.retrySearch()
        await h.model.searchTextChanged(h.model.searchKey)
        h.model.onOptionDelete(h.a)
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        XCTAssertTrue(h.actions.archiveCalls.allSatisfy(\.value))
        XCTAssertTrue(h.model.workflow.hasUncertainOutcome)
        await h.stopAndAssert()
    }

    func testOriginalSingleSelectionClosesOnceOnlyAfterReturnedWrite() async {
        let h = ObjectRelationHarness(mode: .single)
        await h.ready()
        h.selected.writes.manual = true
        h.model.optionSelected(h.b)
        await objectRelationWait { h.selected.writes.active == 1 }
        XCTAssertEqual(h.output.closeCount, 0)
        h.selected.writes.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.output.closeCount, 1)
        h.model.resumePresentation()
        h.model.resumePresentation()
        XCTAssertEqual(h.output.closeCount, 1)
        await h.stopAndAssert()
    }

    func testSingleSelectionCompletionWaitsForActualVisibleConsumer() async {
        let h = ObjectRelationHarness(mode: .single)
        await h.ready()
        h.selected.writes.manual = true
        h.model.optionSelected(h.b)
        await objectRelationWait { h.selected.writes.active == 1 }
        h.model.presentationDidDisappear()
        h.selected.writes.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.output.closeCount, 0)
        h.model.presentationDidAppear()
        XCTAssertEqual(h.output.closeCount, 1)
        await h.stopAndAssert()
    }

    func testRetiredContextDoesNotResumeAnOldSuccessfulClose() async {
        let h = ObjectRelationHarness(mode: .single)
        await h.ready()
        h.selected.writes.manual = true
        h.model.optionSelected(h.b)
        await objectRelationWait { h.selected.writes.active == 1 }
        h.model.workflow.configurationDidChange(objectRelationConfiguration(mode: .single, space: "other"))
        h.selected.writes.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        h.model.presentationDidAppear()
        h.model.resumePresentation()
        XCTAssertEqual(h.output.closeCount, 0)
        XCTAssertTrue(h.model.workflow.isRetired)
        XCTAssertNotNil(h.model.contextNotice)
        await h.stopAndAssert()
    }

    func testCancellationErrorIsUncertainAndDoesNotAllowAnotherWrite() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.nextError = CancellationError()
        h.model.optionSelected(h.b)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        h.model.onClear()
        XCTAssertEqual(h.selected.calls, ["select:b"])
        XCTAssertFalse(h.model.canChangeOptions)
        XCTAssertFalse(h.model.canDisplaySelection)
        await h.stopAndAssert()
    }

    func testReadRetryAndPublisherEmissionCannotClearWriteUncertainty() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.nextError = ObjectRelationTestFailure.failed
        h.model.onClear()
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        h.selected.emit(["a"])
        await objectRelationWait { h.model.selectedOptionsIds == ["a"] }
        h.model.retrySearch()
        await h.model.searchTextChanged(h.model.searchKey)
        h.model.presentationDidDisappear()
        h.model.presentationDidAppear()
        XCTAssertTrue(h.model.workflow.hasUncertainOutcome)
        XCTAssertFalse(h.model.canClear)
        h.model.onClear()
        XCTAssertEqual(h.selected.calls, ["clear"])
        await h.stopAndAssert()
    }

    func testReturnedOperationAllowsLaterIntentOnlyWithCurrentProjection() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.model.optionSelected(h.b)
        await objectRelationWait { !h.model.workflow.isWorking && h.selected.calls.count == 1 }
        await objectRelationWait { h.model.selectedOptionsIds == ["a", "b"] }
        XCTAssertFalse(h.model.canChangeOptions)
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertTrue(h.model.canChangeOptions)
        h.model.optionSelected(h.b)
        await objectRelationWait { !h.model.workflow.isWorking && h.selected.calls.count == 2 }
        XCTAssertEqual(h.selected.calls, ["select:b", "select:b"])
        XCTAssertFalse(h.model.workflow.hasUncertainOutcome)
        await h.stopAndAssert()
    }

    func testSuccessfulDuplicatePreservesOriginalNoAutoCloseBehavior() async {
        let h = ObjectRelationHarness(mode: .single)
        await h.ready()
        h.model.onObjectDuplicate(h.a)
        await objectRelationWait { !h.model.workflow.isWorking && h.actions.duplicateCalls.count == 1 }
        XCTAssertEqual(h.selected.calls, ["select:copy"])
        XCTAssertEqual(h.output.closeCount, 0)
        await h.stopAndAssert()
    }

    func testOldOptionCannotBypassNewOriginalRestrictionSnapshot() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.catalog = [objectRelationOption("a", noDelete: true, noDuplicate: true), h.b]
        h.model.retrySearch()
        await h.model.searchTextChanged(h.model.searchKey)
        h.model.onObjectDuplicate(h.a)
        h.model.onOptionDelete(h.a)
        h.model.optionSelected(h.a)
        XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testUncertainWriteDoesNotInventAnEditGateForOriginalInspection() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.writes.nextError = ObjectRelationTestFailure.failed
        h.model.optionSelected(h.b)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        h.model.onOpenAsObject(h.a)
        XCTAssertEqual(h.output.opened, [h.a.objectScreenData])
        XCTAssertEqual(h.selected.calls, ["select:b"])
        await h.stopAndAssert()
    }

    func testMultipleDeleteIndicesRequireExplicitSingleObjectConfirmation() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.model.onOptionDelete(with: IndexSet([0, 1]))
        XCTAssertNotNil(h.model.interactionError)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        h.model.onOptionDelete(with: IndexSet(integer: 0))
        XCTAssertEqual(h.output.deletions.count, 1)
        h.output.deletions[0](false)
        XCTAssertNil(h.model.workflow.confirmationID)
        await h.stopAndAssert()
    }

    func testRetainedDeleteCallbackRejectsReorderedQualifiedRows() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let snapshot = h.model.deletionSnapshot
        let retainedDelete = { [snapshot] (indices: IndexSet) in
            h.model.onOptionDelete(with: indices, snapshot: snapshot)
        }
        XCTAssertEqual(snapshot.options.map(\.id), ["a", "b"])
        h.selected.emit(["b", "a"])
        await objectRelationWait { h.model.selectedOptionsIds == ["b", "a"] }
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertEqual(h.model.options.map(\.id), ["b", "a"])
        XCTAssertTrue(h.model.canChangeOptions)

        retainedDelete(IndexSet(integer: 0))

        XCTAssertNotNil(h.model.interactionError)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertFalse(h.model.workflow.isWorking)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testRetainedDeleteCallbackRejectsReplacedRowsWithSameSearchKey() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let snapshot = h.model.deletionSnapshot
        let retainedDelete = { [snapshot] (indices: IndexSet) in
            h.model.onOptionDelete(with: indices, snapshot: snapshot)
        }
        h.search.catalog = [objectRelationOption("c"), h.b]
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertEqual(h.model.searchKey, snapshot.search)
        XCTAssertEqual(h.model.options.map(\.id), ["c", "b"])
        XCTAssertTrue(h.model.canChangeOptions)

        retainedDelete(IndexSet(integer: 0))

        XCTAssertNotNil(h.model.interactionError)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testRetainedDeleteCallbackRejectsChangedRowContentWithSameIDsAndSearchKey() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let snapshot = h.model.deletionSnapshot
        let retainedDelete = { [snapshot] (indices: IndexSet) in
            h.model.onOptionDelete(with: indices, snapshot: snapshot)
        }
        h.search.catalog = [
            objectRelationOption("a", title: "מקור מעודכן", noDelete: true), h.b
        ]
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertEqual(h.model.searchKey, snapshot.search)
        XCTAssertEqual(h.model.options.map(\.id), snapshot.options.map(\.id))
        XCTAssertNotEqual(h.model.options, snapshot.options)
        XCTAssertTrue(h.model.canChangeOptions)

        retainedDelete(IndexSet(integer: 0))

        XCTAssertNotNil(h.model.interactionError)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testRetainedDeleteCallbackRejectsChangedQueryEvenWhenRowsAreEqual() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let snapshot = h.model.deletionSnapshot
        let retainedDelete = { [snapshot] (indices: IndexSet) in
            h.model.onOptionDelete(with: indices, snapshot: snapshot)
        }
        h.model.searchText = "מקור חדש"
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertNotEqual(h.model.searchKey, snapshot.search)
        XCTAssertEqual(h.model.options, snapshot.options)
        XCTAssertTrue(h.model.canChangeOptions)

        retainedDelete(IndexSet(integer: 1))

        XCTAssertNotNil(h.model.interactionError)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testRetainedDeleteCallbackRejectsNewPresentationOfEqualRows() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let snapshot = h.model.deletionSnapshot
        let retainedDelete = { [snapshot] (indices: IndexSet) in
            h.model.onOptionDelete(with: indices, snapshot: snapshot)
        }
        h.model.presentationDidDisappear()
        await objectRelationWait {
            h.selected.subscriptions.active == 0 && h.readerReturned == h.readers.count
        }
        await h.ready()
        XCTAssertNotEqual(h.model.searchKey.presentation, snapshot.search.presentation)
        XCTAssertEqual(h.model.options, snapshot.options)
        XCTAssertTrue(h.model.canChangeOptions)

        retainedDelete(IndexSet(integer: 0))

        XCTAssertNotNil(h.model.interactionError)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testCurrentRenderedDeleteCallbackConfirmsAndArchivesExactlyItsOriginalRow() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let snapshot = h.model.deletionSnapshot
        let retainedDelete = { [snapshot] (indices: IndexSet) in
            h.model.onOptionDelete(with: indices, snapshot: snapshot)
        }
        XCTAssertEqual(snapshot.options[1], h.b)
        h.actions.archiveGate.manual = true

        retainedDelete(IndexSet(integer: 1))

        XCTAssertNil(h.model.interactionError)
        XCTAssertEqual(h.output.deletions.count, 1)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        h.output.deletions[0](true)
        await objectRelationWait { h.actions.archiveGate.active == 1 }
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        XCTAssertEqual(h.actions.archiveCalls[0].ids, ["b"])
        XCTAssertTrue(h.actions.archiveCalls[0].value)
        XCTAssertTrue(h.selected.calls.isEmpty)
        h.actions.archiveGate.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.selected.calls, ["unlink:b"])
        XCTAssertEqual(h.model.workflow.knownArchivedID, "b")
        XCTAssertTrue(h.model.workflow.originalOperationReturned)
        XCTAssertEqual(h.model.options.map(\.id), ["a"])

        retainedDelete(IndexSet(integer: 1))

        XCTAssertEqual(h.output.deletions.count, 1)
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        XCTAssertNotNil(h.model.interactionError)
        await h.stopAndAssert()
    }

    func testReadonlyRenderedDeleteCallbackKeepsOriginalInspectionAvailable() async {
        let option = objectRelationOption("a")
        let h = ObjectRelationHarness(editable: false, preloaded: [option])
        await h.ready()
        let snapshot = h.model.deletionSnapshot
        let retainedDelete = { [snapshot] (indices: IndexSet) in
            h.model.onOptionDelete(with: indices, snapshot: snapshot)
        }
        XCTAssertFalse(snapshot.mayDelete)

        retainedDelete(IndexSet(integer: 0))
        h.model.onOpenAsObject(option)

        XCTAssertNil(h.model.interactionError)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.output.deletions.isEmpty)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        XCTAssertEqual(h.output.opened, [option.objectScreenData])
        await h.stopAndAssert()
    }
}

@MainActor
final class ObjectRelationActionsProbe: ObjectActionsServiceProtocol {
    struct ArchiveCall {
        let ids: [String]
        let value: Bool
    }
    let duplicateGate = ObjectRelationServiceGate()
    let archiveGate = ObjectRelationServiceGate()
    var duplicateResult = "copy"
    private(set) var duplicateCalls: [String] = []
    private(set) var archiveCalls: [ArchiveCall] = []
    private(set) var wasCancelledDuringDuplicate = false

    func duplicate(objectId: String) async throws -> String {
        duplicateCalls.append(objectId)
        let result = duplicateResult
        wasCancelledDuringDuplicate = Task.isCancelled
        try await duplicateGate.wait()
        wasCancelledDuringDuplicate = wasCancelledDuringDuplicate || Task.isCancelled
        return result
    }

    func setArchive(objectIds: [String], _ isArchived: Bool) async throws {
        archiveCalls.append(ArchiveCall(ids: objectIds, value: isArchived))
        try await archiveGate.wait()
    }

    private func unexpected(_ name: String) -> ObjectRelationTestFailure {
        XCTFail("Unexpected original service call: " + name)
        return .unexpected
    }

    func createObject(name: String, typeUniqueKey: ObjectTypeUniqueKey, shouldDeleteEmptyObject: Bool,
                      shouldSelectType: Bool, shouldSelectTemplate: Bool, spaceId: String,
                      origin: ObjectOrigin, templateId: String?, createdInContext: String,
                      createdInContextRef: String, additionalDetails: [BundledDetails]) async throws -> ObjectDetails {
        throw unexpected("createObject")
    }
    func delete(objectIds: [String]) async throws { throw unexpected("delete") }
    func setPin(objectIds: [String], _ isPinned: Bool) async throws { throw unexpected("setPin") }
    func setLocked(_ isLocked: Bool, objectId: String) async throws { throw unexpected("setLocked") }
    func updateLayout(contextID: String, value: Int) async throws { throw unexpected("updateLayout") }
    func applyTemplate(objectId: String, templateId: String) async throws { throw unexpected("applyTemplate") }
    func updateBundledDetails(contextID: String, details: [BundledDetails]) async throws { throw unexpected("updateBundledDetails") }
    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws { throw unexpected("updateDetails") }
    func setInternalFlags(contextId: String, internalFlags: [Int]) async throws { throw unexpected("setInternalFlags") }
    func addObjectsToCollection(contextId: String, objectIds: [String]) async throws { throw unexpected("addObjectsToCollection") }
    func setObjectType(objectId: String, typeUniqueKey: ObjectTypeUniqueKey) async throws { throw unexpected("setObjectType") }
    func setObjectSetType(objectId: String) async throws { throw unexpected("setObjectSetType") }
    func setObjectCollectionType(objectId: String) async throws { throw unexpected("setObjectCollectionType") }
    func setSource(objectId: String, source: [String]) async throws { throw unexpected("setSource") }
    func undo(objectId: String) async throws { throw unexpected("undo") }
    func redo(objectId: String) async throws { throw unexpected("redo") }
    func move(dashboadId: String, blockId: String, dropPositionblockId: String, position: Anytype_Model_Block.Position) async throws { throw unexpected("move") }
    func createSet(name: String, iconEmoji: Emoji?, setOfObjectType: String, spaceId: String) async throws -> ObjectDetails { throw unexpected("createSet") }
}
