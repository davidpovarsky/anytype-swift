import CoreGraphics
import CryptoKit
import Foundation
import PDFKit
import PinkhaKit
import XCTest
import ZIPFoundation
@testable import Anytype

/// Runs the original adapter and original writers. This file also compiles
/// against the original adapter: it never calls the newly added naming helper.
final class PinkhaNativeDocumentExportFileNameTests: XCTestCase {
    func testDOCXTitleNamesPreserveAllPartsAndSeparateExportOwnership() throws {
        try exercise(format: .docx, extensionValue: "docx")
    }

    func testPDFTitleNamesPreserveOriginalPagesAndSeparateExportOwnership() throws {
        try exercise(format: .pdf, extensionValue: "pdf")
    }

    private struct Case {
        let title: String
        let expectedStem: String
    }

    private struct Output {
        let url: URL
        let bytes: Data
    }

    private func exercise(format: PinkhaNativeDocumentExporter.Format,
                          extensionValue: String) throws {
        let cases = [
            Case(title: "  בְּרָכָה תשפ״ז  ", expectedStem: "בְּרָכָה תשפ״ז"),
            Case(title: "Chapter/Section: draft\\copy", expectedStem: "Chapter-Section- draft-copy"),
            Case(title: "Shared/Title", expectedStem: "Shared-Title"),
            Case(title: "Shared\\Title", expectedStem: "Shared-Title"),
            Case(title: "Shared/Title", expectedStem: "Shared-Title"),
            Case(title: "literal%2Fname.docx", expectedStem: "literal%2Fname.docx"),
            Case(title: ".", expectedStem: PinkhaName.app.text),
            Case(title: "", expectedStem: PinkhaName.app.text)
        ]
        let fileManager = FileManager.default
        let temporaryRoot = fileManager.temporaryDirectory.resolvingSymlinksInPath().standardizedFileURL
        var outputs: [Output] = []
        var ownedDirectories: [URL] = []
        defer {
            // Only directories returned by these actual exports and admitted
            // below belong to this fixture. Full bytes remain in xcresult.
            for directory in ownedDirectories {
                do { try fileManager.removeItem(at: directory) }
                catch { XCTFail("Own fixture cleanup failed: \(directory.path): \(error)") }
            }
        }

        for (index, item) in cases.enumerated() {
            let marker = "FILENAME_BODY_\(index)"
            let body = marker + " Original adapter payload, preserved verbatim."
            let snapshot = try PinkhaDocumentExportSnapshot(
                spaceID: "filename-space", objectID: "filename-document-\(index)",
                title: item.title, localeIdentifier: "he",
                blocks: [.init(id: "body-\(index)", text: .init(text: body),
                               direction: .leftToRight, alignment: .left)])
            let originalTitle = Data(snapshot.title.utf8)
            let originalBody = Data(snapshot.blocks[0].text.text.utf8)
            let url = try PinkhaNativeDocumentExporter.export(snapshot, format: format)
            let directory = url.deletingLastPathComponent()
            let prefix = "pinkha-export-"
            guard directory.deletingLastPathComponent().resolvingSymlinksInPath().standardizedFileURL == temporaryRoot,
                  directory.lastPathComponent.hasPrefix(prefix),
                  UUID(uuidString: String(directory.lastPathComponent.dropFirst(prefix.count))) != nil,
                  !ownedDirectories.contains(directory),
                  (try fileManager.attributesOfItem(atPath: directory.path)[.type] as? FileAttributeType) == .typeDirectory else {
                XCTFail("Exporter did not return a new original UUID directory")
                throw FixtureError.invalidOwnership
            }
            ownedDirectories.append(directory)

            let expectedName = item.expectedStem + "." + extensionValue
            XCTAssertEqual(Data(url.lastPathComponent.utf8), Data(expectedName.utf8),
                           "The original generic basename is the baseline failure, case \(index).")
            XCTAssertEqual(url.pathExtension, extensionValue)
            XCTAssertLessThanOrEqual(url.lastPathComponent.utf8.count, 240)
            XCTAssertEqual(url.standardizedFileURL.deletingLastPathComponent(),
                           directory.standardizedFileURL)
            XCTAssertEqual(try fileManager.contentsOfDirectory(atPath: directory.path),
                           [url.lastPathComponent],
                           "The original DOCX package staging directory must already be gone.")
            XCTAssertEqual(try fileManager.attributesOfItem(atPath: url.path)[.type] as? FileAttributeType,
                           .typeRegular)
            let bytes = try Data(contentsOf: url)
            XCTAssertFalse(bytes.isEmpty)
            keep(bytes, name: "\(extensionValue)-case-\(index)-actual",
                 type: extensionValue == "pdf" ? "com.adobe.pdf" : "org.openxmlformats.wordprocessingml.document")

            var evidence: [String: Any] = [
                "case": index, "format": extensionValue, "sourceTitleUTF8": originalTitle.base64EncodedString(),
                "sourceBodyUTF8": originalBody.base64EncodedString(), "expectedName": expectedName,
                "actualName": url.lastPathComponent, "actualURL": url.absoluteString,
                "ownedDirectory": directory.path, "bytes": bytes.count, "sha256": digest(bytes)
            ]
            switch format {
            case .docx:
                evidence["payload"] = try verifyDOCX(bytes, snapshot: snapshot, index: index)
            case .pdf:
                evidence["payload"] = try verifyPDF(bytes, snapshot: snapshot, marker: marker, index: index)
            }
            XCTAssertEqual(Data(snapshot.title.utf8), originalTitle)
            XCTAssertEqual(Data(snapshot.blocks[0].text.text.utf8), originalBody)
            keep(try JSONSerialization.data(withJSONObject: evidence, options: [.prettyPrinted, .sortedKeys]),
                 name: "\(extensionValue)-case-\(index)-evidence", type: "public.json")
            outputs.append(Output(url: url, bytes: bytes))
        }

        XCTAssertEqual(Set(ownedDirectories).count, cases.count)
        for output in outputs {
            XCTAssertEqual(try Data(contentsOf: output.url), output.bytes,
                           "Later exports, including identical/colliding titles, must not change an earlier file.")
        }
        XCTAssertNotEqual(outputs[2].url, outputs[3].url)
        XCTAssertNotEqual(outputs[2].url, outputs[4].url)
        XCTAssertEqual(outputs[2].url.lastPathComponent, outputs[3].url.lastPathComponent)
        XCTAssertEqual(outputs[2].url.lastPathComponent, outputs[4].url.lastPathComponent)
    }

    private func verifyDOCX(_ bytes: Data, snapshot: PinkhaDocumentExportSnapshot,
                            index: Int) throws -> [String: Any] {
        let expected = try PinkhaDOCXExport.parts(for: snapshot)
        let archive = try Archive(data: bytes, accessMode: .read)
        var actual: [String: Data] = [:]
        var directoryEntries: [String] = []
        for entry in archive {
            switch entry.type {
            case .directory:
                directoryEntries.append(entry.path)
                XCTAssertTrue(expected.keys.contains { $0.hasPrefix(entry.path) })
            case .file:
                XCTAssertNil(actual[entry.path], "Duplicate ZIP part")
                var part = Data()
                let checksum = try archive.extract(entry, bufferSize: 65_536, skipCRC32: false) { part.append($0) }
                XCTAssertEqual(checksum, entry.checksum)
                actual[entry.path] = part
            case .symlink:
                XCTFail("The original export package must not contain symbolic links")
            }
        }
        XCTAssertEqual(Set(actual.keys), Set(expected.keys))
        for path in expected.keys.sorted() {
            XCTAssertEqual(actual[path], expected[path], "Every original part byte must be preserved: \(path)")
        }
        let originalParts = expected.mapValues { $0.base64EncodedString() }
        keep(try JSONSerialization.data(withJSONObject: originalParts, options: [.sortedKeys]),
             name: "docx-case-\(index)-original-part-bytes", type: "public.json")
        return [
            "comparison": "all original writer part names and every part byte",
            "partCount": actual.count, "directoryEntries": directoryEntries.sorted(),
            "partSHA256": actual.mapValues { digest($0) },
            "zipMetadata": "Whole archive retained; separate ZIP generations are not asserted byte-identical."
        ]
    }

    private func verifyPDF(_ bytes: Data, snapshot: PinkhaDocumentExportSnapshot,
                           marker: String, index: Int) throws -> [String: Any] {
        let original = try PinkhaPDFExport.data(for: snapshot)
        keep(original, name: "pdf-case-\(index)-original-writer-reference", type: "com.adobe.pdf")
        let actualDocument = try XCTUnwrap(PDFDocument(data: bytes))
        let expectedDocument = try XCTUnwrap(PDFDocument(data: original))
        XCTAssertEqual(actualDocument.pageCount, expectedDocument.pageCount)
        XCTAssertEqual(actualDocument.pageCount, 1, "This is a deliberately short genuine document.")
        let actualTitle = actualDocument.documentAttributes?[PDFDocumentAttribute.titleAttribute] as? String ?? ""
        XCTAssertEqual(Data(actualTitle.utf8), Data(snapshot.title.utf8),
                       "Safe filename processing must not change the original PDF title.")
        XCTAssertTrue((actualDocument.string ?? "").contains(marker))
        let actualProvider = try XCTUnwrap(CGDataProvider(data: bytes as CFData))
        let expectedProvider = try XCTUnwrap(CGDataProvider(data: original as CFData))
        let actualCG = try XCTUnwrap(CGPDFDocument(actualProvider))
        let expectedCG = try XCTUnwrap(CGPDFDocument(expectedProvider))
        XCTAssertEqual(actualCG.numberOfPages, expectedCG.numberOfPages)
        var pageEvidence: [[String: Any]] = []
        for index in 0..<actualDocument.pageCount {
            let actualPage = try XCTUnwrap(actualDocument.page(at: index))
            let expectedPage = try XCTUnwrap(expectedDocument.page(at: index))
            XCTAssertEqual(Data((actualPage.string ?? "").utf8), Data((expectedPage.string ?? "").utf8))
            XCTAssertEqual(actualPage.bounds(for: .mediaBox), expectedPage.bounds(for: .mediaBox))
            XCTAssertEqual(actualPage.bounds(for: .cropBox), expectedPage.bounds(for: .cropBox))
            XCTAssertEqual(actualPage.rotation, expectedPage.rotation)
            XCTAssertTrue(actualPage.annotations.isEmpty)
            XCTAssertTrue(expectedPage.annotations.isEmpty)
            let actualRaster = try raster(try XCTUnwrap(actualCG.page(at: index + 1)))
            let expectedRaster = try raster(try XCTUnwrap(expectedCG.page(at: index + 1)))
            XCTAssertEqual(actualRaster, expectedRaster, "All native page RGBA bytes; no crop or tolerance.")
            pageEvidence.append([
                "page": index, "rgbaBytes": actualRaster.count,
                "actualRGBA256": digest(actualRaster), "originalRGBA256": digest(expectedRaster)
            ])
        }
        return [
            "comparison": "complete native pages/text/bounds/rotation and exact full-page RGBA",
            "actualSHA256": digest(bytes), "originalWriterSHA256": digest(original),
            "rawBytesEqual": bytes == original, "pages": pageEvidence,
            "actualMetadata": describedAttributes(actualDocument),
            "originalMetadata": describedAttributes(expectedDocument),
            "metadataPolicy": "Both complete PDFs retained unchanged; creation/ID metadata is not normalized or discarded."
        ]
    }

    private func raster(_ page: CGPDFPage) throws -> Data {
        let box = page.getBoxRect(.mediaBox)
        guard box.width.isFinite, box.height.isFinite, box.width > 0, box.height > 0,
              box.width <= 2_048, box.height <= 2_048 else { throw FixtureError.invalidPage }
        let width = Int(ceil(box.width))
        let height = Int(ceil(box.height))
        var data = Data(count: width * height * 4)
        try data.withUnsafeMutableBytes { buffer in
            let context = try XCTUnwrap(CGContext(data: buffer.baseAddress, width: width, height: height,
                bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
            let rectangle = CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height))
            context.setFillColor(CGColor(gray: 1, alpha: 1))
            context.fill(rectangle)
            context.concatenate(page.getDrawingTransform(.mediaBox, rect: rectangle, rotate: 0,
                                                         preserveAspectRatio: true))
            context.drawPDFPage(page)
        }
        return data
    }

    private func describedAttributes(_ document: PDFDocument) -> [String: String] {
        Dictionary(uniqueKeysWithValues: (document.documentAttributes ?? [:]).map {
            (String(describing: $0.key), String(describing: $0.value))
        })
    }

    private func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    private func keep(_ data: Data, name: String, type: String) {
        let attachment = XCTAttachment(data: data, uniformTypeIdentifier: type)
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    private enum FixtureError: Error {
        case invalidOwnership
        case invalidPage
    }
}
