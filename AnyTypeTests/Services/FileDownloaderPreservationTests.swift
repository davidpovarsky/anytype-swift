import Foundation
import Network
import XCTest
#if canImport(Anytype)
@testable import Anytype
#else
@testable import OriginalFileDownloadValidation
#endif

@MainActor
final class FileDownloaderPreservationTests: XCTestCase {
    func testRepeatedDownloadsKeepDistinctFilesAndBothOriginalContents() async throws {
        let name = "PinkhaDownload-\(UUID().uuidString).bin"
        let firstBytes = Data((0..<4097).map { UInt8($0 % 251) })
        let secondBytes = Data((0..<8195).map { UInt8(($0 + 71) % 253) })
        let firstServer = try DownloadPreservationHTTPFixture(body: firstBytes, filename: name)
        let secondServer = try DownloadPreservationHTTPFixture(body: secondBytes, filename: name)
        let firstOutput = DownloadPreservationOutput()
        let secondOutput = DownloadPreservationOutput()
        defer {
            firstServer.stop()
            secondServer.stop()
            firstOutput.removeSyntheticFiles(named: name)
            secondOutput.removeSyntheticFiles(named: name)
        }

        let firstAddress = try await firstServer.start()
        let firstModel = FileDownloadingViewModel(url: firstAddress, output: firstOutput)
        let firstURL = try await firstOutput.downloadedURL()
        XCTAssertEqual(try Data(contentsOf: firstURL), firstBytes)

        let secondAddress = try await secondServer.start()
        let secondModel = FileDownloadingViewModel(url: secondAddress, output: secondOutput)
        let secondURL = try await secondOutput.downloadedURL()
        defer { withExtendedLifetime((firstModel, secondModel)) {} }

        XCTAssertNotEqual(firstURL.resolvingSymlinksInPath(), secondURL.resolvingSymlinksInPath())
        XCTAssertEqual(firstURL.lastPathComponent, name)
        XCTAssertEqual(secondURL.lastPathComponent, name)
        XCTAssertEqual(try Data(contentsOf: firstURL), firstBytes,
                       "The first document-picker handoff must remain readable after another download")
        XCTAssertEqual(try Data(contentsOf: secondURL), secondBytes)
        XCTAssertEqual(firstOutput.deliveredURLs.count, 1)
        XCTAssertEqual(secondOutput.deliveredURLs.count, 1)
    }

    func testExistingSyntheticTemporaryFileIsNotReplacedByDownload() async throws {
        let name = "PinkhaDownload-\(UUID().uuidString).bin"
        let existingURL = FileManager.default.temporaryDirectory.appendingPathComponent(name)
        let existingBytes = Data("previous independently owned file".utf8)
        let downloadedBytes = Data("new downloaded attachment".utf8)
        XCTAssertFalse(FileManager.default.fileExists(atPath: existingURL.path))
        try existingBytes.write(to: existingURL, options: .withoutOverwriting)
        let server = try DownloadPreservationHTTPFixture(body: downloadedBytes, filename: name)
        let output = DownloadPreservationOutput()
        defer {
            server.stop()
            output.removeSyntheticFiles(named: name)
            try? FileManager.default.removeItem(at: existingURL)
        }

        let address = try await server.start()
        let model = FileDownloadingViewModel(url: address, output: output)
        let downloadedURL = try await output.downloadedURL()
        defer { withExtendedLifetime(model) {} }

        XCTAssertNotEqual(existingURL.resolvingSymlinksInPath(), downloadedURL.resolvingSymlinksInPath())
        XCTAssertEqual(try Data(contentsOf: existingURL), existingBytes,
                       "A download must not delete an unrelated file with the same suggested filename")
        XCTAssertEqual(try Data(contentsOf: downloadedURL), downloadedBytes)
        XCTAssertEqual(downloadedURL.lastPathComponent, name)
        XCTAssertEqual(output.deliveredURLs.count, 1)
    }

    func testSuccessfulDownloadPreservesSuggestedFilenameAndExactBinaryBytes() async throws {
        let name = "PinkhaDownload-\(UUID().uuidString) original document (1).bin"
        let expected = Data((0..<16387).map { UInt8($0 % 256) })
        let server = try DownloadPreservationHTTPFixture(body: expected, filename: name)
        let output = DownloadPreservationOutput()
        defer {
            server.stop()
            output.removeSyntheticFiles(named: name)
        }

        let address = try await server.start()
        let model = FileDownloadingViewModel(url: address, output: output)
        let location = try await output.downloadedURL()
        defer { withExtendedLifetime(model) {} }

        XCTAssertEqual(location.lastPathComponent, name)
        XCTAssertEqual(try Data(contentsOf: location), expected)
        XCTAssertFalse(model.isErrorOccured)
        XCTAssertEqual(output.deliveredURLs.count, 1)
        XCTAssertEqual(output.closeRequests, 0)
    }
    func testMissingAndEmptySuggestedNamesKeepBytesOutsideSharedTemporaryRoot() throws {
        let files = try DownloadPreservationFiles()
        defer { files.removeSyntheticFiles() }
        let sharedRoot = FileManager.default.temporaryDirectory.resolvingSymlinksInPath()
        let witness = try files.source(bytes: Data("retained witness \(UUID())".utf8))
        let witnessBytes = try Data(contentsOf: witness)

        let names: [String?] = [nil, "", ".", ".."]
        for name in names {
            let bytes = Data("missing-name payload \(UUID())".utf8)
            let source = try files.source(bytes: bytes)
            let destination = try FileDownloader.moveDownloadedFile(
                at: source, suggestedFilename: name)
            files.record(destination, bytes: bytes)

            XCTAssertEqual(destination.lastPathComponent, "download")
            XCTAssertNotEqual(destination.deletingLastPathComponent().resolvingSymlinksInPath(), sharedRoot)
            XCTAssertEqual(try Data(contentsOf: destination), bytes)
            XCTAssertFalse(FileManager.default.fileExists(atPath: source.path))
            XCTAssertEqual(try Data(contentsOf: witness), witnessBytes)
        }
    }

    func testPathAndNULNamesCannotEscapeOwnedHandoffDirectory() throws {
        let files = try DownloadPreservationFiles()
        defer { files.removeSyntheticFiles() }
        let witness = try files.source(bytes: Data("path witness \(UUID())".utf8))
        let witnessBytes = try Data(contentsOf: witness)
        let names = ["../escape-\(UUID()).bin", "nested/attachment.bin", witness.path, "before\0after"]

        for name in names {
            let bytes = Data("unsafe-name payload \(UUID())".utf8)
            let source = try files.source(bytes: bytes)
            let destination = try FileDownloader.moveDownloadedFile(
                at: source, suggestedFilename: name)
            files.record(destination, bytes: bytes)

            XCTAssertEqual(destination.lastPathComponent, "download")
            XCTAssertNotEqual(destination.resolvingSymlinksInPath(), witness.resolvingSymlinksInPath())
            XCTAssertEqual(try Data(contentsOf: destination), bytes)
            XCTAssertEqual(try Data(contentsOf: witness), witnessBytes)
        }
    }

    func testUnicodeAndLiteralPercentSuggestedNamesArePreserved() throws {
        let files = try DownloadPreservationFiles()
        defer { files.removeSyntheticFiles() }
        let names = [
            "מקור \(UUID()) 100%25.pdf",
            "Cafe\u{301} \(UUID()) 📖.bin",
            "literal%2Fseparator \(UUID()).txt",
            "back\\slash \(UUID()).bin"
        ]

        for name in names {
            let bytes = Data("named payload \(UUID())".utf8)
            let source = try files.source(bytes: bytes)
            let destination = try FileDownloader.moveDownloadedFile(
                at: source, suggestedFilename: name)
            files.record(destination, bytes: bytes)

            XCTAssertTrue(destination.lastPathComponent.utf8.elementsEqual(name.utf8))
            XCTAssertEqual(try Data(contentsOf: destination), bytes)
        }
    }

    func testFailedMoveKeepsAnEarlierSuccessfulHandoffReadable() throws {
        let files = try DownloadPreservationFiles()
        defer { files.removeSyntheticFiles() }
        let name = "PinkhaDownload-\(UUID()).bin"
        let bytes = Data("retained successful handoff \(UUID())".utf8)
        let source = try files.source(bytes: bytes)
        let first = try FileDownloader.moveDownloadedFile(at: source, suggestedFilename: name)
        files.record(first, bytes: bytes)
        XCTAssertFalse(FileManager.default.fileExists(atPath: source.path))

        XCTAssertThrowsError(try FileDownloader.moveDownloadedFile(
            at: source, suggestedFilename: name))
        XCTAssertEqual(try Data(contentsOf: first), bytes)
        XCTAssertEqual(first.lastPathComponent, name)
    }

    func testConcurrentSameNameMovesKeepEveryIndependentFile() async throws {
        let files = try DownloadPreservationFiles()
        defer { files.removeSyntheticFiles() }
        let name = "PinkhaDownload-\(UUID()).bin"
        let inputs: [(URL, Data)] = try (0..<16).map { index in
            let bytes = Data("concurrent \(index) \(UUID())".utf8)
            return (try files.source(bytes: bytes), bytes)
        }
        var delivered: [(URL, Data)] = []
        try await withThrowingTaskGroup(of: (URL, Data).self) { group in
            for (source, bytes) in inputs {
                group.addTask {
                    let destination = try FileDownloader.moveDownloadedFile(
                        at: source, suggestedFilename: name)
                    return (destination, bytes)
                }
            }
            for try await (destination, bytes) in group {
                files.record(destination, bytes: bytes)
                delivered.append((destination, bytes))
            }
        }

        XCTAssertEqual(delivered.count, inputs.count)
        XCTAssertEqual(Set(delivered.map { $0.0.resolvingSymlinksInPath() }).count, inputs.count)
        for (destination, bytes) in delivered {
            XCTAssertEqual(destination.lastPathComponent, name)
            XCTAssertEqual(try Data(contentsOf: destination), bytes)
        }
        for (source, _) in inputs {
            XCTAssertFalse(FileManager.default.fileExists(atPath: source.path))
        }
    }

}

private enum DownloadPreservationFixtureError: Error {
    case unavailablePort
    case stopped
    case missingCallback
}

// This is the original protocol's test observation boundary. Production calls
// the real UIKit view model, URLSession download delegate and original helper.
@MainActor
private final class DownloadPreservationOutput: FileDownloadingModuleOutput {
    private(set) var deliveredURLs: [URL] = []
    private(set) var closeRequests = 0
    private var result: Result<URL, any Error>?
    private var continuation: CheckedContinuation<URL, any Error>?
    private var timeout: Task<Void, Never>?

    func didDownloadFileTo(_ url: URL) {
        deliveredURLs.append(url)
        complete(.success(url))
    }

    func didAskToClose() {
        closeRequests += 1
    }

    func downloadedURL() async throws -> URL {
        if let result { return try result.get() }
        return try await withCheckedThrowingContinuation { continuation in
            precondition(self.continuation == nil)
            self.continuation = continuation
            timeout = Task { @MainActor [weak self] in
                do {
                    try await Task.sleep(for: .seconds(10))
                    self?.complete(.failure(DownloadPreservationFixtureError.missingCallback))
                } catch {}
            }
        }
    }

    func removeSyntheticFiles(named name: String) {
        precondition(name.hasPrefix("PinkhaDownload-"))
        for url in Set(deliveredURLs) where url.lastPathComponent == name {
            try? FileManager.default.removeItem(at: url)
        }
    }

    private func complete(_ result: Result<URL, any Error>) {
        guard self.result == nil else { return }
        self.result = result
        timeout?.cancel()
        timeout = nil
        let continuation = continuation
        self.continuation = nil
        continuation?.resume(with: result)
    }
}

// A real loopback-only HTTP endpoint. This does not substitute URLSession,
// its response, the original protocol, a storage engine or any SDK model.
@MainActor
private final class DownloadPreservationHTTPFixture {
    private let listener: NWListener
    private let queue = DispatchQueue(label: "Pinkha.DownloadPreservation.HTTP.\(UUID().uuidString)")
    private let response: Data
    private var connections: [ObjectIdentifier: NWConnection] = [:]
    private var ready: CheckedContinuation<URL, any Error>?
    private var isStopped = false

    init(body: Data, filename: String) throws {
        let parameters = NWParameters.tcp
        parameters.requiredLocalEndpoint = .hostPort(host: .ipv4(.loopback), port: .any)
        listener = try NWListener(using: parameters)
        let encodedName = filename.addingPercentEncoding(
            withAllowedCharacters: CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._")
        )!
        let headers: [String] = [
            "HTTP/1.1 200 OK",
            "Content-Type: application/octet-stream",
            "Content-Length: \(body.count)",
            "Content-Disposition: attachment; filename*=UTF-8''\(encodedName)",
            "Connection: close",
            "",
            ""
        ]
        var message = Data(headers.joined(separator: "\r\n").utf8)
        message.append(body)
        response = message
    }

    func start() async throws -> URL {
        try await withCheckedThrowingContinuation { continuation in
            precondition(ready == nil)
            ready = continuation
            listener.stateUpdateHandler = { [weak self] state in
                Task { @MainActor in self?.stateChanged(state) }
            }
            listener.newConnectionHandler = { [weak self] connection in
                Task { @MainActor in
                    guard let self, !self.isStopped else { connection.cancel(); return }
                    self.connections[ObjectIdentifier(connection)] = connection
                    connection.start(queue: self.queue)
                    self.receiveRequest(on: connection, prefix: Data())
                }
            }
            listener.start(queue: queue)
        }
    }

    func stop() {
        guard !isStopped else { return }
        isStopped = true
        listener.cancel()
        for connection in connections.values { connection.cancel() }
        connections.removeAll()
        let ready = ready
        self.ready = nil
        ready?.resume(throwing: DownloadPreservationFixtureError.stopped)
    }

    private func stateChanged(_ state: NWListener.State) {
        guard let ready else { return }
        switch state {
        case .ready:
            self.ready = nil
            guard let port = listener.port,
                  let url = URL(string: "http://127.0.0.1:\(port.rawValue)/attachment.bin") else {
                ready.resume(throwing: DownloadPreservationFixtureError.unavailablePort)
                return
            }
            ready.resume(returning: url)
        case .failed(let error):
            self.ready = nil
            ready.resume(throwing: error)
        case .cancelled:
            self.ready = nil
            ready.resume(throwing: DownloadPreservationFixtureError.stopped)
        default:
            break
        }
    }

    private func receiveRequest(on connection: NWConnection, prefix: Data) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 16384) { [weak self] data, _, isComplete, error in
            Task { @MainActor in
                guard let self, !self.isStopped else { connection.cancel(); return }
                let request = prefix + (data ?? Data())
                if request.range(of: Data("\r\n\r\n".utf8)) != nil {
                    connection.send(content: self.response, completion: .contentProcessed { [weak self] _ in
                        Task { @MainActor in
                            connection.cancel()
                            self?.connections.removeValue(forKey: ObjectIdentifier(connection))
                        }
                    })
                } else if error != nil || isComplete || request.count > 65536 {
                    connection.cancel()
                    self.connections.removeValue(forKey: ObjectIdentifier(connection))
                } else {
                    self.receiveRequest(on: connection, prefix: request)
                }
            }
        }
    }
}

@MainActor
private final class DownloadPreservationFiles {
    private let root: URL
    private var handoffs: [(URL, Data)] = []

    init() throws {
        root = FileManager.default.temporaryDirectory
            .appendingPathComponent("PinkhaDownloadFixture-\(UUID())", isDirectory: true)
        guard !FileManager.default.fileExists(atPath: root.path) else {
            throw CocoaError(.fileWriteFileExists)
        }
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
    }

    func source(bytes: Data) throws -> URL {
        let url = root.appendingPathComponent(UUID().uuidString, isDirectory: false)
        try bytes.write(to: url, options: .withoutOverwriting)
        return url
    }

    func record(_ url: URL, bytes: Data) {
        handoffs.append((url, bytes))
    }

    func removeSyntheticFiles() {
        // Only remove known files with this fixture's unique bytes. Never
        // remove a returned parent directory, even after a failed assertion.
        for (url, bytes) in handoffs where (try? Data(contentsOf: url)) == bytes {
            try? FileManager.default.removeItem(at: url)
        }
        try? FileManager.default.removeItem(at: root)
    }
}
