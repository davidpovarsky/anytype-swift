import XCTest
import Foundation
import Services
import AnytypeCore
import SwiftProtobuf
@testable import Anytype

/// Uses the existing real TemplatePicker model, UIKit presentation fixture and
/// original subscription protocol. No alternate selector or acceptance hook.
@MainActor
final class TemplatePickerCatalogNavigationTests: XCTestCase {
    func testDirectCatalogChoiceUsesOriginalSelectionAndCanonicalTarget() async {
        let h = TemplateFixtureHarness(initial: [
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("b", title: "Beta")
        ])
        await h.ready()
        let snapshot = h.model.catalogSnapshot
        let b = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.model.chooseCatalogTemplate(b, from: snapshot)
        XCTAssertEqual(h.model.selectedTemplate, b)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        XCTAssertEqual(h.model.selectionSnapshot, snapshot.selection)
        XCTAssertTrue(h.actions.calls.isEmpty)
        XCTAssertEqual(h.output.closes, 0)
        await h.stopAndAssert()
    }

    func testQueryPreservesOrderAndDoesNotRenderOrSelectAnotherTemplate() async {
        let h = TemplateFixtureHarness(initial: [
            templateCatalogFixtureObject("b", title: "Beta"),
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("c", title: "Alpine")
        ])
        await h.ready()
        let selected = h.model.selectedTemplate
        let original = h.model.items.map(\.object)
        let rendered = h.output.renders.count
        h.model.setCatalogQuery("  AL  ", from: h.model.readerKey)
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["a", "c"])
        XCTAssertEqual(h.model.items.map(\.object), original)
        XCTAssertEqual(h.model.selectedTemplate, selected)
        XCTAssertEqual(h.output.renders.count, rendered)
        XCTAssertEqual(h.model.catalogQuery, "  AL  ")
        await h.stopAndAssert()
    }

    func testHebrewQueryLeavesOriginalTitlesAndCanonicalIdentityUntouched() async {
        let h = TemplateFixtureHarness(initial: [
            templateCatalogFixtureObject("m", title: "מִשְׁנָה"),
            templateCatalogFixtureObject("g", title: "גמרא")
        ])
        await h.ready()
        h.model.setCatalogQuery("משנה", from: h.model.readerKey)
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["m"])
        XCTAssertEqual(h.model.catalogItems.first?.object.objectName, "מִשְׁנָה")
        XCTAssertEqual(h.model.catalogItems.first?.id.object, Array("m".utf8))
        XCTAssertEqual(h.model.items.count, 2)
        await h.stopAndAssert()
    }

    func testClearQueryRestoresLoadedRowsWithoutMovingSelection() async {
        let h = TemplateFixtureHarness(defaultID: "b", initial: [
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("b", title: "Beta")
        ])
        await h.ready()
        let key = h.model.readerKey
        let selected = h.model.selectedTemplate
        h.model.setCatalogQuery("Alpha", from: key)
        XCTAssertTrue(h.model.selectedTemplateIsOutsideCatalogResults)
        h.model.setCatalogQuery("", from: key)
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["a", "b"])
        XCTAssertEqual(h.model.selectedTemplate, selected)
        XCTAssertFalse(h.model.selectedTemplateIsOutsideCatalogResults)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        await h.stopAndAssert()
    }

    func testNoMatchRetainsSelectedPreviewAndOriginalApplyIntent() async {
        let h = TemplateFixtureHarness(object: true, defaultID: "b")
        await h.ready()
        let intent = h.model.applyIntent
        let selected = h.model.selectedTemplate
        let previewObject = h.model.selectedItem()?.object
        h.model.setCatalogQuery("no loaded title matches this", from: h.model.readerKey)
        XCTAssertTrue(h.model.catalogItems.isEmpty)
        XCTAssertTrue(h.model.selectedTemplateIsOutsideCatalogResults)
        XCTAssertEqual(h.model.selectedTemplate, selected)
        XCTAssertEqual(h.model.selectedItem()?.object, previewObject)
        XCTAssertEqual(h.model.applyIntent, intent)
        XCTAssertTrue(h.model.canApply)
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testRetainedCatalogCallbackCannotChooseAfterQueryChanges() async {
        let h = TemplateFixtureHarness(initial: [
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("b", title: "Beta")
        ])
        await h.ready()
        let snapshot = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        let retained = { h.model.chooseCatalogTemplate(target, from: snapshot) }
        h.model.setCatalogQuery("Alpha", from: h.model.readerKey)
        retained()
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertNotEqual(snapshot, h.model.catalogSnapshot)
        await h.stopAndAssert()
    }

    func testQueryABADoesNotReadmitOldCatalogCallback() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let snapshot = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        let retained = { h.model.chooseCatalogTemplate(target, from: snapshot) }
        let key = h.model.readerKey
        h.model.setCatalogQuery("not found", from: key)
        h.model.setCatalogQuery("", from: key)
        XCTAssertEqual(h.model.catalogItems.map(\.id), snapshot.results)
        retained()
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertNotEqual(snapshot, h.model.catalogSnapshot)
        await h.stopAndAssert()
    }

    func testOneLiveSearchBindingAcceptsConsecutiveTypingWithoutReaderRestart() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let key = h.model.readerKey
        let input = { (text: String) in h.model.setCatalogQuery(text, from: key) }
        input("ת")
        input("תב")
        input("תבנית b")
        XCTAssertEqual(h.model.catalogQuery, "תבנית b")
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["b"])
        XCTAssertEqual(h.model.readerKey, key)
        XCTAssertEqual(h.service.starts.count, 1)
        XCTAssertEqual(h.service.stops, 0)
        await h.stopAndAssert()
    }

    func testCatalogReorderRequiresANewCapturedSnapshot() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let old = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        let retained = { h.model.chooseCatalogTemplate(target, from: old) }
        await h.emit([templateFixtureObject("b"), templateFixtureObject("a")])
        retained()
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertNotEqual(old, h.model.catalogSnapshot)
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        await h.stopAndAssert()
    }

    func testRenamingTheSameIDInvalidatesTheRetainedCatalogAction() async {
        let h = TemplateFixtureHarness(initial: [
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("b", title: "Before")
        ])
        await h.ready()
        let old = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        let retained = { h.model.chooseCatalogTemplate(target, from: old) }
        await h.emit([
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("b", title: "After")
        ])
        h.model.setCatalogQuery("After", from: h.model.readerKey)
        retained()
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["b"])
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.selectedItem()?.object.objectName, "After")
        await h.stopAndAssert()
    }

    func testMissingSelectionWaitsForAnExplicitFilteredChoice() async {
        let h = TemplateFixtureHarness(defaultID: "b", initial: [
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("b", title: "Beta")
        ])
        await h.ready()
        let selected = h.model.selectedTemplate
        h.model.setCatalogQuery("Beta", from: h.model.readerKey)
        await h.emit([templateCatalogFixtureObject("c", title: "Gamma")])
        XCTAssertEqual(h.model.selectedTemplate, selected)
        XCTAssertNil(h.model.selectedItem())
        XCTAssertTrue(h.model.selectionIsUnavailable)
        XCTAssertTrue(h.model.catalogItems.isEmpty)
        h.model.setCatalogQuery("Gamma", from: h.model.readerKey)
        XCTAssertNil(h.model.selectedItem())
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("c"))
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "c")
        await h.stopAndAssert()
    }

    func testIdenticalTitlesKeepRawDistinctCanonicalIDs() async {
        let composed = templateCatalogFixtureObject("\u{00e9}", title: "Same title")
        let decomposed = templateCatalogFixtureObject("e\u{0301}", title: "Same title")
        let h = TemplateFixtureHarness(initial: [composed, decomposed])
        await h.ready()
        h.model.setCatalogQuery("same", from: h.model.readerKey)
        let ids = h.model.catalogItems.map(\.id)
        XCTAssertEqual(ids.count, 2)
        XCTAssertNotEqual(ids[0], ids[1])
        h.model.chooseCatalogTemplate(ids[1], from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.selectedTemplate?.object, Array(decomposed.id.utf8))
        XCTAssertNotEqual(h.model.selectedTemplate?.object, Array(composed.id.utf8))
        await h.stopAndAssert()
    }

    func testReadonlyTypeRouteCanSearchAndChooseWithoutAWriteGate() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        XCTAssertNil(h.document)
        XCTAssertFalse(h.model.showApplyButton)
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.selectedTemplate, target)
        XCTAssertFalse(h.model.canApply)
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testReadonlyObjectCanInspectSearchResultsButCannotApply() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.document?.setPermission(false)
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.selectedTemplate, target)
        XCTAssertTrue(h.model.canChooseTemplate)
        XCTAssertFalse(h.model.canApply)
        h.model.onApplyButton()
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testRejectedOriginalCatalogCannotBeUnlockedBySearch() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let before = h.model.catalogSnapshot
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        await h.emit([templateFixtureObject("b", space: "foreign")])
        XCTAssertFalse(h.model.catalogIsCurrent)
        let notice = h.model.catalogNotice
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        h.model.chooseCatalogTemplate(target, from: before)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.model.catalogNotice, notice)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        XCTAssertFalse(h.model.canApply)
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testRendererMismatchKeepsOriginalPreviewsBlockedDuringSearch() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.output.transform = { _ in [templateFixtureObject("unrelated")] }
        await h.emit([templateFixtureObject("a"), templateFixtureObject("b")])
        XCTAssertFalse(h.model.catalogIsCurrent)
        h.model.setCatalogQuery("b", from: h.model.readerKey)
        XCTAssertEqual(h.model.catalogQuery, "")
        XCTAssertEqual(h.model.items.map(\.templateId), ["a", "b"])
        XCTAssertFalse(h.model.canChooseTemplate)
        XCTAssertFalse(h.model.canApply)
        await h.stopAndAssert()
    }

    func testEmptyEmissionDoesNotInventMatchesOrConsumeInitialSelection() async {
        let h = TemplateFixtureHarness(defaultID: "b", initial: [])
        await h.ready()
        XCTAssertTrue(h.model.hasCatalogEmission)
        XCTAssertFalse(h.model.isLoading)
        h.model.setCatalogQuery("Beta", from: h.model.readerKey)
        XCTAssertTrue(h.model.catalogItems.isEmpty)
        XCTAssertNil(h.model.selectedTemplate)
        await h.emit([templateCatalogFixtureObject("b", title: "Beta")])
        XCTAssertEqual(h.model.catalogItems.map(\.templateId), ["b"])
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        XCTAssertEqual(h.model.catalogQuery, "Beta")
        await h.stopAndAssert()
    }

    func testQueriesAndDirectChoicesDoNotCreateOrRestartNativeReaders() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let key = h.model.readerKey
        let before = h.model.selectionSnapshot
        for query in ["ת", "תב", "no match", "", "b"] {
            h.model.setCatalogQuery(query, from: key)
        }
        let target = TemplatePickerViewModel.TemplateID(templateFixtureObject("b"))
        h.model.chooseCatalogTemplate(target, from: h.model.catalogSnapshot)
        XCTAssertEqual(h.model.readerKey, key)
        XCTAssertEqual(h.model.selectionSnapshot, before)
        XCTAssertEqual(h.service.starts.count, 1)
        XCTAssertEqual(h.service.stops, 0)
        XCTAssertEqual(h.service.counter.active, 1)
        XCTAssertTrue(h.actions.calls.isEmpty)
        await h.stopAndAssert()
    }
}

func templateCatalogFixtureObject(_ id: String, title: String) -> ObjectDetails {
    templateFixtureObject(id).updated(by: [
        BundledPropertyKey.name.rawValue: Google_Protobuf_Value(stringValue: title)
    ])
}
