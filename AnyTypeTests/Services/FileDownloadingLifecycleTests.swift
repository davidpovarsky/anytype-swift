import Foundation
import Network
import XCTest
#if canImport(Anytype)
@testable import Anytype
#else
@testable import OriginalFileDownloadValidation
#endif

@MainActor
final class FileDownloadingLifecycleTests: XCTestCase {
    func testHTTPErrorBodiesAreNotHandedToTheDocumentPicker() async throws {
        for status in [403, 404, 500] {
            let body = Data("original HTTP error \(status) — \(UUID())".utf8)
            try await withDownload(status: status, body: body) { h in
                try await h.awaitCompleted()
                XCTAssertEqual(h.events.finishObservations.first?.status, status)
                XCTAssertEqual(h.events.finishObservations.first?.body, body)
                XCTAssertTrue(h.output.urls.isEmpty, "An HTTP error body is not the requested attachment")
                XCTAssertEqual(h.model?.isErrorOccured, true)
                XCTAssertEqual(h.output.closeRequests, 0)
            }
        }
    }

    func testDataDownloaderRejectsHTTPErrorBeforePreviewCanPersistItsBody() async throws {
        for status in [401, 404, 503] {
            let body = Data("preview HTTP error \(status) \(UUID())".utf8)
            let server = try DownloadLifecycleHTTPServer(status: status, body: body)
            do {
                let address = try await server.start()
                do {
                    let received = try await FileDownloader().downloadData(url: address)
                    XCTAssertEqual(received, body, "Retain the original error bytes in the red baseline")
                    XCTFail("HTTP \(status) must throw before the original preview writer receives bytes")
                } catch {
                    XCTAssertEqual((error as? URLError)?.code, .badServerResponse)
                }
                await server.stopAndDrain()
            } catch {
                await server.stopAndDrain()
                throw error
            }
        }
    }

    func testDataDownloaderPreservesSuccessfulHTTPBoundariesAndEmptyData() async throws {
        for status in [200, 201, 204, 206, 299] {
            let body = status == 204 ? Data() : Data((0..<3077).map { UInt8(($0 + status) % 251) })
            let server = try DownloadLifecycleHTTPServer(status: status, body: body)
            do {
                let address = try await server.start()
                let received = try await FileDownloader().downloadData(url: address)
                XCTAssertEqual(received, body)
                await server.stopAndDrain()
            } catch {
                await server.stopAndDrain()
                throw error
            }
        }
    }

    func testDownloadPreservesAllSuccessfulStatusBoundariesAndExactBytes() async throws {
        for status in [200, 204, 206, 299] {
            let body = status == 204 ? Data() : Data((0..<4099).map { UInt8(($0 + status) % 253) })
            try await withDownload(status: status, body: body) { h in
                try await h.awaitCompleted()
                XCTAssertEqual(h.events.finishObservations.first?.status, status)
                XCTAssertEqual(h.output.urls.count, 1)
                let url = try XCTUnwrap(h.output.urls.first)
                XCTAssertTrue(url.lastPathComponent.utf8.elementsEqual(h.server.filename.utf8))
                XCTAssertEqual(try Data(contentsOf: url), body)
                XCTAssertEqual(h.model?.isErrorOccured, false)
                XCTAssertEqual(h.output.closeRequests, 0)
            }
        }
    }

    func testDefaultNativeRedirectFollowsToTheOriginalSuccessfulPayload() async throws {
        let body = Data("redirected original bytes — אבג \(UUID())".utf8)
        try await withDownload(status: 200, body: body, redirects: true) { h in
            try await h.awaitCompleted()
            XCTAssertTrue(h.server.paths.contains("/attachment.bin"))
            XCTAssertTrue(h.server.paths.contains("/redirected.bin"))
            XCTAssertEqual(h.events.finishObservations.first?.status, 200)
            XCTAssertEqual(h.events.finishObservations.first?.responseURL?.path, "/redirected.bin")
            XCTAssertEqual(h.output.urls.count, 1)
            XCTAssertEqual(try Data(contentsOf: XCTUnwrap(h.output.urls.first)), body)
            XCTAssertEqual(h.model?.isErrorOccured, false)
        }
    }

    func testActualFinishCallbackCannotPublishAfterOriginalCancelBeforeForwarding() async throws {
        let body = Data("native finished bytes \(UUID())".utf8)
        try await withDownload(status: 200, body: body, beforeFinish: { model in
            model.didTapCancelButton()
        }) { h in
            try await h.awaitCompleted()
            XCTAssertEqual(h.events.finishObservations.first?.body, body)
            XCTAssertEqual(h.events.beforeFinishCalls, 1)
            XCTAssertGreaterThan(h.events.forwardedFinishCount, 0)
            XCTAssertEqual(h.output.closeRequests, 1)
            XCTAssertTrue(h.output.urls.isEmpty,
                          "The real Foundation callback was observed, then Cancel ran before original forwarding")
            XCTAssertEqual(h.model?.isErrorOccured, false)
        }
    }

    func testActualProgressCallbackCannotMutateCancelledPresentation() async throws {
        let body = Data((0..<65539).map { UInt8($0 % 251) })
        try await withDownload(status: 200, body: body, beforeProgress: { model in
            model.didTapCancelButton()
        }) { h in
            try await h.awaitCompleted()
            XCTAssertEqual(h.events.beforeProgressCalls, 1)
            XCTAssertGreaterThan(h.events.forwardedProgressCount, 0)
            XCTAssertEqual(h.output.closeRequests, 1)
            XCTAssertTrue(h.output.urls.isEmpty)
            XCTAssertEqual(h.model?.bytesLoaded, 0)
            XCTAssertEqual(h.model?.bytesExpected, 0)
            XCTAssertEqual(h.model?.isErrorOccured, false)
        }
    }

    func testRepeatedCancelClosesOnceAndReleasesHeldNativeRequest() async throws {
        try await withDownload(status: 200, body: Data("held \(UUID())".utf8), holdResponse: true) { h in
            let received = await h.server.requestReceived.wait()
            XCTAssertTrue(received)
            h.model?.didTapCancelButton()
            h.model?.didTapCancelButton()
            h.server.releaseResponses()
            try await h.awaitCompleted()
            XCTAssertEqual(h.output.closeRequests, 1)
            XCTAssertTrue(h.output.urls.isEmpty)
            XCTAssertEqual(h.model?.isErrorOccured, false)
            XCTAssertEqual((h.events.completionErrors.first as? URLError)?.code, .cancelled)
        }
    }

    func testDoneClosesAFailedDownloadOnceWithoutPublishingErrorBytes() async throws {
        try await withDownload(status: 404, body: Data("not found \(UUID())".utf8)) { h in
            try await h.awaitCompleted()
            XCTAssertEqual(h.model?.isErrorOccured, true)
            h.model?.didTapDoneButton()
            h.model?.didTapDoneButton()
            XCTAssertEqual(h.output.closeRequests, 1)
            XCTAssertTrue(h.output.urls.isEmpty)
        }
    }

    func testSuccessFailureAndCancelInvalidateTheirActualSessionAndRetireDelegate() async throws {
        for mode in ["success", "failure", "cancel"] {
            try await withDownload(status: mode == "failure" ? 500 : 200,
                                   body: Data("lifetime \(mode) \(UUID())".utf8),
                                   holdResponse: mode == "cancel") { h in
                if mode == "cancel" {
                    let received = await h.server.requestReceived.wait()
                    XCTAssertTrue(received)
                    h.model?.didTapCancelButton()
                    h.server.releaseResponses()
                }
                try await h.awaitCompleted()
                h.model = nil
                // These are native invalidation and actual forwarding-delegate
                // destruction signals, not Task settlement or a quiet interval.
                let invalidated = await h.events.invalidated.wait(timeout: .seconds(5))
                XCTAssertTrue(invalidated, "The original \(mode) path must invalidate its own session")
                let retired = await h.events.delegateRetired.wait(timeout: .seconds(5))
                XCTAssertTrue(retired, "Foundation must release its original delegate after \(mode)")
            }
        }
    }

    func testBenignNativeInvalidationDoesNotTurnSuccessIntoAnError() async throws {
        let body = Data("completed original attachment \(UUID())".utf8)
        try await withDownload(status: 200, body: body) { h in
            try await h.awaitCompleted()
            h.session?.finishTasksAndInvalidate()
            let invalidated = await h.events.invalidated.wait()
            XCTAssertTrue(invalidated)
            XCTAssertEqual(h.events.invalidationErrors.count, 0)
            XCTAssertEqual(h.model?.isErrorOccured, false)
            XCTAssertEqual(h.output.urls.count, 1)
            XCTAssertEqual(try Data(contentsOf: XCTUnwrap(h.output.urls.first)), body)
        }
    }

    func testRealConnectionFailureReportsErrorWithoutDownloadHandoff() async throws {
        try await withDownload(status: 200, body: Data(), disconnect: true) { h in
            try await h.awaitCompleted()
            XCTAssertFalse(h.events.completionErrors.isEmpty)
            XCTAssertEqual(h.model?.isErrorOccured, true)
            XCTAssertTrue(h.output.urls.isEmpty)
            XCTAssertEqual(h.output.closeRequests, 0)
        }
    }

    private func withDownload(
        status: Int,
        body: Data,
        redirects: Bool = false,
        holdResponse: Bool = false,
        disconnect: Bool = false,
        beforeFinish: (@MainActor (FileDownloadingViewModel) -> Void)? = nil,
        beforeProgress: (@MainActor (FileDownloadingViewModel) -> Void)? = nil,
        _ work: @MainActor (DownloadLifecycleHarness) async throws -> Void
    ) async throws {
        let harness = try DownloadLifecycleHarness(
            status: status, body: body, redirects: redirects,
            holdResponse: holdResponse, disconnect: disconnect,
            beforeFinish: beforeFinish, beforeProgress: beforeProgress)
        do {
            try await harness.start()
            try await work(harness)
            await harness.stopAndDrain()
        } catch {
            await harness.stopAndDrain()
            throw error
        }
    }
}

private enum DownloadLifecycleFixtureError: Error {
    case unavailablePort
    case stopped
    case timeout
    case missingNativeCompletion
}

@MainActor
private final class DownloadLifecycleSignal {
    private struct Waiter {
        let continuation: CheckedContinuation<Bool, Never>
        let timeout: Task<Void, Never>
    }
    private var waiters: [UUID: Waiter] = [:]
    private(set) var count = 0

    func signal() {
        count += 1
        let pending = waiters
        waiters.removeAll()
        for waiter in pending.values {
            waiter.timeout.cancel()
            waiter.continuation.resume(returning: true)
        }
    }

    func wait(timeout: Duration = .seconds(10)) async -> Bool {
        if count > 0 { return true }
        return await withCheckedContinuation { continuation in
            let id = UUID()
            let timeoutTask = Task { @MainActor [weak self] in
                do { try await Task.sleep(for: timeout) } catch { return }
                guard let self, let waiter = self.waiters.removeValue(forKey: id) else { return }
                waiter.continuation.resume(returning: false)
            }
            waiters[id] = Waiter(continuation: continuation, timeout: timeoutTask)
        }
    }
}

@MainActor
private final class DownloadLifecycleOutput: FileDownloadingModuleOutput {
    private(set) var urls: [URL] = []
    private(set) var closeRequests = 0
    private var deliveredBytes: [URL: Data] = [:]

    func didDownloadFileTo(_ url: URL) {
        urls.append(url)
        if let bytes = try? Data(contentsOf: url) { deliveredBytes[url] = bytes }
    }

    func didAskToClose() { closeRequests += 1 }

    func removeOwnedHandoffs(filename: String, expectedBytes: Data) {
        guard filename.hasPrefix("PinkhaLifecycle-") else { return }
        for url in Set(urls) where url.lastPathComponent.utf8.elementsEqual(filename.utf8) {
            guard deliveredBytes[url] == expectedBytes,
                  (try? Data(contentsOf: url)) == expectedBytes else { continue }
            // Never delete a shared parent or another invocation's file.
            try? FileManager.default.removeItem(at: url)
        }
    }
}

@MainActor
private final class DownloadLifecycleEvents {
    struct FinishObservation {
        let status: Int?
        let responseURL: URL?
        let location: URL
        let body: Data?
        let readError: String?
    }
    let completed = DownloadLifecycleSignal()
    let invalidated = DownloadLifecycleSignal()
    let delegateRetired = DownloadLifecycleSignal()
    var finishObservations: [FinishObservation] = []
    var completionErrors: [any Error] = []
    var invalidationErrors: [any Error] = []
    var forwardedFinishCount = 0
    var forwardedProgressCount = 0
    var beforeFinishCalls = 0
    var beforeProgressCalls = 0
    var beforeFinish: (@MainActor (FileDownloadingViewModel) -> Void)?
    var beforeProgress: (@MainActor (FileDownloadingViewModel) -> Void)?
}

// Only this real session's delegate is observed. Every Foundation callback is
// forwarded once with its original values. No event or result is fabricated.
// Immutable fields are Sendable / MainActor-owned; mutable observations are
// accessed solely on the real private delegate queue backed by DispatchQueue.main.
private final class DownloadLifecycleDelegate: NSObject, URLSessionDownloadDelegate, @unchecked Sendable {
    private let target: FileDownloadingViewModel
    private let events: DownloadLifecycleEvents

    init(target: FileDownloadingViewModel, events: DownloadLifecycleEvents) {
        self.target = target
        self.events = events
    }

    deinit {
        let events = events
        Task { @MainActor in events.delegateRetired.signal() }
    }

    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask,
                    didFinishDownloadingTo location: URL) {
        MainActor.assumeIsolated {
            let bytes: Data?
            let readError: String?
            do { bytes = try Data(contentsOf: location); readError = nil }
            catch { bytes = nil; readError = String(describing: error) }
            events.finishObservations.append(.init(
                status: (downloadTask.response as? HTTPURLResponse)?.statusCode,
                responseURL: downloadTask.response?.url, location: location,
                body: bytes, readError: readError))
            if events.beforeFinishCalls == 0, let hook = events.beforeFinish {
                events.beforeFinishCalls += 1
                hook(target)
            }
            defer { events.forwardedFinishCount += 1 }
            // Cancellation above is the real user-action method, inserted
            // after genuine native delivery and before original forwarding.
            // The temporary URL remains inside the same Foundation callback.
            target.urlSession(session, downloadTask: downloadTask, didFinishDownloadingTo: location)
        }
    }

    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask,
                    didWriteData bytesWritten: Int64, totalBytesWritten: Int64,
                    totalBytesExpectedToWrite: Int64) {
        MainActor.assumeIsolated {
            if events.beforeProgressCalls == 0, let hook = events.beforeProgress {
                events.beforeProgressCalls += 1
                hook(target)
            }
            defer { events.forwardedProgressCount += 1 }
            target.urlSession(session, downloadTask: downloadTask, didWriteData: bytesWritten,
                              totalBytesWritten: totalBytesWritten,
                              totalBytesExpectedToWrite: totalBytesExpectedToWrite)
        }
    }

    func urlSession(_ session: URLSession, task: URLSessionTask, didCompleteWithError error: (any Error)?) {
        MainActor.assumeIsolated {
            if let error { events.completionErrors.append(error) }
            defer { events.completed.signal() }
            target.urlSession(session, task: task, didCompleteWithError: error)
        }
    }

    func urlSession(_ session: URLSession, didBecomeInvalidWithError error: (any Error)?) {
        MainActor.assumeIsolated {
            if let error { events.invalidationErrors.append(error) }
            defer { events.invalidated.signal() }
            target.urlSession(session, didBecomeInvalidWithError: error)
        }
    }
}

@MainActor
private final class DownloadLifecycleHarness {
    // On failed native drain, retain the exact fixture inputs and observations.
    // A failure never authorizes deletion based on elapsed silence.
    private static var retainedUndrained: [DownloadLifecycleHarness] = []
    let server: DownloadLifecycleHTTPServer
    let events = DownloadLifecycleEvents()
    let output = DownloadLifecycleOutput()
    let queue: OperationQueue
    var session: URLSession?
    var model: FileDownloadingViewModel?
    private let bytes: Data
    private var cleaned = false

    init(status: Int, body: Data, redirects: Bool, holdResponse: Bool, disconnect: Bool,
         beforeFinish: (@MainActor (FileDownloadingViewModel) -> Void)?,
         beforeProgress: (@MainActor (FileDownloadingViewModel) -> Void)?) throws {
        server = try .init(status: status, body: body, redirects: redirects,
                           holdResponse: holdResponse, disconnect: disconnect)
        bytes = body
        queue = OperationQueue()
        queue.name = "Pinkha.DownloadLifecycle.Delegate.\(UUID())"
        queue.maxConcurrentOperationCount = 1
        queue.underlyingQueue = .main
        events.beforeFinish = beforeFinish
        events.beforeProgress = beforeProgress
    }

    func start() async throws {
        let url = try await server.start()
        model = FileDownloadingViewModel(url: url, output: output, sessionFactory: { [self] delegate in
            guard let original = delegate as? FileDownloadingViewModel else {
                preconditionFailure("The original initializer must provide its own delegate")
            }
            let observer = DownloadLifecycleDelegate(target: original, events: events)
            let configuration = URLSessionConfiguration.ephemeral
            configuration.timeoutIntervalForRequest = 5
            configuration.timeoutIntervalForResource = 8
            let native = URLSession(configuration: configuration, delegate: observer, delegateQueue: queue)
            session = native
            return native
        })
    }

    func awaitCompleted() async throws {
        guard await events.completed.wait() else { throw DownloadLifecycleFixtureError.missingNativeCompletion }
    }

    func stopAndDrain() async {
        guard !cleaned else { return }
        cleaned = true
        queue.isSuspended = false
        server.releaseResponses()
        var drained = true
        if let session {
            // Always settle the real baseline too, including assertion failures.
            session.invalidateAndCancel()
            let invalidated = await events.invalidated.wait()
            drained = drained && invalidated
            self.session = nil
            model = nil
            let retired = await events.delegateRetired.wait()
            drained = drained && retired
            XCTAssertTrue(invalidated, "Cleanup must observe actual native invalidation")
            XCTAssertTrue(retired, "Cleanup must observe release of the real forwarding delegate")
        }
        let serverDrained = await server.stopAndDrain()
        drained = drained && serverDrained
        if drained {
            output.removeOwnedHandoffs(filename: server.filename, expectedBytes: bytes)
        } else {
            Self.retainedUndrained.append(self)
            XCTFail("Native drain incomplete; fixture inputs retained instead of removed")
        }
    }
}

// Loopback only. This drives Foundation's actual HTTP parsing, redirect,
// transport failure, download temporary file and delegate lifecycle.
@MainActor
private final class DownloadLifecycleHTTPServer {
    private static var retainedUndrained: [DownloadLifecycleHTTPServer] = []
    let filename = "PinkhaLifecycle-\(UUID()) מקור 100%25.bin"
    let requestReceived = DownloadLifecycleSignal()
    private(set) var paths: [String] = []
    private let listener: NWListener
    private let queue = DispatchQueue(label: "Pinkha.DownloadLifecycle.HTTP.\(UUID())")
    private let status: Int
    private let body: Data
    private let redirects: Bool
    private let disconnect: Bool
    private var held: [(NWConnection, String)] = []
    private var isHolding: Bool
    // Retain every accepted connection until actual native cancellation. A
    // successful send or receive callback is not a connection-lifetime fence.
    private var connections: [ObjectIdentifier: NWConnection] = [:]
    private var cancelledConnections: Set<ObjectIdentifier> = []
    private var pendingCallbacks = 0
    private var listenerCancelled = false
    private let networkDrained = DownloadLifecycleSignal()
    private var didSignalDrain = false
    private var ready: CheckedContinuation<URL, any Error>?
    private var readinessTimeout: Task<Void, Never>?
    private var isStopped = false
    private var didStart = false

    init(status: Int, body: Data, redirects: Bool = false,
         holdResponse: Bool = false, disconnect: Bool = false) throws {
        self.status = status
        self.body = body
        self.redirects = redirects
        self.disconnect = disconnect
        isHolding = holdResponse
        let parameters = NWParameters.tcp
        parameters.requiredLocalEndpoint = .hostPort(host: .ipv4(.loopback), port: .any)
        listener = try NWListener(using: parameters)
    }

    func start() async throws -> URL {
        try await withCheckedThrowingContinuation { continuation in
            precondition(ready == nil && !didStart)
            ready = continuation
            didStart = true
            // All Network callbacks run on this fixture's serial native queue.
            // Enqueue their observations on the main queue in that same order;
            // do not turn them into independently scheduled unstructured Tasks.
            listener.stateUpdateHandler = { [weak self] state in
                DispatchQueue.main.async {
                    self?.stateChanged(state)
                }
            }
            listener.newConnectionHandler = { [weak self] connection in
                DispatchQueue.main.async {
                    guard let self else { connection.cancel(); return }
                    let id = ObjectIdentifier(connection)
                    self.connections[id] = connection
                    connection.stateUpdateHandler = { [weak self] state in
                        DispatchQueue.main.async {
                            guard let self else { return }
                            if case .cancelled = state {
                                self.cancelledConnections.insert(id)
                                self.signalDrainIfReady()
                            }
                        }
                    }
                    connection.start(queue: self.queue)
                    // An already delivered connection stays owned and observed
                    // even when Stop precedes its main-queue observation.
                    if self.isStopped { connection.cancel() }
                    else { self.receiveRequest(on: connection, prefix: Data()) }
                }
            }
            readinessTimeout = Task { @MainActor [weak self] in
                do { try await Task.sleep(for: .seconds(10)) } catch { return }
                guard let self, let ready = self.ready else { return }
                self.ready = nil
                ready.resume(throwing: DownloadLifecycleFixtureError.timeout)
                self.listener.cancel()
            }
            listener.start(queue: queue)
        }
    }

    func releaseResponses() {
        isHolding = false
        let pending = held
        held.removeAll()
        for (connection, path) in pending { sendResponse(on: connection, path: path) }
    }

    @discardableResult
    func stopAndDrain() async -> Bool {
        if !isStopped {
            isStopped = true
            readinessTimeout?.cancel()
            readinessTimeout = nil
            listener.cancel()
            for connection in connections.values { connection.cancel() }
            held.removeAll()
            let ready = ready
            self.ready = nil
            ready?.resume(throwing: DownloadLifecycleFixtureError.stopped)
            signalDrainIfReady()
        }
        guard didStart else { return true }
        // This waits for the actual listener and every accepted connection's
        // cancelled state, and every registered send/receive completion to be
        // processed. Elapsed silence never supplies a successful fence.
        let closed = await networkDrained.wait()
        XCTAssertTrue(closed,
            "Native server drain incomplete: listener=\(listenerCancelled), connections=\(cancelledConnections.count)/\(connections.count), pending callbacks=\(pendingCallbacks)")
        if !closed { Self.retainedUndrained.append(self) }
        return closed
    }

    private func signalDrainIfReady() {
        guard isStopped, listenerCancelled, pendingCallbacks == 0,
              connections.keys.allSatisfy({ cancelledConnections.contains($0) }),
              !didSignalDrain else { return }
        didSignalDrain = true
        networkDrained.signal()
    }

    private func stateChanged(_ state: NWListener.State) {
        if case .cancelled = state {
            listenerCancelled = true
            signalDrainIfReady()
        }
        guard let ready else { return }
        switch state {
        case .ready:
            self.ready = nil
            readinessTimeout?.cancel()
            readinessTimeout = nil
            guard let port = listener.port,
                  let url = URL(string: "http://127.0.0.1:\(port.rawValue)/attachment.bin") else {
                ready.resume(throwing: DownloadLifecycleFixtureError.unavailablePort)
                return
            }
            ready.resume(returning: url)
        case .failed(let error):
            self.ready = nil
            readinessTimeout?.cancel()
            readinessTimeout = nil
            ready.resume(throwing: error)
        case .cancelled:
            self.ready = nil
            ready.resume(throwing: DownloadLifecycleFixtureError.stopped)
        default:
            break
        }
    }

    private func receiveRequest(on connection: NWConnection, prefix: Data) {
        pendingCallbacks += 1
        connection.receive(minimumIncompleteLength: 1, maximumLength: 16384) { [weak self] data, _, complete, error in
            DispatchQueue.main.async {
                guard let self else { connection.cancel(); return }
                defer {
                    self.pendingCallbacks -= 1
                    precondition(self.pendingCallbacks >= 0)
                    self.signalDrainIfReady()
                }
                guard !self.isStopped else { connection.cancel(); return }
                let request = prefix + (data ?? Data())
                if request.range(of: Data("\r\n\r\n".utf8)) != nil {
                    let line = String(decoding: request, as: UTF8.self).components(separatedBy: "\r\n").first ?? ""
                    let path = line.split(separator: " ").dropFirst().first.map(String.init) ?? ""
                    self.paths.append(path)
                    self.requestReceived.signal()
                    if self.isHolding { self.held.append((connection, path)) }
                    else { self.sendResponse(on: connection, path: path) }
                } else if complete || error != nil || request.count > 65536 {
                    connection.cancel()
                } else {
                    self.receiveRequest(on: connection, prefix: request)
                }
            }
        }
    }

    private func sendResponse(on connection: NWConnection, path: String) {
        guard !isStopped else { connection.cancel(); return }
        if disconnect {
            connection.cancel()
            return
        }
        let isRedirect = redirects && path == "/attachment.bin"
        let code = isRedirect ? 302 : status
        let responseBody = isRedirect ? Data() : body
        let encodedName = filename.addingPercentEncoding(
            withAllowedCharacters: CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._"))!
        var headers = [
            "HTTP/1.1 \(code) Fixture",
            "Content-Type: application/octet-stream",
            "Content-Length: \(responseBody.count)",
            "Content-Disposition: attachment; filename*=UTF-8''\(encodedName)",
            "Connection: close"
        ]
        if isRedirect { headers.append("Location: /redirected.bin") }
        if code == 206, !responseBody.isEmpty {
            headers.append("Content-Range: bytes 0-\(responseBody.count - 1)/\(responseBody.count)")
        }
        headers += ["", ""]
        var response = Data(headers.joined(separator: "\r\n").utf8)
        response.append(responseBody)
        pendingCallbacks += 1
        connection.send(content: response, completion: .contentProcessed { [weak self] _ in
            DispatchQueue.main.async {
                connection.cancel()
                guard let self else { return }
                self.pendingCallbacks -= 1
                precondition(self.pendingCallbacks >= 0)
                self.signalDrainIfReady()
            }
        })
    }
}
