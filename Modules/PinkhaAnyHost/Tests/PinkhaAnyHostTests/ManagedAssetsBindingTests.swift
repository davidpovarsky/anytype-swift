import Foundation
import XCTest
@testable import PinkhaAnyHost
@testable import PinkhaAnyEngine

final class ManagedAssetsBindingTests: XCTestCase {
    func testManagedAssetRouteAdmissionIsExact() {
        let root = ["v1", "pinkha", "bound", "spaces", "native-space", "managed-documents", "native-root", "assets"]
        let id = String(repeating: "a", count: 64)
        XCTAssertTrue(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: root))
        XCTAssertTrue(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "POST", path: root))
        XCTAssertTrue(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: root + [id, "content"]))
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "POST", path: root + [id, "content"]))
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: root + [id.uppercased(), "content"]))
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "PATCH", path: root))
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: root + ["..", "content"]))
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: root + [id, "content", "other"]))
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: ["v1", "spaces", "native-space", "files", id, "content"]))
    }

    func testManagedAssetReferencePublicInitializationChecksPathAndDigest() throws {
        let digest = String(repeating: "a", count: 64)
        let ref = try AnyManagedAssetReference(fileID: digest, objectID: "native-root", name: "בדיקה.pdf",
            mime: "application/pdf", size: 4 * 1024 * 1024, sha256: digest)
        XCTAssertEqual(ref.fileID, digest)
        XCTAssertThrowsError(try AnyManagedAssetReference(fileID: digest, objectID: "foreign/root",
            name: ref.name, mime: ref.mime, size: ref.size, sha256: digest))
        XCTAssertThrowsError(try AnyManagedAssetReference(fileID: digest, objectID: "native-root",
            name: ref.name, mime: ref.mime, size: ref.size, sha256: digest.uppercased()))
    }

    func testManagedAssetHebrewFilenameAndBoundedFingerprint() async throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: directory) }
        let source = directory.appendingPathComponent("תמונה.png")
        let png = try XCTUnwrap(Data(base64Encoded: "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgKD/zHwAEAQJDQpWkbwAAAABJRU5ErkJggg=="))
        try png.write(to: source)
        let selection = try await AnyManagedAssetSource.read(fileURL: source)
        XCTAssertEqual(selection.size, Int64(png.count))
        XCTAssertEqual(selection.sha256, AnyContentDigest.sha256(png))
        XCTAssertTrue(AnyHTTPClient.validManagedAssetUpload(name: source.lastPathComponent, mime: "image/png", ifVersion: "abc"))
        XCTAssertFalse(AnyHTTPClient.validManagedAssetUpload(name: "תמונה/פרטית.png", mime: "image/png", ifVersion: "abc"))

        let symlink = directory.appendingPathComponent("symlink.png")
        try FileManager.default.createSymbolicLink(at: symlink, withDestinationURL: source)
        do {
            _ = try await AnyManagedAssetSource.read(fileURL: symlink)
            XCTFail("managed asset staging followed a symbolic link")
        } catch let error as AnyEngineError {
            guard case .invalidOperation = error else { return XCTFail("unexpected error: \(error)") }
        }
        let oversized = directory.appendingPathComponent("oversized.bin")
        try Data(repeating: 0, count: AnyManagedAssetSource.maximumBytes + 1).write(to: oversized)
        do {
            _ = try await AnyManagedAssetSource.read(fileURL: oversized)
            XCTFail("managed asset staging accepted data past the bound")
        } catch let error as AnyEngineError {
            guard case .readLimit = error else { return XCTFail("unexpected error: \(error)") }
        }
    }
}
