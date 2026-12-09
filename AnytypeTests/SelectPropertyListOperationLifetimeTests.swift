import Foundation
import XCTest
@preconcurrency import Combine
import SwiftUI
import Services
import AnytypeCore
import SwiftProtobuf
@testable import Anytype

/// Genuine consumer/protocol fixtures. UI events are supplied explicitly; these
/// cases do not claim mounted sheets, native RPC or durable persistence acceptance.
@MainActor
final class SelectPropertyListOperationLifetimeTests: XCTestCase {
    func testSingleSelectionWaitsForOriginalReturnBeforeClose() async throws {
        try await withStatusTagFixture(mode: .single) { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("b"))
            XCTAssertEqual(f.output.closeCount, 0)
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .select("b"))
            XCTAssertEqual(f.output.closeCount, 0)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.output.closeCount, 1)
            XCTAssertEqual(f.selected.returnedCancelled[0], false)
        }
    }

    func testSuccessfulSingleCloseBlocksAnotherTapBeforeActualParentDisappearance() async throws {
        try await withStatusTagFixture(mode: .single) { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertTrue(f.workflow.parentClosing)
            XCTAssertTrue(f.workflow.parentVisible)
            XCTAssertFalse(f.model.optionSelected("b"))
            XCTAssertEqual(f.selected.calls, [.select("a")])
            XCTAssertEqual(f.output.closeCount, 1)
        }
    }

    func testRepeatedTapAndClearReserveOneMutationSynchronously() async throws {
        try await withStatusTagFixture(selectedIDs: ["a"]) { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("b"))
            XCTAssertFalse(f.model.optionSelected("a"))
            XCTAssertFalse(f.model.onClear())
            _ = try await f.waitForOperation(0)
            XCTAssertEqual(f.selected.calls.count, 1)
            try f.selected.complete(0)
            try await f.waitForIdle()
        }
    }

    func testReadOnlySelectionRemainsReadableAndCannotWriteOrCreate() async throws {
        try await withStatusTagFixture(editable: false, selectedIDs: ["b"]) { f in
            try await f.load()
            XCTAssertEqual(f.model.options.map(\.id), ["b"])
            XCTAssertEqual(f.model.selectedOptionsIds, ["b"])
            XCTAssertFalse(f.model.optionSelected("b"))
            XCTAssertFalse(f.model.onClear())
            f.model.onCreate(with: "חדש")
            XCTAssertTrue(f.output.createRequests.isEmpty)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testContextChangesBeforeTaskEntryPreventNativeCall() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            f.selected.config = statusTagConfiguration(spaceID: "replacement-space")
            try await f.waitForIdle()
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
        }
    }

    func testParentRetiredBeforeTaskEntryPreventsNativeCall() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            f.model.onDisappear()
            try await f.waitForIdle()
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testRetiringReaderDuringAdmittedMutationDoesNotCancelItOrCloseReplacement() async throws {
        try await withStatusTagFixture(mode: .single) { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            f.model.onDisappear()
            _ = f.appear()
            XCTAssertNotNil(f.workflow.operation)
            XCTAssertFalse(f.model.optionSelected("b"))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.returnedCancelled[0], false)
            XCTAssertEqual(f.output.closeCount, 0)
        }
    }

    func testMutationFailurePreservesOptimisticIDsAndBlocksUnsafeToggleRetry() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            try await waitForStatusTag("optimistic IDs") { f.model.selectedOptionsIds == ["a"] }
            try f.selected.fail(0)
            try await f.waitForIdle()
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertEqual(f.model.selectedOptionsIds, ["a"])
            XCTAssertFalse(f.model.optionSelected("a"))
            XCTAssertFalse(f.model.onClear())
            XCTAssertEqual(f.selected.calls, [.select("a")])
        }
    }

    func testCancellationErrorIsUnconfirmedAndNeverAnAutomaticRetry() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            try f.selected.fail(0, cancellation: true)
            try await f.waitForIdle()
            XCTAssertTrue(f.workflow.outcomeUnconfirmed)
            XCTAssertEqual(f.selected.returnedCancelled[0], false)
            XCTAssertFalse(f.model.optionSelected("a"))
            XCTAssertEqual(f.output.closeCount, 0)
        }
    }

    func testClearWaitsForReturnAndPreservesUnconfirmedOriginalEmptyEmission() async throws {
        try await withStatusTagFixture(selectedIDs: ["a", "b"]) { f in
            try await f.load()
            XCTAssertTrue(f.model.onClear())
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .clear)
            try await waitForStatusTag("original clear emission") { f.model.selectedOptionsIds.isEmpty }
            XCTAssertNotNil(f.workflow.operation)
            try f.selected.fail(0)
            try await f.waitForIdle()
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            XCTAssertTrue(f.model.selectedOptionsIds.isEmpty)
            XCTAssertEqual(f.output.closeCount, 0)
        }
    }

    func testDeleteKeepsVisibleRowUntilOriginalRemovalReturns() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            let row = try XCTUnwrap(f.model.options.first)
            f.model.onOptionDelete(row)
            f.output.deleteCompletion?(true)
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .remove("a"))
            XCTAssertTrue(f.model.options.contains(row))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.model.options.map(\.id), ["b"])
        }
    }

    func testDeleteFailureKeepsRowAndDoesNotPretendRollbackOrRetry() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            let row = try XCTUnwrap(f.model.options.first)
            f.model.onOptionDelete(row)
            f.output.deleteCompletion?(true)
            _ = try await f.waitForOperation(0)
            try f.selected.fail(0)
            try await f.waitForIdle()
            XCTAssertTrue(f.model.options.contains(row))
            XCTAssertTrue(f.model.outcomeUnconfirmed)
            f.model.onOptionDelete(row)
            XCTAssertEqual(f.output.deleteCount, 1)
        }
    }

    func testMultiIndexDeleteSerializesAndPreservesRemainingRowsAfterPartialFailure() async throws {
        try await withStatusTagFixture { f in
            try await f.load([statusTagOption("a"), statusTagOption("b"), statusTagOption("c")])
            f.model.onOptionDelete(with: IndexSet([0, 1, 2]))
            XCTAssertEqual(f.output.deleteCount, 1)
            f.output.deleteCompletion?(true)
            let first = try await f.waitForOperation(0)
            XCTAssertEqual(first, .remove("a"))
            XCTAssertEqual(f.selected.calls.count, 1)
            try f.selected.complete(0)
            let second = try await f.waitForOperation(1)
            XCTAssertEqual(second, .remove("b"))
            XCTAssertEqual(f.model.options.map(\.id), ["b", "c"])
            try f.selected.fail(1)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.calls, [.remove("a"), .remove("b")])
            XCTAssertEqual(f.model.options.map(\.id), ["b", "c"])
            XCTAssertTrue(f.model.outcomeUnconfirmed)
        }
    }

    func testRetiringParentAfterFirstBatchDeleteDoesNotStartNextRemoval() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            f.model.onOptionDelete(with: IndexSet([0, 1]))
            f.output.deleteCompletion?(true)
            _ = try await f.waitForOperation(0)
            f.model.onDisappear()
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.selected.calls, [.remove("a")])
            XCTAssertFalse(f.workflow.outcomeUnconfirmed)
        }
    }

    func testCancelDeleteAndInvalidIndexNeverStartOriginalMutation() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            f.model.onOptionDelete(with: IndexSet(integer: 8))
            XCTAssertEqual(f.output.deleteCount, 0)
            let row = try XCTUnwrap(f.model.options.first)
            f.model.onOptionDelete(row)
            f.output.deleteCompletion?(false)
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.model.options.count, 2)
        }
    }

    func testOldDeleteConfirmationCannotWriteNewSearchResults() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            let row = try XCTUnwrap(f.model.options.first)
            f.model.onOptionDelete(row)
            let old = f.output.deleteCompletion
            f.model.searchText = "replacement"
            let search = f.startSearch()
            _ = try await f.search.waitForCall(1)
            try await f.search.complete(1, options: [statusTagOption("a", text: "different row")])
            await search.value
            old?(true)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testSelectionCloseCallbackCannotReenterBeforeReservationEnds() async throws {
        try await withStatusTagFixture(mode: .single) { f in
            try await f.load()
            var reentered: Bool?
            f.output.onCloseCallback = { reentered = f.model.optionSelected("b") }
            XCTAssertTrue(f.model.optionSelected("a"))
            _ = try await f.waitForOperation(0)
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(reentered, false)
            XCTAssertEqual(f.selected.calls, [.select("a")])
        }
    }

    func testUnknownOrChangedRowCannotBeSubmitted() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            XCTAssertFalse(f.model.optionSelected("missing"))
            let stale = SelectPropertyOption(id: "a", text: "wrong", color: .blue)
            f.model.onOptionEdit(stale)
            f.model.onOptionDelete(stale)
            f.model.onOptionDuplicate(stale)
            XCTAssertTrue(f.output.editRequests.isEmpty)
            XCTAssertEqual(f.output.deleteCount, 0)
            XCTAssertTrue(f.output.createRequests.isEmpty)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testCreatedNativeIDIsSelectedOnceAndDoesNotCloseSingleParent() async throws {
        try await withStatusTagFixture(mode: .single) { f in
            try await f.load()
            f.model.onCreate(with: "חדש")
            f.output.createCompletion?(SelectPropertyOption(id: "native-created", text: "חדש", color: .red))
            let call = try await f.waitForOperation(0)
            XCTAssertEqual(call, .select("native-created"))
            try f.selected.complete(0)
            try await f.waitForIdle()
            XCTAssertEqual(f.output.closeCount, 0)
            XCTAssertEqual(f.model.searchText, "")
        }
    }

    func testAlreadySelectedCreatedIDDoesNotToggleItOff() async throws {
        try await withStatusTagFixture(selectedIDs: ["native-created"]) { f in
            try await f.load()
            f.model.onCreate(with: "חדש")
            f.output.createCompletion?(SelectPropertyOption(id: "native-created", text: "חדש", color: .red))
            XCTAssertTrue(f.selected.calls.isEmpty)
            XCTAssertEqual(f.model.selectedOptionsIds, ["native-created"])
            XCTAssertFalse(f.model.hasCurrentSearch)
        }
    }

    func testCreatedSelectionFailureDoesNotCreateAgainOrDropKnownID() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            f.model.onCreate(with: "חדש")
            f.output.createCompletion?(SelectPropertyOption(id: "native-created", text: "חדש", color: .red))
            _ = try await f.waitForOperation(0)
            try f.selected.fail(0)
            try await f.waitForIdle()
            try await waitForStatusTag("known original created ID") { f.model.selectedOptionsIds == ["native-created"] }
            f.model.onCreate(with: "חדש")
            XCTAssertEqual(f.output.createRequests.count, 1)
            XCTAssertTrue(f.model.outcomeUnconfirmed)
        }
    }

    func testOldCreatedCallbackCannotSelectIntoReplacementParent() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            f.model.onCreate(with: "old")
            let old = f.output.createCompletion
            f.model.onDisappear()
            try await f.load()
            old?(SelectPropertyOption(id: "old-native", text: "old", color: .red))
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testEditCallbackRequiresExactNativeIDAndRefreshesOriginalCatalog() async throws {
        try await withStatusTagFixture { f in
            try await f.load()
            let row = try XCTUnwrap(f.model.options.first)
            f.model.onOptionEdit(row)
            f.output.editCompletion?(SelectPropertyOption(id: "foreign", text: "wrong", color: .blue))
            XCTAssertTrue(f.model.hasCurrentSearch)
            f.output.editCompletion?(SelectPropertyOption(id: row.id, text: "חדש", color: .blue))
            XCTAssertFalse(f.model.hasCurrentSearch)
            XCTAssertEqual(f.model.options.first?.text, row.text)
            XCTAssertTrue(f.selected.calls.isEmpty)
        }
    }

    func testOriginalDuplicatePassesExactUnicodeAndColorWithoutChangingUserData() async throws {
        try await withStatusTagFixture { f in
            let name = "  עברית e\u{0301} 👩🏽‍💻  "
            try await f.load([statusTagOption("a", text: name)])
            let row = try XCTUnwrap(f.model.options.first)
            f.model.onOptionDuplicate(row)
            XCTAssertEqual(f.output.createRequests.first?.0?.utf8.map { $0 }, Array(name.utf8))
            XCTAssertEqual(f.output.createRequests.first?.1, row.color)
        }
    }
}

enum StatusTagFixtureError: Error {
    case timeout(String)
    case missingCall(Int)
    case nativeFailure
    case unexpectedMethod
    case closed
}

@MainActor
func statusTagConfiguration(
    editable: Bool = true,
    mode: PropertySelectionOptionsMode = .multi,
    objectID: String = "object-A",
    spaceID: String = "space-A",
    propertyKey: String = "property-A"
) -> PropertyModuleConfiguration {
    PropertyModuleConfiguration(
        title: "תגיות — e\u{0301} 👩🏽‍💻",
        isEditable: editable,
        relationKey: propertyKey,
        objectId: objectID,
        spaceId: spaceID,
        selectionMode: mode,
        analyticsType: .block
    )
}

func statusTagOption(_ id: String, text: String? = nil, color: String = "red") -> PropertyOption {
    PropertyOption(details: ObjectDetails(id: id, values: [
        BundledPropertyKey.name.rawValue: (text ?? id).protobufValue,
        BundledPropertyKey.relationOptionColor.rawValue: color.protobufValue
    ]))
}

@MainActor
func waitForStatusTag(_ description: String, _ condition: @MainActor () -> Bool) async throws {
    let clock = ContinuousClock()
    let deadline = clock.now.advanced(by: .seconds(5))
    while !condition() {
        guard clock.now < deadline else { throw StatusTagFixtureError.timeout(description) }
        try await Task.sleep(for: .milliseconds(5))
    }
}

@MainActor
func withStatusTagFixture(
    editable: Bool = true,
    mode: PropertySelectionOptionsMode = .multi,
    selectedIDs: [String] = [],
    _ body: @MainActor (StatusTagFixture) async throws -> Void
) async throws {
    let fixture = StatusTagFixture(editable: editable, mode: mode, selectedIDs: selectedIDs)
    do {
        try await body(fixture)
        try await fixture.close()
    } catch {
        do { try await fixture.close() }
        catch { XCTFail("Status/tag fixture cleanup failed: \(error)") }
        throw error
    }
}

@MainActor
final class StatusTagFixture {
    let selected: StatusTagSelectedModel
    let search: StatusTagSearchService
    let output: StatusTagOutput
    let workflow: SelectPropertyWorkflow
    let model: SelectPropertyListViewModel
    private var reads: [Task<Void, Never>] = []
    private var searches: [Task<Void, Never>] = []
    private var closed = false

    init(editable: Bool, mode: PropertySelectionOptionsMode, selectedIDs: [String]) {
        let config = statusTagConfiguration(editable: editable, mode: mode)
        let selected = StatusTagSelectedModel(config: config, ids: selectedIDs)
        let workflow = SelectPropertyWorkflow(configuration: config)
        let search = StatusTagSearchService()
        let output = StatusTagOutput()
        self.selected = selected
        self.workflow = workflow
        self.search = search
        self.output = output
        model = SelectPropertyListViewModel(
            style: .tag,
            configuration: config,
            relationSelectedOptionsModel: selected,
            searchService: search,
            output: output,
            workflow: workflow
        )
    }

    @discardableResult
    func appear() -> Task<Void, Never> {
        model.onAppear()
        let id = model.readerID
        let model = model
        let task = Task { @MainActor in
            await model.startSelectedOptionsSubscription(readerID: id)
        }
        reads.append(task)
        return task
    }

    @discardableResult
    func startSearch() -> Task<Void, Never> {
        let request = model.searchRequest
        let model = model
        let task = Task { @MainActor in await model.searchTextChanged(request: request) }
        searches.append(task)
        return task
    }

    func load(_ options: [PropertyOption] = [statusTagOption("a"), statusTagOption("b")]) async throws {
        _ = appear()
        try await waitForStatusTag("selected publisher") { self.model.hasSelectedSnapshot }
        let before = await search.count
        let task = startSearch()
        _ = try await search.waitForCall(before)
        try await search.complete(before, options: options)
        await task.value
        XCTAssertTrue(model.hasCurrentSearch)
    }

    func waitForOperation(_ index: Int) async throws -> StatusTagSelectedModel.Call {
        try await waitForStatusTag("original selected-model operation \(index)") { self.selected.calls.count > index }
        return selected.calls[index]
    }

    func waitForIdle() async throws {
        try await waitForStatusTag("retained original mutation return") { self.workflow.operation == nil }
    }

    func close() async throws {
        guard !closed else { return }
        closed = true
        model.onDisappear()
        for read in reads { read.cancel() }
        for task in searches { task.cancel() }
        selected.close()
        await search.close()
        for read in reads { await read.value }
        for task in searches { await task.value }
        try await waitForIdle()
        XCTAssertEqual(selected.pendingCount, 0)
        XCTAssertEqual(selected.activeReaders, 0)
        let pendingSearches = await search.pendingCount
        XCTAssertEqual(pendingSearches, 0)
    }
}

@MainActor
final class StatusTagOutput: SelectPropertyListModuleOutput {
    private(set) var closeCount = 0
    private(set) var createRequests: [(String?, Color?)] = []
    private(set) var editRequests: [SelectPropertyOption] = []
    private(set) var deleteCount = 0
    var createCompletion: ((SelectPropertyOption) -> Void)?
    var editCompletion: ((SelectPropertyOption) -> Void)?
    var deleteCompletion: ((Bool) -> Void)?
    var onCloseCallback: (() -> Void)?

    func onClose() {
        closeCount += 1
        onCloseCallback?()
    }
    func onCreateTap(text: String?, color: Color?, completion: @escaping (SelectPropertyOption) -> Void) {
        createRequests.append((text, color))
        createCompletion = completion
    }
    func onEditTap(option: SelectPropertyOption, completion: @escaping (SelectPropertyOption) -> Void) {
        editRequests.append(option)
        editCompletion = completion
    }
    func onDeleteTap(completion: @escaping (Bool) -> Void) {
        deleteCount += 1
        deleteCompletion = completion
    }
}

@MainActor
final class StatusTagSelectedModel: PropertySelectedOptionsModelProtocol {
    enum Call: Equatable {
        case clear
        case select(String)
        case remove(String)
        case removeSelected(String)
    }
    var config: PropertyModuleConfiguration
    private let subject: CurrentValueSubject<[String], Never>
    private(set) var calls: [Call] = []
    private var pending: [Int: CheckedContinuation<Void, Error>] = [:]
    private(set) var returnedCancelled: [Int: Bool] = [:]
    private var closed = false
    private let observation = StatusTagReaderCounter()

    var activeReaders: Int { observation.active }
    var maximumReaders: Int { observation.maximum }
    var pendingCount: Int { pending.count }
    var ids: [String] { subject.value }

    var selectedOptionsIdsPublisher: AnyPublisher<[String], Never> {
        let observation = observation
        return subject
            .handleEvents(
                receiveSubscription: { _ in observation.start() },
                receiveCompletion: { _ in observation.finish() },
                receiveCancel: { observation.finish() }
            )
            .eraseToAnyPublisher()
    }

    init(config: PropertyModuleConfiguration, ids: [String]) {
        self.config = config
        subject = CurrentValueSubject(ids)
    }

    func publish(_ ids: [String]) { subject.send(ids) }
    func finishPublisher() { subject.send(completion: .finished) }

    func onClear() async throws {
        subject.send([])
        try await enter(.clear)
    }

    func optionSelected(_ optionId: String) async throws {
        var next = subject.value
        switch config.selectionMode {
        case .single:
            next = [optionId]
        case .multi:
            if let index = next.firstIndex(of: optionId) { next.remove(at: index) }
            else { next.append(optionId) }
        }
        subject.send(next)
        try await enter(.select(optionId))
    }

    func removeRelationOption(_ optionId: String) async throws {
        // Its original method may already have changed native option storage
        // before the selected-property write fails.
        try await enter(.remove(optionId))
        subject.send(subject.value.filter { $0 != optionId })
    }

    func removeRelationOptionFromSelectedIfNeeded(_ optionId: String) async throws {
        subject.send(subject.value.filter { $0 != optionId })
        try await enter(.removeSelected(optionId))
    }

    private func enter(_ call: Call) async throws {
        guard !closed else { throw StatusTagFixtureError.closed }
        let index = calls.count
        calls.append(call)
        do {
            try await withCheckedThrowingContinuation { pending[index] = $0 }
            returnedCancelled[index] = Task.isCancelled
        } catch {
            returnedCancelled[index] = Task.isCancelled
            throw error
        }
    }

    func complete(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw StatusTagFixtureError.missingCall(index)
        }
        continuation.resume()
    }

    func fail(_ index: Int, cancellation: Bool = false) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw StatusTagFixtureError.missingCall(index)
        }
        if cancellation { continuation.resume(throwing: CancellationError()) }
        else { continuation.resume(throwing: StatusTagFixtureError.nativeFailure) }
    }

    func close() {
        closed = true
        let remaining = Array(pending.values)
        pending.removeAll()
        for continuation in remaining { continuation.resume(throwing: StatusTagFixtureError.closed) }
    }
}

private final class StatusTagReaderCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var count = 0
    private var peak = 0
    var active: Int { lock.withLock { count } }
    var maximum: Int { lock.withLock { peak } }
    func start() { lock.withLock { count += 1; peak = max(peak, count) } }
    func finish() { lock.withLock { count -= 1 } }
}

actor StatusTagSearchService: SearchServiceProtocol {
    struct Call: Equatable, Sendable {
        let text: String
        let key: String
        let excludedIDs: [String]
        let spaceID: String
    }
    private var calls: [Call] = []
    private var pending: [Int: CheckedContinuation<[PropertyOption], Error>] = [:]
    private var closed = false
    var count: Int { calls.count }
    var pendingCount: Int { pending.count }
    func call(_ index: Int) -> Call? { calls.indices.contains(index) ? calls[index] : nil }

    func searchRelationOptions(
        text: String, relationKey: String, excludedObjectIds: [String], spaceId: String
    ) async throws -> [PropertyOption] {
        guard !closed else { throw StatusTagFixtureError.closed }
        let index = calls.count
        calls.append(Call(text: text, key: relationKey, excludedIDs: excludedObjectIds, spaceID: spaceId))
        return try await withCheckedThrowingContinuation { pending[index] = $0 }
    }

    func complete(_ index: Int, options: [PropertyOption]) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw StatusTagFixtureError.missingCall(index) }
        continuation.resume(returning: options)
    }
    func fail(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else { throw StatusTagFixtureError.missingCall(index) }
        continuation.resume(throwing: StatusTagFixtureError.nativeFailure)
    }
    func waitForCall(_ index: Int) async throws -> Call {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !calls.indices.contains(index) {
            guard clock.now < deadline else { throw StatusTagFixtureError.timeout("search \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
        return calls[index]
    }
    func close() {
        closed = true
        let remaining = Array(pending.values)
        pending.removeAll()
        for continuation in remaining { continuation.resume(throwing: StatusTagFixtureError.closed) }
    }

    func search(text: String, spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchFiles(text: String, excludedFileIds: [String], spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchImages(spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func search(text: String, spaceId: String, limitObjectIds: [String]) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjects(spaceId: String, objectIds: [String]) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjectsByTypes(text: String, typeIds: [String], excludedObjectIds: [String], spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchTemplates(for type: String, spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjects(text: String, excludedObjectIds: [String], excludedLayouts: [DetailsLayout], spaceId: String, sortRelationKey: BundledPropertyKey?) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchRelationOptions(optionIds: [String], spaceId: String) async throws -> [PropertyOption] { throw StatusTagFixtureError.unexpectedMethod }
    func searchRelations(text: String, excludedIds: [String], spaceId: String) async throws -> [PropertyDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchLibraryRelations(text: String, excludedIds: [String]) async throws -> [PropertyDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchArchiveObjectIds(spaceId: String) async throws -> [String] { throw StatusTagFixtureError.unexpectedMethod }
    func searchObjectsWithLayouts(text: String, layouts: [DetailsLayout], excludedIds: [String], spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
    func searchAll(text: String, spaceId: String) async throws -> [ObjectDetails] { throw StatusTagFixtureError.unexpectedMethod }
}

@MainActor
func makeStatusTagCoordinator() -> SelectPropertyListCoordinatorViewModel {
    let config = statusTagConfiguration()
    let coordinator = SelectPropertyListCoordinatorViewModel(data: SelectPropertyListData(
        style: .tag,
        configuration: config,
        relationSelectedOptionsModel: PropertySelectedOptionsModel(config: config, selectedOptionsIds: [])
    ))
    coordinator.workflow.parentDidAppear()
    coordinator.workflow.updateParentReadiness(true, parentID: coordinator.workflow.parentID)
    return coordinator
}
