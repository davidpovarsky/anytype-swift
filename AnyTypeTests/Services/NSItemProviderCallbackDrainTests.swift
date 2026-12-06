import Foundation
import UniformTypeIdentifiers
import XCTest
#if canImport(OriginalItemProviderFileValidation)
@testable import OriginalItemProviderFileValidation
#else
@testable import Anytype
#endif

/// Observe the actual Foundation callback and the lifetime of its native block.
/// Foundation may invoke that callback again when Progress is cancelled.
/// The original helper, all native values and the actual Progress are unchanged.
final class NSItemProviderCallbackDrainTests: XCTestCase {
    func testObserverReturnsOriginalProgressAndForwardsActualNativeValues() async throws {
        let fixture = try Fixture()
        for mode in [Mode.success, .failure, .held] {
            let request = Self.prepare(fixture, mode: mode)
            let capture = NativeCapture()
            XCTAssertTrue(request.owner.startNative(capture: capture),
                          "The exact returned native Progress must match the observer and owned reference")
            if mode == .held {
                await Self.expectCompletion([request.delivery.entered])
                XCTAssertTrue(request.progress.cancel(), "Cancel the actual native Progress while it is alive")
                request.delivery.release(url: fixture.source)
            }
            let firstReturned = await Self.wait([request.probe.firstReturned])
            XCTAssertEqual(firstReturned, .completed)
            guard await Self.drain([request], active: [], fixture: fixture) else { return }
            Self.assertCompleteNativeDrain(request)
            let native = request.probe.invocations
            var delivered = capture.values
            XCTAssertEqual(native.count, delivered.count)
            for invocation in native {
                if let index = delivered.firstIndex(where: { $0.hasSameNativeValues(as: invocation.value) }) {
                    let value = delivered.remove(at: index)
                    if value.url != nil { XCTAssertEqual(value.bytes, fixture.bytes) }
                } else {
                    XCTFail("An actual Foundation URL/error was not forwarded unchanged")
                }
            }
            XCTAssertTrue(delivered.isEmpty)
            if let first = native.first?.value {
                if mode == .success {
                    XCTAssertNotNil(first.url)
                    XCTAssertNil(first.error)
                } else if mode == .failure {
                    XCTAssertNil(first.url)
                    XCTAssertNotNil(first.error)
                    let underlying = first.error?.userInfo[NSUnderlyingErrorKey] as? NSError
                    XCTAssertEqual(underlying?.domain, "PinkhaRealProviderFenceFixture")
                    XCTAssertEqual(underlying?.code, 83)
                }
            } else {
                XCTFail("The actual native request produced no observed callback")
            }
            fixture.assertOriginalBytes()
        }
        fixture.remove()
    }

    func testSuccessfulOriginalCopyIsVerifiedAfterConsumerFence() async throws {
        let fixture = try Fixture()
        let request = Self.prepare(fixture, mode: .success)
        let active = Self.start(request, fixture: fixture)
        await Self.expectCompletion([active.observation.finished])
        guard await Self.drain([request], active: [active], fixture: fixture) else { return }
        Self.assertCompleteNativeDrain(request)
        XCTAssertEqual(active.observation.settlements, 1)
        if let url = active.observation.publishedURL {
            XCTAssertEqual(try Data(contentsOf: url), fixture.bytes)
            XCTAssertEqual(url.lastPathComponent, fixture.source.lastPathComponent)
        } else {
            XCTFail(active.observation.description)
        }
        XCTAssertEqual(try fixture.importNames().count, 2)
        fixture.assertOriginalBytes()
        fixture.remove()
    }

    func testActualNativeSuccessForwardedAfterCancellationLeavesNoImport() async throws {
        let fixture = try Fixture()
        let request = Self.prepare(fixture, mode: .success, gate: CallbackGate())
        let active = Self.start(request, fixture: fixture)
        await Self.expectCompletion([request.probe.firstEntered])
        await Self.expectCompletion([request.probe.progressInstalled])
        XCTAssertNotNil(request.probe.invocations.first?.value.url)
        XCTAssertNil(request.probe.invocations.first?.value.error)
        XCTAssertFalse(request.probe.firstInvocationReturned)

        let returned = XCTestExpectation(description: "independent Task.cancel returned")
        let cancelling = Task.detached {
            active.task.cancel()
            returned.fulfill()
        }
        await Self.expectCompletion([active.observation.finished], timeout: 1)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertFalse(request.probe.firstInvocationReturned,
                       "The first real success is still held before production delivery")
        request.probe.openGate()
        await Self.expectCompletion([request.probe.firstReturned])
        let cancellationFinished = await Self.wait([returned])
        XCTAssertEqual(cancellationFinished, .completed)
        if cancellationFinished == .completed { await cancelling.value }
        if active.observation.settlements == 1 { await active.task.drainAndRelease() }
        XCTAssertTrue(request.progress.isCancelled)
        guard await Self.drain([request], active: [active], fixture: fixture) else { return }
        Self.assertCompleteNativeDrain(request)
        XCTAssertEqual(active.observation.settlements, 1)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        fixture.assertOriginalBytes()
        fixture.remove()
    }

    func testActualNativeErrorForwardedAfterCancellationDoesNotReplaceIt() async throws {
        let fixture = try Fixture()
        let request = Self.prepare(fixture, mode: .failure, gate: CallbackGate())
        let active = Self.start(request, fixture: fixture)
        await Self.expectCompletion([request.probe.firstEntered])
        await Self.expectCompletion([request.probe.progressInstalled])
        XCTAssertNil(request.probe.invocations.first?.value.url)
        XCTAssertNotNil(request.probe.invocations.first?.value.error)
        XCTAssertFalse(request.probe.firstInvocationReturned)

        let returned = XCTestExpectation(description: "independent Task.cancel returned")
        let cancelling = Task.detached {
            active.task.cancel()
            returned.fulfill()
        }
        await Self.expectCompletion([active.observation.finished], timeout: 1)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertFalse(request.probe.firstInvocationReturned)
        request.probe.openGate()
        await Self.expectCompletion([request.probe.firstReturned])
        let cancellationFinished = await Self.wait([returned])
        XCTAssertEqual(cancellationFinished, .completed)
        if cancellationFinished == .completed { await cancelling.value }
        if active.observation.settlements == 1 { await active.task.drainAndRelease() }
        XCTAssertTrue(request.progress.isCancelled)
        guard await Self.drain([request], active: [active], fixture: fixture) else { return }
        Self.assertCompleteNativeDrain(request)
        XCTAssertEqual(active.observation.settlements, 1)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        fixture.assertOriginalBytes()
        fixture.remove()
    }

    func testCancellationDuringRegistrationDrainsActualConsumerCallback() async throws {
        let fixture = try Fixture()
        let handle = TaskHandle()
        let request = Self.prepare(fixture, mode: .held, onEntry: { [weak handle] in handle?.cancel() })
        let active = Self.start(request, fixture: fixture, task: handle)
        await Self.expectCompletion([request.delivery.entered])
        await Self.expectCompletion([active.observation.finished], timeout: 1)
        request.delivery.release(url: fixture.source)
        await Self.expectCompletion([request.probe.progressInstalled])
        if active.observation.settlements == 1 { await active.task.drainAndRelease() }
        XCTAssertTrue(request.progress.isCancelled)
        guard await Self.drain([request], active: [active], fixture: fixture) else { return }
        Self.assertCompleteNativeDrain(request)
        XCTAssertEqual(active.observation.settlements, 1)
        XCTAssertTrue(active.observation.isCancellation, active.observation.description)
        XCTAssertEqual(try fixture.importNames(), ["keep.bin"])
        fixture.assertOriginalBytes()
        fixture.remove()
    }

    func testConcurrentNativeCallbacksReturnBeforeFilesystemPostconditions() async throws {
        let fixture = try Fixture()
        let prepared = (0..<24).map { _ in Self.prepare(fixture, mode: .held) }
        let active = prepared.map { Self.start($0, fixture: fixture) }
        await Self.expectCompletion(prepared.map { $0.delivery.entered }, timeout: 5)
        let source = fixture.source
        await withTaskGroup(of: Void.self) { group in
            for request in active {
                group.addTask { request.task.cancel() }
                group.addTask { request.prepared.delivery.release(url: source) }
            }
        }
        await Self.expectCompletion(active.map { $0.observation.finished }, timeout: 5)
        guard await Self.drain(prepared, active: active, fixture: fixture) else { return }
        var published = [URL]()
        for request in active {
            Self.assertCompleteNativeDrain(request.prepared)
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
        fixture.remove()
    }

    private enum Mode: Sendable, Equatable { case held, success, failure }
    private enum FixtureError: Error { case providerReleased }

    private static func prepare(_ fixture: Fixture, mode: Mode,
                                gate: CallbackGate? = nil,
                                onEntry: (@Sendable () -> Void)? = nil) -> Prepared {
        let probe = ConsumerProbe(gate: gate)
        let progress = ProgressOwner()
        let provider = ObservedProvider(probe: probe, progressOwner: progress)
        let delivery = Delivery()
        let source = fixture.source
        provider.registerFileRepresentation(forTypeIdentifier: UTType.data.identifier,
                                            fileOptions: [], visibility: .all) { completion in
            defer { delivery.registrationReturned() }
            delivery.accept(completion)
            onEntry?()
            switch mode {
            case .held: break
            case .success: delivery.release(url: source)
            case .failure:
                delivery.release(error: NSError(domain: "PinkhaRealProviderFenceFixture", code: 83))
            }
            return delivery.registrationProgress
        }
        return Prepared(owner: ProviderOwner(provider), delivery: delivery, probe: probe, progress: progress)
    }

    private static func start(_ prepared: Prepared, fixture: Fixture,
                              task handle: TaskHandle = TaskHandle()) -> Active {
        let observation = Observation()
        let directory = fixture.destination
        handle.install(Task.detached {
            do {
                observation.finish(.published(try await prepared.owner.loadOriginal(directory: directory)))
            } catch is CancellationError {
                observation.finish(.cancelled)
            } catch {
                observation.finish(.failed(String(reflecting: error)))
            }
        })
        return Active(prepared: prepared, observation: observation, task: handle)
    }

    /// Retire ONLY fixture-owned native references, then wait for the actual
    /// Foundation completion block to release its last capture. Never synthesize
    /// that signal. First-return, producer-return and quiet windows are insufficient.
    private static func drain(_ prepared: [Prepared], active: [Active], fixture: Fixture) async -> Bool {
        prepared.forEach { $0.probe.openGate() }
        prepared.forEach { $0.delivery.release(url: fixture.source) }
        active.forEach { $0.task.cancel() }
        let settled = await wait(active.map { $0.observation.cleanupFinished }, timeout: 5)
        XCTAssertEqual(settled, .completed, "Every original Swift request must settle")
        if settled == .completed {
            for request in active { await request.task.drainAndRelease() }
        }
        // These are the real returned Progress objects, retained separately from
        // the probe. Explicit cleanup cancellation may itself deliver another
        // actual native callback, which must also be forwarded and fenced.
        prepared.forEach { _ = $0.progress.cancel() }
        let requested = prepared.filter { !$0.probe.identifiers.isEmpty }
        let registered = await wait(requested.map { $0.delivery.cleanupReturned }, timeout: 5)
        XCTAssertEqual(registered, .completed, "Native registration must return before releasing its Progress")
        if settled != .completed || registered != .completed {
            XCTFail("Retained owned fixture after incomplete request/registration drain: \(fixture.root.path)")
            return false
        }
        for request in prepared {
            request.owner.release()
            request.progress.release()
            request.delivery.releaseProgress()
        }
        let retired = await wait(requested.map { $0.probe.lifetimeReleased }, timeout: 5)
        XCTAssertEqual(retired, .completed,
                       "Foundation must actually release every copy of the observed completion closure")
        for request in requested {
            XCTAssertTrue(request.probe.gateReleasedInTime)
            XCTAssertEqual(request.probe.activeCallbacks, 0)
            XCTAssertEqual(request.probe.retirementCount, 1)
        }
        guard retired == .completed else {
            XCTFail("Retained owned fixture because native callback lifetime is still unknown: \(fixture.root.path)")
            return false
        }
        return true
    }

    private static func assertCompleteNativeDrain(_ request: Prepared,
                                                  file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertEqual(request.probe.identifiers, [UTType.data.identifier], file: file, line: line)
        XCTAssertGreaterThanOrEqual(request.probe.invocations.count, 1, file: file, line: line)
        XCTAssertTrue(request.probe.invocations.allSatisfy(\.returned), file: file, line: line)
        XCTAssertEqual(request.probe.returnCount, request.probe.invocations.count, file: file, line: line)
        XCTAssertEqual(request.probe.activeCallbacks, 0, file: file, line: line)
        XCTAssertEqual(request.probe.invalidReturns, 0, file: file, line: line)
        XCTAssertEqual(request.probe.retirementCount, 1, file: file, line: line)
        XCTAssertTrue(request.probe.gateReleasedInTime, file: file, line: line)
        XCTAssertEqual(request.delivery.registrationCount, 1, file: file, line: line)
        XCTAssertEqual(request.delivery.registrationReturnCount, 1, file: file, line: line)
    }

    private static func expectCompletion(_ expectations: [XCTestExpectation],
                                         timeout: TimeInterval = 3,
                                         file: StaticString = #filePath, line: UInt = #line) async {
        let result = await wait(expectations, timeout: timeout)
        XCTAssertEqual(result, .completed, file: file, line: line)
    }

    private static func wait(_ expectations: [XCTestExpectation],
                             timeout: TimeInterval = 3) async -> XCTWaiter.Result {
        if expectations.isEmpty { return .completed }
        return await XCTWaiter.fulfillment(of: expectations, timeout: timeout)
    }

    private struct Prepared: Sendable {
        let owner: ProviderOwner
        let delivery: Delivery
        let probe: ConsumerProbe
        let progress: ProgressOwner
    }

    private struct Active: Sendable {
        let prepared: Prepared
        let observation: Observation
        let task: TaskHandle
    }

    private final class ObservedProvider: NSItemProvider, @unchecked Sendable {
        let probe: ConsumerProbe
        let progressOwner: ProgressOwner

        init(probe: ConsumerProbe, progressOwner: ProgressOwner) {
            self.probe = probe
            self.progressOwner = progressOwner
            super.init()
        }

        override func loadFileRepresentation(
            forTypeIdentifier typeIdentifier: String,
            completionHandler: @escaping @Sendable (URL?, (any Error)?) -> Void
        ) -> Progress {
            let probe = probe
            let lifetime = CallbackLifetime(probe: probe)
            probe.requested(typeIdentifier)
            let progress = super.loadFileRepresentation(forTypeIdentifier: typeIdentifier) { [probe, lifetime] url, error in
                withExtendedLifetime(lifetime) {
                    let invocation = probe.willForward(url: url, error: error)
                    defer { probe.consumerReturned(invocation) }
                    completionHandler(url, error)
                }
            }
            progressOwner.install(progress)
            probe.returnedNativeProgress(progress)
            return progress
        }
    }

    /// Sole owner after the override returns: Foundation's real callback block.
    /// The probe does not retain this sentinel, provider, task or a strong Progress.
    private final class CallbackLifetime: @unchecked Sendable {
        private let probe: ConsumerProbe
        init(probe: ConsumerProbe) { self.probe = probe }
        deinit { probe.nativeClosureReleased() }
    }

    private final class ProviderOwner: @unchecked Sendable {
        private let lock = NSLock()
        private var provider: ObservedProvider?

        init(_ provider: ObservedProvider) { self.provider = provider }
        private func retainedProvider() -> ObservedProvider? {
            lock.lock(); defer { lock.unlock() }
            return provider
        }
        func startNative(capture: NativeCapture) -> Bool {
            autoreleasepool {
                guard let provider = retainedProvider() else { return false }
                let progress = provider.loadFileRepresentation(forTypeIdentifier: UTType.data.identifier) { url, error in
                    capture.append(url: url, error: error, bytes: url.flatMap { try? Data(contentsOf: $0) })
                }
                return provider.probe.matchesNativeProgress(progress) && provider.progressOwner.matches(progress)
            }
        }
        func loadOriginal(directory: URL) async throws -> URL {
            guard let provider = retainedProvider() else { throw FixtureError.providerReleased }
            return try await provider.loadFileRepresentation(forTypeIdentifier: UTType.data.identifier,
                                                             directory: directory)
        }
        func release() {
            autoreleasepool {
                lock.lock()
                let retired = provider
                provider = nil
                lock.unlock()
                withExtendedLifetime(retired) {}
            }
        }
    }

    /// This separate fixture owner is deliberately emptied before the lifetime
    /// fence. It is never captured by the actual Foundation completion block.
    private final class ProgressOwner: @unchecked Sendable {
        private let lock = NSLock()
        private var progress: Progress?

        func install(_ value: Progress) {
            lock.lock(); progress = value; lock.unlock()
        }
        private func retainedProgress() -> Progress? {
            lock.lock(); defer { lock.unlock() }
            return progress
        }
        func matches(_ value: Progress) -> Bool { retainedProgress() === value }
        var isCancelled: Bool { retainedProgress()?.isCancelled == true }
        @discardableResult
        func cancel() -> Bool {
            guard let progress = retainedProgress() else { return false }
            progress.cancel()
            return progress.isCancelled
        }
        func release() {
            autoreleasepool {
                lock.lock()
                let retired = progress
                progress = nil
                lock.unlock()
                withExtendedLifetime(retired) {}
            }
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

        func hasSameNativeValues(as other: NativeValue) -> Bool {
            url?.absoluteString == other.url?.absoluteString && error === other.error
        }
    }

    private struct Invocation: @unchecked Sendable {
        let value: NativeValue
        var returned: Bool
    }

    private final class NativeCapture: @unchecked Sendable {
        private let lock = NSLock()
        private var stored = [NativeValue]()
        func append(url: URL?, error: (any Error)?, bytes: Data?) {
            lock.lock()
            stored.append(NativeValue(url: url, error: error as NSError?, bytes: bytes))
            lock.unlock()
        }
        var values: [NativeValue] {
            lock.lock(); defer { lock.unlock() }
            return stored
        }
    }

    private final class ConsumerProbe: @unchecked Sendable {
        let firstEntered = XCTestExpectation(description: "first actual Foundation callback entered")
        let firstReturned = XCTestExpectation(description: "first actual production consumer callback returned")
        let progressInstalled = XCTestExpectation(description: "actual native Progress returned")
        let lifetimeReleased = XCTestExpectation(description: "Foundation released the actual callback closure")
        private let lock = NSLock()
        private let gate: CallbackGate?
        private var requestedIdentifiers = [String]()
        private weak var actualProgress: Progress?
        private var calls = [Invocation]()
        private var returns = 0
        private var badReturns = 0
        private var retirements = 0
        private var gateOK = true

        init(gate: CallbackGate?) {
            self.gate = gate
            firstEntered.assertForOverFulfill = true
            firstReturned.assertForOverFulfill = true
            progressInstalled.assertForOverFulfill = true
            lifetimeReleased.assertForOverFulfill = true
        }
        func requested(_ identifier: String) {
            lock.lock(); requestedIdentifiers.append(identifier); lock.unlock()
        }
        func returnedNativeProgress(_ progress: Progress) {
            lock.lock(); actualProgress = progress; lock.unlock()
            progressInstalled.fulfill()
        }
        func matchesNativeProgress(_ progress: Progress) -> Bool {
            lock.lock(); defer { lock.unlock() }
            return actualProgress === progress
        }
        func willForward(url: URL?, error: (any Error)?) -> Int {
            lock.lock()
            let index = calls.count
            calls.append(Invocation(value: NativeValue(url: url, error: error as NSError?, bytes: nil), returned: false))
            lock.unlock()
            if index == 0 {
                firstEntered.fulfill()
                if let gate {
                    let released = gate.wait()
                    lock.lock(); gateOK = gateOK && released; lock.unlock()
                }
            }
            return index
        }
        func consumerReturned(_ index: Int) {
            lock.lock()
            if calls.indices.contains(index), !calls[index].returned {
                calls[index].returned = true
                returns += 1
            } else {
                badReturns += 1
            }
            lock.unlock()
            if index == 0 { firstReturned.fulfill() }
        }
        // Called only from CallbackLifetime.deinit, never from a test or cleanup.
        func nativeClosureReleased() {
            lock.lock(); retirements += 1; lock.unlock()
            lifetimeReleased.fulfill()
        }
        func openGate() { gate?.open() }
        var identifiers: [String] {
            lock.lock(); defer { lock.unlock() }
            return requestedIdentifiers
        }
        var invocations: [Invocation] {
            lock.lock(); defer { lock.unlock() }
            return calls
        }
        var firstInvocationReturned: Bool {
            lock.lock(); defer { lock.unlock() }
            return calls.first?.returned == true
        }
        var returnCount: Int {
            lock.lock(); defer { lock.unlock() }
            return returns
        }
        var activeCallbacks: Int {
            lock.lock(); defer { lock.unlock() }
            return calls.filter { !$0.returned }.count
        }
        var invalidReturns: Int {
            lock.lock(); defer { lock.unlock() }
            return badReturns
        }
        var retirementCount: Int {
            lock.lock(); defer { lock.unlock() }
            return retirements
        }
        var gateReleasedInTime: Bool {
            lock.lock(); defer { lock.unlock() }
            return gateOK
        }
    }

    private final class Delivery: @unchecked Sendable {
        typealias Completion = @Sendable (URL?, Bool, (any Error)?) -> Void
        let entered = XCTestExpectation(description: "real registered provider entered")
        let cleanupReturned = XCTestExpectation(description: "real registered provider returned")
        private let lock = NSLock()
        private var progress: Progress? = Progress(totalUnitCount: 1)
        private var completions = [Completion]()
        private var requested = false
        private var url: URL?
        private var error: (any Error)?
        private var registrations = 0
        private var returned = 0

        init() {
            entered.assertForOverFulfill = true
            cleanupReturned.assertForOverFulfill = true
        }
        var registrationProgress: Progress? {
            lock.lock(); defer { lock.unlock() }
            return progress
        }
        func accept(_ completion: @escaping Completion) {
            lock.lock()
            registrations += 1
            let first = registrations == 1
            let wasRequested = requested
            let url = url
            let error = error
            if !wasRequested { completions.append(completion) }
            lock.unlock()
            if first { entered.fulfill() }
            if wasRequested { completion(url, false, error) }
        }
        func registrationReturned() {
            lock.lock(); returned += 1; let first = returned == 1; lock.unlock()
            if first { cleanupReturned.fulfill() }
        }
        func release(url: URL? = nil, error: (any Error)? = nil) {
            lock.lock()
            guard !requested else { lock.unlock(); return }
            requested = true
            self.url = url
            self.error = error
            let callbacks = completions
            completions.removeAll()
            lock.unlock()
            callbacks.forEach { $0(url, false, error) }
        }
        func releaseProgress() {
            autoreleasepool {
                lock.lock(); let retired = progress; progress = nil; lock.unlock()
                withExtendedLifetime(retired) {}
            }
        }
        var registrationCount: Int {
            lock.lock(); defer { lock.unlock() }
            return registrations
        }
        var registrationReturnCount: Int {
            lock.lock(); defer { lock.unlock() }
            return returned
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
            lock.lock(); cancelled = true; let current = task; lock.unlock()
            current?.cancel()
        }
        private func retainedTask() -> Task<Void, Never>? {
            lock.lock(); defer { lock.unlock() }
            return task
        }
        private func release() {
            lock.lock(); let retired = task; task = nil; lock.unlock()
            withExtendedLifetime(retired) {}
        }
        func drainAndRelease() async {
            if let current = retainedTask() { await current.value }
            release()
        }
    }

    private enum Outcome: Sendable {
        case published(URL)
        case cancelled
        case failed(String)
    }

    private final class Observation: @unchecked Sendable {
        let finished = XCTestExpectation(description: "original Swift await settled")
        let cleanupFinished = XCTestExpectation(description: "Swift task settled for cleanup")
        private let lock = NSLock()
        private var outcome: Outcome?
        private var count = 0

        init() {
            finished.assertForOverFulfill = true
            cleanupFinished.assertForOverFulfill = true
        }
        func finish(_ value: Outcome) {
            lock.lock(); outcome = value; count += 1; lock.unlock()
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
