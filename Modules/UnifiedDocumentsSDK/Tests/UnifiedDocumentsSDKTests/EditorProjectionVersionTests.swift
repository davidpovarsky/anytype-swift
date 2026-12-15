import Foundation
import PinkhaAnyEngine
import XCTest
@testable import UnifiedDocumentsSDK

@MainActor
final class EditorProjectionVersionTests: XCTestCase {
    private let nativeRevision = "revision-e\u{0301}"
    private let aliasedRevision = "revision-\u{00E9}"

    private func fixture() async throws -> (ManagedDocumentsAdapter, SDKFixtureBackend, UnifiedDocumentSnapshot) {
        let backend = SDKFixtureBackend()
        await backend.state.setProjectionVersion(nativeRevision)
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let document = try await adapter.resolve(nativeObjectID: "object")
        return (adapter, backend, try await adapter.read(document))
    }

    func testExactProjectionRevisionCanDispatchOriginalTextEdit() async throws {
        let (adapter, backend, snapshot) = try await fixture()
        let projection = try adapter.editorProjection(in: snapshot, blockID: "p")
        let restored = try adapter.editorProjection(opaqueState: projection.opaqueState)
        let edit = try adapter.prepareTextEdit(from: restored, source: "טקסט חדש", operationID: UUID())
        _ = try await adapter.apply(edit)

        let stats = await backend.state.stats()
        let sentRevision = try XCTUnwrap(stats.sent.last?["ifVersion"]?.string)
        XCTAssertTrue(sentRevision.utf8.elementsEqual(nativeRevision.utf8))
        XCTAssertEqual(stats.writes, 1)
    }

    func testNotebookProjectionRejectsAliasedCallerRevisionBeforeDispatch() async throws {
        let (adapter, backend, snapshot) = try await fixture()
        let original = try adapter.editorProjection(in: snapshot, blockID: "p")
        XCTAssertEqual(original.revision, aliasedRevision)
        XCTAssertFalse(original.revision.utf8.elementsEqual(aliasedRevision.utf8))
        let aliased = UnifiedEditorProjection(document: original.document, projectionID: original.projectionID,
            revision: aliasedRevision, title: original.title, source: original.source,
            syntax: original.syntax, opaqueState: original.opaqueState)

        do {
            let edit = try adapter.prepareTextEdit(from: aliased, source: "טיוטה", operationID: UUID())
            _ = try await adapter.apply(edit)
            XCTFail("The caller revision must match the archived bytes before preparing an edit")
        } catch UnifiedDocumentFailure.invalidReference {
        }
        XCTAssertThrowsError(try adapter.prepareTitleEdit(from: aliased, title: "כותרת", operationID: UUID())) {
            XCTAssertEqual($0 as? UnifiedDocumentFailure, .invalidReference)
        }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
        XCTAssertTrue(stats.sent.isEmpty)
        let unchanged = try await adapter.read(snapshot.reference)
        XCTAssertTrue(unchanged.nativeVersion.utf8.elementsEqual(nativeRevision.utf8))
        XCTAssertEqual(unchanged.blocks.map(\.text), snapshot.blocks.map(\.text))
    }

    func testFrozenProjectionRejectsAliasedMarkdownReadVersion() async throws {
        let (adapter, backend, original) = try await fixture()
        let mismatched = UnifiedDocumentSnapshot(reference: original.reference, nativeVersion: aliasedRevision,
            engineStartedAt: original.engineStartedAt, ownerGeneration: original.ownerGeneration,
            native: original.native, nativeObject: original.nativeObject, markdown: original.markdown,
            responses: original.responses)
        let projection = try adapter.editorProjection(in: mismatched, blockID: "p")

        XCTAssertThrowsError(try adapter.editorProjection(opaqueState: projection.opaqueState)) {
            XCTAssertEqual($0 as? UnifiedDocumentFailure, .invalidReference)
        }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
        XCTAssertTrue(stats.sent.isEmpty)
    }
}

private extension SDKFixtureState {
    func setProjectionVersion(_ version: String) {
        self.version = version
    }
}
