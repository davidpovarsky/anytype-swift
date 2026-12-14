import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
@testable import UnifiedDocumentsSDK

/// SDK identity/admission checks. Successful original transport is covered by
/// AnyManagedRichReadTests; this backend cannot emulate a native rich service.
@MainActor
final class NativeRichReadAdmissionTests: XCTestCase {
    func testOriginalNativeServiceIsRequiredAndFixtureBackendIsNeverSubstituted() async throws {
        let backend = SDKFixtureBackend()
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let document = try await adapter.resolve(nativeObjectID: "object")
        do {
            _ = try await adapter.readNativeRichDocument(document)
            XCTFail("A generic backend was substituted for the original rich reader")
        } catch { XCTAssertEqual(error as? AnyStructuralEditorError, .unavailable) }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0); XCTAssertTrue(stats.sent.isEmpty)
    }

    func testScopeAndSignedLogicalIdentityAreCheckedBeforeTheRichReader() async throws {
        let backend = SDKFixtureBackend()
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let document = try await adapter.resolve(nativeObjectID: "object")
        let foreign = try ManagedDocumentsAdapter(backend: backend, workspaceID: "another-workspace")
        do {
            _ = try await foreign.readNativeRichDocument(document)
            XCTFail("Foreign workspace entered the rich reader")
        } catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .wrongOwner) }
        let changed = try UnifiedDocumentReference(scope: document.scope, logicalID: UUID(),
            nativeObjectID: document.nativeObjectID)
        do {
            _ = try await adapter.readNativeRichDocument(changed)
            XCTFail("Changed signed logical identity entered the rich reader")
        } catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .invalidReference) }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0); XCTAssertTrue(stats.sent.isEmpty)
    }

    func testRevokedAdapterRejectsRichReadBeforeNativeServiceDispatch() async throws {
        let backend = SDKFixtureBackend()
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let document = try await adapter.resolve(nativeObjectID: "object")
        await backend.state.configure(allow: false)
        do {
            _ = try await adapter.readNativeRichDocument(document)
            XCTFail("A revoked adapter attempted a rich read")
        } catch { XCTAssertEqual(error as? AnyEngineError, .http(status: 403, code: "permission_denied")) }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0); XCTAssertTrue(stats.sent.isEmpty)
    }
}
