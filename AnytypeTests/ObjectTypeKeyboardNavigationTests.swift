import Foundation
import SwiftUI
import XCTest
import Services
import AnytypeCore
@testable import Anytype

/// Real original VM and the exact View key adapter. Native focus dispatch,
/// scrolling geometry, IME and accessibility execution remain NOT_RUN.
@MainActor
final class ObjectTypeKeyboardNavigationTests: XCTestCase {
    func testNextFollowsTheOriginalSectionAndServiceOrderWithoutWriting() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "types", pinned: [f.details("pin")],
                             objects: [f.details("first"), f.details("second")],
                             lists: [f.details("list", layout: .set)],
                             library: [f.details("library", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertNil(f.model().keyboardFocusID)
            for _ in 0..<5 { XCTAssertTrue(h.send(.downArrow, snapshot: snapshot)) }
            XCTAssertEqual(h.scrolls.map(\.typeIDUTF8), [
                Array("type-pin".utf8), Array("type-list".utf8),
                Array("type-first".utf8), Array("type-second".utf8),
                Array("type-library".utf8)
            ])
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertTrue(f.preferences.calls.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
            let installs = await f.workspace.requestCount
            let deletes = await f.deletions.requestCount
            XCTAssertEqual(installs, 0)
            XCTAssertEqual(deletes, 0)
        }
    }

    func testPreviousStartsAtTheLastResultAndClampsAtTheFirst() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("first"), f.details("last")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.upArrow, snapshot: snapshot))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-last".utf8))
            XCTAssertTrue(h.send(.upArrow, snapshot: snapshot))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-first".utf8))
            XCTAssertTrue(h.send(.upArrow, snapshot: snapshot))
            XCTAssertEqual(h.scrolls.count, 2)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testHeldDownArrowDoesNotWrapOrRepeatedlyScrollAtTheBoundary() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("first"), f.details("last")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            for _ in 0..<6 {
                XCTAssertTrue(h.send(.downArrow, phase: .repeat, snapshot: snapshot))
            }
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-last".utf8))
            XCTAssertEqual(h.scrolls.count, 2)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testReceivingFocusOrResultsDoesNotChooseAType() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            f.model().keyboardFocusDidChange(isFocused: true, snapshot: snapshot)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertTrue(h.scrolls.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
        }
    }

    func testTextTabHorizontalAndModifiedKeysStayOutsideTheResultWorkflow() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("first"), f.details("last")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let focus = f.model().keyboardFocusID
            let passthroughKeys: [KeyEquivalent] = [.tab, .space, .leftArrow, .rightArrow, "a"]
            for key in passthroughKeys {
                XCTAssertFalse(h.send(key, snapshot: snapshot))
            }
            let modifiedCommands: [EventModifiers] = [.command, .option, .control, .shift]
            for modifiers in modifiedCommands {
                XCTAssertFalse(h.send(.downArrow, modifiers: modifiers, snapshot: snapshot))
                XCTAssertFalse(h.send(.return, modifiers: modifiers, snapshot: snapshot))
            }
            XCTAssertEqual(f.model().keyboardFocusID, focus)
            XCTAssertEqual(h.scrolls.count, 1)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testKeyUpAndRepeatedReturnCannotActivateTheFocusedRow() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertFalse(h.send(.downArrow, phase: .up, snapshot: snapshot))
            XCTAssertFalse(h.send(.return, phase: .up, snapshot: snapshot))
            XCTAssertFalse(h.send(.return, phase: .repeat, snapshot: snapshot))
            XCTAssertFalse(f.model().hasCompletedSelection)
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertEqual(h.scrolls.count, 1)
        }
    }

    func testARegionWithoutActualFocusCannotMoveOrActivate() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            h.focused = false
            XCTAssertFalse(h.send(.downArrow, snapshot: snapshot))
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(h.scrolls.isEmpty)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testReadonlyNavigationSkipsLibraryButKeepsInstalledResults() async throws {
        try await withObjectTypeManagementFixture(editable: false) { f in
            try await f.load(query: "types", objects: [f.details("installed")],
                             library: [f.details("library", space: "original-library")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.upArrow, snapshot: snapshot))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-installed".utf8))
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(h.scrolls.count, 1)
            XCTAssertFalse(f.model().participantCanEdit)
            let installs = await f.workspace.requestCount
            XCTAssertEqual(installs, 0)
        }
    }

    func testTheSameObjectInTwoSectionsHasTwoPrivateFocusIdentities() async throws {
        try await withObjectTypeManagementFixture { f in
            let detail = f.details("same")
            try await f.load(pinned: [detail], objects: [detail])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            XCTAssertEqual(snapshot.rows.count, 2)
            XCTAssertNotEqual(snapshot.rows[0].id, snapshot.rows[1].id)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(f.model().keyboardFocusID?.sectionIndex, 0)
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(f.model().keyboardFocusID?.sectionIndex, 2)
            XCTAssertEqual(h.scrolls.count, 2)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testAnAmbiguousDuplicateWithinOneSectionGetsNoKeyboardTarget() async throws {
        try await withObjectTypeManagementFixture { f in
            let detail = f.details("same")
            try await f.load(objects: [detail, detail])
            let sections = try objectTypeKeyboardSections(f)
            XCTAssertNil(f.model().keyboardSnapshot(renderedSections: sections))
            let row = try f.snapshot()
            XCTAssertTrue(f.model().canSelectType(row.type, section: row.section,
                                                  requestID: row.requestID))
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testRawUTF8IdentifiersAreNotCollapsedByThePrivateFocusIdentity() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("first", id: "id-e\u{0301}"),
                                      f.details("second", id: "id-\u{00E9}")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            XCTAssertNotEqual(snapshot.rows[0].id, snapshot.rows[1].id)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(h.scrolls.map(\.typeIDUTF8),
                           [Array("id-e\u{0301}".utf8), Array("id-\u{00E9}".utf8)])
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testRetainedKeyClosureCannotBorrowAReplacementRequestForTheSameQuery() async throws {
        try await withObjectTypeManagementFixture { f in
            let a = f.details("first"), b = f.details("second")
            try await f.load(objects: [a, b])
            let old = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            let retained = h.retained(snapshot: old)
            XCTAssertTrue(retained(.downArrow))
            try await f.replaceQuery("", objects: [b, a])
            let current = try objectTypeKeyboardSnapshot(f)
            XCTAssertNotEqual(old.requestID, current.requestID)
            XCTAssertTrue(h.send(.downArrow, snapshot: current))
            let target = f.model().keyboardFocusID
            let scrollCount = h.scrolls.count
            XCTAssertFalse(retained(.downArrow))
            XCTAssertFalse(retained(.return))
            XCTAssertEqual(f.model().keyboardFocusID, target)
            XCTAssertEqual(target?.typeIDUTF8, Array("type-second".utf8))
            XCTAssertEqual(h.scrolls.count, scrollCount)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testChangingRawQueryBeforeOnChangeInvalidatesTheKeyboardTarget() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(query: "e\u{0301}")
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            f.model().searchText = "\u{00E9}"
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertFalse(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(h.scrolls.count, 1)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testSnapshotRequiresTheCompleteActualRenderedOrderAndDefaultMarks() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(pinned: [f.details("pin")],
                             objects: [f.details("first"), f.details("last")])
            let sections = try objectTypeKeyboardSections(f)
            XCTAssertNil(f.model().keyboardSnapshot(renderedSections: Array(sections.reversed())))
            XCTAssertNil(f.model().keyboardSnapshot(renderedSections: Array(sections.dropLast())))
            let original = try XCTUnwrap(sections.last)
            let row = try XCTUnwrap(original.types.first)
            let changed = ObjectTypeSearchViewModel.SectionData(
                section: original.section,
                types: [.init(type: row.type, isDefault: !row.isDefault)] + Array(original.types.dropFirst()),
                requestID: original.requestID
            )
            XCTAssertNil(f.model().keyboardSnapshot(
                renderedSections: Array(sections.dropLast()) + [changed]
            ))
            XCTAssertNotNil(f.model().keyboardSnapshot(renderedSections: sections))
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testSnapshotRejectsAChangedFullTypeWithTheSameIDAndRequest() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let sections = try objectTypeKeyboardSections(f)
            let section = try XCTUnwrap(sections.first)
            let row = try XCTUnwrap(section.types.first)
            let changed = ObjectTypeSearchViewModel.SectionData(
                section: section.section,
                types: [.init(type: ObjectType(details: f.details("changed", id: row.type.id)),
                              isDefault: row.isDefault)],
                requestID: section.requestID
            )
            XCTAssertNil(f.model().keyboardSnapshot(renderedSections: [changed]))
            XCTAssertNotNil(f.model().keyboardSnapshot(renderedSections: sections))
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testRetainedScrollEffectRejectsAReplacedSearchBeforeItScrolls() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            let target = try XCTUnwrap(f.model().keyboardFocusID)
            let retainedScroll = {
                f.model().scrollKeyboardFocus(target, snapshot: snapshot,
                                               isFocused: { h.focused },
                                               scroll: { h.scrolls.append($0) })
            }
            try await f.replaceQuery("new", objects: [f.details("new")])
            XCTAssertFalse(retainedScroll())
            XCTAssertEqual(h.scrolls.count, 1)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testLosingFocusClearsOnlyTheKeyboardTargetAndDoesNotSelectOnReturn() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            h.focused = false
            f.model().keyboardFocusDidChange(isFocused: h.focused, snapshot: snapshot)
            XCTAssertNil(f.model().keyboardFocusID)
            h.focused = true
            XCTAssertFalse(h.send(.return, snapshot: snapshot))
            XCTAssertTrue(f.completions.isEmpty)
            XCTAssertTrue(f.provider.writes.isEmpty)
        }
    }

    func testOldFocusLossCallbackCannotClearTheNewRequestsFocus() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let old = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            try await f.replaceQuery("new", objects: [f.details("new")])
            let current = try objectTypeKeyboardSnapshot(f)
            XCTAssertTrue(h.send(.downArrow, snapshot: current))
            let target = f.model().keyboardFocusID
            f.model().keyboardFocusDidChange(isFocused: false, snapshot: old)
            XCTAssertEqual(f.model().keyboardFocusID, target)
            XCTAssertEqual(target?.typeIDUTF8, Array("type-new".utf8))
            XCTAssertEqual(h.scrolls.count, 1)
        }
    }

    func testReentrantFocusReadRetiresTheRequestBeforeTheActualScrollEffect() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let snapshot = try objectTypeKeyboardSnapshot(f)
            var reads = 0
            var scrolls: [ObjectTypeSearchViewModel.KeyboardRowID] = []
            let handled = ObjectTypeSearchView.handleKeyboardInput(
                key: .downArrow, phase: .down, modifiers: [], snapshot: snapshot,
                model: f.model(), isFocused: {
                    reads += 1
                    if reads == 2 { f.model().onDisappear() }
                    return true
                }, scroll: { scrolls.append($0) }
            )
            XCTAssertFalse(objectTypeKeyboardWasHandled(handled))
            XCTAssertEqual(reads, 2)
            XCTAssertTrue(scrolls.isEmpty)
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertFalse(f.model().isVisible)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testReentrantKeyFromScrollIsRejectedUntilTheCurrentInputReturns() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load(objects: [f.details("first"), f.details("last")])
            let snapshot = try objectTypeKeyboardSnapshot(f)
            let h = ObjectTypeKeyboardHarness(f.model())
            var nestedHandled: Bool?
            var effects: [ObjectTypeSearchViewModel.KeyboardRowID] = []
            let result = ObjectTypeSearchView.handleKeyboardInput(
                key: .downArrow, phase: .down, modifiers: [], snapshot: snapshot,
                model: f.model(), isFocused: { h.focused }, scroll: { id in
                    effects.append(id)
                    nestedHandled = h.send(.downArrow, snapshot: snapshot)
                }
            )
            XCTAssertTrue(objectTypeKeyboardWasHandled(result))
            XCTAssertEqual(nestedHandled, false)
            XCTAssertEqual(effects.count, 1)
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-first".utf8))
            XCTAssertTrue(h.scrolls.isEmpty)
            XCTAssertTrue(h.send(.downArrow, snapshot: snapshot))
            XCTAssertEqual(f.model().keyboardFocusID?.typeIDUTF8, Array("type-last".utf8))
            XCTAssertEqual(h.scrolls.count, 1)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }

    func testMissingRenderedSnapshotCannotUseCurrentMutableRows() async throws {
        try await withObjectTypeManagementFixture { f in
            try await f.load()
            let h = ObjectTypeKeyboardHarness(f.model())
            XCTAssertFalse(h.send(.downArrow, snapshot: nil))
            XCTAssertFalse(h.send(.return, snapshot: nil))
            XCTAssertNil(f.model().keyboardFocusID)
            XCTAssertTrue(h.scrolls.isEmpty)
            XCTAssertTrue(f.completions.isEmpty)
        }
    }
}

@MainActor
func objectTypeKeyboardSections(
    _ fixture: ObjectTypeManagementFixture
) throws -> [ObjectTypeSearchViewModel.SectionData] {
    guard case .searchResults(let sections) = fixture.model().state else {
        throw ObjectTypeManagementFixtureError.missingRow
    }
    return sections
}

@MainActor
func objectTypeKeyboardSnapshot(
    _ fixture: ObjectTypeManagementFixture
) throws -> ObjectTypeSearchViewModel.KeyboardSnapshot {
    let sections = try objectTypeKeyboardSections(fixture)
    return try XCTUnwrap(fixture.model().keyboardSnapshot(renderedSections: sections))
}

func objectTypeKeyboardWasHandled(_ result: KeyPress.Result) -> Bool {
    if case .handled = result { return true }
    return false
}

/// This fixture records only real production effects. It contains no alternate
/// navigation, selection, membership or lifetime implementation.
@MainActor
final class ObjectTypeKeyboardHarness {
    let model: ObjectTypeSearchViewModel
    var focused = true
    var scrolls: [ObjectTypeSearchViewModel.KeyboardRowID] = []

    init(_ model: ObjectTypeSearchViewModel) { self.model = model }

    @discardableResult
    func send(
        _ key: KeyEquivalent,
        phase: KeyPress.Phases = .down,
        modifiers: EventModifiers = [],
        snapshot: ObjectTypeSearchViewModel.KeyboardSnapshot?
    ) -> Bool {
        objectTypeKeyboardWasHandled(ObjectTypeSearchView.handleKeyboardInput(
            key: key, phase: phase, modifiers: modifiers, snapshot: snapshot,
            model: model, isFocused: { self.focused },
            scroll: { self.scrolls.append($0) }
        ))
    }

    func retained(
        snapshot: ObjectTypeSearchViewModel.KeyboardSnapshot
    ) -> (KeyEquivalent) -> Bool {
        { key in self.send(key, snapshot: snapshot) }
    }
}
