import XCTest
import Foundation
import Combine
import Services
import AnytypeCore
import ProtobufMessages
@testable import Anytype

@MainActor
final class ObjectPropertyListSearchLifetimeTests: XCTestCase {
    func testFirstSearchWaitsForActualSelectionSnapshot() async {
        let h = ObjectRelationHarness(initialIDs: ["b"], deferInitialSnapshot: true)
        h.appear()
        h.startReader()
        await objectRelationWait { h.selected.subscriptions.active == 1 }
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertTrue(h.search.calls.isEmpty)
        XCTAssertFalse(h.model.hasSelectionSnapshot)
        h.selected.emit(["a"])
        await objectRelationWait { h.model.hasSelectionSnapshot }
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertEqual(h.search.calls.map(\.ids), [["a"], ["a"]])
        XCTAssertEqual(h.search.calls.map(\.selected), [true, false])
        await h.stopAndAssert()
    }

    func testDeferredSelectionReplaysLatestSnapshotOnFirstDemand() async {
        let h = ObjectRelationHarness(deferInitialSnapshot: true)
        var subscription: (any Subscription)?
        var snapshots: [[String]] = []
        h.selected.selectedOptionsIdsPublisher.subscribe(AnySubscriber<[String], Never>(
            receiveSubscription: { subscription = $0 },
            receiveValue: { snapshots.append($0); return .none },
            receiveCompletion: { _ in }
        ))
        await objectRelationWait { subscription != nil }
        h.selected.emit(["b"])
        h.selected.emit([])
        XCTAssertTrue(snapshots.isEmpty)
        subscription?.request(.max(1))
        await objectRelationWait { !snapshots.isEmpty }
        XCTAssertEqual(snapshots, [[]])
        subscription?.cancel()
        await h.stopAndAssert()
    }

    func testSelectedAndRawQueriesUseOneCapturedSnapshot() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.manual = true
        h.search.calls.removeAll()
        h.model.searchText = "מקור"
        let query = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices == [0] }
        h.search.complete(0, with: .success([h.a]))
        await objectRelationWait { h.search.pendingIndices == [1] }
        XCTAssertEqual(h.search.calls.map(\.text), ["מקור", "מקור"])
        XCTAssertEqual(h.search.calls.map(\.ids), [["a"], ["a"]])
        h.search.complete(1, with: .success([h.b]))
        await query.value
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        XCTAssertEqual(h.search.active, 0)
        await h.stopAndAssert()
    }

    func testOldSelectedResultCannotStartRawQueryForNewText() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.manual = true
        h.search.calls.removeAll()
        h.model.searchText = "old"
        let old = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices == [0] }
        h.model.searchText = "new"
        h.search.complete(0, with: .success([h.a]))
        await old.value
        XCTAssertEqual(h.search.calls.count, 1)
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        XCTAssertEqual(h.search.active, 0)
        await h.stopAndAssert()
    }

    func testLateRawResultCannotOverwriteNewCompletedQuery() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.manual = true
        h.search.calls.removeAll()
        h.model.searchText = "old"
        let old = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices == [0] }
        h.search.complete(0, with: .success([h.a]))
        await objectRelationWait { h.search.pendingIndices == [1] }
        h.model.searchText = "new"
        let new = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices.contains(2) }
        h.search.complete(2, with: .success([]))
        await objectRelationWait { h.search.pendingIndices.contains(3) }
        h.search.complete(3, with: .success([h.b]))
        await new.value
        h.search.complete(1, with: .success([h.a]))
        await old.value
        XCTAssertEqual(h.model.options.map(\.id), ["b"])
        XCTAssertNil(h.model.searchError)
        XCTAssertEqual(h.search.active, 0)
        await h.stopAndAssert()
    }

    func testLateErrorCannotReplaceNewSuccess() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.manual = true
        h.search.calls.removeAll()
        h.model.searchText = "old"
        let old = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices == [0] }
        h.model.searchText = "new"
        let new = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices.contains(1) }
        h.search.complete(1, with: .success([]))
        await objectRelationWait { h.search.pendingIndices.contains(2) }
        h.search.complete(2, with: .success([h.b]))
        await new.value
        h.search.complete(0, with: .failure(ObjectRelationTestFailure.failed))
        await old.value
        XCTAssertNil(h.model.searchError)
        XCTAssertEqual(h.model.options.map(\.id), ["b"])
        XCTAssertEqual(h.search.active, 0)
        await h.stopAndAssert()
    }

    func testReadFailureRetainsRowsAndExplicitRetryRecovers() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let originalRows = h.model.options
        h.search.nextError = ObjectRelationTestFailure.failed
        h.model.retrySearch()
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertNotNil(h.model.searchError)
        XCTAssertEqual(h.model.options, originalRows)
        XCTAssertFalse(h.model.isEmpty)
        XCTAssertFalse(h.model.canChangeOptions)
        h.model.retrySearch()
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertNil(h.model.searchError)
        XCTAssertTrue(h.model.canChangeOptions)
        await h.stopAndAssert()
    }

    func testSelectionChangeInvalidatesAnAwaitedQuery() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.manual = true
        h.search.calls.removeAll()
        h.model.retrySearch()
        let query = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices == [0] }
        h.selected.emit(["b"])
        await objectRelationWait { h.model.selectedOptionsIds == ["b"] }
        h.search.complete(0, with: .success([h.a]))
        await query.value
        XCTAssertEqual(h.search.calls.count, 1)
        XCTAssertFalse(h.model.canChangeOptions)
        XCTAssertEqual(h.search.active, 0)
        await h.stopAndAssert()
    }

    func testSelectionChangeRefreshesSameTextWithNewOrder() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.selected.emit(["b", "a"])
        await objectRelationWait { h.model.selectedOptionsIds == ["b", "a"] }
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertEqual(h.model.options.map(\.id), ["b", "a"])
        XCTAssertEqual(h.search.calls.suffix(2).map(\.ids), [["b", "a"], ["b", "a"]])
        await h.stopAndAssert()
    }

    func testDuplicateSearchIdentifiersAreVisibleFailureNotSilentlyDropped() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.manual = true
        h.search.calls.removeAll()
        h.model.retrySearch()
        let query = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices == [0] }
        h.search.complete(0, with: .success([h.a]))
        await objectRelationWait { h.search.pendingIndices == [1] }
        h.search.complete(1, with: .success([h.a]))
        await query.value
        XCTAssertNotNil(h.model.searchError)
        XCTAssertEqual(h.model.options.map(\.id), ["a", "b"])
        XCTAssertFalse(h.model.canChangeOptions)
        await h.stopAndAssert()
    }

    func testQueryRawUTF8ChangeProducesDifferentSearchKey() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.model.searchText = "\u{00E9}"
        let first = h.model.searchKey
        h.model.searchText = "e\u{0301}"
        XCTAssertNotEqual(first, h.model.searchKey)
        XCTAssertEqual(h.model.searchKey.query, Array("e\u{0301}".utf8))
        await h.stopAndAssert()
    }

    func testDisappearanceSuppressesSuspendedSearchPublication() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.search.manual = true
        h.search.calls.removeAll()
        h.model.retrySearch()
        let query = Task { await h.model.searchTextChanged(h.model.searchKey) }
        await objectRelationWait { h.search.pendingIndices == [0] }
        h.model.presentationDidDisappear()
        h.search.complete(0, with: .failure(ObjectRelationTestFailure.failed))
        await query.value
        XCTAssertNil(h.model.searchError)
        XCTAssertFalse(h.model.isSearching)
        XCTAssertEqual(h.search.calls.count, 1)
        await h.stopAndAssert()
    }

    func testPreCancelledSearchNeverInvokesInteractor() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let count = h.search.calls.count
        let task = Task { await h.model.searchTextChanged(h.model.searchKey) }
        task.cancel()
        await task.value
        XCTAssertEqual(h.search.calls.count, count)
        await h.stopAndAssert()
    }

    func testReadonlyPreloadedHiddenAndLegacyRowsNeverQueryFilteredSearch() async {
        let legacy = objectRelationOption("hidden", title: "מקור ישן", archived: true, deleted: true)
        let h = ObjectRelationHarness(editable: false, preloaded: [legacy])
        await h.ready()
        XCTAssertEqual(h.model.options, [legacy])
        XCTAssertTrue(h.search.calls.isEmpty)
        XCTAssertFalse(h.model.canClear)
        XCTAssertFalse(h.model.canChangeOptions)
        h.model.optionSelected(legacy)
        XCTAssertEqual(h.output.opened, [legacy.screenData])
        XCTAssertTrue(h.selected.calls.isEmpty)
        XCTAssertTrue(h.actions.duplicateCalls.isEmpty)
        await h.stopAndAssert()
    }

    func testReadonlyEmptyPreloadIsAnActualEmptySnapshot() async {
        let h = ObjectRelationHarness(editable: false, preloaded: [])
        await h.ready()
        XCTAssertTrue(h.model.isEmpty)
        XCTAssertTrue(h.model.options.isEmpty)
        XCTAssertTrue(h.search.calls.isEmpty)
        await h.stopAndAssert()
    }

    func testOneReplacementDrainsPreviousOwnedReader() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.startReader()
        await objectRelationWait { h.readerReturned == 1 && h.model.hasSelectionSnapshot }
        XCTAssertEqual(h.selected.subscriptions.active, 1)
        XCTAssertEqual(h.selected.subscriptions.maximum, 1)
        XCTAssertEqual(h.selected.subscriptions.started, 2)
        await h.stopAndAssert()
    }

    func testTwoOverlappingSameKeyReplacementsInstallOnlyOneReader() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let key = h.model.readerKey
        var overlapWitnesses = 0
        h.startReader(key: key) {
            if h.readerReturned == 0 { overlapWitnesses += 1 }
        }
        h.startReader(key: key) {
            if h.readerReturned == 0 { overlapWitnesses += 1 }
        }
        await objectRelationWait { h.readerReturned == 2 && h.model.hasSelectionSnapshot }
        XCTAssertEqual(overlapWitnesses, 2, "Both real replacement invocations must enter before the original invocation returns")
        XCTAssertEqual(h.selected.subscriptions.active, 1)
        XCTAssertEqual(h.selected.subscriptions.maximum, 1)
        XCTAssertEqual(h.selected.subscriptions.started, 2)
        await h.stopAndAssert()
    }

    func testCancelledReplacementDoesNotLeaveAnOrphanReader() async {
        let h = ObjectRelationHarness()
        await h.ready()
        let replacement = h.startReader()
        replacement.cancel()
        await replacement.value
        XCTAssertEqual(h.selected.subscriptions.maximum, 1)
        XCTAssertLessThanOrEqual(h.selected.subscriptions.active, 1)
        await h.stopAndAssert()
    }

    func testDisappearanceRetiresPendingReplacementAdmissions() async {
        let h = ObjectRelationHarness()
        await h.ready()
        h.startReader()
        h.startReader()
        h.model.presentationDidDisappear()
        await objectRelationWait { h.readerReturned == 3 }
        XCTAssertEqual(h.selected.subscriptions.active, 0)
        XCTAssertEqual(h.selected.subscriptions.maximum, 1)
        await h.stopAndAssert()
    }

    func testProducerScopeMismatchFailsClosedBeforeAnySubscriptionOrSearch() async {
        let h = ObjectRelationHarness(producerSpace: "different-space")
        h.appear()
        h.startReader()
        await h.readers[0].value
        await h.model.searchTextChanged(h.model.searchKey)
        XCTAssertEqual(h.selected.subscriptions.started, 0)
        XCTAssertTrue(h.search.calls.isEmpty)
        XCTAssertNotNil(h.model.contextNotice)
        XCTAssertFalse(h.model.canClear)
        await h.stopAndAssert()
    }

    func testOriginalObjectScreenAndNormalScreenRoutesStayDistinct() async {
        let normal = ScreenData.editor(.type(EditorTypeObject(objectId: "normal", spaceId: "space")))
        let object = ScreenData.editor(.type(EditorTypeObject(objectId: "as-object", spaceId: "space")))
        let row = objectRelationOption("a", normal: normal, object: object)
        let h = ObjectRelationHarness(editable: false, preloaded: [row])
        await h.ready()
        h.model.onOpen(row)
        h.model.onOpenAsObject(row)
        XCTAssertEqual(h.output.opened, [normal, object])
        XCTAssertTrue(h.selected.calls.isEmpty)
        await h.stopAndAssert()
    }
}

enum ObjectRelationTestFailure: Error {
    case failed
    case unexpected
}

/// Test-only counters are independent of MainActor so Combine cancellation
/// callbacks cannot race an unsynchronized test integer.
final class ObjectRelationSubscriptionCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var current: Set<UUID> = []
    private var total = 0
    private var peak = 0

    var active: Int { lock.lock(); defer { lock.unlock() }; return current.count }
    var started: Int { lock.lock(); defer { lock.unlock() }; return total }
    var maximum: Int { lock.lock(); defer { lock.unlock() }; return peak }

    func begin(_ id: UUID) {
        lock.lock(); defer { lock.unlock() }
        if current.insert(id).inserted {
            total += 1
            peak = max(peak, current.count)
        }
    }

    func end(_ id: UUID) {
        lock.lock(); defer { lock.unlock() }
        current.remove(id)
    }
}

@MainActor
final class ObjectRelationServiceGate {
    var manual = false
    var nextError: Error?
    private(set) var active = 0
    private(set) var calls = 0
    private var pending: [CheckedContinuation<Void, Error>] = []

    func wait() async throws {
        calls += 1
        active += 1
        defer { active -= 1 }
        if let error = nextError {
            nextError = nil
            throw error
        }
        if manual {
            try await withCheckedThrowingContinuation { pending.append($0) }
        }
    }

    func release(_ result: Result<Void, Error> = .success(())) {
        guard !pending.isEmpty else { XCTFail("No actual suspended service call"); return }
        pending.removeFirst().resume(with: result)
    }

    func emergencyReleaseAll() {
        let values = pending
        pending.removeAll()
        values.forEach { $0.resume(throwing: CancellationError()) }
    }
}

@MainActor
final class ObjectRelationSelectedProbe: PropertySelectedOptionsModelProtocol {
    let config: PropertyModuleConfiguration
    let subscriptions = ObjectRelationSubscriptionCounter()
    let writes = ObjectRelationServiceGate()
    private let current: CurrentValueSubject<[String]?, Never>
    private(set) var ids: [String]
    private(set) var calls: [String] = []

    init(config: PropertyModuleConfiguration, ids: [String], deferInitialSnapshot: Bool) {
        self.config = config
        self.ids = ids
        // nil withholds the first snapshot. An empty selection is a real snapshot.
        current = CurrentValueSubject(deferInitialSnapshot ? nil : ids)
    }

    var selectedOptionsIdsPublisher: AnyPublisher<[String], Never> {
        let source = current.compactMap { $0 }
        let counter = subscriptions
        let tracked = Deferred {
            let id = UUID()
            return source.handleEvents(
                receiveSubscription: { _ in counter.begin(id) },
                receiveCompletion: { _ in counter.end(id) },
                receiveCancel: { counter.end(id) }
            )
        }
        // Serialize demand with emit so filtering the initial nil cannot race the first send.
        if current.value == nil {
            return tracked.subscribe(on: DispatchQueue.main).eraseToAnyPublisher()
        }
        return tracked.eraseToAnyPublisher()
    }

    func emit(_ value: [String]) {
        ids = value
        current.send(value)
    }

    func onClear() async throws {
        calls.append("clear")
        emit([])
        try await writes.wait()
    }

    func optionSelected(_ optionId: String) async throws {
        calls.append("select:" + optionId)
        if config.selectionMode == .single {
            emit([optionId])
        } else if let index = ids.firstIndex(of: optionId) {
            var next = ids
            next.remove(at: index)
            emit(next)
        } else {
            emit(ids + [optionId])
        }
        try await writes.wait()
    }

    func removeRelationOption(_ optionId: String) async throws {
        XCTFail("Object/File consumer must not remove the property-option producer")
        throw ObjectRelationTestFailure.unexpected
    }

    func removeRelationOptionFromSelectedIfNeeded(_ optionId: String) async throws {
        calls.append("unlink:" + optionId)
        if ids.contains(optionId) {
            emit(ids.filter { $0 != optionId })
            try await writes.wait()
        }
    }
}

@MainActor
final class ObjectRelationSearchProbe: ObjectPropertyListInteractorProtocol {
    struct Call {
        let text: String
        let ids: [String]
        let selected: Bool
    }

    let limitedObjectTypes: [ObjectType] = []
    var catalog: [ObjectPropertyOption]
    var manual = false
    var nextError: Error?
    var calls: [Call] = []
    private(set) var active = 0
    private var pending: [Int: CheckedContinuation<[ObjectPropertyOption], Error>] = [:]
    var pendingIndices: [Int] { pending.keys.sorted() }

    init(catalog: [ObjectPropertyOption]) { self.catalog = catalog }

    func searchOptions(text: String, limitObjectIds: [String]) async throws -> [ObjectPropertyOption] {
        try await result(Call(text: text, ids: limitObjectIds, selected: true))
    }

    func searchOptions(text: String, excludeObjectIds: [String]) async throws -> [ObjectPropertyOption] {
        try await result(Call(text: text, ids: excludeObjectIds, selected: false))
    }

    private func result(_ call: Call) async throws -> [ObjectPropertyOption] {
        let index = calls.count
        calls.append(call)
        active += 1
        defer { active -= 1 }
        if let error = nextError {
            nextError = nil
            throw error
        }
        if manual {
            return try await withCheckedThrowingContinuation { pending[index] = $0 }
        }
        return catalog.filter { call.selected == call.ids.contains($0.id) }
    }

    func complete(_ index: Int, with result: Result<[ObjectPropertyOption], Error>) {
        guard let continuation = pending.removeValue(forKey: index) else {
            XCTFail("No actual search awaits this response"); return
        }
        continuation.resume(with: result)
    }

    func emergencyReleaseAll() {
        let values = Array(pending.values)
        pending.removeAll()
        values.forEach { $0.resume(throwing: CancellationError()) }
    }
}

@MainActor
final class ObjectRelationOutputProbe: ObjectPropertyListModuleOutput {
    private(set) var closeCount = 0
    private(set) var opened: [ScreenData?] = []
    private(set) var deletions: [(Bool) -> Void] = []
    func onClose() { closeCount += 1 }
    func onObjectOpen(screenData: ScreenData?) { opened.append(screenData) }
    func onDeleteTap(completion: @escaping (Bool) -> Void) { deletions.append(completion) }
}

@MainActor
final class ObjectRelationCoordinatorOutputProbe: ObjectPropertyListCoordinatorModuleOutput {
    private(set) var opened: [ScreenData] = []
    func onObjectOpen(screenData: ScreenData) { opened.append(screenData) }
}

@MainActor
func objectRelationConfiguration(
    editable: Bool = true,
    mode: PropertySelectionOptionsMode = .multi,
    object: String = "document",
    space: String = "space",
    key: String = "relation"
) -> PropertyModuleConfiguration {
    PropertyModuleConfiguration(
        title: "מקורות", isEditable: editable, relationKey: key,
        objectId: object, spaceId: space, selectionMode: mode, analyticsType: .block
    )
}

@MainActor
func objectRelationOption(
    _ id: String, title: String = "מקור", archived: Bool = false, deleted: Bool = false,
    noDelete: Bool = false, noDuplicate: Bool = false,
    normal: ScreenData? = nil, object: ScreenData? = nil
) -> ObjectPropertyOption {
    let defaultScreen = ScreenData.editor(.type(EditorTypeObject(objectId: id, spaceId: "space")))
    return ObjectPropertyOption(
        id: id, icon: .object(.defaultObjectIcon), title: title, type: "Page",
        isArchived: archived, isDeleted: deleted,
        disableDeletion: noDelete, disableDuplication: noDuplicate,
        objectScreenData: object ?? defaultScreen, screenData: normal ?? defaultScreen
    )
}

@MainActor
@discardableResult
func objectRelationWait(
    _ message: String = "Original consumer did not reach the required state",
    file: StaticString = #filePath, line: UInt = #line,
    until predicate: () -> Bool
) async -> Bool {
    for _ in 0..<2_000 {
        if predicate() { return true }
        await Task.yield()
    }
    XCTFail(message, file: file, line: line)
    return false
}

@MainActor
final class ObjectRelationHarness {
    let configuration: PropertyModuleConfiguration
    let selected: ObjectRelationSelectedProbe
    let search: ObjectRelationSearchProbe
    let actions = ObjectRelationActionsProbe()
    let output = ObjectRelationOutputProbe()
    let coordinatorOutput = ObjectRelationCoordinatorOutputProbe()
    let coordinator: ObjectPropertyListCoordinatorViewModel?
    let model: ObjectPropertyListViewModel
    let a: ObjectPropertyOption
    let b: ObjectPropertyOption
    private(set) var readers: [Task<Void, Never>] = []
    private(set) var readerReturned = 0

    init(
        editable: Bool = true, mode: PropertySelectionOptionsMode = .multi,
        initialIDs: [String] = ["a"], preloaded: [ObjectPropertyOption]? = nil,
        deferInitialSnapshot: Bool = false, producerSpace: String? = nil,
        coordinated: Bool = false, rows: [ObjectPropertyOption]? = nil
    ) {
        configuration = objectRelationConfiguration(editable: editable, mode: mode)
        selected = ObjectRelationSelectedProbe(
            config: objectRelationConfiguration(editable: editable, mode: mode, space: producerSpace ?? "space"),
            ids: initialIDs, deferInitialSnapshot: deferInitialSnapshot
        )
        a = objectRelationOption("a")
        b = objectRelationOption("b")
        search = ObjectRelationSearchProbe(catalog: rows ?? [a, b])
        let data = ObjectPropertyListData(
            configuration: configuration, interactor: search,
            relationSelectedOptionsModel: PropertySelectedOptionsModel(
                config: configuration, selectedOptionsIds: initialIDs
            ),
            preloadedReadOnlyOptions: preloaded
        )
        let parent = coordinated
            ? ObjectPropertyListCoordinatorViewModel(data: data, output: coordinatorOutput) : nil
        coordinator = parent
        let moduleOutput: any ObjectPropertyListModuleOutput
        if let parent { moduleOutput = parent } else { moduleOutput = output }
        model = ObjectPropertyListViewModel(
            data: data, output: moduleOutput,
            workflow: parent?.workflow,
            selectedOptionsModel: selected, objectActionsService: actions
        )
    }

    func appear() {
        coordinator?.parentDidAppear(configuration: configuration)
        model.presentationDidAppear()
    }

    @discardableResult
    func startReader(
        key: ObjectPropertyListViewModel.ReaderKey? = nil,
        before: (() -> Void)? = nil
    ) -> Task<Void, Never> {
        let input = key ?? model.readerKey
        let task = Task { @MainActor in
            before?()
            await model.startSelectedOptionsSubscription(input)
            readerReturned += 1
        }
        readers.append(task)
        return task
    }

    func ready() async {
        appear()
        startReader()
        await objectRelationWait { model.hasSelectionSnapshot }
        await model.searchTextChanged(model.searchKey)
    }

    func stopAndAssert(file: StaticString = #filePath, line: UInt = #line) async {
        model.presentationDidDisappear()
        coordinator?.parentDidDisappear()
        // Assertions precede emergency cleanup, so cancelling every caller
        // below cannot conceal an orphaned subscription or native-like await.
        await objectRelationWait(file: file, line: line) {
            selected.subscriptions.active == 0 && readerReturned == readers.count
        }
        XCTAssertEqual(selected.subscriptions.active, 0, file: file, line: line)
        XCTAssertEqual(readerReturned, readers.count, file: file, line: line)
        XCTAssertEqual(selected.writes.active, 0, file: file, line: line)
        XCTAssertEqual(actions.duplicateGate.active, 0, file: file, line: line)
        XCTAssertEqual(actions.archiveGate.active, 0, file: file, line: line)
        XCTAssertEqual(search.active, 0, file: file, line: line)
        readers.forEach { $0.cancel() }
        selected.writes.emergencyReleaseAll()
        actions.duplicateGate.emergencyReleaseAll()
        actions.archiveGate.emergencyReleaseAll()
        search.emergencyReleaseAll()
        for reader in readers { await reader.value }
        await objectRelationWait(file: file, line: line) { !model.workflow.isWorking }
    }
}
