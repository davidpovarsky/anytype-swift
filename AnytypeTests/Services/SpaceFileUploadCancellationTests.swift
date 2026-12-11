import Foundation
import PhotosUI
import SwiftUI
import UniformTypeIdentifiers
import XCTest
import Services
import AnytypeCore
import AsyncTools
#if canImport(OriginalSpaceFileUploadValidation)
@testable import OriginalSpaceFileUploadValidation
#else
@testable import Anytype
#endif

/// Uses the original service, Task and AsyncToManyStream, and the original
/// FileActionsServiceProtocol with owned real files. The protocol fixture's
/// response is not a middleware ACK. Its gate deliberately permits a real
/// canceled Task to return late, as an uncooperative dependency may do.
/// The original stream buffersNewest(1): these tests do not infer event counts.
@MainActor
final class SpaceFileUploadCancellationTests: XCTestCase {
    func testCancelPublishesCancellationAndCancelsTheActualTask() async throws {
        try await withFixture(gated: ["cancel"]) { fixture in
            let bytes = Data("cancel preserves original bytes — שלום".utf8)
            let source = try fixture.file("original.txt", bytes: bytes)
            let observation = try await fixture.start([source], space: "cancel")
            try await fixture.waitUntilEntered("cancel")
            fixture.cancel()
            let terminal = try await observation.value()
            XCTAssertEqual(terminal.spaceId, "cancel")
            XCTAssertTrue(terminal.isFinished)
            XCTAssertTrue(terminal.error is CancellationError)
            XCTAssertEqual(try Data(contentsOf: source), bytes)
            try await fixture.retireAfterWork()
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.wasCancelled), [true])
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.bytes), [bytes])
            XCTAssertEqual(try Data(contentsOf: source), bytes)
        }
    }

    func testLateSuccessfulDependencyCannotReplaceCancellation() async throws {
        try await withFixture(gated: ["late-success"]) { fixture in
            let bytes = Data([0, 255, 7, 8, 9])
            let source = try fixture.file("same.bin", bytes: bytes)
            let observation = try await fixture.start([source], space: "late-success")
            try await fixture.waitUntilEntered("late-success")
            fixture.cancel()
            let observed = try await observation.value()
            XCTAssertTrue(observed.isFinished)
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertEqual(stable.spaceId, "late-success")
            XCTAssertTrue(stable.error is CancellationError)
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.wasCancelled), [true])
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.bytes), [bytes])
            XCTAssertEqual(try Data(contentsOf: source), bytes)
        }
    }

    func testLateDependencyErrorCannotReplaceCancellation() async throws {
        try await withFixture(gated: ["late-error"], rejected: ["late-error"]) { fixture in
            let source = try fixture.file("error.txt", bytes: Data("retained".utf8))
            let observation = try await fixture.start([source], space: "late-error")
            try await fixture.waitUntilEntered("late-error")
            fixture.cancel()
            let observed = try await observation.value()
            XCTAssertTrue(observed.isFinished)
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertTrue(stable.error is CancellationError)
            XCTAssertNotEqual(stable.error as? UploadCancellationFixtureError, .rejected)
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.wasCancelled), [true])
            XCTAssertEqual(fixture.ledger.returnedValues.count, 1)
        }
    }

    func testRepeatedCancellationDoesNotBecomeSuccessAfterWorkReturns() async throws {
        try await withFixture(gated: ["repeated"]) { fixture in
            let source = try fixture.file("repeated.txt", bytes: Data("one actual upload".utf8))
            let observation = try await fixture.start([source], space: "repeated")
            try await fixture.waitUntilEntered("repeated")
            fixture.cancel()
            fixture.cancel()
            fixture.cancel()
            let canceled = try await observation.value()
            XCTAssertTrue(canceled.error is CancellationError)
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertTrue(stable.error is CancellationError)
            XCTAssertEqual(fixture.ledger.uploads.count, 1)
            XCTAssertEqual(fixture.ledger.returnedValues.count, 1)
        }
    }

    func testConcurrentCancellationPreservesOneOperationOwnership() async throws {
        try await withFixture(gated: ["concurrent"]) { fixture in
            let source = try fixture.file("concurrent.txt", bytes: Data("actual concurrent callers".utf8))
            let observation = try await fixture.start([source], space: "concurrent")
            try await fixture.waitUntilEntered("concurrent")
            await fixture.cancelConcurrently(count: 32)
            let observed = try await observation.value()
            XCTAssertTrue(observed.error is CancellationError)
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertTrue(stable.error is CancellationError)
            XCTAssertEqual(fixture.ledger.uploads.count, 1)
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.wasCancelled), [true])
            // The count above concerns the real protocol invocation. The
            // lossy public state stream is never used to count publications.
        }
    }

    func testCanceledOldSpaceCannotOverwriteNewSpaceAfterLateSuccess() async throws {
        try await withFixture(gated: ["old"]) { fixture in
            let oldBytes = Data("old exact attachment".utf8)
            let newBytes = Data("new exact attachment".utf8)
            let old = try fixture.file("same.txt", folder: "old", bytes: oldBytes)
            let new = try fixture.file("same.txt", folder: "new", bytes: newBytes)
            let oldObservation = try await fixture.start([old], space: "old")
            try await fixture.waitUntilEntered("old")
            fixture.cancel()
            _ = try await oldObservation.value()
            let newObservation = try await fixture.start([new], space: "new")
            let newTerminal = try await newObservation.value()
            XCTAssertEqual(newTerminal.spaceId, "new")
            XCTAssertNil(newTerminal.error)
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertEqual(stable.spaceId, "new")
            XCTAssertTrue(stable.isFinished)
            XCTAssertNil(stable.error)
            XCTAssertEqual(fixture.ledger.returnedValues.first { $0.spaceID == "old" }?.wasCancelled, true)
            XCTAssertEqual(fixture.ledger.returnedValues.first { $0.spaceID == "new" }?.wasCancelled, false)
            XCTAssertEqual(try Data(contentsOf: old), oldBytes)
            XCTAssertEqual(try Data(contentsOf: new), newBytes)
        }
    }

    func testTwoCanceledSpacesCannotOverwriteNewSpaceWhenReleasedInReverseOrder() async throws {
        try await withFixture(gated: ["old-a", "old-b"], rejected: ["old-a"]) { fixture in
            let a = try fixture.file("a.txt", bytes: Data("A".utf8))
            let b = try fixture.file("b.txt", bytes: Data("B".utf8))
            let new = try fixture.file("new.txt", bytes: Data("NEW".utf8))
            let aObservation = try await fixture.start([a], space: "old-a")
            let bObservation = try await fixture.start([b], space: "old-b")
            try await fixture.waitUntilEntered("old-a")
            try await fixture.waitUntilEntered("old-b")
            fixture.cancel()
            // The original stream may coalesce two terminals. The producer
            // lifetime fence, not these subscriptions, proves final stability.
            await aObservation.close()
            await bObservation.close()
            let next = try await fixture.start([new], space: "new-after-both")
            let nextState = try await next.value()
            XCTAssertNil(nextState.error)
            await fixture.open("old-b")
            try await fixture.waitUntilReturned("old-b")
            await fixture.open("old-a")
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertEqual(stable.spaceId, "new-after-both")
            XCTAssertNil(stable.error)
            XCTAssertEqual(Set(fixture.ledger.returnedValues.filter(\.wasCancelled).map(\.spaceID)), ["old-a", "old-b"])
            XCTAssertEqual(fixture.ledger.uploads.count, 3)
        }
    }

    func testAcknowledgedLocalCompletionRemainsSuccessAfterLaterCancel() async throws {
        try await withFixture { fixture in
            let bytes = Data("normal original protocol completion".utf8)
            let source = try fixture.file("completed.txt", bytes: bytes)
            let observation = try await fixture.start([source], space: "already-finished")
            let completed = try await observation.value()
            XCTAssertNil(completed.error)
            XCTAssertTrue(completed.isFinished)
            fixture.cancel()
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertEqual(stable.spaceId, "already-finished")
            XCTAssertNil(stable.error)
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.wasCancelled), [false])
            XCTAssertEqual(fixture.ledger.returnedValues.map(\.bytes), [bytes])
        }
    }

    func testFastEmptyBatchesReleaseTheActualServiceAndDependency() async throws {
        try await withFixture { fixture in
            for index in 0..<128 {
                let observation = try await fixture.start([], space: "fast-\(index)")
                let state = try await observation.value()
                XCTAssertEqual(state.spaceId, "fast-\(index)")
                XCTAssertNil(state.error)
            }
            // A real lifetime assertion, not a claim that a particular
            // scheduler interleaving or register-after-finish race occurred.
            try await fixture.retireAfterWork()
            let stable = try await fixture.latestAfterRetirement()
            XCTAssertEqual(stable.spaceId, "fast-127")
            XCTAssertNil(stable.error)
            XCTAssertTrue(fixture.ledger.uploads.isEmpty)
            XCTAssertEqual(fixture.ledger.inFlight, 0)
        }
    }

    private func withFixture(
        gated: [String] = [], rejected: Set<String> = [],
        body: (UploadCancellationFixture) async throws -> Void
    ) async throws {
        let fixture = try UploadCancellationFixture(gated: gated, rejected: rejected)
        do {
            try await body(fixture)
            await fixture.close()
        } catch {
            await fixture.close()
            throw error
        }
    }
}

private enum UploadCancellationFixtureError: Error, Equatable {
    case rejected
    case unexpectedAPI
    case didNotDrain
}

private actor UploadCancellationGate {
    private var isOpen = false
    private var waiting: [CheckedContinuation<Void, Never>] = []
    func wait() async {
        if isOpen { return }
        await withCheckedContinuation { waiting.append($0) }
    }
    func open() {
        guard !isOpen else { return }
        isOpen = true
        let resumed = waiting
        waiting.removeAll()
        for continuation in resumed { continuation.resume() }
    }
}

private final class UploadCancellationStateBox: @unchecked Sendable {
    private let lock = NSLock()
    private var stored: UploadState?
    func put(_ value: UploadState) {
        lock.lock()
        stored = value
        lock.unlock()
    }
    var value: UploadState? {
        lock.lock()
        defer { lock.unlock() }
        return stored
    }
}

@MainActor
private final class UploadCancellationObservation {
    let ready = XCTestExpectation(description: "actual original stream subscribed")
    private let terminal = XCTestExpectation(description: "actual original state observed")
    private let returned = XCTestExpectation(description: "actual observer task returned")
    private let box = UploadCancellationStateBox()
    private var task: Task<Void, Never>?
    private var closed = false

    init(sequence: AnyAsyncSequence<UploadState>, space: String?) {
        let ready = self.ready, terminal = self.terminal, returned = self.returned, box = self.box
        task = Task {
            defer { returned.fulfill() }
            var iterator = sequence.makeAsyncIterator()
            ready.fulfill()
            while let state = await iterator.next() {
                if space == nil || (state.spaceId == space && state.isFinished) {
                    box.put(state)
                    terminal.fulfill()
                    return
                }
            }
        }
    }

    func value() async throws -> UploadState {
        let result = await XCTWaiter.fulfillment(of: [terminal], timeout: 8)
        let didClose = await close()
        guard result == .completed, didClose, let value = box.value else {
            XCTFail("Actual original state/observer did not settle")
            throw UploadCancellationFixtureError.didNotDrain
        }
        return value
    }

    @discardableResult
    func close() async -> Bool {
        if closed { return true }
        task?.cancel()
        let result = await XCTWaiter.fulfillment(of: [returned], timeout: 5)
        guard result == .completed else {
            XCTFail("Actual state observer did not return")
            return false
        }
        task = nil
        closed = true
        return true
    }
}

private final class UploadCancellationLedger: @unchecked Sendable {
    struct Upload: Sendable {
        let spaceID: String
        let url: URL
        let bytes: Data
    }
    struct Return: Sendable {
        let spaceID: String
        let bytes: Data
        let wasCancelled: Bool
    }
    private let lock = NSLock()
    private var storedUploads: [Upload] = []
    private var storedReturns: [Return] = []
    private var active = 0
    private let entered: [String: XCTestExpectation]
    private let returned: [String: XCTestExpectation]

    init(gated: [String]) {
        entered = Dictionary(uniqueKeysWithValues: gated.map {
            ($0, XCTestExpectation(description: "real protocol entered \($0)"))
        })
        returned = Dictionary(uniqueKeysWithValues: gated.map {
            ($0, XCTestExpectation(description: "real protocol returned \($0)"))
        })
    }
    private func withLock<T>(_ operation: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return operation()
    }
    var uploads: [Upload] { withLock { storedUploads } }
    var returnedValues: [Return] { withLock { storedReturns } }
    var inFlight: Int { withLock { active } }
    func beganIO() { withLock { active += 1 } }
    func endedIO() { withLock { active -= 1 } }
    func recordUpload(_ value: Upload) {
        withLock { storedUploads.append(value) }
        entered[value.spaceID]?.fulfill()
    }
    func recordReturn(_ value: Return) { withLock { storedReturns.append(value) } }
    func didReturn(_ space: String) { returned[space]?.fulfill() }
    func enteredExpectation(_ space: String) -> XCTestExpectation? { entered[space] }
    func returnedExpectation(_ space: String) -> XCTestExpectation? { returned[space] }
}

@MainActor
private final class UploadCancellationFixture {
    private static var retainedAfterFailedDrain: [UploadCancellationFixture] = []
    let root: URL
    let ledger: UploadCancellationLedger
    private var service: SpaceFileUploadService?
    private var actions: UploadCancellationFileActions?
    private let sequence: AnyAsyncSequence<UploadState>
    private let gates: [String: UploadCancellationGate]
    private let retired = XCTestExpectation(description: "actual dependency and service lifetime ended")
    private var observations: [UploadCancellationObservation] = []
    private var retirementAttempted = false
    private var retiredSuccessfully = false
    private var closed = false

    init(gated: [String], rejected: Set<String>) throws {
        root = FileManager.default.temporaryDirectory
            .appendingPathComponent("pinkha-original-upload-cancel-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        ledger = UploadCancellationLedger(gated: gated)
        gates = Dictionary(uniqueKeysWithValues: gated.map { ($0, UploadCancellationGate()) })
        let actions = UploadCancellationFileActions(
            root: root, ledger: ledger, gates: gates, rejected: rejected, retired: retired
        )
        let service = SpaceFileUploadService(fileActionsService: actions)
        self.actions = actions
        self.service = service
        // This original erased sequence retains the stream, not the service.
        sequence = service.uploadStateStream
    }

    func file(_ name: String, folder: String = "inputs", bytes: Data) throws -> URL {
        let directory = root.appendingPathComponent(folder, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let url = directory.appendingPathComponent(name)
        try bytes.write(to: url)
        return url
    }

    func start(_ urls: [URL], space: String) async throws -> UploadCancellationObservation {
        let observation = UploadCancellationObservation(sequence: sequence, space: space)
        observations.append(observation)
        guard await XCTWaiter.fulfillment(of: [observation.ready], timeout: 3) == .completed else {
            throw UploadCancellationFixtureError.didNotDrain
        }
        guard let service else { throw UploadCancellationFixtureError.didNotDrain }
        service.uploadFiles(urls, spaceId: space)
        return observation
    }

    func cancel() { service?.cancelAllUploads() }

    func cancelConcurrently(count: Int) async {
        guard let service else { return }
        await withTaskGroup(of: Void.self) { group in
            for _ in 0..<count {
                group.addTask { service.cancelAllUploads() }
            }
            await group.waitForAll()
        }
    }

    func waitUntilEntered(_ space: String) async throws {
        let expectation = try XCTUnwrap(ledger.enteredExpectation(space))
        guard await XCTWaiter.fulfillment(of: [expectation], timeout: 5) == .completed else {
            XCTFail("Actual original service did not enter its real protocol call")
            throw UploadCancellationFixtureError.didNotDrain
        }
    }

    func waitUntilReturned(_ space: String) async throws {
        let expectation = try XCTUnwrap(ledger.returnedExpectation(space))
        guard await XCTWaiter.fulfillment(of: [expectation], timeout: 5) == .completed else {
            XCTFail("Actual original protocol call did not return")
            throw UploadCancellationFixtureError.didNotDrain
        }
    }

    func open(_ space: String) async { await gates[space]?.open() }

    func retireAfterWork() async throws {
        if retiredSuccessfully { return }
        guard !retirementAttempted else { throw UploadCancellationFixtureError.didNotDrain }
        retirementAttempted = true
        // Always release asynchronous work independently of cancellation.
        for gate in gates.values { await gate.open() }
        // These are the only fixture-owned strong service/dependency references.
        // Original tasks still own their service until their real closures end.
        actions = nil
        service = nil
        let result = await XCTWaiter.fulfillment(of: [retired], timeout: 8)
        guard result == .completed, ledger.inFlight == 0 else {
            XCTFail("Actual service/dependency lifetime did not end; all fixture bytes retained")
            throw UploadCancellationFixtureError.didNotDrain
        }
        retiredSuccessfully = true
    }

    func latestAfterRetirement() async throws -> UploadState {
        guard retiredSuccessfully else { throw UploadCancellationFixtureError.didNotDrain }
        let observation = UploadCancellationObservation(sequence: sequence, space: nil)
        observations.append(observation)
        return try await observation.value()
    }

    func close() async {
        guard !closed else { return }
        closed = true
        for gate in gates.values { await gate.open() }
        if !retirementAttempted {
            service?.cancelAllUploads()
            do { try await retireAfterWork() }
            catch { /* Retain below. */ }
        }
        var observersClosed = true
        for observation in observations {
            if !(await observation.close()) { observersClosed = false }
        }
        guard retiredSuccessfully, observersClosed, ledger.inFlight == 0 else {
            Self.retainedAfterFailedDrain.append(self)
            print("RETAINED_ORIGINAL_UPLOAD_CANCELLATION_FIXTURE \(root.path)")
            return
        }
        do { try FileManager.default.removeItem(at: root) }
        catch { XCTFail("Could not remove this fully retired owned fixture: \(error)") }
    }
}

/// Original protocol only; real file copies, real Task cancellation observation.
/// The injected protocol result is intentionally not an engine/RPC success proof.
private final class UploadCancellationFileActions: FileActionsServiceProtocol, @unchecked Sendable {
    private let root: URL
    private let ledger: UploadCancellationLedger
    private let gates: [String: UploadCancellationGate]
    private let rejected: Set<String>
    private let retired: XCTestExpectation

    init(root: URL, ledger: UploadCancellationLedger, gates: [String: UploadCancellationGate],
         rejected: Set<String>, retired: XCTestExpectation) {
        self.root = root
        self.ledger = ledger
        self.gates = gates
        self.rejected = rejected
        self.retired = retired
    }

    deinit { retired.fulfill() }

    func createFileData(fileUrl: URL) throws -> FileData {
        ledger.beganIO()
        defer { ledger.endedIO() }
        let directory = root.appendingPathComponent("copy-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        let copy = directory.appendingPathComponent(fileUrl.lastPathComponent)
        try FileManager.default.copyItem(at: fileUrl, to: copy)
        let size = try fileUrl.resourceValues(forKeys: [.fileSizeKey]).fileSize
        return FileData(path: copy.path, type: .data, sizeInBytes: size, isTemporary: true)
    }

    func uploadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin,
        createdInContext: String, createdInContextRef: String) async throws -> FileDetails {
        ledger.beganIO()
        defer {
            ledger.endedIO()
            ledger.didReturn(spaceId)
        }
        let url = URL(fileURLWithPath: data.path)
        let bytes = try Data(contentsOf: url)
        ledger.recordUpload(.init(spaceID: spaceId, url: url, bytes: bytes))
        if let gate = gates[spaceId] { await gate.wait() }
        let after = try Data(contentsOf: url)
        ledger.recordReturn(.init(spaceID: spaceId, bytes: after, wasCancelled: Task.isCancelled))
        if rejected.contains(spaceId) { throw UploadCancellationFixtureError.rejected }
        return FileDetails(objectDetails: ObjectDetails(id: "fixture-only-\(UUID().uuidString)"))
    }

    func createFileData(source: FileUploadingSource) async throws -> FileData { throw UploadCancellationFixtureError.unexpectedAPI }
    func createFileData(photoItem: PhotosPickerItem) async throws -> FileData { throw UploadCancellationFixtureError.unexpectedAPI }
    func createFileData(image: UIImage, type: String) throws -> FileData { throw UploadCancellationFixtureError.unexpectedAPI }
    func uploadDataAt(data: FileData, contextID: String, blockID: String) async throws { throw UploadCancellationFixtureError.unexpectedAPI }
    func preloadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> String { throw UploadCancellationFixtureError.unexpectedAPI }
    func uploadPreloadedFileObject(fileId: String, spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails { throw UploadCancellationFixtureError.unexpectedAPI }
    func discardPreloadFile(fileId: String, spaceId: String) async throws { throw UploadCancellationFixtureError.unexpectedAPI }
    func uploadDataAt(source: FileUploadingSource, contextID: String, blockID: String) async throws { throw UploadCancellationFixtureError.unexpectedAPI }
    func uploadImage(spaceId: String, source: FileUploadingSource, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails { throw UploadCancellationFixtureError.unexpectedAPI }
    func nodeUsage() async throws -> NodeUsageInfo { throw UploadCancellationFixtureError.unexpectedAPI }
    func clearCache() async throws { throw UploadCancellationFixtureError.unexpectedAPI }
}
