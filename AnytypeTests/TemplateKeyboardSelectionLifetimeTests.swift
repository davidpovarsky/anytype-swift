import Foundation
import SwiftUI
import XCTest
import Services
@testable import Anytype

/// Retained production key handlers and original protocol/UIKit lifetime edges.
/// Each fixture drains the original owners before its existing emergency cleanup.
@MainActor
final class TemplateKeyboardSelectionLifetimeTests: XCTestCase {
    func testRetainedTypeHandlersCannotFocusScrollOrOpenAfterQueryChange() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            let move = { p.send(.rightArrow, snapshot: key) }
            let activate = { p.send(.return, snapshot: key) }
            f.model.setCatalogQuery("Beta", presentationID: f.model.presentationID)
            XCTAssertFalse(move())
            XCTAssertFalse(activate())
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let current = try typeTemplateKeyboardSnapshot(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: current))
            XCTAssertTrue(p.send(.return, snapshot: current))
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["template-b"])
        }
    }

    func testRetainedTypeHandlersCannotBorrowTheReorderedRowAtAnOldPosition() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            let a = f.template("a")
            let b = f.template("b")
            try await f.load(rows: [a, b])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            let retained = { p.send(.return, snapshot: key) }
            await f.subscription.publish(0, rows: [b, a])
            try await f.waitUntil("original reordered keyboard catalog") {
                f.model.catalogSnapshot != key.catalog && f.model.templates.map(\.id) == ["template-b", "template-a"]
            }
            XCTAssertFalse(retained())
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testRetainedTypeHandlerRejectsSameIDWithChangedFullPreview() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a", title: "Before")])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            let retained = { p.send(.return, snapshot: key) }
            await f.subscription.publish(0, rows: [f.template("a", title: "After")])
            try await f.waitUntil("changed actual full preview") { f.model.catalogSnapshot != key.catalog }
            XCTAssertFalse(retained())
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertEqual(p.scrolls.count, 1)
        }
    }

    func testOldTypePresentationCannotActAfterRealReaderRetirementAndReappearance() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            let row = f.template("a")
            try await f.load(rows: [row])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            let retained = { p.send(.return, snapshot: key) }
            f.model.onDisappear()
            f.model.onAppear()
            _ = f.startRead()
            _ = try await f.waitForStart(1)
            await f.subscription.publish(1, rows: [row])
            try await f.waitUntil("real replacement type presentation ready") {
                !f.model.isLoadingTemplates && f.model.templatesCount == 1
            }
            XCTAssertNotEqual(f.model.presentationID, key.catalog.presentationID)
            XCTAssertFalse(retained())
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testTypeWitnessCannotBeAppliedToAnotherRealModelWithSameInputIdentity() async throws {
        try await withTemplateWorkflowFixture(editable: false, objectID: "same-type", spaceID: "same-space") { first in
            try await first.load()
            let old = try typeTemplateKeyboardSnapshot(first.model)
            try await withTemplateWorkflowFixture(editable: false, objectID: "same-type", spaceID: "same-space") { second in
                try await second.load()
                let p = TypeTemplateKeyboardProbe(second.model)
                XCTAssertFalse(p.send(.rightArrow, snapshot: old))
                XCTAssertFalse(p.send(.return, snapshot: old))
                XCTAssertTrue(p.scrolls.isEmpty)
                XCTAssertNil(second.model.keyboardFocusID)
                XCTAssertTrue(second.output!.navigations.isEmpty)
            }
        }
    }

    func testTypeFocusGetterReentrancyRechecksBeforeAnyFocusOrScroll() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            p.onFocus = { f.model.setCatalogQuery("Beta", presentationID: f.model.presentationID) }
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            p.onFocus = nil
            XCTAssertEqual(f.model.catalogQuery, "Beta")
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testTypeScrollReentryCannotBorrowTheInFlightKey() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a"), f.template("b")])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            var nested: Bool?
            p.onScroll = { nested = p.send(.rightArrow, snapshot: key) }
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            p.onScroll = nil
            XCTAssertEqual(nested, false)
            XCTAssertEqual(p.scrolls, [Array("template-a".utf8)])
            XCTAssertEqual(f.model.keyboardFocusID, Array("template-a".utf8))
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testTypeOutputReentryCannotReplayConsumedActivationOrStartAnotherKey() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load()
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            var nested: [Bool] = []
            f.output!.onNavigation = { _ in
                nested.append(p.send(.return, snapshot: key))
                nested.append(p.send(.rightArrow, snapshot: key))
            }
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            XCTAssertTrue(p.send(.return, snapshot: key))
            f.output!.onNavigation = nil
            XCTAssertEqual(nested, [false, false])
            XCTAssertEqual(f.output!.navigations.count, 1)
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertNil(f.model.keyboardFocusID)
        }
    }

    func testRetainedTypeKeyCannotInterruptAdmittedCreateOrClearItsFailure() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            let error = try XCTUnwrap(f.model.operationFailure).id
            let current = try typeTemplateKeyboardSnapshot(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: current))
            XCTAssertEqual(f.model.operationFailure?.id, error)
            XCTAssertTrue(f.model.canRetryOperation)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let calls = await f.service.requestCount
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(calls, 1)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testApplicationRetainedKeysCannotChooseAfterQueryChangeAndRestoration() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            let retained = { p.send(.return, snapshot: key) }
            h.model.setCatalogQuery("b", from: h.model.readerKey)
            h.model.setCatalogQuery("", from: h.model.readerKey)
            XCTAssertEqual(h.model.catalogSnapshot.results, key.catalog.results)
            XCTAssertNotEqual(h.model.catalogSnapshot, key.catalog)
            XCTAssertFalse(retained())
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testApplicationActualReorderedEmissionInvalidatesSavedScrollAndReturn() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            let savedScroll = {
                h.model.scrollKeyboardFocus(key.rows[1], snapshot: key, isFocused: { true }) { p.scrolls.append($0) }
            }
            let retained = { p.send(.return, snapshot: key) }
            await h.emit([templateFixtureObject("b"), templateFixtureObject("a")])
            XCTAssertFalse(retained())
            XCTAssertFalse(savedScroll())
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertNil(h.model.keyboardFocusID)
        }
    }

    func testApplicationSameIDChangedTitleInvalidatesTheCompleteCatalogWitness() async throws {
        let h = TemplateFixtureHarness(initial: [templateCatalogFixtureObject("a", title: "Before")])
        try await withTemplateKeyboardApplicationFixture(h) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            let retained = { p.send(.return, snapshot: key) }
            await h.emit([templateCatalogFixtureObject("a", title: "After")])
            XCTAssertFalse(retained())
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertEqual(h.model.selectedItem()?.object.objectName, "After")
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testApplicationReappearedOriginalReaderRejectsTheSavedKeyboardAction() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            let retained = { p.send(.return, snapshot: key) }
            h.model.presentationDidDisappear()
            h.model.presentationDidAppear(expectedModel: h.model.identity)
            h.startReader()
            let ready = await templateEventually {
                h.model.catalogIsCurrent && h.service.starts.count == 2 && h.service.counter.active == 1
            }
            XCTAssertTrue(ready)
            XCTAssertNotEqual(h.model.readerKey, key.catalog.selection.reader)
            XCTAssertFalse(retained())
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertEqual(h.service.maximumNative, 1)
        }
    }

    func testActualChildOverlayBlocksSavedKeysAndFocusLossConsumesOnlyKeyboardTarget() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            let retained = { p.send(.return, snapshot: key) }
            let cover = await h.cover()
            XCTAssertTrue(h.host.presentedViewController === cover)
            XCTAssertFalse(retained())
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            h.model.keyboardFocusDidChange(isFocused: false, snapshot: key)
            await h.uncover(cover)
            XCTAssertFalse(retained())
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            let current = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: current))
            XCTAssertTrue(p.send(.return, snapshot: current))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
            XCTAssertEqual(h.output.closes, 0)
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testPendingAndFailedOriginalApplyCannotBeRetriedOrClearedByKeyboard() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(object: true)) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            h.actions.gate.manual = true
            h.model.onApplyButton()
            let entered = await templateEventually { h.actions.gate.active == 1 }
            XCTAssertTrue(entered)
            XCTAssertFalse(p.send(.upArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertEqual(h.actions.calls.count, 1)
            XCTAssertTrue(h.model.isApplying)
            h.actions.gate.release(.failure(TemplateFixtureError.rejected))
            let returned = await templateEventually { h.model.hasUncertainApply && !h.model.isApplying }
            XCTAssertTrue(returned)
            let error = h.model.applyError
            let current = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: current))
            XCTAssertTrue(p.send(.return, snapshot: current))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
            XCTAssertTrue(h.model.hasUncertainApply)
            XCTAssertEqual(h.model.applyError, error)
            XCTAssertFalse(h.model.canApply)
            h.model.onApplyButton()
            XCTAssertEqual(h.actions.calls.count, 1)
            XCTAssertEqual(h.actions.cancellation, [false, false])
            XCTAssertEqual(h.output.closes, 0)
        }
    }

    func testKeyboardPreviewChoicePreservesTheOriginalVoidDefaultUnknownOutcome() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let item = try XCTUnwrap(h.model.selectedItem())
            let output = try XCTUnwrap(h.model.settingsOutput(for: item))
            output.didTapUseTemplateAsDefault(templateId: item.templateId)
            XCTAssertTrue(h.model.parentDefaultRequestPending)
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            XCTAssertTrue(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
            XCTAssertTrue(h.model.parentDefaultRequestPending)
            XCTAssertFalse(h.model.canShowSettings)
            XCTAssertEqual(h.output.defaults, ["a"])
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
        }
    }

    func testApplicationFocusGetterRetirementPreventsPublicationAndScroll() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            p.onFocus = { h.model.incomingModelDidChange(UUID()) }
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            p.onFocus = nil
            XCTAssertTrue(h.model.inputRetired)
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testApplicationScrollReentryCannotMoveOrActivateTheNewTargetTwice() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            var nested: [Bool] = []
            p.onScroll = {
                nested.append(p.send(.downArrow, snapshot: key))
                nested.append(p.send(.return, snapshot: key))
            }
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            p.onScroll = nil
            XCTAssertEqual(nested, [false, false])
            XCTAssertEqual(p.scrolls.map(\.object), [Array("a".utf8)])
            XCTAssertEqual(h.model.keyboardFocusID?.object, Array("a".utf8))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testTypePendingOriginalWriteNilWitnessFocusLossCannotReviveAfterFailure() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let p = TypeTemplateKeyboardProbe(f.model)
            let key = try typeTemplateKeyboardSnapshot(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            XCTAssertTrue(f.model.isPerformingOperation)
            let rendered = f.model.catalogSnapshot
            let owner = ObjectIdentifier(f.model)
            let unavailable = f.model.keyboardSnapshot(
                catalog: rendered, renderedRows: f.model.catalogTemplates.map(\.model)
            )
            XCTAssertNil(unavailable)
            XCTAssertEqual(rendered, key.catalog)
            let retainedFocusLoss = {
                ObjectTypeTemplatePickerView.handleKeyboardFocusChange(
                    snapshot: unavailable, catalog: rendered, owner: owner, model: f.model,
                    isFocused: { p.focused }
                )
            }
            p.focused = false
            retainedFocusLoss()
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertEqual(f.model.catalogSnapshot, rendered)
            XCTAssertNotNil(f.model.operationFailure)
            p.focused = true
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 1)
        }
    }

    func testTypeNilWitnessFocusLossRejectsAnotherQueryAndRegainedLiveFocus() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let p = TypeTemplateKeyboardProbe(f.model)
            let key = try typeTemplateKeyboardSnapshot(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            let rendered = f.model.catalogSnapshot
            let owner = ObjectIdentifier(f.model)
            let unavailable = f.model.keyboardSnapshot(
                catalog: rendered, renderedRows: f.model.catalogTemplates.map(\.model)
            )
            XCTAssertNil(unavailable)
            let retainedFocusLoss = {
                ObjectTypeTemplatePickerView.handleKeyboardFocusChange(
                    snapshot: unavailable, catalog: rendered, owner: owner, model: f.model,
                    isFocused: { p.focused }
                )
            }
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            f.model.setCatalogQuery("a", presentationID: f.model.presentationID)
            let current = try typeTemplateKeyboardSnapshot(f.model)
            XCTAssertNotEqual(current.catalog, rendered)
            XCTAssertTrue(p.send(.rightArrow, snapshot: current))
            let target = try XCTUnwrap(f.model.keyboardFocusID)
            p.focused = false
            retainedFocusLoss()
            XCTAssertEqual(f.model.keyboardFocusID, target)
            p.focused = true
            ObjectTypeTemplatePickerView.handleKeyboardFocusChange(
                snapshot: current, catalog: current.catalog, owner: owner, model: f.model,
                isFocused: { p.focused }
            )
            XCTAssertEqual(f.model.keyboardFocusID, target)
            p.focused = false
            ObjectTypeTemplatePickerView.handleKeyboardFocusChange(
                snapshot: current, catalog: current.catalog, owner: owner, model: f.model,
                isFocused: { p.focused }
            )
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertEqual(f.model.catalogQuery, "a")
            XCTAssertNotNil(f.model.operationFailure)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 1)
        }
    }

    func testCoveredRenderNilWitnessFocusLossUsesActualAdapterAndDoesNotReviveAfterUncover() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(object: true)) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            let reader = h.model.readerKey
            let selected = h.model.selectedTemplate
            let intent = h.model.applyIntent
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            let retainedReturn = { p.send(.return, snapshot: key) }
            let cover = await h.cover()
            let rendered = h.model.catalogSnapshot
            let unavailable = h.model.keyboardSnapshot(
                catalog: rendered, renderedIDs: h.model.catalogItems.map(\.id)
            )
            XCTAssertNil(unavailable)
            XCTAssertTrue(h.model.readerKey.mayRead)
            XCTAssertEqual(h.model.readerKey, reader)
            XCTAssertEqual(rendered, key.catalog)
            let retainedFocusLoss = {
                TemplatePickerView.handleKeyboardFocusChange(
                    snapshot: unavailable, catalog: rendered, model: h.model,
                    isFocused: { p.focused }
                )
            }
            p.focused = false
            retainedFocusLoss()
            await h.uncover(cover)
            p.focused = true
            XCTAssertTrue(h.model.canChooseTemplate)
            XCTAssertEqual(h.model.readerKey, reader)
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertFalse(retainedReturn())
            XCTAssertEqual(h.model.selectedTemplate, selected)
            XCTAssertEqual(h.model.applyIntent, intent)
            XCTAssertEqual(h.model.catalogQuery, "")
            XCTAssertFalse(h.model.parentDefaultRequestPending)
            XCTAssertFalse(h.model.hasUncertainApply)
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertTrue(h.output.defaults.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
        }
    }

    func testCoveredNilWitnessFocusLossRejectsAnotherQueryAndRegainedLiveFocus() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            let cover = await h.cover()
            let rendered = h.model.catalogSnapshot
            let unavailable = h.model.keyboardSnapshot(
                catalog: rendered, renderedIDs: h.model.catalogItems.map(\.id)
            )
            XCTAssertNil(unavailable)
            let retainedFocusLoss = {
                TemplatePickerView.handleKeyboardFocusChange(
                    snapshot: unavailable, catalog: rendered, model: h.model,
                    isFocused: { p.focused }
                )
            }
            await h.uncover(cover)
            h.model.setCatalogQuery("a", from: h.model.readerKey)
            let current = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertNotEqual(current.catalog, rendered)
            XCTAssertTrue(p.send(.downArrow, snapshot: current))
            let target = try XCTUnwrap(h.model.keyboardFocusID)
            p.focused = false
            retainedFocusLoss()
            XCTAssertEqual(h.model.keyboardFocusID, target)
            p.focused = true
            TemplatePickerView.handleKeyboardFocusChange(
                snapshot: current, catalog: current.catalog, model: h.model,
                isFocused: { p.focused }
            )
            XCTAssertEqual(h.model.keyboardFocusID, target)
            p.focused = false
            TemplatePickerView.handleKeyboardFocusChange(
                snapshot: current, catalog: current.catalog, model: h.model,
                isFocused: { p.focused }
            )
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertEqual(h.model.catalogQuery, "a")
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
        }
    }

    func testCoveredNilWitnessFocusLossCannotClearTheReplacementOriginalReaderTarget() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            let cover = await h.cover()
            let rendered = h.model.catalogSnapshot
            let unavailable = h.model.keyboardSnapshot(
                catalog: rendered, renderedIDs: h.model.catalogItems.map(\.id)
            )
            XCTAssertNil(unavailable)
            let retainedFocusLoss = {
                TemplatePickerView.handleKeyboardFocusChange(
                    snapshot: unavailable, catalog: rendered, model: h.model,
                    isFocused: { p.focused }
                )
            }
            await h.uncover(cover)
            h.model.presentationDidDisappear()
            h.model.presentationDidAppear(expectedModel: h.model.identity)
            h.startReader()
            let ready = await templateEventually {
                h.model.catalogIsCurrent && h.service.starts.count == 2 && h.service.counter.active == 1
            }
            XCTAssertTrue(ready)
            let current = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertNotEqual(current.catalog.selection.reader, rendered.selection.reader)
            XCTAssertTrue(p.send(.upArrow, snapshot: current))
            let target = try XCTUnwrap(h.model.keyboardFocusID)
            p.focused = false
            retainedFocusLoss()
            XCTAssertEqual(h.model.keyboardFocusID, target)
            p.focused = true
            XCTAssertTrue(p.send(.return, snapshot: current))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
            XCTAssertEqual(h.service.maximumNative, 1)
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
        }
    }
}
