import PinkhaAnyEngine
import XCTest
@testable import UnifiedDocumentsSDK

@MainActor
final class DocumentCatalogTests: XCTestCase {
    func testPickerReturnsOriginalReferenceAndKeepsLegacyRowsUnselectable() async throws {
        let backend = SDKFixtureBackend()
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let picker = DocumentPicker(source: adapter)
        let page = try await picker.choices()
        let expected = try await adapter.resolve(nativeObjectID: "object")
        XCTAssertEqual(page.rows.map(\.title), ["שלום"])
        XCTAssertEqual(page.rows.first?.selection, expected)
        XCTAssertNil(page.nextCursor)

        await backend.state.configure(identityAbsent: true)
        let legacy = try await picker.choices()
        XCTAssertEqual(legacy.rows.map(\.title), ["שלום"])
        XCTAssertNil(legacy.rows.first?.selection)

        await backend.state.configure(allow: false)
        do {
            _ = try await picker.choices()
            XCTFail("Listing succeeded after access was revoked")
        } catch {
            XCTAssertEqual(error as? AnyEngineError, .http(status: 403, code: "permission_denied"))
        }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
    }

    func testEmptyFilteredPagePreservesCursorAndRejectsChangedFilter() async throws {
        let backend = SDKFixtureBackend()
        await backend.state.configure(unified: true)
        await backend.state.setQueryResponse(.object(["documents": .array([]), "nextAfterId": .string("ordinary-root")]))
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let picker = DocumentPicker(source: adapter)
        let page = try await picker.choices(text: "e\u{0301}")
        XCTAssertTrue(page.rows.isEmpty)
        let cursor = try XCTUnwrap(page.nextCursor)
        do {
            _ = try await picker.choices(text: "é", after: cursor)
            XCTFail("Changed filter accepted the original cursor")
        } catch {
            XCTAssertEqual(error as? UnifiedDocumentFailure, .wrongOwner)
        }
    }
}
