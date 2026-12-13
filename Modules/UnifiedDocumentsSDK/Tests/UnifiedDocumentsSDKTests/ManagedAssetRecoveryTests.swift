import Foundation
import XCTest
import PinkhaAnyEngine
@testable import UnifiedDocumentsSDK

/// Adapter-boundary inputs only. The real journal/byte identity is tested in
/// AnyManagedAssetAttachmentRecoveryTests; these fixtures do not emulate it.
struct SDKAssetAttachmentCall: Sendable, Equatable {
    let objectID: String
    let ifVersion: String
    let mutationID: UUID
    let fileURL: URL
    let name: String
    let mime: String
    let consent: Bool
}

@MainActor
final class ManagedAssetRecoveryTests: XCTestCase {
    private let operation = UUID(uuidString: "13f11a3b-c3b1-44cc-8811-000000000027")!
    private let file = URL(fileURLWithPath: "/original-user-selection/attachment.bin")
    private let assetName = "original e\u{0301}.bin"

    private func fixture() async throws -> (ManagedDocumentsAdapter, SDKFixtureBackend, UnifiedDocumentSnapshot) {
        let backend = SDKFixtureBackend()
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let reference = try await adapter.resolve(nativeObjectID: "object")
        return (adapter, backend, try await adapter.read(reference))
    }

    private func receipt() throws -> AnyManagedAssetReference {
        let bytes = Data("retained bytes שָׁלוֹם".utf8)
        return try .init(fileID: String(repeating: "a", count: 64), objectID: "object",
            name: assetName, mime: "application/octet-stream", size: Int64(bytes.count),
            sha256: AnyContentDigest.sha256(bytes))
    }

    private func recover(_ adapter: ManagedDocumentsAdapter,
                         _ snapshot: UnifiedDocumentSnapshot) async throws -> AnyManagedAssetReference? {
        try await adapter.reconcileAssetAttachment(to: snapshot, operationID: operation, fileURL: file,
            name: assetName, mime: "application/octet-stream", serverReadableConsent: true)
    }

    func testCommittedStatusCanUseOriginalSnapshotAfterAnotherWriterAdvancesVersion() async throws {
        let (adapter, backend, original) = try await fixture()
        let committed = try receipt()
        await backend.state.configureAssetRecovery(committed)
        await backend.state.remoteText("another writer's later content")
        let current = try await adapter.read(original.reference)
        XCTAssertNotEqual(current.nativeVersion, original.nativeVersion)
        let status = try await recover(adapter, original)
        XCTAssertEqual(status, committed)
        let calls = await backend.state.assetCalls()
        XCTAssertTrue(calls.attach.isEmpty)
        XCTAssertEqual(calls.recover, [.init(objectID: "object", ifVersion: original.nativeVersion,
            mutationID: operation, fileURL: file, name: assetName, mime: "application/octet-stream", consent: true)])
        let after = try await adapter.read(original.reference)
        XCTAssertEqual(after.nativeVersion, current.nativeVersion)
        XCTAssertEqual(after.blocks[0].text, current.blocks[0].text)
    }

    func testNewAttachmentStillRequiresTheOriginalSnapshotCAS() async throws {
        let (adapter, backend, original) = try await fixture()
        await backend.state.remoteText("concurrent write")
        do {
            _ = try await adapter.attachAsset(to: original, operationID: operation, fileURL: file,
                name: assetName, mime: "application/octet-stream", serverReadableConsent: true)
            XCTFail("A new attachment refreshed the stale CAS")
        } catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .conflict) }
        let calls = await backend.state.assetCalls()
        XCTAssertTrue(calls.attach.isEmpty); XCTAssertTrue(calls.recover.isEmpty)
    }

    func testMissingOperationRemainsNilAndNeverFallsBackToAttachment() async throws {
        let (adapter, backend, original) = try await fixture()
        await backend.state.remoteText("newer version does not prove a pending attachment")
        let result = try await recover(adapter, original)
        XCTAssertNil(result)
        let calls = await backend.state.assetCalls()
        XCTAssertTrue(calls.attach.isEmpty); XCTAssertEqual(calls.recover.count, 1)
        XCTAssertEqual(calls.recover.first?.ifVersion, original.nativeVersion)
    }

    func testDifferentAccountWorkspaceGenerationOrRunCannotRecoverOldSnapshot() async throws {
        let (_, backend, original) = try await fixture()
        let alternatives = [
            try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state, accountID: "foreign"), workspaceID: "workspace"),
            try ManagedDocumentsAdapter(backend: backend, workspaceID: "other-workspace"),
            try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state), workspaceID: "workspace"),
            try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state,
                run: "replacement-run", generation: backend.generation), workspaceID: "workspace")
        ]
        for adapter in alternatives {
            do { _ = try await recover(adapter, original); XCTFail("A different owner recovered the old snapshot") }
            catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .wrongOwner) }
        }
        let calls = await backend.state.assetCalls()
        XCTAssertTrue(calls.attach.isEmpty); XCTAssertTrue(calls.recover.isEmpty)
    }

    func testRevokedOwnerIsRejectedBeforeCallingTheRecoveryBackend() async throws {
        let (adapter, backend, original) = try await fixture()
        await backend.state.configure(allow: false)
        do { _ = try await recover(adapter, original); XCTFail("A revoked owner reached recovery") }
        catch { XCTAssertEqual(error as? AnyEngineError, .http(status: 403, code: "permission_denied")) }
        let calls = await backend.state.assetCalls()
        XCTAssertTrue(calls.attach.isEmpty); XCTAssertTrue(calls.recover.isEmpty)
    }

    func testRevocationAfterBackendReceiptPreventsDelivery() async throws {
        let (adapter, backend, original) = try await fixture()
        let committed = try receipt()
        await backend.state.configureAssetRecovery(committed, revokeAfter: true)
        do { _ = try await recover(adapter, original); XCTFail("Delivered a receipt after revocation") }
        catch { XCTAssertEqual(error as? AnyEngineError, .http(status: 403, code: "permission_denied")) }
        let calls = await backend.state.assetCalls()
        XCTAssertTrue(calls.attach.isEmpty); XCTAssertEqual(calls.recover.count, 1)
    }

    func testChangedLogicalIdentityCannotReachRecoveryBackend() async throws {
        let (adapter, backend, original) = try await fixture()
        let changedReference = try UnifiedDocumentReference(scope: original.reference.scope,
            logicalID: UUID(), nativeObjectID: original.reference.nativeObjectID)
        let changed = UnifiedDocumentSnapshot(reference: changedReference, nativeVersion: original.nativeVersion,
            engineStartedAt: original.engineStartedAt, ownerGeneration: original.ownerGeneration,
            native: original.native, nativeObject: original.nativeObject, markdown: original.markdown,
            responses: original.responses)
        do { _ = try await recover(adapter, changed); XCTFail("Unbound logical identity reached recovery") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .invalidReference) }
        let calls = await backend.state.assetCalls()
        XCTAssertTrue(calls.attach.isEmpty); XCTAssertTrue(calls.recover.isEmpty)
    }
}
