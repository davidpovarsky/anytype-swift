import XCTest
import Foundation
import Combine
import Services
import SwiftProtobuf
import AnytypeCore
@testable import Anytype

@MainActor
final class HomeWidgetsHomepagePresentationLifetimeTests: XCTestCase {

    func testOriginalOwnerAndRawEmptyHomepagePresentThePicker() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        XCTAssertTrue(h.model.showHomepagePicker)
        XCTAssertTrue(h.model.homepageWorkflow(id: id).canAdmit())
        XCTAssertFalse(h.model.homepageMutationAttempted)
        await stopped(h)
    }

    func testMissingSpaceDoesNotPresent() async {
        await checkNoPrompt(records: [])
    }

    func testNonOwnerDoesNotPresent() async {
        await checkNoPrompt(records: [HomeHomepageHarness.record(permission: .reader)])
    }

    func testOneToOneSpaceDoesNotPresent() async {
        await checkNoPrompt(records: [HomeHomepageHarness.record(oneToOne: true)])
    }

    func testOriginalNonemptyHomepageValuesDoNotPrompt() async {
        for homepage in [SpaceHomepage.widgets, .graph, .object(objectId: "existing")] {
            await checkNoPrompt(records: [HomeHomepageHarness.record(homepage: homepage)])
        }
    }

    func testInitialAuthenticationStateDoesNotPresent() async {
        await checkNoPrompt(records: [HomeHomepageHarness.record()], state: .auth)
    }

    func testReaderBeforeParentAppearanceWaitsForRealAppearance() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start(appear: false)
        guard await subscribed(h) else { return }
        XCTAssertNil(h.model.homepagePresentationID)
        h.model.homepageParentDidAppear(info: h.info)
        let id = try await ready(h)
        XCTAssertTrue(h.model.isHomepagePickerPresented(id: id))
        await stopped(h)
    }

    func testBindingWithoutActualChildAppearanceCannotAdmit() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        guard await waitFor({ h.model.homepagePresentationID != nil }) else { return }
        let id = try XCTUnwrap(h.model.homepagePresentationID)
        let workflow = h.model.homepageWorkflow(id: id)
        XCTAssertFalse(workflow.canAdmit())
        XCTAssertFalse(workflow.admit())
        h.model.homepagePickerDidAppear(id: id)
        XCTAssertTrue(workflow.canAdmit())
        await stopped(h)
    }

    func testFullOriginalSnapshotRemovalRetiresButHoldsDismissingIdentity() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.spaces.send([])
        guard await waitFor({ !h.model.showHomepagePicker }) else { return }
        XCTAssertEqual(h.model.homepagePresentationID, id)
        XCTAssertFalse(h.model.homepageWorkflow(id: id).canAdmit())
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }

    func testCurrentPermissionIsCheckedBeforeAnotherButtonAdmission() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.spaces.send([HomeHomepageHarness.record(permission: .reader)])
        // Synchronous original snapshot check, without waiting for the UI reader.
        XCTAssertFalse(h.model.homepageWorkflow(id: id).canAdmit())
        XCTAssertFalse(h.model.homepageWorkflow(id: id).admit())
        XCTAssertFalse(h.model.homepageMutationAttempted)
        await stopped(h)
    }

    func testParticipantIdentityReplacementCannotRelabelCapturedPresentation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.spaces.send([HomeHomepageHarness.record(identity: "another-owner")])
        XCTAssertFalse(h.model.homepageWorkflow(id: id).canAdmit())
        XCTAssertFalse(h.model.homepageWorkflow(id: id).admit())
        await stopped(h)
    }

    func testParticipantRecordReplacementCannotRelabelCapturedPresentation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.spaces.send([HomeHomepageHarness.record(participantID: "replacement-record")])
        XCTAssertFalse(h.model.homepageWorkflow(id: id).admit())
        await stopped(h)
    }

    func testParticipantRawSpaceMustCorrespondToOriginalSpace() async {
        await checkNoPrompt(records: [
            HomeHomepageHarness.record(participantSpace: "other-space")
        ])
    }

    func testCanonicalEquivalentButDifferentRawSpaceCannotAdmit() async {
        let decomposed = "space-e\u{301}"
        let composed = "space-\u{e9}"
        let h = HomeHomepageHarness(
            records: [HomeHomepageHarness.record(space: composed, participantSpace: composed)],
            space: decomposed
        )
        defer { h.emergencyStop() }
        h.start()
        guard await subscribed(h) else { return }
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertFalse(h.model.homepageMutationAttempted)
        await stopped(h)
    }

    func testOriginalFirstMatchingSpaceIsPreserved() async {
        await checkNoPrompt(records: [
            HomeHomepageHarness.record(permission: .reader),
            HomeHomepageHarness.record(permission: .owner, participantID: "later-owner")
        ])
    }

    func testNonemptyHomepageBeforeAdmissionRetiresTheInitialPicker() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.spaces.send([HomeHomepageHarness.record(homepage: .widgets)])
        XCTAssertFalse(h.model.homepageWorkflow(id: id).canAdmit())
        guard await waitFor({ !h.model.showHomepagePicker }) else { return }
        XCTAssertEqual(h.model.homepagePresentationID, id)
        await stopped(h)
    }

    func testNativeHomepageEchoAfterAdmissionDoesNotDiscardActualResult() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let workflow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(workflow.admit())
        h.spaces.send([HomeHomepageHarness.record(homepage: .object(objectId: "created-home"))])
        XCTAssertTrue(workflow.canPublish())
        let result = HomeHomepageHarness.result()
        workflow.didSettle(result)
        try h.model.stageHomepagePickerResult(result, id: id)
        XCTAssertEqual(h.navigationCount, 0)
        h.model.homepagePickerDidDismiss(id: id)
        assertOriginalNavigation(h)
        await stopped(h)
    }

    func testFalseBindingDoesNotSubstituteForMatchingDismissal() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.model.homepagePickerBindingChanged(false, id: id)
        XCTAssertEqual(h.model.homepagePresentationID, id)
        XCTAssertEqual(h.navigationCount, 0)
        h.model.homepagePickerDidDismiss(id: id)
        assertOriginalNavigation(h)
        XCTAssertNil(h.model.homepagePresentationID)
        await stopped(h)
    }

    func testMatchingDismissalNavigatesOnceWhenParentStayedVisible() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.model.homepagePickerDidDismiss(id: id)
        h.model.homepagePickerDidDismiss(id: id)
        h.model.homepageParentDidAppear(info: h.info)
        assertOriginalNavigation(h)
        await stopped(h)
    }

    func testDismissalBeforeRealParentAppearanceKeepsResultPending() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.model.homepageParentDidDisappear()
        try stage(h, id: id)
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertEqual(h.model.homepagePresentationID, id)
        h.model.homepageParentDidAppear(info: h.info)
        assertOriginalNavigation(h)
        XCTAssertNil(h.model.homepagePresentationID)
        await stopped(h)
    }

    func testRealParentAppearanceBeforeDismissalIsInsufficient() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.model.homepageParentDidDisappear()
        try stage(h, id: id)
        h.model.homepageParentDidAppear(info: h.info)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertEqual(h.model.homepagePresentationID, id)
        h.model.homepagePickerDidDismiss(id: id)
        assertOriginalNavigation(h)
        await stopped(h)
    }

    func testUnmatchedDismissalCannotConsumeCurrentResult() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.model.homepagePickerDidDismiss(id: UUID())
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertEqual(h.model.homepagePresentationID, id)
        h.model.homepagePickerDidDismiss(id: id)
        assertOriginalNavigation(h)
        await stopped(h)
    }

    func testDismissingIdentityBlocksReplacementAndOldCallbackCannotClearNewOne() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let oldID = try await ready(h)
        h.spaces.send([HomeHomepageHarness.record(permission: .reader)])
        guard await waitFor({ !h.model.showHomepagePicker }) else { return }
        h.spaces.send([HomeHomepageHarness.record()])
        h.model.homepageParentDidAppear(info: h.info)
        XCTAssertEqual(h.model.homepagePresentationID, oldID)
        XCTAssertFalse(h.model.showHomepagePicker)
        h.model.homepagePickerDidDismiss(id: oldID)
        h.model.homepageParentDidAppear(info: h.info)
        let newID = try await ready(h)
        XCTAssertNotEqual(oldID, newID)
        h.model.homepagePickerBindingChanged(false, id: oldID)
        h.model.homepagePickerDidDismiss(id: oldID)
        XCTAssertEqual(h.model.homepagePresentationID, newID)
        XCTAssertTrue(h.model.showHomepagePicker)
        XCTAssertFalse(h.model.homepageWorkflow(id: oldID).admit())
        await stopped(h)
    }

    func testActualKnownResultCannotBeRelabeledByCallbackArgument() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let workflow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(workflow.admit())
        workflow.didSettle(HomeHomepageHarness.result(id: "actual-return"))
        XCTAssertThrowsError(try h.model.stageHomepagePickerResult(
            HomeHomepageHarness.result(id: "different-object"), id: id
        ))
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }

    func testWrongSpaceReturnCannotStageNavigation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let workflow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(workflow.admit())
        let result = HomeHomepageHarness.result(space: "other-space")
        workflow.didSettle(result)
        XCTAssertThrowsError(try h.model.stageHomepagePickerResult(result, id: id))
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }

    func testNoResultCanStageBeforeOriginalServiceSettlement() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        XCTAssertTrue(h.model.homepageWorkflow(id: id).admit())
        XCTAssertThrowsError(try h.model.stageHomepagePickerResult(HomeHomepageHarness.result(), id: id))
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertTrue(h.model.showHomepagePicker)
        await stopped(h)
    }

    func testOriginalNotNowDismissesWithoutObjectNavigation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let workflow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(workflow.admit())
        workflow.didSettle(.later)
        try h.model.stageHomepagePickerResult(.later, id: id)
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertTrue(h.model.homepageMutationAttempted)
        await stopped(h)
    }

    func testUncertainCloseAndSameCoordinatorReopenDoNotAuthorizeAnotherWrite() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let workflow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(workflow.admit())
        workflow.didSettle(nil)
        workflow.close()
        XCTAssertFalse(h.model.showHomepagePicker)
        XCTAssertEqual(h.model.homepagePresentationID, id)
        h.model.homepagePickerDidDismiss(id: id)
        h.model.homepageParentDidDisappear()
        h.model.homepageParentDidAppear(info: h.info)
        h.spaces.send([HomeHomepageHarness.record()])
        XCTAssertTrue(h.model.homepageMutationAttempted)
        XCTAssertTrue(h.model.homepageOutcomeUncertain)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertFalse(workflow.admit())
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }

    func testKnownSuccessDoesNotRepromptFromLaggingEmptySnapshot() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.model.homepagePickerDidDismiss(id: id)
        h.model.homepageParentDidAppear(info: h.info)
        h.spaces.send([HomeHomepageHarness.record()])
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertFalse(h.model.showHomepagePicker)
        XCTAssertTrue(h.model.homepageMutationAttempted)
        XCTAssertFalse(h.model.homepageOutcomeUncertain)
        assertOriginalNavigation(h)
        await stopped(h)
    }

    func testLogoutAndReturnHomeDoNotReviveTheOldPresentation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.state.state = .auth
        XCTAssertFalse(h.model.homepageWorkflow(id: id).admit())
        guard await waitFor({ !h.model.showHomepagePicker }) else { return }
        h.model.homepagePickerDidDismiss(id: id)
        h.state.state = .home
        h.model.homepageParentDidAppear(info: h.info)
        h.spaces.send([HomeHomepageHarness.record()])
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertFalse(h.model.showHomepagePicker)
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }

    func testIncomingDifferentAccountInfoRetiresContinuationPermanently() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.model.homepageParentContextChanged(info: HomeHomepageHarness.info(space: "other-space"))
        h.model.homepagePickerDidDismiss(id: id)
        h.model.homepageParentDidAppear(info: h.info)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertNil(h.model.homepagePresentationID)
        await stopped(h)
    }

    func testMissingPageNavigationKeepsKnownPendingResultUntilActualAppearance() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.model.pageNavigation = nil
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertEqual(h.model.homepagePresentationID, id)
        h.installNavigation()
        h.model.homepageParentDidAppear(info: h.info)
        assertOriginalNavigation(h)
        await stopped(h)
    }

    func testActualChildRetainsOriginalWriteAcrossPermissionRetirement() async throws {
        let h = HomeHomepageHarness()
        let service = HomepageParentServiceProbe()
        defer { service.failIfPending(); h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let child = HomepageCreatePickerViewModel(
            spaceId: "space-A", service: service, workflow: h.model.homepageWorkflow(id: id)
        ) { result in try h.model.stageHomepagePickerResult(result, id: id) }
        child.presentationDidAppear()
        let operation = Task { try await child.onCreate() }
        defer { operation.cancel() }
        guard await waitFor({ service.pending }) else { return }
        h.spaces.send([HomeHomepageHarness.record(permission: .reader)])
        guard await waitFor({ !h.model.showHomepagePicker }) else { return }
        child.presentationDidDisappear()
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertTrue(service.pending)
        XCTAssertTrue(service.finish())
        try await operation.value
        XCTAssertFalse(service.pending)
        XCTAssertEqual(service.cancellationAtReturn, false)
        XCTAssertNotNil(child.actualResult)
        XCTAssertEqual(child.notice, .completionUnavailable)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertTrue(h.model.homepageMutationAttempted)
        await stopped(h)
    }

    func testOldReaderRetirementCannotHideReplacementPresentation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.start(appear: false)
        guard await waitFor({ h.returnedReaders >= 1 && h.spaces.active == 1 }) else { return }
        XCTAssertEqual(h.model.homepagePresentationID, id)
        XCTAssertTrue(h.model.showHomepagePicker)
        XCTAssertEqual(h.spaces.maximumActive, 1)
        await stopped(h)
    }

    func testTwoOverlappingReaderReplacementsLeaveOneSubscriberAndAllCallsDrain() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.start(appear: false)
        h.start(appear: false)
        guard await waitFor({ h.startedReaders == 3 && h.returnedReaders >= 2 && h.spaces.active == 1 }) else { return }
        XCTAssertEqual(h.model.homepagePresentationID, id)
        XCTAssertTrue(h.model.showHomepagePicker)
        XCTAssertEqual(h.spaces.maximumActive, 1)
        XCTAssertEqual(h.state.active, 1)
        await stopped(h)
        XCTAssertEqual(h.returnedReaders, 3)
    }

    func testCancelledNewReaderEntryCannotStealAnExistingReader() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let cancelled = Task { await h.model.startSpaceViewTask() }
        cancelled.cancel()
        await cancelled.value
        XCTAssertEqual(h.spaces.active, 1)
        XCTAssertEqual(h.model.homepagePresentationID, id)
        XCTAssertTrue(h.model.showHomepagePicker)
        await stopped(h)
    }

    func testCancellingOlderOuterCallCannotCancelTheReplacementReader() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        let original = h.start()
        _ = try await ready(h)
        h.start(appear: false)
        guard await waitFor({ h.returnedReaders >= 1 && h.spaces.active == 1 }) else { return }
        original.cancel()
        h.spaces.send([])
        guard await waitFor({ !h.model.showHomepagePicker }) else { return }
        XCTAssertEqual(h.spaces.active, 1)
        XCTAssertEqual(h.spaces.maximumActive, 1)
        await stopped(h)
    }

    func testUnexpectedActualDismissalWithoutResultRetiresItsRecord() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertFalse(h.model.showHomepagePicker)
        XCTAssertFalse(h.model.homepageWorkflow(id: id).admit())
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }

    func testPermissionLossAfterStagingButBeforeDismissalBlocksNavigation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.spaces.send([HomeHomepageHarness.record(permission: .reader)])
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertTrue(h.model.homepageMutationAttempted)
        await stopped(h)
    }

    func testLogoutAfterStagingButBeforeActualDismissalBlocksNavigation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        try stage(h, id: id)
        h.state.state = .auth
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertTrue(h.model.homepageMutationAttempted)
        await stopped(h)
    }


    func testLatePartialCreationRemainsRetainedAfterActualSheetDismissal() async throws {
        let h = HomeHomepageHarness()
        let service = HomepageParentServiceProbe()
        defer { service.failIfPending(); h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let child = HomepageCreatePickerViewModel(
            spaceId: "space-A", service: service, workflow: h.model.homepageWorkflow(id: id)
        ) { result in try h.model.stageHomepagePickerResult(result, id: id) }
        child.presentationDidAppear()
        let operation = Task { try await child.onCreate() }
        defer { operation.cancel() }
        guard await waitFor({ service.pending }) else { return }
        h.spaces.send([HomeHomepageHarness.record(permission: .reader)])
        guard await waitFor({ !h.model.showHomepagePicker }) else { return }
        child.presentationDidDisappear()
        h.model.homepagePickerDidDismiss(id: id)
        XCTAssertNil(h.model.homepagePresentationID)
        let object = ObjectDetails(id: "created-before-setting-failed", values: [
            "spaceId": Google_Protobuf_Value(stringValue: "space-A")
        ])
        XCTAssertTrue(service.fail(HomepageCreationFailure(
            spaceId: "space-A", createdObject: object, underlyingError: HomepageParentFixtureError.failed
        )))
        do { try await operation.value; XCTFail("Expected partial creation error") }
        catch { XCTAssertTrue(error is HomepageCreationFailure) }
        XCTAssertEqual(child.creationFailure?.createdObject, object)
        XCTAssertEqual(h.model.homepageCreationFailure?.createdObject, object)
        XCTAssertTrue(h.model.homepageOutcomeUncertain)
        XCTAssertTrue(h.model.homepageMutationAttempted)
        XCTAssertFalse(h.model.homepageWorkflow(id: id).admit())
        XCTAssertEqual(h.navigationCount, 0)
        XCTAssertFalse(service.pending)
        await stopped(h)
    }

    func testPartialCreationCallbackCannotClaimAnotherPresentation() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let flow = h.model.homepageWorkflow(id: id)
        let foreign = h.model.homepageWorkflow(id: UUID())
        let failure = HomepageCreationFailure(
            spaceId: "space-A", createdObject: ObjectDetails(id: "original-object"),
            underlyingError: HomepageParentFixtureError.failed
        )
        flow.didRetainCreation?(failure)
        XCTAssertNil(h.model.homepageCreationFailure)
        XCTAssertFalse(h.model.homepageOutcomeUncertain)
        XCTAssertTrue(flow.admit())
        foreign.didRetainCreation?(failure)
        XCTAssertNil(h.model.homepageCreationFailure)
        flow.didRetainCreation?(failure)
        XCTAssertEqual(h.model.homepageCreationFailure?.createdObject, failure.createdObject)
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }

    func testPartialObjectSurvivesCloseWithoutBecomingHomepageSuccess() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let flow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(flow.admit())
        let failure = HomepageCreationFailure(
            spaceId: "space-A", createdObject: ObjectDetails(id: "retained-object"),
            underlyingError: HomepageParentFixtureError.failed
        )
        flow.didRetainCreation?(failure)
        flow.didSettle(nil)
        XCTAssertThrowsError(try h.model.stageHomepagePickerResult(HomeHomepageHarness.result(), id: id))
        flow.close()
        h.model.homepagePickerDidDismiss(id: id)
        h.model.homepageParentDidAppear(info: h.info)
        h.spaces.send([HomeHomepageHarness.record()])
        XCTAssertEqual(h.model.homepageCreationFailure?.createdObject, failure.createdObject)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertFalse(h.model.showHomepagePicker)
        XCTAssertFalse(flow.admit())
        XCTAssertTrue(h.model.homepageOutcomeUncertain)
        XCTAssertEqual(h.navigationCount, 0)
        await stopped(h)
    }


    func testPartialCreationCannotReplaceASettledOriginalSuccess() async throws {
        let h = HomeHomepageHarness()
        defer { h.emergencyStop() }
        h.start()
        let id = try await ready(h)
        let flow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(flow.admit())
        let result = HomeHomepageHarness.result()
        flow.didSettle(result)
        flow.didRetainCreation?(HomepageCreationFailure(
            spaceId: "space-A", createdObject: ObjectDetails(id: "stale-partial"),
            underlyingError: HomepageParentFixtureError.failed
        ))
        XCTAssertNil(h.model.homepageCreationFailure)
        XCTAssertFalse(h.model.homepageOutcomeUncertain)
        try h.model.stageHomepagePickerResult(result, id: id)
        h.model.homepagePickerDidDismiss(id: id)
        assertOriginalNavigation(h)
        await stopped(h)
    }

    // Pure presentation cases call the real consumer callbacks with original
    // typed returns; the integrated case above also exercises the actual child VM.
    private func stage(_ h: HomeHomepageHarness, id: UUID) throws {
        let workflow = h.model.homepageWorkflow(id: id)
        XCTAssertTrue(workflow.admit())
        let result = HomeHomepageHarness.result()
        workflow.didSettle(result)
        try h.model.stageHomepagePickerResult(result, id: id)
    }

    private func assertOriginalNavigation(
        _ h: HomeHomepageHarness, file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertEqual(h.navigationCount, 1, file: file, line: line)
        if FeatureFlags.fixChannelHomeBackNavigation {
            XCTAssertEqual(h.replacements.map(\.0), ["space-A"], file: file, line: line)
            XCTAssertTrue(h.opens.isEmpty, file: file, line: line)
        } else {
            XCTAssertEqual(h.opens.map(\.spaceId), ["space-A"], file: file, line: line)
            XCTAssertEqual(h.opens.compactMap(\.objectId), ["created-home"], file: file, line: line)
            XCTAssertTrue(h.replacements.isEmpty, file: file, line: line)
        }
    }

    private func checkNoPrompt(
        records: [ParticipantSpaceViewData], state: ApplicationState = .home
    ) async {
        let h = HomeHomepageHarness(records: records, state: state)
        defer { h.emergencyStop() }
        h.start()
        guard await subscribed(h) else { return }
        // Explicit appearance consumes the same current original snapshots.
        h.model.homepageParentDidAppear(info: h.info)
        XCTAssertNil(h.model.homepagePresentationID)
        XCTAssertFalse(h.model.showHomepagePicker)
        XCTAssertFalse(h.model.homepageMutationAttempted)
        await stopped(h)
    }

    private func ready(_ h: HomeHomepageHarness) async throws -> UUID {
        guard await waitFor({ h.model.homepagePresentationID != nil && h.spaces.active == 1 }) else {
            throw HomepageParentFixtureError.boundaryNotReached
        }
        let id = try XCTUnwrap(h.model.homepagePresentationID)
        h.model.homepagePickerDidAppear(id: id)
        return id
    }

    private func subscribed(_ h: HomeHomepageHarness) async -> Bool {
        await waitFor({ h.spaces.active == 1 && h.state.active == 1 })
    }

    private func stopped(_ h: HomeHomepageHarness) async {
        await h.stopReaders()
        // Assert actual lifetime closure before emergency fixture cleanup.
        XCTAssertEqual(h.returnedReaders, h.startedReaders)
        XCTAssertEqual(h.spaces.active, 0)
        XCTAssertEqual(h.state.active, 0)
        XCTAssertEqual(h.spaces.providerStarts, 0)
        XCTAssertEqual(h.spaces.providerStops, 0)
    }

    @discardableResult
    private func waitFor(
        file: StaticString = #filePath, line: UInt = #line,
        _ condition: () -> Bool
    ) async -> Bool {
        for _ in 0..<5_000 {
            if condition() { return true }
            await Task.yield()
        }
        XCTFail("Controlled original boundary was not reached", file: file, line: line)
        return false
    }
}

private enum HomepageParentFixtureError: Error { case boundaryNotReached, failed }

@MainActor
private final class HomeHomepageHarness {
    let info: AccountInfo
    let spaces: HomepageSpaceSnapshotProbe
    let state: HomepageApplicationStateProbe
    let model: HomeWidgetsCoordinatorViewModel
    var opens: [ScreenData] = []
    var replacements: [(String, AnyHashable)] = []
    var startedReaders = 0
    var returnedReaders = 0
    private var readers: [Task<Void, Never>] = []

    var navigationCount: Int { opens.count + replacements.count }

    init(
        records: [ParticipantSpaceViewData]? = nil,
        state: ApplicationState = .home, space: String = "space-A"
    ) {
        info = Self.info(space: space)
        spaces = HomepageSpaceSnapshotProbe(records ?? [Self.record()])
        self.state = HomepageApplicationStateProbe(state)
        model = HomeWidgetsCoordinatorViewModel(
            info: info, homepageStorage: spaces, homepageState: self.state
        )
        installNavigation()
    }

    func installNavigation() {
        model.pageNavigation = PageNavigation(
            open: { [weak self] in self?.opens.append($0) },
            pushHome: {}, pop: {}, popToFirstInSpace: {}, replace: { _ in },
            replaceHome: { [weak self] in self?.replacements.append(($0, $1)) }
        )
    }

    @discardableResult
    func start(appear: Bool = true) -> Task<Void, Never> {
        if appear { model.homepageParentDidAppear(info: info) }
        let task = Task { @MainActor [self] in
            startedReaders += 1
            await model.startSpaceViewTask()
            returnedReaders += 1
        }
        readers.append(task)
        return task
    }

    func stopReaders() async {
        for task in readers { task.cancel() }
        for task in readers { await task.value }
    }

    func emergencyStop() {
        readers.forEach { $0.cancel() }
        spaces.finish()
        state.finish()
    }

    static func info(space: String = "space-A") -> AccountInfo {
        AccountInfo(
            homeObjectID: "home", archiveObjectID: "archive", profileObjectID: "profile",
            gatewayURL: "", accountSpaceId: space, spaceViewId: "space-view", widgetsId: "widgets",
            analyticsId: "analytics", deviceId: "device", networkId: "network",
            techSpaceId: "tech", ethereumAddress: "", spaceChatId: "", metadataKey: "metadata"
        )
    }

    static func record(
        space: String = "space-A", participantSpace: String? = nil,
        permission: ParticipantPermissions = .owner, identity: String = "identity",
        participantID: String = "participant", oneToOne: Bool = false,
        homepage: SpaceHomepage = .empty
    ) -> ParticipantSpaceViewData {
        let spaceView = SpaceView(details: ObjectDetails(id: "space-view", values: [
            "targetSpaceId": Google_Protobuf_Value(stringValue: space),
            "homepage": Google_Protobuf_Value(stringValue: homepage.rawValue),
            "spaceType": Google_Protobuf_Value(numberValue: Double(
                (oneToOne ? SpaceType.oneToOne : SpaceType.regular).rawValue
            )),
            "spaceLocalStatus": Google_Protobuf_Value(numberValue: Double(SpaceStatus.ok.rawValue))
        ]))
        let participant = Participant(
            id: participantID, localName: "", globalName: "", icon: nil,
            status: ParticipantStatus(rawValue: 0) ?? .UNRECOGNIZED(0),
            permission: permission, identity: identity, identityProfileLink: "",
            spaceId: participantSpace ?? space, type: ""
        )
        return ParticipantSpaceViewData(
            spaceView: spaceView, participant: participant,
            permissions: SpacePermissions(spaceView: spaceView, participant: participant, isLocalMode: false)
        )
    }

    static func result(id: String = "created-home", space: String = "space-A") -> HomepagePickerResult {
        .homepageSet(.object(details: ObjectDetails(id: id, values: [
            "spaceId": Google_Protobuf_Value(stringValue: space),
            "layout": Google_Protobuf_Value(numberValue: Double(DetailsLayout.basic.rawValue)),
            "resolvedLayout": Google_Protobuf_Value(numberValue: Double(DetailsLayout.basic.rawValue))
        ])))
    }
}

private final class HomepageSubscriptionProbe: @unchecked Sendable {
    private let lock = NSLock()
    private var ids: Set<UUID> = []
    private var maximum = 0

    var active: Int { locked { ids.count } }
    var maximumActive: Int { locked { maximum } }

    func begin(_ id: UUID) {
        locked {
            ids.insert(id)
            maximum = max(maximum, ids.count)
        }
    }

    func end(_ id: UUID) { locked { _ = ids.remove(id) } }

    private func locked<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private final class HomepageSpaceSnapshotProbe: ParticipantSpacesStorageProtocol, @unchecked Sendable {
    private let subject: CurrentValueSubject<[ParticipantSpaceViewData], Never>
    private let subscriptions = HomepageSubscriptionProbe()
    private let lock = NSLock()
    private var starts = 0
    private var stops = 0

    init(_ records: [ParticipantSpaceViewData]) { subject = CurrentValueSubject(records) }

    var allParticipantSpaces: [ParticipantSpaceViewData] { subject.value }
    var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        Deferred { [self] in
            let id = UUID()
            return subject.handleEvents(
                receiveSubscription: { [subscriptions] _ in subscriptions.begin(id) },
                receiveCompletion: { [subscriptions] _ in subscriptions.end(id) },
                receiveCancel: { [subscriptions] in subscriptions.end(id) }
            )
        }.eraseToAnyPublisher()
    }
    var spaceSharingInfo: SpaceSharingInfo? { nil }
    var active: Int { subscriptions.active }
    var maximumActive: Int { subscriptions.maximumActive }
    var providerStarts: Int { locked { starts } }
    var providerStops: Int { locked { stops } }
    func startSubscription() async { locked { starts += 1 } }
    func stopSubscription() async { locked { stops += 1 } }
    func send(_ records: [ParticipantSpaceViewData]) { subject.send(records) }
    func finish() { subject.send(completion: .finished) }

    private func locked<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private final class HomepageApplicationStateProbe: ApplicationStateServiceProtocol {
    private let subject: CurrentValueSubject<ApplicationState, Never>
    private let subscriptions = HomepageSubscriptionProbe()

    init(_ state: ApplicationState) { subject = CurrentValueSubject(state) }

    var state: ApplicationState {
        get { subject.value }
        set { subject.send(newValue) }
    }
    var statePublisher: AnyPublisher<ApplicationState, Never> {
        Deferred { [self] in
            let id = UUID()
            return subject.handleEvents(
                receiveSubscription: { [subscriptions] _ in subscriptions.begin(id) },
                receiveCompletion: { [subscriptions] _ in subscriptions.end(id) },
                receiveCancel: { [subscriptions] in subscriptions.end(id) }
            )
        }.eraseToAnyPublisher()
    }
    var active: Int { subscriptions.active }
    func finish() { subject.send(completion: .finished) }
}

private final class HomepageParentServiceProbe: HomepagePickerServiceProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var continuation: CheckedContinuation<HomepageValue, Error>?
    private var returnedCancellation: Bool?
    var pending: Bool { locked { continuation != nil } }
    var cancellationAtReturn: Bool? { locked { returnedCancellation } }

    func createHomepage(spaceId: String, option: HomepagePickerOption) async throws -> HomepageValue {
        let result: HomepageValue = try await withCheckedThrowingContinuation { current in
            locked { continuation = current }
        }
        locked { returnedCancellation = Task.isCancelled }
        return result
    }

    func setHomepage(spaceId: String, homepage: SpaceHomepage) async throws {
        XCTFail("Integrated original Create must not write Widgets")
        throw HomepageParentFixtureError.failed
    }

    func finish() -> Bool {
        let current = locked { let old = continuation; continuation = nil; return old }
        current?.resume(returning: .object(details: ObjectDetails(id: "created-home", values: [
            "spaceId": Google_Protobuf_Value(stringValue: "space-A")
        ])))
        return current != nil
    }

    func fail(_ error: any Error) -> Bool {
        let current = locked { let old = continuation; continuation = nil; return old }
        current?.resume(throwing: error)
        return current != nil
    }

    func failIfPending() {
        let current = locked { let old = continuation; continuation = nil; return old }
        current?.resume(throwing: HomepageParentFixtureError.failed)
    }

    private func locked<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}
