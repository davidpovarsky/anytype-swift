import Foundation
import XCTest
#if canImport(CoreGraphics) && canImport(ImageIO)
import CoreGraphics
import ImageIO
@testable import PinkhaKit

final class PinkhaImageDOCXExportTests: XCTestCase {
    func testOriginalImagePayloadRetainsProviderBytesAndNativeIdentity() throws {
        for format in ["public.png", "public.jpeg"] {
            let data = try imageData(format: format, width: 24, height: 12)
            let image = try PinkhaAuthoringImage(nativeObjectID: "file-e\u{0301}",
                fileName: "../../צילום & \"מקור\".bin", data: data)
            XCTAssertEqual(image.data, data)
            XCTAssertEqual(Data(image.nativeObjectID.utf8), Data("file-e\u{0301}".utf8))
            XCTAssertEqual(image.fileName, "../../צילום & \"מקור\".bin")
            XCTAssertEqual(image.pixelWidth, 24)
            XCTAssertEqual(image.pixelHeight, 12)
            XCTAssertEqual(image.format, format == "public.png" ? .png : .jpeg)
        }
    }

    func testIncompleteUnsupportedAndRotatedImagesFailWithoutTransformingBytes() throws {
        let png = try imageData()
        let jpeg = try imageData(format: "public.jpeg")
        let rotated = try imageData(format: "public.jpeg", orientation: 6)
        let gif = try imageData(format: "com.compuserve.gif")
        for (name, data) in [("empty", Data()), ("unrecognized", Data("not an image".utf8)), ("truncatedPNG", Data(png.dropLast(16))), ("truncatedJPEG", Data(jpeg.dropLast(2))), ("rotatedJPEG", rotated), ("GIF", gif)] {
            XCTAssertThrowsError(try PinkhaAuthoringImage(nativeObjectID: "file",
                fileName: "source", data: data), name)
        }
        XCTAssertThrowsError(try PinkhaAuthoringImage(nativeObjectID: "", fileName: "", data: png))
    }

    func testImageCapabilityAndStructuralRefusalsRemainExplicit() throws {
        let image = try PinkhaAuthoringImage(nativeObjectID: "same-file", fileName: "source.png",
                                             data: imageData())
        let valid = snapshot([.init(id: "image", text: try .init(text: ""), image: image)])
        XCTAssertNoThrow(try valid.validated(requireExportable: false))
        XCTAssertThrowsError(try valid.validated())
        XCTAssertNoThrow(try valid.validated(supportsImages: true))
        let text = try PinkhaSemanticText(text: "must not disappear")
        let unsupported = snapshot([.init(id: "image", text: text, image: image)])
        XCTAssertThrowsError(try unsupported.validated(supportsImages: true))
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: unsupported))
        let heading = snapshot([.init(id: "image", text: try .init(text: ""), style: .heading(1), image: image)])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: heading))
        let restricted = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "",
            localeIdentifier: "he-IL", blocks: valid.blocks, exportRestrictions: ["original attachment"])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: restricted)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("original attachment"))
        }
    }

    func testBodyAndImageOnlyFootnoteHaveRealMediaRelationshipsAndExactBytes() throws {
        let png = try imageData()
        let jpeg = try imageData(format: "public.jpeg", red: 0.2)
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let text = try PinkhaSemanticText(text: "עִיּוּן English").capturing(anchor,
            range: ("עִיּוּן English" as NSString).range(of: "English")).after
        let bodyImage = try PinkhaAuthoringImage(nativeObjectID: "same-file",
            fileName: "../../צילום & \"א\".png", data: png)
        let noteImage = try PinkhaAuthoringImage(nativeObjectID: "same-file",
            fileName: "הערה.jpg", data: jpeg)
        let value = snapshot([
            .init(id: "text", text: text, direction: .rightToLeft),
            .init(id: "body-image", text: try .init(text: ""), direction: .rightToLeft,
                  alignment: .right, image: bodyImage),
            .init(id: "note-image", text: try .init(text: ""), direction: .rightToLeft,
                  footnoteAnchor: anchor, image: noteImage)
        ])
        let projection = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 1)
        let parts = try PinkhaDOCXExport.parts(for: value)
        XCTAssertEqual(parts["word/media/image1.png"], png)
        XCTAssertEqual(parts["word/media/image2.jpg"], jpeg)
        XCTAssertEqual(parts.filter { $0.key.hasPrefix("word/media/") }.count, 2)
        XCTAssertFalse(parts.keys.contains { $0.contains("..") || $0.contains("צילום") })
        for (path, data) in parts where path.hasSuffix(".xml") || path.hasSuffix(".rels") {
            _ = try attributes("__all__", in: data, context: path)
        }
        let body = try XCTUnwrap(parts["word/document.xml"])
        let notes = try XCTUnwrap(parts["word/footnotes.xml"])
        XCTAssertEqual(try attributes("a:blip", in: body).map { $0["r:embed"] }, ["image1"])
        XCTAssertEqual(try attributes("a:blip", in: notes).map { $0["r:embed"] }, ["image2"])
        XCTAssertEqual(try attributes("w:footnoteRef", in: notes).count, 1)
        XCTAssertEqual(try attributes("w:footnoteReference", in: body).map { $0["w:id"] }, ["1"])
        for name in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
            let relationships = try attributes("Relationship", in: XCTUnwrap(parts[name]))
                .filter { $0["Type"]?.hasSuffix("/image") == true }
            XCTAssertEqual(relationships.map { $0["Id"] }, ["image1", "image2"])
            for relationship in relationships {
                XCTAssertNil(relationship["TargetMode"])
                XCTAssertNotNil(parts["word/" + (relationship["Target"] ?? "")])
            }
        }
        let metadata = try attributes("image", in: XCTUnwrap(parts["customXml/item1.xml"]))
        XCTAssertEqual(metadata.map { $0["nativeObjectID"] }, ["same-file", "same-file"])
        XCTAssertEqual(metadata.map { $0["fileName"] }, [bodyImage.fileName, noteImage.fileName])
        XCTAssertEqual(Set(metadata.compactMap { $0["dataProvenance"] }), ["native-provider-returned"])
        let defaults = try attributes("Default", in: XCTUnwrap(parts["[Content_Types].xml"]))
        XCTAssertEqual(defaults.filter { $0["Extension"] == "png" }.first?["ContentType"], "image/png")
        XCTAssertEqual(defaults.filter { $0["Extension"] == "jpg" }.first?["ContentType"], "image/jpeg")
        XCTAssertTrue(String(decoding: body, as: UTF8.self).contains("<w:bidi/>"))
        XCTAssertEqual(try attributes("w:jc", in: body).last?["w:val"], "right")
        if let destination = ProcessInfo.processInfo.environment["PINKHA_DOCX_IMAGE_ARTIFACT_DIR"] {
            for (name, data) in parts {
                let url = URL(fileURLWithPath: destination).appendingPathComponent(name)
                try FileManager.default.createDirectory(at: url.deletingLastPathComponent(),
                    withIntermediateDirectories: true)
                try data.write(to: url, options: .atomic)
            }
        }
    }

    func testDrawingAspectRatioAndIndentationFitTheActualPageWithoutUpscaling() throws {
        let large = try PinkhaAuthoringImage(nativeObjectID: "large", fileName: "wide.png",
            data: imageData(width: 2000, height: 1000))
        let small = try PinkhaAuthoringImage(nativeObjectID: "small", fileName: "small.png",
            data: imageData(width: 8, height: 4))
        let parts = try PinkhaDOCXExport.parts(for: snapshot([
            .init(id: "large", text: try .init(text: ""), indentationLevel: 1,
                  indentationPoints: 24, image: large),
            .init(id: "small", text: try .init(text: ""), image: small)
        ]))
        let xml = try XCTUnwrap(parts["word/document.xml"])
        let extents = try attributes("wp:extent", in: xml)
        XCTAssertEqual(extents.count, 2)
        let width = try XCTUnwrap(Double(extents[0]["cx"] ?? ""))
        let height = try XCTUnwrap(Double(extents[0]["cy"] ?? ""))
        XCTAssertEqual(width / height, 2, accuracy: 0.00001)
        XCTAssertEqual(width, ((11906.0 - 1134 - 1134) / 20 - 24) * 12700, accuracy: 1)
        XCTAssertEqual(extents[1]["cx"], "76200")
        XCTAssertEqual(extents[1]["cy"], "38100")
        let ids = try attributes("wp:docPr", in: xml).compactMap { $0["id"] }
        XCTAssertEqual(ids.count, Set(ids).count)
        XCTAssertEqual(try attributes("a:graphicFrameLocks", in: xml).map { $0["noChangeAspect"] }, ["1", "1"])
        XCTAssertEqual(try attributes("w:ind", in: xml).first?["w:start"], "480")
    }

    func testTextOnlyExportKeepsExistingPartsAndNoImageDeclarations() throws {
        let body = PinkhaAuthoringBlock(id: "original", text: try .init(text: "עִיּוּן English e\u{0301} 😀"),
                                        direction: .rightToLeft)
        let parts = try PinkhaDOCXExport.parts(for: snapshot([body]))
        XCTAssertEqual(parts.count, 10)
        XCTAssertFalse(parts.keys.contains { $0.hasPrefix("word/media/") })
        for data in parts.values {
            let xml = String(decoding: data, as: UTF8.self)
            XCTAssertFalse(xml.contains("drawingml"))
            XCTAssertFalse(xml.contains("relationships/image"))
            XCTAssertFalse(xml.contains("native-provider-returned"))
        }
        XCTAssertTrue(String(decoding: try XCTUnwrap(parts["word/document.xml"]), as: UTF8.self)
            .contains("עִיּוּן English e\u{0301} 😀"))
    }


    func testImageAndTextColorCapabilitiesComposeWithoutDiscardingEitherPayload() throws {
        let color = PinkhaAuthoringTextColor(red: 20, green: 30, blue: 40)
        let bytes = try imageData()
        let image = try PinkhaAuthoringImage(nativeObjectID: "native-file", fileName: "מקור.png", data: bytes)
        let value = snapshot([
            .init(id: "colored-text", text: try .init(text: "צבע מקורי"), direction: .rightToLeft, textColor: color),
            .init(id: "image", text: try .init(text: ""), image: image)
        ])
        XCTAssertThrowsError(try value.validated(supportsImages: true)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("text color"))
        }
        XCTAssertThrowsError(try value.validated(supportsTextColors: true))
        XCTAssertNoThrow(try value.validated(supportsImages: true, supportsTextColors: true))
        let parts = try PinkhaDOCXExport.parts(for: value)
        XCTAssertEqual(parts["word/media/image1.png"], bytes)
        let body = try XCTUnwrap(parts["word/document.xml"])
        XCTAssertTrue(try attributes("w:color", in: body).contains { $0["w:val"] == "141E28" })
        XCTAssertTrue(String(decoding: body, as: UTF8.self).contains("צבע מקורי"))
        let unsupported = snapshot([.init(id: "image-with-foreground", text: try .init(text: ""),
                                          image: image, textColor: color)])
        XCTAssertThrowsError(try unsupported.validated(requireExportable: false)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: unsupported))
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he-IL", blocks: blocks)
    }

    private func imageData(format: String = "public.png", width: Int = 8, height: Int = 4,
                           orientation: Int? = nil, red: CGFloat = 0.8) throws -> Data {
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height,
            bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(red: red, green: 0.3, blue: 0.6, alpha: 1)
        context.fill(CGRect(x: 0, y: 0, width: width, height: height))
        let image = try XCTUnwrap(context.makeImage())
        let bytes = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(bytes,
            format as CFString, 1, nil))
        let properties = orientation.map { [kCGImagePropertyOrientation as String: $0] } ?? [:]
        CGImageDestinationAddImage(destination, image, properties as CFDictionary)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        return bytes as Data
    }

    private func attributes(_ element: String, in data: Data, context: String = "") throws -> [[String: String]] {
        let collector = Elements(element: element)
        let parser = XMLParser(data: data)
        parser.delegate = collector
        guard parser.parse() else {
            throw NSError(domain: "PinkhaImageDOCXExportTests.XML", code: 1,
                userInfo: [NSLocalizedDescriptionKey: "\(context): \(String(describing: parser.parserError))"])
        }
        return collector.attributes
    }

    private final class Elements: NSObject, XMLParserDelegate {
        let element: String
        var attributes: [[String: String]] = []
        init(element: String) { self.element = element }
        func parser(_ parser: XMLParser, didStartElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?, attributes attributeDict: [String: String] = [:]) {
            if element == elementName { attributes.append(attributeDict) }
        }
    }
}
#endif
