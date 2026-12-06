import XCTest
import Foundation
import Combine
import PhotosUI
import SwiftUI
import UniformTypeIdentifiers
import Services

#if canImport(OriginalChatPreloadValidation)
@testable import OriginalChatPreloadValidation
#else
@testable import Anytype
#endif

/// These are original consumer tests. Protocol replies below are controlled
/// unit boundaries, not middleware acknowledgements or a preload-ID contract.
@MainActor
final class ChatAttachmentStatePreloadTests: XCTestCase {
    func testCurrentRequestKeepsExactMemberAndPublishesItsOwnPreload() async throws {
        try await withFixture { fixture in
            let file = try fixture.makeFile("מקור.txt", bytes: Data("שָׁלוֹם 👩🏽‍💻".utf8))
            let object = fixture.binary(file)
            fixture.state.addLinkedObject(object)
            let task = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.setLinkedObjects([object])
            XCTAssertFalse(task.isCancelled)
            fixture.trace.complete(0, .success("current-preload"))
            guard await fixture.join(task, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "current-preload")
            XCTAssertEqual(fixture.state.linkedObjects.first?.fileData, file)
            XCTAssertEqual(fixture.trace.calls.first?.bytes, try Data(contentsOf: URL(fileURLWithPath: file.path)))
            XCTAssertEqual(fixture.trace.calls.first?.spaceID, fixture.spaceID)
            XCTAssertEqual(fixture.trace.calls.first?.createdInContext, "")
            XCTAssertEqual(fixture.trace.calls.first?.createdInContextRef, "")
            XCTAssertTrue(fixture.trace.discards.isEmpty)
        }
    }

    func testLateSuccessAfterRemoveAndReaddCannotPublishOrCancelReplacement() async throws {
        try await withFixture { fixture in
            let object = fixture.binary(try fixture.makeFile("same.txt", bytes: Data([0, 1, 2, 255])))
            fixture.state.addLinkedObject(object)
            let oldTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.removeLinkedObject(with: object.id)
            fixture.state.addLinkedObject(object)
            let currentTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(1, test: self) else { return }

            fixture.trace.complete(0, .success("retired-preload"))
            guard await fixture.join(oldTask, test: self) else { return }
            XCTAssertNil(fixture.state.linkedObjects.first?.preloadFileId)
            XCTAssertFalse(currentTask.isCancelled)
            XCTAssertTrue(fixture.trace.discards.isEmpty, "An opaque late ID has no proven automatic discard authority.")

            fixture.trace.complete(1, .success("replacement-preload"))
            guard await fixture.join(currentTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "replacement-preload")
            XCTAssertEqual(fixture.state.linkedObjects.first?.fileData, object.fileData)
        }
    }

    func testLateFailureCannotRemoveOrCancelTheReplacementTask() async throws {
        try await withFixture { fixture in
            let object = fixture.binary(try fixture.makeFile("late-error.txt", bytes: Data("original bytes".utf8)))
            fixture.state.addLinkedObject(object)
            let oldTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.updateLinkedObject(at: 0, with: object)
            let currentTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(1, test: self) else { return }

            fixture.trace.complete(0, .failure(PreloadFixtureError.expectedFailure))
            guard await fixture.join(oldTask, test: self) else { return }
            XCTAssertFalse(currentTask.isCancelled)
            XCTAssertEqual(try fixture.currentTaskIDs(), [object.id])
            XCTAssertNil(fixture.state.linkedObjects.first?.preloadFileId)

            fixture.trace.complete(1, .success("current-after-error"))
            guard await fixture.join(currentTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "current-after-error")
            XCTAssertTrue(fixture.trace.discards.isEmpty)
        }
    }

    func testClearRetiresOldRequestBeforeTheSameAttachmentIsAddedAgain() async throws {
        try await withFixture { fixture in
            let object = fixture.binary(try fixture.makeFile("clear.txt", bytes: Data("clear/readd".utf8)))
            fixture.state.addLinkedObject(object)
            let oldTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.clearState()
            XCTAssertTrue(oldTask.isCancelled)
            XCTAssertTrue(fixture.state.linkedObjects.isEmpty)

            fixture.state.addLinkedObject(object)
            let currentTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(1, test: self) else { return }
            fixture.trace.complete(0, .success("cleared-result"))
            guard await fixture.join(oldTask, test: self) else { return }
            XCTAssertFalse(currentTask.isCancelled)
            XCTAssertNil(fixture.state.linkedObjects.first?.preloadFileId)
            fixture.trace.complete(1, .success("new-result"))
            guard await fixture.join(currentTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "new-result")
        }
    }

    func testSamePhotoIdentityWithDifferentOriginalFileRetiresOldMembership() async throws {
        try await withFixture { fixture in
            let first = try fixture.makeFile("first.png", bytes: Data([1, 2, 3]))
            let second = try fixture.makeFile("second.png", bytes: Data([9, 8, 7, 6]))
            let firstObject = ChatLinkedObject.localPhotosFile(ChatLocalPhotosFile(
                data: ChatLocalBinaryFile(data: first), photosPickerItemHash: 7021))
            let replacement = ChatLinkedObject.localPhotosFile(ChatLocalPhotosFile(
                data: ChatLocalBinaryFile(data: second), photosPickerItemHash: 7021))
            fixture.state.addLinkedObject(firstObject)
            let oldTask = try fixture.captureTask(for: firstObject.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.setLinkedObjects([replacement])
            XCTAssertTrue(oldTask.isCancelled)
            fixture.trace.complete(0, .success("first-file-preload"))
            guard await fixture.join(oldTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects, [replacement])
            XCTAssertNil(fixture.state.linkedObjects.first?.preloadFileId)
            XCTAssertEqual(fixture.state.linkedObjects.first?.fileData, second)
            XCTAssertEqual(try Data(contentsOf: URL(fileURLWithPath: second.path)), Data([9, 8, 7, 6]))
            XCTAssertEqual(fixture.trace.calls.count, 1, "setLinkedObjects must not invent a new preload.")
            XCTAssertTrue(fixture.trace.discards.isEmpty)
        }
    }

    func testSynchronousPublisherReplacementKeepsItsActualNewTask() async throws {
        try await withFixture { fixture in
            let object = fixture.binary(try fixture.makeFile("reentrant.txt", bytes: Data("same source".utf8)))
            fixture.state.addLinkedObject(object)
            let oldTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            var replacementTask: Task<Void, Never>?
            var didReplace = false
            let subscription = fixture.state.linkedObjectsPublisher.sink { [weak fixture] objects in
                MainActor.assumeIsolated {
                    guard let fixture, !didReplace,
                          objects.first?.preloadFileId == "first-published" else { return }
                    didReplace = true
                    fixture.state.updateLinkedObject(at: 0, with: object)
                    replacementTask = try? fixture.captureTask(for: object.id)
                    XCTAssertNotNil(replacementTask)
                }
            }
            fixture.observations.append(subscription)
            fixture.trace.complete(0, .success("first-published"))
            guard await fixture.join(oldTask, test: self) else { return }
            let currentTask = try XCTUnwrap(replacementTask)
            XCTAssertTrue(didReplace)
            XCTAssertFalse(currentTask.isCancelled)
            guard await fixture.waitForCall(1, test: self) else { return }
            fixture.trace.complete(1, .success("second-published"))
            guard await fixture.join(currentTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "second-published")
        }
    }

    func testOlderCompletionAfterNewSuccessCannotReplaceTheAcceptedState() async throws {
        try await withFixture { fixture in
            let object = fixture.binary(try fixture.makeFile("ordered.txt", bytes: Data("ordered".utf8)))
            fixture.state.addLinkedObject(object)
            let oldTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.updateLinkedObject(at: 0, with: object)
            let currentTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(1, test: self) else { return }
            fixture.trace.complete(1, .success("new-accepted"))
            guard await fixture.join(currentTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "new-accepted")
            fixture.trace.complete(0, .success("old-late"))
            guard await fixture.join(oldTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "new-accepted")
            XCTAssertTrue(try fixture.currentTaskIDs().isEmpty)
            XCTAssertTrue(fixture.trace.discards.isEmpty)
        }
    }

    func testEqualOpaqueRepliesAreNotAutomaticallyDiscardedAndExplicitRemoveStillWorks() async throws {
        try await withFixture { fixture in
            let object = fixture.binary(try fixture.makeFile("opaque.txt", bytes: Data("opaque ownership".utf8)))
            fixture.state.addLinkedObject(object)
            let oldTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.updateLinkedObject(at: 0, with: object)
            let currentTask = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(1, test: self) else { return }
            fixture.trace.complete(1, .success("opaque-shared-id"))
            guard await fixture.join(currentTask, test: self) else { return }
            fixture.trace.complete(0, .success("opaque-shared-id"))
            guard await fixture.join(oldTask, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects.first?.preloadFileId, "opaque-shared-id")
            XCTAssertTrue(fixture.trace.discards.isEmpty, "The response ID is not a unique ownership token.")
            fixture.state.removeLinkedObject(with: object.id)
            await self.fulfillment(of: [fixture.trace.firstDiscard], timeout: 5)
            XCTAssertEqual(fixture.trace.discards.map(\.fileID), ["opaque-shared-id"])
            XCTAssertEqual(fixture.trace.discards.map(\.spaceID), [fixture.spaceID])
            XCTAssertTrue(fixture.state.linkedObjects.isEmpty)
            XCTAssertEqual(try Data(contentsOf: URL(fileURLWithPath: try XCTUnwrap(object.fileData).path)), Data("opaque ownership".utf8))
        }
    }

    func testCanceledRequestBeforeItsActorTurnDoesNotStartThePreload() async throws {
        try await withFixture { fixture in
            fixture.trace.automaticReply = .success("must-not-start")
            let object = fixture.binary(try fixture.makeFile("before-start.txt", bytes: Data([42])))
            fixture.state.addLinkedObject(object)
            let task = try fixture.captureTask(for: object.id)
            // No suspension occurs between registration and original clear.
            fixture.state.clearState()
            XCTAssertTrue(task.isCancelled)
            guard await fixture.join(task, test: self) else { return }
            XCTAssertTrue(fixture.trace.calls.isEmpty)
            XCTAssertTrue(fixture.state.linkedObjects.isEmpty)
            XCTAssertTrue(fixture.trace.discards.isEmpty)
        }
    }

    func testAmbiguousDuplicateIdentityCannotReceiveTheOldPreload() async throws {
        try await withFixture { fixture in
            let object = fixture.binary(try fixture.makeFile("duplicate.txt", bytes: Data("unchanged".utf8)))
            fixture.state.addLinkedObject(object)
            let task = try fixture.captureTask(for: object.id)
            guard await fixture.waitForCall(0, test: self) else { return }
            fixture.state.setLinkedObjects([object, object])
            fixture.trace.complete(0, .success("ambiguous-result"))
            guard await fixture.join(task, test: self) else { return }
            XCTAssertEqual(fixture.state.linkedObjects, [object, object])
            XCTAssertTrue(fixture.state.linkedObjects.allSatisfy { $0.preloadFileId == nil })
            XCTAssertTrue(fixture.trace.discards.isEmpty)
        }
    }

    private func withFixture(_ operation: (PreloadFixture) async throws -> Void) async throws {
        let fixture = try PreloadFixture()
        do {
            try await operation(fixture)
        } catch {
            await fixture.close(test: self)
            throw error
        }
        await fixture.close(test: self)
    }
}

private enum PreloadFixtureError: Error {
    case expectedFailure
    case unexpectedMethod
    case missingTaskWitness
}

private final class PreloadCompletionFlag: @unchecked Sendable {
    private let lock = NSLock()
    private var completed = false
    var value: Bool { lock.lock(); defer { lock.unlock() }; return completed }
    func finish() { lock.lock(); completed = true; lock.unlock() }
}

/// A real protocol call's gate deliberately ignores cancellation. It models
/// already-admitted work returning late without claiming an actual RPC result.
private final class PreloadReply: @unchecked Sendable {
    private let lock = NSLock()
    private var continuation: CheckedContinuation<String, Error>?
    private var result: Result<String, Error>?

    func value() async throws -> String {
        try await withCheckedThrowingContinuation { continuation in
            lock.lock()
            let resolved = result
            if resolved == nil { self.continuation = continuation }
            lock.unlock()
            if let resolved { continuation.resume(with: resolved) }
        }
    }

    func complete(_ result: Result<String, Error>) {
        lock.lock()
        guard self.result == nil else { lock.unlock(); return }
        self.result = result
        let continuation = continuation
        self.continuation = nil
        lock.unlock()
        continuation?.resume(with: result)
    }
}

private final class PreloadTrace: @unchecked Sendable {
    struct Call {
        let data: FileData
        let bytes: Data
        let spaceID: String
        let createdInContext: String
        let createdInContextRef: String
        let reply: PreloadReply
    }
    struct Discard {
        let fileID: String
        let spaceID: String
    }
    private let lock = NSLock()
    private var storedCalls: [Call] = []
    private var storedDiscards: [Discard] = []
    private var closing = false
    private var storedAutomaticReply: Result<String, Error>?
    private var storedInFlight = 0
    private var storedDependencyReleased = false
    let starts = (0..<8).map { XCTestExpectation(description: "actual original preload request \($0)") }
    let firstDiscard = XCTestExpectation(description: "actual original explicit discard call")
    let dependencyReleased = XCTestExpectation(description: "actual original dependency deinit")

    var calls: [Call] { lock.lock(); defer { lock.unlock() }; return storedCalls }
    var discards: [Discard] { lock.lock(); defer { lock.unlock() }; return storedDiscards }
    var inFlight: Int { lock.lock(); defer { lock.unlock() }; return storedInFlight }
    var didReleaseDependency: Bool { lock.lock(); defer { lock.unlock() }; return storedDependencyReleased }
    var automaticReply: Result<String, Error>? {
        get { lock.lock(); defer { lock.unlock() }; return storedAutomaticReply }
        set { lock.lock(); storedAutomaticReply = newValue; lock.unlock() }
    }

    func begin(data: FileData, bytes: Data, spaceID: String, createdInContext: String, createdInContextRef: String) -> PreloadReply {
        let reply = PreloadReply()
        lock.lock()
        let index = storedCalls.count
        storedCalls.append(Call(data: data, bytes: bytes, spaceID: spaceID,
                                createdInContext: createdInContext, createdInContextRef: createdInContextRef, reply: reply))
        storedInFlight += 1
        let immediate: Result<String, Error>? = closing ? .failure(CancellationError()) : storedAutomaticReply
        lock.unlock()
        if let immediate { reply.complete(immediate) }
        if index < starts.count { starts[index].fulfill() }
        return reply
    }

    func returned() { lock.lock(); storedInFlight -= 1; lock.unlock() }

    func dependencyDidRelease() {
        lock.lock()
        storedDependencyReleased = true
        lock.unlock()
        dependencyReleased.fulfill()
    }

    func complete(_ index: Int, _ result: Result<String, Error>) {
        lock.lock()
        let reply = storedCalls.indices.contains(index) ? storedCalls[index].reply : nil
        lock.unlock()
        XCTAssertNotNil(reply, "The native original protocol invocation must be observed before release.")
        reply?.complete(result)
    }

    func discard(fileID: String, spaceID: String) {
        lock.lock()
        let isFirst = storedDiscards.isEmpty
        storedDiscards.append(Discard(fileID: fileID, spaceID: spaceID))
        lock.unlock()
        if isFirst { firstDiscard.fulfill() }
    }

    func releaseAll() {
        lock.lock()
        closing = true
        let replies = storedCalls.map(\.reply)
        lock.unlock()
        for reply in replies { reply.complete(.failure(CancellationError())) }
    }
}

private final class PreloadFiles: FileActionsServiceProtocol, @unchecked Sendable {
    let trace: PreloadTrace
    init(trace: PreloadTrace) { self.trace = trace }
    deinit { trace.dependencyDidRelease() }

    func preloadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin,
                           createdInContext: String, createdInContextRef: String) async throws -> String {
        let bytes = try Data(contentsOf: URL(fileURLWithPath: data.path))
        let reply = trace.begin(data: data, bytes: bytes, spaceID: spaceId,
                                createdInContext: createdInContext, createdInContextRef: createdInContextRef)
        defer { trace.returned() }
        return try await reply.value()
    }

    func discardPreloadFile(fileId: String, spaceId: String) async throws {
        trace.discard(fileID: fileId, spaceID: spaceId)
    }

    func createFileData(source: FileUploadingSource) async throws -> FileData { throw PreloadFixtureError.unexpectedMethod }
    func createFileData(photoItem: PhotosPickerItem) async throws -> FileData { throw PreloadFixtureError.unexpectedMethod }
    func createFileData(image: UIImage, type: String) throws -> FileData { throw PreloadFixtureError.unexpectedMethod }
    func createFileData(fileUrl: URL) throws -> FileData { throw PreloadFixtureError.unexpectedMethod }
    func uploadDataAt(data: FileData, contextID: String, blockID: String) async throws { throw PreloadFixtureError.unexpectedMethod }
    func uploadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails { throw PreloadFixtureError.unexpectedMethod }
    func uploadPreloadedFileObject(fileId: String, spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails { throw PreloadFixtureError.unexpectedMethod }
    func uploadDataAt(source: FileUploadingSource, contextID: String, blockID: String) async throws { throw PreloadFixtureError.unexpectedMethod }
    func uploadImage(spaceId: String, source: FileUploadingSource, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails { throw PreloadFixtureError.unexpectedMethod }
    func nodeUsage() async throws -> NodeUsageInfo { throw PreloadFixtureError.unexpectedMethod }
    func clearCache() async throws { throw PreloadFixtureError.unexpectedMethod }
}

@MainActor
private final class PreloadFixture {
    private static var retainedAfterIncompleteDrain: [PreloadFixture] = []
    let root: URL
    let spaceID = "preload-fixture-space-" + UUID().uuidString
    let trace = PreloadTrace()
    private var ownedState: ChatAttachmentState?
    private var files: PreloadFiles?
    private var actualTasks: [Task<Void, Never>] = []
    private var waiters: [Task<Void, Never>] = []
    var observations: [AnyCancellable] = []
    private var failedDrain = false
    private let owner = UUID().uuidString

    var state: ChatAttachmentState {
        guard let ownedState else { preconditionFailure("Fixture state was already retired") }
        return ownedState
    }

    init() throws {
        root = FileManager.default.temporaryDirectory.appendingPathComponent("OriginalChatPreload-" + UUID().uuidString, isDirectory: true)
        guard !FileManager.default.fileExists(atPath: root.path) else { throw CocoaError(.fileWriteFileExists) }
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        try Data(owner.utf8).write(to: root.appendingPathComponent("fixture-owner"), options: .withoutOverwriting)
        let files = PreloadFiles(trace: trace)
        self.files = files
        ownedState = ChatAttachmentState(spaceId: spaceID, fileActionsService: files)
    }

    func makeFile(_ name: String, bytes: Data) throws -> FileData {
        let url = root.appendingPathComponent(name)
        try bytes.write(to: url, options: .withoutOverwriting)
        return FileData(path: url.path, type: .data, sizeInBytes: bytes.count, isTemporary: true)
    }

    func binary(_ data: FileData) -> ChatLinkedObject {
        .localBinaryFile(ChatLocalBinaryFile(data: data))
    }

    /// Read-only test instrumentation obtains the real private Swift Task
    /// handles, not a copied algorithm, callback or synthetic completion.
    /// Both original direct Task values and candidate entry.task are observed.
    private func currentTasks() throws -> [(Int, Task<Void, Never>)] {
        guard let storage = Mirror(reflecting: state).children.first(where: { $0.label == "preloadTasks" })?.value else {
            XCTFail("Original preloadTasks storage is absent")
            throw PreloadFixtureError.missingTaskWitness
        }
        let dictionary = Mirror(reflecting: storage)
        guard dictionary.displayStyle == .dictionary else { throw PreloadFixtureError.missingTaskWitness }
        return try dictionary.children.map { pair in
            let fields = Array(Mirror(reflecting: pair.value).children)
            guard fields.count == 2, let id = fields[0].value as? Int else { throw PreloadFixtureError.missingTaskWitness }
            if let task = fields[1].value as? Task<Void, Never> { return (id, task) }
            let handles = Mirror(reflecting: fields[1].value).children.filter { $0.label == "task" }
            guard handles.count == 1, let task = handles[0].value as? Task<Void, Never> else {
                throw PreloadFixtureError.missingTaskWitness
            }
            return (id, task)
        }
    }

    func currentTaskIDs() throws -> [Int] { try currentTasks().map(\.0).sorted() }

    func captureTask(for id: Int) throws -> Task<Void, Never> {
        let matches = try currentTasks().filter { $0.0 == id }
        guard matches.count == 1 else {
            XCTFail("The original task witness must have exactly one matching handle.")
            throw PreloadFixtureError.missingTaskWitness
        }
        let task = matches[0].1
        actualTasks.append(task)
        return task
    }

    func waitForCall(_ index: Int, test: XCTestCase) async -> Bool {
        await test.fulfillment(of: [trace.starts[index]], timeout: 5)
        let observed = trace.calls.count > index
        if !observed { failedDrain = true }
        XCTAssertTrue(observed)
        return observed
    }

    func join(_ task: Task<Void, Never>, test: XCTestCase) async -> Bool {
        let completion = XCTestExpectation(description: "actual original consumer Task.value returned")
        let flag = PreloadCompletionFlag()
        let waiter = Task {
            await task.value
            flag.finish()
            completion.fulfill()
        }
        waiters.append(waiter)
        await test.fulfillment(of: [completion], timeout: 5)
        let completed = flag.value
        if !completed { failedDrain = true }
        XCTAssertTrue(completed, "A protocol return or cancellation is not a consumer completion fence.")
        if completed { await waiter.value }
        return completed
    }

    func close(test: XCTestCase) async {
        // Release even cancellation-uncooperative calls before any drain wait.
        trace.releaseAll()
        if let ownedState {
            do {
                actualTasks.append(contentsOf: try currentTasks().map(\.1))
            } catch {
                failedDrain = true
                XCTFail("Cannot prove original task ownership during drain: \(error)")
            }
            ownedState.clearState()
        }
        var tasks = actualTasks
        actualTasks.removeAll()
        for task in tasks { _ = await join(task, test: test) }
        tasks.removeAll()

        guard !failedDrain else {
            Self.retainedAfterIncompleteDrain.append(self)
            print("ORIGINAL_CHAT_PRELOAD_FIXTURE_RETAINED \(root.path)")
            return
        }
        // Completed observation Tasks and their captured native handles must
        // not remain fixture-owned while checking actual dependency lifetime.
        waiters.removeAll()
        observations.removeAll()
        ownedState = nil
        files = nil

        await test.fulfillment(of: [trace.dependencyReleased], timeout: 5)
        let dependencyReleased = trace.didReleaseDependency
        let inFlight = trace.inFlight
        XCTAssertTrue(dependencyReleased, "A timeout is not an actual dependency lifetime fence.")
        XCTAssertEqual(inFlight, 0)
        guard dependencyReleased, inFlight == 0 else {
            failedDrain = true
            Self.retainedAfterIncompleteDrain.append(self)
            print("ORIGINAL_CHAT_PRELOAD_FIXTURE_RETAINED \(root.path)")
            return
        }
        do {
            let marker = try Data(contentsOf: root.appendingPathComponent("fixture-owner"))
            guard marker == Data(owner.utf8) else { throw CocoaError(.fileReadCorruptFile) }
            try FileManager.default.removeItem(at: root)
        } catch {
            XCTFail("Owned fixture cleanup failed: \(error)")
            Self.retainedAfterIncompleteDrain.append(self)
        }
    }
}
