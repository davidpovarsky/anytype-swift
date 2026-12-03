#if DEBUG && PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE && canImport(Darwin)
import Foundation
import Darwin
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Private, separately selected control of one real Go HTTP fixture. This type
/// cannot produce a native envelope or install an observation in the journal.
enum NativeStructuralCompleteHTTPBridge {
    static let protocolName = "pinkha-native-complete-status-drain-http-v1"

    struct Failure: Error, Sendable {
        let message: String
        init(_ message: String) { self.message = message }
    }

    struct Handshake: Decodable, Sendable {
        let protocolName, nonce, baseURL, controlPath: String
        let accountID, networkID, spaceID, objectID, epochCID, operationID: String
        let controlToken, nativeSourceCommit, gateInputSHA256: String
        let request, proposal: AnyJSON

        enum CodingKeys: String, CodingKey {
            case protocolName = "protocol"
            case nonce, baseURL, controlPath, accountID, networkID, spaceID
            case objectID, epochCID, operationID, controlToken
            case nativeSourceCommit, gateInputSHA256, request, proposal
        }
    }

    struct Input: Sendable {
        let handshake: Handshake
        let handshakeSHA256: String
        let endpoint: URL
        let result: URL
        let journalParent: URL
    }

    static func require(_ condition: Bool, _ message: String) throws {
        if !condition { throw Failure(message) }
    }

    static func hex(_ value: String, count: Int) -> Bool {
        value.utf8.count == count && value.utf8.allSatisfy {
            (48...57).contains($0) || (97...102).contains($0)
        }
    }

    static func load() throws -> Input {
        let env = ProcessInfo.processInfo.environment
        guard let sourcePath = env["PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE"],
              let expectedSHA = env["PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE_SHA256"],
              let expectedSource = env["PINKHA_STRUCTURAL_COMPLETE_SWIFT_NATIVE_SOURCE"],
              let expectedGate = env["PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256"],
              let resultPath = env["PINKHA_STRUCTURAL_COMPLETE_SWIFT_RESULT"],
              let evidencePath = env["PINKHA_STRUCTURAL_COMPLETE_SWIFT_EVIDENCE_DIR"] else {
            throw Failure("explicit original native bridge inputs are required")
        }
        try require(hex(expectedSHA, count: 64) && hex(expectedSource, count: 40) &&
                    hex(expectedGate, count: 64), "pinned bridge provenance is required")
        let source = URL(fileURLWithPath: sourcePath)
        let result = URL(fileURLWithPath: resultPath)
        let evidence = URL(fileURLWithPath: evidencePath, isDirectory: true)
        for path in [sourcePath, resultPath, evidencePath] {
            try require(path.hasPrefix("/"), "absolute private bridge paths required")
        }
        try privateDirectory(source.deletingLastPathComponent())
        try privateDirectory(result.deletingLastPathComponent())
        try privateDirectory(evidence)
        try require(source.standardizedFileURL != result.standardizedFileURL &&
                    !FileManager.default.fileExists(atPath: result.path), "fresh exclusive result required")
        let raw = try readPrivateFile(source, maximum: 1 << 20)
        try require(AnyContentDigest.sha256(raw) == expectedSHA, "handshake bytes differ from admitted input")
        let value = try JSONDecoder().decode(AnyJSON.self, from: raw)
        let keys: Set<String> = ["protocol", "nonce", "baseURL", "controlPath",
            "accountID", "networkID", "spaceID", "objectID", "epochCID", "operationID",
            "controlToken", "nativeSourceCommit", "gateInputSHA256", "request", "proposal"]
        try require(value.object.map { Set($0.keys) } == keys, "closed private handshake required")
        let h = try JSONDecoder().decode(Handshake.self, from: raw)
        try require(h.protocolName == protocolName && hex(h.nonce, count: 32) &&
                    hex(h.controlToken, count: 64) && h.nativeSourceCommit == expectedSource &&
                    h.gateInputSHA256 == expectedGate, "native bridge provenance mismatch")
        guard let endpoint = URL(string: h.baseURL) else { throw Failure("invalid bridge endpoint") }
        try require(endpoint.scheme == "http" && endpoint.host == "127.0.0.1" &&
                    endpoint.port != nil && endpoint.user == nil && endpoint.password == nil &&
                    endpoint.query == nil && endpoint.fragment == nil &&
                    (endpoint.path.isEmpty || endpoint.path == "/"),
                    "unchanged literal loopback endpoint required")
        try require(h.controlPath == "/__pinkha_complete_drain/" + h.nonce,
                    "fixture control must name the same nonce")
        for id in [h.accountID, h.networkID, h.spaceID, h.objectID, h.epochCID] {
            _ = try AnyStructuralContract.id(id)
        }
        _ = try AnyStructuralContract.digest(h.operationID)
        try require(h.request["Contract"]?.string == AnyStructuralCompleteWindowContract.contract &&
                    h.request["Request"]?["ObjectID"]?.string == h.objectID &&
                    h.request["Request"]?["EpochCID"]?.string == h.epochCID &&
                    h.request["Request"]?["OperationID"]?.string == h.operationID &&
                    h.request["Request"]?["Action"]?.string == "edit",
                    "actual original complete edit request required")
        try require(try AnyStructuralContract.same(h.proposal["Request"] ?? .null, h.request),
                    "actual native proposal must echo the unchanged request")
        let parent = evidence.appendingPathComponent("swift-complete-drain-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
                                               attributes: [.posixPermissions: 0o700])
        // Retain the real protected journal on both success and failure.
        return .init(handshake: h, handshakeSHA256: expectedSHA, endpoint: endpoint,
                     result: result, journalParent: parent)
    }

    private static func privateDirectory(_ url: URL) throws {
        try require(url.standardizedFileURL == url.resolvingSymlinksInPath().standardizedFileURL,
                    "private bridge parent cannot be a symbolic link")
        var info = stat()
        try require(lstat(url.path, &info) == 0 && (info.st_mode & S_IFMT) == S_IFDIR &&
                    info.st_uid == geteuid() && (info.st_mode & 0o077) == 0,
                    "owned private bridge directory required")
    }

    private static func readPrivateFile(_ url: URL, maximum: Int) throws -> Data {
        let fd = Darwin.open(url.path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
        try require(fd >= 0, "private handshake cannot be opened")
        defer { Darwin.close(fd) }
        var info = stat()
        try require(fstat(fd, &info) == 0 && (info.st_mode & S_IFMT) == S_IFREG &&
                    info.st_uid == geteuid() && (info.st_mode & 0o077) == 0 &&
                    info.st_nlink == 1 && info.st_size > 0 && info.st_size <= Int64(maximum),
                    "bounded owned private handshake required")
        var bytes = Data(count: Int(info.st_size))
        try bytes.withUnsafeMutableBytes { buffer in
            var offset = 0
            while offset < buffer.count {
                let count = Darwin.read(fd, buffer.baseAddress!.advanced(by: offset), buffer.count - offset)
                if count < 0 && errno == EINTR { continue }
                try require(count > 0, "private handshake changed during read")
                offset += count
            }
        }
        var final = stat()
        try require(fstat(fd, &final) == 0 && final.st_size == info.st_size &&
                    final.st_ino == info.st_ino && final.st_dev == info.st_dev,
                    "private handshake identity changed")
        return bytes
    }

    static func write(_ result: AnyJSON, to destination: URL) throws {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        let raw = try encoder.encode(result)
        try require(!raw.isEmpty && raw.count <= 1 << 20, "bounded complete result required")
        let temporary = destination.deletingLastPathComponent()
            .appendingPathComponent(".complete-drain-" + UUID().uuidString)
        defer { try? FileManager.default.removeItem(at: temporary) }
        try raw.write(to: temporary, options: .withoutOverwriting)
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: temporary.path)
        try FileManager.default.linkItem(at: temporary, to: destination)
    }

    actor Progress {
        private var operationDone = false
        private var drained = false
        func operationFinished() { operationDone = true }
        func drainFinished() { drained = true }
        func snapshot() -> (operationDone: Bool, drained: Bool) { (operationDone, drained) }
    }

    struct Control: Sendable {
        let input: Input
        func status() async throws -> AnyJSON { try await send("GET", "status", expected: 200) }
        func releaseStatus() async throws { _ = try await send("POST", "release-status", expected: 204) }
        func releasePostflight() async throws { _ = try await send("POST", "release-postflight", expected: 204) }
        func releaseAll() async {
            try? await releaseStatus()
            try? await releasePostflight()
        }
        func wait(_ predicate: @Sendable (AnyJSON) -> Bool) async throws -> AnyJSON {
            let deadline = ContinuousClock.now.advanced(by: .seconds(20))
            while ContinuousClock.now < deadline {
                try Task.checkCancellation()
                let value = try await status()
                try require(value["failure"]?.string == "", "original bridge failed before expected boundary")
                if predicate(value) { return value }
                try await Task.sleep(nanoseconds: 25_000_000)
            }
            throw Failure("actual original HTTP boundary was not observed")
        }
        private final class RejectRedirects: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
            func urlSession(_ session: URLSession, task: URLSessionTask,
                            willPerformHTTPRedirection response: HTTPURLResponse,
                            newRequest request: URLRequest,
                            completionHandler: @escaping @Sendable (URLRequest?) -> Void) {
                completionHandler(nil)
            }
        }
        private func send(_ method: String, _ role: String, expected: Int) async throws -> AnyJSON {
            guard var components = URLComponents(url: input.endpoint, resolvingAgainstBaseURL: false) else {
                throw Failure("invalid original control endpoint")
            }
            components.path = input.handshake.controlPath + "/" + role
            guard let url = components.url else { throw Failure("invalid fixture control path") }
            var request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 10)
            request.httpMethod = method
            request.setValue(input.handshake.nonce, forHTTPHeaderField: "X-Pinkha-Complete-Drain-Nonce")
            request.setValue(input.handshake.controlToken, forHTTPHeaderField: "X-Any-Control-Token")
            let configuration = URLSessionConfiguration.ephemeral
            configuration.httpShouldSetCookies = false
            configuration.urlCache = nil
            let session = URLSession(configuration: configuration, delegate: RejectRedirects(), delegateQueue: nil)
            defer { session.invalidateAndCancel() }
            let (data, response) = try await session.data(for: request)
            guard let http = response as? HTTPURLResponse else { throw Failure("missing fixture HTTP response") }
            try require(http.statusCode == expected && response.url == url && data.count <= 128 << 10,
                        "owned fixture control refused")
            if expected == 204 { return .null }
            let value = try JSONDecoder().decode(AnyJSON.self, from: data)
            try require(value["protocol"]?.string == protocolName &&
                        value["nonce"]?.string == input.handshake.nonce,
                        "fixture control response changed owner")
            return value
        }
    }
}
#endif
