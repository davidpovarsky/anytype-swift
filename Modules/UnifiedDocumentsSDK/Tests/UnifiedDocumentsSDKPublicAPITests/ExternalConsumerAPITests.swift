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
        XCTAssertEqual(capabilities.contractVersion, "0.1.6")
        XCTAssertTrue(capabilities.supports(.editText))
        XCTAssertEqual(creation.snapshot.reference, document)
        XCTAssertEqual(projection.opaqueState, opaque)
        XCTAssertEqual(result.acknowledgement.operationID, edit.operationID)
        XCTAssertNil(result.currentSnapshot, "The public seam must represent unverified current state.")
        XCTAssertEqual(edit.original.responses.blockQuery, raw.blockQuery)
    }

    // Ordinary-import compile witness only; this is not called by the test and
    // does not create an owner, fake a capability or claim native execution.
    private func structuralAssetPublicSeam(_ adapter: ManagedDocumentsAdapter,
        document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        source: AnyManagedAssetSource, read: AnyTorahQuoteRead, record: AnyStructuralManagedAssetRecord
    ) async throws {
        _ = try await adapter.nativeStructuralAssetReadCapabilities(document)
        _ = try await adapter.readNativeStructuralAssetReferences(document, epochCID: read.editor.epochCID)
        _ = try await adapter.readAsset(record.asset, in: document)
        _ = try await adapter.nativeStructuralAssetAppendCapabilities(document)
        _ = try await adapter.nativeStructuralAssetReferenceCapabilities(document)
        let capture = try AnyStructuralManagedAssetAppendCapture(read: read, objectID: document.nativeObjectID,
            source: source, name: "report.pdf", mime: "application/pdf", consent: true)
        let operation = try AnyStructuralManagedAssetReferenceOperation.insert(record, presentation: .pdf,
            relativeTo: "native-target", placement: .after)
        let reference = try AnyStructuralManagedAssetReferenceCapture(read: read, objectID: document.nativeObjectID, operation: operation)
        try await adapter.withNativeStructuralAssets(document, journal: journal) { store in
            _ = try await store.retainAssetAppend(capture: capture, source: source)
            _ = try await store.resumeAssetPrepare(operationID: capture.operationID)
            _ = try await store.assetAppendStatus(operationID: capture.operationID)
            _ = try await store.commitAssetAppend(operationID: capture.operationID)
            _ = try await store.prepareAssetReference(reference)
            _ = try await store.resumeAssetReferencePrepare(operationID: reference.operationID)
            _ = try await store.assetReferenceStatus(operationID: reference.operationID)
            _ = try await store.commitAssetReference(operationID: reference.operationID)
            _ = try await store.readAssetReferences(epochCID: read.editor.epochCID)
            _ = try await store.readAssetContent(record)
        }
    }

    func testConsumerConstructsClosedTableAndRelationOperations() throws {
        let source = "| עברית e\u{301} | 🌱 |\n| --- | --- |\n"
        let table = try AnyStructuralTableSourceOperation(blockID: "native-table",
            sourceMarkdown: source, replacementMarkdown: source + "| exact | source |\n")
        XCTAssertTrue(table.sourceMarkdown.utf8.elementsEqual(source.utf8))
        XCTAssertEqual(table.original["Kind"]?.string, "replace-source")
        XCTAssertNil(table.original["Cells"])
        let property = try AnyNativePropertyKey(ownerID: "native-owner", propertyID: "native-relation")
        let values = ["any://space/target", "any://space/target"]
        let relation = try AnyStructuralRelationValueOperation(property: property, values: values)
        XCTAssertEqual(relation.values, values)
        XCTAssertEqual(relation.original["Kind"]?.string, "set-relation-values")
        XCTAssertNil(relation.original["Group"])
        XCTAssertEqual(try AnyStructuralRelationValueOperation(property: property, values: []).original["Values"], .array([]))
        XCTAssertEqual(UnifiedDocumentsContract.version, "0.1.6")
    }

    // Ordinary-import API witness only. Explicit policy/read inputs come from
    // the caller; this uninvoked function grants no capability or native lease.
    private func tableRelationPublicSeam(_ adapter: ManagedDocumentsAdapter,
        document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        read: AnyTorahQuoteRead, propertyPolicy: AnyNativePropertyPolicy,
        tableBlockID: String, rawTableSource: String, replacementTableSource: String,
        relationProperty: AnyNativePropertyKey, orderedValues: [String]
    ) async throws {
        _ = try await adapter.nativeStructuralWindowReadCapabilities(document)
        _ = try await adapter.nativeStructuralPropertyReadCapabilities(document)
        _ = try await adapter.readNativeStructuralWindow(document, epochCID: read.editor.epochCID)
        let catalog = try await adapter.readNativeStructuralPropertyCatalog(document, policy: propertyPolicy)
        _ = try await adapter.readNativeStructuralProperties(document, policy: propertyPolicy, catalog: catalog)
        _ = try await adapter.nativeTableSourceCapabilities(document)
        _ = try await adapter.nativeRelationValueCapabilities(document)
        let table = try AnyStructuralTableSourceCapture(read: read, objectID: document.nativeObjectID,
            operation: AnyStructuralTableSourceOperation(blockID: tableBlockID, sourceMarkdown: rawTableSource,
                replacementMarkdown: replacementTableSource))
        try await adapter.withNativeTableSource(document, journal: journal) { store in
            _ = try await store.prepareTableSource(table)
            _ = try await store.retainedTableSourceInput(operationID: table.operationID)
            _ = try await store.resumeTableSourcePrepare(operationID: table.operationID)
            _ = try await store.tableSourceStatus(operationID: table.operationID)
            _ = try await store.commitTableSource(operationID: table.operationID)
        }
        let relation = try AnyStructuralRelationValueCapture(read: read, objectID: document.nativeObjectID,
            operation: AnyStructuralRelationValueOperation(property: relationProperty, values: orderedValues))
        try await adapter.withNativeRelationValues(document, journal: journal) { store in
            _ = try await store.prepareRelationValue(relation)
            _ = try await store.retainedRelationValueInput(operationID: relation.operationID)
            _ = try await store.resumeRelationValuePrepare(operationID: relation.operationID)
            _ = try await store.relationValueStatus(operationID: relation.operationID)
            _ = try await store.commitRelationValue(operationID: relation.operationID)
            _ = try await store.readRelationValue(operationID: relation.operationID, policy: propertyPolicy)
        }
    }

    private struct ConsumerSaveSeam: Sendable {
        let save: @Sendable (UnifiedTextEdit) async throws -> UnifiedEditResult
    }
}
