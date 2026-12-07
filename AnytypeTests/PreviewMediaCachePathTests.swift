import AnytypeCore
import Foundation
import Services
import UIKit
import XCTest
@testable import Anytype

@MainActor
final class PreviewMediaCachePathTests: XCTestCase {
    func testUnnamedFileWithExtensionPersistsAtCanonicalPathAndReopens() throws {
        let scope = try PreviewCacheScope(count: 1)
        defer { scope.cleanup() }
        let details = scope.details(0, name: "", ext: "pdf", layout: .file)
        let payload = Data("%PDF-1.7\noriginal unnamed file\n%%EOF\n".utf8)
        try storeFile(details, payload: payload)
        try assertCachedReopen(details, payload: payload)
        XCTAssertEqual(details.fileName, ".pdf", "The display title is not the cache key")
    }

    func testUnnamedFileWithoutExtensionUsesObjectIDAndReopens() throws {
        let scope = try PreviewCacheScope(count: 1)
        defer { scope.cleanup() }
        let details = scope.details(0, name: "", ext: "", layout: .file)
        let payload = Data([0, 255, 13, 10, 0, 128, 42])
        try storeFile(details, payload: payload)
        try assertCachedReopen(details, payload: payload)
        XCTAssertEqual(details.fileDirectoryName, details.id)
        XCTAssertEqual(details.fileName, "")
    }

    func testNamedFileSuffixAndUnicodeControlsPreserveOriginalNames() throws {
        let inputs = [
            ("source", "pdf"),
            ("source.pdf", "pdf"),
            ("מקור שָׁלוֹם", "pdf"),
            ("A e\u{301} 👩‍💻", ""),
            ("UPPER.PDF", "pdf")
        ]
        let scope = try PreviewCacheScope(count: inputs.count)
        defer { scope.cleanup() }
        for (index, input) in inputs.enumerated() {
            let details = scope.details(index, name: input.0, ext: input.1, layout: .file)
            let payload = Data("file control \(index): \(input.0)\u{0}".utf8)
            XCTAssertEqual(Array(details.name.utf8), Array(input.0.utf8))
            XCTAssertEqual(details.fileDirectoryName, details.fileName)
            try storeFile(details, payload: payload)
            try assertCachedReopen(details, payload: payload)
        }
    }

    func testDistinctUnnamedObjectsAndSameObjectRewriteKeepPayloadsSeparate() throws {
        let scope = try PreviewCacheScope(count: 2)
        defer { scope.cleanup() }
        let first = scope.details(0, name: "", ext: "bin", layout: .file)
        let second = scope.details(1, name: "", ext: "bin", layout: .file)
        let firstPayload = Data([1, 0, 255, 17])
        let secondPayload = Data([2, 0, 254, 18])
        let replacement = Data([3, 0, 253, 19, 20])

        try storeFile(first, payload: firstPayload)
        try storeFile(second, payload: secondPayload)
        try assertCachedReopen(first, payload: firstPayload)
        try assertCachedReopen(second, payload: secondPayload)
        XCTAssertNotEqual(canonicalURL(first), canonicalURL(second))

        try storeFile(first, payload: replacement)
        try assertCachedReopen(first, payload: replacement)
        try assertCachedReopen(second, payload: secondPayload)
    }

    func testFileWriteFailureThrowsWithoutPublishingAnUnwrittenURL() throws {
        let scope = try PreviewCacheScope(count: 1)
        defer { scope.cleanup() }
        let details = scope.details(0, name: "document", ext: "bin", layout: .file)
        let obstruction = scope.originalRoots[0]
        let originalBytes = Data("owned fixture obstruction".utf8)
        try originalBytes.write(to: obstruction, options: [.atomic])

        let output = PreviewCacheOutput()
        let handler = FilePreviewMediaHandler(fileDetails: details)
        handler.output = output
        XCTAssertThrowsError(try handler.updatePreviewItemURL(with: Data([8, 9, 10])))
        XCTAssertTrue(output.snapshot().isEmpty)
        XCTAssertEqual(try Data(contentsOf: obstruction), originalBytes)
        withExtendedLifetime(handler) {}
        withExtendedLifetime(output) {}
    }

    func testUnnamedImagePreservesProvidedOriginalDataAndReopens() async throws {
        let scope = try PreviewCacheScope(count: 1)
        defer { scope.cleanup() }
        let details = scope.details(0, name: "", ext: "png", layout: .image)
        let supplied = try XCTUnwrap(makeImage(width: 1, height: 1).pngData())
        let differentImage = makeImage(width: 3, height: 2)
        let record = try await storeImage(
            details, image: differentImage, data: supplied, isPreview: false, scope: scope)
        assertPublished(record, at: canonicalURL(details), payload: supplied)
        let decoded = try XCTUnwrap(UIImage(data: try XCTUnwrap(record.bytes)))
        XCTAssertEqual(decoded.cgImage?.width, 1)
        XCTAssertEqual(decoded.cgImage?.height, 1)
        XCTAssertEqual(differentImage.cgImage?.width, 3)
        try assertCachedReopen(details, payload: supplied)
    }

    func testUnnamedImageWithoutExtensionUsesCanonicalOriginalComponent() async throws {
        let scope = try PreviewCacheScope(count: 1)
        defer { scope.cleanup() }
        let details = scope.details(0, name: "", ext: "", layout: .image)
        let supplied = try XCTUnwrap(makeImage(width: 2, height: 1).pngData())
        let record = try await storeImage(
            details, image: makeImage(width: 4, height: 2),
            data: supplied, isPreview: false, scope: scope)
        assertPublished(record, at: canonicalURL(details), payload: supplied)
        try assertCachedReopen(details, payload: supplied)
        XCTAssertEqual(details.fileName, "")
        XCTAssertEqual(details.fileDirectoryName, details.id)
    }

    func testNamedImageSuffixAndUnicodeControlsPreserveOriginalNames() async throws {
        let inputs = [("picture.png", "png"), ("תמונה e\u{301} 👩‍💻", "png")]
        let scope = try PreviewCacheScope(count: inputs.count)
        defer { scope.cleanup() }
        for (index, input) in inputs.enumerated() {
            let details = scope.details(index, name: input.0, ext: input.1, layout: .image)
            let supplied = try XCTUnwrap(makeImage(width: index + 1, height: 2).pngData())
            let record = try await storeImage(
                details, image: makeImage(width: 4, height: 3),
                data: supplied, isPreview: false, scope: scope)
            XCTAssertEqual(Array(details.name.utf8), Array(input.0.utf8))
            XCTAssertEqual(details.fileDirectoryName, details.fileName)
            assertPublished(record, at: canonicalURL(details), payload: supplied)
            try assertCachedReopen(details, payload: supplied)
        }
    }

    func testImageWithoutProvidedDataKeepsOriginalPNGFallback() async throws {
        let scope = try PreviewCacheScope(count: 1)
        defer { scope.cleanup() }
        let details = scope.details(0, name: "", ext: "png", layout: .image)
        let record = try await storeImage(
            details, image: makeImage(width: 4, height: 3),
            data: nil, isPreview: false, scope: scope)
        let bytes = try XCTUnwrap(record.bytes, record.readError ?? "Missing callback bytes")
        XCTAssertEqual(Array(bytes.prefix(8)), [137, 80, 78, 71, 13, 10, 26, 10])
        let decoded = try XCTUnwrap(UIImage(data: bytes))
        XCTAssertEqual(decoded.cgImage?.width, 4)
        XCTAssertEqual(decoded.cgImage?.height, 3)
        assertPublished(record, at: canonicalURL(details), payload: bytes)
        try assertCachedReopen(details, payload: bytes)
    }

    func testPreviewRemainsSeparateUntilOriginalImageIsActuallyWritten() async throws {
        let scope = try PreviewCacheScope(count: 1)
        defer { scope.cleanup() }
        let details = scope.details(0, name: "", ext: "png", layout: .image)
        let preview = try await storeImage(
            details, image: makeImage(width: 1, height: 1),
            data: nil, isPreview: true, scope: scope)
        let expectedPreview = FileManager.previewPath(
            objectId: details.id, fileName: details.fileDirectoryName)
        let previewBytes = try XCTUnwrap(preview.bytes)
        assertPublished(preview, at: expectedPreview, payload: previewBytes)
        XCTAssertNotEqual(expectedPreview, canonicalURL(details))
        XCTAssertFalse(FileManager.default.fileExists(atPath: canonicalURL(details).relativePath))
        // Do not create PreviewRemoteItem on this intentional original-cache miss.

        let original = try XCTUnwrap(makeImage(width: 5, height: 4).pngData())
        let record = try await storeImage(
            details, image: makeImage(width: 2, height: 2),
            data: original, isPreview: false, scope: scope)
        assertPublished(record, at: canonicalURL(details), payload: original)
        try assertCachedReopen(details, payload: original)
        XCTAssertEqual(try Data(contentsOf: expectedPreview), previewBytes)
    }

    private func canonicalURL(_ details: FileDetails) -> URL {
        FileManager.originalPath(objectId: details.id, fileName: details.fileDirectoryName)
    }

    private func storeFile(
        _ details: FileDetails,
        payload: Data,
        file: StaticString = #filePath,
        line: UInt = #line
    ) throws {
        let output = PreviewCacheOutput()
        let handler = FilePreviewMediaHandler(fileDetails: details)
        handler.output = output
        try handler.updatePreviewItemURL(with: payload)
        let records = output.snapshot()
        XCTAssertEqual(records.count, 1, "One callback after the synchronous write", file: file, line: line)
        let record = try XCTUnwrap(records.first, file: file, line: line)
        assertPublished(record, at: canonicalURL(details), payload: payload, file: file, line: line)
        withExtendedLifetime(handler) {}
        withExtendedLifetime(output) {}
    }

    private func storeImage(
        _ details: FileDetails,
        image: UIImage,
        data: Data?,
        isPreview: Bool,
        scope: PreviewCacheScope,
        file: StaticString = #filePath,
        line: UInt = #line
    ) async throws -> PreviewCacheOutput.Record {
        let output = PreviewCacheOutput()
        let handler = ImagePreviewMediaHandler(fileDetails: details, previewImage: nil)
        handler.output = output
        // Preserve both weak-reference participants through the original asynchronous callback.
        defer {
            withExtendedLifetime(handler) {}
            withExtendedLifetime(output) {}
        }
        scope.writePending = true
        handler.updatePreviewItemURL(with: image, data: data, isPreview: isPreview)

        do {
            let deadline = DispatchTime.now().uptimeNanoseconds + 5_000_000_000
            while output.snapshot().isEmpty && DispatchTime.now().uptimeNanoseconds < deadline {
                try await Task.sleep(nanoseconds: 5_000_000)
            }
            let records = output.snapshot()
            guard !records.isEmpty else {
                XCTFail("Original image write did not publish within 5 seconds: \(details.id)",
                        file: file, line: line)
                throw PreviewCacheFixtureError.callbackTimeout
            }
            // The original handler calls output only after its last filesystem operation.
            // The sink has also completed its real read before making this record visible.
            // This proves file-I/O completion, not that a global queue worker was joined.
            scope.writePending = false
            XCTAssertEqual(records.count, 1, "One callback for one original write", file: file, line: line)
            return try XCTUnwrap(records.first, file: file, line: line)
        } catch {
            scope.preserveUnresolved(handler: handler, output: output)
            throw error
        }
    }

    private func assertPublished(
        _ record: PreviewCacheOutput.Record,
        at expected: URL,
        payload: Data,
        file: StaticString = #filePath,
        line: UInt = #line
    ) {
        XCTAssertEqual(record.path, expected, "Producer and original lookup must use one cache key",
                       file: file, line: line)
        XCTAssertNil(record.readError, "The callback must follow an actual completed write",
                     file: file, line: line)
        XCTAssertEqual(record.bytes, payload, "Read the real bytes during the original callback",
                       file: file, line: line)
        XCTAssertEqual(Array(record.path.lastPathComponent.utf8),
                       Array(expected.lastPathComponent.utf8), file: file, line: line)
    }

    private func assertCachedReopen(
        _ details: FileDetails,
        payload: Data,
        file: StaticString = #filePath,
        line: UInt = #line
    ) throws {
        let expected = canonicalURL(details)
        var isDirectory = ObjCBool(false)
        // This is a throwing guard, not a non-fatal assertion followed by construction.
        // An incorrect baseline producer must never start the original network path.
        guard FileManager.default.fileExists(atPath: expected.relativePath, isDirectory: &isDirectory),
              !isDirectory.boolValue else {
            XCTFail("Canonical original cache file is absent; refusing network-backed reopen: \(expected.path)",
                    file: file, line: line)
            throw PreviewCacheFixtureError.canonicalFileMissing
        }
        let attributes = try FileManager.default.attributesOfItem(atPath: expected.path)
        guard attributes[.type] as? FileAttributeType == .typeRegular else {
            XCTFail("The cached original is not a regular file", file: file, line: line)
            throw PreviewCacheFixtureError.canonicalFileMissing
        }
        XCTAssertEqual(try Data(contentsOf: expected), payload, file: file, line: line)

        let item = details.previewRemoteItem
        XCTAssertEqual(item.id, details.id, file: file, line: line)
        XCTAssertEqual(item.fileDetails.name, details.name, file: file, line: line)
        XCTAssertEqual(item.previewItemTitle, details.fileName, file: file, line: line)
        XCTAssertEqual(item.previewItemURL, expected, "The original initializer must reuse the real file",
                       file: file, line: line)
        let reopened = try XCTUnwrap(item.previewItemURL, file: file, line: line)
        XCTAssertEqual(try Data(contentsOf: reopened), payload, file: file, line: line)
    }

    private func makeImage(width: Int, height: Int) -> UIImage {
        let size = CGSize(width: CGFloat(width), height: CGFloat(height))
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = false
        return UIGraphicsImageRenderer(size: size, format: format).image { context in
            context.cgContext.setFillColor(UIColor(red: 0.2, green: 0.4, blue: 0.8, alpha: 1).cgColor)
            context.cgContext.fill(CGRect(origin: .zero, size: size))
        }
    }
}

private enum PreviewCacheFixtureError: Error {
    case ownedPathAlreadyExists
    case canonicalFileMissing
    case callbackTimeout
}

private final class PreviewCacheOutput: PreviewMediaHandlingOutput, @unchecked Sendable {
    struct Record {
        let path: URL
        let bytes: Data?
        let readError: String?
    }

    private let lock = NSLock()
    private var records: [Record] = []

    func onUpdate(path: URL) {
        let record: Record
        do {
            record = Record(path: path, bytes: try Data(contentsOf: path), readError: nil)
        } catch {
            record = Record(path: path, bytes: nil, readError: String(describing: error))
        }
        lock.lock()
        records.append(record)
        lock.unlock()
    }

    func snapshot() -> [Record] {
        lock.lock()
        defer { lock.unlock() }
        return records
    }
}

@MainActor
private final class PreviewCacheScope {
    let ids: [String]
    let originalRoots: [URL]
    private let previewRoots: [URL]
    var writePending = false
    private var mustPreserve = false

    init(count: Int) throws {
        let prefix = "pinkha-preview-cache-\(UUID().uuidString)"
        ids = (0..<count).map { "\(prefix)-\($0)" }
        originalRoots = ids.map {
            FileManager.originalPath(objectId: $0, fileName: "probe").deletingLastPathComponent()
        }
        previewRoots = ids.map {
            FileManager.previewPath(objectId: $0, fileName: "probe")
                .deletingLastPathComponent().deletingLastPathComponent()
        }
        for path in originalRoots + previewRoots {
            do {
                _ = try FileManager.default.attributesOfItem(atPath: path.path)
                throw PreviewCacheFixtureError.ownedPathAlreadyExists
            } catch let error as NSError where error.domain == NSCocoaErrorDomain &&
                                               (error.code == NSFileNoSuchFileError || error.code == NSFileReadNoSuchFileError) {
                // An actual absent unique namespace is the only admitted starting state.
            }
        }
    }

    func details(_ index: Int, name: String, ext: String, layout: DetailsLayout) -> FileDetails {
        FileDetails(objectDetails: ObjectDetails(id: ids[index], values: [
            BundledPropertyKey.name.rawValue: name.protobufValue,
            BundledPropertyKey.fileExt.rawValue: ext.protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: layout.rawValue.protobufValue,
            BundledPropertyKey.spaceId.rawValue: "preview-cache-fixture-space".protobufValue
        ]))
    }

    func preserveUnresolved(handler: ImagePreviewMediaHandler, output: PreviewCacheOutput) {
        mustPreserve = true
        PreviewCacheUnresolved.shared.retain([self, handler, output])
    }

    func cleanup(file: StaticString = #filePath, line: UInt = #line) {
        guard !writePending && !mustPreserve else {
            XCTFail("Unresolved original asynchronous write: retaining handlers, output and owned paths",
                    file: file, line: line)
            return
        }
        for path in originalRoots + previewRoots {
            do {
                try FileManager.default.removeItem(at: path)
            } catch let error as NSError where error.domain == NSCocoaErrorDomain &&
                                               (error.code == NSFileNoSuchFileError || error.code == NSFileReadNoSuchFileError) {
                // An unused owned namespace needs no cleanup.
            } catch {
                XCTFail("Could not remove the completed fixture namespace \(path.path): \(error)",
                        file: file, line: line)
            }
        }
    }
}

private final class PreviewCacheUnresolved: @unchecked Sendable {
    static let shared = PreviewCacheUnresolved()
    private let lock = NSLock()
    private var retained: [[AnyObject]] = []

    func retain(_ objects: [AnyObject]) {
        lock.lock()
        retained.append(objects)
        lock.unlock()
    }
}
