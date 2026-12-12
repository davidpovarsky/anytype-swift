import Foundation
import XCTest
import SwiftUI
import Services
@testable import Anytype

/// Genuine original View key/focus adapters and consumer factories. The original
/// native APIs are controlled by the existing retained fixture producers.
/// These are App-source regressions; Swift/mounted keyboard/IME/Native NOT_RUN.
@MainActor
final class PropertySelectionKeyboardNavigationTests: XCTestCase {
    func testObjectArrowsMoveOnlyActualFocusedRenderedButtons() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            XCTAssertEqual(snapshot.targets.map(\.rawID), [Array("a".utf8), Array("b".utf8)])
            let d = PropertyObjectKeyboardDriver(h.model)
            let first = try XCTUnwrap(snapshot.targets.first)
            d.adopt(first, snapshot: snapshot)
            XCTAssertTrue(propertyKeyboardHandled(d.press(.downArrow, source: first, snapshot: snapshot)))
            XCTAssertEqual(d.focus, snapshot.targets[1])
            XCTAssertEqual(d.scrolls, [snapshot.targets[1]])
            XCTAssertTrue(propertyKeyboardHandled(d.press(.upArrow, source: snapshot.targets[1], snapshot: snapshot)))
            XCTAssertEqual(d.focus, first)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertTrue(h.output.deletions.isEmpty)
        }
    }

    func testObjectReturnConsumesOneOriginalSelectionAndItsRepeat() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: [])) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            h.selected.writes.manual = true
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, phase: .repeat, source: target, snapshot: snapshot)))
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            await objectRelationWait { h.selected.writes.active == 1 }
            XCTAssertEqual(h.selected.calls, ["select:a"])
            XCTAssertNil(d.focus)
            XCTAssertNil(h.model.keyboardTarget)
            XCTAssertTrue(d.scrolls.isEmpty)
            h.selected.writes.release()
            await objectRelationWait { !h.model.workflow.isWorking }
            XCTAssertEqual(h.selected.calls, ["select:a"])
        }
    }

    func testReadOnlyObjectReturnUsesTheOriginalNormalOpenRoute() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(editable: false, initialIDs: ["b"])) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            XCTAssertEqual(target.rawID, Array("b".utf8))
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            _ = d.press(.return, source: target, snapshot: snapshot)
            XCTAssertEqual(h.output.opened, [h.b.screenData])
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        }
    }

    func testSelectedObjectOpenAndUnlinkAreSeparateOrderedNativeButtons() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["b", "a"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let snapshot = h.model.keyboardSnapshot
            XCTAssertEqual(snapshot.targets.map(\.role), [.open, .unlink, .open, .unlink])
            XCTAssertEqual(snapshot.targets.map(\.rawID), [
                Array("b".utf8), Array("b".utf8), Array("a".utf8), Array("a".utf8)
            ])
            let d = PropertyObjectKeyboardDriver(h.model)
            let first = try XCTUnwrap(snapshot.targets.first)
            d.adopt(first, snapshot: snapshot)
            _ = d.press(.downArrow, source: first, snapshot: snapshot)
            XCTAssertEqual(d.focus?.role, .unlink)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
            _ = d.press(.upArrow, source: snapshot.targets[1], snapshot: snapshot)
            _ = d.press(.return, source: first, snapshot: snapshot)
            XCTAssertEqual(h.output.opened, [h.b.screenData])
            XCTAssertEqual(h.selected.ids, ["b", "a"])
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testUnavailableSelectedObjectHasOnlyExplicitUnlinkNotArchive() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["missing"], rows: [])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let snapshot = h.model.keyboardSnapshot
            XCTAssertEqual(snapshot.targets.map(\.role), [.unlink])
            XCTAssertEqual(snapshot.inputs.review.membership, [Array("missing".utf8)])
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            _ = d.press(.return, source: target, snapshot: snapshot)
            await objectRelationWait { h.selected.calls == ["unlink:missing"] && !h.model.workflow.isWorking }
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
            XCTAssertTrue(h.output.deletions.isEmpty)
            XCTAssertNil(h.model.unlinkTargetID)
        }
    }

    func testObjectArrowAtBoundaryDoesNotWrapScrollOrWrite() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            XCTAssertTrue(propertyKeyboardHandled(d.press(.upArrow, source: target, snapshot: snapshot)))
            XCTAssertEqual(d.focus, target)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testObjectTextTabSpaceEscapeDeleteAndModifiedKeysRemainOriginal() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let snapshot = h.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: snapshot)
            let untouchedKeys: [KeyEquivalent] = [.tab, .escape, .delete, KeyEquivalent(" "), KeyEquivalent("א")]
            for key in untouchedKeys {
                XCTAssertFalse(propertyKeyboardHandled(d.press(key, source: target, snapshot: snapshot)))
            }
            for modifiers in [EventModifiers.shift, .command, .option, .control] {
                XCTAssertFalse(propertyKeyboardHandled(d.press(.return, modifiers: modifiers, source: target, snapshot: snapshot)))
            }
            XCTAssertFalse(propertyKeyboardHandled(d.press(.return, phase: .up, source: target, snapshot: snapshot)))
            XCTAssertEqual(d.focus, target)
            XCTAssertEqual(h.model.searchText, "")
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(d.scrolls.isEmpty)
        }
    }

    func testSelectArrowsRetainOriginalSelectedFirstCatalogOrderWithoutMutation() async throws {
        try await withSelectionReviewFixture(ids: ["b"]) { f in
            try await f.load()
            let snapshot = f.model.keyboardSnapshot
            XCTAssertEqual(snapshot.targets.map(\.rawID), [Array("b".utf8), Array("a".utf8)])
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: snapshot)
            _ = d.press(.downArrow, source: target, snapshot: snapshot)
            XCTAssertEqual(d.focus, snapshot.targets[1])
            XCTAssertEqual(d.scrolls, [snapshot.targets[1]])
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.selected.ids, ["b"])
        }
    }

    func testSelectReturnUsesOneOriginalSelectAndWaitsForItsReturn() async throws {
        try await withSelectionReviewFixture(mode: .single, ids: []) { f in
            try await f.load()
            let snapshot = f.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: snapshot)
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, phase: .repeat, source: target, snapshot: snapshot)))
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .select("a"))
            XCTAssertEqual(f.output.closeCount, 0)
            XCTAssertNil(d.focus)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.output.closeCount, 1)
            XCTAssertEqual(f.selected.calls, [.select("a")])
        }
    }

    func testUnknownSelectedTagUsesOriginalRemoveSelectedNeverOptionDelete() async throws {
        try await withSelectionReviewFixture(ids: ["missing"]) { f in
            try await f.load(catalog: [])
            try await f.showSelected(labels: [])
            let snapshot = f.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            XCTAssertEqual(target.role, .remove)
            XCTAssertEqual(target.position, 0)
            XCTAssertNil(snapshot.inputs.review.rows.first?.option)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: snapshot)
            _ = d.press(.return, source: target, snapshot: snapshot)
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .removeSelected("missing"))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.calls, [.removeSelected("missing")])
        }
    }

    func testDuplicateSelectedTagIDsKeepDistinctOriginalRenderedPositions() async throws {
        try await withSelectionReviewFixture(ids: ["a", "a", ""]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let snapshot = f.model.keyboardSnapshot
            XCTAssertEqual(snapshot.inputs.review.rows.map(\.id), [0, 1, 2])
            XCTAssertEqual(snapshot.targets.map(\.position), [0, 1])
            XCTAssertEqual(snapshot.targets.map(\.rawID), [Array("a".utf8), Array("a".utf8)])
            let first = try XCTUnwrap(snapshot.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(first, snapshot: snapshot)
            _ = d.press(.downArrow, source: first, snapshot: snapshot)
            XCTAssertEqual(d.focus?.position, 1)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testSelectedTagFilterKeepsFullMembershipInTheKeyboardWitness() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b"]) { f in
            try await f.load()
            try await f.showSelected(labels: [
                statusTagOption("a", text: "Alpha"), statusTagOption("b", text: "Beta")
            ])
            try await f.setQuery("Beta")
            let snapshot = f.model.keyboardSnapshot
            XCTAssertEqual(snapshot.inputs.rawSelectedIDs, [Array("a".utf8), Array("b".utf8)])
            XCTAssertEqual(snapshot.targets.map(\.rawID), [Array("b".utf8)])
            XCTAssertEqual(snapshot.targets.first?.position, 1)
            let d = PropertySelectKeyboardDriver(f.model)
            let target = try XCTUnwrap(snapshot.targets.first)
            d.adopt(target, snapshot: snapshot)
            _ = d.press(.downArrow, source: target, snapshot: snapshot)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testSelectTextIMEAndModifiedKeysAreNotIntercepted() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let snapshot = f.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: snapshot)
            let untouchedKeys: [KeyEquivalent] = [.tab, .escape, .delete, KeyEquivalent(" "), KeyEquivalent("中")]
            for key in untouchedKeys {
                XCTAssertFalse(propertyKeyboardHandled(d.press(key, source: target, snapshot: snapshot)))
            }
            XCTAssertFalse(propertyKeyboardHandled(d.press(.downArrow, modifiers: .shift, source: target, snapshot: snapshot)))
            XCTAssertFalse(propertyKeyboardHandled(d.press(.return, phase: .up, source: target, snapshot: snapshot)))
            XCTAssertEqual(d.focus, target)
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.model.searchText, "")
        }
    }



    func testReadOnlySelectedTagsHaveNoKeyboardRemovalTargetOrWriterAdmission() async throws {
        try await withSelectionReviewFixture(editable: false, ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.map(\.optionID), ["a"])
            XCTAssertTrue(f.model.keyboardSnapshot.targets.isEmpty)
            XCTAssertFalse(f.model.canMutate)
            XCTAssertFalse(f.actions().remove(try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)))
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testEmptyObjectSearchConsumesOldReturnWithoutFocusScrollOrWrite() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: [])) { h in
            await h.ready()
            let old = h.model.keyboardSnapshot
            let target = try XCTUnwrap(old.targets.first)
            let d = PropertyObjectKeyboardDriver(h.model)
            d.adopt(target, snapshot: old)
            h.search.catalog = []
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.model.options.isEmpty)
            XCTAssertTrue(h.model.keyboardSnapshot.targets.isEmpty)
            d.inputsChanged(snapshot: h.model.keyboardSnapshot)
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: old)))
            XCTAssertNil(d.focus)
            XCTAssertTrue(d.scrolls.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testDuplicatePreloadedObjectRowsNeverShareOneNativeKeyboardTarget() async throws {
        let repeated = objectRelationOption("duplicate")
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(
            editable: false, preloaded: [repeated, repeated]
        )) { h in
            await h.ready()
            XCTAssertEqual(h.model.options, [repeated, repeated])
            XCTAssertTrue(h.model.keyboardSnapshot.targets.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.output.opened.isEmpty)
        }
    }

    func testDuplicateCatalogTagRowsRemainUnchangedButAreNotAmbiguousFocusTargets() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load(catalog: [statusTagOption("a"), statusTagOption("a"), statusTagOption("b")])
            let snapshot = f.model.keyboardSnapshot
            XCTAssertEqual(snapshot.inputs.review.catalogOptions.map(\.id), ["a", "a", "b"])
            XCTAssertEqual(snapshot.targets.map(\.rawID), [Array("b".utf8)])
            XCTAssertEqual(snapshot.targets.map(\.position), [2])
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testRecognizedReturnWithoutCurrentNativeFocusIsHandledButCannotActivate() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let snapshot = f.model.keyboardSnapshot
            let target = try XCTUnwrap(snapshot.targets.first)
            let d = PropertySelectKeyboardDriver(f.model)
            d.adopt(target, snapshot: snapshot)
            d.focus = nil
            XCTAssertTrue(propertyKeyboardHandled(d.press(.return, source: target, snapshot: snapshot)))
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertTrue(d.scrolls.isEmpty)
        }
    }
}

func propertyKeyboardHandled(_ result: KeyPress.Result) -> Bool {
    if case .handled = result { return true }
    return false
}

/// Focus is supplied as a live binding-like getter, exactly as in the View.
/// No helper grants selection authority or bypasses the original VM factory.
@MainActor
final class PropertyObjectKeyboardDriver {
    let model: ObjectPropertyListViewModel
    var focus: ObjectPropertyListViewModel.KeyboardTarget?
    var scrolls: [ObjectPropertyListViewModel.KeyboardTarget] = []
    var onSetFocus: ((ObjectPropertyListViewModel.KeyboardTarget?) -> Void)?
    init(_ model: ObjectPropertyListViewModel) { self.model = model }
    @discardableResult
    func adopt(_ target: ObjectPropertyListViewModel.KeyboardTarget,
               snapshot: ObjectPropertyListViewModel.KeyboardSnapshot) -> Bool {
        focus = target
        return ObjectPropertyListView.keyboardFocusDidChange(
            snapshot: snapshot, model: model, actualFocus: { self.focus }
        )
    }
    @discardableResult
    func loseFocus(snapshot: ObjectPropertyListViewModel.KeyboardSnapshot) -> Bool {
        focus = nil
        return ObjectPropertyListView.keyboardFocusDidChange(
            snapshot: snapshot, model: model, actualFocus: { self.focus }
        )
    }
    @discardableResult
    func inputsChanged(snapshot: ObjectPropertyListViewModel.KeyboardSnapshot) -> Bool {
        ObjectPropertyListView.keyboardInputsDidChange(
            snapshot: snapshot, model: model, actualFocus: { self.focus },
            setFocus: { self.focus = $0; self.onSetFocus?($0) }
        )
    }
    func press(_ key: KeyEquivalent, phase: KeyPress.Phases = .down,
               modifiers: EventModifiers = [],
               source: ObjectPropertyListViewModel.KeyboardTarget,
               snapshot: ObjectPropertyListViewModel.KeyboardSnapshot) -> KeyPress.Result {
        ObjectPropertyListView.handleKeyboardInput(
            key: key, phase: phase, modifiers: modifiers, source: source,
            snapshot: snapshot, model: model, actualFocus: { self.focus },
            setFocus: { self.focus = $0; self.onSetFocus?($0) },
            scroll: { self.scrolls.append($0) }
        )
    }
}

@MainActor
final class PropertySelectKeyboardDriver {
    let model: SelectPropertyListViewModel
    var focus: SelectPropertyListViewModel.KeyboardTarget?
    var scrolls: [SelectPropertyListViewModel.KeyboardTarget] = []
    var onSetFocus: ((SelectPropertyListViewModel.KeyboardTarget?) -> Void)?
    init(_ model: SelectPropertyListViewModel) { self.model = model }
    @discardableResult
    func adopt(_ target: SelectPropertyListViewModel.KeyboardTarget,
               snapshot: SelectPropertyListViewModel.KeyboardSnapshot) -> Bool {
        focus = target
        return SelectPropertyListView.keyboardFocusDidChange(
            snapshot: snapshot, model: model, actualFocus: { self.focus }
        )
    }
    @discardableResult
    func loseFocus(snapshot: SelectPropertyListViewModel.KeyboardSnapshot) -> Bool {
        focus = nil
        return SelectPropertyListView.keyboardFocusDidChange(
            snapshot: snapshot, model: model, actualFocus: { self.focus }
        )
    }
    @discardableResult
    func inputsChanged(snapshot: SelectPropertyListViewModel.KeyboardSnapshot) -> Bool {
        SelectPropertyListView.keyboardInputsDidChange(
            snapshot: snapshot, model: model, actualFocus: { self.focus },
            setFocus: { self.focus = $0; self.onSetFocus?($0) }
        )
    }
    func press(_ key: KeyEquivalent, phase: KeyPress.Phases = .down,
               modifiers: EventModifiers = [],
               source: SelectPropertyListViewModel.KeyboardTarget,
               snapshot: SelectPropertyListViewModel.KeyboardSnapshot) -> KeyPress.Result {
        SelectPropertyListView.handleKeyboardInput(
            key: key, phase: phase, modifiers: modifiers, source: source,
            snapshot: snapshot, model: model, actualFocus: { self.focus },
            setFocus: { self.focus = $0; self.onSetFocus?($0) },
            scroll: { self.scrolls.append($0) }
        )
    }
}
