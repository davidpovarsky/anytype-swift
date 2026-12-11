import Foundation
import PinkhaAnyEngine
import XCTest
@testable import UnifiedDocumentsSDK

@MainActor
final class DocumentCatalogTextEditTests: XCTestCase {
    private func open(_ backend: SDKFixtureBackend) async throws
        -> (DocumentPicker<ManagedDocumentsAdapter>, UnifiedEditorProjection) {
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let client = DocumentPicker(source: adapter)
        let choices = try await client.choices()
        let reference = try XCTUnwrap(choices.rows.first?.selection)
        let snapshot = try await client.open(reference)
        return (client, try client.projection(in: snapshot, blockID: "p"))
    }

    func testRestoredTextOnlySaveKeepsOriginalIdentityStateAndUnknownBlocks() async throws {
        let backend = SDKFixtureBackend()
        let (client, projection) = try await open(backend)
        let restored = try client.restore(projection.opaqueState)
        XCTAssertEqual(restored.opaqueState, projection.opaqueState)
        let operation = UUID()
        let text = "שָׁלוֹם e\u{0301} 🌱"
        let edit: UnifiedTextEdit = try client.prepare(restored, source: text, operationID: operation)
        XCTAssertEqual(edit.original.reference, projection.document)
        XCTAssertEqual(edit.original.nativeVersion, projection.revision)
        XCTAssertEqual(edit.blockID, projection.projectionID)
        XCTAssertEqual(edit.operationID, operation)
        let before = await backend.state.stats()
        XCTAssertEqual(before.writes, 0)

        let result: UnifiedEditResult = try await client.submit(edit)
        XCTAssertEqual(result.acknowledgement.document, projection.document)
        XCTAssertEqual(result.acknowledgement.operationID, operation)
        XCTAssertEqual(result.acknowledgement.strength, .nativeReadbackVerified)
        let current = try XCTUnwrap(result.currentSnapshot)
        XCTAssertEqual(Array(current.blocks[0].text.utf8), Array(text.utf8))
        XCTAssertEqual(current.blocks.count, edit.original.blocks.count)
        for (old, new) in zip(edit.original.blocks.dropFirst(), current.blocks.dropFirst()) {
            XCTAssertTrue(NativeExact.equal(old.native, new.native))
        }
        XCTAssertTrue(NativeExact.equal(current.nativeObject, edit.original.nativeObject))
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
    }

    func testStaleStateReplacementOwnerAndRevocationCannotWrite() async throws {
        let backend = SDKFixtureBackend()
        let (client, projection) = try await open(backend)
        let edit = try client.prepare(projection, source: "draft", operationID: UUID())
        let other = try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state), workspaceID: "workspace")
        XCTAssertThrowsError(try DocumentPicker(source: other).restore(projection.opaqueState)) {
            XCTAssertEqual($0 as? UnifiedDocumentFailure, .wrongOwner)
        }
        XCTAssertThrowsError(try client.prepare(projection, source: "a\0b", operationID: UUID())) {
            XCTAssertEqual($0 as? UnifiedDocumentFailure, .invalidInput("text edit"))
        }
        await backend.state.changeUnknownMetadata()
        do {
            _ = try await client.submit(edit)
            XCTFail("Stale metadata accepted")
        } catch {
            XCTAssertEqual(error as? UnifiedDocumentFailure, .conflict)
        }
        let (_, fresh) = try await open(backend)
        let pending = try client.prepare(fresh, source: "draft", operationID: UUID())
        await backend.state.configure(allow: false)
        do {
            _ = try await client.submit(pending)
            XCTFail("Revoked write accepted")
        } catch {
            XCTAssertEqual(error as? AnyEngineError, .http(status: 403, code: "permission_denied"))
        }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
    }

    func testLostReceiptReconcilesOriginalEditWithoutOverwritingLaterText() async throws {
        let backend = SDKFixtureBackend()
        await backend.state.configure(unified: true)
        let (client, projection) = try await open(backend)
        let edit = try client.prepare(projection, source: "original", operationID: UUID())
        await backend.state.configure(loseNext: true)
        do {
            _ = try await client.submit(edit)
            XCTFail("Lost receipt reported as success")
        } catch {
            XCTAssertEqual(error as? UnifiedDocumentFailure, .unresolvedWrite(edit.operationID))
        }
        await backend.state.remoteText("later")
        let result = try await client.reconcile(edit)
        XCTAssertEqual(result.acknowledgement.operationID, edit.operationID)
        XCTAssertEqual(result.acknowledgement.strength, .historicalMutation)
        XCTAssertEqual(result.currentSnapshot?.blocks.first?.text, "later")
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.sent.last?["reconcileOnly"], .bool(true))
        XCTAssertEqual(stats.sent.last?["ifVersion"], .string(projection.revision))
    }
}
