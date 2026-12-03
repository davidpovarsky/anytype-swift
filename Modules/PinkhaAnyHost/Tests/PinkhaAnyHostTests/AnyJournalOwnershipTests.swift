import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

#if DEBUG && canImport(Darwin)
/// Real filesystem regressions for metadata custody. These do not substitute
/// for native Store, network peers, or physical-device protection acceptance.
@MainActor
final class AnyJournalOwnershipTests: XCTestCase {
    private func parent() throws -> URL {
        let result = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: result, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        return result
    }

    private func workspace() throws -> AnyTorahWorkspace {
        try .init(accountID: "custody-account", spaceID: "custody-space")
    }

    private func intent(_ mutation: String = "a") throws -> AnyNativeObjectCreationIntent {
        try .init(workspace: workspace(), mutationID: String(repeating: mutation, count: 32),
                  typeID: "page", initialProperties: .object(["any": .object(["name": .string("retained")])]))
    }

    private func scope(_ parent: URL, root: String) throws -> URL {
        let contents = try FileManager.default.contentsOfDirectory(
            at: parent.appendingPathComponent(root), includingPropertiesForKeys: nil)
        XCTAssertEqual(contents.count, 1)
        return try XCTUnwrap(contents.first)
    }

    private func replaceCreationOwner(_ parent: URL) async throws
        -> (AnyProtectedCreationJournal, AnyProtectedCreationJournal, AnyNativeObjectCreationIntent) {
        let plan = try intent()
        let first = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        _ = try await first.reserve(plan.identity)
        let directory = try scope(parent, root: "AnyNativeCreationMetadataV1")
        try FileManager.default.removeItem(at: directory.appendingPathComponent("owner.lock"))
        let successor = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        return (first, successor, plan)
    }

    func testCreationCachedLookupRejectsReplacedLock() async throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let (first, successor, plan) = try await replaceCreationOwner(parent)
        do {
            _ = try await first.lookup(plan.identity)
            XCTFail("A detached owner cannot return a cached receipt as current")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .journalUnavailable) }
        let retained = try await successor.lookup(plan.identity)
        XCTAssertEqual(retained, .reserved)
        await first.close(); await successor.close()
    }

    func testCreationIdempotentReservationRejectsReplacedLock() async throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let (first, successor, plan) = try await replaceCreationOwner(parent)
        do {
            _ = try await first.reserve(plan.identity)
            XCTFail("An idempotent return still requires current journal ownership")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .journalUnavailable) }
        await first.close(); await successor.close()
    }

    func testCreationSameStateRecordRejectsReplacedLock() async throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let plan = try intent()
        let first = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        _ = try await first.reserve(plan.identity)
        try await first.record(.created("known-object"), identity: plan.identity)
        let directory = try scope(parent, root: "AnyNativeCreationMetadataV1")
        try FileManager.default.removeItem(at: directory.appendingPathComponent("owner.lock"))
        let successor = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        do {
            try await first.record(.created("known-object"), identity: plan.identity)
            XCTFail("No-op record acknowledgement cannot outlive ownership")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .journalUnavailable) }
        let retained = try await successor.lookup(plan.identity)
        XCTAssertEqual(retained, .created("known-object"))
        await first.close(); await successor.close()
    }

    func testCreationCannotReserveIntoMovedScope() async throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let first = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        _ = try await first.reserve(intent().identity)
        let directory = try scope(parent, root: "AnyNativeCreationMetadataV1")
        let retained = parent.appendingPathComponent("retained-original-scope")
        try FileManager.default.moveItem(at: directory, to: retained)
        let successor = try AnyProtectedCreationJournal.openForTesting(workspace: workspace(), parent: parent)
        let originalFiles = try FileManager.default.contentsOfDirectory(atPath: retained.path).sorted()
        do {
            _ = try await first.reserve(intent("b").identity)
            XCTFail("A moved directory descriptor cannot authorize a new dispatch")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .journalUnavailable) }
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: retained.path).sorted(), originalFiles)
        await first.close(); await successor.close()
    }

    private let operation = String(repeating: "a", count: 64)
    private let request: AnyJSON = .object(["ObjectID": .string("object"), "DraftText": .string("שָ 🌱")])

    private func structural(_ parent: URL) throws -> AnyStructuralIntentJournal {
        let journal = try AnyStructuralIntentJournal.openForTesting(
            workspace: workspace(), networkID: "custody-network", parent: parent)
        try journal.reserve(objectID: "object", operationID: operation, kind: "keyboard", request: request)
        return journal
    }

    private func replaceStructuralOwner(_ parent: URL) throws -> AnyStructuralIntentJournal {
        let directory = try scope(parent, root: "AnyStructuralEditingV1")
        try FileManager.default.removeItem(at: directory.appendingPathComponent("owner.lock"))
        return try AnyStructuralIntentJournal.openForTesting(
            workspace: workspace(), networkID: "custody-network", parent: parent)
    }

    func testStructuralCachedEntryRejectsReplacedLock() throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let first = try structural(parent), successor = try replaceStructuralOwner(parent)
        XCTAssertThrowsError(try first.entry(operation))
        XCTAssertEqual(try successor.entry(operation).operationID, operation)
        withExtendedLifetime((first, successor)) {}
    }

    func testStructuralIdempotentReservationRejectsReplacedLock() throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let first = try structural(parent), successor = try replaceStructuralOwner(parent)
        XCTAssertThrowsError(try first.reserve(objectID: "object", operationID: operation,
                                               kind: "keyboard", request: request))
        XCTAssertEqual(try successor.entry(operation).operationID, operation)
        withExtendedLifetime((first, successor)) {}
    }

    func testStructuralCachedInputBindingRejectsReplacedLock() throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let first = try structural(parent)
        let input: AnyJSON = .object(["immutable": .string("original input")])
        try first.bindInput(input, role: "group", operationID: operation)
        let successor = try replaceStructuralOwner(parent)
        XCTAssertThrowsError(try first.bindInput(input, role: "group", operationID: operation))
        XCTAssertTrue(try AnyStructuralContract.same(try XCTUnwrap(successor.entry(operation).inputs["group"]), input))
        withExtendedLifetime((first, successor)) {}
    }

    func testStructuralUnresolvedReadRejectsMovedScope() throws {
        let parent = try parent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let first = try structural(parent)
        let directory = try scope(parent, root: "AnyStructuralEditingV1")
        try FileManager.default.moveItem(at: directory, to: parent.appendingPathComponent("retained-original-scope"))
        let successor = try AnyStructuralIntentJournal.openForTesting(
            workspace: workspace(), networkID: "custody-network", parent: parent)
        XCTAssertThrowsError(try first.unresolved(objectID: "object"))
        XCTAssertNil(try successor.unresolved(objectID: "object"))
        withExtendedLifetime((first, successor)) {}
    }
}
#endif
