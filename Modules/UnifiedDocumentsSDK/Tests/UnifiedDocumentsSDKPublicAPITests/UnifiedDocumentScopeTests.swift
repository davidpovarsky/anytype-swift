import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import UnifiedDocumentsSDK

/// Ordinary consumer imports: no alternate scope or test-only public API.
@MainActor
final class UnifiedDocumentScopeTests: XCTestCase {
    func testOpaqueWorkspacePreservesExactUTF8ThroughScopeHashingAndSourceIdentityAdmission() throws {
        let decomposed = "תיקיית מקור/e\u{0301}/עריכה#%?"
        let composed = "תיקיית מקור/é/עריכה#%?"
        XCTAssertEqual(decomposed, composed, "Swift String comparison alone folds these source identifiers")
        let scope = try UnifiedDocumentScope(accountID: "account", workspaceID: decomposed, spaceID: "space")
        let other = try UnifiedDocumentScope(accountID: "account", workspaceID: composed, spaceID: "space")
        XCTAssertNotEqual(scope, other)
        let bytes = try JSONEncoder().encode(scope)
        let restored = try JSONDecoder().decode(UnifiedDocumentScope.self, from: bytes)
        XCTAssertEqual(Data(restored.workspaceID.utf8), Data(decomposed.utf8))
        XCTAssertEqual(restored, scope)
        XCTAssertEqual(restored.hashValue, scope.hashValue)
        XCTAssertEqual(Set([scope, restored, other]).count, 2)
        let scopes = [scope: "original NFD", other: "separate NFC"]
        XCTAssertEqual(scopes[restored], "original NFD")
        XCTAssertEqual(scopes[other], "separate NFC")

        // Workspace is opaque JSON/hash input. Native account/Space/object
        // identifiers still obey the original URL component grammar.
        XCTAssertThrowsError(try UnifiedDocumentScope(accountID: "account/path", workspaceID: decomposed, spaceID: "space"))
        XCTAssertThrowsError(try UnifiedDocumentScope(accountID: "account", workspaceID: decomposed, spaceID: "space/path"))
        XCTAssertThrowsError(try UnifiedDocumentReference(scope: scope, logicalID: UUID(), nativeObjectID: "object/path"))
        for invalid in ["", "workspace\u{0}suffix", String(repeating: "א", count: 4096) + "x"] {
            XCTAssertThrowsError(try UnifiedDocumentScope(accountID: "account", workspaceID: invalid, spaceID: "space"))
        }
        let limit = String(repeating: "א", count: 4096)
        XCTAssertEqual(try UnifiedDocumentScope(accountID: "account", workspaceID: limit, spaceID: "space").workspaceID.utf8.count, 8192)

        // Protocol fixture for the original length-prefixed UTF-8 source hash.
        // This is admission/round-trip coverage, not native authentication.
        let digest = "d5200e5a97c26b030c12600d59a3036d851c2634ce11cd0b24ebbcab54d18bb9"
        let logicalID = try XCTUnwrap(UUID(uuidString: "d5200e5a-97c2-8b03-8c12-600d59a3036d"))
        let projectionID = "source_" + digest
        let reference: AnyJSON = .object([
            "logicalId": .string(logicalID.uuidString.lowercased()), "objectId": .string("object"),
            "projectionId": .string(projectionID), "revision": .string(String(repeating: "c", count: 64))
        ])
        let inspection: AnyJSON = .object([
            "contract": .string(AnyManagedSourceIdentity.contract),
            "identity": .object(["contract": .string(AnyManagedSourceIdentity.contract),
                "scope": .object(["accountId": .string(scope.accountID), "networkId": .string("network"),
                    "spaceId": .string(scope.spaceID), "source": .object([
                        "providerId": .string("notes"), "workspaceId": .string(decomposed),
                        "sourceNamespace": .string("original-account"), "sourceId": .string("original-note")])]),
                "digest": .string(digest), "logicalId": .string(logicalID.uuidString.lowercased()),
                "projectionId": .string(projectionID)]),
            "reference": reference, "operationId": .string(""), "payloadHash": .string(""),
            "sourceHash": .string(""), "fingerprint": .string(""), "state": .string("inspected"),
            "replayed": .bool(false), "evidenceChangeId": .string("original-bootstrap"),
            "currentState": .string("ready"), "currentReference": reference
        ])
        let admitted = try AnyManagedDocumentIdentity.decode(inspection, expectedObjectID: "object",
            accountID: restored.accountID, networkID: "network", spaceID: restored.spaceID, workspaceID: restored.workspaceID)
        guard case .sourceV1 = admitted.kind else { return XCTFail("The original source identity was not admitted") }
        let source = try XCTUnwrap(admitted.source)
        XCTAssertEqual(admitted.logicalID, logicalID)
        XCTAssertEqual(Data(source.identity.source.workspaceID.utf8), Data(decomposed.utf8))
        XCTAssertThrowsError(try AnyManagedDocumentIdentity.decode(inspection, expectedObjectID: "object",
            accountID: other.accountID, networkID: "network", spaceID: other.spaceID, workspaceID: other.workspaceID))
        let document = try UnifiedDocumentReference(scope: restored, logicalID: admitted.logicalID, nativeObjectID: admitted.objectID)
        let opened = try JSONDecoder().decode(UnifiedDocumentReference.self, from: JSONEncoder().encode(document))
        XCTAssertEqual(opened, document)
        XCTAssertEqual(Data(opened.scope.workspaceID.utf8), Data(decomposed.utf8))
    }
}
