import XCTest
import Foundation
import Services
@testable import Anytype

/// Lifetime regressions use the unchanged original protocol gates and actual
/// UIKit fixture edges. They remain authored App tests, not executed acceptance.
@MainActor
final class TemplateCatalogNavigationLifetimeTests: XCTestCase {
    func testOldTypeSearchBindingCannotChangeAReappearedPresentation() async throws {
        try await withTemplateWorkflowFixture { f in
            let row = f.template("a", title: "Alpha")
            try await f.load(rows: [row])
            let old = f.model.presentationID
            let retainedInput = { (text: String) in f.model.setCatalogQuery(text, presentationID: old) }
            retainedInput("Alpha")
            f.model.onDisappear()
            f.model.onAppear()
            _ = f.startRead()
            _ = try await f.waitForStart(1)
            await f.subscription.publish(1, rows: [row])
            try await f.waitUntil("new original type presentation") {
                !f.model.isLoadingTemplates && f.model.templatesCount == 1
            }
            XCTAssertNotEqual(f.model.presentationID, old)
            retainedInput("obsolete input")
            XCTAssertEqual(f.model.catalogQuery, "Alpha")
            f.model.setCatalogQuery("", presentationID: f.model.presentationID)
            XCTAssertEqual(f.model.catalogMatchCount, 1)
        }
    }

    func testOldTypeRowCallbackCannotActOnIdenticalRowsAfterRetirement() async throws {
        try await withTemplateWorkflowFixture { f in
            let original = f.template("a", title: "Alpha")
            try await f.load(rows: [original])
            let row = try f.row()
            let snapshot = f.model.catalogSnapshot
            let retained = { f.model.onCatalogTemplateTap(model: row.model, from: snapshot) }
            f.model.onDisappear()
            f.model.onAppear()
            _ = f.startRead()
            _ = try await f.waitForStart(1)
            await f.subscription.publish(1, rows: [original])
            try await f.waitUntil("replacement original presentation rows") {
                !f.model.isLoadingTemplates && f.model.templatesCount == 1
            }
            retained()
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertNotEqual(f.model.catalogSnapshot, snapshot)
            let current = try f.row()
            f.model.onCatalogTemplateTap(model: current.model, from: f.model.catalogSnapshot)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["template-a"])
        }
    }

    func testChangedOriginalTypeSpaceRejectsSavedSearchAndChoice() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let context = f.model.presentationID
            let snapshot = f.model.catalogSnapshot
            let row = try f.row()
            f.document.setIdentity(spaceID: "changed-original-space")
            f.model.setCatalogQuery("late", presentationID: context)
            f.model.onCatalogTemplateTap(model: row.model, from: snapshot)
            XCTAssertNil(f.model.presentationID)
            XCTAssertFalse(f.model.canSearchCatalog)
            XCTAssertEqual(f.model.catalogQuery, "")
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 0)
        }
    }

    func testTypeSearchCannotInterruptOrDuplicateARetainedCreate() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let snapshot = f.model.catalogSnapshot
            let row = try f.row()
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            f.model.setCatalogQuery("late", presentationID: f.model.presentationID)
            f.model.onCatalogTemplateTap(model: row.model, from: snapshot)
            XCTAssertTrue(f.model.isPerformingOperation)
            XCTAssertFalse(f.model.canSearchCatalog)
            XCTAssertEqual(f.model.catalogQuery, "")
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 1)
            try await f.service.complete(0, with: "created-original-template")
            try await f.waitForAttempt(attempt)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["created-original-template"])
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testCoveredActualApplicationHostCannotSearchOrChooseBehindItsChild() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let key = h.model.readerKey
        let snapshot = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        let cover = await h.cover()
        h.model.setCatalogQuery("b", from: key)
        h.model.chooseCatalogTemplate(target, from: snapshot)
        XCTAssertTrue(h.host.presentedViewController === cover)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertEqual(h.output.closes, 0)
        await h.uncover(cover)
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        await h.stopAndAssert()
    }

    func testOldApplicationReaderKeyCannotChangeAReappearedViewQuery() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let old = h.model.readerKey
        let retainedInput = { (text: String) in h.model.setCatalogQuery(text, from: old) }
        h.model.presentationDidDisappear()
        h.model.presentationDidAppear(expectedModel: h.model.identity)
        h.startReader()
        _ = await templateEventually {
            h.model.catalogIsCurrent && h.service.starts.count == 2
                && h.service.counter.active == 1
        }
        XCTAssertNotEqual(h.model.readerKey, old)
        retainedInput("late input")
        XCTAssertEqual(h.model.catalogQuery, "")
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["b"])
        XCTAssertEqual(h.service.maximumNative, 1)
        await h.stopAndAssert()
    }

    func testRetiredApplicationModelRejectsBothCapturedCatalogControls() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let key = h.model.readerKey
        let snapshot = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.model.incomingModelDidChange(UUID())
        h.model.setCatalogQuery("b", from: key)
        h.model.chooseCatalogTemplate(target, from: snapshot)
        XCTAssertTrue(h.model.inputRetired)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertFalse(h.model.canChooseTemplate)
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testChangedActualDocumentTypeRejectsCatalogBeforeQueuedRefresh() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let key = h.model.readerKey
        let snapshot = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.document?.replace(type: "a-different-original-type")
        // No task yield occurs before both actual consumer admission checks.
        h.model.setCatalogQuery("b", from: key)
        h.model.chooseCatalogTemplate(target, from: snapshot)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertFalse(h.model.canApply)
        XCTAssertTrue(h.actions.calls.isEmpty)
        _ = await templateEventually { h.model.inputRetired }
        await h.stopAndAssert()
    }

    func testRetainedApplyBlocksCatalogActionsAndItsUncertaintySurvivesLaterSearch() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let key = h.model.readerKey
        let snapshot = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.actions.gate.manual = true
        h.model.onApplyButton()
        _ = await templateEventually { h.actions.gate.active == 1 }
        h.model.setCatalogQuery("b", from: key)
        h.model.chooseCatalogTemplate(target, from: snapshot)
        XCTAssertTrue(h.model.isApplying)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertEqual(h.actions.calls.count, 1)
        XCTAssertEqual(h.actions.cancellation, [false])
        h.actions.gate.release(.failure(TemplateFixtureError.rejected))
        _ = await templateEventually { h.model.hasUncertainApply && !h.model.isApplying }
        let originalError = h.model.applyError
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        h.model.setCatalogQuery("", from: h.model.readerKey)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        XCTAssertTrue(h.model.hasUncertainApply)
        XCTAssertEqual(h.model.applyError, originalError)
        XCTAssertFalse(h.model.canApply)
        h.model.onApplyButton()
        XCTAssertEqual(h.actions.calls.count, 1)
        XCTAssertEqual(h.actions.cancellation, [false, false])
        XCTAssertEqual(h.output.closes, 0)
        await h.stopAndAssert()
    }

    func testOriginalVoidDefaultOutcomeRemainsUnknownAcrossCatalogNavigation() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        guard let item = h.model.selectedItem(),
              let output = h.model.settingsOutput(for: item) else {
            await h.stopAndAssert()
            return XCTFail("Expected the actual original settings receiver")
        }
        output.didTapUseTemplateAsDefault(templateId: item.templateId)
        XCTAssertTrue(h.model.parentDefaultRequestPending)
        XCTAssertEqual(h.output.defaults, ["a"])
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        h.model.setCatalogQuery("", from: h.model.readerKey)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        XCTAssertTrue(h.model.parentDefaultRequestPending)
        XCTAssertNotNil(h.model.outcomeNotice)
        XCTAssertFalse(h.model.canShowSettings)
        XCTAssertEqual(h.output.defaults, ["a"])
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testLoadingSearchDoesNotCreateAnotherNativeStart() async {
        let h = TemplateFixtureHarness()
        await h.mount()
        h.service.startGate.manual = true
        h.startReader()
        _ = await templateEventually { h.service.startGate.active == 1 }
        let key = h.model.readerKey
        h.model.setCatalogQuery("b", from: key)
        XCTAssertTrue(h.model.isLoading)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.service.starts.count, 1)
        h.service.startGate.manual = false
        h.service.startGate.release()
        _ = await templateEventually { h.model.catalogIsCurrent && h.service.counter.active == 1 }
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["b"])
        XCTAssertEqual(h.service.starts.count, 1)
        await h.stopAndAssert()
    }

    func testSearchCannotReactivateAnEndedOriginalCatalogReader() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let snapshot = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.service.finish()
        _ = await templateEventually { h.returnedReaders == 1 && h.service.activeNative == 0 }
        let notice = h.model.catalogNotice
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        h.model.chooseCatalogTemplate(target, from: snapshot)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertEqual(h.model.catalogNotice, notice)
        XCTAssertFalse(h.model.catalogIsCurrent)
        XCTAssertEqual(h.service.starts.count, 1)
        XCTAssertEqual(h.service.stops, 1)
        XCTAssertEqual(h.service.counter.active, 0)
        await h.stopAndAssert()
    }
}
