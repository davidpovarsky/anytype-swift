import Foundation
import XCTest
import PinkhaAnyEngine
@testable import UnifiedDocumentsSDK

@MainActor
final class NativeReadbackAcknowledgementTests: XCTestCase {
    func testCanonicalEquivalentVersionDoesNotUpgradeAcceptedReceiptToReadbackACK() async throws {
        let receiptVersion = "editor-é"
        let observedVersion = "editor-e\u{0301}"
        XCTAssertEqual(receiptVersion, observedVersion)
        XCTAssertNotEqual(Array(receiptVersion.utf8), Array(observedVersion.utf8))

        let backend = SDKFixtureBackend()
        await backend.state.configureLegacyReadbackVersions(
            receipt: receiptVersion, observed: observedVersion)
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let original = try await adapter.read(adapter.resolve(nativeObjectID: "object"))
        let operationID = UUID()
        let text = "שָׁלוֹם e\u{0301}"
        let result = try await adapter.apply(adapter.prepareTextEdit(
            in: original, blockID: "p", text: text, operationID: operationID))

        // The original write remains accepted; a different opaque token is not
        // proof that this particular receipt was verified by current readback.
        XCTAssertEqual(result.acknowledgement.strength, .nativeAccepted)
        XCTAssertNil(result.acknowledgement.observedEditorVersion)
        XCTAssertNil(result.currentSnapshot)
        XCTAssertEqual(result.acknowledgement.operationID, operationID)
        XCTAssertEqual(result.acknowledgement.document, original.reference)
        XCTAssertEqual(result.acknowledgement.nativeVersionID, "native-v2")
        let receipt = try JSONDecoder().decode(
            AnyJSON.self, from: result.acknowledgement.nativeResponse)
        let retainedVersion = try XCTUnwrap(receipt["editorVersion"]?.string)
        XCTAssertEqual(Array(retainedVersion.utf8), Array(receiptVersion.utf8))

        let current = try await adapter.read(original.reference)
        XCTAssertEqual(Array(current.nativeVersion.utf8), Array(observedVersion.utf8))
        XCTAssertEqual(Array(current.blocks[0].text.utf8), Array(text.utf8))
        let writes = await backend.state.stats().writes
        XCTAssertEqual(writes, 1)
    }

    func testExactOpaqueVersionKeepsVerifiedReadbackAndOriginalReceipt() async throws {
        let version = "editor-e\u{0301}"
        let backend = SDKFixtureBackend()
        await backend.state.configureLegacyReadbackVersions(receipt: version, observed: version)
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let original = try await adapter.read(adapter.resolve(nativeObjectID: "object"))
        let operationID = UUID()
        let text = "exact readback אָב"
        let result = try await adapter.apply(adapter.prepareTextEdit(
            in: original, blockID: "p", text: text, operationID: operationID))

        XCTAssertEqual(result.acknowledgement.strength, .nativeReadbackVerified)
        let observed = try XCTUnwrap(result.acknowledgement.observedEditorVersion)
        XCTAssertEqual(Array(observed.utf8), Array(version.utf8))
        let current = try XCTUnwrap(result.currentSnapshot)
        XCTAssertEqual(Array(current.nativeVersion.utf8), Array(version.utf8))
        XCTAssertEqual(Array(current.blocks[0].text.utf8), Array(text.utf8))
        XCTAssertEqual(result.acknowledgement.operationID, operationID)
        XCTAssertEqual(result.acknowledgement.document, original.reference)
        let receipt = try JSONDecoder().decode(
            AnyJSON.self, from: result.acknowledgement.nativeResponse)
        let retainedVersion = try XCTUnwrap(receipt["editorVersion"]?.string)
        XCTAssertEqual(Array(retainedVersion.utf8), Array(version.utf8))
        let writes = await backend.state.stats().writes
        XCTAssertEqual(writes, 1)
    }
}
