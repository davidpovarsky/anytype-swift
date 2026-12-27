import Foundation
import XCTest
import Combine
import Services
import AsyncTools
import AnytypeCore
import ProtobufMessages
@testable import Anytype

/// Real original selector VM at its existing service boundaries. These fixtures
/// do not run an alternate App, parser, SDK authorization or native RPC.
@MainActor
final class ObjectTypeSearchLifetimeTests: XCTestCase {
    func testExactHebrewQueryAndSpaceReachEveryOriginalPhaseInOrder() async throws {
        try await withObjectTypeSelectorFixture(settings: .newObjectCreation) { fixture in
            let query = "שָׁלוֹם e\u{0301} 👩🏽‍💻 <&>"
            let attempt = fixture.appear(query: query)
            try await fixture.finishSearch(
                attempt, startingAt: 0, query: query,
                pinned: [fixture.details("pinned")], lists: [fixture.details("list")],
                objects: [fixture.details("object")],
                library: [fixture.details("library", spaceID: "original-library")]
            )
            let sections = try fixture.sections()
            XCTAssertEqual(sections.map(\.section), [.pins, .lists, .objects, .library])
            XCTAssertEqual(sections.map { $0.types[0].type.id },
                           ["type-pinned", "type-list", "type-object", "type-library"])
            XCTAssertEqual(Set(sections.map(\.requestID)).count, 1)
            XCTAssertEqual(fixture.provider.defaultReadSpaces, [fixture.spaceID])
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 4)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testSupersededPinnedReadCannotEnterLaterOriginalPhases() async throws {
        try await assertSupersededPhase(0)
    }

    func testSupersededListReadCannotEnterLaterOriginalPhases() async throws {
        try await assertSupersededPhase(1)
    }

    func testSupersededObjectReadCannotEnterLibraryOrDefaultLookup() async throws {
        try await assertSupersededPhase(2)
    }

    func testSupersededLibraryReadCannotPublishOrReadTheDefaultProvider() async throws {
        try await assertSupersededPhase(3)
    }

    func testChangedBoundTextCannotBeBorrowedByAnOlderPendingRequest() async throws {
        try await withObjectTypeSelectorFixture(settings: .newObjectCreation) { fixture in
            let attempt = fixture.appear(query: "old")
            _ = try await fixture.waitForRead(0)
            // A bound text update may precede SwiftUI's onChange callback.
            fixture.model().searchText = "חדש e\u{0301}"
            try await fixture.service.complete(0, with: [fixture.details("old")])
            try await fixture.waitForAttempt(attempt)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertTrue(fixture.provider.defaultReadSpaces.isEmpty)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testLateFailureCannotReplaceACompletedNewerSearch() async throws {
        try await assertOldFailureCannotPublish(cancellation: false)
    }

    func testLateProviderCancellationCannotReplaceACompletedNewerSearch() async throws {
        try await assertOldFailureCannotPublish(cancellation: true)
    }

    func testCurrentReadFailureIsVisibleAndOnlyExplicitRetryStartsReads() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            let old = fixture.appear(query: "failed")
            _ = try await fixture.waitForRead(0)
            try await fixture.service.fail(0)
            try await fixture.waitForAttempt(old)
            guard case .failed(let query, let message) = fixture.model().state else {
                return XCTFail("A failed original read must not become empty or stale success")
            }
            XCTAssertEqual(query, "failed")
            XCTAssertFalse(message.isEmpty)
            let failedCount = await fixture.service.requestCount
            XCTAssertEqual(failedCount, 1)
            XCTAssertEqual(fixture.model().searchText, "failed")

            fixture.model().searchText = "ניסיון e\u{0301}"
            let retry = fixture.retry()
            try await fixture.finishSearch(retry, startingAt: 1, query: "ניסיון e\u{0301}",
                                           objects: [fixture.details("retry")])
            XCTAssertEqual(try fixture.row().type, fixture.type("retry"))
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 3)
        }
    }

    func testCurrentProviderCancellationIsAnErrorRatherThanSuccessfulEmpty() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            let attempt = fixture.appear(query: "cancel-response")
            _ = try await fixture.waitForRead(0)
            try await fixture.service.fail(0, cancellation: true)
            try await fixture.waitForAttempt(attempt)
            guard case .failed(let query, let message) = fixture.model().state else {
                return XCTFail("An uncancelled current request must expose the provider failure")
            }
            XCTAssertEqual(query, "cancel-response")
            XCTAssertFalse(message.isEmpty)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testGenuineEmptyResultUsesItsCapturedQueryAndDoesNotSearchLibraryForEmptyText() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            let attempt = fixture.appear()
            try await fixture.finishSearch(attempt, startingAt: 0, query: "")
            guard case .emptyScreen(let query) = fixture.model().state else {
                return XCTFail("A successful empty read must remain distinct from failure")
            }
            XCTAssertEqual(query, "")
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertEqual(fixture.provider.defaultReadSpaces, [fixture.spaceID])
        }
    }

    func testNewSearchImmediatelyRetiresTheOldRenderedSelection() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            let first = fixture.appear(query: "first")
            try await fixture.finishSearch(first, startingAt: 0, query: "first",
                                           objects: [fixture.details("old")])
            let oldRow = try fixture.row()
            _ = fixture.search("second")
            guard case .loading = fixture.model().state else { return XCTFail("Expected real loading") }
            XCTAssertFalse(fixture.model().canSelectType(oldRow.type, section: oldRow.section,
                                                        requestID: oldRow.requestID))
            let rejected = fixture.select(oldRow)
            try await fixture.waitForAttempt(rejected)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testDefaultProviderFailureIsVisibleAndCannotPublishPartialSections() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            fixture.provider.setDefaultFailure(true)
            let attempt = fixture.appear(query: "query")
            try await fixture.finishSearch(attempt, startingAt: 0, query: "query",
                                           objects: [fixture.details("not-partial")])
            guard case .failed = fixture.model().state else { return XCTFail("Expected provider failure") }
            XCTAssertTrue(fixture.completions.isEmpty)
            fixture.provider.setDefaultFailure(false)
            let retry = fixture.retry()
            try await fixture.finishSearch(retry, startingAt: 2, query: "query",
                                           objects: [fixture.details("actual")])
            XCTAssertEqual(try fixture.row().type, fixture.type("actual"))
        }
    }

    func testOriginalDefaultMarkerAndFullTypePayloadArePreserved() async throws {
        try await withObjectTypeSelectorFixture(settings: .newObjectCreation) { fixture in
            let details = fixture.details("default", id: "default-type")
            let attempt = fixture.appear(query: "default")
            try await fixture.finishSearch(attempt, startingAt: 0, query: "default",
                                           pinned: [details], objects: [fixture.details("other")])
            let sections = try fixture.sections()
            XCTAssertEqual(sections[0].types[0].type, ObjectType(details: details))
            XCTAssertTrue(sections[0].types[0].isDefault)
            XCTAssertFalse(sections[1].types[0].isDefault)
        }
    }

    func testAllSevenOriginalSettingsProfilesKeepTheirServiceFlags() async throws {
        let profiles: [(ObjectTypeSearchViewSettings, Bool, Bool, Bool, Bool, Bool, Bool)] = [
            (.newObjectCreation, true, true, false, true, false, false),
            (.quickCaptureObjectCreation, true, false, false, false, false, false),
            (.queryInSet, false, true, true, true, true, true),
            (.setByRelationNewObject, false, true, false, false, false, false),
            (.editorChangeType, false, false, false, false, false, false),
            (.spaceDefaultObject, false, false, false, false, false, false),
            (.library, false, true, true, true, true, true)
        ]
        for (settings, pins, lists, files, chat, templates, notForCreation) in profiles {
            try await withObjectTypeSelectorFixture(settings: settings) { fixture in
                let attempt = fixture.appear(query: "profile")
                try await fixture.finishSearch(attempt, startingAt: 0, query: "profile")
                let objectIndex = (pins ? 1 : 0) + (lists ? 1 : 0)
                let objectResponse = await fixture.service.request(objectIndex)
                let object = try XCTUnwrap(objectResponse)
                XCTAssertEqual(object.phase, .objects)
                XCTAssertEqual(object.includePins, !pins)
                XCTAssertEqual(object.includeLists, false)
                XCTAssertEqual(object.includeBookmarks, true)
                XCTAssertEqual(object.includeFiles, files)
                XCTAssertEqual(object.includeChat, chat)
                XCTAssertEqual(object.includeTemplates, templates)
                XCTAssertEqual(object.includeNotForCreation, notForCreation)
                let libraryResponse = await fixture.service.request(objectIndex + 1)
                let library = try XCTUnwrap(libraryResponse)
                XCTAssertEqual(library.includeInstalledTypes, false)
            }
        }
    }

    func testOneToOneSpaceKeepsTheOriginalChatExclusionFrozenForTheRequest() async throws {
        try await withObjectTypeSelectorFixture(settings: .queryInSet) { fixture in
            fixture.spaceViews.setOneToOne(true)
            let attempt = fixture.appear(query: "chat")
            _ = try await fixture.waitForRead(0)
            fixture.spaceViews.setOneToOne(false)
            try await fixture.service.complete(0, with: [])
            let objects = try await fixture.waitForRead(1)
            XCTAssertEqual(objects.includeChat, false)
            try await fixture.service.complete(1, with: [])
            _ = try await fixture.waitForRead(2)
            try await fixture.service.complete(2, with: [])
            try await fixture.waitForAttempt(attempt)
        }
    }

    func testDisappearAndReturnCannotPublishThePriorAppearanceRead() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            let old = fixture.appear(query: "old")
            _ = try await fixture.waitForRead(0)
            fixture.model().onDisappear()
            let current = fixture.appear(query: "current")
            try await fixture.finishSearch(current, startingAt: 1, query: "current",
                                           objects: [fixture.details("current")])
            let row = try fixture.row()
            try await fixture.service.complete(0, with: [fixture.details("old")])
            try await fixture.waitForAttempt(old)
            XCTAssertEqual(try fixture.row().requestID, row.requestID)
            XCTAssertEqual(try fixture.row().type, row.type)
            let cancelled = await fixture.service.wasCancelledOnReturn(0)
            XCTAssertEqual(cancelled, true)
        }
    }

    func testIndependentSelectorsDoNotRetireEachOthersPendingReads() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            fixture.addOwner("other")
            let first = fixture.appear(query: "first")
            _ = try await fixture.waitForRead(0)
            let other = fixture.appear(query: "other", owner: "other")
            try await fixture.finishSearch(other, startingAt: 1, query: "other",
                                           objects: [fixture.details("other")], owner: "other")
            try await fixture.service.complete(0, with: [fixture.details("first")])
            _ = try await fixture.waitForRead(3)
            try await fixture.service.complete(3, with: [])
            try await fixture.waitForAttempt(first)
            XCTAssertEqual(try fixture.row().type, fixture.type("first"))
            XCTAssertEqual(try fixture.row(owner: "other").type, fixture.type("other"))
            let firstCancelled = await fixture.service.wasCancelledOnReturn(0)
            let otherCancelled = await fixture.service.wasCancelledOnReturn(1)
            XCTAssertEqual(firstCancelled, false)
            XCTAssertEqual(otherCancelled, false)
        }
    }

    func testReleasedOwnerBeforeTaskEntryDoesNotStartReadWork() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            weak var owner = fixture.model()
            let attempt = fixture.appear(query: "never entered")
            fixture.release()
            XCTAssertNil(owner)
            try await fixture.waitForAttempt(attempt)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testReleasedOwnerIsNotRetainedAcrossAReadAndRejectsLateCompletion() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            weak var owner = fixture.model()
            let attempt = fixture.appear(query: "late")
            _ = try await fixture.waitForRead(0)
            fixture.release()
            XCTAssertNil(owner)
            try await fixture.service.complete(0, with: [fixture.details("late")])
            try await fixture.waitForAttempt(attempt)
            let count = await fixture.service.requestCount
            let cancelled = await fixture.service.wasCancelledOnReturn(0)
            XCTAssertEqual(count, 1)
            XCTAssertEqual(cancelled, true)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testParticipantRemovalAndRetiredObserverDoNotLeaveEditableUI() async throws {
        try await withObjectTypeSelectorFixture { fixture in
            _ = fixture.appear(query: "permissions")
            let observation = fixture.observeParticipants()
            fixture.participants.removeParticipant()
            try await fixture.waitUntil("participant removal") { !fixture.model().participantCanEdit }
            fixture.model().onDisappear()
            fixture.participants.setEditable(true)
            try await fixture.waitForAttempt(observation)
            XCTAssertFalse(fixture.model().participantCanEdit)
        }
    }

    private func assertSupersededPhase(_ phaseIndex: Int) async throws {
        try await withObjectTypeSelectorFixture(settings: .newObjectCreation) { fixture in
            let old = fixture.appear(query: "old")
            for index in 0..<phaseIndex {
                _ = try await fixture.waitForRead(index)
                try await fixture.service.complete(index, with: [])
            }
            _ = try await fixture.waitForRead(phaseIndex)
            let current = fixture.search("חדש")
            try await fixture.finishSearch(
                current, startingAt: phaseIndex + 1, query: "חדש",
                objects: [fixture.details("current")]
            )
            let row = try fixture.row()
            try await fixture.service.complete(phaseIndex, with: [fixture.details("old")])
            try await fixture.waitForAttempt(old)
            XCTAssertEqual(try fixture.row().requestID, row.requestID)
            XCTAssertEqual(try fixture.row().type, row.type)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, phaseIndex + 5)
            XCTAssertEqual(fixture.provider.defaultReadSpaces, [fixture.spaceID])
        }
    }

    private func assertOldFailureCannotPublish(cancellation: Bool) async throws {
        try await withObjectTypeSelectorFixture { fixture in
            let old = fixture.appear(query: "old")
            _ = try await fixture.waitForRead(0)
            let current = fixture.search("new")
            try await fixture.finishSearch(current, startingAt: 1, query: "new",
                                           objects: [fixture.details("new")])
            let row = try fixture.row()
            try await fixture.service.fail(0, cancellation: cancellation)
            try await fixture.waitForAttempt(old)
            XCTAssertEqual(try fixture.row().requestID, row.requestID)
            XCTAssertEqual(try fixture.row().type, row.type)
        }
    }
}

// Shared fixture for these two canonical App test files. Only existing original
// protocols control response order. No writer, native permit, alternate selector
// or runtime-production success is supplied by this fixture.
enum ObjectTypeSelectorFixtureError: Error {
    case timeout(String)
    case noResults
    case missingRow
    case unknownRequest(Int)
    case originalServiceFailure
    case unexpectedServiceMethod
}

private enum ObjectTypeSelectorTaskScope {
    @TaskLocal static var lifetime: ObjectTypeSelectorTaskLifetime?
}

private final class ObjectTypeSelectorTaskLifetime: Sendable {
    private let completion: ObjectTypeSelectorTaskCompletion
    init(_ completion: ObjectTypeSelectorTaskCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class ObjectTypeSelectorTaskCompletion: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    var isFinished: Bool {
        lock.lock()
        defer { lock.unlock() }
        return finished
    }
    func finish() {
        lock.lock()
        defer { lock.unlock() }
        finished = true
    }
}

@MainActor
func withObjectTypeSelectorFixture(
    settings: ObjectTypeSearchViewSettings = .editorChangeType,
    editable: Bool = true,
    _ body: @MainActor (ObjectTypeSelectorFixture) async throws -> Void
) async throws {
    let fixture = ObjectTypeSelectorFixture(settings: settings, editable: editable)
    do {
        try await body(fixture)
        try await fixture.close()
    } catch {
        do { try await fixture.close() }
        catch { XCTFail("Original selector fixture cleanup failed: \(error)") }
        throw error
    }
}

@MainActor
final class ObjectTypeSelectorFixture {
    struct Row {
        let type: ObjectType
        let section: ObjectTypeSearchViewModel.SectionType
        let requestID: UUID
    }
    struct Completion {
        let owner: String
        let result: TypeSelectionResult
        var type: ObjectType? {
            if case .objectType(let type) = result { return type }
            return nil
        }
    }

    let spaceID = "original-type-selector-" + UUID().uuidString
    let service = ObjectTypeSelectorControlledTypes()
    let workspace = ObjectTypeSelectorControlledWorkspace()
    let provider: ObjectTypeSelectorControlledProvider
    let participants: ObjectTypeSelectorControlledParticipants
    let spaceViews: ObjectTypeSelectorControlledSpaces
    let pasteboard = ObjectTypeSelectorControlledPasteboard()
    var completions: [Completion] = []
    var onCompletion: ((Completion) -> Void)?

    private var owners: [String: ObjectTypeSearchViewModel] = [:]
    private var attempts: [ObjectTypeSelectorTaskCompletion] = []
    private var observations: [Task<Void, Never>] = []
    private var closed = false

    init(settings: ObjectTypeSearchViewSettings, editable: Bool) {
        let defaultDetails = ObjectDetails(id: "default-type", values: [
            BundledPropertyKey.name.rawValue: "Default".protobufValue,
            BundledPropertyKey.spaceId.rawValue: spaceID.protobufValue
        ])
        provider = ObjectTypeSelectorControlledProvider(defaultType: ObjectType(details: defaultDetails))
        participants = ObjectTypeSelectorControlledParticipants(spaceID: spaceID, editable: editable)
        spaceViews = ObjectTypeSelectorControlledSpaces(spaceID: spaceID)
        // Retain the existing Factory registrations and shared cache exactly.
        Container.shared.manager.push()
        let service = service, workspace = workspace, provider = provider
        let participants = participants, spaceViews = spaceViews, pasteboard = pasteboard
        Container.shared.typesService.register { service }
        Container.shared.workspaceService.register { workspace }
        Container.shared.objectTypeProvider.register { provider }
        Container.shared.participantsStorage.register { participants }
        Container.shared.spaceViewsStorage.register { spaceViews }
        Container.shared.pasteboardHelper.register { pasteboard }
        addOwner("primary", settings: settings)
    }

    func addOwner(_ name: String, settings: ObjectTypeSearchViewSettings = .editorChangeType) {
        precondition(owners[name] == nil && !closed)
        owners[name] = ObjectTypeSearchViewModel(spaceId: spaceID, settings: settings) { [weak self] result in
            guard let self else { return }
            let completion = Completion(owner: name, result: result)
            self.completions.append(completion)
            self.onCompletion?(completion)
        }
    }

    func model(_ owner: String = "primary") -> ObjectTypeSearchViewModel {
        precondition(!closed)
        return owners[owner]!
    }

    func release(_ owner: String = "primary") { owners.removeValue(forKey: owner) }

    @discardableResult
    func capture(_ action: () -> Void) -> Int {
        let index = attempts.count
        let completion = ObjectTypeSelectorTaskCompletion()
        attempts.append(completion)
        ObjectTypeSelectorTaskScope.$lifetime.withValue(ObjectTypeSelectorTaskLifetime(completion), operation: action)
        return index
    }

    func appear(query: String = "", owner: String = "primary") -> Int {
        model(owner).searchText = query
        return capture { model(owner).onAppear() }
    }

    func search(_ query: String, owner: String = "primary") -> Int {
        model(owner).searchText = query
        return capture { model(owner).search(text: query) }
    }

    func retry(owner: String = "primary") -> Int {
        capture { model(owner).retrySearch() }
    }

    func select(_ row: Row, owner: String = "primary") -> Int {
        capture {
            model(owner).didSelectType(row.type, section: row.section, requestID: row.requestID)
        }
    }

    func observeParticipants(owner: String = "primary") -> Int {
        let model = model(owner)
        return capture {
            observations.append(Task { await model.subscribeOnParticipant() })
        }
    }

    func details(_ suffix: String, spaceID suppliedSpace: String? = nil, id: String? = nil) -> ObjectDetails {
        ObjectDetails(id: id ?? ("type-" + suffix), values: [
            BundledPropertyKey.name.rawValue: ("סוּג e\u{0301} " + suffix).protobufValue,
            BundledPropertyKey.pluralName.rawValue: ("סוגים " + suffix).protobufValue,
            BundledPropertyKey.description.rawValue: ("description <&> " + suffix).protobufValue,
            BundledPropertyKey.spaceId.rawValue: (suppliedSpace ?? spaceID).protobufValue,
            BundledPropertyKey.sourceObject.rawValue: ("original-source-" + suffix).protobufValue
        ])
    }

    func type(_ suffix: String, spaceID: String? = nil, id: String? = nil) -> ObjectType {
        ObjectType(details: details(suffix, spaceID: spaceID, id: id))
    }

    func sections(owner: String = "primary") throws -> [ObjectTypeSearchViewModel.SectionData] {
        guard case .searchResults(let sections) = model(owner).state else {
            throw ObjectTypeSelectorFixtureError.noResults
        }
        return sections
    }

    func row(_ section: ObjectTypeSearchViewModel.SectionType = .objects,
             owner: String = "primary") throws -> Row {
        guard let data = try sections(owner: owner).first(where: { $0.section == section }),
              let type = data.types.first?.type else { throw ObjectTypeSelectorFixtureError.missingRow }
        return Row(type: type, section: section, requestID: data.requestID)
    }

    func waitForRead(_ index: Int) async throws -> ObjectTypeSelectorControlledTypes.Request {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let request = await service.request(index) { return request }
            guard clock.now < deadline else { throw ObjectTypeSelectorFixtureError.timeout("read \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForInstall(_ index: Int) async throws -> ObjectTypeSelectorControlledWorkspace.Request {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let request = await workspace.request(index) { return request }
            guard clock.now < deadline else { throw ObjectTypeSelectorFixtureError.timeout("install \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil("attempt \(index)") { self.attempts[index].isFinished }
    }

    func waitUntil(_ description: String, _ predicate: @MainActor () -> Bool) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !predicate() {
            guard clock.now < deadline else { throw ObjectTypeSelectorFixtureError.timeout(description) }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    /// Completes only the exact observed original calls, in their required
    /// pins/list/object/library order. Every response is explicit fixture data.
    func finishSearch(
        _ attempt: Int, startingAt first: Int, query: String,
        pinned: [ObjectDetails] = [], lists: [ObjectDetails] = [],
        objects: [ObjectDetails] = [], library: [ObjectDetails] = [],
        owner: String = "primary"
    ) async throws {
        let settings = model(owner).settings
        var expected: [(ObjectTypeSelectorControlledTypes.Phase, [ObjectDetails])] = []
        if settings.showPins { expected.append((.pins, pinned)) }
        if settings.showLists { expected.append((.lists, lists)) }
        expected.append((.objects, objects))
        if !query.isEmpty { expected.append((.library, library)) }
        for (offset, pair) in expected.enumerated() {
            let request = try await waitForRead(first + offset)
            XCTAssertEqual(request.phase, pair.0)
            XCTAssertEqual(Array(request.text.utf8), Array(query.utf8))
            XCTAssertEqual(Array(request.spaceID.utf8), Array(spaceID.utf8))
            try await service.complete(first + offset, with: pair.1)
        }
        try await waitForAttempt(attempt)
    }

    func close() async throws {
        guard !closed else { return }
        closed = true
        defer { Container.shared.manager.pop() }
        onCompletion = nil
        for observation in observations { observation.cancel() }
        observations.removeAll()
        owners.removeAll()
        participants.finish()
        await service.retire()
        await workspace.retire()
        // These finite inherited-task lifetime waits include late continuations,
        // even when a test fails before releasing its expected boundary.
        for index in attempts.indices { try await waitForAttempt(index) }
    }
}

actor ObjectTypeSelectorControlledTypes: TypesServiceProtocol {
    enum Phase: Equatable, Sendable { case pins, lists, objects, library }
    struct Request: Sendable {
        let phase: Phase
        let text: String
        let spaceID: String
        var includePins: Bool?
        var includeLists: Bool?
        var includeBookmarks: Bool?
        var includeFiles: Bool?
        var includeChat: Bool?
        var includeTemplates: Bool?
        var includeNotForCreation: Bool?
        var includeInstalledTypes: Bool?
    }

    private var requests: [Request] = []
    private var pending: [Int: CheckedContinuation<[ObjectDetails], Error>] = [:]
    private var returnedCancelled: [Int: Bool] = [:]
    private var retired = false
    var requestCount: Int { requests.count }
    func request(_ index: Int) -> Request? { requests.indices.contains(index) ? requests[index] : nil }
    func wasCancelledOnReturn(_ index: Int) -> Bool? { returnedCancelled[index] }

    private func read(_ request: Request) async throws -> [ObjectDetails] {
        guard !retired else { throw CancellationError() }
        let index = requests.count
        requests.append(request)
        defer { returnedCancelled[index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { pending[index] = $0 }
    }

    func complete(_ index: Int, with details: [ObjectDetails]) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw ObjectTypeSelectorFixtureError.unknownRequest(index)
        }
        continuation.resume(returning: details)
    }

    func fail(_ index: Int, cancellation: Bool = false) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw ObjectTypeSelectorFixtureError.unknownRequest(index)
        }
        if cancellation { continuation.resume(throwing: CancellationError()) }
        else { continuation.resume(throwing: ObjectTypeSelectorFixtureError.originalServiceFailure) }
    }

    func retire() {
        retired = true
        let continuations = Array(pending.values)
        pending.removeAll()
        for continuation in continuations { continuation.resume(throwing: CancellationError()) }
    }

    func searchPinnedTypes(text: String, spaceId: String) async throws -> [ObjectType] {
        try await read(Request(phase: .pins, text: text, spaceID: spaceId)).map { ObjectType(details: $0) }
    }
    func searchListTypes(text: String, includePins: Bool, spaceId: String) async throws -> [ObjectType] {
        var request = Request(phase: .lists, text: text, spaceID: spaceId)
        request.includePins = includePins
        return try await read(request).map { ObjectType(details: $0) }
    }
    func searchObjectTypes(text: String, includePins: Bool, includeLists: Bool, includeBookmarks: Bool,
                           includeFiles: Bool, includeChat: Bool, includeTemplates: Bool,
                           incudeNotForCreation: Bool, spaceId: String) async throws -> [ObjectDetails] {
        var request = Request(phase: .objects, text: text, spaceID: spaceId)
        request.includePins = includePins
        request.includeLists = includeLists
        request.includeBookmarks = includeBookmarks
        request.includeFiles = includeFiles
        request.includeChat = includeChat
        request.includeTemplates = includeTemplates
        request.includeNotForCreation = incudeNotForCreation
        return try await read(request)
    }
    func searchLibraryObjectTypes(text: String, includeInstalledTypes: Bool,
                                  spaceId: String) async throws -> [ObjectDetails] {
        var request = Request(phase: .library, text: text, spaceID: spaceId)
        request.includeInstalledTypes = includeInstalledTypes
        return try await read(request)
    }
    func createType(name: String, pluralName: String, icon: CustomIcon?,
                    color: CustomIconColor?, spaceId: String) async throws -> ObjectType {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func deleteType(typeId: String, spaceId: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    nonisolated func addPinedType(_ type: ObjectType, spaceId: String) throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    nonisolated func removePinedType(typeId: String, spaceId: String) throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    nonisolated func getPinnedTypes(spaceId: String) throws -> [ObjectType] {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
}

actor ObjectTypeSelectorControlledWorkspace: WorkspaceServiceProtocol {
    struct Request: Sendable { let spaceID: String; let objectID: String }
    private var requests: [Request] = []
    private var pending: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var returnedCancelled: [Int: Bool] = [:]
    private var retired = false
    var requestCount: Int { requests.count }
    func request(_ index: Int) -> Request? { requests.indices.contains(index) ? requests[index] : nil }
    func wasCancelledOnReturn(_ index: Int) -> Bool? { returnedCancelled[index] }

    func installObject(spaceId: String, objectId: String) async throws -> ObjectDetails {
        guard !retired else { throw CancellationError() }
        let index = requests.count
        requests.append(Request(spaceID: spaceId, objectID: objectId))
        defer { returnedCancelled[index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { pending[index] = $0 }
    }
    func complete(_ index: Int, with details: ObjectDetails) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw ObjectTypeSelectorFixtureError.unknownRequest(index)
        }
        continuation.resume(returning: details)
    }
    func fail(_ index: Int, cancellation: Bool = false) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw ObjectTypeSelectorFixtureError.unknownRequest(index)
        }
        if cancellation { continuation.resume(throwing: CancellationError()) }
        else { continuation.resume(throwing: ObjectTypeSelectorFixtureError.originalServiceFailure) }
    }
    func retire() {
        retired = true
        let continuations = Array(pending.values)
        pending.removeAll()
        for continuation in continuations { continuation.resume(throwing: CancellationError()) }
    }
    func installObjects(spaceId: String, objectIds: [String]) async throws -> [String] {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func createSpace(name: String, iconOption: Int, accessType: SpaceAccessType, useCase: UseCase, withChat: Bool, spaceType: SpaceType) async throws -> WorkspaceCreateResponse {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func createOneToOneSpace(oneToOneIdentity: String, metadataKey: String) async throws -> String {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func workspaceOpen(spaceId: String, withChat: Bool) async throws -> AccountInfo {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func workspaceSetDetails(spaceId: String, details: [WorkspaceSetDetails]) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func workspaceExport(spaceId: String, path: String) async throws -> String {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func deleteSpace(spaceId: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func inviteView(cid: String, key: String) async throws -> SpaceInviteView {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func join(spaceId: String, cid: String, key: String, networkId: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func joinCancel(spaceId: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func generateInvite(spaceId: String, inviteType: InviteType?, permissions: InvitePermissions?, shareWithinSpace: Bool) async throws -> SpaceInvite {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func changeInvite(spaceId: String, permissions: InvitePermissions) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func revokeInvite(spaceId: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func stopSharing(spaceId: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func makeSharable(spaceId: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func getCurrentInvite(spaceId: String) async throws -> SpaceInvite {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func requestApprove(spaceId: String, identity: String, permissions: ParticipantPermissions) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func requestDecline(spaceId: String, identity: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func participantPermissionsChange(spaceId: String, identity: String, permissions: ParticipantPermissions) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func participantRemove(spaceId: String, identity: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func participantsAdd(spaceId: String, identities: [String], permissions: ParticipantPermissions) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func leaveApprove(spaceId: String, identity: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func pushNotificationSetSpaceMode(spaceId: String, mode: SpacePushNotificationsMode) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func pushNotificationResetIds(spaceId: String, chatIds: [String]) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func pushNotificationSetChatMode(spaceId: String, chatIds: [String], mode: SpacePushNotificationsMode) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func setHomepage(spaceId: String, homepage: String) async throws {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
}

final class ObjectTypeSelectorControlledProvider: ObjectTypeProviderProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private let defaultType: ObjectType
    private var failDefault = false
    private var reads: [String] = []
    private let types: [ObjectType]
    init(defaultType: ObjectType, types: [ObjectType] = []) {
        self.defaultType = defaultType
        self.types = types
    }

    var syncPublisher: AnyPublisher<Void, Never> { Empty().eraseToAnyPublisher() }
    var defaultReadSpaces: [String] {
        lock.lock()
        defer { lock.unlock() }
        return reads
    }
    func setDefaultFailure(_ value: Bool) {
        lock.lock()
        defer { lock.unlock() }
        failDefault = value
    }
    func defaultObjectType(spaceId: String) throws -> ObjectType {
        lock.lock()
        defer { lock.unlock() }
        reads.append(spaceId)
        if failDefault { throw ObjectTypeSelectorFixtureError.originalServiceFailure }
        return defaultType
    }
    func setDefaultObjectType(type: ObjectType, spaceId: String, route: AnalyticsDefaultObjectTypeChangeRoute) {
        XCTFail("Unexpected default-type mutation")
    }
    func defaultObjectTypePublisher(spaceId: String) -> AnyPublisher<ObjectType, Never> {
        Just(defaultType).eraseToAnyPublisher()
    }
    func objectType(id: String) throws -> ObjectType { throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod }
    func objectType(recommendedLayout: DetailsLayout, spaceId: String) throws -> ObjectType {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func objectType(uniqueKey: ObjectTypeUniqueKey, spaceId: String) throws -> ObjectType {
        throw ObjectTypeSelectorFixtureError.unexpectedServiceMethod
    }
    func objectTypes(spaceId: String) -> [ObjectType] { types }
    func deletedObjectType(id: String) -> ObjectType {
        XCTFail("Unexpected deleted type lookup")
        return defaultType
    }
    func startSubscription(spaceId: String) async { XCTFail("Unexpected type subscription") }
    func stopSubscription() async { XCTFail("Unexpected type subscription stop") }
    func prepareData(spaceId: String) async { XCTFail("Unexpected type preparation") }
}

final class ObjectTypeSelectorControlledParticipants: ParticipantsStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private let stream = AsyncToManyStream<[Participant]>()
    private let spaceID: String
    private var values: [Participant] = []
    init(spaceID: String, editable: Bool) {
        self.spaceID = spaceID
        setEditable(editable)
    }
    var participants: [Participant] {
        lock.lock()
        defer { lock.unlock() }
        return values
    }
    var participantsSequence: AnyAsyncSequence<[Participant]> { stream.eraseToAnyAsyncSequence() }
    func setEditable(_ editable: Bool) {
        set([Participant(id: "participant", localName: "Fixture", globalName: "", icon: nil,
                         status: .active, permission: editable ? .writer : .reader,
                         identity: "fixture-account", identityProfileLink: "",
                         spaceId: spaceID, type: "participant")])
    }
    func removeParticipant() { set([]) }
    private func set(_ value: [Participant]) {
        lock.lock()
        values = value
        lock.unlock()
        stream.send(value)
    }
    func finish() { stream.finish() }
    func startSubscription() async { XCTFail("Unexpected participant producer start") }
    func stopSubscription() async { XCTFail("Unexpected participant producer stop") }
}

final class ObjectTypeSelectorControlledSpaces: SpaceViewsStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private let spaceID: String
    private var view: SpaceView
    init(spaceID: String) {
        self.spaceID = spaceID
        view = SpaceView(details: ObjectDetails(id: "space-view", values: [
            BundledPropertyKey.targetSpaceId.rawValue: spaceID.protobufValue,
            BundledPropertyKey.spaceType.rawValue: SpaceType.regular.rawValue.protobufValue
        ]))
    }
    func setOneToOne(_ enabled: Bool) {
        lock.lock()
        defer { lock.unlock() }
        view = SpaceView(details: ObjectDetails(id: "space-view", values: [
            BundledPropertyKey.targetSpaceId.rawValue: spaceID.protobufValue,
            BundledPropertyKey.spaceType.rawValue: (enabled ? SpaceType.oneToOne : .regular).rawValue.protobufValue
        ]))
    }
    var allSpaceViews: [SpaceView] {
        lock.lock()
        defer { lock.unlock() }
        return [view]
    }
    var allSpaceViewsPublisher: AnyPublisher<[SpaceView], Never> { Just(allSpaceViews).eraseToAnyPublisher() }
    func spaceView(spaceViewId: String) -> SpaceView? { allSpaceViews.first { $0.id == spaceViewId } }
    func spaceView(spaceId: String) -> SpaceView? { allSpaceViews.first { $0.targetSpaceId == spaceId } }
    func spaceInfo(spaceId: String) -> AccountInfo? { nil }
    func addSpaceInfo(spaceId: String, info: AccountInfo) { XCTFail("Unexpected Space producer mutation") }
    func startSubscription() async { XCTFail("Unexpected Space producer start") }
    func stopSubscription() async { XCTFail("Unexpected Space producer stop") }
}

final class ObjectTypeSelectorControlledPasteboard: PasteboardHelperProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var slots = false
    private var permissionReads = 0
    func setSlots(_ value: Bool) {
        lock.lock()
        defer { lock.unlock() }
        slots = value
    }
    var emptyReadCount: Int {
        lock.lock()
        defer { lock.unlock() }
        return permissionReads
    }
    var hasSlots: Bool {
        lock.lock()
        defer { lock.unlock() }
        return slots
    }
    var isPasteboardEmpty: Bool {
        lock.lock()
        defer { lock.unlock() }
        permissionReads += 1
        return !slots
    }
    var pasteboardContent: PasteboardContent? { nil }
    var numberOfItems: Int { hasSlots ? 1 : 0 }
    var hasValidURL: Bool { false }
    var hasStrings: Bool { false }
    func obtainString() -> String? { nil }
    func obtainAttributedString() -> NSAttributedString? { nil }
    func obtainUrl() -> AnytypeURL? { nil }
    func obtainBlocksSlots() -> [String]? { nil }
    func obtainHTMLSlot() -> String? { nil }
    func obtainTextSlot() -> String? { nil }
    func obtainUrlSlot() -> URL? { nil }
    func obtainFileSlots() -> [NSItemProvider] { [] }
    func obtainAllItems() -> [[String: Any]] { [] }
    func setItems(textSlot: String?, htmlSlot: String?, blocksSlots: [String]?) {
        XCTFail("Unexpected system pasteboard write")
    }
    func pasteboardChangePublisher() -> AnyPublisher<Void, Never> { Empty().eraseToAnyPublisher() }
}
