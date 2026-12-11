import Foundation
import XCTest
import Services
import SwiftUI
@testable import Anytype

@MainActor
final class SelectPropertySelectionReviewLifetimeTests: XCTestCase {
    func testRenderedRemovalReservesOneOriginalWriteAndRejectsReplay() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            let snapshot = f.model.selectionReviewSnapshot
            let actions = f.model.selectionReviewActions(for: snapshot)
            let first = try XCTUnwrap(snapshot.rows.first)
            let second = try XCTUnwrap(snapshot.rows.last)
            XCTAssertTrue(actions.remove(first))
            XCTAssertFalse(actions.remove(first))
            XCTAssertFalse(actions.remove(second))
            XCTAssertFalse(f.model.onClear())
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .removeSelected("a"))
            XCTAssertEqual(f.selected.calls.count, 1)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertFalse(actions.remove(first))
            XCTAssertEqual(f.selected.calls, [.removeSelected("a")])
        }
    }

    func testDisabledRenderCannotAcquireRemovalAuthorityWhenWriteLaterDrains() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            let firstSnapshot = f.model.selectionReviewSnapshot
            XCTAssertTrue(f.actions().remove(try XCTUnwrap(firstSnapshot.rows.first)))
            _ = try await f.waitForOperation(0)
            try await waitForStatusTag("optimistic removal delivery") {
                f.model.selectedOptionsIds == ["b"]
            }
            let disabledSnapshot = f.model.selectionReviewSnapshot
            let disabledActions = f.model.selectionReviewActions(for: disabledSnapshot)
            let b = try XCTUnwrap(disabledSnapshot.rows.first)
            XCTAssertFalse(f.model.canMutate)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertTrue(f.model.canMutate)
            XCTAssertFalse(disabledActions.remove(b))
            XCTAssertEqual(f.selected.calls, [.removeSelected("a")])
            XCTAssertTrue(f.actions().remove(try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)))
            let next = try await f.waitForOperation(1)
            XCTAssertEqual(next, .removeSelected("b"))
            try f.selected.complete(1)
            try await f.waitForIdle()
        }
    }

    func testQueryChangeBeforeTaskEntryPreventsOriginalRemoval() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let snapshot = f.model.selectionReviewSnapshot
            XCTAssertTrue(f.actions().remove(try XCTUnwrap(snapshot.rows.first)))
            f.model.searchText = "replacement query"
            try await f.waitForIdle()
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.selected.ids, ["a"])
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
        }
    }

    func testReviewModeRetirementBeforeTaskEntryPreventsOriginalRemoval() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let snapshot = f.model.selectionReviewSnapshot
            let actions = f.model.selectionReviewActions(for: snapshot)
            XCTAssertTrue(actions.remove(try XCTUnwrap(snapshot.rows.first)))
            XCTAssertTrue(actions.setSelectedOnly(false))
            try await f.waitForIdle()
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.selected.ids, ["a"])
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
        }
    }

    func testRetiredParentBeforeTaskEntryPreventsOriginalRemoval() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let row = try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)
            XCTAssertTrue(f.actions().remove(row))
            f.model.onDisappear()
            try await f.waitForIdle()
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.selected.ids, ["a"])
        }
    }

    func testChangedOriginalConfigurationPreventsAdmittedTaskFromEnteringProducer() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let row = try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)
            XCTAssertTrue(f.actions().remove(row))
            f.selected.config = statusTagConfiguration(spaceID: "different-space")
            try await f.waitForIdle()
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
        }
    }

    func testAdmittedRemovalSurvivesDisappearanceAndUsesOriginalReturn() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            let row = try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)
            XCTAssertTrue(f.actions().remove(row))
            _ = try await f.waitForOperation(0)
            f.model.onDisappear()
            XCTAssertNotNil(f.workflow.operation)
            XCTAssertEqual(f.output.closeCount, 0)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.returnedCancelled[0], false)
            XCTAssertEqual(f.selected.ids, ["b"])
            XCTAssertEqual(f.output.closeCount, 0)
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
        }
    }

    func testReplacementBeforeSuccessfulReturnReleasesOriginalWorkflowWithoutAnotherAppearance() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            let snapshot = f.model.selectionReviewSnapshot
            let saved = f.model.selectionReviewActions(for: snapshot)
            XCTAssertTrue(saved.remove(try XCTUnwrap(snapshot.rows.first)))
            _ = try await f.waitForOperation(0)
            let old = try await f.replaceModel()
            XCTAssertNil(old.readerID)
            XCTAssertNotNil(f.model.readerID)
            XCTAssertEqual(f.model.selectedOptionsIds, ["b"])
            XCTAssertFalse(f.model.canMutate)
            try f.selected.complete(0)
            try await f.waitForIdle()
            // No synthetic appearance, subscription restart or refresh follows
            // the original API return. The same workflow reservation is released.
            XCTAssertTrue(f.model.canMutate)
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
            XCTAssertFalse(saved.remove(try XCTUnwrap(snapshot.rows.first)))
            XCTAssertEqual(f.selected.calls, [.removeSelected("a")])
            XCTAssertEqual(f.output.closeCount, 0)
        }
    }

    func testReplacementBeforeFailureRetainsUncertaintyAcrossReviewAndReadRetry() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            XCTAssertTrue(f.actions().remove(try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)))
            _ = try await f.waitForOperation(0)
            _ = try await f.replaceModel()
            try f.selected.fail(0)
            try await f.waitForIdle()
            XCTAssertTrue(f.workflow.outcomeUnconfirmed)
            XCTAssertFalse(f.model.canMutate)
            try await f.showSelected(labels: [statusTagOption("b")])
            XCTAssertTrue(f.actions().retryLabels())
            let index = await f.search.lookupCount
            let read = f.startLabels()
            _ = try await f.search.waitForLookup(index)
            try await f.search.complete(index, options: [statusTagOption("b", text: "Fresh label")])
            await read.value
            XCTAssertTrue(f.workflow.outcomeUnconfirmed)
            XCTAssertFalse(f.actions().remove(try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)))
            XCTAssertEqual(f.selected.calls, [.removeSelected("a")])
            XCTAssertEqual(f.selected.ids, ["b"])
        }
    }

    func testCancellationErrorIsUnconfirmedAndNeverBecomesAReadRetry() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            XCTAssertTrue(f.actions().remove(try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)))
            _ = try await f.waitForOperation(0)
            try f.selected.fail(0, cancellation: true)
            try await f.waitForIdle()
            XCTAssertTrue(f.workflow.outcomeUnconfirmed)
            XCTAssertFalse(f.model.canMutate)
            try await f.setQuery("b")
            XCTAssertTrue(f.workflow.outcomeUnconfirmed)
            XCTAssertFalse(f.model.onClear())
            XCTAssertEqual(f.selected.calls, [.removeSelected("a")])
            XCTAssertEqual(f.selected.returnedCancelled[0], false)
        }
    }

    func testHiddenMembershipChangeInvalidatesVisibleRowCallback() async throws {
        try await withSelectionReviewFixture(ids: ["a", "hidden"]) { f in
            try await f.load()
            try await f.showSelected(labels: [
                statusTagOption("a", text: "Visible"), statusTagOption("hidden", text: "Other")
            ])
            try await f.setQuery("Visible")
            let snapshot = f.model.selectionReviewSnapshot
            XCTAssertEqual(snapshot.rows.map(\.optionID), ["a"])
            let action = f.model.selectionReviewActions(for: snapshot)
            try await f.publish(["a", "replacement"])
            XCTAssertFalse(action.remove(try XCTUnwrap(snapshot.rows.first)))
            XCTAssertEqual(f.selected.ids, ["a", "replacement"])
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testRetainedRowCannotRemoveAChangedThenRestoredMembership() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            let snapshot = f.model.selectionReviewSnapshot
            let action = f.model.selectionReviewActions(for: snapshot)
            try await f.publish(["b"])
            try await f.publish(["a", "b"])
            XCTAssertFalse(action.remove(try XCTUnwrap(snapshot.rows.first)))
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.selected.ids, ["a", "b"])
        }
    }

    func testMetadataReplacementRetiresCapturedRowWithoutChangingSelection() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a", text: "Old label")])
            let snapshot = f.model.selectionReviewSnapshot
            let action = f.model.selectionReviewActions(for: snapshot)
            XCTAssertTrue(f.actions().retryLabels())
            let index = await f.search.lookupCount
            let task = f.startLabels()
            _ = try await f.search.waitForLookup(index)
            try await f.search.complete(index, options: [statusTagOption("a", text: "New label")])
            await task.value
            XCTAssertFalse(action.remove(try XCTUnwrap(snapshot.rows.first)))
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "New label")
            XCTAssertEqual(f.selected.ids, ["a"])
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testOldModelReadAndCallbacksCannotEnterVisibleReplacement() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let snapshot = f.model.selectionReviewSnapshot
            let actions = f.model.selectionReviewActions(for: snapshot)
            let oldRead = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            _ = try await f.replaceModel()
            try await f.showSelected(labels: [statusTagOption("a", text: "Replacement")])
            try await f.search.fail(0)
            await oldRead.value
            XCTAssertFalse(actions.remove(try XCTUnwrap(snapshot.rows.first)))
            XCTAssertFalse(actions.setSelectedOnly(false))
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "Replacement")
            XCTAssertFalse(f.model.selectedLabelsFailed)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testCatalogCallbacksCannotActFromRetiredAllOptionsScope() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            let oldSnapshot = f.model.selectionReviewSnapshot
            let old = f.model.selectionReviewActions(for: oldSnapshot)
            let option = try XCTUnwrap(oldSnapshot.catalogOptions.first)
            try await f.showSelected(labels: [statusTagOption("a")])
            XCTAssertFalse(old.catalog(.select(option)))
            XCTAssertFalse(old.catalog(.delete(option)))
            XCTAssertFalse(old.catalog(.edit(option)))
            XCTAssertFalse(old.catalog(.duplicate(option)))
            XCTAssertFalse(old.catalog(.create("Old draft")))
            XCTAssertEqual(f.output.deleteCount, 0)
            XCTAssertTrue(f.output.editRequests.isEmpty)
            XCTAssertTrue(f.output.createRequests.isEmpty)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testSearchFailureKeepsReviewReadableButPreservesOriginalMutationGate() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            await f.search.setCatalogFailure(true)
            f.model.searchText = "a"
            await f.model.searchTextChanged(request: f.model.searchRequest)
            XCTAssertTrue(f.model.searchFailed)
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.map(\.optionID), ["a"])
            XCTAssertFalse(f.actions().remove(try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)))
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
        }
    }

    func testOriginalOwnedChildNeedsActualDismissalBeforeSelectedRemoval() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let childID = UUID()
            XCTAssertTrue(f.workflow.presentChild(id: childID))
            XCTAssertTrue(f.workflow.childDidAppear(id: childID))
            let coveredSnapshot = f.model.selectionReviewSnapshot
            let coveredAction = f.model.selectionReviewActions(for: coveredSnapshot)
            let row = try XCTUnwrap(coveredSnapshot.rows.first)
            XCTAssertFalse(coveredAction.remove(row))
            f.workflow.requestChildDismissal(id: childID)
            f.workflow.childDidDisappear(id: childID)
            XCTAssertFalse(f.model.canMutate)
            XCTAssertFalse(coveredAction.remove(row))
            f.workflow.childDidDismiss(id: childID)
            XCTAssertTrue(f.model.canMutate)
            XCTAssertFalse(coveredAction.remove(row))
            XCTAssertTrue(f.actions().remove(try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)))
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .removeSelected("a"))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.output.deleteCount, 0)
        }
    }

    func testOldQueryABAAndOutOfSnapshotRowCannotRemoveCurrentValue() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a"), statusTagOption("b")])
            let snapshot = f.model.selectionReviewSnapshot
            let action = f.model.selectionReviewActions(for: snapshot)
            let row = try XCTUnwrap(snapshot.rows.first)
            try await f.setQuery("b")
            try await f.setQuery("")
            XCTAssertFalse(action.remove(row))
            let forged = SelectPropertyListViewModel.SelectionReviewRow(
                id: 0, optionID: "b", option: nil
            )
            XCTAssertFalse(f.actions().remove(forged))
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.selected.ids, ["a", "b"])
        }
    }
}
