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
    /// The original factories and protected files remain authoritative. Each
    /// stale entry is the FIRST call on a freshly detached journal owner, so a
    /// previously poisoned lookup cannot conceal a missing entry fence.
    func testNewerCachedViewsRefuseReplacedJournalOwnership() async throws {
        do {
            let parent = try parent()
            defer { try? FileManager.default.removeItem(at: parent) }
            let (first, successor, plan) = try await replaceCreationOwner(parent)
            let before = try jsonCheckpointBytes(parent)
            do {
                _ = try await first.records(kind: "object")
                XCTFail("Cached record enumeration cannot outlive its owner.lock")
            } catch { XCTAssertEqual(error as? AnyNativeCreationError, .journalUnavailable) }
            let retained = try await successor.records(kind: "object")
            XCTAssertEqual(retained.map(\.identity), [plan.identity])
            XCTAssertEqual(retained.map(\.state), [.reserved])
            XCTAssertEqual(try jsonCheckpointBytes(parent), before)
            await first.close(); await successor.close()
        }
        for path in ["managedEntries", "transitionManaged"] {
            let parent = try parent()
            defer { try? FileManager.default.removeItem(at: parent) }
            let first = try AnyStructuralIntentJournal.openForTesting(
                workspace: workspace(), networkID: "custody-network", parent: parent)
            try first.reserve(objectID: "object", operationID: operation,
                              kind: "managed-document-text-v1", request: request)
            func access() throws {
                if path == "managedEntries" {
                    XCTAssertEqual(try first.managedEntries().map(\.operationID), [operation])
                } else {
                    // A valid existing entry, but a deliberately wrong prior
                    // state: custody must precede this original refusal too.
                    try first.transitionManaged(operationID: operation,
                                                expectedState: "pending", state: "pending")
                }
            }
            let beforeControl = try jsonCheckpointBytes(parent)
            if path == "managedEntries" {
                try access()
            } else {
                do { try access(); XCTFail("The original state mismatch must refuse") }
                catch AnyManagedDocumentOutboxError.invalidTransition {}
                catch { XCTFail("Unexpected original state refusal: \(error)") }
            }
            let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
            let original = try encoder.encode(first.entry(operation))
            XCTAssertEqual(try jsonCheckpointBytes(parent), beforeControl)
            let successor = try replaceStructuralOwner(parent)
            let before = try jsonCheckpointBytes(parent)
            XCTAssertThrowsError(try access(), path) {
                XCTAssertEqual($0 as? AnyStructuralEditorError, .journalUnavailable)
            }
            XCTAssertEqual(try encoder.encode(successor.entry(operation)), original)
            XCTAssertEqual(try jsonCheckpointBytes(parent), before)
            withExtendedLifetime((first, successor)) {}
        }
    }

    /// Reservation repeats use valid, exact retained request DATA. Dispatch
    /// and readback controls deliberately have no native proposal or ACK: the
    /// original owner returns its specific input refusal, while a detached
    /// owner must refuse custody FIRST. No native response is manufactured.
    func testNewerAssetTableRelationEntriesRefuseReplacedOwnerFirst() throws {
        for family in ["asset", "table", "relation"] {
            let paths = family == "relation" ? ["reserve", "dispatch", "readback"] : ["reserve", "dispatch"]
            for path in paths {
                let parent = try parent()
                defer { try? FileManager.default.removeItem(at: parent) }
                let first = try AnyStructuralIntentJournal.openForTesting(
                    workspace: workspace(), networkID: "custody-network", parent: parent)
                let fixture = try localReservation(family)
                func reserve() throws {
                    if family == "asset" {
                        try first.reserveAsset(objectID: "object", operationID: operation,
                                               kind: fixture.kind, request: fixture.request)
                    } else {
                        try first.reserveTableRelation(objectID: "object", operationID: operation,
                                                       kind: fixture.kind, request: fixture.request)
                    }
                }
                func access() throws {
                    switch path {
                    case "reserve": try reserve()
                    case "dispatch":
                        if family == "asset" {
                            try first.beginAssetDispatch(operationID: operation,
                                role: AnyStructuralManagedAssetContract.prefix + "status", input: .null)
                        } else {
                            try first.beginTableRelationDispatch(operationID: operation,
                                role: AnyStructuralTableRelationContract.prefix(fixture.kind) + "status", input: .null)
                        }
                    default:
                        try first.retainRelationReadback(.null, operationID: operation, matches: false)
                    }
                }
                try reserve()
                let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
                let original = try encoder.encode(first.entry(operation))
                let beforeControl = try jsonCheckpointBytes(parent)
                if path == "reserve" {
                    try access()
                } else {
                    let expected: AnyStructuralEditorError = path == "dispatch" ? .unresolvedOperation :
                        .invalidContract("closed table/relation fields")
                    XCTAssertThrowsError(try access(), family + "/" + path) {
                        XCTAssertEqual($0 as? AnyStructuralEditorError, expected)
                    }
                }
                // Original refusals neither poison the live owner nor consume
                // retained rows. This also excludes a trivially invalid fixture.
                XCTAssertEqual(try encoder.encode(first.entry(operation)), original)
                XCTAssertEqual(try jsonCheckpointBytes(parent), beforeControl)
                let successor = try replaceStructuralOwner(parent)
                let before = try jsonCheckpointBytes(parent)
                // Do not read first.entry() before access(): each path must
                // itself detect the replaced owner without an earlier poison.
                XCTAssertThrowsError(try access(), family + "/" + path) {
                    XCTAssertEqual($0 as? AnyStructuralEditorError, .journalUnavailable)
                }
                XCTAssertEqual(try encoder.encode(successor.entry(operation)), original)
                XCTAssertEqual(try jsonCheckpointBytes(parent), before)
                withExtendedLifetime((first, successor)) {}
            }
        }
    }

    /// Local reservation DATA only, checked by the original capture DTOs and
    /// journal. This does not assert native capture, Group, signed record,
    /// runtime capability, successful dispatch, or current-value acceptance.
    private func localReservation(_ family: String) throws -> (kind: String, request: AnyJSON) {
        var capture: [String: AnyJSON] = [
            "ObjectID": .string("object"), "EpochCID": .string("epoch"),
            "OperationID": .string(operation),
            "ExpectedProjectionSHA256": .string(String(repeating: "b", count: 64)),
            "ExpectedNativeParents": .array([.string("parent")])]
        if family == "asset" {
            let bytes = Data("retained".utf8)
            capture["Contract"] = .string(AnyStructuralManagedAssetContract.append)
            capture["Upload"] = .object([
                "MutationID": .string("f602cb94-f868-43e5-a82a-cc5dc94c4e71"),
                "Name": .string("file.pdf"), "Mime": .string("application/pdf"),
                "Size": .integer(Int64(bytes.count)),
                "SHA256": .string(AnyContentDigest.sha256(bytes)),
                "IfVersion": capture["ExpectedProjectionSHA256"]!, "Consent": .bool(true)])
            let checked = try AnyStructuralManagedAssetAppendCapture(validating: .object(capture))
            return (AnyStructuralManagedAssetContract.appendJournal, .object([
                "Contract": .string(AnyStructuralManagedAssetContract.appendJournal),
                "Capture": checked.request, "ContentBase64": .string(bytes.base64EncodedString())]))
        }
        if family == "table" {
            capture["Contract"] = .string(AnyStructuralTableSourceContract.contract)
            capture["Operation"] = try AnyStructuralTableSourceOperation(blockID: "table",
                sourceMarkdown: "| before |\n| --- |\n", replacementMarkdown: "| after |\n| --- |\n").original
            let checked = try AnyStructuralTableSourceCapture(validating: .object(capture))
            return (AnyStructuralTableSourceContract.journalKind, checked.request)
        }
        guard family == "relation" else { throw AnyStructuralEditorError.invalidContract("test family") }
        capture["Contract"] = .string(AnyStructuralRelationValueContract.contract)
        capture["Operation"] = try AnyStructuralRelationValueOperation(
            property: AnyNativePropertyKey(ownerID: "relations", propertyID: "links"),
            values: ["any://custody-space/target"]).original
        let checked = try AnyStructuralRelationValueCapture(validating: .object(capture))
        return (AnyStructuralRelationValueContract.journalKind, checked.request)
    }

    private func jsonCheckpointBytes(_ parent: URL) throws -> [String: Data] {
        let names = try FileManager.default.subpathsOfDirectory(atPath: parent.path)
            .filter { $0.hasSuffix(".json") }.sorted()
        return try Dictionary(uniqueKeysWithValues: names.map {
            ($0, try Data(contentsOf: parent.appendingPathComponent($0)))
        })
    }

}
#endif
