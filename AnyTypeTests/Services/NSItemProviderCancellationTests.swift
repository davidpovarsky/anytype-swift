import Foundation
import UniformTypeIdentifiers
import XCTest
#if canImport(OriginalItemProviderFileValidation)
@testable import OriginalItemProviderFileValidation
#else
@testable import Anytype
#endif

/// Genuine Foundation providers retain only the completion supplied by
/// registerFileRepresentation. Every bounded failure path releases that real
/// completion so the original baseline never leaves an unbounded native await.
final class NSItemProviderCancellationTests: XCTestCase {
    func testNativeProgressCancellationReachesRegisteredProvider() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let control = ControlledProvider()
        let nativeDone = XCTestExpectation(description: "native request callback")
        let progress = control.provider.loadFileRepresentation(
            forTypeIdentifier: UTType.data.identifier
        ) { _, _ in
            nativeDone.fulfill()
        }
        let entered = await Self.wait([control.delivery.entered])
        XCTAssertEqual(entered, .completed)
        progress.cancel()
        let cancelled = await Self.wait([control.delivery.cancelled])
        XCTAssertEqual(cancelled, .completed)
        XCTAssertTrue(progress.isCancelled)
        XCTAssertTrue(control.delivery.progress.isCancelled)
        XCTAssertTrue(control.delivery.complete(url: fixture.source))
        let drained = await Self.wait([nativeDone])
        XCTAssertEqual(drained, .completed)
        XCTAssertEqual(try Data(contentsOf: fixture.source), fixture.bytes)
    }

    func testAlreadyCancelledTaskDoesNotRequestAProviderOrPublishFiles() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let control = ControlledProvider(immediateURL: fixture.source)
        let observation = Observation()
        let task = Self.start(control, in: fixture.destination,
                              observation: observation, cancelBeforeLoad: true)
        let completed = await Self.wait([observation.finished])
        XCTAssertEqual(completed, .completed)
        if completed == .completed { await task.value }
        XCTAssertTrue(observation.isCancellation, observation.description)
        XCTAssertEqual(control.delivery.entryCount, 0)
        XCTAssertEqual(observation.settlements, 1)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        try fixture.assertOriginalBytes()
    }

    func testCancellationSettlesBeforeCompletionAndLateSuccessCannotPublish() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let control = ControlledProvider()
        let observation = Observation()
        let task = Self.start(control, in: fixture.destination, observation: observation)
        let entered = await Self.wait([control.delivery.entered])
        XCTAssertEqual(entered, .completed)

        task.cancel()
        task.cancel()
        let prompt = await Self.wait([observation.finished], timeout: 1)
        XCTAssertEqual(prompt, .completed,
                       "Task cancellation must settle without a provider completion")
        let cancellationBeforeRelease = control.delivery.progress.isCancelled
        XCTAssertTrue(cancellationBeforeRelease,
                      "Cancel the real Foundation Progress before releasing the provider")

        // Required even on the original red baseline: release the real callback.
        XCTAssertTrue(control.delivery.complete(url: fixture.source))
        let drained = await Self.wait([observation.drained])
        XCTAssertEqual(drained, .completed)
        if drained == .completed { await task.value }
        let deliveryReturned = await Self.wait([control.delivery.returned])
        XCTAssertEqual(deliveryReturned, .completed)
        XCTAssertTrue(observation.isCancellation, observation.description)
        XCTAssertEqual(observation.settlements, 1)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        try fixture.assertOriginalBytes()
    }

    func testCancellationInsideRealRegistrationDoesNotLoseReturnedProgress() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let handle = TaskHandle()
        let control = ControlledProvider(onEntry: { handle.cancel() })
        let observation = Observation()
        let task = Self.start(control, in: fixture.destination, observation: observation)
        handle.install(task)
        let entered = await Self.wait([control.delivery.entered])
        XCTAssertEqual(entered, .completed)
        let prompt = await Self.wait([observation.finished], timeout: 1)
        XCTAssertEqual(prompt, .completed)
        let cancelled = await Self.wait([control.delivery.cancelled], timeout: 1)
        XCTAssertEqual(cancelled, .completed)
        XCTAssertTrue(control.delivery.complete(url: fixture.source))
        let drained = await Self.wait([observation.drained])
        XCTAssertEqual(drained, .completed)
        if drained == .completed { await task.value }
        XCTAssertTrue(observation.isCancellation, observation.description)
        XCTAssertEqual(observation.settlements, 1)
        XCTAssertTrue(control.delivery.progress.isCancelled)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        try fixture.assertOriginalBytes()
    }

    func testLateProviderErrorDoesNotReplaceAnAcceptedCancellation() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let control = ControlledProvider()
        let observation = Observation()
        let task = Self.start(control, in: fixture.destination, observation: observation)
        let entered = await Self.wait([control.delivery.entered])
        XCTAssertEqual(entered, .completed)
        task.cancel()
        let prompt = await Self.wait([observation.finished], timeout: 1)
        XCTAssertEqual(prompt, .completed)
        let nativeError = NSError(domain: "PinkhaProviderCancellationFixture", code: 29)
        XCTAssertTrue(control.delivery.complete(error: nativeError))
        let drained = await Self.wait([observation.drained])
        XCTAssertEqual(drained, .completed)
        if drained == .completed { await task.value }
        XCTAssertTrue(observation.isCancellation, observation.description)
        XCTAssertEqual(observation.settlements, 1)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        try fixture.assertOriginalBytes()
    }

    func testSuccessfulPublicationIsPreservedAfterLaterTaskCancellation() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let control = ControlledProvider(immediateURL: fixture.source)
        let observation = Observation()
        let task = Self.start(control, in: fixture.destination, observation: observation)
        let completed = await Self.wait([observation.finished])
        XCTAssertEqual(completed, .completed)
        if completed == .completed { await task.value }
        let url = try XCTUnwrap(observation.publishedURL, observation.description)
        task.cancel()
        XCTAssertEqual(observation.settlements, 1)
        XCTAssertFalse(control.delivery.progress.isCancelled)
        XCTAssertEqual(try Data(contentsOf: url), fixture.bytes)
        XCTAssertEqual(url.lastPathComponent, fixture.source.lastPathComponent)
        XCTAssertEqual(try fixture.importNames().count, 2)
        try fixture.assertOriginalBytes()
    }

    func testConcurrentCompletionAndCancellationPreserveExactlyOneOutcomeAndFiles() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let requests = (0..<24).map { _ in
            let control = ControlledProvider()
            let observation = Observation()
            let task = Self.start(control, in: fixture.destination, observation: observation)
            return Request(control: control, observation: observation, task: task)
        }
        let entered = await Self.wait(requests.map { $0.control.delivery.entered }, timeout: 5)
        XCTAssertEqual(entered, .completed)
        let source = fixture.source
        await withTaskGroup(of: Void.self) { group in
            for request in requests {
                group.addTask { request.task.cancel() }
                group.addTask { _ = request.control.delivery.complete(url: source) }
            }
        }
        let completed = await Self.wait(requests.map { $0.observation.finished }, timeout: 5)
        XCTAssertEqual(completed, .completed)
        let returned = await Self.wait(requests.map { $0.control.delivery.returned }, timeout: 5)
        XCTAssertEqual(returned, .completed)
        if completed == .completed {
            for request in requests { await request.task.value }
        }
        var published = [URL]()
        for request in requests {
            XCTAssertEqual(request.observation.settlements, 1)
            if let url = request.observation.publishedURL {
                published.append(url)
                XCTAssertEqual(try Data(contentsOf: url), fixture.bytes)
            } else {
                XCTAssertTrue(request.observation.isCancellation, request.observation.description)
            }
        }
        XCTAssertEqual(Set(published.map(\.path)).count, published.count)
        // The same native callbacks have returned; unpublished owned directories
        // must not remain, and the unrelated preexisting neighbor must survive.
        XCTAssertEqual(try fixture.importNames().count, published.count + 1)
        try fixture.assertOriginalBytes()
    }

    private static func wait(_ expectations: [XCTestExpectation],
                             timeout: TimeInterval = 3) async -> XCTWaiter.Result {
        await XCTWaiter.fulfillment(of: expectations, timeout: timeout)
    }

    private static func start(_ control: ControlledProvider, in directory: URL,
                              observation: Observation,
                              cancelBeforeLoad: Bool = false) -> Task<Void, Never> {
        Task.detached {
            if cancelBeforeLoad { withUnsafeCurrentTask { $0?.cancel() } }
            do {
                let url = try await control.provider.loadFileRepresentation(
                    forTypeIdentifier: UTType.data.identifier, directory: directory)
                observation.finish(.published(url))
            } catch is CancellationError {
                observation.finish(.cancelled)
            } catch {
                observation.finish(.failed(String(reflecting: error)))
            }
        }
    }

    private struct Request: Sendable {
        let control: ControlledProvider
        let observation: Observation
        let task: Task<Void, Never>
    }

    private final class ControlledProvider: @unchecked Sendable {
        let provider = NSItemProvider()
        let delivery = Delivery()

        init(immediateURL: URL? = nil, onEntry: (@Sendable () -> Void)? = nil) {
            let delivery = delivery
            provider.registerFileRepresentation(forTypeIdentifier: UTType.data.identifier,
                                                fileOptions: [], visibility: .all) { completion in
                delivery.accept(completion)
                onEntry?()
                if let immediateURL { _ = delivery.complete(url: immediateURL) }
                return delivery.progress
            }
        }
    }

    private final class Delivery: @unchecked Sendable {
        typealias Completion = @Sendable (URL?, Bool, (any Error)?) -> Void
        let entered = XCTestExpectation(description: "real provider load handler entered")
        let cancelled = XCTestExpectation(description: "real returned provider Progress cancelled")
        let returned = XCTestExpectation(description: "real provider completion returned")
        let progress = Progress(totalUnitCount: 1)
        private let lock = NSLock()
        private var completion: Completion?
        private var completionRequested = false
        private var requestedURL: URL?
        private var requestedError: (any Error)?
        private var entries = 0
        private var cancellationCount = 0

        init() {
            entered.assertForOverFulfill = true
            cancelled.assertForOverFulfill = true
            returned.assertForOverFulfill = true
            progress.isCancellable = true
            progress.cancellationHandler = { [weak self] in
                guard let self else { return }
                self.lock.lock()
                self.cancellationCount += 1
                let first = self.cancellationCount == 1
                self.lock.unlock()
                if first { self.cancelled.fulfill() }
            }
        }

        var entryCount: Int {
            lock.lock()
            defer { lock.unlock() }
            return entries
        }

        func accept(_ completion: @escaping Completion) {
            lock.lock()
            entries += 1
            let alreadyRequested = completionRequested
            let url = requestedURL
            let error = requestedError
            if !alreadyRequested { self.completion = completion }
            lock.unlock()
            entered.fulfill()
            if alreadyRequested {
                completion(url, false, error)
                returned.fulfill()
            }
        }

        @discardableResult
        func complete(url: URL? = nil, error: (any Error)? = nil) -> Bool {
            lock.lock()
            guard !completionRequested else {
                lock.unlock()
                return false
            }
            completionRequested = true
            requestedURL = url
            requestedError = error
            let callback = completion
            completion = nil
            lock.unlock()
            if let callback {
                callback(url, false, error)
                returned.fulfill()
            }
            // If native registration has not arrived yet, accept() drains its
            // actual completion as soon as Foundation supplies it.
            return true
        }
    }

    private final class TaskHandle: @unchecked Sendable {
        private let lock = NSLock()
        private var task: Task<Void, Never>?
        private var cancelled = false

        func install(_ task: Task<Void, Never>) {
            lock.lock()
            self.task = task
            let shouldCancel = cancelled
            lock.unlock()
            if shouldCancel { task.cancel() }
        }

        func cancel() {
            lock.lock()
            cancelled = true
            let current = task
            lock.unlock()
            current?.cancel()
        }
    }

    private enum Outcome: Sendable {
        case published(URL)
        case cancelled
        case failed(String)
    }

    private final class Observation: @unchecked Sendable {
        let finished = XCTestExpectation(description: "original async loader settled")
        let drained = XCTestExpectation(description: "loader drained after real provider release")
        private let lock = NSLock()
        private var outcome: Outcome?
        private var count = 0

        init() {
            finished.assertForOverFulfill = true
            drained.assertForOverFulfill = true
        }

        func finish(_ outcome: Outcome) {
            lock.lock()
            self.outcome = outcome
            count += 1
            lock.unlock()
            finished.fulfill()
            drained.fulfill()
        }

        private var value: Outcome? {
            lock.lock()
            defer { lock.unlock() }
            return outcome
        }

        var settlements: Int {
            lock.lock()
            defer { lock.unlock() }
            return count
        }

        var isCancellation: Bool {
            if case .cancelled = value { return true }
            return false
        }

        var publishedURL: URL? {
            if case let .published(url) = value { return url }
            return nil
        }

        var description: String { String(reflecting: value) }
    }

    private struct Fixture {
        let root: URL
        let destination: URL
        let source: URL
        let bytes = Data([0, 255, 3, 9]) + Data(repeating: 71, count: 32_768)
        let markerBytes = Data("unrelated unpublished original file".utf8)

        init() throws {
            root = FileManager.default.temporaryDirectory.resolvingSymlinksInPath()
                .appendingPathComponent("PinkhaProviderCancellation-" + UUID().uuidString,
                                        isDirectory: true)
            destination = root.appendingPathComponent("imports", isDirectory: true)
            source = root.appendingPathComponent("source.bin")
            try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
            try bytes.write(to: source)
            try markerBytes.write(to: destination.appendingPathComponent("keep.bin"))
        }

        func importNames() throws -> [String] {
            try FileManager.default.contentsOfDirectory(atPath: destination.path).sorted()
        }

        func assertOriginalBytes(file: StaticString = #filePath, line: UInt = #line) throws {
            XCTAssertEqual(try Data(contentsOf: source), bytes, file: file, line: line)
            XCTAssertEqual(try Data(contentsOf: destination.appendingPathComponent("keep.bin")),
                           markerBytes, file: file, line: line)
        }

        func remove() { try? FileManager.default.removeItem(at: root) }
    }
}
