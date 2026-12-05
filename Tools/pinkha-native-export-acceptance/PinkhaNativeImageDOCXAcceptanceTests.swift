import Foundation
import XCTest
import CoreGraphics
import ImageIO
import PinkhaKit
import ZIPFoundation

final class PinkhaNativeImageDOCXAcceptanceTests: XCTestCase {
    func testOriginalAdapterWritesCompleteUnchangedPackageAndNativeImages() throws {
        let png = try imageBytes("public.png", width: 32, height: 16)
        let jpeg = try imageBytes("public.jpeg", width: 16, height: 24)
        let body = "עִיּוּן English e\u{0301} 😀"
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let text = try PinkhaSemanticText(text: body).capturing(anchor,
            range: (body as NSString).range(of: "English")).after
        let table = PinkhaAuthoringTable(columnIDs: ["column"],
            rows: [.init(id: "row", isHeader: true, cellBlockIDs: ["cell"])])
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
            title: "מסמך תמונות & מקורות", localeIdentifier: "he-IL", blocks: [
                .init(id: "text", text: text, inlineStyles: [
                    .init(range: (body as NSString).range(of: "English"), styles: [.bold, .underline],
                          link: URL(string: "https://example.org/source?a=1&b=2")!)
                ], direction: .rightToLeft),
                .init(id: "body-image", text: try .init(text: ""), direction: .rightToLeft,
                    image: try .init(nativeObjectID: "same-file", fileName: "../../צילום.png", data: png)),
                .init(id: "table", text: try .init(text: ""), children: ["cell"],
                      direction: .rightToLeft, table: table),
                .init(id: "cell", text: try .init(text: "תא ראשון"), direction: .rightToLeft),
                .init(id: "note-image", text: try .init(text: ""), direction: .rightToLeft,
                    footnoteAnchor: anchor,
                    image: try .init(nativeObjectID: "same-file", fileName: "הערה.jpg", data: jpeg))
            ])
        let expected = try PinkhaDOCXExport.parts(for: value)
        let output = try PinkhaNativeDocumentExporter.export(value, format: .docx)
        defer { try? FileManager.default.removeItem(at: output.deletingLastPathComponent()) }
        XCTAssertEqual(output.lastPathComponent, "Pinkha.docx")
        XCTAssertFalse(FileManager.default.fileExists(atPath:
            output.deletingLastPathComponent().appendingPathComponent("package").path))
        let archive = try Archive(url: output, accessMode: .read)
        var actual: [String: Data] = [:]
        for entry in archive where entry.type == .file {
            XCTAssertFalse(entry.path.hasPrefix("/") || entry.path.split(separator: "/").contains(".."))
            XCTAssertNil(actual[entry.path], "duplicate archive entry: \(entry.path)")
            var data = Data()
            _ = try archive.extract(entry, consumer: { data.append($0) })
            actual[entry.path] = data
        }
        XCTAssertEqual(Set(actual.keys), Set(expected.keys))
        for (path, bytes) in expected {
            XCTAssertEqual(actual[path], bytes, "actual ZIP member differs: \(path)")
        }
        XCTAssertEqual(actual["word/media/image1.png"], png)
        XCTAssertEqual(actual["word/media/image2.jpg"], jpeg)
        let bodyXML = try XCTUnwrap(actual["word/document.xml"])
        let notesXML = try XCTUnwrap(actual["word/footnotes.xml"])
        XCTAssertEqual(try elements("a:blip", bodyXML).map { $0["r:embed"] }, ["image1"])
        XCTAssertEqual(try elements("a:blip", notesXML).map { $0["r:embed"] }, ["image2"])
        XCTAssertEqual(try elements("w:footnoteReference", bodyXML).map { $0["w:id"] }, ["1"])
        XCTAssertEqual(try elements("w:footnoteRef", notesXML).count, 1)
        XCTAssertEqual(try elements("w:tbl", bodyXML).count, 1)
        XCTAssertTrue(String(decoding: bodyXML, as: UTF8.self).contains("תא ראשון"))
        XCTAssertTrue(String(decoding: bodyXML, as: UTF8.self).contains("e\u{0301} 😀"))
        XCTAssertFalse(try elements("w:bidi", bodyXML).isEmpty)
        for (path, bytes) in actual where path.hasSuffix(".xml") || path.hasSuffix(".rels") {
            _ = try elements("__all__", bytes)
        }
        for path in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
            let relationships = try elements("Relationship", XCTUnwrap(actual[path]))
            for item in relationships where item["Type"]?.hasSuffix("/image") == true {
                XCTAssertNil(item["TargetMode"])
                XCTAssertNotNil(actual["word/" + (item["Target"] ?? "")])
            }
        }
        let link = try elements("Relationship", XCTUnwrap(actual["word/_rels/document.xml.rels"]))
            .first { $0["Type"]?.hasSuffix("/hyperlink") == true }
        XCTAssertEqual(link?["Target"], "https://example.org/source?a=1&b=2")
        XCTAssertEqual(link?["TargetMode"], "External")
        let images = try elements("image", XCTUnwrap(actual["customXml/item1.xml"]))
        XCTAssertEqual(images.map { $0["nativeObjectID"] }, ["same-file", "same-file"])
        XCTAssertEqual(images.map { $0["fileName"] }, ["../../צילום.png", "הערה.jpg"])
        if let destination = ProcessInfo.processInfo.environment["PINKHA_NATIVE_EXPORT_ARTIFACTS"] {
            let folder = URL(fileURLWithPath: destination, isDirectory: true)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try FileManager.default.copyItem(at: output, to: folder.appendingPathComponent("Pinkha.docx"))
            for (path, bytes) in actual {
                let url = folder.appendingPathComponent("unpacked").appendingPathComponent(path)
                try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
                try bytes.write(to: url)
            }
        }
    }

    func testUnsupportedContentFailsAndRemovesOnlyItsTemporaryExport() throws {
        let root = FileManager.default.temporaryDirectory
        let sentinel = root.appendingPathComponent("unrelated-file-" + UUID().uuidString)
        let sentinelBytes = Data("שמור".utf8)
        try sentinelBytes.write(to: sentinel)
        defer { try? FileManager.default.removeItem(at: sentinel) }
        let before = Set(try FileManager.default.contentsOfDirectory(atPath: root.path))
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "",
            localeIdentifier: "he-IL", blocks: [.init(id: "text", text: try .init(text: "preserve"))],
            exportRestrictions: ["unavailable native attachment"])
        XCTAssertThrowsError(try PinkhaNativeDocumentExporter.export(value, format: .docx)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("unavailable native attachment"))
        }
        XCTAssertEqual(Set(try FileManager.default.contentsOfDirectory(atPath: root.path)), before)
        XCTAssertEqual(try Data(contentsOf: sentinel), sentinelBytes)
    }

    func testCancelledExportDoesNotAllocateAnOutput() async throws {
        let root = FileManager.default.temporaryDirectory
        let before = Set(try FileManager.default.contentsOfDirectory(atPath: root.path))
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "",
            localeIdentifier: "he-IL", blocks: [.init(id: "text", text: try .init(text: "preserve"))])
        let rejected = await Task.detached {
            withUnsafeCurrentTask { $0?.cancel() }
            do {
                let output = try PinkhaNativeDocumentExporter.export(value, format: .docx)
                try? FileManager.default.removeItem(at: output.deletingLastPathComponent())
                return false
            } catch { return error is CancellationError }
        }.value
        XCTAssertTrue(rejected)
        XCTAssertEqual(Set(try FileManager.default.contentsOfDirectory(atPath: root.path)), before)
    }


    func testOriginalAdapterPreservesColorAndImagesTogether() throws {
        let bytes = try imageBytes("public.png", width: 16, height: 8)
        let green = PinkhaAuthoringTextColor(red: 16, green: 144, blue: 48)
        let blue = PinkhaAuthoringTextColor(red: 24, green: 64, blue: 224)
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "",
            localeIdentifier: "he-IL", blocks: [
                .init(id: "colored-text", text: try .init(text: "עברית English"),
                    inlineStyles: [.init(range: NSRange(location: 6, length: 7), styles: .bold, textColor: blue)],
                    direction: .rightToLeft, textColor: green),
                .init(id: "original-image", text: try .init(text: ""),
                    image: try .init(nativeObjectID: "original-file", fileName: "צילום.png", data: bytes))
            ])
        let expected = try PinkhaDOCXExport.parts(for: value)
        let output = try PinkhaNativeDocumentExporter.export(value, format: .docx)
        defer { try? FileManager.default.removeItem(at: output.deletingLastPathComponent()) }
        let archive = try Archive(url: output, accessMode: .read)
        var actual: [String: Data] = [:]
        for entry in archive where entry.type == .file {
            var data = Data()
            _ = try archive.extract(entry, consumer: { data.append($0) })
            XCTAssertNil(actual.updateValue(data, forKey: entry.path))
        }
        XCTAssertEqual(actual, expected)
        XCTAssertEqual(actual["word/media/image1.png"], bytes)
        let body = try XCTUnwrap(actual["word/document.xml"])
        XCTAssertEqual(try elements("w:color", body).map { $0["w:val"] }, [green.hexRGB, blue.hexRGB])
        XCTAssertEqual(try elements("a:blip", body).map { $0["r:embed"] }, ["image1"])
        XCTAssertFalse(try elements("w:bidi", body).isEmpty)
        XCTAssertTrue(String(decoding: body, as: UTF8.self).contains("עברית "))
        XCTAssertTrue(String(decoding: body, as: UTF8.self).contains("English"))
        if let destination = ProcessInfo.processInfo.environment["PINKHA_NATIVE_EXPORT_ARTIFACTS"] {
            let folder = URL(fileURLWithPath: destination, isDirectory: true)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try FileManager.default.copyItem(at: output, to: folder.appendingPathComponent("Pinkha-colors-and-images.docx"))
        }
    }

    private func imageBytes(_ type: String, width: Int, height: Int) throws -> Data {
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height,
            bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(red: 0.8, green: 0.2, blue: 0.6, alpha: 1)
        context.fill(CGRect(x: 0, y: 0, width: width, height: height))
        let data = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(data, type as CFString, 1, nil))
        CGImageDestinationAddImage(destination, try XCTUnwrap(context.makeImage()), nil)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        return data as Data
    }

    private func elements(_ name: String, _ data: Data) throws -> [[String: String]] {
        let collector = ElementCollector(name)
        let parser = XMLParser(data: data)
        parser.delegate = collector
        guard parser.parse() else { throw parser.parserError! }
        return collector.values
    }

    private final class ElementCollector: NSObject, XMLParserDelegate {
        let name: String
        var values: [[String: String]] = []
        init(_ name: String) { self.name = name }
        func parser(_ parser: XMLParser, didStartElement elementName: String,
                    namespaceURI: String?, qualifiedName: String?, attributes: [String: String]) {
            if elementName == name { values.append(attributes) }
        }
    }
}
