import XCTest
import Foundation
import Services
@testable import Anytype

@MainActor
final class TemplatePickerApplyLifetimeTests: XCTestCase {
    func testApplyUsesTheCapturedOriginalObjectAndCanonicalTemplate() async throws {
        var analytics: [String] = []
        let h = TemplateFixtureHarness(object: true, defaultID: "b", logSelection: { analytics.append($0.id) })
        await h.ready()
        h.actions.gate.manual = true
        let intent = try XCTUnwrap(h.model.applyIntent)
        h.model.onApplyButton(intent)
        XCTAssertTrue(h.model.isApplying)
        _ = await templateEventually { h.actions.gate.active == 1 }
        XCTAssertEqual(h.actions.calls.map(\.object), ["document"])
        XCTAssertEqual(h.actions.calls.map(\.template), ["b"])
        XCTAssertEqual(analytics, ["b"])
        h.actions.gate.release()
        _ = await templateEventually { !h.model.isApplying }
        XCTAssertTrue(h.model.applyReturned)
        await h.stopAndAssert()
    }

    func testRepeatedApplyAndChoiceCannotEnterWhileOriginalWriteIsPending() async throws {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.manual = true
        let intent = try XCTUnwrap(h.model.applyIntent)
        h.model.onApplyButton(intent)
        h.model.onApplyButton(intent)
        h.model.chooseTemplate(TemplatePickerViewModel.TemplateID(templateFixtureObject("b")),
                               from: h.model.selectionSnapshot)
        _ = await templateEventually { h.actions.gate.active == 1 }
        XCTAssertEqual(h.actions.calls.count, 1)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertFalse(h.model.canApply)
        h.actions.gate.release()
        _ = await templateEventually { !h.model.isApplying }
        await h.stopAndAssert()
    }

    func testViewDisappearanceDoesNotCancelTheAdmittedOriginalWrite() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.manual = true
        h.model.onApplyButton()
        _ = await templateEventually { h.actions.gate.active == 1 }
        h.model.presentationDidDisappear()
        XCTAssertTrue(h.model.isApplying)
        XCTAssertEqual(h.actions.cancellation, [false])
        h.actions.gate.release(.failure(TemplateFixtureError.rejected))
        _ = await templateEventually { !h.model.isApplying }
        XCTAssertTrue(h.model.hasUncertainApply)
        XCTAssertEqual(h.output.closes, 0)
        await h.stopAndAssert()
    }

    func testSuccessfulOriginalReturnClosesItsOwnHostOnlyOnce() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.model.onApplyButton()
        _ = await templateEventually { h.dismissals == 1 }
        h.model.presentationStateDidChange()
        h.model.onCloseButtonTap()
        XCTAssertEqual(h.output.closes, 1)
        XCTAssertEqual(h.dismissals, 1)
        XCTAssertTrue(h.lifetime.isRetired)
        XCTAssertTrue(h.model.applyReturned)
        XCTAssertFalse(h.model.hasUncertainApply)
        await h.stopAndAssert()
    }

    func testSuccessfulReturnWaitsForTheActualCoverBeforeClosing() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.manual = true
        h.model.onApplyButton()
        _ = await templateEventually { h.actions.gate.active == 1 }
        let cover = await h.cover()
        h.actions.gate.release()
        _ = await templateEventually { h.model.applyReturned }
        XCTAssertEqual(h.dismissals, 0)
        XCTAssertTrue(h.host.presentedViewController === cover)
        XCTAssertNotNil(h.model.outcomeNotice)
        await h.uncover(cover)
        _ = await templateEventually { h.dismissals == 1 }
        XCTAssertEqual(h.output.closes, 1)
        await h.stopAndAssert()
    }

    func testThrownWriteKeepsUncertaintyAndBlocksAnotherApplication() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.error = TemplateFixtureError.rejected
        h.model.onApplyButton()
        _ = await templateEventually { h.model.hasUncertainApply }
        XCTAssertNotNil(h.model.applyError)
        XCTAssertNotNil(h.model.outcomeNotice)
        XCTAssertEqual(h.output.closes, 0)
        h.model.onApplyButton()
        XCTAssertEqual(h.actions.calls.count, 1)
        XCTAssertFalse(h.model.canApply)
        XCTAssertTrue(h.model.canChooseTemplate)
        await h.stopAndAssert()
    }

    func testCancellationErrorIsAnUncertainNativeOutcomeNotASafeRetry() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.error = CancellationError()
        h.model.onApplyButton()
        _ = await templateEventually { h.model.hasUncertainApply }
        h.model.onApplyButton()
        XCTAssertEqual(h.actions.calls.count, 1)
        XCTAssertFalse(h.model.applyReturned)
        XCTAssertFalse(h.model.canShowSettings)
        XCTAssertEqual(h.output.closes, 0)
        await h.stopAndAssert()
    }

    func testReloadAndFreshEmissionDoNotClearAnUncertainWriteBarrier() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.error = TemplateFixtureError.rejected
        h.model.onApplyButton()
        _ = await templateEventually { h.model.hasUncertainApply }
        h.model.reloadTemplates()
        h.startReader()
        _ = await templateEventually { h.service.starts.count == 2 && h.model.catalogIsCurrent }
        XCTAssertTrue(h.model.hasUncertainApply)
        XCTAssertFalse(h.model.canApply)
        h.model.onApplyButton()
        XCTAssertEqual(h.actions.calls.count, 1)
        await h.stopAndAssert()
    }

    func testRetainedApplyIntentRejectsAChangedOriginalCatalog() async throws {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let intent = try XCTUnwrap(h.model.applyIntent)
        let retained = { h.model.onApplyButton(intent) }
        await h.emit([templateFixtureObject("b"), templateFixtureObject("a")])
        retained()
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertFalse(h.model.isApplying)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        await h.stopAndAssert()
    }

    func testCurrentOriginalPermissionIsCheckedAtTheActionBoundary() async throws {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let intent = try XCTUnwrap(h.model.applyIntent)
        h.document?.setPermission(false, notify: false)
        h.model.onApplyButton(intent)
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertFalse(h.model.isApplying)
        XCTAssertFalse(h.model.canApply)
        XCTAssertTrue(h.model.canChooseTemplate)
        XCTAssertNotNil(h.model.contextNotice)
        await h.stopAndAssert()
    }

    func testPermissionRevokedBeforeTaskEntryDoesNotCallTheOriginalMutation() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.model.onApplyButton()
        XCTAssertTrue(h.model.isApplying)
        h.document?.setPermission(false, notify: false)
        _ = await templateEventually { !h.model.isApplying }
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertFalse(h.model.hasUncertainApply)
        XCTAssertTrue(h.model.inputRetired)
        await h.stopAndAssert()
    }

    func testDocumentClosedBeforeTaskEntryDoesNotCallTheOriginalMutation() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.model.onApplyButton()
        h.document?.setOpened(false, notify: false)
        _ = await templateEventually { !h.model.isApplying }
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertFalse(h.model.hasUncertainApply)
        XCTAssertTrue(h.model.inputRetired)
        await h.stopAndAssert()
    }

    func testChangedDocumentAfterAdmissionDrainsWithoutClosingAnotherContext() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.manual = true
        h.model.onApplyButton()
        _ = await templateEventually { h.actions.gate.active == 1 }
        h.document?.replace(object: "other-document")
        _ = await templateEventually { h.model.inputRetired }
        h.actions.gate.release()
        _ = await templateEventually { !h.model.isApplying }
        XCTAssertTrue(h.model.applyReturned)
        XCTAssertEqual(h.actions.calls.map(\.object), ["document"])
        XCTAssertEqual(h.actions.cancellation, [false, false])
        XCTAssertEqual(h.output.closes, 0)
        await h.stopAndAssert()
    }

    func testTypeOnlyInspectionCannotApplyEvenWithASelectedTemplate() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        XCTAssertNotNil(h.model.selectedItem())
        h.model.onApplyButton()
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertFalse(h.model.showApplyButton)
        XCTAssertTrue(h.model.canChooseTemplate)
        await h.stopAndAssert()
    }

    func testRetiredHostRejectsAnAlreadyCapturedApplyIntent() async throws {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let intent = try XCTUnwrap(h.model.applyIntent)
        XCTAssertTrue(h.lifetime.close())
        h.model.onApplyButton(intent)
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertFalse(h.model.isApplying)
        XCTAssertEqual(h.dismissals, 1)
        await h.stopAndAssert()
    }

    func testOriginalParentDefaultRequestBlocksFurtherMutationWithoutClaimingSuccess() async throws {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let item = try XCTUnwrap(h.model.selectedItem())
        let settings = try XCTUnwrap(h.model.settingsOutput(for: item))
        settings.didTapUseTemplateAsDefault(templateId: item.templateId)
        XCTAssertEqual(h.output.defaults, ["a"])
        XCTAssertTrue(h.model.parentDefaultRequestPending)
        XCTAssertNotNil(h.model.outcomeNotice)
        XCTAssertFalse(h.model.applyReturned)
        h.model.onApplyButton()
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertTrue(h.model.canChooseTemplate)
        await h.stopAndAssert()
    }

    func testChangedIncomingViewIdentityDoesNotCancelAlreadyAdmittedWork() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.manual = true
        h.model.onApplyButton()
        _ = await templateEventually { h.actions.gate.active == 1 }
        h.model.incomingModelDidChange(UUID())
        XCTAssertTrue(h.model.inputRetired)
        XCTAssertTrue(h.model.isApplying)
        h.actions.gate.release()
        _ = await templateEventually { !h.model.isApplying }
        XCTAssertEqual(h.actions.cancellation, [false, false])
        XCTAssertEqual(h.output.closes, 0)
        XCTAssertFalse(h.model.canApply)
        await h.stopAndAssert()
    }

    func testAdmittedOperationRetainsTheActualDocumentUntilItsServiceReturns() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.manual = true
        weak var originalDocument = h.document
        h.model.onApplyButton()
        _ = await templateEventually { h.actions.gate.active == 1 }
        h.document = nil
        XCTAssertNotNil(originalDocument)
        XCTAssertTrue(h.model.isApplying)
        h.actions.gate.release()
        _ = await templateEventually { !h.model.isApplying && originalDocument == nil }
        XCTAssertEqual(h.actions.calls.count, 1)
        XCTAssertEqual(h.actions.cancellation, [false, false])
        await h.stopAndAssert()
    }
}
