#if canImport(CoreGraphics) && canImport(ImageIO)
import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import CoreGraphics
import ImageIO
import XCTest
@testable import PinkhaKit

/// Exercises the original exporter and native ImageIO payloads. Shared package
/// media must never collapse a native block, drawing occurrence or provenance.
final class PinkhaDOCXImageResourceReuseTests: XCTestCase {
    func testRepeatedUprightNativeImagesReuseMediaButKeepEveryOccurrence() throws {
        for type in ["public.png", "public.jpeg"] {
            let image = try nativeImage(id: "same-native-file", name: "מָקוֹר e\u{0301}.bin", type: type)
            let blocks = try (0..<32).map { index in
                try imageBlock("image-\(index)", image,
                    direction: index.isMultiple(of: 2) ? .rightToLeft : .leftToRight,
                    alignment: index.isMultiple(of: 3) ? .center : .automatic,
                    indentation: Double(index % 4) * 6)
            }
            let value = snapshot(blocks)
            let parts = try PinkhaDOCXExport.parts(for: value)
            let mediaPath = "word/media/image1." + image.format.fileExtension
            XCTAssertEqual(media(parts).count, 1)
            XCTAssertEqual(parts[mediaPath], image.data)
            let body = try part("word/document.xml", parts)
            XCTAssertEqual(try attributes("wp:docPr", body).compactMap { $0["id"] },
                           (1...32).map { String($0) })
            XCTAssertEqual(try attributes("a:blip", body).compactMap { $0["r:embed"] },
                           Array(repeating: "image1", count: 32))
            XCTAssertEqual(try attributes("a:graphicFrameLocks", body).compactMap { $0["noChangeAspect"] },
                           Array(repeating: "1", count: 32))
            let provenance = try attributes("image", part("customXml/item1.xml", parts))
            XCTAssertEqual(provenance.count, 32)
            for row in provenance {
                XCTAssertEqual(Data(try XCTUnwrap(row["nativeObjectID"]).utf8), Data(image.nativeObjectID.utf8))
                XCTAssertEqual(Data(try XCTUnwrap(row["fileName"]).utf8), Data(image.fileName.utf8))
                XCTAssertEqual(row["mediaPart"], mediaPath)
                XCTAssertEqual(row["dataProvenance"], "native-provider-returned")
            }
            try assertRelationships(parts, ids: ["image1"], targets: ["media/image1." + image.format.fileExtension])
            XCTAssertEqual(value.blocks.map(\.id), blocks.map(\.id))
            XCTAssertTrue(value.blocks.allSatisfy { $0.image?.data == image.data })
        }
    }

    func testRepeatedOrientedImageSharesExactNativeDisplayAcrossBodyAndRealFootnote() throws {
        for (type, orientation) in [("public.png", 6), ("public.jpeg", 5)] {
            let image = try nativeImage(id: "oriented-native", name: "תמונה מקורית", type: type, orientation: orientation)
            let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
            let source = try PinkhaSemanticText(text: "ANCHOR מקור").capturing(anchor,
                range: NSRange(location: 0, length: 6)).after
            let note = PinkhaAuthoringBlock(id: "note-image", text: try .init(text: ""),
                children: ["note-text"], direction: .rightToLeft, footnoteAnchor: anchor, image: image)
            let value = snapshot([
                .init(id: "source", text: source),
                try imageBlock("body-image-1", image, indentation: 12),
                try imageBlock("body-image-2", image, direction: .leftToRight, alignment: .center),
                note,
                .init(id: "note-text", text: try .init(text: "NOTE עִיּוּן e\u{0301}"))
            ])
            let projection = try PinkhaFootnoteProjection(snapshot: value)
            XCTAssertTrue(projection.issues.isEmpty)
            XCTAssertEqual(projection.entries.count, 1)
            let parts = try PinkhaDOCXExport.parts(for: value)
            let single = try PinkhaDOCXExport.parts(for: snapshot([try imageBlock("single", image)]))
            XCTAssertEqual(media(parts).count, 2)
            XCTAssertEqual(parts["word/media/image1." + image.format.fileExtension], image.data)
            XCTAssertEqual(parts["word/media/image1-display.png"], single["word/media/image1-display.png"],
                           "Reuse must retain the complete original native display derivation.")
            XCTAssertNotNil(parts["word/media/image1-display.png"])
            let body = try part("word/document.xml", parts)
            let notes = try part("word/footnotes.xml", parts)
            XCTAssertEqual(try attributes("wp:docPr", body).compactMap { $0["id"] }, ["1", "2"])
            XCTAssertEqual(try attributes("wp:docPr", notes).compactMap { $0["id"] }, ["3"])
            XCTAssertEqual(try attributes("a:blip", body).compactMap { $0["r:embed"] },
                           ["image1Display", "image1Display"])
            XCTAssertEqual(try attributes("a:blip", notes).compactMap { $0["r:embed"] }, ["image1Display"])
            XCTAssertEqual(try attributes("a14:imgLayer", notes).compactMap { $0["r:embed"] }, ["image1"])
            XCTAssertEqual(try attributes("w:footnoteReference", body).compactMap { $0["w:id"] }, ["1"])
            XCTAssertEqual(try attributes("w:footnoteRef", notes).count, 1)
            XCTAssertTrue(try textRuns(notes).contains("NOTE עִיּוּן e\u{0301}"))
            let provenance = try attributes("image", part("customXml/item1.xml", parts))
            XCTAssertEqual(provenance.count, 3)
            for row in provenance {
                XCTAssertEqual(row["nativeObjectID"], image.nativeObjectID)
                XCTAssertEqual(row["orientation"], String(orientation))
                XCTAssertEqual(row["displayMediaPart"], "word/media/image1-display.png")
            }
            try assertRelationships(parts, ids: ["image1", "image1Display"],
                targets: ["media/image1." + image.format.fileExtension, "media/image1-display.png"])
        }
    }

    func testSameNativeIdentityWithDifferentProviderBytesOrDimensionsStaysSeparate() throws {
        let first = try nativeImage(id: "same-file", name: "same-name.png", red: 0.8)
        let changed = try nativeImage(id: "same-file", name: "same-name.png", red: 0.2)
        let resized = try nativeImage(id: "same-file", name: "same-name.png", width: 32)
        XCTAssertNotEqual(first.data, changed.data)
        XCTAssertNotEqual(first.pixelWidth, resized.pixelWidth)
        let images = [first, changed, resized, first]
        let blocks = try images.enumerated().map { try imageBlock("image-\($0.offset)", $0.element) }
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        XCTAssertEqual(media(parts).count, 3)
        XCTAssertEqual(parts["word/media/image1.png"], first.data)
        XCTAssertEqual(parts["word/media/image2.png"], changed.data)
        XCTAssertEqual(parts["word/media/image3.png"], resized.data)
        let body = try part("word/document.xml", parts)
        XCTAssertEqual(try attributes("a:blip", body).compactMap { $0["r:embed"] },
                       ["image1", "image2", "image3", "image1"])
        XCTAssertEqual(try attributes("wp:docPr", body).compactMap { $0["id"] }, ["1", "2", "3", "4"])
        let provenance = try attributes("image", part("customXml/item1.xml", parts))
        XCTAssertEqual(provenance.compactMap { $0["pixelWidth"] }, images.map { String($0.pixelWidth) })
        XCTAssertEqual(provenance.compactMap { $0["mediaPart"] },
                       ["word/media/image1.png", "word/media/image2.png", "word/media/image3.png", "word/media/image1.png"])
    }

    func testByteDistinctNativeIdentitiesAndNamesNeverCollapseUnderUnicodeEquality() throws {
        let data = try imageData()
        let decomposedID = "file-e\u{0301}", composedID = "file-\u{00E9}"
        let decomposedName = "name-e\u{0301}.png", composedName = "name-\u{00E9}.png"
        XCTAssertEqual(decomposedID, composedID)
        XCTAssertNotEqual(Data(decomposedID.utf8), Data(composedID.utf8))
        XCTAssertEqual(decomposedName, composedName)
        XCTAssertNotEqual(Data(decomposedName.utf8), Data(composedName.utf8))
        let a = try PinkhaAuthoringImage(nativeObjectID: decomposedID, fileName: "plain.png", data: data)
        let b = try PinkhaAuthoringImage(nativeObjectID: composedID, fileName: "plain.png", data: data)
        let c = try PinkhaAuthoringImage(nativeObjectID: decomposedID, fileName: decomposedName, data: data)
        let d = try PinkhaAuthoringImage(nativeObjectID: decomposedID, fileName: composedName, data: data)
        let images = [a, b, c, d, c]
        let blocks = try images.enumerated().map { try imageBlock("image-\($0.offset)", $0.element) }
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        XCTAssertEqual(media(parts).count, 4)
        XCTAssertTrue(media(parts).values.allSatisfy { $0 == data })
        XCTAssertEqual(try attributes("a:blip", part("word/document.xml", parts)).compactMap { $0["r:embed"] },
                       ["image1", "image2", "image3", "image4", "image3"])
        let provenance = try attributes("image", part("customXml/item1.xml", parts))
        XCTAssertEqual(provenance.count, images.count)
        for (row, image) in zip(provenance, images) {
            XCTAssertEqual(Data(try XCTUnwrap(row["nativeObjectID"]).utf8), Data(image.nativeObjectID.utf8))
            XCTAssertEqual(Data(try XCTUnwrap(row["fileName"]).utf8), Data(image.fileName.utf8))
        }
    }

    func testSharedMediaKeepsPerOccurrenceDrawingIDsFallbackNamesAndGeometry() throws {
        let large = try nativeImage(id: "large", name: "", width: 2000, height: 1000)
        let small = try nativeImage(id: "small", name: "small.png", width: 8, height: 4)
        let insets: [Double] = [0, 24, 48]
        var blocks = try insets.enumerated().map { index, inset in
            try imageBlock("large-\(index)", large,
                direction: index.isMultiple(of: 2) ? .rightToLeft : .leftToRight,
                indentation: inset)
        }
        blocks.append(try imageBlock("small", small))
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        XCTAssertEqual(media(parts).count, 2)
        XCTAssertEqual(parts["word/media/image1.png"], large.data)
        XCTAssertEqual(parts["word/media/image2.png"], small.data)
        let body = try part("word/document.xml", parts)
        let properties = try attributes("wp:docPr", body)
        XCTAssertEqual(properties.compactMap { $0["id"] }, ["1", "2", "3", "4"])
        XCTAssertEqual(properties.compactMap { $0["name"] }, ["Image 1", "Image 2", "Image 3", "small.png"])
        XCTAssertEqual(try attributes("a:blip", body).compactMap { $0["r:embed"] },
                       ["image1", "image1", "image1", "image2"])
        let extents = try attributes("wp:extent", body)
        XCTAssertEqual(extents.count, 4)
        for (row, inset) in zip(extents, insets) {
            let width = try XCTUnwrap(Double(row["cx"] ?? ""))
            let height = try XCTUnwrap(Double(row["cy"] ?? ""))
            XCTAssertEqual(width, ((11906.0 - 1134 - 1134) / 20 - inset) * 12700, accuracy: 1)
            XCTAssertEqual(width / height, 2, accuracy: 0.00001)
        }
        XCTAssertEqual(extents.last?["cx"], "76200")
        XCTAssertEqual(extents.last?["cy"], "38100")
    }

    func testSameIdentityWithDifferentNativeOrientationsRetainsBothOriginalResources() throws {
        let upright = try nativeImage(id: "same", name: "same", orientation: 1)
        let turned = try nativeImage(id: "same", name: "same", orientation: 6)
        XCTAssertNotEqual(upright.data, turned.data)
        XCTAssertEqual(upright.orientation, .up)
        XCTAssertEqual(turned.orientation, .right)
        let images = [upright, turned, upright, turned]
        let parts = try PinkhaDOCXExport.parts(for: snapshot(
            images.enumerated().map { try imageBlock("image-\($0.offset)", $0.element) }))
        XCTAssertEqual(media(parts).count, 3)
        XCTAssertEqual(parts["word/media/image1.png"], upright.data)
        XCTAssertEqual(parts["word/media/image2.png"], turned.data)
        XCTAssertNotNil(parts["word/media/image2-display.png"])
        XCTAssertNil(parts["word/media/image1-display.png"])
        XCTAssertEqual(try attributes("a:blip", part("word/document.xml", parts)).compactMap { $0["r:embed"] },
                       ["image1", "image2Display", "image1", "image2Display"])
    }

    func testReuseLivesOnlyInsideOneOriginalExport() throws {
        let first = try nativeImage(id: "native", name: "same.png", red: 0.8)
        let replacement = try nativeImage(id: "native", name: "same.png", red: 0.1)
        let initial = snapshot([try imageBlock("one", first), try imageBlock("two", first)])
        let parts = try PinkhaDOCXExport.parts(for: initial)
        XCTAssertEqual(media(parts).count, 1)
        let next = try PinkhaDOCXExport.parts(for: snapshot([try imageBlock("next", replacement)]))
        XCTAssertEqual(media(next).count, 1)
        XCTAssertEqual(next["word/media/image1.png"], replacement.data)
        XCTAssertNotEqual(next["word/media/image1.png"], first.data)
        XCTAssertEqual(try PinkhaDOCXExport.parts(for: initial), parts,
                       "A later export cannot change the original complete part bytes.")
    }

    func testRepeatedMediaPreservesOriginalCalloutTableColorLinksAndFootnoteContent() throws {
        let image = try nativeImage(id: "shared", name: "מקור.png")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let sourceText = "SOURCE עִיּוּן e\u{0301}"
        let source = try PinkhaSemanticText(text: sourceText).capturing(anchor,
            range: NSRange(location: 0, length: 6)).after
        let color = PinkhaAuthoringTextColor(red: 20, green: 30, blue: 40)
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"],
            rows: [.init(id: "row", isHeader: true, cellBlockIDs: ["left-cell", "right-cell"])])
        let value = snapshot([
            .init(id: "source", text: source, inlineStyles: [
                .init(range: NSRange(location: 0, length: 6), styles: [.bold],
                      link: URL(string: "https://example.org/original?x=1&y=2"))
            ], direction: .rightToLeft, textColor: color),
            .init(id: "callout", text: try .init(text: "CALLOUT מקורי"), direction: .rightToLeft,
                  callout: .init(icon: .emoji("📝"), backgroundColor: color)),
            try imageBlock("body-image", image),
            .init(id: "table", text: try .init(text: ""), children: table.materializedCellBlockIDs, table: table),
            .init(id: "left-cell", text: try .init(text: "TABLELEFT"), textColor: color),
            .init(id: "right-cell", text: try .init(text: "TABLERIGHT")),
            .init(id: "note", text: try .init(text: "NOTE עִיּוּן"), children: ["note-image"],
                  direction: .rightToLeft, footnoteAnchor: anchor),
            try imageBlock("note-image", image),
            .init(id: "end", text: try .init(text: "DOCUMENTEND"))
        ])
        let originalTexts = value.blocks.map { Data($0.text.text.utf8) }
        let parts = try PinkhaDOCXExport.parts(for: value)
        XCTAssertEqual(media(parts).count, 1)
        XCTAssertEqual(parts["word/media/image1.png"], image.data)
        let body = try part("word/document.xml", parts)
        let notes = try part("word/footnotes.xml", parts)
        XCTAssertEqual(try attributes("w:tbl", body).count, 1)
        XCTAssertEqual(try attributes("w:footnoteReference", body).compactMap { $0["w:id"] }, ["1"])
        XCTAssertEqual(try attributes("w:footnoteRef", notes).count, 1)
        XCTAssertEqual(try attributes("a:blip", body).compactMap { $0["r:embed"] }, ["image1"])
        XCTAssertEqual(try attributes("a:blip", notes).compactMap { $0["r:embed"] }, ["image1"])
        XCTAssertTrue(try attributes("w:color", body).contains { $0["w:val"] == "141E28" })
        XCTAssertTrue(try attributes("w:shd", body).contains { $0["w:fill"] == "141E28" })
        let visibleBody = try textRuns(body).joined()
        for text in [sourceText, "CALLOUT מקורי", "TABLELEFT", "TABLERIGHT", "DOCUMENTEND"] {
            XCTAssertTrue(visibleBody.contains(text), text)
        }
        XCTAssertTrue(try textRuns(notes).joined().contains("NOTE עִיּוּן"))
        XCTAssertTrue(try attributes("Relationship", part("word/_rels/document.xml.rels", parts))
            .contains { $0["Target"] == "https://example.org/original?x=1&y=2" && $0["TargetMode"] == "External" })
        let provenance = try part("customXml/item1.xml", parts)
        XCTAssertEqual(try attributes("block", provenance).compactMap { $0["id"] }, value.blocks.map(\.id))
        XCTAssertEqual(try attributes("image", provenance).compactMap { $0["nativeObjectID"] }, ["shared", "shared"])
        XCTAssertEqual(try attributes("callout", provenance).first?["iconText"], "📝")
        XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) }, originalTexts)
    }

    func testLongOriginalDocumentRetainsEveryBlockWithOneExactImagePayload() throws {
        let image = try nativeImage(id: "repeated-native-file", name: "מקור חוזר.png")
        let labels = (0..<256).map { "ENTRY\($0) עִיּוּן e\u{0301}" }
        var blocks: [PinkhaAuthoringBlock] = []
        for (index, label) in labels.enumerated() {
            blocks.append(.init(id: "text-\(index)", text: try .init(text: label), direction: .rightToLeft))
            blocks.append(try imageBlock("image-\(index)", image, indentation: Double(index % 3) * 6))
        }
        let value = snapshot(blocks)
        let parts = try PinkhaDOCXExport.parts(for: value)
        XCTAssertEqual(media(parts).count, 1)
        XCTAssertEqual(media(parts).values.reduce(0) { $0 + $1.count }, image.data.count,
                       "Media storage grows with distinct captured native images, not repeated occurrences.")
        let body = try part("word/document.xml", parts)
        XCTAssertEqual(try textRuns(body).map { Data($0.utf8) }, labels.map { Data($0.utf8) })
        XCTAssertEqual(try attributes("wp:docPr", body).compactMap { $0["id"] },
                       (1...256).map { String($0) })
        XCTAssertEqual(try attributes("a:blip", body).count, 256)
        let provenance = try part("customXml/item1.xml", parts)
        XCTAssertEqual(try attributes("block", provenance).compactMap { $0["id"] }, blocks.map(\.id))
        XCTAssertEqual(try attributes("image", provenance).count, 256)
        XCTAssertEqual(value.blocks.count, 512)
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he-IL", blocks: blocks)
    }

    private func imageBlock(_ id: String, _ image: PinkhaAuthoringImage,
                            direction: PinkhaAuthoringDirection = .rightToLeft,
                            alignment: PinkhaAuthoringAlignment = .automatic,
                            indentation: Double = 0) throws -> PinkhaAuthoringBlock {
        .init(id: id, text: try .init(text: ""), direction: direction, alignment: alignment,
              indentationLevel: indentation > 0 ? 1 : 0, indentationPoints: indentation, image: image)
    }

    private func nativeImage(id: String, name: String, type: String = "public.png", orientation: Int = 1,
                             width: Int = 24, height: Int = 12, red: CGFloat = 0.8) throws -> PinkhaAuthoringImage {
        let data = try imageData(type: type, orientation: orientation, width: width, height: height, red: red)
        let image = try PinkhaAuthoringImage(nativeObjectID: id, fileName: name, data: data)
        XCTAssertEqual(image.orientation.rawValue, orientation)
        XCTAssertEqual(image.pixelWidth, width)
        XCTAssertEqual(image.pixelHeight, height)
        XCTAssertEqual(image.data, data)
        return image
    }

    private func imageData(type: String = "public.png", orientation: Int = 1,
                           width: Int = 24, height: Int = 12, red: CGFloat = 0.8) throws -> Data {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
            bytesPerRow: width * 4, space: space,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
        let colors: [(CGFloat, CGFloat, CGFloat)] = [(red, 0.1, 0.2), (0.1, 0.8, 0.2),
                                                      (0.1, 0.2, 0.9), (0.9, 0.8, 0.1)]
        for (index, color) in colors.enumerated() {
            context.setFillColor(CGColor(srgbRed: color.0, green: color.1, blue: color.2, alpha: 1))
            context.fill(CGRect(x: index.isMultiple(of: 2) ? 0 : width / 2,
                y: index < 2 ? 0 : height / 2, width: width / 2, height: height / 2))
        }
        let image = try XCTUnwrap(context.makeImage())
        let bytes = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(bytes as CFMutableData, type as CFString, 1, nil))
        CGImageDestinationAddImage(destination, image, [
            kCGImagePropertyOrientation as String: orientation,
            kCGImageDestinationLossyCompressionQuality as String: 1.0
        ] as CFDictionary)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        let data = bytes as Data
        let source = try XCTUnwrap(CGImageSourceCreateWithData(data as CFData, nil))
        XCTAssertEqual(CGImageSourceGetCount(source), 1)
        let properties = try XCTUnwrap(CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [String: Any])
        XCTAssertEqual((properties[kCGImagePropertyOrientation as String] as? NSNumber)?.intValue, orientation,
                       "The fixture must contain an actual native image orientation.")
        return data
    }

    private func media(_ parts: [String: Data]) -> [String: Data] {
        parts.filter { $0.key.hasPrefix("word/media/") }
    }

    private func part(_ path: String, _ parts: [String: Data]) throws -> Data {
        try XCTUnwrap(parts[path], path)
    }

    private func assertRelationships(_ parts: [String: Data], ids: [String], targets: [String]) throws {
        for path in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
            let rows = try attributes("Relationship", part(path, parts))
                .filter { $0["Type"]?.hasSuffix("/image") == true }
            XCTAssertEqual(rows.compactMap { $0["Id"] }, ids, path)
            XCTAssertEqual(rows.compactMap { $0["Target"] }, targets, path)
            for row in rows {
                XCTAssertNil(row["TargetMode"])
                XCTAssertNotNil(parts["word/" + (row["Target"] ?? "")])
            }
        }
    }

    private func attributes(_ name: String, _ data: Data) throws -> [[String: String]] {
        let collector = Reader(element: name)
        let parser = XMLParser(data: data)
        parser.delegate = collector
        guard parser.parse() else {
            throw NSError(domain: "PinkhaDOCXImageResourceReuseTests.XML", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: String(describing: parser.parserError)])
        }
        return collector.attributes
    }

    private func textRuns(_ data: Data) throws -> [String] {
        let collector = Reader(element: "w:t")
        let parser = XMLParser(data: data)
        parser.delegate = collector
        guard parser.parse() else {
            throw NSError(domain: "PinkhaDOCXImageResourceReuseTests.Text", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: String(describing: parser.parserError)])
        }
        return collector.text
    }

    private final class Reader: NSObject, XMLParserDelegate {
        let element: String
        var attributes: [[String: String]] = []
        var text: [String] = []
        private var currentText: String?
        init(element: String) { self.element = element }
        func parser(_ parser: XMLParser, didStartElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?, attributes attributeDict: [String: String] = [:]) {
            if elementName == element { attributes.append(attributeDict) }
            if elementName == "w:t" { currentText = "" }
        }
        func parser(_ parser: XMLParser, foundCharacters string: String) {
            if let value = currentText { currentText = value + string }
        }
        func parser(_ parser: XMLParser, didEndElement elementName: String,
                    namespaceURI: String?, qualifiedName qName: String?) {
            if elementName == "w:t", let value = currentText {
                text.append(value)
                currentText = nil
            }
        }
    }
}
#endif
