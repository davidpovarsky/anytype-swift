import XCTest
import Foundation
import Combine
import Services
import AnytypeCore
@testable import Anytype

@MainActor
final class ObjectPropertyUnlinkLifetimeTests: XCTestCase {
    func testExplicitUnlinkCallsOnlyTheOriginalRelationRemovalAPI() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "b"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            actions.unlink()
            XCTAssertTrue(h.model.workflow.isWorking)
            XCTAssertEqual(h.model.workflow.operation, .unlink)
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            await objectRelationWait { h.selected.calls == ["unlink:a"] && !h.model.workflow.isWorking }
            await objectRelationWait { h.model.selectedOptionsIds == ["b"] }
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertEqual(h.selected.ids, ["b"])
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["b"])
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
            XCTAssertTrue(h.output.deletions.isEmpty)
            XCTAssertEqual(h.output.closeCount, 0)
            XCTAssertNil(h.model.unlinkTargetID)
        }
    }

    func testUnknownTargetCanRemoveOnlyItsKnownCanonicalRelation() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["missing", "a"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "missing")
            XCTAssertFalse(actions.canOpen)
            XCTAssertTrue(actions.canUnlink)
            actions.unlink()
            await objectRelationWait { h.selected.calls == ["unlink:missing"] && !h.model.workflow.isWorking }
            XCTAssertEqual(h.selected.ids, ["a"])
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertTrue(h.output.deletions.isEmpty)
        }
    }

    func testObjectDeleteRestrictionDoesNotBecomeAnUnrelatedPropertyEditRestriction() async throws {
        let option = objectRelationOption("a", noDelete: true, noDuplicate: true)
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(rows: [option])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            XCTAssertTrue(actions.canUnlink)
            actions.unlink()
            await objectRelationWait { h.selected.calls == ["unlink:a"] && !h.model.workflow.isWorking }
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
            XCTAssertTrue(h.output.deletions.isEmpty)
        }
    }

    func testSynchronousUnlinkReservationRejectsAnotherRenderedRowAndOtherWrites() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "b"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let first = try objectSelectionReviewActions(h, id: "a")
            let second = try objectSelectionReviewActions(h, id: "b")
            h.selected.writes.manual = true
            first.unlink()
            XCTAssertTrue(h.model.workflow.isWorking)
            second.unlink()
            first.unlink()
            h.model.onClear()
            h.model.optionSelected(h.b)
            h.model.onObjectDuplicate(h.a)
            h.model.onOptionDelete(h.a)
            await objectRelationWait { h.selected.writes.active == 1 }
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
            XCTAssertTrue(h.output.deletions.isEmpty)
            h.selected.writes.release()
            await objectRelationWait { !h.model.workflow.isWorking }
        }
    }

    func testOptimisticPublicationDoesNotRemoveThePendingRenderedTarget() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let before = h.model.selectionReviewSnapshot.rows
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.manual = true
            actions.unlink()
            await objectRelationWait { h.selected.writes.active == 1 && h.model.selectedOptionsIds.isEmpty }
            XCTAssertTrue(h.selected.ids.isEmpty)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows, before)
            XCTAssertFalse(h.model.selectionReviewSnapshot.representsCurrentSelection)
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayUnlink)
            XCTAssertNil(h.model.selectionReviewEmptyMessage)
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertFalse(h.model.workflow.originalOperationReturned)
            h.selected.writes.release()
            await objectRelationWait { !h.model.workflow.isWorking }
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.model.selectionReviewSnapshot.rows.isEmpty)
            XCTAssertTrue(h.model.selectionReviewSnapshot.representsCurrentSelection)
        }
    }

    func testOptimisticRemovalThenThrowRetainsUnknownOutcomeAndTheOriginalTarget() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.nextError = ObjectRelationTestFailure.failed
            actions.unlink()
            await objectRelationWait { h.model.workflow.hasUncertainOutcome && h.model.selectedOptionsIds.isEmpty }
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.selected.ids.isEmpty)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["a"])
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertFalse(h.model.selectionReviewSnapshot.representsCurrentSelection)
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayUnlink)
            XCTAssertNil(h.model.selectionReviewEmptyMessage)
            XCTAssertNotNil(h.model.workflow.outcomeNotice)
            XCTAssertFalse(h.model.workflow.originalOperationReturned)
            actions.unlink()
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        }
    }

    func testCancellationErrorRemainsUncertainWithoutASecondUnlink() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.nextError = CancellationError()
            actions.unlink()
            await objectRelationWait { h.model.workflow.hasUncertainOutcome }
            h.model.retrySearch()
            await h.model.searchTextChanged(h.model.searchKey)
            let newActions = try objectSelectionReviewActions(h, id: "a")
            XCTAssertFalse(newActions.canUnlink)
            newActions.unlink()
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        }
    }

    func testDisappearanceRetainsAdmittedUnlinkAndDefersItsVisibleContinuation() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.manual = true
            actions.unlink()
            await objectRelationWait { h.selected.writes.active == 1 }
            h.model.presentationDidDisappear()
            XCTAssertTrue(h.model.workflow.isWorking)
            XCTAssertEqual(h.selected.writes.active, 1)
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            h.selected.writes.release()
            await objectRelationWait { !h.model.workflow.isWorking }
            XCTAssertTrue(h.model.workflow.originalOperationReturned)
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertEqual(h.output.closeCount, 0)
            h.model.presentationDidAppear()
            XCTAssertNil(h.model.unlinkTargetID)
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            h.model.resumePresentation()
            XCTAssertEqual(h.selected.calls.count, 1)
        }
    }

    func testCoordinatedUnlinkContinuationWaitsForTheActualOriginalParent() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(coordinated: true)) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            let parent = try XCTUnwrap(h.coordinator)
            h.selected.writes.manual = true
            actions.unlink()
            await objectRelationWait { h.selected.writes.active == 1 }
            parent.parentDidDisappear()
            h.selected.writes.release()
            await objectRelationWait { !h.model.workflow.isWorking }
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertFalse(parent.workflow.canPublish)
            h.model.resumePresentation()
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            parent.parentDidAppear(configuration: h.configuration)
            XCTAssertNil(h.model.unlinkTargetID)
            XCTAssertFalse(parent.dismiss)
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
        }
    }

    func testRetiredOriginalScopeCannotResumeAnOldSuccessfulUnlink() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.manual = true
            actions.unlink()
            await objectRelationWait { h.selected.writes.active == 1 }
            h.model.workflow.configurationDidChange(objectRelationConfiguration(space: "replacement"))
            h.selected.writes.release()
            await objectRelationWait { !h.model.workflow.isWorking }
            h.model.presentationDidAppear()
            h.model.resumePresentation()
            XCTAssertTrue(h.model.workflow.isRetired)
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayUnlink)
            actions.unlink()
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            XCTAssertTrue(h.output.opened.isEmpty)
        }
    }

    func testConsumedUnlinkCannotReplayAfterTheSameIDIsSelectedAgain() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "a")
            old.unlink()
            await objectRelationWait { !h.model.workflow.isWorking && h.model.selectedOptionsIds.isEmpty }
            h.selected.emit(["a"])
            await objectRelationWait { h.model.selectedOptionsIds == ["a"] }
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.model.selectionReviewSnapshot.mayUnlink)
            old.unlink()
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            let fresh = try objectSelectionReviewActions(h, id: "a")
            fresh.unlink()
            await objectRelationWait { !h.model.workflow.isWorking && h.selected.calls.count == 2 }
            XCTAssertEqual(h.selected.calls, ["unlink:a", "unlink:a"])
        }
    }

    func testRetainedUnlinkCannotActAfterQueryChanges() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "a")
            h.model.searchText = "other"
            await h.model.searchTextChanged(h.model.searchKey)
            old.unlink()
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(h.model.workflow.isWorking)
            XCTAssertEqual(h.selected.ids, ["a"])
        }
    }

    func testRetainedUnlinkCannotActAfterReturningToTheCatalogue() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "a")
            h.model.setReviewMode(.all)
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.model.canChangeOptions)
            old.unlink()
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(h.model.workflow.isWorking)
            XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        }
    }

    func testRetainedUnlinkCannotActInANewPresentationOfEqualRows() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "a")
            h.model.presentationDidDisappear()
            await objectRelationWait { h.readerReturned == h.readers.count }
            await h.ready()
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["a"])
            old.unlink()
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(h.model.workflow.isWorking)
            XCTAssertTrue(h.model.selectionReviewSnapshot.mayUnlink)
        }
    }

    func testReorderedCurrentSelectionRejectsTheOldRenderedUnlink() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "b"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "a")
            h.selected.emit(["b", "a"])
            await objectRelationWait { h.model.selectedOptionsIds == ["b", "a"] }
            await h.model.searchTextChanged(h.model.searchKey)
            old.unlink()
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["b", "a"])
            XCTAssertFalse(h.model.workflow.isWorking)
        }
    }

    func testEqualRefreshStillRetiresThePreviousRenderedAction() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "a")
            let before = h.model.selectionReviewSnapshot
            await h.model.searchTextChanged(h.model.searchKey)
            let after = h.model.selectionReviewSnapshot
            XCTAssertEqual(before.rows, after.rows)
            XCTAssertNotEqual(before.revision, after.revision)
            old.unlink()
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(h.model.workflow.isWorking)
        }
    }

    func testUnresolvedRowBecomingResolvedRequiresANewRenderedIntent() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["missing"], rows: [])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "missing")
            h.search.catalog = [objectRelationOption("missing", title: "Now available")]
            h.model.retrySearch()
            await h.model.searchTextChanged(h.model.searchKey)
            old.unlink()
            XCTAssertTrue(h.selected.calls.isEmpty)
            let current = try objectSelectionReviewActions(h, id: "missing")
            XCTAssertTrue(current.canOpen)
            XCTAssertTrue(current.canUnlink)
        }
    }

    func testFabricatedRowOutsideTheCanonicalMembershipCannotUnlink() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let snapshot = h.model.selectionReviewSnapshot
            let forged = ObjectPropertyListViewModel.SelectionReviewRow(id: "b", option: h.b)
            let actions = h.model.selectionReviewActions(for: forged, snapshot: snapshot)
            XCTAssertFalse(actions.canUnlink)
            XCTAssertFalse(actions.canOpen)
            actions.unlink()
            actions.open()
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertEqual(h.selected.ids, ["a"])
        }
    }

    func testRemovedPublisherMembershipRejectsAnOldActionBeforeAnyResolution() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.emit([])
            await objectRelationWait { h.model.selectedOptionsIds.isEmpty }
            actions.unlink()
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(h.model.workflow.isWorking)
            XCTAssertFalse(h.model.selectionReviewSnapshot.representsCurrentSelection)
        }
    }

    func testPreCancelledUIActionDoesNotAdmitAnUnlink() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            let caller = Task { @MainActor in actions.unlink() }
            caller.cancel()
            await caller.value
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(h.model.workflow.isWorking)
            XCTAssertNil(h.model.unlinkTargetID)
        }
    }

    func testSearchModePublisherAndSameConsumerReopenCannotEraseUncertainty() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.nextError = ObjectRelationTestFailure.failed
            actions.unlink()
            await objectRelationWait { h.model.workflow.hasUncertainOutcome }
            h.selected.emit(["a"])
            await objectRelationWait { h.model.selectedOptionsIds == ["a"] }
            h.model.setReviewMode(.all)
            h.model.retrySearch()
            await h.model.searchTextChanged(h.model.searchKey)
            await enterObjectSelectionReview(h)
            h.model.searchText = "different"
            await h.model.searchTextChanged(h.model.searchKey)
            h.model.presentationDidDisappear()
            await objectRelationWait { h.readerReturned == h.readers.count }
            await h.ready()
            XCTAssertTrue(h.model.workflow.hasUncertainOutcome)
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayUnlink)
            XCTAssertFalse(h.model.canClear)
            XCTAssertFalse(h.model.canChangeOptions)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["a"])
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
        }
    }

    func testSingleSelectionUnlinkNeverSelectsAnotherObjectOrClosesTheSheet() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(mode: .single)) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            actions.unlink()
            await objectRelationWait { !h.model.workflow.isWorking && h.selected.calls == ["unlink:a"] }
            XCTAssertTrue(h.selected.ids.isEmpty)
            XCTAssertEqual(h.output.closeCount, 0)
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        }
    }

    func testOriginalDeleteStillArchivesAfterReturningFromSelectedReview() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            h.model.setReviewMode(.all)
            await h.model.searchTextChanged(h.model.searchKey)
            h.model.onOptionDelete(h.a)
            XCTAssertEqual(h.output.deletions.count, 1)
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            h.output.deletions[0](true)
            await objectRelationWait { !h.model.workflow.isWorking && h.actions.archiveCalls.count == 1 }
            XCTAssertEqual(h.actions.archiveCalls[0].ids, ["a"])
            XCTAssertTrue(h.actions.archiveCalls[0].value)
            XCTAssertEqual(h.model.workflow.knownArchivedID, "a")
            XCTAssertEqual(h.model.workflow.operation, .archive)
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
        }
    }


    func testSameCoordinatorReplacementRetainsTheUncertainUnlinkTarget() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(coordinated: true)) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let parent = try XCTUnwrap(h.coordinator)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.nextError = ObjectRelationTestFailure.failed
            actions.unlink()
            await objectRelationWait { parent.workflow.hasUncertainOutcome }
            h.model.presentationDidDisappear()
            await objectRelationWait { h.readerReturned == h.readers.count }
            let replacement = ObjectPropertyListViewModel(
                data: parent.data, output: parent, workflow: parent.workflow,
                selectedOptionsModel: h.selected, objectActionsService: h.actions
            )
            replacement.presentationDidAppear()
            let reader = Task {
                await replacement.startSelectedOptionsSubscription(replacement.readerKey)
            }
            await objectRelationWait { replacement.hasSelectionSnapshot }
            replacement.setReviewMode(.selected)
            await replacement.searchTextChanged(replacement.searchKey)
            XCTAssertTrue(replacement.workflow.hasUncertainOutcome)
            XCTAssertEqual(replacement.unlinkTargetID, "a")
            XCTAssertFalse(replacement.selectionReviewSnapshot.representsCurrentSelection)
            XCTAssertFalse(replacement.selectionReviewSnapshot.mayUnlink)
            XCTAssertNil(replacement.selectionReviewEmptyMessage)
            XCTAssertFalse(replacement.canClear)
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            replacement.presentationDidDisappear()
            await reader.value
            XCTAssertEqual(h.selected.subscriptions.active, 0)
        }
    }

    func testReplacementBeforeSuccessfulUnlinkReturnConsumesTheSharedContinuation() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "b"], coordinated: true)) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let parent = try XCTUnwrap(h.coordinator)
            let original = try objectSelectionReviewActions(h, id: "a")
            h.selected.writes.manual = true
            original.unlink()
            await objectRelationWait {
                h.selected.writes.active == 1 && h.model.selectedOptionsIds == ["b"]
            }
            XCTAssertTrue(parent.workflow.isWorking)
            XCTAssertEqual(parent.workflow.unlinkTargetID, "a")
            h.model.presentationDidDisappear()
            await objectRelationWait { h.readerReturned == h.readers.count }
            XCTAssertFalse(h.model.isVisible)
            XCTAssertTrue(parent.workflow.canPublish)

            let replacement = ObjectPropertyListViewModel(
                data: parent.data, output: parent, workflow: parent.workflow,
                selectedOptionsModel: h.selected, objectActionsService: h.actions
            )
            replacement.presentationDidAppear()
            let reader = Task {
                await replacement.startSelectedOptionsSubscription(replacement.readerKey)
            }
            await objectRelationWait {
                replacement.hasSelectionSnapshot && replacement.selectedOptionsIds == ["b"]
            }
            replacement.setReviewMode(.selected)
            await replacement.searchTextChanged(replacement.searchKey)
            XCTAssertTrue(replacement.isVisible)
            XCTAssertTrue(parent.workflow.isWorking)
            XCTAssertTrue(parent.workflow.canPublish)
            XCTAssertFalse(parent.workflow.originalOperationReturned)
            XCTAssertFalse(parent.workflow.canAdmit)

            h.selected.writes.release()
            await objectRelationWait { !parent.workflow.isWorking }
            // No extra appear/resume, parent visibility event or second write:
            // the actual return must consume the exact shared continuation.
            XCTAssertTrue(parent.workflow.originalOperationReturned)
            XCTAssertFalse(parent.workflow.hasUncertainOutcome)
            XCTAssertTrue(parent.workflow.canPublish)
            XCTAssertTrue(parent.workflow.canAdmit)
            XCTAssertNil(replacement.unlinkTargetID)
            XCTAssertFalse(h.model.isVisible)
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            XCTAssertEqual(h.selected.writes.active, 0)

            do {
                await replacement.searchTextChanged(replacement.searchKey)
                let snapshot = replacement.selectionReviewSnapshot
                let row = try XCTUnwrap(snapshot.visibleRows.first { $0.id == "b" })
                let current = replacement.selectionReviewActions(for: row, snapshot: snapshot)
                XCTAssertTrue(snapshot.representsCurrentSelection)
                XCTAssertEqual(snapshot.rows.map(\.id), ["b"])
                XCTAssertTrue(current.canUnlink)
                XCTAssertEqual(h.selected.calls, ["unlink:a"])
                XCTAssertTrue(h.actions.archiveCalls.isEmpty)
                XCTAssertTrue(h.output.deletions.isEmpty)
                XCTAssertFalse(parent.dismiss)
            } catch {
                replacement.presentationDidDisappear()
                await reader.value
                throw error
            }
            replacement.presentationDidDisappear()
            await reader.value
            XCTAssertEqual(h.selected.subscriptions.active, 0)
        }
    }

    func testAdmittedUnlinkRetainsOriginalTaskLocalAndSurvivesCallerCancellation() async throws {
        let h = ObjectRelationHarness()
        let producer = ObjectSelectionUnlinkRecordingProducer(config: h.configuration)
        let data = ObjectPropertyListData(
            configuration: h.configuration, interactor: h.search,
            relationSelectedOptionsModel: PropertySelectedOptionsModel(config: h.configuration, selectedOptionsIds: ["a"])
        )
        let model = ObjectPropertyListViewModel(
            data: data, output: h.output, selectedOptionsModel: producer, objectActionsService: h.actions
        )
        model.presentationDidAppear()
        let reader = Task { await model.startSelectedOptionsSubscription(model.readerKey) }
        await objectRelationWait { model.hasSelectionSnapshot }
        model.setReviewMode(.selected)
        await model.searchTextChanged(model.searchKey)
        let snapshot = model.selectionReviewSnapshot
        do {
            let row = try XCTUnwrap(snapshot.visibleRows.first)
            let actions = model.selectionReviewActions(for: row, snapshot: snapshot)
            let callerGate = ObjectRelationServiceGate()
            callerGate.manual = true
            producer.writes.manual = true
            producer.reenter = { actions.unlink() }
            let caller = Task { @MainActor in
                await ObjectSelectionUnlinkTaskContext.$value.withValue("original-ui-context") {
                    actions.unlink()
                    try? await callerGate.wait()
                }
            }
            await objectRelationWait { producer.writes.active == 1 && callerGate.active == 1 }
            caller.cancel()
            XCTAssertTrue(model.workflow.isWorking)
            XCTAssertEqual(producer.calls, ["a"])
            XCTAssertEqual(producer.observedTaskLocal, "original-ui-context")
            XCTAssertFalse(producer.cancelledBeforeWrite)
            producer.writes.release()
            await objectRelationWait { !model.workflow.isWorking }
            XCTAssertFalse(producer.cancelledAfterWrite)
            XCTAssertEqual(producer.calls, ["a"])
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            callerGate.release()
            await caller.value
            producer.reenter = nil
        } catch {
            producer.writes.emergencyReleaseAll()
            model.presentationDidDisappear()
            await reader.value
            await h.stopAndAssert()
            throw error
        }
        model.presentationDidDisappear()
        await reader.value
        XCTAssertEqual(producer.writes.active, 0)
        await h.stopAndAssert()
    }
}

enum ObjectSelectionUnlinkTaskContext {
    @TaskLocal static var value: String?
}

@MainActor
final class ObjectSelectionUnlinkRecordingProducer: PropertySelectedOptionsModelProtocol {
    let config: PropertyModuleConfiguration
    let writes = ObjectRelationServiceGate()
    private let current = CurrentValueSubject<[String], Never>(["a"])
    private(set) var calls: [String] = []
    private(set) var observedTaskLocal: String?
    private(set) var cancelledBeforeWrite = false
    private(set) var cancelledAfterWrite = false
    var reenter: (() -> Void)?

    init(config: PropertyModuleConfiguration) { self.config = config }
    var selectedOptionsIdsPublisher: AnyPublisher<[String], Never> {
        current.eraseToAnyPublisher()
    }
    func removeRelationOptionFromSelectedIfNeeded(_ optionId: String) async throws {
        calls.append(optionId)
        observedTaskLocal = ObjectSelectionUnlinkTaskContext.value
        cancelledBeforeWrite = Task.isCancelled
        reenter?()
        current.send([])
        try await writes.wait()
        cancelledAfterWrite = Task.isCancelled
    }
    func onClear() async throws {
        XCTFail("Unexpected clear instead of unlink")
        throw ObjectRelationTestFailure.unexpected
    }
    func optionSelected(_ optionId: String) async throws {
        XCTFail("Unexpected toggle instead of unlink")
        throw ObjectRelationTestFailure.unexpected
    }
    func removeRelationOption(_ optionId: String) async throws {
        XCTFail("Unexpected destructive option removal")
        throw ObjectRelationTestFailure.unexpected
    }
}
