#if os(macOS) || os(Linux)
import Foundation
import XCTest
@testable import PinkhaAnyEngine

/// Actual URLSession/SSE and original account checks against a private local
/// HTTP fixture. This proves caller/transport lifetime, NOT native ACL or a
/// compound receipt. The fixture never opens an SDK or claims native authority.
final class AnyAwaitedSSELifetimeTests: XCTestCase, @unchecked Sendable {
    func testCancelledObservationJoinsHeldCallbackAndClosesOriginalTransport() async throws {
        let fixture = try AwaitedSSEFixture(changesAccount: false)
        defer { fixture.stop() }
        let client = try fixture.client(), session = AnyStreamSession()
        let progress = AwaitedSSEProgress()
        let observation = Task {
            do {
                try await client.observeFrames(method: "GET", path: [fixture.eventPath],
                    streamSession: session, maximumFrameBytes: 4096) { frame in
                        XCTAssertEqual(frame.event, "snapshot")
                        // Deliberately non-cancellable callback. The original
                        // caller must still join it before it can return.
                        await progress.holdCallback()
                        try Task.checkCancellation()
                        await progress.didPublish()
                    }
                await progress.didFinish()
            } catch {
                await progress.didFinish()
                throw error
            }
        }
        do {
            try await awaitedSSEWait { await progress.isHeld }
            observation.cancel()
            await session.invalidate()
            // Independent server observation proves cancellation reached the
            // actual connection before checking that the caller is waiting.
            try await awaitedSSEWait { fixture.transportClosed() }
            let finishedWhileHeld = await progress.isFinished
            XCTAssertFalse(finishedWhileHeld)
            await progress.release()
            do { try await observation.value; XCTFail("Cancelled observer returned successfully") }
            catch { XCTAssertTrue(error is CancellationError) }
            let publications = await progress.publications
            XCTAssertEqual(publications, 0)
        } catch {
            observation.cancel()
            await session.invalidate()
            await progress.release()
            _ = await observation.result
            throw error
        }
    }

    func testAccountChangedAtFrameDeliveryClosesTransportWithoutCallingConsumer() async throws {
        let fixture = try AwaitedSSEFixture(changesAccount: true)
        defer { fixture.stop() }
        let client = try fixture.client(), session = AnyStreamSession()
        let progress = AwaitedSSEProgress()
        do {
            try await client.observeFrames(method: "GET", path: [fixture.eventPath],
                streamSession: session, maximumFrameBytes: 4096) { _ in
                    await progress.didPublish()
                }
            XCTFail("Foreign account delivered a frame")
        } catch { XCTAssertEqual(error as? AnyEngineError, .accountChanged) }
        try await awaitedSSEWait { fixture.transportClosed() }
        let publications = await progress.publications
        XCTAssertEqual(publications, 0)
        await session.invalidate()
    }
}

private actor AwaitedSSEProgress {
    private(set) var isHeld = false
    private(set) var isFinished = false
    private(set) var publications = 0
    private var released = false
    private var waiter: CheckedContinuation<Void, Never>?
    func holdCallback() async {
        isHeld = true
        if !released { await withCheckedContinuation { waiter = $0 } }
    }
    func release() { released = true; waiter?.resume(); waiter = nil }
    func didPublish() { publications += 1 }
    func didFinish() { isFinished = true }
}

private func awaitedSSEWait(_ predicate: @escaping @Sendable () async throws -> Bool) async throws {
    for _ in 0..<500 {
        if try await predicate() { return }
        try await Task.sleep(for: .milliseconds(20))
    }
    throw AnyLiveQueryError.invalidSequence("awaited SSE fixture timed out")
}

/// Same original Process/loopback convention as the Engine HTTP fixtures.
/// Mutable Process state is confined to setup/stop outside the observation;
/// callbacks read only immutable URLs. No credential is used or persisted.
private final class AwaitedSSEFixture: @unchecked Sendable {
    let eventPath = "events-" + UUID().uuidString
    private let process = Process()
    private let output = Pipe()
    private let directory: URL
    private let closed: URL
    private var port = 0

    init(changesAccount: Bool) throws {
        directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("pinkha-awaited-sse-" + UUID().uuidString, isDirectory: true)
        closed = directory.appendingPathComponent("transport-closed")
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        let source = directory.appendingPathComponent("server.py")
        try Self.server.write(to: source, atomically: true, encoding: .utf8)
        process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        process.arguments = ["python3", "-B", source.path, directory.path, eventPath,
                             changesAccount ? "change" : "same"]
        process.standardOutput = output; process.standardError = FileHandle.nullDevice
        do {
            try process.run()
            let line = String(data: output.fileHandleForReading.availableData, encoding: .utf8) ?? ""
            guard let value = Int(line.trimmingCharacters(in: .whitespacesAndNewlines)),
                  (1...65_535).contains(value) else { throw AnyEngineError.invalidEndpoint }
            port = value
        } catch {
            if process.isRunning { process.terminate() }
            if process.processIdentifier > 0 { process.waitUntilExit() }
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }
    func client() throws -> AnyHTTPClient {
        try .init(baseURL: URL(string: "http://127.0.0.1:\(port)")!, expectedAccountID: "sse-account")
    }
    func transportClosed() -> Bool { FileManager.default.fileExists(atPath: closed.path) }
    func stop() {
        if process.isRunning { process.terminate() }
        process.waitUntilExit()
        try? FileManager.default.removeItem(at: directory)
    }

    private static let server = #"""
import json, pathlib, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
root, event, mode = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
lock = threading.Lock()
auth_count = 0
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_count
        if self.path == '/v1/auth':
            with lock:
                auth_count += 1
                foreign = mode == 'change' and auth_count > 1
            data = json.dumps({'authorized': True, 'accountId': 'foreign' if foreign else 'sse-account'}).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path != '/' + event:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        try:
            self.wfile.write(b'event: snapshot\ndata: {}\n\n')
            self.wfile.flush()
            for _ in range(1500):
                time.sleep(0.02)
                self.wfile.write(b': keepalive\n\n')
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            (root / 'transport-closed').write_text('observed')
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
print(server.server_port, flush=True)
server.serve_forever()
"""#
}
#endif
