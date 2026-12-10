import Foundation
import SwiftUI
import XCTest
import Services
@testable import Anytype

/// Actual original Type VM, controlled original protocols and the production View adapter.
/// Hardware event delivery, geometry, IME and VoiceOver remain NOT_RUN.
@MainActor
final class ObjectTypeTemplateKeyboardNavigationTests: XCTestCase {
    func testMovementKeepsOriginalOrderDefaultAndAllNativeCallsUntouched() async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setDefault("template-b", emit: false)
            try await f.load(rows: [f.template("b"), f.template("a")])
            let rows = f.model.templates.map(\.model)
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            for _ in 0..<3 { XCTAssertTrue(p.send(.rightArrow, snapshot: key)) }
            XCTAssertEqual(p.scrolls, ["template-b", "template-a", "Add template"].map { Array($0.utf8) })
            XCTAssertEqual(f.model.templates.map(\.model), rows)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 0)
        }
    }

    func testRTLLeftMovesForwardAndRightMovesBackwardWithoutChangingOrder() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a"), f.template("b")])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            p.direction = .rightToLeft
            XCTAssertTrue(p.send(.leftArrow, snapshot: key))
            XCTAssertTrue(p.send(.leftArrow, snapshot: key))
            XCTAssertEqual(f.model.keyboardFocusID, Array("template-b".utf8))
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            XCTAssertEqual(f.model.keyboardFocusID, Array("template-a".utf8))
            XCTAssertEqual(f.model.templates.map(\.id), ["template-a", "template-b"])
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testPreviousBeginsAtLastAndRepeatedMovementClampsWithoutExtraScroll() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a"), f.template("b")])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.leftArrow, snapshot: key))
            XCTAssertEqual(f.model.keyboardFocusID, Array("template-b".utf8))
            for _ in 0..<5 { XCTAssertTrue(p.send(.leftArrow, phase: .repeat, snapshot: key)) }
            XCTAssertEqual(f.model.keyboardFocusID, Array("template-a".utf8))
            XCTAssertEqual(p.scrolls.count, 2)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testReadonlyReturnUsesTheOriginalInspectionRouteAndConsumesFocus() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a"), f.template("b")])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.leftArrow, snapshot: key))
            XCTAssertTrue(p.send(.return, snapshot: key))
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertEqual(f.output!.navigations, [.init(
                objectID: f.document.objectId, spaceID: f.document.spaceId, templateID: "template-b"
            )])
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 0)
        }
    }

    func testAddCardRequiresExplicitReturnAndRetainsOriginalServiceReturn() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.leftArrow, snapshot: key))
            XCTAssertEqual(f.model.keyboardFocusID, Array("Add template".utf8))
            let before = await f.service.requestCount
            XCTAssertEqual(before, 0)
            let attempt = f.capture { XCTAssertTrue(p.send(.return, snapshot: key)) }
            _ = try await f.waitForMutation(0)
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertTrue(f.model.isPerformingOperation)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            try await f.service.complete(0, with: "created-by-original-template-service")
            try await f.waitForAttempt(attempt)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["created-by-original-template-service"])
            let calls = await f.service.requestCount
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(calls, 1)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testEditingModeCannotBypassTheOriginalDisabledPreviewButton() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            f.model.onEditTap(presentationID: f.model.presentationID)
            XCTAssertTrue(f.model.isEditing)
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertTrue(f.output!.navigations.isEmpty)
            f.model.onEditTap(presentationID: f.model.presentationID)
            XCTAssertFalse(f.model.isEditing)
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertEqual(p.scrolls.count, 1)
        }
    }

    func testSearchAndIMEFocusLeaveDirectionAndReturnToTheOriginalTextField() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            p.searchFocused = true
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            p.searchFocused = false
            p.focused = false
            XCTAssertFalse(p.send(.leftArrow, snapshot: key))
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testTabTextModifiedKeysAndRepeatedReturnAreIgnored() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load()
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertFalse(p.send(.tab, snapshot: key))
            XCTAssertFalse(p.send(KeyEquivalent("א"), snapshot: key))
            XCTAssertFalse(p.send(.rightArrow, modifiers: .command, snapshot: key))
            XCTAssertFalse(p.send(.leftArrow, modifiers: .shift, snapshot: key))
            XCTAssertFalse(p.send(.downArrow, snapshot: key))
            XCTAssertFalse(p.send(.rightArrow, phase: .up, snapshot: key))
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, phase: .repeat, snapshot: key))
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertEqual(p.scrolls.count, 1)
            XCTAssertEqual(f.model.keyboardFocusID, Array("template-a".utf8))
        }
    }

    func testEmptyReadonlyCatalogDoesNotInventAKeyboardTarget() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [])
            let p = TypeTemplateKeyboardProbe(f.model)
            let key = f.model.keyboardSnapshot(catalog: f.model.catalogSnapshot, renderedRows: [])
            XCTAssertNil(key)
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertTrue(p.scrolls.isEmpty)
            let calls = await f.service.requestCount
            XCTAssertEqual(calls, 0)
        }
    }

    func testFilteringInvalidatesOnlyKeyboardFocusAndUsesFilteredOriginalRows() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a", title: "Alpha"), f.template("b", title: "Beta")])
            let old = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: old))
            f.model.setCatalogQuery("Beta", presentationID: f.model.presentationID)
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertFalse(p.send(.return, snapshot: old))
            let current = try typeTemplateKeyboardSnapshot(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: current))
            XCTAssertTrue(p.send(.return, snapshot: current))
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["template-b"])
            XCTAssertEqual(f.model.templates.map(\.id), ["template-a", "template-b"])
            XCTAssertEqual(f.model.catalogQuery, "Beta")
        }
    }

    func testRawDistinctIDsDoNotBypassOriginalAmbiguousInstalledRowAdmission() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            let a = f.template("\u{00e9}", title: "Same")
            let b = f.template("e\u{0301}", title: "Same")
            try await f.load(rows: [a, b])
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let ids = key.rows.map { Array($0.id.utf8) }
            XCTAssertEqual(ids, [Array(a.id.utf8), Array(b.id.utf8)])
            XCTAssertNotEqual(ids[0], ids[1])
            XCTAssertNil(f.model.keyboardSnapshot(
                catalog: key.catalog, renderedRows: Array(key.rows.reversed())
            ))
            let p = TypeTemplateKeyboardProbe(f.model)
            // The original isCurrentRow uses String equality and rejects this
            // ambiguous pair. Keyboard must not weaken that existing gate.
            XCTAssertFalse(p.send(.rightArrow, snapshot: key))
            XCTAssertFalse(p.send(.leftArrow, snapshot: key))
            XCTAssertFalse(p.send(.return, snapshot: key))
            f.model.onCatalogTemplateTap(model: key.rows[0], from: key.catalog)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertTrue(p.scrolls.isEmpty)
            XCTAssertNil(f.model.keyboardFocusID)
        }
    }

    func testDuplicateRenderedIDsFailClosedWithoutChangingOriginalCatalog() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            let a = f.template("a")
            try await f.load(rows: [a, a])
            let before = f.model.templates.map(\.model)
            let key = f.model.keyboardSnapshot(
                catalog: f.model.catalogSnapshot, renderedRows: f.model.catalogTemplates.map(\.model)
            )
            XCTAssertNil(key)
            XCTAssertEqual(f.model.templates.map(\.model), before)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testCapturedRenderedRowsMustMatchTheEntireOriginalCatalogProjection() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("a"), f.template("b")])
            let rows = f.model.catalogTemplates.map(\.model)
            XCTAssertNil(f.model.keyboardSnapshot(catalog: f.model.catalogSnapshot, renderedRows: Array(rows.reversed())))
            XCTAssertNil(f.model.keyboardSnapshot(catalog: f.model.catalogSnapshot, renderedRows: Array(rows.prefix(1))))
            XCTAssertNil(f.model.keyboardFocusID)
        }
    }

    func testLosingResultFocusClearsOnlyTheMatchingKeyboardWitness() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let key = try typeTemplateKeyboardSnapshot(f.model)
            let p = TypeTemplateKeyboardProbe(f.model)
            XCTAssertTrue(p.send(.rightArrow, snapshot: key))
            f.model.keyboardFocusDidChange(isFocused: false, snapshot: key)
            XCTAssertNil(f.model.keyboardFocusID)
            XCTAssertFalse(p.send(.return, snapshot: key))
            XCTAssertEqual(f.model.catalogSnapshot, key.catalog)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }
}

@MainActor
func typeTemplateKeyboardSnapshot(
    _ model: ObjectTypeTemplatePickerViewModel,
    file: StaticString = #filePath, line: UInt = #line
) throws -> ObjectTypeTemplatePickerViewModel.KeyboardSnapshot {
    try XCTUnwrap(model.keyboardSnapshot(
        catalog: model.catalogSnapshot, renderedRows: model.catalogTemplates.map(\.model)
    ), file: file, line: line)
}

/// A thin probe calls exactly the production View function; it owns no navigation algorithm.
@MainActor
final class TypeTemplateKeyboardProbe {
    let model: ObjectTypeTemplatePickerViewModel
    var focused = true
    var searchFocused = false
    var direction: LayoutDirection = .leftToRight
    var scrolls: [ObjectTypeTemplatePickerViewModel.KeyboardRowID] = []
    var onFocus: (() -> Void)?
    var onScroll: (() -> Void)?
    init(_ model: ObjectTypeTemplatePickerViewModel) { self.model = model }

    func send(
        _ key: KeyEquivalent, phase: KeyPress.Phases = .down, modifiers: EventModifiers = [],
        snapshot: ObjectTypeTemplatePickerViewModel.KeyboardSnapshot?
    ) -> Bool {
        let result = ObjectTypeTemplatePickerView.handleKeyboardInput(
            key: key, phase: phase, modifiers: modifiers, layoutDirection: direction,
            snapshot: snapshot, model: model,
            isFocused: { self.onFocus?(); return self.focused && !self.searchFocused },
            scroll: { self.scrolls.append($0); self.onScroll?() }
        )
        if case .handled = result { return true }
        return false
    }
}
