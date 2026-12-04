import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost
#if canImport(Darwin)
import Darwin
#elseif canImport(Glibc)
import Glibc
#endif

/// Exercises the production journal against real files and flock descriptors.
/// These are checkpoint ownership tests, not native-engine migration acceptance.
final class DestinationMigrationJournalOwnershipTests: XCTestCase {
    func testMovedOwnerLockRejectsStaleReadAndSaveWhileNewWriterOwnsPath() throws {
        let (parent, plan, entry) = try fixture()
        let stale = try AnyDestinationMigrationJournal(parent: parent, plan: plan)
        try stale.save(entry)
        let lock = try lockURL(parent)
        try FileManager.default.moveItem(at: lock, to: parent.appendingPathComponent("retained-owner.lock"))
        XCTAssertTrue(FileManager.default.createFile(atPath: lock.path, contents: Data(),
                                                     attributes: [.posixPermissions: 0o600]))
        let current = try AnyDestinationMigrationJournal(parent: parent, plan: plan)
        try current.save(entry)
        let before = try checkpointBytes(parent)
        XCTAssertThrowsError(try stale.load(index: 0))
        XCTAssertThrowsError(try stale.save(entry))
        XCTAssertEqual(try checkpointBytes(parent), before)
        XCTAssertNotNil(try current.load(index: 0))
        withExtendedLifetime((stale, current)) {}
    }

    func testRemovedOwnerLockRejectsReadAndSaveWithoutRecreatingIt() throws {
        let (parent, plan, entry) = try fixture()
        let owner = try AnyDestinationMigrationJournal(parent: parent, plan: plan)
        try owner.save(entry)
        let lock = try lockURL(parent)
        try FileManager.default.removeItem(at: lock)
        let before = try checkpointBytes(parent)
        XCTAssertThrowsError(try owner.load(index: 0))
        XCTAssertThrowsError(try owner.save(entry))
        XCTAssertEqual(try checkpointBytes(parent), before)
        XCTAssertFalse(FileManager.default.fileExists(atPath: lock.path))
        withExtendedLifetime(owner) {}
    }

    func testChangedOwnerLockMetadataRejectsWriter() throws {
        for alteration in ["mode", "hardlink", "symlink"] {
            let (parent, plan, entry) = try fixture()
            let owner = try AnyDestinationMigrationJournal(parent: parent, plan: plan)
            try owner.save(entry)
            let lock = try lockURL(parent)
            switch alteration {
            case "mode":
                try FileManager.default.setAttributes([.posixPermissions: 0o640], ofItemAtPath: lock.path)
            case "hardlink":
                try FileManager.default.linkItem(at: lock, to: parent.appendingPathComponent("linked-owner.lock"))
            default:
                let retained = parent.appendingPathComponent("retained-owner.lock")
                try FileManager.default.moveItem(at: lock, to: retained)
                try FileManager.default.createSymbolicLink(at: lock, withDestinationURL: retained)
            }
            let before = try checkpointBytes(parent)
            XCTAssertThrowsError(try owner.load(index: 0), alteration)
            XCTAssertThrowsError(try owner.save(entry), alteration)
            XCTAssertEqual(try checkpointBytes(parent), before, alteration)
            withExtendedLifetime(owner) {}
        }
    }

    func testUnchangedOwnerLockAllowsDurableCheckpointAndReopen() throws {
        let (parent, plan, entry) = try fixture()
        do {
            let owner = try AnyDestinationMigrationJournal(parent: parent, plan: plan)
            try owner.save(entry)
            XCTAssertEqual(try owner.load(index: 0)?.specBytes, entry.specBytes)
            XCTAssertThrowsError(try AnyDestinationMigrationJournal(parent: parent, plan: plan))
            withExtendedLifetime(owner) {}
        }
        let reopened = try AnyDestinationMigrationJournal(parent: parent, plan: plan)
        XCTAssertEqual(try reopened.load(index: 0)?.intentID, entry.intentID)
        try reopened.save(entry)
    }

    #if os(macOS) || os(Linux)
    func testIndependentProcessHoldingReplacementLockInvalidatesWriter() throws {
        let (parent, plan, entry) = try fixture()
        let owner = try AnyDestinationMigrationJournal(parent: parent, plan: plan)
        try owner.save(entry)
        let lock = try lockURL(parent)
        try FileManager.default.moveItem(at: lock, to: parent.appendingPathComponent("retained-owner.lock"))
        XCTAssertTrue(FileManager.default.createFile(atPath: lock.path, contents: Data(),
                                                     attributes: [.posixPermissions: 0o600]))
        let child = Process(), input = Pipe(), output = Pipe(), errors = Pipe()
        child.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
        child.arguments = ["-c", """
            import fcntl, os, sys
            descriptor = os.open(sys.argv[1], os.O_RDWR | os.O_NOFOLLOW)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                os.write(1, b"LOCKED\\n")
                os.read(0, 1)
            finally:
                os.close(descriptor)
            """, lock.path]
        child.standardInput = input; child.standardOutput = output; child.standardError = errors
        try child.run()
        defer {
            try? input.fileHandleForWriting.write(contentsOf: Data([1]))
            try? input.fileHandleForWriting.close()
            child.waitUntilExit()
        }
        let signal = try output.fileHandleForReading.read(upToCount: 7)
        XCTAssertEqual(signal, Data("LOCKED\n".utf8))
        let before = try checkpointBytes(parent)
        XCTAssertThrowsError(try owner.load(index: 0))
        XCTAssertThrowsError(try owner.save(entry))
        XCTAssertEqual(try checkpointBytes(parent), before)
        withExtendedLifetime(owner) {}
    }
    #endif

    private func fixture() throws -> (URL, AnyDestinationMigrationPlan, AnyDestinationJournalEntry) {
        let parent = FileManager.default.temporaryDirectory
            .appendingPathComponent("destination-journal-ownership-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
                                               attributes: [.posixPermissions: 0o700])
        addTeardownBlock { try? FileManager.default.removeItem(at: parent) }
        func digest(_ text: String) -> String { AnyContentDigest.sha256(Data(text.utf8)) }
        let item = AnyDestinationMigrationItem(sourceKey: "type", sourceObjectID: "source-type",
            operation: .typeDefinition(.init(xKey: "migration.ownership", name: "Ownership test")))
        let source = try AnyDestinationSourceBinding(accountID: "source-account", spaceID: "source-space",
            witnessSHA256: digest("witness"), captureManifestSHA256: digest("capture"),
            semanticPlanSHA256: digest("semantic"), sourceObjectIDs: ["source-type"])
        let plan = try AnyDestinationMigrationPlan(source: source,
            workspace: .init(accountID: "destination-account", spaceID: "destination-space"),
            storeID: "destination-store", planID: digest("ownership-plan"),
            coverage: [.init(sourceObjectID: "source-type", disposition: .mapped(itemSourceKeys: ["type"]))],
            items: [item])
        let intent = try AnyDestinationNativeIntent.make(item.operation, binding: plan.binding,
            sourceKey: item.sourceKey, sequence: nil, inlineContent: nil, immutableSchema: nil,
            renditionOriginal: nil)
        let entry = AnyDestinationJournalEntry(index: 0, sourceKey: item.sourceKey,
            itemSHA256: digestBytes(try AnyDestinationMigrationJournal.encoded(item)),
            resolvedOperation: try AnyDestinationMigrationJournal.encoded(item.operation),
            expectedApplySequence: nil, inlineContent: nil,
            intentID: intent.identity.id, specBytes: intent.identity.spec, specSHA256: intent.identity.sha)
        return (parent, plan, entry)
    }

    private func digestBytes(_ bytes: Data) -> String { AnyContentDigest.sha256(bytes) }

    private func lockURL(_ parent: URL) throws -> URL {
        let names = try FileManager.default.subpathsOfDirectory(atPath: parent.path)
        return parent.appendingPathComponent(try XCTUnwrap(names.first { $0.hasSuffix("/owner.lock") }))
    }

    private func checkpointBytes(_ parent: URL) throws -> Data {
        let names = try FileManager.default.subpathsOfDirectory(atPath: parent.path)
        return try Data(contentsOf: parent.appendingPathComponent(
            try XCTUnwrap(names.first { $0.contains("/entry-0-") })))
    }
}
