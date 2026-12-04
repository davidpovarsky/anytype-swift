import XCTest
import UnifiedDocumentsSDK
import PinkhaAnyHost
import PinkhaAnyEngine

/// Ordinary imports only. This fixture never fabricates a selected startup,
/// native receipt or runtime-qualified owner, and performs no network call.
final class ExperimentalStructuralPublicAPITests: XCTestCase {
    func testExperimentalObservationIsPublicAndDoesNotSupplyAnOwner() throws {
        let observation = try AnyManagedExperimentalStructuralCapabilities(.object([:]))
        XCTAssertFalse(observation.declared)
        XCTAssertFalse(observation.admitted)
        XCTAssertEqual(AnyManagedStructuralWriterPolicy.disabled.rawValue, "")
    }

    // Compile-only API closure. A future actual owner comes from the original
    // application startup/consent lifecycle; this method is never invoked here.
    private func ordinarySignatures(adapter: ManagedDocumentsAdapter,
        document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        owner: AnyManagedExperimentalStructuralOwner
    ) async throws {
        _ = try await adapter.nativeManagedExperimentalStructuralCapabilities(document)
        _ = try await adapter.withNativeExperimentalStructuralDocument(document, journal: journal,
            experimentalOwner: owner) { _ in true }
        _ = try await adapter.withNativeRichDocument(document, journal: journal,
            experimentalOwner: owner) { _ in true }
        _ = try await adapter.withNativeStructuralAssets(document, journal: journal,
            experimentalOwner: owner) { _ in true }
        _ = try await adapter.withNativeTableSource(document, journal: journal,
            experimentalOwner: owner) { _ in true }
        _ = try await adapter.withNativeRelationValues(document, journal: journal,
            experimentalOwner: owner) { _ in true }
    }
}
