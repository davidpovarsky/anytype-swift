import XCTest
import Foundation
import Services
@testable import Anytype

@MainActor
final class ObjectPropertyListConfirmationLifetimeTests: XCTestCase {
    private func begin(
        _ h: ObjectRelationHarness, appeared: Bool = true
    ) throws -> (ObjectPropertyListCoordinatorViewModel, UUID) {
        let parent = try XCTUnwrap(h.coordinator)
        h.model.onOptionDelete(h.a)
        let id = try XCTUnwrap(parent.confirmationPresentationID)
        if appeared { parent.deletionDidAppear(id: id) }
        return (parent, id)
    }

    private func cancel(_ parent: ObjectPropertyListCoordinatorViewModel, id: UUID) {
        parent.cancelPresentedDeletion(id: id)
        parent.deletionDidDisappear(id: id)
        parent.deletionDidDismiss(id: id)
    }

    func testConfirmationCannotAdmitBeforeActualChildAppears() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h, appeared: false)
        parent.answerDeletion(id: id, confirmed: true)
        XCTAssertNil(h.model.workflow.operationID)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertEqual(parent.confirmationPresentationID, id)
        parent.deletionDidAppear(id: id)
        cancel(parent, id: id)
        await h.stopAndAssert()
    }

    func testMatchingConfirmedActionIsOneShotAcrossRepeatedButtons() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        h.actions.archiveGate.manual = true
        let (parent, id) = try begin(h)
        parent.answerDeletion(id: id, confirmed: true)
        parent.answerDeletion(id: id, confirmed: true)
        parent.answerDeletion(id: id, confirmed: false)
        await objectRelationWait { h.actions.archiveGate.active == 1 }
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        XCTAssertNil(parent.deletionAlertData)
        XCTAssertEqual(parent.confirmationPresentationID, id)
        parent.deletionDidDismiss(id: id)
        h.actions.archiveGate.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.selected.calls, ["unlink:a"])
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        await h.stopAndAssert()
    }

    func testCancelDoesNotArchiveAndReservationLastsUntilRealDismissal() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.answerDeletion(id: id, confirmed: false)
        XCTAssertNil(parent.deletionAlertData)
        XCTAssertEqual(parent.confirmationPresentationID, id)
        XCTAssertEqual(h.model.workflow.confirmationID, id)
        h.model.onOptionDelete(h.b)
        XCTAssertEqual(parent.confirmationPresentationID, id)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        parent.deletionDidDismiss(id: id)
        XCTAssertNil(parent.confirmationPresentationID)
        XCTAssertNil(h.model.workflow.confirmationID)
        await h.stopAndAssert()
    }

    func testBindingNilAloneIsNotActualDismissalOrWriteApproval() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.deletionAlertData = nil
        XCTAssertEqual(h.model.workflow.confirmationID, id)
        XCTAssertFalse(h.model.workflow.canAdmit)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        parent.deletionDidDismiss(id: id)
        XCTAssertNil(parent.confirmationPresentationID)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        await h.stopAndAssert()
    }

    func testUnrelatedDismissalCannotConsumeActualRecord() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.deletionDidDismiss(id: UUID())
        parent.deletionDidDismiss(id: nil)
        XCTAssertEqual(parent.confirmationPresentationID, id)
        XCTAssertEqual(parent.deletionAlertData?.id, id)
        XCTAssertEqual(h.model.workflow.confirmationID, id)
        cancel(parent, id: id)
        await h.stopAndAssert()
    }

    func testOldDismissalCannotRetireNewConfirmation() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, first) = try begin(h)
        cancel(parent, id: first)
        let (_, second) = try begin(h)
        XCTAssertNotEqual(first, second)
        parent.deletionDidDismiss(id: first)
        XCTAssertEqual(parent.confirmationPresentationID, second)
        XCTAssertEqual(h.model.workflow.confirmationID, second)
        cancel(parent, id: second)
        await h.stopAndAssert()
    }

    func testOldConfirmAndCancelCannotChangeNewRecord() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, first) = try begin(h)
        cancel(parent, id: first)
        let (_, second) = try begin(h)
        parent.answerDeletion(id: first, confirmed: true)
        parent.cancelPresentedDeletion(id: first)
        XCTAssertEqual(parent.confirmationPresentationID, second)
        XCTAssertNil(h.model.workflow.confirmationDecision)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        cancel(parent, id: second)
        await h.stopAndAssert()
    }

    func testOutsideTapCancelsOnlyTheActuallyPresentedRecord() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.cancelPresentedDeletion(id: UUID())
        XCTAssertEqual(parent.deletionAlertData?.id, id)
        parent.cancelPresentedDeletion(id: id)
        parent.cancelPresentedDeletion(id: id)
        XCTAssertEqual(h.model.workflow.confirmationDecision, false)
        XCTAssertNil(parent.deletionAlertData)
        parent.deletionDidDismiss(id: id)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        await h.stopAndAssert()
    }

    func testRealDismissalWithoutButtonDeliversCancellationOnce() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.deletionDidDisappear(id: id)
        parent.deletionDidDismiss(id: id)
        parent.deletionDidDismiss(id: id)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        let (_, next) = try begin(h)
        XCTAssertNotEqual(next, id)
        cancel(parent, id: next)
        await h.stopAndAssert()
    }

    func testChangedOriginalConfigurationRetiresPendingConfirmation() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.configurationDidChange(objectRelationConfiguration(space: "different"))
        XCTAssertTrue(h.model.workflow.isRetired)
        XCTAssertNil(parent.deletionAlertData)
        XCTAssertEqual(parent.confirmationPresentationID, id)
        parent.answerDeletion(id: id, confirmed: true)
        parent.deletionDidDismiss(id: id)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        XCTAssertNil(parent.confirmationPresentationID)
        await h.stopAndAssert()
    }

    func testCoveredParentNeedsActualMatchingChildBeforeAdmission() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        h.actions.archiveGate.manual = true
        let (parent, id) = try begin(h, appeared: false)
        parent.parentDidDisappear()
        h.model.presentationDidDisappear()
        parent.answerDeletion(id: id, confirmed: true)
        XCTAssertFalse(h.model.workflow.isWorking)
        parent.deletionDidAppear(id: id)
        parent.answerDeletion(id: id, confirmed: true)
        await objectRelationWait { h.actions.archiveGate.active == 1 }
        XCTAssertEqual(h.actions.archiveCalls.first?.ids, ["a"])
        parent.deletionDidDismiss(id: id)
        h.actions.archiveGate.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        await h.stopAndAssert()
    }

    func testReturnedArchiveWaitsForDismissalThenActualParentVisibility() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.parentDidDisappear()
        h.model.presentationDidDisappear()
        parent.answerDeletion(id: id, confirmed: true)
        await objectRelationWait { h.model.workflow.originalOperationReturned }
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        parent.deletionDidDismiss(id: id)
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        parent.parentDidAppear(configuration: h.configuration)
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        h.model.presentationDidAppear()
        XCTAssertEqual(h.model.options.map(\.id), ["b"])
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        await h.stopAndAssert()
    }

    func testReturnedArchiveWaitsForActualDismissalWhenParentAppearsFirst() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.parentDidDisappear()
        h.model.presentationDidDisappear()
        parent.answerDeletion(id: id, confirmed: true)
        await objectRelationWait { h.model.workflow.originalOperationReturned }
        parent.parentDidAppear(configuration: h.configuration)
        h.model.presentationDidAppear()
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        parent.deletionDidDismiss(id: id)
        XCTAssertEqual(h.model.options.map(\.id), ["b"])
        parent.deletionDidDismiss(id: id)
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        await h.stopAndAssert()
    }

    func testWrongChildDismissalCannotResumeReturnedOperation() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        parent.answerDeletion(id: id, confirmed: true)
        await objectRelationWait { h.model.workflow.originalOperationReturned }
        parent.deletionDidDismiss(id: UUID())
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        XCTAssertEqual(parent.confirmationPresentationID, id)
        parent.deletionDidDismiss(id: id)
        XCTAssertEqual(h.model.options.map(\.id), ["b"])
        await h.stopAndAssert()
    }

    func testClosingParentDoesNotCancelAdmittedOriginalArchive() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        h.actions.archiveGate.manual = true
        let (parent, id) = try begin(h)
        parent.answerDeletion(id: id, confirmed: true)
        await objectRelationWait { h.actions.archiveGate.active == 1 }
        parent.onClose()
        parent.onClose()
        XCTAssertTrue(parent.dismiss)
        XCTAssertTrue(h.model.workflow.isRetired)
        XCTAssertEqual(h.actions.archiveGate.active, 1)
        parent.deletionDidDismiss(id: id)
        h.actions.archiveGate.release()
        await objectRelationWait { !h.model.workflow.isWorking }
        XCTAssertEqual(h.selected.calls, ["unlink:a"])
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        await h.stopAndAssert()
    }

    func testSecondOptionCannotReplaceTheConfirmedOriginalOption() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let (parent, id) = try begin(h)
        h.model.onOptionDelete(h.b)
        XCTAssertEqual(parent.confirmationPresentationID, id)
        parent.answerDeletion(id: id, confirmed: true)
        parent.deletionDidDismiss(id: id)
        await objectRelationWait { !h.model.workflow.isWorking && !h.actions.archiveCalls.isEmpty }
        XCTAssertEqual(h.actions.archiveCalls.map(\.ids), [["a"]])
        XCTAssertEqual(h.selected.calls, ["unlink:a"])
        await h.stopAndAssert()
    }

    func testOriginalReadonlyNavigationForwardsOnceAndCloseIsIdempotent() async throws {
        let row = objectRelationOption("a")
        let h = ObjectRelationHarness(editable: false, preloaded: [row], coordinated: true)
        await h.ready()
        let parent = try XCTUnwrap(h.coordinator)
        h.model.onOpen(row)
        h.model.onOpenAsObject(row)
        parent.onClose()
        parent.onClose()
        XCTAssertEqual(h.coordinatorOutput.opened, [row.screenData].compactMap { $0 })
        XCTAssertTrue(parent.dismiss)
        XCTAssertTrue(h.model.workflow.isRetired)
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testNilOriginalNavigationDoesNotDismissParent() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let parent = try XCTUnwrap(h.coordinator)
        parent.onObjectOpen(screenData: nil)
        XCTAssertFalse(parent.dismiss)
        XCTAssertTrue(h.coordinatorOutput.opened.isEmpty)
        await h.stopAndAssert()
    }

    func testNoOriginalVMReservationMeansNoDestructiveConfirmation() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        let parent = try XCTUnwrap(h.coordinator)
        var answers: [Bool] = []
        parent.onDeleteTap { answers.append($0) }
        XCTAssertEqual(answers, [false])
        XCTAssertNil(parent.deletionAlertData)
        XCTAssertNil(h.model.workflow.confirmationID)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        await h.stopAndAssert()
    }

    func testReadonlyWorkflowCannotReserveDestructiveConfirmation() async throws {
        let h = ObjectRelationHarness(
            editable: false, preloaded: [objectRelationOption("a")], coordinated: true
        )
        await h.ready()
        let parent = try XCTUnwrap(h.coordinator)
        h.model.onOptionDelete(h.a)
        XCTAssertNil(parent.confirmationPresentationID)
        XCTAssertNil(parent.deletionAlertData)
        XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        await h.stopAndAssert()
    }

    func testUncertainOutcomeSurvivesSameCoordinatorConsumerReplacement() async throws {
        let h = ObjectRelationHarness(coordinated: true)
        await h.ready()
        h.actions.archiveGate.nextError = ObjectRelationTestFailure.failed
        let (parent, id) = try begin(h)
        parent.answerDeletion(id: id, confirmed: true)
        await objectRelationWait { h.model.workflow.hasUncertainOutcome }
        parent.deletionDidDismiss(id: id)
        h.model.presentationDidDisappear()
        await objectRelationWait {
            h.readerReturned == h.readers.count && h.selected.subscriptions.active == 0
        }
        let replacement = ObjectPropertyListViewModel(
            data: parent.data, output: parent, workflow: parent.workflow,
            selectedOptionsModel: h.selected, objectActionsService: h.actions
        )
        replacement.presentationDidAppear()
        let reader = Task { @MainActor in
            await replacement.startSelectedOptionsSubscription(replacement.readerKey)
        }
        await objectRelationWait { replacement.hasSelectionSnapshot }
        await replacement.searchTextChanged(replacement.searchKey)
        XCTAssertTrue(replacement.workflow === parent.workflow)
        XCTAssertTrue(replacement.workflow.canPublish)
        XCTAssertFalse(replacement.options.isEmpty)
        XCTAssertTrue(replacement.workflow.hasUncertainOutcome)
        XCTAssertFalse(replacement.canClear)
        XCTAssertFalse(replacement.canChangeOptions)
        replacement.onClear()
        replacement.onObjectDuplicate(h.a)
        XCTAssertEqual(h.actions.archiveCalls.count, 1)
        XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        XCTAssertTrue(h.selected.calls.isEmpty)
        replacement.presentationDidDisappear()
        await reader.value
        XCTAssertEqual(h.selected.subscriptions.active, 0)
        await h.stopAndAssert()
    }

    func testReadonlyIncomingRowsCannotSilentlyReuseOldStateNavigation() async throws {
        let old = objectRelationOption("\u{00E9}")
        let next = objectRelationOption("e\u{0301}")
        let h = ObjectRelationHarness(
            editable: false, initialIDs: [old.id], preloaded: [old], coordinated: true
        )
        await h.ready()
        let parent = try XCTUnwrap(h.coordinator)
        let changed = ObjectPropertyListData(
            configuration: parent.data.configuration,
            interactor: parent.data.interactor,
            relationSelectedOptionsModel: parent.data.relationSelectedOptionsModel,
            preloadedReadOnlyOptions: [next]
        )
        parent.inputDidChange(ObjectPropertyListInput(changed))
        h.model.onOpen(old)
        XCTAssertTrue(parent.workflow.isRetired)
        XCTAssertNotNil(h.model.contextNotice)
        XCTAssertTrue(h.coordinatorOutput.opened.isEmpty)
        XCTAssertTrue(h.search.calls.isEmpty)
        await h.stopAndAssert()
    }
}
