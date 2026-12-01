import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import UnifiedDocumentsSDK

/// A distinct test module with ordinary imports only. This compiles the actual
/// public consumer seam; it cannot see the SDK's @testable internal constructors.
@MainActor
final class ExternalConsumerAPITests: XCTestCase {
    func testConsumerConstructsOriginalTypesWithoutMirrorsOrTestableImport() async throws {
        let scope = try UnifiedDocumentScope(accountID: "account", workspaceID: "workspace", spaceID: "space")
        let document = try UnifiedDocumentReference(scope: scope, logicalID: UUID(), nativeObjectID: "object")
        let block: AnyJSON = .object([
            "id": .string("paragraph"), "type": .string("paragraph"), "text": .string("עברית e\u{301}"),
            "nav": .object(["parentId": .string(""), "pos": .string("a")]),
            "_ver": .object(["*": .string("native-v1")])
        ])
        let query: AnyJSON = .object(["records": .array([block]), "total": .integer(1), "hasNext": .bool(false)])
        let object: AnyJSON = .object([
            "id": .string("object"), "spaceId": .string("space"),
            "any": .object(["name": .string("Original title")]),
            "_ver": .object(["*": .string("properties-v1")]), "_applySeq": .integer(1)
        ])
        let encoder = JSONEncoder()
        let raw = UnifiedNativeResponses(identity: Data("owner identity fixture".utf8),
            object: try encoder.encode(object), blockQuery: try encoder.encode(query),
            markdown: Data("owner rendering fixture".utf8))
        let native = try AnyEditorSnapshot(spaceID: scope.spaceID, objectID: document.nativeObjectID,
                                           title: "Original title", response: query)
        let snapshot = UnifiedDocumentSnapshot(reference: document, nativeVersion: "v1",
            engineStartedAt: "original-run", ownerGeneration: UUID(), native: native,
            nativeObject: object, markdown: "עברית e\u{301}", responses: raw)
        let capabilities = UnifiedDocumentCapabilities(operations: [.read, .editText],
            editableTextBlockKinds: ["paragraph"], maximumAssetBytes: 4 * 1024 * 1024,
            contentIsServerReadable: true, preservedFormats: ["native-blocks"])
        let opaque = Data([0, 255, 7, 42])
        let projection = UnifiedEditorProjection(document: document, projectionID: "paragraph",
            revision: "v1", title: snapshot.title, source: snapshot.blocks[0].text,
            syntax: "markdown", opaqueState: opaque)
        let creationACK = UnifiedAcknowledgement(operationID: document.logicalID, document: document,
            strength: .historicalCreation, nativeVersionID: nil, observedEditorVersion: "v1",
            nativeResponse: raw.identity)
        let creation = UnifiedCreationResult(acknowledgement: creationACK, snapshot: snapshot)
        let edit = UnifiedTextEdit(operationID: UUID(), original: snapshot, blockID: "paragraph",
                                   text: "source after an uncertain write")
        let acknowledgement = UnifiedAcknowledgement(operationID: edit.operationID, document: document,
            strength: .nativeAccepted, nativeVersionID: "native-change", observedEditorVersion: nil,
            nativeResponse: Data("test receipt".utf8))
        let injected = UnifiedEditResult(acknowledgement: acknowledgement, currentSnapshot: nil)
        let seam = ConsumerSaveSeam(save: { _ in injected })
        let result = try await seam.save(edit)
        XCTAssertEqual(capabilities.contractVersion, "0.1.2")
        XCTAssertTrue(capabilities.supports(.editText))
        XCTAssertEqual(creation.snapshot.reference, document)
        XCTAssertEqual(projection.opaqueState, opaque)
        XCTAssertEqual(result.acknowledgement.operationID, edit.operationID)
        XCTAssertNil(result.currentSnapshot, "The public seam must represent unverified current state.")
        XCTAssertEqual(edit.original.responses.blockQuery, raw.blockQuery)
    }

    private struct ConsumerSaveSeam: Sendable {
        let save: @Sendable (UnifiedTextEdit) async throws -> UnifiedEditResult
    }
}
