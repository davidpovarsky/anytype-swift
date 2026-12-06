import Foundation
import UniformTypeIdentifiers
import XCTest
#if canImport(OriginalItemProviderFileValidation)
@testable import OriginalItemProviderFileValidation
#else
@testable import Anytype
#endif

/// The observer delegates to Foundation once, forwards the actual native values
/// unchanged, and returns its actual Progress. Only this test target subclasses
/// NSItemProvider; the product helper and its real registered provider API stay intact.
final class NSItemProviderCallbackDrainTests: XCTestCase {
    func testObserverReturnsOriginalProgressAndForwardsActualNativeValues() async throws {
        let fixture = try Fixture()
        var prepared = [Prepared]()
        for shouldFail in [false, true] {
            let request = Self.prepare(fixture, mode: shouldFail ? .failure : .success)
            prepared.append(request)
            let capture = NativeCapture()
            let returnedProgress = request.provider.loadFileRepresentation(
                forTypeIdentifier: UTType.data.identifier
            ) { url, error in
                capture.set(url: url, error: error,
                            bytes: url.flatMap { try? Data(contentsOf: $0) })
            }
            let finished = await Self.wait([request.probe.returned])
            XCTAssertEqual(finished, .completed)
            XCTAssertEqual(request.probe.identifiers, [UTType.data.identifier])
            XCTAssertEqual(request.probe.callbackCount, 1)
            XCTAssertEqual(request.probe.returnCount, 1)
            XCTAssertTrue(request.probe.progress === returnedProgress)
            let original = request.probe.value
            let received = capture.value
            XCTAssertEqual(original?.url?.absoluteString, received?.url?.absoluteString)
            if shouldFail {
                XCTAssertNotNil(original?.error)
                XCTAssertTrue(original?.error === received?.error)
                XCTAssertNil(received?.url)
            } else {
                XCTAssertNil(original?.error)
                XCTAssertNil(received?.error)
                XCTAssertEqual(received?.bytes, fixture.bytes)
            }
        }
        await Self.cleanup(prepared, active: [], fixture: fixture)
    }

    func testSuccessfulOriginalCopyIsVerifiedAfterConsumerFence() async throws {
        let fixture = try Fixture()
        let request = Self.prepare(fixture, mode: .success)
        let active = Self.start(request, fixture: fixture)
        let taskFinished = await Self.wait([active.observation.finished])
        let callbackFinished = await Self.wait([request.probe.returned])
        XCTAssertEqual(taskFinished, .completed)
        XCTAssertEqual(callbackFinished, .completed)
        XCTAssertEqual(request.probe.identifiers, [UTType.data.identifier])
        XCTAssertEqual(request.probe.callbackCount, 1)
        XCTAssertEqual(request.probe.returnCount, 1)
        if let url = active.observation.publishedURL {
            XCTAssertEqual(try Data(contentsOf: url), fixture.bytes)
            XCTAssertEqual(url.lastPathComponent, fixture.source.lastPathComponent)
        } else {
            XCTFail(active.observation.description)
        }
        XCTAssertEqual(try fixture.importNames().count, 2)
        fixture.assertOriginalBytes()
        await Self.cleanup([request], active: [active], fixture: fixture)
    }

    func testActualNativeSuccessForwardedAfterCancellationLeavesNoImport() async throws {
        let fixture = try Fixture()
        let request = Self.prepare(fixture, mode: .success, gate: CallbackGate())
        let active = Self.start(request, fixture: fixture)
        let entered = await Self.wait([request.probe.entered])
        XCTAssertEqual(entered, .completed)
        XCTAssertNotNil(request.probe.value?.url)
        XCTAssertNil(request.probe.value?.error)
        XCTAssertEqual(request.probe.returnCount, 0)

        // Cancellation cannot depend on the blocked native callback's queue.
        let cancellationReturned = XCTestExpectation(description: "independent Task.cancel returned")
        let cancelling = Task.detached {
            active.task.cancel()
            cancellationReturned.fulfill()
        }
        let cancelled = await Self.wait([active.observation.finished], timeout: 1)
        XCTAssertEqual(cancelled, .completed)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertEqual(request.probe.returnCount, 0,
                       "The actual native success is still held before production delivery")
        request.probe.openGate()
        let callbackFinished = await Self.wait([request.probe.returned])
        let cancelFinished = await Self.wait([cancellationReturned])
        XCTAssertEqual(callbackFinished, .completed)
        XCTAssertEqual(cancelFinished, .completed)
        if cancelFinished == .completed { await cancelling.value }
        XCTAssertTrue(request.probe.gateReleasedInTime)
        XCTAssertEqual(request.probe.callbackCount, 1)
        XCTAssertEqual(request.probe.returnCount, 1)
        XCTAssertTrue(request.probe.progress?.isCancelled == true)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        fixture.assertOriginalBytes()
        await Self.cleanup([request], active: [active], fixture: fixture)
    }

    func testActualNativeErrorForwardedAfterCancellationDoesNotReplaceIt() async throws {
        let fixture = try Fixture()
        let request = Self.prepare(fixture, mode: .failure, gate: CallbackGate())
        let active = Self.start(request, fixture: fixture)
        let entered = await Self.wait([request.probe.entered])
        XCTAssertEqual(entered, .completed)
        XCTAssertNil(request.probe.value?.url)
        XCTAssertNotNil(request.probe.value?.error)
        XCTAssertEqual(request.probe.returnCount, 0)

        let cancellationReturned = XCTestExpectation(description: "independent cancellation returned")
        let cancelling = Task.detached {
            active.task.cancel()
            cancellationReturned.fulfill()
        }
        let cancelled = await Self.wait([active.observation.finished], timeout: 1)
        XCTAssertEqual(cancelled, .completed)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertEqual(request.probe.returnCount, 0)
        request.probe.openGate()
        let callbackFinished = await Self.wait([request.probe.returned])
        let cancelFinished = await Self.wait([cancellationReturned])
        XCTAssertEqual(callbackFinished, .completed)
        XCTAssertEqual(cancelFinished, .completed)
        if cancelFinished == .completed { await cancelling.value }
        XCTAssertTrue(request.probe.gateReleasedInTime)
        XCTAssertEqual(request.probe.callbackCount, 1)
        XCTAssertEqual(request.probe.returnCount, 1)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        fixture.assertOriginalBytes()
        await Self.cleanup([request], active: [active], fixture: fixture)
    }

    func testCancellationDuringRegistrationDrainsActualConsumerCallback() async throws {
        let fixture = try Fixture()
        let handle = TaskHandle()
        let request = Self.prepare(fixture, mode: .held, onEntry: { handle.cancel() })
        let active = Self.start(request, fixture: fixture)
        handle.install(active.task)
        let registered = await Self.wait([request.delivery.entered])
        XCTAssertEqual(registered, .completed)
        let cancelled = await Self.wait([active.observation.finished], timeout: 1)
        XCTAssertEqual(cancelled, .completed)
        request.delivery.release(url: fixture.source)
        let callbackFinished = await Self.wait([request.probe.returned])
        XCTAssertEqual(callbackFinished, .completed)
        XCTAssertEqual(request.probe.callbackCount, 1)
        XCTAssertEqual(request.probe.returnCount, 1)
        XCTAssertTrue(request.probe.progress?.isCancelled == true)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        fixture.assertOriginalBytes()
        await Self.cleanup([request], active: [active], fixture: fixture)
    }

    func testConcurrentNativeCallbacksReturnBeforeFilesystemPostconditions() async throws {
        let fixture = try Fixture()
        let prepared = (0..<24).map { _ in Self.prepare(fixture, mode: .held) }
        let active = prepared.map { Self.start($0, fixture: fixture) }
        let registered = await Self.wait(prepared.map { $0.delivery.entered }, timeout: 5)
        XCTAssertEqual(registered, .completed)
        let source = fixture.source
        await withTaskGroup(of: Void.self) { group in
            for request in active {
                group.addTask { request.task.cancel() }
                group.addTask { request.prepared.delivery.release(url: source) }
            }
        }
        let tasksFinished = await Self.wait(active.map { $0.observation.finished }, timeout: 5)
        let callbacksFinished = await Self.wait(prepared.map { $0.probe.returned }, timeout: 5)
        XCTAssertEqual(tasksFinished, .completed)
        XCTAssertEqual(callbacksFinished, .completed)

        var published = [URL]()
        for request in active {
            XCTAssertEqual(request.prepared.probe.identifiers, [UTType.data.identifier])
            XCTAssertEqual(request.prepared.probe.callbackCount, 1)
            XCTAssertEqual(request.prepared.probe.returnCount, 1)
            XCTAssertEqual(request.observation.settlements, 1)
            if let url = request.observation.publishedURL {
                published.append(url)
                XCTAssertEqual(try Data(contentsOf: url), fixture.bytes)
            } else {
                XCTAssertTrue(request.observation.isCancellation, request.observation.description)
            }
        }
        XCTAssertEqual(Set(published.map(\.path)).count, published.count)
        XCTAssertEqual(try fixture.importNames().count, published.count + 1)
        fixture.assertOriginalBytes()
        await Self.cleanup(prepared, active: active, fixture: fixture)
    }

    private enum Mode: Sendable { case held, success, failure }

    private static func prepare(_ fixture: Fixture, mode: Mode,
                                gate: CallbackGate? = nil,
                                onEntry: (@Sendable () -> Void)? = nil) -> Prepared {
        let probe = ConsumerProbe(gate: gate)
        let provider = ObservedProvider(probe: probe)
        let delivery = Delivery()
        let source = fixture.source
        provider.registerFileRepresentation(forTypeIdentifier: UTType.data.identifier,
                                            fileOptions: [], visibility: .all) { completion in
            delivery.accept(completion)
            onEntry?()
            switch mode {
            case .held: break
            case .success: delivery.release(url: source)
            case .failure:
                delivery.release(error: NSError(domain: "PinkhaRealProviderFenceFixture", code: 83))
            }
            return delivery.progress
        }
        return Prepared(provider: provider, delivery: delivery, probe: probe)
    }

    private static func start(_ prepared: Prepared, fixture: Fixture) -> Active {
        let observation = Observation()
        let directory = fixture.destination
        let task = Task.detached {
            do {
                let url = try await prepared.provider.loadFileRepresentation(
                    forTypeIdentifier: UTType.data.identifier, directory: directory)
                observation.finish(.published(url))
            } catch is CancellationError {
                observation.finish(.cancelled)
            } catch {
                observation.finish(.failed(String(reflecting: error)))
            }
        }
        return Active(prepared: prepared, observation: observation, task: task)
    }

    /// Always open gates/release actual pending provider completions before any
    /// cleanup waits. A failed drain retains its owned inputs for diagnostics.
    private static func cleanup(_ prepared: [Prepared], active: [Active],
                                fixture: Fixture) async {
        for request in prepared { request.probe.openGate() }
        for request in prepared { request.delivery.release(url: fixture.source) }
        for request in active { request.task.cancel() }
        let tasks = await wait(active.map { $0.observation.cleanupFinished }, timeout: 5)
        let requested = prepared.filter { !$0.probe.identifiers.isEmpty }
        let callbacks = await wait(requested.map { $0.probe.cleanupReturned }, timeout: 5)
        XCTAssertEqual(tasks, .completed, "Cleanup must drain each real async request")
        XCTAssertEqual(callbacks, .completed, "Cleanup must fence every actual native consumer")
        for request in prepared {
            XCTAssertTrue(request.probe.gateReleasedInTime,
                          "A native callback gate timed out; do not treat it as a valid late-delivery proof")
        }
        if tasks == .completed && callbacks == .completed {
            fixture.remove()
        } else {
            XCTFail("Retained owned fixture for incomplete callback drain: \(fixture.root.path)")
        }
    }

    private static func wait(_ expectations: [XCTestExpectation],
                             timeout: TimeInterval = 3) async -> XCTWaiter.Result {
        if expectations.isEmpty { return .completed }
        return await XCTWaiter.fulfillment(of: expectations, timeout: timeout)
    }

    private struct Prepared: Sendable {
        let provider: ObservedProvider
        let delivery: Delivery
        let probe: ConsumerProbe
    }

    private struct Active: Sendable {
        let prepared: Prepared
        let observation: Observation
        let task: Task<Void, Never>
    }

    private final class ObservedProvider: NSItemProvider, @unchecked Sendable {
        let probe: ConsumerProbe

        init(probe: ConsumerProbe) {
            self.probe = probe
            super.init()
        }

        override func loadFileRepresentation(
            forTypeIdentifier typeIdentifier: String,
            completionHandler: @escaping @Sendable (URL?, (any Error)?) -> Void
        ) -> Progress {
            let probe = probe
            probe.requested(typeIdentifier)
            let progress = super.loadFileRepresentation(forTypeIdentifier: typeIdentifier) { url, error in
                probe.willForward(url: url, error: error)
                defer { probe.consumerReturned() }
                completionHandler(url, error)
            }
            probe.returnedNativeProgress(progress)
            return progress
        }
    }

    private final class CallbackGate: @unchecked Sendable {
        private let lock = NSLock()
        private let semaphore = DispatchSemaphore(value: 0)
        private var opened = false

        func open() {
            lock.lock()
            let first = !opened
            opened = true
            lock.unlock()
            if first { semaphore.signal() }
        }

        func wait() -> Bool {
            lock.lock()
            let alreadyOpen = opened
            lock.unlock()
            return alreadyOpen || semaphore.wait(timeout: .now() + 8) == .success
        }
    }

    private struct NativeValue: @unchecked Sendable {
        let url: URL?
        let error: NSError?
        let bytes: Data?
    }

    private final class NativeCapture: @unchecked Sendable {
        private let lock = NSLock()
        private var stored: NativeValue?

        func set(url: URL?, error: (any Error)?, bytes: Data?) {
            lock.lock()
            stored = NativeValue(url: url, error: error as NSError?, bytes: bytes)
            lock.unlock()
        }

        var value: NativeValue? {
            lock.lock()
            defer { lock.unlock() }
            return stored
        }
    }

    private final class ConsumerProbe: @unchecked Sendable {
        let entered = XCTestExpectation(description: "actual Foundation callback entered observer")
        let returned = XCTestExpectation(description: "production consumer callback returned")
        let cleanupReturned = XCTestExpectation(description: "native consumer drained for cleanup")
        private let lock = NSLock()
        private let gate: CallbackGate?
        private var requestedIdentifiers = [String]()
        private var actualProgress: Progress?
        private var nativeValue: NativeValue?
        private var calls = 0
        private var returns = 0
        private var gateOK = true

        init(gate: CallbackGate?) {
            self.gate = gate
            entered.assertForOverFulfill = true
            returned.assertForOverFulfill = true
            cleanupReturned.assertForOverFulfill = true
        }

        func requested(_ identifier: String) {
            lock.lock()
            requestedIdentifiers.append(identifier)
            lock.unlock()
        }

        func returnedNativeProgress(_ progress: Progress) {
            lock.lock()
            actualProgress = progress
            lock.unlock()
        }

        func willForward(url: URL?, error: (any Error)?) {
            lock.lock()
            calls += 1
            nativeValue = NativeValue(url: url, error: error as NSError?, bytes: nil)
            lock.unlock()
            entered.fulfill()
            if let gate {
                let released = gate.wait()
                lock.lock()
                gateOK = gateOK && released
                lock.unlock()
            }
        }

        func consumerReturned() {
            lock.lock()
            returns += 1
            lock.unlock()
            returned.fulfill()
            cleanupReturned.fulfill()
        }

        func openGate() { gate?.open() }

        var identifiers: [String] {
            lock.lock(); defer { lock.unlock() }
            return requestedIdentifiers
        }
        var progress: Progress? {
            lock.lock(); defer { lock.unlock() }
            return actualProgress
        }
        var value: NativeValue? {
            lock.lock(); defer { lock.unlock() }
            return nativeValue
        }
        var callbackCount: Int {
            lock.lock(); defer { lock.unlock() }
            return calls
        }
        var returnCount: Int {
            lock.lock(); defer { lock.unlock() }
            return returns
        }
        var gateReleasedInTime: Bool {
            lock.lock(); defer { lock.unlock() }
            return gateOK
        }
    }

    private final class Delivery: @unchecked Sendable {
        typealias Completion = @Sendable (URL?, Bool, (any Error)?) -> Void
        let entered = XCTestExpectation(description: "real registered provider entered")
        let progress = Progress(totalUnitCount: 1)
        private let lock = NSLock()
        private var completion: Completion?
        private var requested = false
        private var url: URL?
        private var error: (any Error)?

        init() { entered.assertForOverFulfill = true }

        func accept(_ completion: @escaping Completion) {
            lock.lock()
            let wasRequested = requested
            let url = url
            let error = error
            if !wasRequested { self.completion = completion }
            lock.unlock()
            entered.fulfill()
            if wasRequested { completion(url, false, error) }
        }

        func release(url: URL? = nil, error: (any Error)? = nil) {
            lock.lock()
            guard !requested else { lock.unlock(); return }
            requested = true
            self.url = url
            self.error = error
            let callback = completion
            completion = nil
            lock.unlock()
            callback?(url, false, error)
        }
    }

    private final class TaskHandle: @unchecked Sendable {
        private let lock = NSLock()
        private var task: Task<Void, Never>?
        private var cancelled = false

        func install(_ task: Task<Void, Never>) {
            lock.lock()
            self.task = task
            let cancel = cancelled
            lock.unlock()
            if cancel { task.cancel() }
        }
        func cancel() {
            lock.lock()
            cancelled = true
            let task = task
            lock.unlock()
            task?.cancel()
        }
    }

    private enum Outcome: Sendable {
        case published(URL)
        case cancelled
        case failed(String)
    }

    private final class Observation: @unchecked Sendable {
        let finished = XCTestExpectation(description: "original Swift await settled")
        let cleanupFinished = XCTestExpectation(description: "Swift request drained for cleanup")
        private let lock = NSLock()
        private var outcome: Outcome?
        private var count = 0

        init() {
            finished.assertForOverFulfill = true
            cleanupFinished.assertForOverFulfill = true
        }
        func finish(_ value: Outcome) {
            lock.lock()
            outcome = value
            count += 1
            lock.unlock()
            finished.fulfill()
            cleanupFinished.fulfill()
        }
        private var value: Outcome? {
            lock.lock(); defer { lock.unlock() }
            return outcome
        }
        var settlements: Int {
            lock.lock(); defer { lock.unlock() }
            return count
        }
        var publishedURL: URL? {
            if case let .published(url) = value { return url }
            return nil
        }
        var isCancellation: Bool {
            if case .cancelled = value { return true }
            return false
        }
        var description: String { String(reflecting: value) }
    }

    private struct Fixture: Sendable {
        let root: URL
        let destination: URL
        let source: URL
        let bytes = Data([255, 0, 1]) + Data(repeating: 79, count: 32_768)
        let marker = Data("unrelated original neighbor".utf8)

        init() throws {
            root = FileManager.default.temporaryDirectory.resolvingSymlinksInPath()
                .appendingPathComponent("PinkhaNativeCallbackFence-" + UUID().uuidString, isDirectory: true)
            destination = root.appendingPathComponent("imports", isDirectory: true)
            source = root.appendingPathComponent("source.bin")
            try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
            try bytes.write(to: source)
            try marker.write(to: destination.appendingPathComponent("keep.bin"))
        }
        func importNames() throws -> [String] {
            try FileManager.default.contentsOfDirectory(atPath: destination.path).sorted()
        }
        func assertOriginalBytes(file: StaticString = #filePath, line: UInt = #line) {
            XCTAssertEqual(try Data(contentsOf: source), bytes, file: file, line: line)
            XCTAssertEqual(try Data(contentsOf: destination.appendingPathComponent("keep.bin")),
                           marker, file: file, line: line)
        }
        func remove() { try? FileManager.default.removeItem(at: root) }
    }
}
