import XCTest
import Foundation
import Combine
import Services
import AnytypeCore
@testable import Anytype

@MainActor
final class ObjectPropertySelectionReviewTests: XCTestCase {
    func testReviewWaitsForTheActualFullSelectionPublisher() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(deferInitialSnapshot: true)) { h in
            h.appear()
            h.startReader()
            await objectRelationWait { h.selected.subscriptions.active == 1 }
            h.model.setReviewMode(.selected)
            XCTAssertFalse(h.model.searchKey.mayRead)
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.search.calls.isEmpty)
            XCTAssertFalse(h.model.hasSelectionSnapshot)
            XCTAssertFalse(h.model.selectionReviewSnapshot.representsCurrentSelection)
            h.selected.emit(["b", "a"])
            await objectRelationWait { h.model.hasSelectionSnapshot }
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertEqual(h.search.calls.count, 1)
            XCTAssertEqual(h.search.calls.first?.ids, ["b", "a"])
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["b", "a"])
        }
    }

    func testReviewResolvesCompleteMembershipBeforeApplyingTheQuery() async throws {
        let a = objectRelationOption("a", title: "Alpha")
        let b = objectRelationOption("b", title: "Beta")
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["b", "a"], rows: [a, b])) { h in
            await h.ready()
            h.search.calls.removeAll()
            h.model.searchText = "Alpha"
            await enterObjectSelectionReview(h)
            XCTAssertEqual(h.search.calls.count, 1)
            XCTAssertTrue(h.search.calls[0].selected)
            XCTAssertEqual(h.search.calls[0].text, "")
            XCTAssertEqual(h.search.calls[0].ids, ["b", "a"])
            let snapshot = h.model.selectionReviewSnapshot
            XCTAssertEqual(snapshot.rows.map(\.id), ["b", "a"])
            XCTAssertEqual(snapshot.visibleRows.map(\.id), ["a"])
            XCTAssertEqual(h.selected.ids, ["b", "a"])
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testPartialResolutionCannotTruncateMoreThanOneHundredSelectedLinks() async throws {
        let ids = (0..<123).map { "selected-\($0)" }
        let available = objectRelationOption(ids[120], title: "Available")
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ids, rows: [available])) { h in
            await h.ready()
            h.search.calls.removeAll()
            await enterObjectSelectionReview(h)
            let snapshot = h.model.selectionReviewSnapshot
            XCTAssertEqual(h.search.calls.map(\.ids), [ids])
            XCTAssertEqual(snapshot.rows.map(\.id), ids)
            XCTAssertEqual(snapshot.rows.count, 123)
            XCTAssertEqual(snapshot.rows.filter { $0.option == nil }.count, 122)
            XCTAssertEqual(snapshot.rows[120].option, available)
            XCTAssertTrue(snapshot.representsCurrentSelection)
        }
    }

    func testResolvedDetailsCannotReorderTheOriginalSelection() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["b", "a"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["b", "a"])
            XCTAssertEqual(h.model.options.map(\.id), ["b", "a"])
            XCTAssertEqual(h.selected.ids, ["b", "a"])
        }
    }

    func testUnresolvedSelectedTargetHasNoInventedOpenRoute() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["missing", "a"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let snapshot = h.model.selectionReviewSnapshot
            let row = try XCTUnwrap(snapshot.visibleRows.first { $0.id == "missing" })
            let actions = h.model.selectionReviewActions(for: row, snapshot: snapshot)
            XCTAssertNil(row.option)
            XCTAssertFalse(actions.canOpen)
            XCTAssertTrue(actions.canUnlink)
            actions.open()
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertEqual(snapshot.rows.map(\.id), ["missing", "a"])
        }
    }

    func testEmptySelectionDoesNotIssueAnUnboundedSearch() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: [])) { h in
            await h.ready()
            h.search.calls.removeAll()
            await enterObjectSelectionReview(h)
            XCTAssertTrue(h.search.calls.isEmpty)
            XCTAssertTrue(h.model.selectionReviewSnapshot.representsCurrentSelection)
            XCTAssertTrue(h.model.selectionReviewSnapshot.rows.isEmpty)
            XCTAssertNotNil(h.model.selectionReviewEmptyMessage)
            XCTAssertFalse(h.model.canClear)
        }
    }

    func testQueryChangesOnlyThePresentationOfTheCompleteResolvedSelection() async throws {
        let a = objectRelationOption("a", title: "Alpha")
        let b = objectRelationOption("b", title: "Beta")
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "missing", "b"], rows: [a, b])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let callCount = h.search.calls.count
            h.model.searchText = "Beta"
            await h.model.searchTextChanged(h.model.searchKey)
            let snapshot = h.model.selectionReviewSnapshot
            XCTAssertEqual(h.search.calls.count, callCount)
            XCTAssertEqual(snapshot.rows.map(\.id), ["a", "missing", "b"])
            XCTAssertEqual(snapshot.visibleRows.map(\.id), ["missing", "b"])
            XCTAssertEqual(h.selected.ids, ["a", "missing", "b"])
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testUnknownTargetsRemainVisibleWhenTheirDetailsCannotMatchAQuery() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["missing", "a"])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            h.model.searchText = "no matching known title"
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertEqual(h.model.selectionReviewSnapshot.visibleRows.map(\.id), ["missing"])
            XCTAssertEqual(h.model.selectionReviewSnapshot.membership, [Array("missing".utf8), Array("a".utf8)])
            XCTAssertNil(h.model.selectionReviewEmptyMessage)
            XCTAssertTrue(h.model.selectionReviewSnapshot.representsCurrentSelection)
        }
    }

    func testRetainedOpenCallbackRejectsAChangedQueryBeforeAnyNewRead() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            h.model.searchText = "new query"
            actions.open()
            actions.unlink()
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(h.model.workflow.isWorking)
        }
    }

    func testRawUTF8QueryChangeRetiresTheRenderedReviewCallback() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            h.model.searchText = "\u{00E9}"
            await h.model.searchTextChanged(h.model.searchKey)
            let previous = h.model.selectionReviewSnapshot
            h.model.searchText = "e\u{0301}"
            XCTAssertNotEqual(previous.search, h.model.searchKey)
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayInspect)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows, previous.rows)
        }
    }

    func testSelectionChangeInvalidatesAnAwaitedWholeSelectionResolution() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            h.model.setReviewMode(.selected)
            h.search.manual = true
            h.search.calls.removeAll()
            let old = Task { await h.model.searchTextChanged(h.model.searchKey) }
            await objectRelationWait { h.search.pendingIndices == [0] }
            h.selected.emit(["b"])
            await objectRelationWait { h.model.selectedOptionsIds == ["b"] }
            h.search.complete(0, with: .success([h.a]))
            await old.value
            XCTAssertFalse(h.model.selectionReviewSnapshot.representsCurrentSelection)
            XCTAssertTrue(h.model.selectionReviewSnapshot.rows.isEmpty)
            XCTAssertEqual(h.search.calls.count, 1)
            XCTAssertEqual(h.search.active, 0)
        }
    }

    func testLateWholeSelectionResultCannotReplaceTheNewAcceptedMembership() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            h.model.setReviewMode(.selected)
            h.search.manual = true
            h.search.calls.removeAll()
            let old = Task { await h.model.searchTextChanged(h.model.searchKey) }
            await objectRelationWait { h.search.pendingIndices == [0] }
            h.selected.emit(["b"])
            await objectRelationWait { h.model.selectedOptionsIds == ["b"] }
            let current = Task { await h.model.searchTextChanged(h.model.searchKey) }
            await objectRelationWait { h.search.pendingIndices.contains(1) }
            h.search.complete(1, with: .success([h.b]))
            await current.value
            h.search.complete(0, with: .success([h.a]))
            await old.value
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["b"])
            XCTAssertEqual(h.model.options, [h.b])
            XCTAssertTrue(h.model.selectionReviewSnapshot.representsCurrentSelection)
            XCTAssertNil(h.model.searchError)
            XCTAssertEqual(h.search.active, 0)
        }
    }

    func testResolutionFailureRetainsRowsButRejectsTheirActionsUntilReadRetry() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            let before = h.model.selectionReviewSnapshot.rows
            h.search.nextError = ObjectRelationTestFailure.failed
            h.model.retrySearch()
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertNotNil(h.model.searchError)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows, before)
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayInspect)
            actions.open()
            actions.unlink()
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
            h.model.retrySearch()
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertNil(h.model.searchError)
            XCTAssertTrue(h.model.selectionReviewSnapshot.representsCurrentSelection)
        }
    }

    func testForeignResolvedIdentifierIsNotAcceptedAsASelectedLink() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            h.model.setReviewMode(.selected)
            h.search.manual = true
            h.search.calls.removeAll()
            let load = Task { await h.model.searchTextChanged(h.model.searchKey) }
            await objectRelationWait { h.search.pendingIndices == [0] }
            h.search.complete(0, with: .success([objectRelationOption("foreign")]))
            await load.value
            XCTAssertNotNil(h.model.searchError)
            XCTAssertFalse(h.model.selectionReviewSnapshot.representsCurrentSelection)
            XCTAssertTrue(h.model.selectionReviewSnapshot.rows.isEmpty)
            XCTAssertEqual(h.selected.ids, ["a"])
        }
    }

    func testDuplicateResolutionFailsWithoutSilentlyDeduplicatingMembership() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            h.model.setReviewMode(.selected)
            h.search.manual = true
            h.search.calls.removeAll()
            let load = Task { await h.model.searchTextChanged(h.model.searchKey) }
            await objectRelationWait { h.search.pendingIndices == [0] }
            h.search.complete(0, with: .success([h.a, h.a]))
            await load.value
            XCTAssertNotNil(h.model.searchError)
            XCTAssertTrue(h.model.selectionReviewSnapshot.rows.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testAmbiguousPublisherIDsFailBeforeResolutionOrUnlink() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: ["a", "a"])) { h in
            h.appear()
            h.startReader()
            await objectRelationWait { h.model.hasSelectionSnapshot }
            h.model.setReviewMode(.selected)
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.search.calls.isEmpty)
            XCTAssertNotNil(h.model.searchError)
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayUnlink)
            XCTAssertEqual(h.selected.ids, ["a", "a"])
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testEmptyPublisherIdentifierIsNotTurnedIntoAnUnboundedQuery() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(initialIDs: [""])) { h in
            h.appear()
            h.startReader()
            await objectRelationWait { h.model.hasSelectionSnapshot }
            h.model.setReviewMode(.selected)
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertTrue(h.search.calls.isEmpty)
            XCTAssertNotNil(h.model.searchError)
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayUnlink)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testReturningToAllResultsPreservesTheOriginalQueryAndTwoSearchCalls() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            h.model.searchText = "מקור"
            await h.model.searchTextChanged(h.model.searchKey)
            h.search.calls.removeAll()
            h.model.selectionReviewModeAction(.all)()
            XCTAssertEqual(h.model.searchText, "מקור")
            XCTAssertFalse(h.model.canChangeOptions)
            await h.model.searchTextChanged(h.model.searchKey)
            XCTAssertEqual(h.search.calls.map(\.selected), [true, false])
            XCTAssertEqual(h.search.calls.map(\.text), ["מקור", "מקור"])
            XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
            XCTAssertTrue(h.model.canChangeOptions)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testRetainedModeButtonCannotChangeAReplacementPresentation() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            let old = h.model.selectionReviewModeAction(.selected)
            h.model.presentationDidDisappear()
            await objectRelationWait { h.readerReturned == h.readers.count }
            await h.ready()
            old()
            XCTAssertEqual(h.model.reviewMode, .all)
            XCTAssertTrue(h.selected.calls.isEmpty)
            h.model.selectionReviewModeAction(.selected)()
            XCTAssertEqual(h.model.reviewMode, .selected)
        }
    }

    func testAcceptedRefreshWithSameIDsRejectsTheOldRenderedRowContent() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness()) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let old = try objectSelectionReviewActions(h, id: "a")
            h.search.catalog = [objectRelationOption("a", title: "Changed")]
            h.model.retrySearch()
            await h.model.searchTextChanged(h.model.searchKey)
            old.open()
            old.unlink()
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.first?.option?.title, "Changed")
            let fresh = try objectSelectionReviewActions(h, id: "a")
            XCTAssertTrue(fresh.canOpen)
        }
    }

    func testOpeningUsesTheOriginalMediaRouteRatherThanInventingAnObjectRoute() async throws {
        let normal = ScreenData.editor(.type(EditorTypeObject(objectId: "normal", spaceId: "space")))
        let object = ScreenData.editor(.type(EditorTypeObject(objectId: "as-object", spaceId: "space")))
        let option = objectRelationOption("a", normal: normal, object: object)
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(rows: [option])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            actions.open()
            actions.open()
            XCTAssertEqual(h.output.opened, [normal])
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertTrue(h.actions.archiveCalls.isEmpty)
        }
    }

    func testAResolvedRouteFromAnotherSpaceCannotBeOpened() async throws {
        let screen = ScreenData.editor(.type(EditorTypeObject(objectId: "a", spaceId: "other-space")))
        let option = objectRelationOption("a", normal: screen)
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(rows: [option])) { h in
            await h.ready()
            await enterObjectSelectionReview(h)
            let actions = try objectSelectionReviewActions(h, id: "a")
            XCTAssertFalse(actions.canOpen)
            actions.open()
            XCTAssertTrue(h.output.opened.isEmpty)
            XCTAssertEqual(h.model.selectionReviewSnapshot.rows.map(\.id), ["a"])
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testReadonlyPreloadedInspectionKeepsItsOriginalRouteAndNoReviewWrites() async throws {
        try await withObjectSelectionReviewHarness(ObjectRelationHarness(editable: false, preloaded: [objectRelationOption("a")])) { h in
            await h.ready()
            h.model.setReviewMode(.selected)
            h.model.selectionReviewModeAction(.selected)()
            XCTAssertFalse(h.model.supportsSelectionReview)
            XCTAssertEqual(h.model.reviewMode, .all)
            XCTAssertFalse(h.model.selectionReviewSnapshot.mayUnlink)
            h.model.onOpen(h.a)
            XCTAssertEqual(h.output.opened, [h.a.screenData])
            XCTAssertTrue(h.search.calls.isEmpty)
            XCTAssertTrue(h.selected.calls.isEmpty)
        }
    }

    func testActualOpenFactoryConsumesBeforeAReentrantOriginalOutputCallback() async throws {
        let h = ObjectRelationHarness()
        let output = ObjectSelectionReviewReentrantOutput()
        let data = ObjectPropertyListData(
            configuration: h.configuration, interactor: h.search,
            relationSelectedOptionsModel: PropertySelectedOptionsModel(config: h.configuration, selectedOptionsIds: ["a"])
        )
        let model = ObjectPropertyListViewModel(
            data: data, output: output, selectedOptionsModel: h.selected, objectActionsService: h.actions
        )
        model.presentationDidAppear()
        let reader = Task { await model.startSelectedOptionsSubscription(model.readerKey) }
        await objectRelationWait { model.hasSelectionSnapshot }
        model.setReviewMode(.selected)
        await model.searchTextChanged(model.searchKey)
        let snapshot = model.selectionReviewSnapshot
        do {
            let row = try XCTUnwrap(snapshot.visibleRows.first)
            let actions = model.selectionReviewActions(for: row, snapshot: snapshot)
            output.reenter = { actions.open() }
            actions.open()
            XCTAssertEqual(output.opened, [h.a.screenData])
            XCTAssertTrue(h.selected.calls.isEmpty)
            XCTAssertFalse(model.workflow.isWorking)
        } catch {
            model.presentationDidDisappear()
            await reader.value
            await h.stopAndAssert()
            throw error
        }
        output.reenter = nil
        model.presentationDidDisappear()
        await reader.value
        XCTAssertEqual(h.selected.subscriptions.active, 0)
        await h.stopAndAssert()
    }
}

@MainActor
func withObjectSelectionReviewHarness(
    _ harness: ObjectRelationHarness,
    _ body: @MainActor (ObjectRelationHarness) async throws -> Void
) async rethrows {
    do {
        try await body(harness)
        await harness.stopAndAssert()
    } catch {
        await harness.stopAndAssert()
        throw error
    }
}

@MainActor
func enterObjectSelectionReview(_ harness: ObjectRelationHarness) async {
    harness.model.selectionReviewModeAction(.selected)()
    await harness.model.searchTextChanged(harness.model.searchKey)
}

@MainActor
func objectSelectionReviewActions(
    _ harness: ObjectRelationHarness,
    id: String
) throws -> ObjectPropertyListViewModel.SelectionReviewActions {
    let snapshot = harness.model.selectionReviewSnapshot
    let row = try XCTUnwrap(snapshot.visibleRows.first { $0.id.utf8.elementsEqual(id.utf8) })
    return harness.model.selectionReviewActions(for: row, snapshot: snapshot)
}

@MainActor
final class ObjectSelectionReviewReentrantOutput: ObjectPropertyListModuleOutput {
    private(set) var opened: [ScreenData?] = []
    var reenter: (() -> Void)?
    func onClose() {}
    func onObjectOpen(screenData: ScreenData?) {
        opened.append(screenData)
        reenter?()
    }
    func onDeleteTap(completion: @escaping (Bool) -> Void) {
        XCTFail("The selected-link review must not create an archive confirmation")
    }
}
