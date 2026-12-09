import Foundation
import XCTest
import Services
@testable import Anytype

/// Component coverage of the ORIGINAL create/edit VMs and TypesService boundary.
/// The controlled service supplies completion order and errors only. The same
/// fixture compiles against the original baseline APIs and the candidate.
/// Original App hosting, sheet dismissal, rendering, RPC and devices have
/// separate acceptance; this is not an alternate App or native service.
@MainActor
final class ObjectTypeCreationSubmissionTests: XCTestCase {

    func testOriginalServiceArgumentsAndSuccessfulCompletionStayExact() async throws {
        try await withFixture { fixture in
            let draft = fixture.draft("סוּג e\u{0301} 😀", plural: "סוגים <&>", icon: .book, color: .blue)
            let attempt = fixture.submit(draft)
            let request = try await fixture.waitForRequest(0)
            XCTAssertEqual(request.name, draft.singularName)
            XCTAssertEqual(request.pluralName, draft.pluralName)
            XCTAssertEqual(request.icon, .book)
            XCTAssertEqual(request.color, .blue)
            XCTAssertEqual(request.spaceID, fixture.spaceID)
            XCTAssertTrue(fixture.completions.isEmpty)

            let type = fixture.type("created")
            try await fixture.service.complete(0, with: type)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.completions.map(\.type), [type])
            XCTAssertEqual(fixture.completions.map(\.owner), ["primary"])
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testRepeatedSubmissionWhilePendingCreatesOnlyOneOriginalRequest() async throws {
        try await withFixture { fixture in
            let first = fixture.submit(fixture.draft("first", plural: "first plural"))
            _ = try await fixture.waitForRequest(0)
            let duplicate = fixture.submit(fixture.draft("must not replace", plural: "other plural"))
            // A rejected submission has no child task. A baseline duplicate
            // remains pending and fails this finite completion boundary.
            try await fixture.waitForAttempt(duplicate)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertEqual(fixture.model().info.singularName, "first")

            let type = fixture.type("only")
            try await fixture.service.complete(0, with: type)
            try await fixture.waitForAttempt(first)
            XCTAssertEqual(fixture.completions.map(\.type), [type])
        }
    }

    func testSuccessfulFormCannotSubmitAnotherType() async throws {
        try await withFixture { fixture in
            let first = fixture.submit(fixture.draft("created", plural: "created plural"))
            _ = try await fixture.waitForRequest(0)
            try await fixture.service.complete(0, with: fixture.type("first"))
            try await fixture.waitForAttempt(first)

            let second = fixture.submit(fixture.draft("duplicate after success", plural: "duplicates"))
            try await fixture.waitForAttempt(second)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertEqual(fixture.completions.count, 1)
        }
    }

    func testSuccessfulCompletionReentryCannotCreateADuplicateType() async throws {
        try await withFixture { fixture in
            var reentrant: Int?
            fixture.onCompletion = { [weak fixture] _ in
                guard let fixture else { return }
                reentrant = fixture.submit(fixture.draft("reentrant", plural: "reentrant"))
            }
            let first = fixture.submit(fixture.draft("first", plural: "first"))
            _ = try await fixture.waitForRequest(0)
            try await fixture.service.complete(0, with: fixture.type("first"))
            try await fixture.waitForAttempt(first)
            try await fixture.waitForAttempt(try XCTUnwrap(reentrant))
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertEqual(fixture.completions.count, 1)
        }
    }

    func testFailedCreationRetainsTheEntireDraftWithoutAutomaticRetry() async throws {
        try await withFixture { fixture in
            let draft = fixture.draft("טיוטה e\u{0301}", plural: "טיוטות", icon: .library, color: .purple)
            let attempt = fixture.submit(draft)
            _ = try await fixture.waitForRequest(0)
            try await fixture.service.fail(0)
            try await fixture.waitForAttempt(attempt)

            XCTAssertEqual(fixture.model().info, draft)
            XCTAssertTrue(fixture.completions.isEmpty)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testExplicitRetryUsesTheEditedDraftAndCompletesOnlyOnce() async throws {
        try await withFixture { fixture in
            let first = fixture.submit(fixture.draft("first", plural: "first plural", icon: .book, color: .red))
            _ = try await fixture.waitForRequest(0)
            try await fixture.service.fail(0)
            try await fixture.waitForAttempt(first)

            let retryDraft = fixture.draft("ניסיון נוסף", plural: "ניסיונות", icon: .journal, color: .green)
            let retry = fixture.submit(retryDraft)
            let request = try await fixture.waitForRequest(1)
            XCTAssertEqual(request.name, retryDraft.singularName)
            XCTAssertEqual(request.pluralName, retryDraft.pluralName)
            XCTAssertEqual(request.icon, retryDraft.icon)
            XCTAssertEqual(request.color, retryDraft.color)
            XCTAssertEqual(request.spaceID, fixture.spaceID)
            XCTAssertTrue(fixture.completions.isEmpty)

            let result = fixture.type("retry")
            try await fixture.service.complete(1, with: result)
            try await fixture.waitForAttempt(retry)
            XCTAssertEqual(fixture.model().info, retryDraft)
            XCTAssertEqual(fixture.completions.map(\.type), [result])
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 2)
        }
    }

    func testServiceCancellationDoesNotCompleteAndAllowsExplicitRetry() async throws {
        try await withFixture { fixture in
            let draft = fixture.draft("retry cancellation", plural: "retries")
            let cancelled = fixture.submit(draft)
            _ = try await fixture.waitForRequest(0)
            try await fixture.service.cancelResponse(0)
            try await fixture.waitForAttempt(cancelled)
            XCTAssertTrue(fixture.completions.isEmpty)

            let retry = fixture.submit(draft)
            _ = try await fixture.waitForRequest(1)
            let result = fixture.type("after-cancellation")
            try await fixture.service.complete(1, with: result)
            try await fixture.waitForAttempt(retry)
            XCTAssertEqual(fixture.completions.map(\.type), [result])
        }
    }

    func testOwnerReleasedBeforeTaskEntryDoesNotStartTheOriginalService() async throws {
        try await withFixture { fixture in
            weak var owner = fixture.model()
            let attempt = fixture.submit(fixture.draft("not submitted", plural: "not submitted"))
            // No actor suspension has occurred since onCreate. This releases
            // the original owner before the queued creation task first enters.
            fixture.release("primary")
            XCTAssertNil(owner)
            try await fixture.waitForAttempt(attempt)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testReleasedOwnerCancelsItsPendingRequestAndRejectsLateSuccess() async throws {
        try await withFixture { fixture in
            weak var owner = fixture.model()
            let attempt = fixture.submit(fixture.draft("old", plural: "old"))
            _ = try await fixture.waitForRequest(0)
            fixture.release("primary")
            XCTAssertNil(owner)

            // A real boundary may deliver success after cancellation. The
            // controlled service deliberately does so to exercise publication.
            try await fixture.service.complete(0, with: fixture.type("late"))
            try await fixture.waitForAttempt(attempt)
            let wasCancelled = await fixture.service.wasCancelledOnReturn(0)
            XCTAssertEqual(wasCancelled, true)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testReleasedOwnerRejectsLateFailureWithoutBeingRetained() async throws {
        try await withFixture { fixture in
            weak var owner = fixture.model()
            let attempt = fixture.submit(fixture.draft("old failure", plural: "old failures"))
            _ = try await fixture.waitForRequest(0)
            fixture.release("primary")
            XCTAssertNil(owner)

            try await fixture.service.fail(0)
            try await fixture.waitForAttempt(attempt)
            let wasCancelled = await fixture.service.wasCancelledOnReturn(0)
            XCTAssertEqual(wasCancelled, true)
            XCTAssertTrue(fixture.completions.isEmpty)
        }
    }

    func testOldLifetimeCannotPublishIntoAReplacementForm() async throws {
        try await withFixture { fixture in
            let old = fixture.submit(fixture.draft("same draft", plural: "same drafts"))
            _ = try await fixture.waitForRequest(0)
            fixture.release("primary")
            fixture.addOwner("replacement")

            let current = fixture.submit(fixture.draft("same draft", plural: "same drafts"), owner: "replacement")
            _ = try await fixture.waitForRequest(1)
            let result = fixture.type("current")
            try await fixture.service.complete(1, with: result)
            try await fixture.waitForAttempt(current)
            try await fixture.service.complete(0, with: fixture.type("old"))
            try await fixture.waitForAttempt(old)

            XCTAssertEqual(fixture.completions.map(\.owner), ["replacement"])
            XCTAssertEqual(fixture.completions.map(\.type), [result])
            let oldCancelled = await fixture.service.wasCancelledOnReturn(0)
            let currentCancelled = await fixture.service.wasCancelledOnReturn(1)
            XCTAssertEqual(oldCancelled, true)
            XCTAssertEqual(currentCancelled, false)
        }
    }

    func testIndependentFormsDoNotRetireEachOthersOriginalRequests() async throws {
        try await withFixture { fixture in
            fixture.addOwner("other")
            let draft = fixture.draft("same", plural: "same")
            let first = fixture.submit(draft)
            _ = try await fixture.waitForRequest(0)
            let other = fixture.submit(draft, owner: "other")
            _ = try await fixture.waitForRequest(1)

            let secondResult = fixture.type("other")
            try await fixture.service.complete(1, with: secondResult)
            try await fixture.waitForAttempt(other)
            let firstResult = fixture.type("primary")
            try await fixture.service.complete(0, with: firstResult)
            try await fixture.waitForAttempt(first)
            XCTAssertEqual(fixture.completions.map(\.owner), ["other", "primary"])
            XCTAssertEqual(fixture.completions.map(\.type), [secondResult, firstResult])
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 2)
        }
    }

    func testOriginalEditCallbackPreservesEveryFieldAndStaysSynchronous() async throws {
        try await withFixture { fixture in
            let info = ObjectTypeInfo(singularName: "edit", pluralName: "edits",
                                      icon: .book, color: .blue, mode: .edit)
            var received: [ObjectTypeInfo] = []
            let model = ObjectTypeInfoViewModel(info: info) { received.append($0) }
            model.name = "עריכה"
            model.pluralName = "עריכות"
            model.onSaveTap()
            XCTAssertEqual(received, [
                ObjectTypeInfo(singularName: "עריכה", pluralName: "עריכות",
                               icon: .book, color: .blue, mode: .edit)
            ])
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testOriginalNameValidationAndUserPluralArePreserved() async throws {
        try await withFixture { fixture in
            let model = ObjectTypeInfoViewModel(info: fixture.draft("old", plural: "old")) { _ in }
            model.name = "new"
            model.onNameChange(old: "old", new: "new")
            XCTAssertEqual(model.pluralName, "new")
            model.pluralName = "צורת רבים נפרדת"
            model.name = "שֵׁם"
            model.onNameChange(old: "new", new: "שֵׁם")
            XCTAssertEqual(model.pluralName, "צורת רבים נפרדת")
            XCTAssertTrue(model.isCreateButtonEnabled)
            model.name = " \n\t"
            XCTAssertFalse(model.isCreateButtonEnabled)
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testOriginalIconSelectionAndRemovalPreserveTheInfoPayload() async throws {
        try await withFixture { fixture in
            var saved: [ObjectTypeInfo] = []
            let model = ObjectTypeInfoViewModel(info: fixture.draft("icon", plural: "icons")) { saved.append($0) }
            XCTAssertFalse(model.isRemoveIconButtonAvailable)
            model.onIconSelect(icon: .library, color: .green)
            XCTAssertTrue(model.isRemoveIconButtonAvailable)
            model.onSaveTap()
            XCTAssertEqual(saved.last?.icon, .library)
            XCTAssertEqual(saved.last?.color, .green)
            model.onIconDelete()
            XCTAssertFalse(model.isRemoveIconButtonAvailable)
            model.onSaveTap()
            XCTAssertNil(saved.last?.icon)
            XCTAssertNil(saved.last?.color)
            XCTAssertEqual(saved.map(\.singularName), ["icon", "icon"])
            let count = await fixture.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    private func withFixture(
        _ body: @MainActor (ObjectTypeSubmissionFixture) async throws -> Void
    ) async throws {
        let fixture = ObjectTypeSubmissionFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original submission cleanup failed: \(error)") }
            throw error
        }
    }
}

private enum ObjectTypeSubmissionFixtureError: Error {
    case requestTimeout(Int)
    case completionTimeout(Int)
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
    case unexpectedServiceMethod
}

/// Task-local lifetime records the completion of the ORIGINAL unstructured
/// onCreate task without changing its signature or inspecting private VM state.
/// Only a separate completion flag is retained by the fixture. The token is
/// retained by the original Task inheritance, then released on completion.
/// This also makes all fixture waits and cleanup finite on the old baseline.
private enum ObjectTypeSubmissionTaskScope {
    @TaskLocal static var lifetime: ObjectTypeSubmissionLifetime?
}

private final class ObjectTypeSubmissionLifetime: Sendable {
    private let completion: ObjectTypeSubmissionCompletion
    init(_ completion: ObjectTypeSubmissionCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class ObjectTypeSubmissionCompletion: @unchecked Sendable {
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
private final class ObjectTypeSubmissionFixture {
    struct Completion {
        let owner: String
        let type: ObjectType
    }

    let spaceID = "original-type-submission-" + UUID().uuidString
    let service: ObjectTypeSubmissionControlledService
    var completions: [Completion] = []
    var onCompletion: ((Completion) -> Void)?

    private var owners: [String: CreateObjectTypeViewModel] = [:]
    private var attempts: [ObjectTypeSubmissionCompletion] = []
    private var closed = false

    init() {
        let service = ObjectTypeSubmissionControlledService()
        self.service = service
        // Preserve the existing Factory registrations AND shared cache.
        Container.shared.manager.push()
        Container.shared.typesService.register { service }
        addOwner("primary")
    }

    func addOwner(_ name: String) {
        precondition(owners[name] == nil && !closed)
        owners[name] = CreateObjectTypeViewModel(
            data: CreateObjectTypeData(spaceId: spaceID, name: "initial", route: .screenObjectTypes)
        ) { [weak self] type in
            guard let self else { return }
            let completion = Completion(owner: name, type: type)
            self.completions.append(completion)
            self.onCompletion?(completion)
        }
    }

    func model(_ owner: String = "primary") -> CreateObjectTypeViewModel {
        precondition(!closed)
        return owners[owner]!
    }

    func release(_ owner: String) {
        owners.removeValue(forKey: owner)
    }

    func submit(_ info: ObjectTypeInfo, owner: String = "primary") -> Int {
        precondition(!closed)
        let index = attempts.count
        let completion = ObjectTypeSubmissionCompletion()
        attempts.append(completion)
        ObjectTypeSubmissionTaskScope.$lifetime.withValue(ObjectTypeSubmissionLifetime(completion)) {
            model(owner).onCreate(info: info)
        }
        return index
    }

    func draft(_ name: String, plural: String, icon: CustomIcon? = nil,
               color: CustomIconColor? = nil) -> ObjectTypeInfo {
        ObjectTypeInfo(singularName: name, pluralName: plural, icon: icon, color: color, mode: .create)
    }

    func type(_ suffix: String) -> ObjectType {
        ObjectType(details: ObjectDetails(id: spaceID + "-" + suffix, values: [
            BundledPropertyKey.name.rawValue: ("type " + suffix).protobufValue,
            BundledPropertyKey.pluralName.rawValue: ("types " + suffix).protobufValue,
            BundledPropertyKey.spaceId.rawValue: spaceID.protobufValue
        ]))
    }

    func waitForRequest(_ index: Int) async throws -> ObjectTypeSubmissionControlledService.Request {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let request = await service.request(index) { return request }
            guard clock.now < deadline else { throw ObjectTypeSubmissionFixtureError.requestTimeout(index) }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !attempts[index].isFinished {
            guard clock.now < deadline else { throw ObjectTypeSubmissionFixtureError.completionTimeout(index) }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func close() async throws {
        guard !closed else { return }
        closed = true
        defer { Container.shared.manager.pop() }
        onCompletion = nil
        owners.removeAll()
        await service.retire()
        for index in attempts.indices { try await waitForAttempt(index) }
    }
}

/// The ORIGINAL TypesServiceProtocol boundary is the only controlled service.
/// It intentionally returns late success/failure even if the caller is cancelled.
private actor ObjectTypeSubmissionControlledService: TypesServiceProtocol {
    struct Request: Sendable {
        let name: String
        let pluralName: String
        let icon: CustomIcon?
        let color: CustomIconColor?
        let spaceID: String
    }

    private var requests: [Request] = []
    private var pending: [Int: CheckedContinuation<ObjectType, Error>] = [:]
    private var returnedCancelled: [Int: Bool] = [:]
    private var retired = false

    var requestCount: Int { requests.count }

    func createType(name: String, pluralName: String, icon: CustomIcon?,
                    color: CustomIconColor?, spaceId: String) async throws -> ObjectType {
        guard !retired else { throw CancellationError() }
        let index = requests.count
        requests.append(Request(name: name, pluralName: pluralName, icon: icon, color: color, spaceID: spaceId))
        defer { returnedCancelled[index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { continuation in
            pending[index] = continuation
        }
    }

    func request(_ index: Int) -> Request? {
        requests.indices.contains(index) ? requests[index] : nil
    }

    func wasCancelledOnReturn(_ index: Int) -> Bool? { returnedCancelled[index] }

    func complete(_ index: Int, with type: ObjectType) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw ObjectTypeSubmissionFixtureError.unknownOrCompletedRequest(index)
        }
        continuation.resume(returning: type)
    }

    func fail(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw ObjectTypeSubmissionFixtureError.unknownOrCompletedRequest(index)
        }
        continuation.resume(throwing: ObjectTypeSubmissionFixtureError.originalServiceFailure)
    }

    func cancelResponse(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw ObjectTypeSubmissionFixtureError.unknownOrCompletedRequest(index)
        }
        continuation.resume(throwing: CancellationError())
    }

    func retire() {
        retired = true
        let continuations = Array(pending.values)
        pending.removeAll()
        for continuation in continuations { continuation.resume(throwing: CancellationError()) }
    }

    func deleteType(typeId: String, spaceId: String) async throws {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
    func searchObjectTypes(text: String, includePins: Bool, includeLists: Bool, includeBookmarks: Bool,
                           includeFiles: Bool, includeChat: Bool, includeTemplates: Bool,
                           incudeNotForCreation: Bool, spaceId: String) async throws -> [ObjectDetails] {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
    func searchListTypes(text: String, includePins: Bool, spaceId: String) async throws -> [ObjectType] {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
    func searchLibraryObjectTypes(text: String, includeInstalledTypes: Bool,
                                  spaceId: String) async throws -> [ObjectDetails] {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
    func searchPinnedTypes(text: String, spaceId: String) async throws -> [ObjectType] {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
    nonisolated func addPinedType(_ type: ObjectType, spaceId: String) throws {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
    nonisolated func removePinedType(typeId: String, spaceId: String) throws {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
    nonisolated func getPinnedTypes(spaceId: String) throws -> [ObjectType] {
        throw ObjectTypeSubmissionFixtureError.unexpectedServiceMethod
    }
}
