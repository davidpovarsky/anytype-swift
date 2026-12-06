import Foundation
import PhotosUI
import SwiftUI
import UniformTypeIdentifiers
import XCTest
import Services
import AnytypeCore
#if canImport(OriginalSpaceFileUploadValidation)
@testable import OriginalSpaceFileUploadValidation
#else
@testable import Anytype
#endif

/// Runs the original service and its original protocol boundary. The fixture's
/// FileActionsServiceProtocol implementation records real filesystem copies;
/// it does not perform or claim a middleware upload or a document-picker grant.
@MainActor
final class SpaceFileUploadServiceTests: XCTestCase {
    func testReadableLocalFileIsCopiedAndUploadedWithObservedNativeAccess() async throws {
        try await withFixture { fixture in
            let bytes = Data("original local attachment\nשלום".utf8)
            let source = try fixture.file("local.txt", bytes: bytes)
            recordNativeAccess(source)
            let state = try await fixture.run([source], spaceID: "space-local")
            XCTAssertTrue(state.isFinished)
            XCTAssertNil(state.error)
            XCTAssertEqual(fixture.actions.copyRequests.map(\.absoluteString), [source.absoluteString])
            let uploaded = try XCTUnwrap(fixture.actions.uploads.only)
            XCTAssertEqual(uploaded.spaceID, "space-local")
            XCTAssertEqual(uploaded.bytes, bytes)
            XCTAssertEqual(uploaded.url.lastPathComponent, source.lastPathComponent)
            XCTAssertNotEqual(uploaded.url.standardizedFileURL, source.standardizedFileURL)
            XCTAssertEqual(try Data(contentsOf: source), bytes)
        }
    }

    func testWholeBatchPreservesDuplicateBasenamesUnicodeAndExactBytes() async throws {
        try await withFixture { fixture in
            let inputs: [(String, String, Data)] = [
                ("first", "same.txt", Data([0, 1, 2, 255])),
                ("second", "same.txt", Data("second distinct attachment".utf8)),
                ("third", "הערות & קישורים.txt", Data("שלום — עברית\nA+B %20".utf8)),
                ("fourth", "café.txt", Data("e\u{301} and \u{00E9} stay exact".utf8))
            ]
            let sources = try inputs.map { try fixture.file($0.1, folder: $0.0, bytes: $0.2) }
            for source in sources { recordNativeAccess(source) }
            let state = try await fixture.run(sources, spaceID: "space-batch")
            XCTAssertNil(state.error)
            XCTAssertEqual(fixture.actions.copyRequests.count, sources.count)
            XCTAssertEqual(Set(fixture.actions.copyRequests.map(\.absoluteString)), Set(sources.map(\.absoluteString)))
            XCTAssertEqual(fixture.actions.uploads.count, sources.count)
            XCTAssertEqual(Set(fixture.actions.uploads.map { $0.url.absoluteString }).count, sources.count)
            for (index, input) in inputs.enumerated() {
                let matches = fixture.actions.uploads.filter { $0.bytes == input.2 }
                XCTAssertEqual(matches.count, 1)
                XCTAssertEqual(matches.first?.url.lastPathComponent, input.1)
                XCTAssertEqual(matches.first?.spaceID, "space-batch")
                XCTAssertEqual(try Data(contentsOf: sources[index]), input.2)
            }
        }
    }

    func testEmptyBatchFinishesWithoutCreatingOrUploadingAFile() async throws {
        try await withFixture { fixture in
            let state = try await fixture.run([], spaceID: "empty-space")
            XCTAssertTrue(state.isFinished)
            XCTAssertNil(state.error)
            XCTAssertTrue(fixture.actions.copyRequests.isEmpty)
            XCTAssertTrue(fixture.actions.uploads.isEmpty)
        }
    }

    func testMissingFileReturnsTheActualFilesystemErrorInsteadOfEmptySuccess() async throws {
        try await withFixture { fixture in
            let missing = fixture.root.appendingPathComponent("missing-input-\(UUID().uuidString).txt")
            XCTAssertFalse(FileManager.default.fileExists(atPath: missing.path))
            recordNativeAccess(missing)
            let state = try await fixture.run([missing], spaceID: "missing-space")
            let error = try XCTUnwrap(state.error as NSError?)
            XCTAssertEqual(error.domain, NSCocoaErrorDomain)
            XCTAssertEqual(error.code, NSFileReadNoSuchFileError)
            XCTAssertEqual(fixture.actions.copyRequests.map(\.absoluteString), [missing.absoluteString])
            XCTAssertTrue(fixture.actions.uploads.isEmpty)
            XCTAssertFalse(FileManager.default.fileExists(atPath: missing.path))
        }
    }

    func testBatchErrorDoesNotRemoveTheOriginalReadableAttachment() async throws {
        try await withFixture { fixture in
            let bytes = Data("retained original while a different input fails".utf8)
            let source = try fixture.file("retained.txt", bytes: bytes)
            let missing = fixture.root.appendingPathComponent("missing-second.txt")
            let state = try await fixture.run([source, missing], spaceID: "partial-space")
            XCTAssertNotNil(state.error)
            XCTAssertTrue(fixture.actions.copyRequests.contains { $0.absoluteString == missing.absoluteString })
            XCTAssertEqual(try Data(contentsOf: source), bytes)
            // A task group is not an atomic middleware transaction. No rollback
            // or successful remote upload is inferred from this partial failure.
        }
    }

    func testOriginalUploadErrorIsReturnedAfterTheRealCopy() async throws {
        try await withFixture(failedUploadSpaces: ["rejected-space"]) { fixture in
            let bytes = Data("copy is available before the protocol's upload fails".utf8)
            let source = try fixture.file("rejected.txt", bytes: bytes)
            let state = try await fixture.run([source], spaceID: "rejected-space")
            XCTAssertEqual(state.error as? SpaceUploadFixtureError, .uploadRejected)
            XCTAssertEqual(fixture.actions.copyRequests.count, 1)
            XCTAssertEqual(fixture.actions.uploads.only?.bytes, bytes)
            XCTAssertEqual(fixture.actions.uploads.only?.spaceID, "rejected-space")
            XCTAssertEqual(try Data(contentsOf: source), bytes)
        }
    }

    func testIndependentCopiedBytesSurviveSourceRemovalWhileUploadIsAwaiting() async throws {
        try await withFixture(gatedSpaces: ["awaiting-space"], expectedUploadStarts: 1) { fixture in
            let bytes = Data("copy must have finished before asynchronous upload".utf8)
            let source = try fixture.file("source.txt", bytes: bytes)
            let operation = Task { try await fixture.run([source], spaceID: "awaiting-space") }
            let entered = await XCTWaiter.fulfillment(of: [fixture.actions.uploadStarted], timeout: 5)
            if entered == .completed {
                let copy = try XCTUnwrap(fixture.actions.uploads.only?.url)
                XCTAssertEqual(try Data(contentsOf: copy), bytes)
                try FileManager.default.removeItem(at: source)
                XCTAssertEqual(try Data(contentsOf: copy), bytes)
            } else {
                XCTFail("The actual original service never admitted the upload")
            }
            await fixture.actions.openGate("awaiting-space")
            let state = try await operation.value
            XCTAssertNil(state.error)
            XCTAssertEqual(fixture.actions.uploads.only?.bytes, bytes)
            XCTAssertEqual(fixture.actions.postWaitBytes.only, bytes)
        }
    }

    func testConcurrentSpacesKeepTheirOwnFileAndTerminalContext() async throws {
        try await withFixture(gatedSpaces: ["first-space", "second-space"], expectedUploadStarts: 2) { fixture in
            let firstBytes = Data("first exact content".utf8)
            let secondBytes = Data("second exact content".utf8)
            let first = try fixture.file("same.txt", folder: "first", bytes: firstBytes)
            let second = try fixture.file("same.txt", folder: "second", bytes: secondBytes)
            let firstOperation = Task { try await fixture.run([first], spaceID: "first-space") }
            let secondOperation = Task { try await fixture.run([second], spaceID: "second-space") }
            let entered = await XCTWaiter.fulfillment(of: [fixture.actions.uploadStarted], timeout: 5)
            XCTAssertEqual(entered, .completed)
            await fixture.actions.openGate("first-space")
            let firstState = try await firstOperation.value
            await fixture.actions.openGate("second-space")
            let secondState = try await secondOperation.value
            XCTAssertEqual(firstState.spaceId, "first-space")
            XCTAssertEqual(secondState.spaceId, "second-space")
            XCTAssertNil(firstState.error)
            XCTAssertNil(secondState.error)
            XCTAssertEqual(fixture.actions.uploads.count, 2)
            XCTAssertEqual(fixture.actions.uploads.first { $0.spaceID == "first-space" }?.bytes, firstBytes)
            XCTAssertEqual(fixture.actions.uploads.first { $0.spaceID == "second-space" }?.bytes, secondBytes)
            XCTAssertEqual(Set(fixture.actions.uploads.map { $0.url.absoluteString }).count, 2)
            XCTAssertEqual(try Data(contentsOf: first), firstBytes)
            XCTAssertEqual(try Data(contentsOf: second), secondBytes)
        }
    }

    func testLargerBatchAttemptsEveryOriginalURLWithoutFilenameCollisions() async throws {
        try await withFixture { fixture in
            let count = 64
            let bytes = (0..<count).map { Data("attachment \($0) — שורה מקורית".utf8) }
            let sources = try (0..<count).map {
                try fixture.file("same-\($0 % 4).txt", folder: "item-\($0)", bytes: bytes[$0])
            }
            let state = try await fixture.run(sources, spaceID: "large-space")
            XCTAssertNil(state.error)
            XCTAssertEqual(fixture.actions.copyRequests.count, count)
            XCTAssertEqual(fixture.actions.uploads.count, count)
            XCTAssertEqual(Set(fixture.actions.uploads.map { $0.url.absoluteString }).count, count)
            XCTAssertEqual(Set(fixture.actions.uploads.map(\.bytes)), Set(bytes))
            for index in sources.indices { XCTAssertEqual(try Data(contentsOf: sources[index]), bytes[index]) }
        }
    }

    /// Record the real platform result without assuming that an ordinary URL
    /// returns false. iOS Simulator 27.2 returned true for these owned files.
    /// This observation does not establish a real document-picker access grant.
    private func recordNativeAccess(_ url: URL) {
        let acquired = url.startAccessingSecurityScopedResource()
        if acquired { url.stopAccessingSecurityScopedResource() }
        print("ORIGINAL_UPLOAD_NATIVE_ACCESS isFileURL=\(url.isFileURL) name=\(url.lastPathComponent) observed=\(acquired)")
    }

    private func withFixture(
        gatedSpaces: [String] = [],
        expectedUploadStarts: Int = 1,
        failedUploadSpaces: Set<String> = [],
        body: (SpaceUploadFixture) async throws -> Void
    ) async throws {
        let fixture = try SpaceUploadFixture(gatedSpaces: gatedSpaces,
            expectedUploadStarts: expectedUploadStarts, failedUploadSpaces: failedUploadSpaces)
        do {
            try await body(fixture)
            await fixture.close()
        } catch {
            await fixture.close()
            throw error
        }
    }
}

private enum SpaceUploadFixtureError: Error, Equatable {
    case uploadRejected
    case unexpectedAPICall
    case observationDidNotSettle
}

private extension Array {
    var only: Element? { count == 1 ? first : nil }
}

private actor SpaceUploadGate {
    private var isOpen = false
    private var waiting: [CheckedContinuation<Void, Never>] = []

    func wait() async {
        if isOpen { return }
        await withCheckedContinuation { continuation in
            waiting.append(continuation)
        }
    }

    func open() {
        guard !isOpen else { return }
        isOpen = true
        let resumed = waiting
        waiting.removeAll()
        for continuation in resumed { continuation.resume() }
    }
}

private final class SpaceUploadStateBox: @unchecked Sendable {
    private let lock = NSLock()
    private var stored: UploadState?

    func set(_ value: UploadState) {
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
private final class SpaceUploadFixture {
    // Failed drain retains only this test's objects/files. No production cache
    // cleanup or process-wide service replacement is performed.
    private static var retainedAfterFailedDrain: [SpaceUploadFixture] = []

    let root: URL
    let actions: SpaceUploadFileActions
    let service: SpaceFileUploadService
    private var requestedBatches = 0
    private var observedTerminals = 0
    private var closed = false

    init(gatedSpaces: [String], expectedUploadStarts: Int, failedUploadSpaces: Set<String>) throws {
        root = FileManager.default.temporaryDirectory
            .appendingPathComponent("pinkha-original-upload-test-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        actions = SpaceUploadFileActions(root: root, gatedSpaces: gatedSpaces,
            expectedUploadStarts: expectedUploadStarts, failedUploadSpaces: failedUploadSpaces)
        service = SpaceFileUploadService(fileActionsService: actions)
    }

    func file(_ name: String, folder: String = "inputs", bytes: Data) throws -> URL {
        let directory = root.appendingPathComponent(folder, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let url = directory.appendingPathComponent(name)
        try bytes.write(to: url)
        return url
    }

    func run(_ urls: [URL], spaceID: String) async throws -> UploadState {
        let ready = XCTestExpectation(description: "original UploadState subscription ready")
        let terminal = XCTestExpectation(description: "original batch terminal")
        let drained = XCTestExpectation(description: "original stream observation returned")
        let box = SpaceUploadStateBox()
        let sequence = service.uploadStateStream
        let observer = Task {
            defer { drained.fulfill() }
            var iterator = sequence.makeAsyncIterator()
            ready.fulfill()
            while let state = await iterator.next() {
                if state.spaceId == spaceID, state.isFinished {
                    box.set(state)
                    terminal.fulfill()
                    return
                }
            }
        }
        let readyResult = await XCTWaiter.fulfillment(of: [ready], timeout: 3)
        guard readyResult == .completed else {
            observer.cancel()
            _ = await XCTWaiter.fulfillment(of: [drained], timeout: 3)
            XCTFail("Original subscription did not start")
            throw SpaceUploadFixtureError.observationDidNotSettle
        }
        requestedBatches += 1
        service.uploadFiles(urls, spaceId: spaceID)
        let result = await XCTWaiter.fulfillment(of: [terminal], timeout: 8)
        observer.cancel()
        let drainResult = await XCTWaiter.fulfillment(of: [drained], timeout: 3)
        guard result == .completed, drainResult == .completed, let state = box.value else {
            XCTFail("Original upload/observer did not settle; owned fixture inputs are retained")
            throw SpaceUploadFixtureError.observationDidNotSettle
        }
        observedTerminals += 1
        return state
    }

    func close() async {
        guard !closed else { return }
        closed = true
        await actions.openAllGates()
        service.cancelAllUploads()
        guard requestedBatches == observedTerminals, actions.inFlight == 0 else {
            print("RETAINED_ORIGINAL_UPLOAD_FIXTURE \(root.path)")
            Self.retainedAfterFailedDrain.append(self)
            return
        }
        do {
            try FileManager.default.removeItem(at: root)
        } catch {
            XCTFail("Could not remove this fully drained fixture: \(error)")
        }
    }
}

/// The original protocol is imported verbatim from the App. This test double
/// performs genuine owned I/O at that boundary; its typed response is not a
/// middleware ACK and is never described as an accepted remote object.
private final class SpaceUploadFileActions: FileActionsServiceProtocol, @unchecked Sendable {
    struct Upload {
        let spaceID: String
        let url: URL
        let bytes: Data
    }

    let uploadStarted: XCTestExpectation
    private let root: URL
    private let gates: [String: SpaceUploadGate]
    private let failedUploadSpaces: Set<String>
    private let lock = NSLock()
    private var storedCopies: [URL] = []
    private var storedUploads: [Upload] = []
    private var storedPostWaitBytes: [Data] = []
    private var active = 0

    init(root: URL, gatedSpaces: [String], expectedUploadStarts: Int, failedUploadSpaces: Set<String>) {
        self.root = root
        self.gates = Dictionary(uniqueKeysWithValues: gatedSpaces.map { ($0, SpaceUploadGate()) })
        self.failedUploadSpaces = failedUploadSpaces
        uploadStarted = XCTestExpectation(description: "original protocol upload entered")
        uploadStarted.expectedFulfillmentCount = expectedUploadStarts
        uploadStarted.assertForOverFulfill = true
    }

    var copyRequests: [URL] { withLock { storedCopies } }
    var uploads: [Upload] { withLock { storedUploads } }
    var postWaitBytes: [Data] { withLock { storedPostWaitBytes } }
    var inFlight: Int { withLock { active } }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }

    func createFileData(fileUrl: URL) throws -> FileData {
        withLock { storedCopies.append(fileUrl); active += 1 }
        defer { withLock { active -= 1 } }
        let directory = root.appendingPathComponent("copied-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        let copy = directory.appendingPathComponent(fileUrl.lastPathComponent)
        try FileManager.default.copyItem(at: fileUrl, to: copy)
        let size = try fileUrl.resourceValues(forKeys: [.fileSizeKey]).fileSize
        return FileData(path: copy.path, type: .data, sizeInBytes: size, isTemporary: true)
    }

    func uploadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin,
        createdInContext: String, createdInContextRef: String) async throws -> FileDetails {
        withLock { active += 1 }
        defer { withLock { active -= 1 } }
        let url = URL(fileURLWithPath: data.path)
        let bytes = try Data(contentsOf: url)
        withLock { storedUploads.append(Upload(spaceID: spaceId, url: url, bytes: bytes)) }
        if let gate = gates[spaceId] {
            uploadStarted.fulfill()
            await gate.wait()
        }
        let afterWait = try Data(contentsOf: url)
        withLock { storedPostWaitBytes.append(afterWait) }
        if failedUploadSpaces.contains(spaceId) { throw SpaceUploadFixtureError.uploadRejected }
        return FileDetails(objectDetails: ObjectDetails(id: "fixture-file-\(UUID().uuidString)"))
    }

    func openGate(_ spaceID: String) async {
        await gates[spaceID]?.open()
    }

    func openAllGates() async {
        for gate in gates.values { await gate.open() }
    }

    func createFileData(source: FileUploadingSource) async throws -> FileData { throw SpaceUploadFixtureError.unexpectedAPICall }
    func createFileData(photoItem: PhotosPickerItem) async throws -> FileData { throw SpaceUploadFixtureError.unexpectedAPICall }
    func createFileData(image: UIImage, type: String) throws -> FileData { throw SpaceUploadFixtureError.unexpectedAPICall }
    func uploadDataAt(data: FileData, contextID: String, blockID: String) async throws { throw SpaceUploadFixtureError.unexpectedAPICall }
    func preloadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> String { throw SpaceUploadFixtureError.unexpectedAPICall }
    func uploadPreloadedFileObject(fileId: String, spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails { throw SpaceUploadFixtureError.unexpectedAPICall }
    func discardPreloadFile(fileId: String, spaceId: String) async throws { throw SpaceUploadFixtureError.unexpectedAPICall }
    func uploadDataAt(source: FileUploadingSource, contextID: String, blockID: String) async throws { throw SpaceUploadFixtureError.unexpectedAPICall }
    func uploadImage(spaceId: String, source: FileUploadingSource, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails { throw SpaceUploadFixtureError.unexpectedAPICall }
    func nodeUsage() async throws -> NodeUsageInfo { throw SpaceUploadFixtureError.unexpectedAPICall }
    func clearCache() async throws { throw SpaceUploadFixtureError.unexpectedAPICall }
}
