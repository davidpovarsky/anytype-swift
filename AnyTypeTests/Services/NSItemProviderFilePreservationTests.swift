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
