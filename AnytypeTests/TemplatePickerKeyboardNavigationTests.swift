import Foundation
import SwiftUI
import XCTest
import Services
@testable import Anytype

@MainActor
final class TemplatePickerKeyboardNavigationTests: XCTestCase {
    func testVerticalMovementPreservesOriginalSelectionPreviewAndApplyIntent() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(object: true, defaultID: "b")) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            let selected = h.model.selectedTemplate
            let apply = h.model.applyIntent
            let objects = h.model.items.map(\.object)
            let renders = h.output.renders.count
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            XCTAssertEqual(p.scrolls.map(\.object), [Array("a".utf8), Array("b".utf8)])
            XCTAssertEqual(h.model.selectedTemplate, selected)
            XCTAssertEqual(h.model.applyIntent, apply)
            XCTAssertEqual(h.model.items.map(\.object), objects)
            XCTAssertEqual(h.output.renders.count, renders)
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
        }
    }

    func testPreviousStartsAtLastAndClampsWithoutWrappingOrRepeatedScroll() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            XCTAssertEqual(h.model.keyboardFocusID?.object, Array("b".utf8))
            for _ in 0..<5 { XCTAssertTrue(p.send(.upArrow, phase: .repeat, snapshot: key)) }
            XCTAssertEqual(h.model.keyboardFocusID?.object, Array("a".utf8))
            XCTAssertEqual(p.scrolls.count, 2)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testReturnChoosesExactOriginalPreviewWithoutApplyingOrClosing() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(object: true)) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            let before = h.model.selectionSnapshot
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            XCTAssertTrue(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
            XCTAssertEqual(h.model.selectionSnapshot, before)
            XCTAssertEqual(h.model.applyIntent?.template.object, Array("b".utf8))
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
            XCTAssertTrue(h.output.defaults.isEmpty)
            XCTAssertTrue(h.model.canApply)
        }
    }

    func testHeldDirectionClampsAndRepeatedReturnCannotSelectOrApply() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(object: true)) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            for _ in 0..<5 { XCTAssertTrue(p.send(.downArrow, phase: .repeat, snapshot: key)) }
            XCTAssertEqual(p.scrolls.count, 2)
            XCTAssertFalse(p.send(.return, phase: .repeat, snapshot: key))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
        }
    }

    func testSearchIMEAndUnfocusedResultsIgnoreKeysWithoutSideEffects() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            p.searchFocused = true
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            p.searchFocused = false
            p.focused = false
            XCTAssertFalse(p.send(.upArrow, snapshot: key))
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertEqual(h.model.catalogQuery, "")
        }
    }

    func testModifiedTextTabAndHorizontalKeysRemainSystemOwned() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertFalse(p.send(.tab, snapshot: key))
            XCTAssertFalse(p.send(KeyEquivalent("א"), snapshot: key))
            XCTAssertFalse(p.send(.leftArrow, snapshot: key))
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertFalse(p.send(.downArrow, modifiers: .command, snapshot: key))
            XCTAssertFalse(p.send(.upArrow, modifiers: .shift, snapshot: key))
            XCTAssertFalse(p.send(.return, phase: .up, snapshot: key))
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
        }
    }

    func testFilteredFocusUsesOriginalOrderAndDoesNotClearSelectedOutsideResults() async throws {
        let h = TemplateFixtureHarness(object: true, defaultID: "b", initial: [
            templateCatalogFixtureObject("a", title: "Alpha"),
            templateCatalogFixtureObject("b", title: "Beta"),
            templateCatalogFixtureObject("c", title: "Alpine")
        ])
        try await withTemplateKeyboardApplicationFixture(h) { h, p in
            h.model.setCatalogQuery("Al", from: h.model.readerKey)
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            let intent = h.model.applyIntent
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            XCTAssertEqual(p.scrolls.map(\.object), [Array("a".utf8), Array("c".utf8)])
            XCTAssertTrue(h.model.selectedTemplateIsOutsideCatalogResults)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
            XCTAssertEqual(h.model.applyIntent, intent)
            XCTAssertTrue(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "c")
            XCTAssertEqual(h.model.catalogQuery, "Al")
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testEmptyOrNoMatchCatalogDoesNotInventFocusOrChangeThePreview() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(object: true)) { h, p in
            let selected = h.model.selectedTemplate
            let intent = h.model.applyIntent
            h.model.setCatalogQuery("no matching loaded title", from: h.model.readerKey)
            let key = h.model.keyboardSnapshot(catalog: h.model.catalogSnapshot, renderedIDs: [])
            XCTAssertNil(key)
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.selectedTemplate, selected)
            XCTAssertEqual(h.model.applyIntent, intent)
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(initial: [])) { h, p in
            XCTAssertNil(h.model.keyboardSnapshot(catalog: h.model.catalogSnapshot, renderedIDs: []))
            XCTAssertNil(h.model.selectedTemplate)
            XCTAssertTrue(p.scrolls.isEmpty)
        }
    }

    func testRawCanonicalIDsWithEquivalentUnicodeSpellingStayDistinct() async throws {
        let a = templateCatalogFixtureObject("\u{00e9}", title: "Same")
        let b = templateCatalogFixtureObject("e\u{0301}", title: "Same")
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(initial: [a, b])) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            XCTAssertEqual(p.scrolls.map(\.object), [Array(a.id.utf8), Array(b.id.utf8)])
            XCTAssertNotEqual(p.scrolls[0], p.scrolls[1])
            XCTAssertTrue(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.selectedTemplate?.object, Array(b.id.utf8))
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testReadonlyObjectKeyboardChoicePreservesTheOriginalWriteFence() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(object: true)) { h, p in
            h.document?.setPermission(false)
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            XCTAssertTrue(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
            XCTAssertTrue(h.model.canChooseTemplate)
            XCTAssertFalse(h.model.canApply)
            h.model.onApplyButton()
            XCTAssertTrue(h.actions.calls.isEmpty)
            XCTAssertEqual(h.output.closes, 0)
        }
    }

    func testVanishedSelectionRequiresExplicitKeyboardActivationOfCurrentPreview() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness(defaultID: "b")) { h, p in
            let selected = h.model.selectedTemplate
            await h.emit([templateFixtureObject("c")])
            XCTAssertEqual(h.model.selectedTemplate, selected)
            XCTAssertNil(h.model.selectedItem())
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            XCTAssertTrue(p.send(.downArrow, snapshot: key))
            XCTAssertEqual(h.model.selectedTemplate, selected)
            XCTAssertNil(h.model.selectedItem())
            XCTAssertTrue(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.selectedItem()?.templateId, "c")
            XCTAssertTrue(h.actions.calls.isEmpty)
        }
    }

    func testOnlyTheFullCurrentRenderedProjectionCanSupplyAKeyboardWitness() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let ids = h.model.catalogItems.map(\.id)
            XCTAssertNil(h.model.keyboardSnapshot(catalog: h.model.catalogSnapshot, renderedIDs: Array(ids.reversed())))
            XCTAssertNil(h.model.keyboardSnapshot(catalog: h.model.catalogSnapshot, renderedIDs: Array(ids.prefix(1))))
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertEqual(h.service.starts.count, 1)
            XCTAssertEqual(h.service.counter.active, 1)
        }
    }

    func testLosingKeyboardFocusDoesNotChangeQuerySelectionOrOriginalReader() async throws {
        try await withTemplateKeyboardApplicationFixture(TemplateFixtureHarness()) { h, p in
            let key = try applicationTemplateKeyboardSnapshot(h.model)
            let reader = h.model.readerKey
            XCTAssertTrue(p.send(.upArrow, snapshot: key))
            h.model.keyboardFocusDidChange(isFocused: false, snapshot: key)
            XCTAssertNil(h.model.keyboardFocusID)
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertEqual(h.model.readerKey, reader)
            XCTAssertEqual(h.model.selectedItem()?.templateId, "a")
            XCTAssertEqual(h.model.catalogQuery, "")
            XCTAssertEqual(h.service.starts.count, 1)
            XCTAssertEqual(h.service.stops, 0)
        }
    }
}

@MainActor
func applicationTemplateKeyboardSnapshot(
    _ model: TemplatePickerViewModel,
    file: StaticString = #filePath, line: UInt = #line
) throws -> TemplatePickerViewModel.KeyboardSnapshot {
    try XCTUnwrap(model.keyboardSnapshot(
        catalog: model.catalogSnapshot, renderedIDs: model.catalogItems.map(\.id)
    ), file: file, line: line)
}

@MainActor
func withTemplateKeyboardApplicationFixture(
    _ h: TemplateFixtureHarness,
    _ body: @MainActor (TemplateFixtureHarness, ApplicationTemplateKeyboardProbe) async throws -> Void
) async throws {
    await h.ready()
    do {
        try await body(h, ApplicationTemplateKeyboardProbe(h.model))
        await h.stopAndAssert()
    } catch {
        await h.stopAndAssert()
        throw error
    }
}

@MainActor
final class ApplicationTemplateKeyboardProbe {
    let model: TemplatePickerViewModel
    var focused = true
    var searchFocused = false
    var scrolls: [TemplatePickerViewModel.TemplateID] = []
    var onFocus: (() -> Void)?
    var onScroll: (() -> Void)?
    init(_ model: TemplatePickerViewModel) { self.model = model }

    func send(
        _ key: KeyEquivalent, phase: KeyPress.Phases = .down, modifiers: EventModifiers = [],
        snapshot: TemplatePickerViewModel.KeyboardSnapshot?
    ) -> Bool {
        let result = TemplatePickerView.handleKeyboardInput(
            key: key, phase: phase, modifiers: modifiers,
            snapshot: snapshot, model: model,
            isFocused: { self.onFocus?(); return self.focused && !self.searchFocused },
            scroll: { self.scrolls.append($0); self.onScroll?() }
        )
        if case .handled = result { return true }
        return false
    }
}
