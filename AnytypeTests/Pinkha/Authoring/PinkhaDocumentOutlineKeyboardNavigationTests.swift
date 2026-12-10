import Foundation
import XCTest
@preconcurrency import Combine
import PinkhaKit
import Services
import AnytypeCore
@testable import Anytype

/// Exercises the exact production Button/action factory and one-use
/// presentation receipt with the real Sidebar and original coalesced stream.
/// Mounted SwiftUI focus, hardware keys, VoiceOver and native execution remain
/// independent acceptance gates; these tests do not simulate an editor owner.
@MainActor
final class PinkhaDocumentOutlineKeyboardPresentationTests: XCTestCase {
    func testActualRenderedButtonKeepsOriginalNativePermissionAndLastVisitedRoute() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let blocks = f.document.children
        let selection = try f.action("c").selectionCallback(in: f.model)
        selection()
        XCTAssertEqual(f.authority.jumps, ["c"])
        XCTAssertEqual(f.model.state.lastVisitedBlockID, "c")
        f.authority.deniedIDs.insert("c")
        selection()
        XCTAssertEqual(f.authority.jumps, ["c"])
        XCTAssertNotNil(f.model.error)
        XCTAssertEqual(f.document.children, blocks)
        XCTAssertTrue(f.authority.nativeDisclosures.isEmpty)
    }

    func testHorizontalFocusUsesTheActualActionWithoutRevealingUntilOriginalButtonActivation() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let action = try f.action("a")
        let target = try focus(action.performKey(in: f.model, key: .right,
            direction: .leftToRight, focusedID: "a"))
        XCTAssertEqual(target, "b")
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertNil(f.model.state.lastVisitedBlockID)
        try f.action(target).selectionCallback(in: f.model)()
        XCTAssertEqual(f.authority.jumps, ["b"])
        XCTAssertEqual(f.model.state.lastVisitedBlockID, "b")
    }

    func testActualDisclosureRetainsOnlyTheSameFocusedRowAtTheMatchingPresentationOnce() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let action = try f.action("b")
        let receipt = try disclosure(action.performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertNotEqual(f.token, before)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "d", "other"])
        XCTAssertTrue(f.model.state.collapsedHeadingIDs.contains("b"))
        XCTAssertTrue(receipt.retains(focusedID: "b"))
        XCTAssertEqual(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"), "b")
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"))
        XCTAssertFalse(receipt.retains(focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertTrue(f.authority.nativeDisclosures.isEmpty)
    }

    func testExpansionUsesOriginalDisclosureThenANewRenderedActionMovesToItsChild() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        f.model.toggleDisplayedOutline("b", presentedBy: f.token)
        let before = f.token
        let old = try f.action("b")
        let receipt = try disclosure(old.performKey(in: f.model, key: .right,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertFalse(f.model.state.collapsedHeadingIDs.contains("b"))
        XCTAssertEqual(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"), "b")
        XCTAssertNil(old.performKey(in: f.model, key: .right, direction: .leftToRight, focusedID: "b"))
        XCTAssertEqual(try focus(f.action("b").performKey(in: f.model, key: .right,
            direction: .leftToRight, focusedID: "b")), "c")
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testFocusedBranchDisclosureKeepsFullOutlinePreferencesAndNativeFoldsUnchanged() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        f.model.toggle("a")
        f.model.focusOutline(on: "a", presentedBy: f.token)
        let originalState = f.model.state
        let originalBlocks = f.document.children
        let key = PinkhaSidebarState.preferenceKey(accountID: "account", spaceID: f.document.spaceId,
            objectID: f.document.objectId, windowID: "window")
        let persisted = f.preferences.data(forKey: key)
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "d"])
        XCTAssertEqual(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"), "b")
        XCTAssertEqual(f.model.state, originalState)
        XCTAssertEqual(f.preferences.data(forKey: key), persisted)
        XCTAssertEqual(f.document.children, originalBlocks)
        XCTAssertTrue(f.authority.nativeDisclosures.isEmpty)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualRightToLeftActionMirrorsParentChildWithoutChangingVerticalOrder() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        XCTAssertEqual(try focus(f.action("a").performKey(in: f.model, key: .left,
            direction: .rightToLeft, focusedID: "a")), "b")
        XCTAssertEqual(try focus(f.action("c").performKey(in: f.model, key: .right,
            direction: .rightToLeft, focusedID: "c")), "b")
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .right,
            direction: .rightToLeft, focusedID: "b"))
        XCTAssertEqual(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"), "b")
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "d", "other"])
    }

    func testHorizontalCallbackDoesNotAcquireFocusFromAnotherRowOrTextControl() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let action = try f.action("b")
        let token = f.token
        let state = f.model.state
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: nil))
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "c"))
        XCTAssertEqual(f.token, token)
        XCTAssertEqual(f.model.state, state)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testSavedActualButtonAndKeyCallbackRejectCloseReopenBeforeANewRender() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let action = try f.action("b")
        let savedButton = action.selectionCallback(in: f.model)
        let oldVisit = f.model.outlineKeyboardVisit
        let rows = f.model.displayedOutlineRows
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertNotEqual(f.model.outlineKeyboardVisit, oldVisit)
        XCTAssertEqual(f.model.displayedOutlineRows, rows)
        savedButton()
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertTrue(f.model.state.collapsedHeadingIDs.isEmpty)
        try f.action("b").selectionCallback(in: f.model)()
        XCTAssertEqual(f.authority.jumps, ["b"])
    }

    func testSavedActualActionRejectsFacetAndPageRoundTripsEvenWithIdenticalRows() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let facetAction = try f.action("b")
        f.model.state.documentFacet = .links
        f.model.state.documentFacet = .outline
        facetAction.selectionCallback(in: f.model)()
        XCTAssertNil(facetAction.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        let pageAction = try f.action("b")
        f.model.state.page = .library
        f.model.state.page = .document
        pageAction.selectionCallback(in: f.model)()
        XCTAssertNil(pageAction.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertTrue(f.model.state.collapsedHeadingIDs.isEmpty)
    }

    func testCapturedActionCannotAdoptAnotherSidebarWithTheSameOpaqueIDs() throws {
        let first = SidebarOutlineKeyboardFixture()
        let second = SidebarOutlineKeyboardFixture(window: "replacement-window")
        defer { first.finish(); second.finish() }
        let action = try first.action("b")
        action.selectionCallback(in: second.model)()
        XCTAssertNil(action.performKey(in: second.model, key: .left, direction: .leftToRight, focusedID: "b"))
        first.model.invalidate()
        action.selectionCallback(in: first.model)()
        XCTAssertNil(action.performKey(in: first.model, key: .left, direction: .leftToRight, focusedID: "b"))
        XCTAssertTrue(first.authority.jumps.isEmpty)
        XCTAssertTrue(second.authority.jumps.isEmpty)
        XCTAssertTrue(second.model.state.collapsedHeadingIDs.isEmpty)
    }

    func testOriginalCurrentOwnerAndOpenedDocumentRemainAdmissionRequirements() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let action = try f.action("a")
        f.authority.isCurrent = false
        action.selectionCallback(in: f.model)()
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "a"))
        XCTAssertNil(f.model.makeOutlineKeyboardSnapshot())
        f.authority.isCurrent = true
        f.document.setOpened(false)
        action.selectionCallback(in: f.model)()
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "a"))
        XCTAssertNil(f.model.makeOutlineKeyboardSnapshot())
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertTrue(f.model.state.collapsedHeadingIDs.isEmpty)
    }

    func testActualQueryReplacementRejectsSavedActionsAndFilteredNavigationNeverDiscloses() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let action = try f.action("b")
        f.model.updateDisplayedOutlineQuery("needle", presentedBy: f.token)
        action.selectionCallback(in: f.model)()
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["a", "b", "c", "other"])
        XCTAssertEqual(try focus(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b")), "a")
        XCTAssertEqual(try focus(f.action("b").performKey(in: f.model, key: .right,
            direction: .leftToRight, focusedID: "b")), "c")
        XCTAssertTrue(f.model.state.collapsedHeadingIDs.isEmpty)
        XCTAssertEqual(f.model.displayedOutlineQuery, "needle")
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualNativeRenameBeforeTheCoalescedNotificationRejectsOldRenderedInput() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let action = try f.action("b")
        let visit = f.model.outlineKeyboardVisit
        f.document.replace([
            ("a", "Root", .header), ("b", "Renamed", .header2),
            ("c", "needle", .header4), ("d", "Sibling", .header2), ("other", "Other needle", .header)
        ], emit: false)
        XCTAssertEqual(f.model.outlineKeyboardVisit, visit)
        XCTAssertEqual(f.model.displayedOutlineRows[1].heading.title, "הלכה Café")
        action.selectionCallback(in: f.model)()
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        XCTAssertTrue(f.model.state.collapsedHeadingIDs.isEmpty)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testFullNativeWitnessIncludesOrdinaryTextOutsideTheFocusedBranch() throws {
        let f = SidebarOutlineKeyboardFixture(headings: [
            ("a", "Root", .header), ("b", "Child", .header2),
            ("body", "Original ordinary text", .text), ("other", "Outside", .header)
        ])
        defer { f.finish() }
        f.model.focusOutline(on: "b", presentedBy: f.token)
        let action = try f.action("b")
        f.document.replace([
            ("a", "Root", .header), ("b", "Child", .header2),
            ("body", "Changed ordinary text", .text), ("other", "Outside", .header)
        ], emit: false)
        action.selectionCallback(in: f.model)()
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(f.model.displayedOutlineRows.map(\.id), ["b"])
    }

    func testActualCoalescedContentOnlyUpdateRetiresTheVisitDespiteEqualOutlinePresentation() async throws {
        let f = SidebarOutlineKeyboardFixture(headings: [
            ("a", "Root", .header), ("b", "Child", .header2), ("body", "Original", .text)
        ])
        defer { f.finish() }
        let action = try f.action("b")
        let oldVisit = f.model.outlineKeyboardVisit
        let oldPresentation = f.token
        await nextVisit(f) {
            f.document.replace([
                ("a", "Root", .header), ("b", "Child", .header2), ("body", "Changed", .text)
            ])
        }
        XCTAssertNotEqual(f.model.outlineKeyboardVisit, oldVisit)
        XCTAssertEqual(f.token, oldPresentation)
        XCTAssertNil(action.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        action.selectionCallback(in: f.model)()
        XCTAssertTrue(f.authority.jumps.isEmpty)
        try f.action("b").selectionCallback(in: f.model)()
        XCTAssertEqual(f.authority.jumps, ["b"])
    }

    func testActualCoalescedReparentUsesCurrentOriginalHierarchyAndRejectsOldFactory() async throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let old = try f.action("c")
        await nextVisit(f) {
            f.document.replace([
                ("a", "Root", .header), ("other", "New parent", .header),
                ("b", "Child", .header3), ("c", "needle", .header4)
            ])
        }
        XCTAssertNil(old.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "c"))
        XCTAssertEqual(try focus(f.action("c").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "c")), "b")
        f.model.toggleDisplayedOutline("b", presentedBy: f.token)
        XCTAssertEqual(try focus(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b")), "other")
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testMalformedOriginalTraversalRejectsImmediatelyAndRetiresThroughItsActualStream() async throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let old = try f.action("b")
        f.document.breakOriginalChildReference(emit: false)
        old.selectionCallback(in: f.model)()
        XCTAssertNil(old.performKey(in: f.model, key: .left, direction: .leftToRight, focusedID: "b"))
        await nextVisit(f) { f.document.signal() }
        XCTAssertNil(f.model.makeOutlineKeyboardSnapshot())
        XCTAssertTrue(f.model.displayedOutlineRows.isEmpty)
        XCTAssertNotNil(f.model.error)
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testReceiptRejectedAfterFocusLossIsConsumedAndCannotLaterAcquireFocus() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertFalse(receipt.retains(focusedID: nil))
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: nil))
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"))
        XCTAssertTrue(f.model.state.collapsedHeadingIDs.contains("b"))
    }

    func testReceiptCannotStealFocusFromAnotherHeadingAndCannotBeReplayed() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertFalse(receipt.retains(focusedID: "a"))
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "a"))
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testWrongPresentationDeliveryConsumesOnlyItsOwnReceipt() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: UUID(),
            currentPresentation: f.token, focusedID: "b"))
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"))
        let nextBefore = f.token
        let next = try disclosure(f.action("b").performKey(in: f.model, key: .right,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertEqual(next.consume(in: f.model, previousPresentation: nextBefore,
            currentPresentation: f.token, focusedID: "b"), "b")
    }

    func testReceiptRejectsNativeChangesBetweenDisclosureAndTheActualPresentationCallback() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        f.document.replace([
            ("a", "Changed after key", .header), ("b", "הלכה Café", .header2),
            ("c", "needle", .header4), ("d", "Sibling", .header2), ("other", "Other needle", .header)
        ], emit: false)
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testReceiptRejectsAQueryOrFocusedBranchReplacement() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        let afterDisclosure = f.token
        f.model.updateDisplayedOutlineQuery("needle", presentedBy: f.token)
        XCTAssertNotEqual(f.token, afterDisclosure)
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"))
        XCTAssertEqual(f.model.displayedOutlineQuery, "needle")
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testReceiptRejectsModelReplacementEvenWhenItsPresentationArgumentsAreRetained() throws {
        let first = SidebarOutlineKeyboardFixture()
        let second = SidebarOutlineKeyboardFixture()
        defer { first.finish(); second.finish() }
        let before = first.token
        let receipt = try disclosure(first.action("b").performKey(in: first.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        XCTAssertNil(receipt.consume(in: second.model, previousPresentation: before,
            currentPresentation: first.token, focusedID: "b"))
        XCTAssertNil(receipt.consume(in: first.model, previousPresentation: before,
            currentPresentation: first.token, focusedID: "b"))
        XCTAssertTrue(second.model.state.collapsedHeadingIDs.isEmpty)
    }

    func testReceiptRejectsCloseReopenWithoutRelyingOnSwiftUIObservingTheIntermediateFrame() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let receipt = try disclosure(f.action("b").performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        let after = f.token
        f.model.state.isPresented = false
        f.model.state.isPresented = true
        XCTAssertEqual(f.token, after)
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: after, focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualRawUTF8RowAndFocusIdentityCannotBeSubstitutedByCanonicalAliases() throws {
        let exact = "e\u{0301}"
        let alias = "\u{00E9}"
        let f = SidebarOutlineKeyboardFixture(headings: [
            (exact, "Root", .header), ("child", "Child", .header3)
        ])
        defer { f.finish() }
        let exactAction = try f.action(exact)
        XCTAssertNil(exactAction.performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: alias))
        let snapshot = try XCTUnwrap(f.model.makeOutlineKeyboardSnapshot())
        let aliasAction = PinkhaOutlineKeyboardRenderedAction(sidebar: f.model, snapshot: snapshot, rowID: alias)
        aliasAction.selectionCallback(in: f.model)()
        XCTAssertNil(aliasAction.performKey(in: f.model, key: .right,
            direction: .leftToRight, focusedID: alias))
        let before = f.token
        let receipt = try disclosure(exactAction.performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: exact))
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: alias))
        XCTAssertTrue(f.authority.jumps.isEmpty)
    }

    func testActualRawNativeIdentityReplacementBeforeUIUpdateRejectsTheCapturedButton() throws {
        let exact = "e\u{0301}"
        let alias = "\u{00E9}"
        let f = SidebarOutlineKeyboardFixture(headings: [
            (exact, "Root", .header), ("child", "Child", .header3)
        ])
        defer { f.finish() }
        let old = try f.action(exact)
        f.document.replace([(alias, "Root", .header), ("child", "Child", .header3)], emit: false)
        old.selectionCallback(in: f.model)()
        XCTAssertNil(old.performKey(in: f.model, key: .right, direction: .leftToRight, focusedID: exact))
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertEqual(Data(try XCTUnwrap(f.model.displayedOutlineRows.first).id.utf8), Data(exact.utf8))
    }

    func testActualViewRetirementInvalidatesTheSavedFactoryAndOneUseReceipt() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        let before = f.token
        let action = try f.action("b")
        let receipt = try disclosure(action.performKey(in: f.model, key: .left,
            direction: .leftToRight, focusedID: "b"))
        f.model.retireOutlinePresentation()
        action.selectionCallback(in: f.model)()
        XCTAssertNil(receipt.consume(in: f.model, previousPresentation: before,
            currentPresentation: f.token, focusedID: "b"))
        XCTAssertTrue(f.authority.jumps.isEmpty)
        XCTAssertNotNil(f.model.makeOutlineKeyboardSnapshot())
    }

    func testOriginalRotorAndVerticalTargetsKeepExactlyThePresentedRowsAndLabels() throws {
        let f = SidebarOutlineKeyboardFixture()
        defer { f.finish() }
        f.model.focusOutline(on: "b", presentedBy: f.token)
        let items = f.model.displayedOutlineRows.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.heading.title) }
        let snapshot = try XCTUnwrap(f.model.makeOutlineKeyboardSnapshot())
        XCTAssertEqual(items.map(\.id), ["b", "c"])
        XCTAssertEqual(items.map(\.label), ["הלכה Café", "needle"])
        XCTAssertEqual(snapshot.navigation.visibleRows.map(\.id), items.map(\.id))
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "b", direction: .next,
            orderedIDs: items.map(\.id)), "c")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "c", direction: .next,
            orderedIDs: items.map(\.id)))
        XCTAssertFalse(snapshot.navigation.contains("a"))
        XCTAssertEqual(snapshot.navigation.fullRows.map(\.id), ["a", "b", "c", "d", "other"])
    }

    func testMissingOriginalAccountOrWindowScopeCannotCreateAnAdmissibleAction() throws {
        for (account, window) in [("", "window"), ("account", "")] {
            let f = SidebarOutlineKeyboardFixture(account: account, window: window)
            defer { f.finish() }
            XCTAssertNil(f.model.makeOutlineKeyboardSnapshot())
            let action = PinkhaOutlineKeyboardRenderedAction(sidebar: f.model, snapshot: nil, rowID: "b")
            action.selectionCallback(in: f.model)()
            XCTAssertNil(action.performKey(in: f.model, key: .left,
                direction: .leftToRight, focusedID: "b"))
            XCTAssertTrue(f.authority.jumps.isEmpty)
            XCTAssertTrue(f.model.state.collapsedHeadingIDs.isEmpty)
        }
    }

    func testRetainedButtonDoesNotKeepItsOriginalSidebarAlive() throws {
        let document = SidebarOutlineKeyboardDocument()
        let authority = SidebarOutlineKeyboardFixture.Authority()
        let suite = "PinkhaOutlineKeyboardWeak-\(UUID().uuidString)"
        let preferences = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { preferences.removePersistentDomain(forName: suite) }
        var model: PinkhaAuthoringSidebarModel? = PinkhaAuthoringSidebarModel(document: document,
            accountID: "account", windowID: "window", preferences: preferences,
            isCurrent: { authority.isCurrent }, jump: { authority.jumps.append($0) })
        model?.state.isPresented = true
        weak var weakModel = model
        let button: () -> Void
        do {
            let original = try XCTUnwrap(model)
            let action = PinkhaOutlineKeyboardRenderedAction(sidebar: original,
                snapshot: original.makeOutlineKeyboardSnapshot(), rowID: "b")
            button = action.selectionCallback(in: original)
        }
        model = nil
        XCTAssertNil(weakModel)
        button()
        XCTAssertTrue(authority.jumps.isEmpty)
    }

    private func focus(_ result: PinkhaOutlineKeyboardRenderedAction.Result?,
                       file: StaticString = #filePath, line: UInt = #line) throws -> String {
        let result = try XCTUnwrap(result, file: file, line: line)
        guard case .focus(let id) = result else {
            XCTFail("Expected original local focus result", file: file, line: line)
            throw FixtureFailure.unexpectedResult
        }
        return id
    }

    private func disclosure(_ result: PinkhaOutlineKeyboardRenderedAction.Result?,
                            file: StaticString = #filePath, line: UInt = #line) throws
        -> PinkhaOutlineKeyboardFocusReceipt {
        let result = try XCTUnwrap(result, file: file, line: line)
        guard case .disclosure(let receipt) = result else {
            XCTFail("Expected actual original disclosure receipt", file: file, line: line)
            throw FixtureFailure.unexpectedResult
        }
        return receipt
    }

    private func nextVisit(_ f: SidebarOutlineKeyboardFixture, action: () -> Void) async {
        let previous = f.model.outlineKeyboardVisit
        let applied = expectation(description: "Original coalesced stream retires the rendered keyboard visit")
        let subscription = f.model.$outlineKeyboardVisit.filter { $0 != previous }
            .prefix(1).sink { _ in applied.fulfill() }
        action()
        await fulfillment(of: [applied], timeout: 2)
        withExtendedLifetime(subscription) {}
    }

    private enum FixtureFailure: Error { case unexpectedResult }
}

@MainActor
private final class SidebarOutlineKeyboardFixture {
    final class Authority {
        var isCurrent = true
        var deniedIDs: Set<String> = []
        var jumps: [String] = []
        var nativeDisclosures: [(String, Bool)] = []
    }

    let document: SidebarOutlineKeyboardDocument
    let authority: Authority
    let suite: String
    let preferences: UserDefaults
    let model: PinkhaAuthoringSidebarModel
    var token: UUID { model.outlineFocus.presentationID }

    init(headings: [(String, String, BlockText.Style)]? = nil,
         account: String = "account", window: String = "window") {
        let document = SidebarOutlineKeyboardDocument(headings: headings)
        let authority = Authority()
        let suite = "PinkhaOutlineKeyboardTests-\(UUID().uuidString)"
        let preferences = UserDefaults(suiteName: suite)!
        self.document = document
        self.authority = authority
        self.suite = suite
        self.preferences = preferences
        model = PinkhaAuthoringSidebarModel(document: document, accountID: account, windowID: window,
            preferences: preferences, isCurrent: { authority.isCurrent },
            canNavigate: { !authority.deniedIDs.contains($0) },
            changeChapter: { authority.nativeDisclosures.append(($0, $1)) },
            jump: { authority.jumps.append($0) })
        model.state.isPresented = true
    }

    func action(_ id: String) throws -> PinkhaOutlineKeyboardRenderedAction {
        PinkhaOutlineKeyboardRenderedAction(sidebar: model,
            snapshot: try XCTUnwrap(model.makeOutlineKeyboardSnapshot()), rowID: id)
    }

    func finish() {
        model.invalidate()
        preferences.removePersistentDomain(forName: suite)
    }
}

private final class SidebarOutlineKeyboardDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var opened = true
    private let information = InfoContainer()
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    let detailsStorage = ObjectDetailsStorage()
    let objectId = "outline-keyboard-document"
    let spaceId = "outline-keyboard-space"
    var infoContainer: any InfoContainerProtocol { information }
    var children: [BlockInformation] { information.children(of: objectId) }
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { false }
    var isEmpty: Bool { children.isEmpty }
    var isOpened: Bool { lock.withLock { opened } }
    var mode: DocumentMode { .handling }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var permissions: ObjectPermissions { .init() }
    var syncStatus: SpaceSyncStatus? { nil }
    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> { updates.eraseToAnyPublisher() }

    init(headings: [(String, String, BlockText.Style)]? = nil) {
        replace(headings ?? [
            ("a", "פרק א", .header), ("b", "הלכה Café", .header2),
            ("c", "needle", .header4), ("d", "Sibling", .header2),
            ("other", "Other needle", .header)
        ], emit: false)
    }

    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        updates.merge(with: Just(isOpened ? update : []))
            .map { incoming in incoming.contains(.general) ? update : update.filter { incoming.contains($0) } }
            .filter { !$0.isEmpty }
            .eraseToAnyPublisher()
    }

    func replace(_ headings: [(String, String, BlockText.Style)], emit: Bool = true) {
        for (id, title, style) in headings {
            information.add(block(id, .text(.plain(title, contentType: style)), parent: objectId))
        }
        information.add(block(objectId, .text(.empty(contentType: .title)), children: headings.map { $0.0 }))
        if emit { signal() }
    }

    func breakOriginalChildReference(emit: Bool = true) {
        information.setChildren(ids: ["missing-original-child"], parentId: objectId)
        if emit { signal() }
    }

    func setOpened(_ value: Bool) { lock.withLock { opened = value } }
    func signal() { updates.send([.children]) }

    @MainActor func open() async throws { setOpened(true) }
    @MainActor func update() async throws { signal() }
    @MainActor func close() async throws { setOpened(false); signal() }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [],
                       parent: String? = nil) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: children, configurationData: .init(parentId: parent, backgroundColor: nil), fields: [:])
    }
}
