import Foundation
import XCTest
import PinkhaAnyHost
import UnifiedDocumentsSDK

/// Ordinary imports intentionally enforce the public cross-application contract.
/// These are value-construction checks, not native storage or replay acceptance.
final class PublicResultConstructionTests: XCTestCase {
    func testConsumerConstructsNativeAndLegacyListingWithoutNormalizingValues() throws {
        let scope = try UnifiedDocumentScope(accountID: "account", workspaceID: "workspace", spaceID: "space")
        let reference = try UnifiedDocumentReference(scope: scope, logicalID: UUID(), nativeObjectID: "native-object")
        let title = "עברית e\u{301}"
        let native = UnifiedDocumentSummary(nativeObjectID: reference.nativeObjectID, title: title,
            reference: reference, identityMigrationRequired: false)
        let legacy = UnifiedDocumentSummary(nativeObjectID: "legacy-object", title: "Legacy",
            reference: nil, identityMigrationRequired: true)
        let cursor = "opaque:e\u{301}:next"
        let page = UnifiedDocumentPage(documents: [native, legacy], nextCursor: cursor)
        XCTAssertEqual(page.documents.map(\.nativeObjectID), ["native-object", "legacy-object"])
        XCTAssertEqual(page.documents[0].reference, reference)
        XCTAssertTrue(page.documents[0].title.utf8.elementsEqual(title.utf8))
        XCTAssertNil(page.documents[1].reference)
        XCTAssertTrue(page.documents[1].identityMigrationRequired)
        XCTAssertTrue(try XCTUnwrap(page.nextCursor).utf8.elementsEqual(cursor.utf8))
        XCTAssertNil(UnifiedDocumentPage(documents: [], nextCursor: nil).nextCursor)
    }

    func testConsumerPreservesOriginalAssetPageAndRecoveryUncertainty() {
        let assets = UnifiedAssetPage(assets: [], nextCursor: "original-asset-cursor")
        XCTAssertTrue(assets.assets.isEmpty)
        XCTAssertEqual(assets.nextCursor, "original-asset-cursor")
        let logicalID = UUID()
        let unknown = UnifiedCreationStatus(logicalID: logicalID, state: .legacyUnresolved,
            nativeObjectID: nil, firstParagraphID: nil)
        XCTAssertEqual(unknown.logicalID, logicalID)
        XCTAssertEqual(unknown.state, .legacyUnresolved)
        XCTAssertNil(unknown.nativeObjectID)
        XCTAssertNil(unknown.firstParagraphID)
        XCTAssertFalse(unknown.canResumeOriginal)
        let prepared = UnifiedCreationStatus(logicalID: logicalID, state: .rootPrepared,
            nativeObjectID: "original-object", firstParagraphID: "original-paragraph")
        XCTAssertEqual(prepared.nativeObjectID, "original-object")
        XCTAssertEqual(prepared.firstParagraphID, "original-paragraph")
        XCTAssertTrue(prepared.canResumeOriginal)
    }
}
