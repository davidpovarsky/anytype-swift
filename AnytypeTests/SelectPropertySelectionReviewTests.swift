import Foundation
import XCTest
import Services
import SwiftUI
@testable import Anytype

/// Actual original Select VM/workflow and actual rendered-action adapter, with
/// controlled original protocol returns. Mounted UI/native acceptance is NOT_RUN.
@MainActor
final class SelectPropertySelectionReviewTests: XCTestCase {
    func testCompleteSelectedMembershipAndOrderDoNotComeFromCatalogSearch() async throws {
        try await withSelectionReviewFixture(ids: ["b", "missing", "a"]) { f in
            try await f.load(catalog: [statusTagOption("catalog-only")])
            try await f.showSelected(labels: [
                statusTagOption("a", text: "Alpha"),
                statusTagOption("b", text: "Beta"),
                statusTagOption("unrequested")
            ])
            let snapshot = f.model.selectionReviewSnapshot
            XCTAssertEqual(snapshot.selectedIDs, ["b", "missing", "a"])
            XCTAssertEqual(snapshot.rows.map(\.optionID), ["b", "missing", "a"])
            XCTAssertEqual(snapshot.rows.map(\.option?.text), ["Beta", nil, "Alpha"])
            let call = try await f.search.lookupCall(0)
            XCTAssertEqual(call.ids, ["b", "missing", "a"])
            XCTAssertEqual(call.spaceID, f.configuration.spaceId)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }


    func testLargeSelectionPassesEveryOriginalIDAndKeepsPartialLookupRows() async throws {
        let ids = (0..<128).map { "selected-\($0)" }
        try await withSelectionReviewFixture(ids: ids) { f in
            try await f.load(catalog: [])
            try await f.showSelected(labels: ids.prefix(3).map { statusTagOption($0) })
            let call = try await f.search.lookupCall(0)
            let snapshot = f.model.selectionReviewSnapshot
            XCTAssertEqual(call.ids, ids)
            XCTAssertEqual(snapshot.selectedIDs, ids)
            XCTAssertEqual(snapshot.rows.map(\.optionID), ids)
            XCTAssertEqual(snapshot.rows.filter { $0.option != nil }.count, 3)
            XCTAssertEqual(snapshot.rows.filter { $0.option == nil }.count, 125)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testQueryFiltersOnlyReviewRowsAndKeepsFullSelectionWitness() async throws {
        try await withSelectionReviewFixture(ids: ["a", "b", "missing"]) { f in
            try await f.load()
            try await f.showSelected(labels: [
                statusTagOption("a", text: "Alpha"), statusTagOption("b", text: "Beta")
            ])
            let originalRequest = f.model.selectionReviewRequest
            try await f.setQuery("Beta")
            let snapshot = f.model.selectionReviewSnapshot
            XCTAssertEqual(snapshot.rows.map(\.optionID), ["b"])
            XCTAssertEqual(snapshot.selectedIDs, ["a", "b", "missing"])
            XCTAssertEqual(f.model.selectionReviewRequest, originalRequest)
            XCTAssertEqual(f.model.searchText, "Beta")
            let count = await f.search.lookupCount
            XCTAssertEqual(count, 1)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testUnavailableSelectedIDRemainsSearchableWithoutInventedLabel() async throws {
        try await withSelectionReviewFixture(ids: ["opaque-ז", "a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            try await f.setQuery("opaque-ז")
            let row = try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first)
            XCTAssertEqual(row.optionID, "opaque-ז")
            XCTAssertNil(row.option)
            XCTAssertEqual(f.model.selectedOptionsIds, ["opaque-ז", "a"])
            XCTAssertFalse(f.model.selectedLabelsFailed)
        }
    }

    func testEmptySelectionNeverCallsUnconstrainedOriginalIDSearch() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            try await f.showSelected(labels: [])
            let count = await f.search.lookupCount
            XCTAssertEqual(count, 0)
            XCTAssertTrue(f.model.selectionReviewSnapshot.rows.isEmpty)
            XCTAssertFalse(f.model.isLoadingSelectedLabels)
            XCTAssertFalse(f.model.selectedLabelsFailed)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testReadOnlyReviewLoadsAllOriginalSelectedIDsWithoutWriteAdmission() async throws {
        try await withSelectionReviewFixture(editable: false, ids: ["b", "missing"]) { f in
            try await f.load(catalog: [statusTagOption("b")])
            try await f.showSelected(labels: [statusTagOption("b")])
            let snapshot = f.model.selectionReviewSnapshot
            let actions = f.model.selectionReviewActions(for: snapshot)
            XCTAssertEqual(snapshot.rows.map(\.optionID), ["b", "missing"])
            for row in snapshot.rows {
                XCTAssertFalse(f.model.canRemoveSelectedOption(row, from: snapshot))
                XCTAssertFalse(actions.remove(row))
            }
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.output.deleteCount, 0)
        }
    }

    func testSingleStatusRemovalUsesNonDeletingOriginalMethodAndDoesNotClose() async throws {
        try await withSelectionReviewFixture(mode: .single, style: .status, ids: ["a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("a")])
            let snapshot = f.model.selectionReviewSnapshot
            let row = try XCTUnwrap(snapshot.rows.first)
            XCTAssertTrue(f.model.selectionReviewActions(for: snapshot).remove(row))
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .removeSelected("a"))
            XCTAssertEqual(f.output.closeCount, 0)
            XCTAssertEqual(f.output.deleteCount, 0)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.ids, [])
            XCTAssertEqual(f.selected.calls, [.removeSelected("a")])
            XCTAssertEqual(f.output.closeCount, 0)
            XCTAssertFalse(f.workflow.parentClosing)
        }
    }

    func testMultiTagRemovalRetainsOtherValuesAndNeverDeletesCatalogOption() async throws {
        try await withSelectionReviewFixture(ids: ["b", "a", "missing"]) { f in
            try await f.load()
            try await f.showSelected(labels: [statusTagOption("b"), statusTagOption("a")])
            let snapshot = f.model.selectionReviewSnapshot
            let row = try XCTUnwrap(snapshot.rows.first { $0.optionID == "a" })
            XCTAssertTrue(f.model.selectionReviewActions(for: snapshot).remove(row))
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .removeSelected("a"))
            XCTAssertEqual(f.selected.ids, ["b", "missing"])
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.model.options.map(\.id).sorted(), ["a", "b"])
            XCTAssertEqual(f.output.deleteCount, 0)
            XCTAssertEqual(f.output.closeCount, 0)
        }
    }

    func testMissingLabelDoesNotPreventExplicitExactSelectedIDRemoval() async throws {
        try await withSelectionReviewFixture(ids: ["unavailable", "a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [])
            let snapshot = f.model.selectionReviewSnapshot
            let row = try XCTUnwrap(snapshot.rows.first)
            XCTAssertNil(row.option)
            XCTAssertTrue(f.model.selectionReviewActions(for: snapshot).remove(row))
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .removeSelected("unavailable"))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.ids, ["a"])
            XCTAssertEqual(f.output.deleteCount, 0)
        }
    }

    func testDuplicateAndEmptyOriginalIDsStayVisibleAndAmbiguousNamesStayUnknown() async throws {
        try await withSelectionReviewFixture(ids: ["a", "", "a"]) { f in
            try await f.load()
            try await f.showSelected(labels: [
                statusTagOption("a", text: "First"), statusTagOption("a", text: "Second")
            ])
            let snapshot = f.model.selectionReviewSnapshot
            XCTAssertEqual(snapshot.selectedIDs, ["a", "", "a"])
            XCTAssertEqual(snapshot.rows.map(\.id), [0, 1, 2])
            XCTAssertEqual(snapshot.rows.map(\.optionID), ["a", "", "a"])
            XCTAssertTrue(snapshot.rows.allSatisfy { $0.option == nil })
            let empty = try XCTUnwrap(snapshot.rows.first { $0.optionID.isEmpty })
            XCTAssertFalse(f.model.canRemoveSelectedOption(empty, from: snapshot))
            XCTAssertFalse(f.model.selectionReviewActions(for: snapshot).remove(empty))
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testReadFailureKeepsMembershipAndRealReadRetryDoesNotMutate() async throws {
        try await withSelectionReviewFixture(ids: ["a", "missing"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let first = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            try await f.search.fail(0)
            await first.value
            XCTAssertTrue(f.model.selectedLabelsFailed)
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.map(\.optionID), ["a", "missing"])
            XCTAssertTrue(f.model.selectionReviewSnapshot.rows.allSatisfy { $0.option == nil })
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
            XCTAssertTrue(f.actions().retryLabels())
            let second = f.startLabels()
            _ = try await f.search.waitForLookup(1)
            try await f.search.complete(1, options: [statusTagOption("a", text: "Recovered name")])
            await second.value
            XCTAssertFalse(f.model.selectedLabelsFailed)
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "Recovered name")
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testLateOldMembershipReadCannotReplaceCurrentLabels() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let old = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            try await f.publish(["b"])
            let current = f.startLabels()
            _ = try await f.search.waitForLookup(1)
            try await f.search.complete(1, options: [statusTagOption("b", text: "Current")])
            await current.value
            try await f.search.complete(0, options: [statusTagOption("a", text: "Old")])
            await old.value
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.map(\.optionID), ["b"])
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "Current")
            XCTAssertFalse(f.model.selectedLabelsFailed)
        }
    }

    func testMembershipABARequiresNewReadEvenWhenFullIDsReturnToSameValue() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let firstRequest = try XCTUnwrap(f.model.selectionReviewRequest)
            let old = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            try await f.publish(["b"])
            try await f.publish(["a"])
            XCTAssertNotEqual(f.model.selectionReviewRequest, firstRequest)
            let current = f.startLabels()
            _ = try await f.search.waitForLookup(1)
            try await f.search.complete(1, options: [statusTagOption("a", text: "New A")])
            await current.value
            try await f.search.fail(0)
            await old.value
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "New A")
            XCTAssertFalse(f.model.selectedLabelsFailed)
        }
    }

    func testSameRequestLaterReadOwnsPublicationAndOldCompletionCannotClearLoading() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let old = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            let current = f.startLabels()
            _ = try await f.search.waitForLookup(1)
            try await f.search.complete(0, options: [statusTagOption("a", text: "Old")])
            await old.value
            XCTAssertTrue(f.model.isLoadingSelectedLabels)
            XCTAssertNil(f.model.selectionReviewSnapshot.rows.first?.option)
            try await f.search.complete(1, options: [statusTagOption("a", text: "Current")])
            await current.value
            XCTAssertFalse(f.model.isLoadingSelectedLabels)
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "Current")
        }
    }


    func testAlreadyCancelledSameRequestCannotRetireAValidSelectedLabelRead() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let current = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            let cancelled = f.startLabels()
            cancelled.cancel()
            await cancelled.value
            let count = await f.search.lookupCount
            XCTAssertEqual(count, 1)
            XCTAssertTrue(f.model.isLoadingSelectedLabels)
            try await f.search.complete(0, options: [statusTagOption("a", text: "Current")])
            await current.value
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "Current")
            XCTAssertFalse(f.model.selectedLabelsFailed)
        }
    }

    func testCancelledReadDoesNotPublishOrReportAnUnconfirmedWrite() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let task = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            task.cancel()
            try await f.search.complete(0, options: [statusTagOption("a", text: "Cancelled")])
            await task.value
            XCTAssertNil(f.model.selectionReviewSnapshot.rows.first?.option)
            XCTAssertFalse(f.model.selectedLabelsFailed)
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
            XCTAssertFalse(f.model.isLoadingSelectedLabels)
        }
    }

    func testSelectedAllSelectedModeABARejectsEarlierReadAndActions() async throws {
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let oldSnapshot = f.model.selectionReviewSnapshot
            let oldActions = f.model.selectionReviewActions(for: oldSnapshot)
            let old = f.startLabels()
            _ = try await f.search.waitForLookup(0)
            XCTAssertTrue(f.actions().setSelectedOnly(false))
            XCTAssertTrue(f.actions().setSelectedOnly(true))
            let current = f.startLabels()
            _ = try await f.search.waitForLookup(1)
            try await f.search.complete(1, options: [statusTagOption("a", text: "Current")])
            await current.value
            try await f.search.fail(0)
            await old.value
            XCTAssertFalse(oldActions.remove(try XCTUnwrap(oldSnapshot.rows.first)))
            XCTAssertFalse(oldActions.setSelectedOnly(false))
            XCTAssertEqual(f.model.selectionReviewSnapshot.rows.first?.option?.text, "Current")
            XCTAssertFalse(f.model.selectedLabelsFailed)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testCatalogRenderedDeleteOffsetsCannotFollowReorderedCurrentRows() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load(catalog: [statusTagOption("a"), statusTagOption("b")])
            let captured = f.actions()
            await f.search.setCatalog([statusTagOption("b"), statusTagOption("a")])
            await f.model.searchTextChanged(request: f.model.searchRequest)
            XCTAssertEqual(f.model.options.map(\.id), ["b", "a"])
            XCTAssertFalse(captured.catalog(.deleteOffsets(IndexSet(integer: 0))))
            XCTAssertEqual(f.output.deleteCount, 0)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testCatalogSelectionAndDeleteStayOnTheirOriginalRoutes() async throws {
        try await withSelectionReviewFixture(ids: []) { f in
            try await f.load()
            let snapshot = f.model.selectionReviewSnapshot
            let option = try XCTUnwrap(snapshot.catalogOptions.first)
            XCTAssertTrue(f.model.selectionReviewActions(for: snapshot).catalog(.delete(option)))
            XCTAssertEqual(f.output.deleteCount, 1)
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertTrue(f.actions().catalog(.select(option)))
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .select(option.id))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.calls, [.select(option.id)])
        }
    }

    func testSelectedLabelsKeepOriginalUnicodeTextAndTagColor() async throws {
        let title = "טְקסט e\u{0301} 👩🏽‍💻"
        let option = statusTagOption("a", text: title, color: "red")
        try await withSelectionReviewFixture(ids: ["a"]) { f in
            try await f.load(catalog: [])
            try await f.showSelected(labels: [option])
            let actual = try XCTUnwrap(f.model.selectionReviewSnapshot.rows.first?.option)
            XCTAssertEqual(Array(actual.text.utf8), Array(title.utf8))
            XCTAssertEqual(actual, SelectPropertyOption(relation: option))
            XCTAssertEqual(f.model.selectedOptionsIds, ["a"])
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }
}

@MainActor
func withSelectionReviewFixture(
    editable: Bool = true,
    mode: PropertySelectionOptionsMode = .multi,
    style: SelectPropertyListStyle = .tag,
    ids: [String],
    _ body: @MainActor (SelectionReviewFixture) async throws -> Void
) async throws {
    let fixture = SelectionReviewFixture(editable: editable, mode: mode, style: style, ids: ids)
    do {
        try await body(fixture)
        try await fixture.close()
    } catch {
        do { try await fixture.close() }
        catch { XCTFail("Selection review cleanup failed: \(error)") }
        throw error
    }
}

@MainActor
final class SelectionReviewFixture {
    let configuration: PropertyModuleConfiguration
    let selected: StatusTagSelectedModel
    let search: SelectionReviewSearchService
    let output: StatusTagOutput
    let workflow: SelectPropertyWorkflow
    private let style: SelectPropertyListStyle
    private(set) var model: SelectPropertyListViewModel
    private var models: [SelectPropertyListViewModel]
    private var readers: [Task<Void, Never>] = []
    private var labelReads: [Task<Void, Never>] = []
    private var closed = false

    init(editable: Bool, mode: PropertySelectionOptionsMode, style: SelectPropertyListStyle, ids: [String]) {
        let configuration = statusTagConfiguration(editable: editable, mode: mode)
        let selected = StatusTagSelectedModel(config: configuration, ids: ids)
        let workflow = SelectPropertyWorkflow(configuration: configuration)
        let search = SelectionReviewSearchService()
        let output = StatusTagOutput()
        self.search = search
        self.output = output
        self.configuration = configuration
        self.selected = selected
        self.workflow = workflow
        self.style = style
        let model = SelectPropertyListViewModel(
            style: style, configuration: configuration,
            relationSelectedOptionsModel: selected, searchService: search,
            output: output, workflow: workflow
        )
        self.model = model
        self.models = [model]
    }

    func actions() -> SelectPropertyListViewModel.SelectionReviewActions {
        model.selectionReviewActions(for: model.selectionReviewSnapshot)
    }

    func load(catalog: [PropertyOption] = [statusTagOption("a"), statusTagOption("b")]) async throws {
        await search.setCatalog(catalog)
        if model.readerID == nil { appear() }
        try await waitForStatusTag("review selection publisher") { self.model.hasSelectedSnapshot }
        await model.searchTextChanged(request: model.searchRequest)
        XCTAssertTrue(model.hasCurrentSearch)
    }

    func appear() {
        model.onAppear()
        let model = model
        let id = model.readerID
        readers.append(Task { @MainActor in
            await model.startSelectedOptionsSubscription(readerID: id)
        })
    }

    func showSelected(labels: [PropertyOption]) async throws {
        XCTAssertTrue(actions().setSelectedOnly(true))
        let request = try XCTUnwrap(model.selectionReviewRequest)
        let index = await search.lookupCount
        let task = startLabels()
        if !request.optionIDs.isEmpty {
            _ = try await search.waitForLookup(index)
            try await search.complete(index, options: labels)
        }
        await task.value
    }

    @discardableResult
    func startLabels() -> Task<Void, Never> {
        let model = model
        let request = model.selectionReviewRequest
        let task = Task { @MainActor in await model.loadSelectedLabels(request: request) }
        labelReads.append(task)
        return task
    }

    func publish(_ ids: [String]) async throws {
        selected.publish(ids)
        try await waitForStatusTag("current selected membership") { self.model.selectedOptionsIds == ids }
    }

    func setQuery(_ text: String) async throws {
        model.searchText = text
        await model.searchTextChanged(request: model.searchRequest)
        XCTAssertTrue(model.hasCurrentSearch)
    }

    @discardableResult
    func replaceModel() async throws -> SelectPropertyListViewModel {
        let previous = model
        previous.onDisappear()
        let replacement = SelectPropertyListViewModel(
            style: style, configuration: configuration,
            relationSelectedOptionsModel: selected, searchService: search,
            output: output, workflow: workflow
        )
        model = replacement
        models.append(replacement)
        try await load()
        return previous
    }

    func waitForOperation(_ index: Int) async throws -> StatusTagSelectedModel.Call {
        try await waitForStatusTag("selected review original operation") { self.selected.calls.count > index }
        return selected.calls[index]
    }

    func waitForIdle() async throws {
        try await waitForStatusTag("selected review original return") { self.workflow.operation == nil }
    }

    func close() async throws {
        guard !closed else { return }
        closed = true
        for model in models { model.onDisappear() }
        for task in readers { task.cancel() }
        for task in labelReads { task.cancel() }
        selected.close()
        await search.close()
        for task in readers { await task.value }
        for task in labelReads { await task.value }
        try await waitForIdle()
        XCTAssertEqual(selected.pendingCount, 0)
        XCTAssertEqual(selected.activeReaders, 0)
        let pending = await search.pendingCount
        XCTAssertEqual(pending, 0)
    }
}

actor SelectionReviewSearchService: SearchServiceProtocol {
    struct Lookup: Equatable, Sendable {
        let ids: [String]
        let spaceID: String
    }
    private var catalog: [PropertyOption] = []
    private var catalogFails = false
    private var lookups: [Lookup] = []
    private var pending: [Int: CheckedContinuation<[PropertyOption], Error>] = [:]
    private var closed = false
    var lookupCount: Int { lookups.count }
    var pendingCount: Int { pending.count }

    func setCatalog(_ options: [PropertyOption]) { catalog = options; catalogFails = false }
    func setCatalogFailure(_ value: Bool) { catalogFails = value }

    func searchRelationOptions(text: String, relationKey: String, excludedObjectIds: [String], spaceId: String) async throws -> [PropertyOption] {
        guard !closed else { throw StatusTagFixtureError.closed }
        guard !catalogFails else { throw StatusTagFixtureError.nativeFailure }
        return catalog
    }

    func searchRelationOptions(optionIds: [String], spaceId: String) async throws -> [PropertyOption] {
        guard !closed else { throw StatusTagFixtureError.closed }
        let index = lookups.count
        lookups.append(Lookup(ids: optionIds, spaceID: spaceId))
        return try await withCheckedThrowingContinuation { pending[index] = $0 }
    }

    func lookupCall(_ index: Int) throws -> Lookup {
        guard lookups.indices.contains(index) else { throw StatusTagFixtureError.missingCall(index) }
        return lookups[index]
    }

    func waitForLookup(_ index: Int) async throws -> Lookup {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !lookups.indices.contains(index) {
            guard clock.now < deadline else { throw StatusTagFixtureError.timeout("selected ID lookup \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
        return lookups[index]
    }

    func complete(_ index: Int, options: [PropertyOption]) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw StatusTagFixtureError.missingCall(index) }
        continuation.resume(returning: options)
    }

    func fail(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw StatusTagFixtureError.missingCall(index) }
        continuation.resume(throwing: StatusTagFixtureError.nativeFailure)
    }

    func close() {
        closed = true
        let continuations = Array(pending.values)
        pending.removeAll()
        for continuation in continuations { continuation.resume(throwing: StatusTagFixtureError.closed) }
    }

    func search(text: String, spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchFiles(text: String, excludedFileIds: [String], spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchImages(spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func search(text: String, spaceId: String, limitObjectIds: [String]) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjects(spaceId: String, objectIds: [String]) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjectsByTypes(text: String, typeIds: [String], excludedObjectIds: [String], spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchTemplates(for type: String, spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjects(text: String, excludedObjectIds: [String], excludedLayouts: [DetailsLayout], spaceId: String, sortRelationKey: BundledPropertyKey?) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchRelations(text: String, excludedIds: [String], spaceId: String) async throws -> [PropertyDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchLibraryRelations(text: String, excludedIds: [String]) async throws -> [PropertyDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchArchiveObjectIds(spaceId: String) async throws -> [String] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjectsWithLayouts(text: String, layouts: [DetailsLayout], excludedIds: [String], spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchAll(text: String, spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
}
