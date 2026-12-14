import Foundation
import XCTest
import SwiftUI
import Services
import AnytypeCore
@testable import Anytype

/// Late callbacks use the same production View adapters as actual Buttons.
/// Original async producers remain pending until their real fixture API returns;
/// these source cases do not assert mounted SwiftUI or Native acceptance.
@MainActor
final class PropertySelectionKeyboardLifetimeTests: XCTestCase {
    func testObjectQueryABACannotReadmitAnEarlierFocusedReturn() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            h.model.searchText = "other"
            h.model.searchText = ""
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertNotEqual(h.model.keyboardSnapshot.context, old.context)
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: old)))
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
            d.inputsChanged(snapshot: h.model.keyboardSnapshot)
            XCTAssertNil(d.focus)
            XCTAssertNil(h.model.keyboardTarget)
        }
    }

    func testSelectQueryABACannotReadmitAnEarlierFocusedReturn() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: old)
            f.model.searchText = "other"
            f.model.searchText = ""
            await f.model.searchTextChanged(request: f.model.searchRequest)
            XCTAssertNotEqual(f.model.keyboardSnapshot.context, old.context)
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: old)))
            XCTAssertTrue(f.selected.calls.isEmpty)
            d.inputsChanged(snapshot: f.model.keyboardSnapshot)
            XCTAssertNil(d.focus)
        }
    }

    func testObjectSameQueryRefreshRetiresOldRenderEvenWhenAllRowsReturnEqual() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertEqual(old.inputs.catalog.options, h.model.keyboardSnapshot.inputs.catalog.options)
            XCTAssertNotEqual(old.context, h.model.keyboardSnapshot.context)
            _ = d.press(.downArrow, source: target, snapshot: old)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testSelectSameQueryRefreshRetiresOldRenderEvenWhenAllRowsReturnEqual() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: old)
            await f.model.searchTextChanged(request: f.model.searchRequest)
            XCTAssertEqual(old.inputs.review.catalogOptions, f.model.keyboardSnapshot.inputs.review.catalogOptions)
            XCTAssertNotEqual(old.context, f.model.keyboardSnapshot.context)
            _ = d.press(.downArrow, source: target, snapshot: old)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testHiddenObjectMembershipChangeInvalidatesAFilteredVisibleAction() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(
            initialIDs: ["a", "b"],
            rows: [objectRelationOption("a", title: "Alpha"), objectRelationOption("b", title: "Beta")]
        )) { h in
            await h.ready()
            h.model.searchText = "Alpha"
            await enterObjectSelectionReview(h)
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first { $0.role == .unlink })
            XCTAssertEqual(old.inputs.review.visibleRows.map(\.id), ["a"])
            XCTAssertEqual(old.inputs.review.membership, [Array("a".utf8), Array("b".utf8)])
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            h.selected.emit(["a", "hidden-replacement"])
            await objectRelationWait { h.model.selectedOptionsIds == ["a", "hidden-replacement"] }
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertNil(h.model.unlinkTargetID)
        }
    }

    func testHiddenTagMembershipChangeInvalidatesAFilteredVisibleRemoval() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [
                statusTagOption("a", text: "Alpha"), statusTagOption("b", text: "Beta")
            ])
            try await f.setQuery("Alpha")
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: old)
            try await f.publish(["a", "hidden-replacement"])
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.selected.ids, ["a", "hidden-replacement"])
        }
    }

    func testSameObjectIDWithChangedRenderedPayloadCannotUseOldFocus() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            let changedSpace = ScreenData.editor(.type(EditorTypeObject(objectId: "a", spaceId: "changed-space")))
            h.search.catalog = [objectRelationOption("a", title: "Replacement label", normal: changedSpace), h.b]
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertNotEqual(old.inputs.catalog.options, h.model.keyboardSnapshot.inputs.catalog.options)
            XCTAssertNotEqual(old.inputs.catalog.rawSpaces, h.model.keyboardSnapshot.inputs.catalog.rawSpaces)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
        }
    }

    func testSameTagIDWithChangedRenderedPayloadCannotUseOldFocus() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: old)
            await f.search.setCatalog([statusTagOption("a", text: "Replacement label"), statusTagOption("b")])
            await f.model.searchTextChanged(request: f.model.searchRequest)
            XCTAssertNotEqual(old.inputs.review.catalogOptions, f.model.keyboardSnapshot.inputs.review.catalogOptions)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testObjectCoveredRenderRetiresFocusWithoutAnAdmissionWitness() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            h.model.onOptionDelete(h.a)
            XCTAssertEqual(h.output.deletions.count, 1)
            XCTAssertFalse(h.model.workflow.canPublish)
            let covered = h.model.keyboardSnapshot
            XCTAssertEqual(covered.context, old.context)
            XCTAssertTrue(covered.targets.isEmpty)
            XCTAssertTrue(d.loseFocus(snapshot: covered))
            XCTAssertNil(h.model.keyboardTarget)
            h.output.deletions[0](false)
            XCTAssertTrue(h.model.workflow.canPublish)
            // No artificial appear/resume event restores the old keyboard key.
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            XCTAssertNil(d.focus)
            XCTAssertNotEqual(h.model.keyboardSnapshot.context, old.context)
        }
    }

    func testSelectCoveredFocusLossSurvivesHideAndActualChildDismissal() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: old)
            let childID = UUID()
            XCTAssertTrue(f.workflow.presentChild(id: childID))
            XCTAssertTrue(f.workflow.childDidAppear(id: childID))
            let covered = f.model.keyboardSnapshot
            XCTAssertEqual(covered.context, old.context)
            XCTAssertTrue(covered.targets.isEmpty)
            XCTAssertTrue(d.loseFocus(snapshot: covered))
            XCTAssertNil(f.model.keyboardTarget)
            f.workflow.requestChildDismissal(id: childID)
            f.workflow.childDidDisappear(id: childID)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(f.selected.calls.isEmpty)
            f.workflow.childDidDismiss(id: childID)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertNil(d.focus)
            XCTAssertNotEqual(f.model.keyboardSnapshot.context, old.context)
        }
    }

    func testObjectLiveFocusGetterPreventsOldRowFromActivatingAnotherFocusedRow() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            d.focus = snapshot.targets[1]
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            XCTAssertEqual(d.focus, snapshot.targets[1])
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(d.scrolls.isEmpty)
        }
    }

    func testObjectReentrantFocusMovementCannotScrollAnObsoleteQuery() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            d.onSetFocus = { _ in h.model.searchText = "changed during focus" }
            _ = d.press(.downArrow, source: target, snapshot: snapshot)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertNil(h.model.keyboardTarget)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testSelectReentrantFocusMovementCannotScrollAnObsoleteMode() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            let snapshot = f.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: snapshot)
            d.onSetFocus = { _ in _ = f.actions().setSelectedOnly(true) }
            _ = d.press(.downArrow, source: target, snapshot: snapshot)
            XCTAssertTrue(f.model.isShowingSelected)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertNil(f.model.keyboardTarget)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testObjectReturnRechecksAfterNativeFocusClearBeforeAnyOriginalAction() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            d.onSetFocus = { _ in h.model.presentationDidDisappear() }
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
        }
    }

    func testSelectReturnRechecksAfterNativeFocusClearBeforeAnyOriginalAction() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let snapshot = f.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: snapshot)
            d.onSetFocus = { _ in f.model.searchText = "new query" }
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertNil(f.model.keyboardTarget)
        }
    }

    func testStaleSelectFocusAndInputCallbacksCannotClearAnotherModelsNativeFocus() async throws {
        try await withSelectionReviewFixture(ids: []) { first in
            try await withSelectionReviewFixture(ids: []) { second in
                try await first.load()
                try await second.load()
                let old = first.model.keyboardSnapshot
                let current = second.model.keyboardSnapshot
                let oldTarget = try XCTUnwrap(old.targets.first)
                let currentTarget = try XCTUnwrap(current.targets.first)
                let a = PropertySelectKeyboardDriver(first.model)
                let b = PropertySelectKeyboardDriver(second.model)
                a.adopt(oldTarget, snapshot: old)
                b.adopt(currentTarget, snapshot: current)
                XCTAssertFalse(SelectPropertyListView.keyboardFocusDidChange(
                    snapshot: old, model: first.model, actualFocus: { b.focus }
                ))
                XCTAssertFalse(SelectPropertyListView.keyboardInputsDidChange(
                    snapshot: old, model: first.model, actualFocus: { b.focus },
                    setFocus: { b.focus = $0 }
                ))
                XCTAssertEqual(b.focus, currentTarget)
                XCTAssertEqual(second.model.keyboardTarget, currentTarget)
                XCTAssertTrue(first.selected.calls.isEmpty)
                XCTAssertTrue(second.selected.calls.isEmpty)
            }
        }
    }

    func testKeyboardUnlinkFailurePreservesOriginalPendingIDAndUncertainOutcome() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "b"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first { $0.role == .unlink })
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            h.selected.writes.manual = true
            _ = d.press(.return, source: target, snapshot: old)
            await objectRelationWait { h.selected.writes.active == 1 && h.selected.ids == ["b"] }
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            h.selected.writes.release(.failure(CancellationError()))
            await objectRelationWait { !h.model.workflow.isWorking }
            XCTAssertTrue(h.model.workflow.hasUncertainOutcome)
            XCTAssertEqual(h.model.unlinkTargetID, "a")
            XCTAssertEqual(h.selected.ids, ["b"])
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertEqual(h.selected.calls, ["unlink:a"])
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        }
    }

    func testKeyboardTagWriteFailureDoesNotRollbackOrTreatPublisherAsAcknowledgement() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: old)
            _ = d.press(.return, source: target, snapshot: old)
            _ = try await f.waitForOperation(0)
            XCTAssertEqual(f.selected.ids, [])
            try f.selected.fail(0)
            try await f.waitForIdle()
            XCTAssertTrue(f.workflow.outcomeUnconfirmed)
            XCTAssertFalse(f.model.canMutate)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertEqual(f.selected.calls, [.removeSelected("a")])
            XCTAssertEqual(f.selected.ids, [])
        }
    }

    func testKeyboardUnlinkReturnAfterRealVMReplacementUsesOriginalSharedContinuation() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "b"], coordinated: true)) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let parent = try XCTUnwrap(h.coordinator)
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first { $0.role == .unlink })
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            h.selected.writes.manual = true
            _ = d.press(.return, source: target, snapshot: old)
            await objectRelationWait { h.selected.writes.active == 1 && h.model.selectedOptionsIds == ["b"] }
            h.model.presentationDidDisappear()
            await objectRelationWait { h.readerReturned == h.readers.count }
            let replacement = ObjectPropertyListViewModel(
                data: parent.data, output: parent, workflow: parent.workflow,
                selectedOptionsModel: h.selected, objectActionsService: h.actions
            )
            replacement.presentationDidAppear()
            let reader = Task { await replacement.startSelectedOptionsSubscription(replacement.readerKey) }
            await objectRelationWait { replacement.hasSelectionSnapshot && replacement.selectedOptionsIds == ["b"] }
            replacement.setReviewMode(.selected)
            await replacement.searchTextChanged(replacement.searchKey)
            h.selected.writes.release()
            await objectRelationWait { !parent.workflow.isWorking }
            do {
                XCTAssertTrue(parent.workflow.originalOperationReturned)
                XCTAssertTrue(parent.workflow.canAdmit)
                XCTAssertNil(replacement.unlinkTargetID)
                XCTAssertNil(replacement.keyboardTarget)
                XCTAssertEqual(h.selected.calls, ["unlink:a"])
                _ = d.press(.return, source: target, snapshot: old)
                XCTAssertEqual(h.selected.calls, ["unlink:a"])
                await replacement.searchTextChanged(replacement.searchKey)
                let current = replacement.keyboardSnapshot
                let currentTarget = try XCTUnwrap(current.targets.first)
                let newDriver = PropertyObjectKeyboardDriver(replacement)
                newDriver.adopt(currentTarget, snapshot: current)
                XCTAssertFalse(ObjectPropertyListView.keyboardFocusDidChange(
                    snapshot: old, model: h.model, actualFocus: { newDriver.focus }
                ))
                XCTAssertEqual(newDriver.focus, currentTarget)
            } catch {
                replacement.presentationDidDisappear()
                await reader.value
                throw error
            }
            replacement.presentationDidDisappear()
            await reader.value
        }
    }

    func testTagVMReplacementBeforeOriginalWriteReturnDoesNotReuseOldKeyboardIdentity() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: old)
            _ = d.press(.return, source: target, snapshot: old)
            _ = try await f.waitForOperation(0)
            let previous = try await f.replaceModel()
            XCTAssertTrue(previous === d.model)
            XCTAssertNil(f.model.keyboardTarget)
            XCTAssertNotEqual(f.model.keyboardSnapshot.context.ownerID, old.context.ownerID)
            _ = d.press(.return, source: target, snapshot: old)
            XCTAssertEqual(f.selected.calls, [.select("a")])
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.calls, [.select("a")])
            XCTAssertEqual(f.output.closeCount, 0)
        }
    }

    func testCanonicallyEquivalentRawMembershipABARetiresRetainedKeyboardReturn() async throws {
        let composed = "opaque-\u{00E9}"
        let decomposed = "opaque-e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Array(composed.utf8), Array(decomposed.utf8))
        try await withSelectionReviewFixture(ids: [composed]) { f in
            try await f.load()
            let old = f.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            XCTAssertTrue(d.adopt(target, snapshot: old))

            // Use the actual original publisher and wait for byte-exact delivery.
            // The preserved fixture publish helper compares canonical Strings.
            f.selected.publish([decomposed])
            try await waitForStatusTag("decomposed raw selected membership") {
                f.model.selectedOptionsIds.map { Array($0.utf8) } == [Array(decomposed.utf8)]
            }
            XCTAssertNotEqual(f.model.keyboardSnapshot.context, old.context)

            f.selected.publish([composed])
            try await waitForStatusTag("restored raw selected membership") {
                f.model.selectedOptionsIds.map { Array($0.utf8) } == [Array(composed.utf8)]
            }
            let current = f.model.keyboardSnapshot
            XCTAssertEqual(current.inputs.rawSelectedIDs, old.inputs.rawSelectedIDs)
            XCTAssertNotEqual(current.context, old.context)
            XCTAssertNil(f.model.keyboardTarget)

            // No intermediate render/focus callback is manufactured for the ABA.
            // Even a retained native binding cannot reuse the old Return.
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: old)))
            XCTAssertNil(f.workflow.operation)
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertEqual(f.selected.ids.map { Array($0.utf8) }, [Array(composed.utf8)])
            XCTAssertTrue(d.inputsChanged(snapshot: current))
            XCTAssertNil(d.focus)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }
}
