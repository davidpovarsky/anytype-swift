import Darwin
import Foundation
import UniformTypeIdentifiers
import XCTest
#if canImport(OriginalItemProviderFileValidation)
@testable import OriginalItemProviderFileValidation
#else
@testable import Anytype
#endif

/// The original async extension is exercised through registered Foundation file
/// providers. Every input and destination belongs to this fixture's unique root.
final class NSItemProviderFilePreservationTests: XCTestCase {
    func testSequentialSameNameProvidersRetainBothOriginalFiles() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let first = Data([0, 1, 255]) + Data("first attachment".utf8)
        let second = Data([255, 0, 2]) + Data("second attachment".utf8)
        let firstInput = try fixture.input(first, name: "attachment.bin")
        let secondInput = try fixture.input(second, name: "attachment.bin")

        let firstURL = try await Self.provider(firstInput)
            .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: fixture.destination)
        XCTAssertEqual(try Data(contentsOf: firstURL), first)
        let secondURL = try await Self.provider(secondInput)
            .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: fixture.destination)

        XCTAssertNotEqual(firstURL.path, secondURL.path)
        XCTAssertEqual(firstURL.lastPathComponent, "attachment.bin")
        XCTAssertEqual(secondURL.lastPathComponent, "attachment.bin")
        XCTAssertEqual(try Data(contentsOf: firstURL), first)
        XCTAssertEqual(try Data(contentsOf: secondURL), second)
        XCTAssertEqual(try Data(contentsOf: firstInput), first)
        XCTAssertEqual(try Data(contentsOf: secondInput), second)
    }

    func testPreexistingSameNameFileIsNotReplacedByProvider() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let existing = Data("previous unpublished attachment".utf8)
        let incoming = Data("new attachment".utf8)
        let previous = fixture.destination.appendingPathComponent("attachment.bin")
        try existing.write(to: previous)
        let source = try fixture.input(incoming, name: "attachment.bin")

        let copied = try await Self.provider(source)
            .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: fixture.destination)

        XCTAssertNotEqual(copied.path, previous.path)
        XCTAssertEqual(copied.lastPathComponent, previous.lastPathComponent)
        XCTAssertEqual(try Data(contentsOf: previous), existing)
        XCTAssertEqual(try Data(contentsOf: copied), incoming)
        XCTAssertEqual(try Data(contentsOf: source), incoming)
    }

    func testConcurrentSameNameProvidersKeepEveryDistinctPayload() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let inputs = try (0..<8).map { index -> Input in
            let bytes = Data([UInt8(index), 0, 255])
                + Data(repeating: UInt8(65 + index), count: 32_768)
            return Input(url: try fixture.input(bytes, name: "attachment.bin"), bytes: bytes)
        }
        let destination = fixture.destination
        let outcomes = await withTaskGroup(of: Outcome.self, returning: [Outcome].self) { group in
            for input in inputs {
                group.addTask {
                    do {
                        let url = try await Self.provider(input.url)
                            .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: destination)
                        return .copied(url, input.bytes)
                    } catch {
                        return .failed(String(reflecting: error))
                    }
                }
            }
            var values = [Outcome]()
            for await value in group { values.append(value) }
            return values
        }

        let copied = outcomes.compactMap { value -> (URL, Data)? in
            if case let .copied(url, bytes) = value { return (url, bytes) }
            return nil
        }
        let failures = outcomes.compactMap { value -> String? in
            if case let .failed(message) = value { return message }
            return nil
        }
        XCTAssertEqual(copied.count, inputs.count, failures.joined(separator: "\n"))
        XCTAssertEqual(Set(copied.map { $0.0.path }).count, inputs.count)
        for (url, expected) in copied {
            XCTAssertEqual(url.lastPathComponent, "attachment.bin")
            do {
                XCTAssertEqual(try Data(contentsOf: url), expected)
            } catch {
                XCTFail("Previously returned import disappeared: \(error)")
            }
        }
        for input in inputs { XCTAssertEqual(try Data(contentsOf: input.url), input.bytes) }
    }

    func testRegisteredSourceAlreadyInsideCacheKeepsItsBytesAndIdentity() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let bytes = Data([255, 0, 7]) + Data("source already in feature cache".utf8)
        let source = fixture.destination.appendingPathComponent("attachment.bin")
        try bytes.write(to: source)
        let before = try FileManager.default.attributesOfItem(atPath: source.path)

        let copied = try await Self.provider(source)
            .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: fixture.destination)

        XCTAssertNotEqual(copied.path, source.path)
        XCTAssertEqual(copied.lastPathComponent, source.lastPathComponent)
        XCTAssertEqual(try Data(contentsOf: source), bytes)
        XCTAssertEqual(try Data(contentsOf: copied), bytes)
        let after = try FileManager.default.attributesOfItem(atPath: source.path)
        XCTAssertEqual(before[.systemFileNumber] as? NSNumber, after[.systemFileNumber] as? NSNumber)
        XCTAssertEqual(before[.systemNumber] as? NSNumber, after[.systemNumber] as? NSNumber)
    }

    func testUnicodeBasenameAndBinaryBytesSurviveProviderTemporaryLifetime() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let name = "תּוֹרָה 👩🏽‍💻 %.bin"
        let bytes = Data((0...255).map(UInt8.init)) + Data("שָׁלוֹם".utf8)
        let source = try fixture.input(bytes, name: name)

        let copied = try await Self.provider(source)
            .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: fixture.destination)
        try FileManager.default.removeItem(at: source)

        XCTAssertEqual(Array(copied.lastPathComponent.utf8), Array(name.utf8))
        XCTAssertEqual(try Data(contentsOf: copied), bytes)
        XCTAssertEqual(copied.deletingLastPathComponent().deletingLastPathComponent(), fixture.destination)
    }

    func testProviderReportedErrorPreservesNativeErrorAndExistingFiles() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let marker = fixture.destination.appendingPathComponent("keep.bin")
        let bytes = Data("unpublished file must stay".utf8)
        try bytes.write(to: marker)
        let before = try FileManager.default.contentsOfDirectory(atPath: fixture.destination.path)
        let providerError = NSError(domain: "PinkhaProviderFixture", code: 47,
                                    userInfo: [NSLocalizedDescriptionKey: "fixture provider refused"])
        let provider = NSItemProvider()
        provider.registerFileRepresentation(forTypeIdentifier: UTType.data.identifier,
                                             fileOptions: [], visibility: .all) { completion in
            completion(nil, false, providerError)
            return nil
        }
        let observed: NSError? = await withCheckedContinuation { continuation in
            provider.loadFileRepresentation(forTypeIdentifier: UTType.data.identifier) { _, error in
                continuation.resume(returning: error as NSError?)
            }
        }
        let nativeError = try XCTUnwrap(observed)

        do {
            _ = try await provider.loadFileRepresentation(
                forTypeIdentifier: UTType.data.identifier, directory: fixture.destination)
            XCTFail("The original provider error must remain an error")
        } catch {
            let actual = error as NSError
            XCTAssertEqual(actual.domain, nativeError.domain)
            XCTAssertEqual(actual.code, nativeError.code)
            XCTAssertEqual(actual.localizedDescription, nativeError.localizedDescription)
            XCTAssertEqual(actual.userInfo[NSUnderlyingErrorKey] as? NSError,
                           nativeError.userInfo[NSUnderlyingErrorKey] as? NSError)
        }
        XCTAssertEqual(try Data(contentsOf: marker), bytes)
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: fixture.destination.path), before)
    }

    func testFileAtRequestedDirectoryIsPreservedOnActualIOFailure() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let blocked = fixture.root.appendingPathComponent("not-a-directory")
        let marker = Data("existing file at requested directory".utf8)
        try marker.write(to: blocked)
        let bytes = Data("incoming".utf8)
        let source = try fixture.input(bytes, name: "attachment.bin")

        do {
            _ = try await Self.provider(source)
                .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: blocked)
            XCTFail("A file cannot become the feature directory")
        } catch {
            XCTAssertEqual(try Data(contentsOf: blocked), marker)
            XCTAssertEqual(try Data(contentsOf: source), bytes)
        }
        XCTAssertEqual(try Data(contentsOf: blocked), marker)
    }

    func testReadOnlyDirectoryFailureRetainsEarlierImportsAndSource() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let marker = fixture.destination.appendingPathComponent("keep.bin")
        let earlier = Data("keep earlier unpublished import".utf8)
        try earlier.write(to: marker)
        let incoming = Data("new input".utf8)
        let source = try fixture.input(incoming, name: "attachment.bin")
        let before = try FileManager.default.contentsOfDirectory(atPath: fixture.destination.path)
        try FileManager.default.setAttributes([.posixPermissions: 0o555],
                                              ofItemAtPath: fixture.destination.path)
        defer {
            try? FileManager.default.setAttributes([.posixPermissions: 0o755],
                                                   ofItemAtPath: fixture.destination.path)
        }

        do {
            _ = try await Self.provider(source)
                .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: fixture.destination)
            XCTFail("A genuinely read-only feature directory must reject a new import")
        } catch {
            XCTAssertEqual(try Data(contentsOf: marker), earlier)
            XCTAssertEqual(try Data(contentsOf: source), incoming)
        }
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: fixture.destination.path), before)
    }

    func testFailedCopyRemovesOnlyItsNewDirectoryAndRetainsEarlierFiles() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let pathLimit = Int(pathconf(fixture.root.path, _PC_PATH_MAX))
        XCTAssertGreaterThan(pathLimit, 512)
        XCTAssertLessThanOrEqual(pathLimit, 16_384)
        var directory = fixture.root.resolvingSymlinksInPath()
        let targetLength = pathLimit - 80
        while directory.path.utf8.count < targetLength {
            let count = min(80, targetLength - directory.path.utf8.count - 1)
            guard count > 0 else { break }
            directory.appendPathComponent(String(repeating: "p", count: count), isDirectory: true)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        }
        // Verify with the actual filesystem that a unique staging directory fits.
        // A valid 164-byte provider basename then makes only the final copy path
        // exceed the native path limit, exercising a real post-allocation error.
        let probe = directory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: probe, withIntermediateDirectories: false)
        try FileManager.default.removeItem(at: probe)
        let marker = directory.appendingPathComponent("keep")
        let earlier = Data("retain preexisting neighbor".utf8)
        try earlier.write(to: marker)
        let bytes = Data([0, 255, 1, 2, 3])
        let source = try fixture.input(bytes, name: String(repeating: "n", count: 160) + ".bin")
        let before = try FileManager.default.contentsOfDirectory(atPath: directory.path)

        do {
            _ = try await Self.provider(source)
                .loadFileRepresentation(forTypeIdentifier: UTType.data.identifier, directory: directory)
            XCTFail("The genuine native destination path limit must reject the final copy")
        } catch {
            var current: NSError? = error as NSError
            var observedPathLimit = false
            for _ in 0..<8 {
                guard let value = current else { break }
                if value.domain == NSPOSIXErrorDomain && value.code == Int(ENAMETOOLONG) {
                    observedPathLimit = true
                }
                current = value.userInfo[NSUnderlyingErrorKey] as? NSError
            }
            XCTAssertTrue(observedPathLimit, "Expected real path-limit I/O error: \(error)")
        }
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: directory.path), before)
        XCTAssertEqual(try Data(contentsOf: marker), earlier)
        XCTAssertEqual(try Data(contentsOf: source), bytes)
    }

    private static func provider(_ input: URL) -> NSItemProvider {
        let provider = NSItemProvider()
        provider.registerFileRepresentation(
            forTypeIdentifier: UTType.data.identifier,
            fileOptions: [],
            visibility: .all
        ) { completion in
            completion(input, false, nil)
            return nil
        }
        return provider
    }

    private struct Input: Sendable {
        let url: URL
        let bytes: Data
    }

    private enum Outcome: Sendable {
        case copied(URL, Data)
        case failed(String)
    }

    private struct Fixture {
        let root: URL
        let destination: URL

        init() throws {
            root = FileManager.default.temporaryDirectory
                .appendingPathComponent("PinkhaProviderFiles-" + UUID().uuidString, isDirectory: true)
            destination = root.appendingPathComponent("imports", isDirectory: true)
            try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
        }

        func input(_ bytes: Data, name: String) throws -> URL {
            let directory = root.appendingPathComponent(UUID().uuidString, isDirectory: true)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
            let url = directory.appendingPathComponent(name, isDirectory: false)
            try bytes.write(to: url)
            return url
        }

        func remove() {
            try? FileManager.default.removeItem(at: root)
        }
    }
}
