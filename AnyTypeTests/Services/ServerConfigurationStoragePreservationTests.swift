import AnytypeCore
import Combine
import Darwin
import Foundation
import XCTest
#if canImport(OriginalServerConfigurationValidation)
@testable import OriginalServerConfigurationValidation
#else
@testable import Anytype
#endif

/// Exact original storage, actual UserDefaultStorage and real filesystem I/O.
/// All directories and preference keys belong exclusively to each fixture.
/// The authorized-copy phase is tested separately from document-picker access.
final class ServerConfigurationStoragePreservationTests: XCTestCase {
    func testMissingCopySourcePreservesInstalledFileAndSelectionWithoutPublishing() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let original = Data("network: original\n".utf8)
        let name = "Selected.yml"
        let destination = try fixture.installFile(name, data: original)
        fixture.selection.value = .file(name)
        let storage = fixture.makeStorage()
        let events = Counter()
        let observation = storage.installedConfigurationsPublisher.sink { events.increment() }
        defer { observation.cancel() }
        let source = fixture.root.appendingPathComponent("Missing", isDirectory: true)
            .appendingPathComponent(name)
        XCTAssertFalse(FileManager.default.fileExists(atPath: source.path))
        XCTAssertThrowsError(try storage.installAuthorizedConfiguration(from: source, setupAsCurrent: true))
        XCTAssertEqual(try? Data(contentsOf: destination), original)
        XCTAssertEqual(storage.currentConfiguration(), .file(name))
        XCTAssertEqual(fixture.reopenedSelection(), .file(name))
        XCTAssertEqual(events.value, 1, "A failed import must not announce installation")
    }

    func testReimportingInstalledFilePreservesExactBytes() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let bytes = Data([0, 255, 13, 10]) + Data("אותו קובץ — e\u{0301}\n".utf8)
        let destination = try fixture.installFile("Existing.yml", data: bytes)
        fixture.selection.value = .file("Existing.yml")
        let storage = fixture.makeStorage()
        XCTAssertNoThrow(try storage.installAuthorizedConfiguration(from: destination, setupAsCurrent: true))
        XCTAssertEqual(try? Data(contentsOf: destination), bytes)
        XCTAssertEqual(storage.currentConfiguration(), .file("Existing.yml"))
        try assertSameFile(try storage.currentConfigurationPath(), destination)
    }

    func testBase64ReplacementIsAtomicForConcurrentReaders() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let first = Data(("network: first\n" + String(repeating: "א", count: 131_072)).utf8)
        let second = Data(("network: second\n" + String(repeating: "ב", count: 131_072)).utf8)
        let destination = try fixture.installFile(Fixture.deeplinkName, data: first)
        fixture.selection.value = .file(Fixture.deeplinkName)
        let storage = fixture.makeStorage()
        let reads = ReaderObservations()
        let started = DispatchSemaphore(value: 0)
        let completed = DispatchGroup()
        completed.enter()
        DispatchQueue.global(qos: .userInitiated).async {
            defer { completed.leave() }
            started.signal()
            while reads.isReading {
                do {
                    let data = try Data(contentsOf: destination)
                    reads.record(data == first || data == second ? nil : "Partial/unexpected bytes: \(data.count)")
                } catch {
                    reads.record("Read failed: \(error)")
                }
            }
        }
        XCTAssertEqual(started.wait(timeout: .now() + 10), .success)
        do {
            for index in 0..<48 {
                let bytes = index.isMultiple(of: 2) ? second : first
                try storage.addConfiguration(fileBase64Content: bytes.base64EncodedString(), setupAsCurrent: true)
            }
        } catch {
            reads.stop()
            _ = completed.wait(timeout: .now() + 10)
            throw error
        }
        reads.stop()
        XCTAssertEqual(completed.wait(timeout: .now() + 10), .success)
        XCTAssertGreaterThan(reads.count, 0)
        XCTAssertEqual(reads.invalidCount, 0, reads.examples.joined(separator: "\n"))
        XCTAssertEqual(try Data(contentsOf: destination), first)
        XCTAssertEqual(fixture.reopenedSelection(), .file(Fixture.deeplinkName))
    }

    func testDirectoryAtYAMLPathIsRetainedWhenWriteFails() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let existing = try fixture.installFile(Fixture.deeplinkName, data: Data("original\n".utf8))
        fixture.selection.value = .file(Fixture.deeplinkName)
        let storage = fixture.makeStorage()
        // Change only this fixture after migration, exercising the install I/O.
        try FileManager.default.removeItem(at: existing)
        let directory = fixture.storagePath.appendingPathComponent(Fixture.deeplinkName, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        let witness = directory.appendingPathComponent("retained.bin")
        let bytes = Data([11, 0, 255, 19])
        try bytes.write(to: witness)
        let events = Counter()
        let observation = storage.installedConfigurationsPublisher.sink { events.increment() }
        defer { observation.cancel() }
        XCTAssertThrowsError(try storage.addConfiguration(
            fileBase64Content: Data("network: replacement\n".utf8).base64EncodedString(), setupAsCurrent: true))
        XCTAssertEqual(try? Data(contentsOf: witness), bytes)
        XCTAssertEqual(storage.currentConfiguration(), .file(Fixture.deeplinkName))
        XCTAssertEqual(fixture.reopenedSelection(), .file(Fixture.deeplinkName))
        XCTAssertEqual(events.value, 1)
    }

    func testValidationReadFailureRetainsSelectedNetwork() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let name = "Selected.yml"
        let original = Data("network: retained\n".utf8)
        _ = try fixture.installFile(name, data: original)
        fixture.selection.value = .file(name)
        let storage = fixture.makeStorage()
        XCTAssertEqual(storage.currentConfiguration(), .file(name))
        let retainedDirectory = fixture.root.appendingPathComponent("RetainedServers", isDirectory: true)
        try FileManager.default.moveItem(at: fixture.storagePath, to: retainedDirectory)
        try Data("This is a file, so directory enumeration must fail.".utf8).write(to: fixture.storagePath)
        XCTAssertThrowsError(try FileManager.default.contentsOfDirectory(
            at: fixture.storagePath, includingPropertiesForKeys: nil))
        XCTAssertThrowsError(try ServerConfigurationStorage.validateServerFile(
            in: fixture.storagePath, selection: fixture.selection))
        XCTAssertEqual(fixture.selection.value, .file(name))
        XCTAssertEqual(fixture.reopenedSelection(), .file(name))
        XCTAssertEqual(try Data(contentsOf: retainedDirectory.appendingPathComponent(name)), original)
    }

    func testConfirmedMissingConfigurationKeepsOriginalAnytypeFallback() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        fixture.selection.value = .file("ActuallyMissing.yml")
        let storage = fixture.makeStorage()
        XCTAssertEqual(storage.currentConfiguration(), .anytype)
        XCTAssertEqual(fixture.reopenedSelection(), .anytype)
        XCTAssertNil(try storage.currentConfigurationPath())
        storage.setupCurrentConfiguration(config: .localOnly)
        XCTAssertEqual(storage.currentConfiguration(), .localOnly)
        XCTAssertNil(try storage.currentConfigurationPath())
    }

    func testSuccessfulBase64ReplacementPreservesExactUTF8AndReopens() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        _ = try fixture.installFile(Fixture.deeplinkName, data: Data("old\n".utf8))
        fixture.selection.value = .localOnly
        let storage = fixture.makeStorage()
        let events = Counter()
        let observation = storage.installedConfigurationsPublisher.sink { events.increment() }
        defer { observation.cancel() }
        let text = "network: שָׁלוֹם\r\ncomment: e\u{0301} % # ? 👩🏽‍💻\n"
        let bytes = Data(text.utf8)
        try storage.addConfiguration(fileBase64Content: bytes.base64EncodedString(), setupAsCurrent: true)
        let destination = fixture.storagePath.appendingPathComponent(Fixture.deeplinkName)
        XCTAssertEqual(try Data(contentsOf: destination), bytes)
        XCTAssertEqual(storage.currentConfiguration(), .file(Fixture.deeplinkName))
        XCTAssertEqual(fixture.reopenedSelection(), .file(Fixture.deeplinkName))
        let reopened = fixture.makeStorage()
        XCTAssertEqual(reopened.currentConfiguration(), .file(Fixture.deeplinkName))
        try assertSameFile(try reopened.currentConfigurationPath(), destination)
        XCTAssertEqual(events.value, 2)
    }

    func testMalformedBase64RetainsPreviousFileAndSelection() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let bytes = Data("network: retained\n".utf8)
        let destination = try fixture.installFile(Fixture.deeplinkName, data: bytes)
        fixture.selection.value = .file(Fixture.deeplinkName)
        let storage = fixture.makeStorage()
        XCTAssertThrowsError(try storage.addConfiguration(fileBase64Content: "%%% not base64", setupAsCurrent: true))
        XCTAssertEqual(try Data(contentsOf: destination), bytes)
        XCTAssertEqual(storage.currentConfiguration(), .file(Fixture.deeplinkName))
        XCTAssertEqual(fixture.reopenedSelection(), .file(Fixture.deeplinkName))
    }

    func testLegacyMigrationRetainsSelectedFile() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        try FileManager.default.createDirectory(at: fixture.legacyPath, withIntermediateDirectories: true)
        let bytes = Data("network: legacy\n".utf8)
        let name = "Legacy.yml"
        try bytes.write(to: fixture.legacyPath.appendingPathComponent(name))
        fixture.selection.value = .file(name)
        let storage = fixture.makeStorage()
        XCTAssertEqual(storage.currentConfiguration(), .file(name))
        XCTAssertEqual(fixture.reopenedSelection(), .file(name))
        let destination = fixture.storagePath.appendingPathComponent(name)
        try assertSameFile(try storage.currentConfigurationPath(), destination)
        XCTAssertEqual(try Data(contentsOf: destination), bytes)
        XCTAssertFalse(FileManager.default.fileExists(atPath: fixture.legacyPath.path))
    }

    func testMigrationConflictRetainsBothOriginalFilesAndSelection() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        try FileManager.default.createDirectory(at: fixture.legacyPath, withIntermediateDirectories: true)
        let first = Data("network: original\n".utf8)
        let second = Data("network: other\n".utf8)
        let name = "Selected.yml"
        try first.write(to: fixture.legacyPath.appendingPathComponent(name))
        let destination = try fixture.installFile(name, data: second)
        fixture.selection.value = .file(name)
        let storage = fixture.makeStorage()
        XCTAssertThrowsError(try storage.currentConfigurationPath())
        XCTAssertThrowsError(try storage.addConfiguration(fileBase64Content: first.base64EncodedString(), setupAsCurrent: true))
        XCTAssertEqual(try Data(contentsOf: fixture.legacyPath.appendingPathComponent(name)), first)
        XCTAssertEqual(try Data(contentsOf: destination), second)
        XCTAssertEqual(storage.currentConfiguration(), .file(name))
        XCTAssertEqual(fixture.reopenedSelection(), .file(name))
    }

    func testOriginalCodableRepresentationsRoundTripWithoutSchemaChange() throws {
        let values: [(NetworkServerConfig, String)] = [
            (.anytype, #"{"anytype":{}}"#),
            (.localOnly, #"{"localOnly":{}}"#),
            (.file("שם % #.yml"), #"{"file":{"_0":"שם % #.yml"}}"#)
        ]
        for (value, originalJSON) in values {
            let encoded = try JSONEncoder().encode(value)
            XCTAssertEqual(try JSONSerialization.jsonObject(with: encoded) as? NSDictionary,
                           try JSONSerialization.jsonObject(with: Data(originalJSON.utf8)) as? NSDictionary)
            XCTAssertEqual(try JSONDecoder().decode(NetworkServerConfig.self, from: Data(originalJSON.utf8)), value)
            XCTAssertEqual(try JSONDecoder().decode(NetworkServerConfig.self, from: encoded), value)
        }
        XCTAssertTrue(NetworkServerConfig.localOnly.isLocalOnly)
        XCTAssertFalse(NetworkServerConfig.anytype.isLocalOnly)
    }

    func testCopiedConfigurationPreservesNonUTF8BytesAndRequestedFilename() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let source = fixture.root.appendingPathComponent("מקור e\u{0301} % #.yml")
        let bytes = Data([0, 255, 254, 13, 10, 128]) + Data("unchanged".utf8)
        try bytes.write(to: source)
        let storage = fixture.makeStorage()
        try storage.installAuthorizedConfiguration(from: source, setupAsCurrent: false)
        let destination = fixture.storagePath.appendingPathComponent(source.lastPathComponent)
        XCTAssertEqual(try Data(contentsOf: destination), bytes)
        XCTAssertEqual(try Data(contentsOf: source), bytes)
        XCTAssertEqual(storage.currentConfiguration(), .anytype)
        XCTAssertTrue(storage.installedConfigurations().contains(.file(source.lastPathComponent)))
        storage.setupCurrentConfiguration(config: .file(source.lastPathComponent))
        try assertSameFile(try storage.currentConfigurationPath(), destination)
    }

    func testReadOnlyDirectoryAndFilePreserveSelectionAndBytesAfterActualWriteFailure() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let original = Data("network: original\n".utf8)
        let destination = try fixture.installFile(Fixture.deeplinkName, data: original)
        fixture.selection.value = .file(Fixture.deeplinkName)
        let storage = fixture.makeStorage()
        try FileManager.default.setAttributes([.posixPermissions: 0o400], ofItemAtPath: destination.path)
        try FileManager.default.setAttributes([.posixPermissions: 0o500], ofItemAtPath: fixture.storagePath.path)
        defer {
            try? FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: fixture.storagePath.path)
            try? FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: destination.path)
        }
        let events = Counter()
        let observation = storage.installedConfigurationsPublisher.sink { events.increment() }
        defer { observation.cancel() }
        XCTAssertThrowsError(try storage.addConfiguration(
            fileBase64Content: Data("network: replacement\n".utf8).base64EncodedString(), setupAsCurrent: true))
        XCTAssertEqual(try Data(contentsOf: destination), original)
        XCTAssertEqual(storage.currentConfiguration(), .file(Fixture.deeplinkName))
        XCTAssertEqual(fixture.reopenedSelection(), .file(Fixture.deeplinkName))
        XCTAssertEqual(events.value, 1)
    }

    func testStoragePathReplacedByFileIsPreservedByBothImportRoutes() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let original = Data("network: original\n".utf8)
        _ = try fixture.installFile(Fixture.deeplinkName, data: original)
        fixture.selection.value = .file(Fixture.deeplinkName)
        let storage = fixture.makeStorage()
        let retained = fixture.root.appendingPathComponent("RetainedServers", isDirectory: true)
        try FileManager.default.moveItem(at: fixture.storagePath, to: retained)
        let marker = Data([19, 0, 255, 23])
        try marker.write(to: fixture.storagePath)
        let source = fixture.root.appendingPathComponent("Replacement.yml")
        let replacement = Data("network: replacement\n".utf8)
        try replacement.write(to: source)
        let events = Counter()
        let observation = storage.installedConfigurationsPublisher.sink { events.increment() }
        defer { observation.cancel() }
        XCTAssertThrowsError(try storage.addConfiguration(
            fileBase64Content: replacement.base64EncodedString(), setupAsCurrent: true))
        XCTAssertThrowsError(try storage.installAuthorizedConfiguration(from: source, setupAsCurrent: true))
        XCTAssertEqual(try Data(contentsOf: fixture.storagePath), marker)
        XCTAssertEqual(try Data(contentsOf: retained.appendingPathComponent(Fixture.deeplinkName)), original)
        XCTAssertEqual(try Data(contentsOf: source), replacement)
        XCTAssertEqual(storage.currentConfiguration(), .file(Fixture.deeplinkName))
        XCTAssertEqual(fixture.reopenedSelection(), .file(Fixture.deeplinkName))
        XCTAssertEqual(events.value, 1)
    }

    /// Foundation can return /private/var for a file opened through /var.
    /// Compare the real filesystem location and inode, retaining exact target
    /// identity rather than requiring one spelling of Darwin's system alias.
    private func assertSameFile(_ actual: URL?, _ expected: URL,
                                file: StaticString = #filePath, line: UInt = #line) throws {
        let actual = try XCTUnwrap(actual, file: file, line: line)
        XCTAssertTrue(actual.isFileURL, file: file, line: line)
        func canonicalPath(_ url: URL) throws -> String {
            let pointer = try XCTUnwrap(url.path.withCString { realpath($0, nil) }, file: file, line: line)
            defer { free(pointer) }
            return String(cString: pointer)
        }
        let actualPath = try canonicalPath(actual)
        let expectedPath = try canonicalPath(expected)
        XCTAssertTrue(actualPath.utf8.elementsEqual(expectedPath.utf8),
                      "Expected the exact same filesystem path", file: file, line: line)
        let actualAttributes = try FileManager.default.attributesOfItem(atPath: actual.path)
        let expectedAttributes = try FileManager.default.attributesOfItem(atPath: expected.path)
        let actualInode = try XCTUnwrap(actualAttributes[.systemFileNumber] as? NSNumber, file: file, line: line)
        let expectedInode = try XCTUnwrap(expectedAttributes[.systemFileNumber] as? NSNumber, file: file, line: line)
        XCTAssertEqual(actualInode.uint64Value, expectedInode.uint64Value, file: file, line: line)
    }

    private final class Fixture {
        static let deeplinkName = "DeeplinkProvidedConfig.yml"
        let root: URL
        let legacyPath: URL
        let storagePath: URL
        let key: String
        let selection: UserDefaultStorage<NetworkServerConfig>

        init() throws {
            let identifier = UUID().uuidString
            root = FileManager.default.temporaryDirectory.resolvingSymlinksInPath()
                .appendingPathComponent("PinkhaServerConfiguration-\(identifier)", isDirectory: true)
            legacyPath = root.appendingPathComponent("Documents/Servers", isDirectory: true)
            storagePath = root.appendingPathComponent("ApplicationSupport/Pinkha/Network/Servers", isDirectory: true)
            key = "PinkhaServerConfigurationPreservation.\(identifier)"
            selection = UserDefaultStorage(key: key, defaultValue: .anytype)
            try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false,
                                                    attributes: [.posixPermissions: 0o700])
        }

        func installFile(_ name: String, data: Data) throws -> URL {
            try FileManager.default.createDirectory(at: storagePath, withIntermediateDirectories: true,
                                                    attributes: [.posixPermissions: 0o700])
            let destination = storagePath.appendingPathComponent(name)
            try data.write(to: destination)
            return destination
        }

        func makeStorage() -> ServerConfigurationStorage {
            ServerConfigurationStorage(legacyPath: legacyPath, storagePath: storagePath,
                serverConfig: UserDefaultStorage(key: key, defaultValue: .anytype))
        }

        func reopenedSelection() -> NetworkServerConfig {
            UserDefaultStorage<NetworkServerConfig>(key: key, defaultValue: .anytype).value
        }

        func remove() {
            UserDefaults.standard.removeObject(forKey: key)
            try? FileManager.default.removeItem(at: root)
        }
    }

    private final class Counter: @unchecked Sendable {
        private let lock = NSLock()
        private var count = 0
        var value: Int { lock.lock(); defer { lock.unlock() }; return count }
        func increment() { lock.lock(); defer { lock.unlock() }; count += 1 }
    }

    private final class ReaderObservations: @unchecked Sendable {
        private let lock = NSLock()
        private var reading = true
        private var reads = 0
        private var invalid = 0
        private var failures: [String] = []
        var isReading: Bool { lock.lock(); defer { lock.unlock() }; return reading }
        var count: Int { lock.lock(); defer { lock.unlock() }; return reads }
        var invalidCount: Int { lock.lock(); defer { lock.unlock() }; return invalid }
        var examples: [String] { lock.lock(); defer { lock.unlock() }; return failures }
        func stop() { lock.lock(); defer { lock.unlock() }; reading = false }
        func record(_ failure: String?) {
            lock.lock()
            defer { lock.unlock() }
            reads += 1
            if let failure {
                invalid += 1
                if failures.count < 4 { failures.append(failure) }
            }
        }
    }
}
