import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost
@testable import UnifiedDocumentsSDK

/// Public lifecycle calls on the original protocol fixture. These cases do not
/// claim native persistence, signed history, ACL or three-app acceptance.
@MainActor
final class ManagedDocumentLifecycleVersionTests: XCTestCase {
    private let storedVersion = "revision-e\u{0301}"
    private let aliasedVersion = "revision-\u{00E9}"

    private func fixture() async throws -> (ManagedDocumentsAdapter, SDKFixtureBackend) {
        let backend = SDKFixtureBackend()
        await backend.state.configure(unified: true)
        await backend.state.setV5LifecycleOpaqueVersion(storedVersion)
        return (try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace"), backend)
    }

    private func read(_ adapter: ManagedDocumentsAdapter) async throws -> UnifiedDocumentSnapshot {
        try await adapter.read(adapter.resolve(nativeObjectID: "object"))
    }

    func testDeleteRejectsCanonicalEquivalentButByteDifferentExpectedVersionWithoutDispatch() async throws {
        let (adapter, backend) = try await fixture()
        let original = try await read(adapter)
        XCTAssertEqual(original.nativeVersion, aliasedVersion)
        XCTAssertNotEqual(Array(original.nativeVersion.utf8), Array(aliasedVersion.utf8))

        do {
            _ = try await adapter.delete(original.reference, expectedVersion: aliasedVersion,
                                         operationID: UUID())
            XCTFail("A different opaque caller version was replaced by the fresh snapshot version")
        } catch {
            XCTAssertEqual(error as? UnifiedDocumentFailure, .conflict)
        }

        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
        XCTAssertTrue(stats.sent.isEmpty)
        let unchanged = try await read(adapter)
        XCTAssertEqual(unchanged.reference, original.reference)
        XCTAssertEqual(Array(unchanged.nativeVersion.utf8), Array(original.nativeVersion.utf8))
        XCTAssertTrue(NativeExact.equal(unchanged.nativeObject, original.nativeObject))
        let unchangedBlocks = await backend.state.originalBlocks()
        XCTAssertTrue(NativeExact.equal(.array(unchangedBlocks),
                                       .array(original.blocks.map(\.native))))
    }

    func testDeleteExactOpaqueVersionKeepsOriginalPreconditionAndTrashesOnce() async throws {
        let (adapter, backend) = try await fixture()
        let original = try await read(adapter)
        let acknowledgement = try await adapter.delete(original.reference,
            expectedVersion: storedVersion, operationID: UUID())

        XCTAssertEqual(acknowledgement.strength, .historicalMutation)
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.sent.count, 1)
        XCTAssertEqual(stats.sent.first?["action"], .string("trash"))
        XCTAssertTrue(NativeExact.equal(stats.sent.first?["ifPropertiesVersion"],
                                       original.nativeObject["_ver"]))
        XCTAssertEqual(stats.sent.first?["ifApplySeq"], original.nativeObject["_applySeq"])
        let trashed = try await read(adapter)
        XCTAssertEqual(trashed.reference, original.reference)
        XCTAssertEqual(trashed.nativeObject["any"]?["collections"], .array([.string("bin")]))
        XCTAssertTrue(NativeExact.equal(trashed.nativeObject["unknownMetadata"],
                                       original.nativeObject["unknownMetadata"]))
    }

    func testRestoreRejectsCanonicalEquivalentButByteDifferentExpectedVersionWithoutDispatch() async throws {
        let (adapter, backend) = try await fixture()
        let original = try await read(adapter)
        _ = try await adapter.apply(adapter.prepareDeletion(in: original, operationID: UUID()))
        let trashed = try await read(adapter)
        let before = await backend.state.stats()
        XCTAssertEqual(trashed.nativeVersion, aliasedVersion)
        XCTAssertNotEqual(Array(trashed.nativeVersion.utf8), Array(aliasedVersion.utf8))

        do {
            _ = try await adapter.restore(trashed.reference, expectedVersion: aliasedVersion,
                                          operationID: UUID())
            XCTFail("A different opaque caller version was replaced by the fresh snapshot version")
        } catch {
            XCTAssertEqual(error as? UnifiedDocumentFailure, .conflict)
        }

        let after = await backend.state.stats()
        XCTAssertEqual(after.writes, before.writes)
        XCTAssertEqual(after.sent.count, before.sent.count)
        let unchanged = try await read(adapter)
        XCTAssertEqual(unchanged.reference, trashed.reference)
        XCTAssertEqual(Array(unchanged.nativeVersion.utf8), Array(trashed.nativeVersion.utf8))
        XCTAssertTrue(NativeExact.equal(unchanged.nativeObject, trashed.nativeObject))
        XCTAssertEqual(unchanged.nativeObject["any"]?["collections"], .array([.string("bin")]))
    }

    func testRestoreExactOpaqueVersionKeepsOriginalPreconditionAndRestoresOnce() async throws {
        let (adapter, backend) = try await fixture()
        let original = try await read(adapter)
        _ = try await adapter.apply(adapter.prepareDeletion(in: original, operationID: UUID()))
        let trashed = try await read(adapter)
        let before = await backend.state.stats()
        let acknowledgement = try await adapter.restore(trashed.reference,
            expectedVersion: storedVersion, operationID: UUID())

        XCTAssertEqual(acknowledgement.strength, .historicalMutation)
        let after = await backend.state.stats()
        XCTAssertEqual(after.writes, before.writes + 1)
        XCTAssertEqual(after.sent.count, before.sent.count + 1)
        XCTAssertEqual(after.sent.last?["action"], .string("restore"))
        XCTAssertTrue(NativeExact.equal(after.sent.last?["ifPropertiesVersion"],
                                       trashed.nativeObject["_ver"]))
        XCTAssertEqual(after.sent.last?["ifApplySeq"], trashed.nativeObject["_applySeq"])
        let restored = try await read(adapter)
        XCTAssertEqual(restored.reference, original.reference)
        XCTAssertEqual(restored.nativeObject["any"]?["collections"], .array([]))
        XCTAssertTrue(NativeExact.equal(restored.nativeObject["unknownMetadata"],
                                       original.nativeObject["unknownMetadata"]))
    }
}

private extension SDKFixtureState {
    func setV5LifecycleOpaqueVersion(_ value: String) {
        version = value
    }
}
