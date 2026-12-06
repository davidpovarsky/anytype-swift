#if os(macOS) && canImport(PDFKit) && canImport(ImageIO)
import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import CoreGraphics
import ImageIO
import PDFKit
import CryptoKit
import XCTest
@testable import PinkhaKit

/// Genuine complete native exports. The corner table is independent of the
/// writer's affine matrices. Existing text-color and mixed-copy gates are separate.
final class PinkhaImageOrientationExportTests: XCTestCase {
    func testEveryNativeOrientationRetainsProviderBytesAndDisplayDimensions() throws {
        var observations: [[String: Any]] = []
        for type in ["public.png", "public.jpeg"] {
            for value in 1...8 {
                let data = try fixture(type: type, orientation: value)
                let original = data
                do {
                    let image = try capture(data, type: type, orientation: value)
                    XCTAssertEqual(image.orientation.rawValue, value)
                    XCTAssertEqual(image.pixelWidth, 96)
                    XCTAssertEqual(image.pixelHeight, 48)
                    XCTAssertEqual(image.displayPixelWidth, value >= 5 ? 48 : 96)
                    XCTAssertEqual(image.displayPixelHeight, value >= 5 ? 96 : 48)
                    XCTAssertEqual(image.data, original)
                    XCTAssertEqual(image.nativeObjectID, "native-image-object")
                    XCTAssertTrue(image.fileName.utf8.elementsEqual(name(type, value).utf8))
                    observations.append(["type": type, "orientation": value, "accepted": true,
                        "sourceSHA": digest(data), "pixelWidth": image.pixelWidth,
                        "pixelHeight": image.pixelHeight, "displayWidth": image.displayPixelWidth,
                        "displayHeight": image.displayPixelHeight])
                } catch {
                    observations.append(["type": type, "orientation": value, "accepted": false,
                                         "sourceSHA": digest(data), "error": String(describing: error)])
                    XCTFail("Valid original \(type) orientation \(value) was refused: \(error)")
                }
                XCTAssertEqual(data, original)
            }
        }
        try saveJSON(observations, "orientation-core.json")
    }

    func testOriginalPDFPaintsEveryRotationAndMirrorWithItsEncodedRaster() throws {
        var observations: [[String: Any]] = []
        for type in ["public.png", "public.jpeg"] {
            for value in 1...8 {
                let data = try fixture(type: type, orientation: value, declaredSRGB: true)
                let image: PinkhaAuthoringImage
                do { image = try capture(data, type: type, orientation: value) }
                catch { XCTFail("Valid orientation \(value) is unavailable to original PDF: \(error)"); continue }
                let snapshot = snapshot([
                    try text("before", "ORIENTSTART", direction: .leftToRight),
                    try PinkhaAuthoringBlock(id: "image", text: .init(text: ""),
                        direction: .rightToLeft, alignment: .right, indentationLevel: 1,
                        indentationPoints: 24, image: image),
                    try text("after", "ORIENTEND", direction: .leftToRight)])
                for legacy in [false, true] {
                    let pdfData = try PinkhaPDFExport.data(for: snapshot, legacyTags: legacy)
                    try save(pdfData, "\(type)-\(value)-\(legacy).pdf")
                    let pdf = try XCTUnwrap(PDFDocument(data: pdfData))
                    XCTAssertEqual(pdf.pageCount, 1)
                    let before = try selection("ORIENTSTART", pdf)
                    let after = try selection("ORIENTEND", pdf)
                    let pixels = try raster(pdfData, page: 1)
                    let bounds = try coloredBounds(pixels)
                    XCTAssertEqual(bounds.width, CGFloat(image.displayPixelWidth), accuracy: 2)
                    XCTAssertEqual(bounds.height, CGFloat(image.displayPixelHeight), accuracy: 2)
                    XCTAssertEqual(bounds.maxX, 517.28, accuracy: 2)
                    XCTAssertLessThan(bounds.maxY, before.bounds.minY)
                    XCTAssertGreaterThan(bounds.minY, after.bounds.maxY)
                    let samples = [
                        (bounds.minX + bounds.width * 0.25, bounds.minY + bounds.height * 0.25),
                        (bounds.minX + bounds.width * 0.75, bounds.minY + bounds.height * 0.25),
                        (bounds.minX + bounds.width * 0.25, bounds.minY + bounds.height * 0.75),
                        (bounds.minX + bounds.width * 0.75, bounds.minY + bounds.height * 0.75)]
                    let actual = samples.map { Array(pixels.color(x: Int($0.0), y: Int($0.1)).prefix(3)) }
                    let expected = cornerOrder[value - 1].map { colors[$0] }
                    for (observed, wanted) in zip(actual, expected) {
                        for (got, target) in zip(observed, wanted) {
                            // JPEG is lossy. The fixed allowance does not affect
                            // any original exact foreground-color acceptance.
                            XCTAssertLessThanOrEqual(abs(Int(got) - Int(target)),
                                type == "public.jpeg" ? 12 : 3,
                                "Original \(type)/\(value)/legacy=\(legacy) corner orientation")
                        }
                    }
                    let tree = try structure(pdfData)
                    XCTAssertEqual(tree.figures, [image.fileName])
                    XCTAssertFalse(tree.text.contains(image.fileName))
                    XCTAssertTrue(tree.text.contains("ORIENTSTART"))
                    XCTAssertTrue(tree.text.contains("ORIENTEND"))
                    XCTAssertEqual(try nativeImageSizes(pdfData), [[96, 48]],
                        "An affine drawing must retain the original encoded raster dimensions.")
                    XCTAssertEqual(image.data, data)
                    observations.append(["type": type, "orientation": value, "legacy": legacy,
                        "bounds": rect(bounds), "corners": actual, "sourceSHA": digest(data),
                        "rasterSHA": digest(pixels.data), "figure": image.fileName])
                }
            }
        }
        try saveJSON(observations, "orientation-pdf.json")
    }

    func testOriginalDOCXKeepsNativeMediaAndOrientedDrawingGeometry() throws {
        var observations: [[String: Any]] = []
        for type in ["public.png", "public.jpeg"] {
            for value in 1...8 {
                let data = try fixture(type: type, orientation: value)
                let image: PinkhaAuthoringImage
                do { image = try capture(data, type: type, orientation: value) }
                catch { XCTFail("Valid orientation \(value) is unavailable to original DOCX: \(error)"); continue }
                let valueSnapshot = snapshot([
                    try text("before", "DOCXSTART", direction: .leftToRight),
                    try PinkhaAuthoringBlock(id: "image", text: .init(text: ""),
                        direction: .rightToLeft, alignment: .right, image: image),
                    try text("after", "DOCXEND", direction: .leftToRight)])
                let parts = try PinkhaDOCXExport.parts(for: valueSnapshot)
                let media = "word/media/image1." + (type == "public.png" ? "png" : "jpg")
                XCTAssertEqual(parts.count, value == 1 ? 11 : 12)
                XCTAssertEqual(parts[media], data)
                for (path, bytes) in parts where path.hasSuffix(".xml") || path.hasSuffix(".rels") {
                    _ = try XMLDocument(data: bytes, options: [])
                }
                let doc = try XMLDocument(data: XCTUnwrap(parts["word/document.xml"]), options: [])
                let drawing = try element(doc, "inline")
                let extent = try child(drawing, "extent")
                let expectedWidth = value >= 5 ? 457200 : 914400
                let expectedHeight = value >= 5 ? 914400 : 457200
                XCTAssertEqual(attribute(extent, "cx"), String(expectedWidth))
                XCTAssertEqual(attribute(extent, "cy"), String(expectedHeight))
                let xfrm = try element(doc, "xfrm")
                XCTAssertEqual(attributeMap(xfrm), [:])
                let raw = try child(xfrm, "ext")
                XCTAssertEqual(attribute(raw, "cx"), String(expectedWidth))
                XCTAssertEqual(attribute(raw, "cy"), String(expectedHeight))
                let offset = try child(xfrm, "off")
                XCTAssertEqual(attribute(offset, "x"), "0")
                XCTAssertEqual(attribute(offset, "y"), "0")
                let docPr = try element(doc, "docPr")
                XCTAssertTrue(try XCTUnwrap(attribute(docPr, "descr")).utf8.elementsEqual(image.fileName.utf8))
                XCTAssertEqual(try doc.nodes(forXPath: "//*[local-name()='srcRect']").count, 0)
                let provenance = try XMLDocument(data: XCTUnwrap(parts["customXml/item1.xml"]), options: [])
                let metadata = try element(provenance, "image")
                XCTAssertEqual(attribute(metadata, "nativeObjectID"), image.nativeObjectID)
                XCTAssertEqual(attribute(metadata, "pixelWidth"), "96")
                XCTAssertEqual(attribute(metadata, "pixelHeight"), "48")
                XCTAssertEqual(attribute(metadata, "dataProvenance"), "native-provider-returned")
                if value == 1 {
                    XCTAssertNil(attribute(metadata, "orientation"))
                    XCTAssertNil(attribute(metadata, "displayPixelWidth"))
                } else {
                    XCTAssertEqual(attribute(metadata, "orientation"), String(value))
                    XCTAssertEqual(attribute(metadata, "displayPixelWidth"), String(image.displayPixelWidth))
                    XCTAssertEqual(attribute(metadata, "displayPixelHeight"), String(image.displayPixelHeight))
                    XCTAssertEqual(attribute(metadata, "displayMediaPart"), "word/media/image1-display.png")
                    XCTAssertEqual(attribute(metadata, "displayOrientation"), "1")
                    XCTAssertNotNil(parts["word/media/image1-display.png"])
                    XCTAssertEqual(try element(doc, "blip").attribute(forName: "r:embed")?.stringValue, "image1Display")
                    XCTAssertEqual(try element(doc, "imgLayer").attribute(forName: "r:embed")?.stringValue, "image1")
                    XCTAssertEqual(try doc.nodes(forXPath: "//*[local-name()='imgEffect']").count, 0)
                }
                for (path, bytes) in parts {
                    try save(bytes, "docx-\(type)-\(value)/" + path)
                }
                observations.append(["type": type, "orientation": value,
                    "mediaSHA": digest(try XCTUnwrap(parts[media])),
                    "transform": attributeMap(xfrm), "offset": attributeMap(offset),
                    "inlineExtent": attributeMap(extent), "rawExtent": attributeMap(raw),
                    "visualConsumerAcceptance": false])
            }
        }
        try saveJSON(observations, "orientation-docx-parts.json")
    }

    func testUprightAndTextOnlyControlsKeepCompleteOriginalOutput() throws {
        var controls: [String: Any] = [:]
        for type in ["none", "public.png", "public.jpeg"] {
            var blocks = [try text("before", "CONTROLSTART מקור", direction: .leftToRight)]
            if type != "none" {
                let image = try capture(fixture(type: type, orientation: 1), type: type, orientation: 1)
                blocks.append(try PinkhaAuthoringBlock(id: "image", text: .init(text: ""),
                    direction: .rightToLeft, alignment: .right, image: image))
            }
            blocks.append(try text("after", "CONTROLEND", direction: .leftToRight))
            let value = snapshot(blocks)
            let parts = try PinkhaDOCXExport.parts(for: value)
            controls["docx-" + type] = parts.mapValues(digest)
            if type == "none" {
                XCTAssertEqual(parts.count, 10)
                XCTAssertFalse(parts.keys.contains { $0.contains("/media/") })
                XCTAssertFalse(String(decoding: try XCTUnwrap(parts["word/document.xml"]), as: UTF8.self).contains("w:drawing"))
            }
            for legacy in [false, true] {
                let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
                let document = try XCTUnwrap(PDFDocument(data: data))
                let tree = try structure(data)
                var pages: [[String: Any]] = []
                for index in 0..<document.pageCount {
                    let page = try XCTUnwrap(document.page(at: index))
                    let chars = (0..<page.numberOfCharacters).map { rect(page.characterBounds(at: $0)) }
                    pages.append(["text": page.string ?? "", "characters": chars,
                        "rasterSHA": digest(try raster(data, page: index + 1).data),
                        "annotationCount": page.annotations.count])
                }
                controls["pdf-\(type)-\(legacy)"] = [
                    "pages": pages, "figures": tree.figures, "structureText": tree.text,
                    "structureOrder": tree.order, "encodedImageSizes": try nativeImageSizes(data)]
                try save(data, "controls/\(type)-\(legacy).pdf")
            }
        }
        let actual = try JSONSerialization.data(withJSONObject: controls, options: [.sortedKeys])
        try save(actual, "orientation-controls.json")
        let phase = ProcessInfo.processInfo.environment["PINKHA_ORIENTATION_PHASE"]
        XCTAssertTrue(phase == "baseline" || phase == "candidate")
        if phase == "candidate" {
            let path = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_ORIENTATION_BASELINE_CONTROLS"])
            let original = try Data(contentsOf: URL(fileURLWithPath: path))
            XCTAssertEqual(actual, original,
                "All original upright/no-image package bytes, pixels, text, character bounds and structure must remain exact.")
        }
    }

    func testQuarterTurnImagesKeepNativeTableFootnotesAndWholePagination() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "image-space", objectID: "image-document",
            id: XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000095")))
        let source = try PinkhaSemanticText(text: "SOURCEORIENT").capturing(anchor,
            range: NSRange(location: 0, length: "SOURCEORIENT".utf16.count)).after
        let body = try capture(fixture(type: "public.png", orientation: 6, width: 1200, height: 200),
                               type: "public.png", orientation: 6)
        let note = try capture(fixture(type: "public.jpeg", orientation: 5),
                               type: "public.jpeg", orientation: 5)
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"],
            rows: [.init(id: "row", isHeader: true, cellBlockIDs: ["row-left", "row-right"])])
        let value = snapshot([
            PinkhaAuthoringBlock(id: "source", text: source, direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "body-image", text: .init(text: ""),
                direction: .rightToLeft, alignment: .center, image: body),
            try PinkhaAuthoringBlock(id: "table", text: .init(text: ""),
                children: table.materializedCellBlockIDs, table: table),
            try text("row-left", "ORIENTLEFT", direction: .leftToRight),
            try text("row-right", "ORIENTRIGHT", direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "note", text: .init(text: ""), children: ["note-text"],
                direction: .leftToRight, footnoteAnchor: anchor, image: note),
            try text("note-text", "ORIENTNOTE הערה", direction: .leftToRight),
            try text("end", "ORIENTFINAL", direction: .leftToRight)])
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try save(data, "orientation-table-note-\(legacy).pdf")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThan(pdf.pageCount, 1)
            XCTAssertLessThan(pdf.pageCount, 8)
            for word in ["SOURCEORIENT", "ORIENTLEFT", "ORIENTRIGHT", "ORIENTNOTE", "ORIENTFINAL"] {
                _ = try selection(word, pdf)
            }
            let tree = try structure(data)
            XCTAssertEqual(tree.figures.sorted(), [body.fileName, note.fileName].sorted())
            var imagePages = 0
            var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
            for index in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: index))
                if let bounds = try optionalColoredBounds(raster(data, page: index + 1)) {
                    XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: 1, dy: 1).contains(bounds))
                    imagePages += 1
                }
                for annotation in page.annotations {
                    if let destination = annotation.destination { links.append((page, annotation, destination)) }
                }
            }
            XCTAssertEqual(imagePages, 2, "Whole body and footnote images stay on their own original pages.")
            XCTAssertEqual(links.count, 2)
            for (page, annotation, destination) in links {
                XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                let reciprocal = links.filter {
                    $0.0 === destination.page &&
                    $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
                }
                XCTAssertEqual(reciprocal.count, 1)
                XCTAssertTrue(reciprocal.first?.2.page === page)
            }
        }
        let parts = try PinkhaDOCXExport.parts(for: value)
        XCTAssertEqual(parts["word/media/image1.png"], body.data)
        XCTAssertEqual(parts["word/media/image2.jpg"], note.data)
        XCTAssertTrue(String(decoding: try XCTUnwrap(parts["word/document.xml"]), as: UTF8.self).contains("<w:tbl>"))
        let notes = try XMLDocument(data: XCTUnwrap(parts["word/footnotes.xml"]), options: [])
        XCTAssertEqual(try notes.nodes(forXPath: "//*[local-name()='drawing']").count, 1)
        XCTAssertTrue(try element(notes, "xfrm").attributes?.isEmpty ?? true)
        XCTAssertEqual(try element(notes, "blip").attribute(forName: "r:embed")?.stringValue, "image2Display")
        XCTAssertEqual(try element(notes, "imgLayer").attribute(forName: "r:embed")?.stringValue, "image2")
        XCTAssertNotNil(parts["word/media/image1-display.png"])
        XCTAssertNotNil(parts["word/media/image2-display.png"])
        XCTAssertEqual(parts.keys.filter { $0.hasPrefix("word/media/") }.count, 4)
    }

    // Original source coordinates: lower-left red, lower-right green,
    // upper-left blue, upper-right yellow. Ordered output corners use that same
    // lower-left/lower-right/upper-left/upper-right convention.
    private let colors: [[UInt8]] = [[224, 32, 48], [16, 144, 48], [24, 64, 224], [224, 176, 24]]
    private let cornerOrder = [
        [0, 1, 2, 3], [1, 0, 3, 2], [3, 2, 1, 0], [2, 3, 0, 1],
        [3, 1, 2, 0], [1, 3, 0, 2], [0, 2, 1, 3], [2, 0, 3, 1]]
    private let transforms: [[String: String]] = [
        [:], ["flipH": "1"], ["rot": "10800000"], ["flipV": "1"],
        ["rot": "16200000", "flipH": "1"], ["rot": "5400000"],
        ["rot": "5400000", "flipH": "1"], ["rot": "16200000"]]

    private func name(_ type: String, _ orientation: Int) -> String {
        "מָקוֹר e\u{0301}-\(orientation)." + (type == "public.png" ? "png" : "jpg")
    }

    private func capture(_ data: Data, type: String, orientation: Int) throws -> PinkhaAuthoringImage {
        try .init(nativeObjectID: "native-image-object", fileName: name(type, orientation), data: data)
    }

    private func fixture(type: String, orientation: Int, width: Int = 96, height: Int = 48,
                         declaredSRGB: Bool = false) throws -> Data {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
            bytesPerRow: width * 4, space: space,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
        for (index, color) in colors.enumerated() {
            // CGColor(red:...) is Generic RGB. Keep the original control
            // fixture byte-exact, while the exact-RGB corner gate declares
            // the same sRGB space as its bitmap and measured output.
            let paint = declaredSRGB
                ? CGColor(srgbRed: CGFloat(color[0]) / 255, green: CGFloat(color[1]) / 255,
                          blue: CGFloat(color[2]) / 255, alpha: 1)
                : CGColor(red: CGFloat(color[0]) / 255, green: CGFloat(color[1]) / 255,
                          blue: CGFloat(color[2]) / 255, alpha: 1)
            context.setFillColor(paint)
            let x = index % 2 == 0 ? 0 : width / 2
            let y = index < 2 ? 0 : height / 2
            context.fill(CGRect(x: x, y: y, width: width / 2, height: height / 2))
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
        let native = try XCTUnwrap(CGImageSourceCreateWithData(data as CFData, nil))
        let properties = try XCTUnwrap(CGImageSourceCopyPropertiesAtIndex(native, 0, nil) as? [String: Any])
        XCTAssertEqual((properties[kCGImagePropertyOrientation as String] as? NSNumber)?.intValue, orientation,
                       "The fixture must be an actual natively encoded orientation, not a simulated payload.")
        XCTAssertEqual(CGImageSourceGetCount(native), 1)
        let inputDirectory = declaredSRGB ? "inputs/declared-srgb/" : "inputs/"
        try save(data, inputDirectory + "\(type)-\(orientation)-\(width)x\(height)." + (type == "public.png" ? "png" : "jpg"))
        return data
    }

    private func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
    private func rect(_ value: CGRect) -> [Double] {
        [Double(value.origin.x), Double(value.origin.y), Double(value.width), Double(value.height)]
    }
    private func element(_ doc: XMLDocument, _ local: String) throws -> XMLElement {
        let nodes = try doc.nodes(forXPath: "//*[local-name()='\(local)']")
        XCTAssertEqual(nodes.count, 1, local)
        return try XCTUnwrap(nodes.first as? XMLElement)
    }
    private func child(_ element: XMLElement, _ local: String) throws -> XMLElement {
        let nodes = try element.nodes(forXPath: "./*[local-name()='\(local)']")
        XCTAssertEqual(nodes.count, 1, local)
        return try XCTUnwrap(nodes.first as? XMLElement)
    }
    private func attribute(_ element: XMLElement, _ name: String) -> String? {
        element.attribute(forName: name)?.stringValue
    }
    private func attributeMap(_ element: XMLElement) -> [String: String] {
        Dictionary(uniqueKeysWithValues: (element.attributes ?? []).map { ($0.name ?? "", $0.stringValue ?? "") })
    }
    private func saveJSON(_ value: Any, _ name: String) throws {
        try save(JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]), name)
    }
    private func save(_ data: Data, _ name: String) throws {
        let root = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"])
        let path = URL(fileURLWithPath: root).appendingPathComponent(name)
        try FileManager.default.createDirectory(at: path.deletingLastPathComponent(), withIntermediateDirectories: true)
        try data.write(to: path)
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "image-space", objectID: "image-document", title: "", localeIdentifier: "he_IL", blocks: blocks)
    }

    private func text(_ id: String, _ value: String, direction: PinkhaAuthoringDirection) throws -> PinkhaAuthoringBlock {
        try .init(id: id, text: .init(text: value), direction: direction)
    }

    private struct Pixels {
        let data: Data
        let width: Int
        let height: Int
        func color(x: Int, y: Int) -> [UInt8] {
            // Bitmap storage starts at the top; expose PDF's bottom-left coordinates.
            let offset = ((height - 1 - y) * width + x) * 4
            return Array(data[offset..<(offset + 4)])
        }
    }

    private func raster(_ data: Data, page number: Int) throws -> Pixels {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider)), page = try XCTUnwrap(document.page(at: number))
        let bounds = page.getBoxRect(.mediaBox)
        let width = Int(ceil(bounds.width)), height = Int(ceil(bounds.height))
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
            bytesPerRow: width * 4, space: space,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
        context.setFillColor(CGColor(gray: 1, alpha: 1)); context.fill(bounds)
        context.drawPDFPage(page)
        let memory = try XCTUnwrap(context.data)
        return Pixels(data: Data(bytes: memory, count: width * height * 4), width: width, height: height)
    }

    private func optionalColoredBounds(_ pixels: Pixels) throws -> CGRect? {
        var x0 = pixels.width, x1 = -1, y0 = pixels.height, y1 = -1
        pixels.data.withUnsafeBytes { (data: UnsafeRawBufferPointer) in
            for y in 0..<pixels.height {
                for x in 0..<pixels.width {
                    let i = (y * pixels.width + x) * 4
                    let r = data[i], g = data[i + 1], b = data[i + 2]
                    if max(r, g, b) > 120 && Int(max(r, g, b)) - Int(min(r, g, b)) > 80 {
                        x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y)
                    }
                }
            }
        }
        guard x1 >= x0 else { return nil }
        return CGRect(x: x0, y: pixels.height - 1 - y1, width: x1 - x0 + 1, height: y1 - y0 + 1)
    }

    private func coloredBounds(_ pixels: Pixels) throws -> CGRect { try XCTUnwrap(optionalColoredBounds(pixels)) }

    private func selection(_ word: String, _ pdf: PDFDocument) throws -> (page: PDFPage, bounds: CGRect) {
        let matches = pdf.findString(word, withOptions: [])
        XCTAssertEqual(matches.count, 1, "Original text \(word) remains selectable once.")
        let selected = try XCTUnwrap(matches.first), page = try XCTUnwrap(selected.pages.first)
        return (page, selected.bounds(for: page))
    }

    private struct Structure { var figures: [String] = []; var text = ""; var order: [String] = [] }

    private func structure(_ data: Data) throws -> Structure {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData)), document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var root: CGPDFDictionaryRef?, children: CGPDFObjectRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        let structure = try XCTUnwrap(root)
        XCTAssertTrue(CGPDFDictionaryGetObject(structure, "K", &children))
        var result = Structure()
        try visit(try XCTUnwrap(children), into: &result, depth: 0)
        return result
    }

    private func visit(_ object: CGPDFObjectRef, into result: inout Structure, depth: Int) throws {
        guard depth < 32 else { throw PinkhaDocumentExportError.exportFailed }
        switch CGPDFObjectGetType(object) {
        case .dictionary:
            var value: CGPDFDictionaryRef?
            XCTAssertTrue(CGPDFObjectGetValue(object, .dictionary, &value))
            let dictionary = try XCTUnwrap(value)
            var type: UnsafePointer<CChar>?
            if CGPDFDictionaryGetName(dictionary, "S", &type), let type, String(cString: type) == "Figure" {
                var alt: CGPDFStringRef?, actual: CGPDFObjectRef?, page: CGPDFDictionaryRef?, mcid = CGPDFInteger(-1)
                XCTAssertTrue(CGPDFDictionaryGetString(dictionary, "Alt", &alt))
                let label = try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(alt))) as String
                XCTAssertFalse(CGPDFDictionaryGetObject(dictionary, "ActualText", &actual))
                XCTAssertTrue(CGPDFDictionaryGetDictionary(dictionary, "Pg", &page))
                XCTAssertTrue(CGPDFDictionaryGetInteger(dictionary, "K", &mcid))
                XCTAssertGreaterThanOrEqual(mcid, 0)
                result.figures.append(label); result.order.append("Figure:" + label)
                return
            }
            var actual: CGPDFStringRef?
            if CGPDFDictionaryGetString(dictionary, "ActualText", &actual) {
                let value = try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(actual))) as String
                result.text += value; result.order.append(value)
                return
            }
            var child: CGPDFObjectRef?
            XCTAssertTrue(CGPDFDictionaryGetObject(dictionary, "K", &child))
            try visit(try XCTUnwrap(child), into: &result, depth: depth + 1)
        case .array:
            var value: CGPDFArrayRef?
            XCTAssertTrue(CGPDFObjectGetValue(object, .array, &value))
            let array = try XCTUnwrap(value)
            for index in 0..<CGPDFArrayGetCount(array) {
                var child: CGPDFObjectRef?
                XCTAssertTrue(CGPDFArrayGetObject(array, index, &child))
                try visit(try XCTUnwrap(child), into: &result, depth: depth + 1)
            }
        default: throw PinkhaDocumentExportError.exportFailed
        }
    }

    private final class ImageSizes { var dimensions: [[Int]] = [] }

    private func nativeImageSizes(_ data: Data) throws -> [[Int]] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData)), document = try XCTUnwrap(CGPDFDocument(provider))
        let sizes = ImageSizes()
        for pageIndex in 1...document.numberOfPages {
            let page = try XCTUnwrap(document.page(at: pageIndex)?.dictionary)
            var resources: CGPDFDictionaryRef?, objects: CGPDFDictionaryRef?
            XCTAssertTrue(CGPDFDictionaryGetDictionary(page, "Resources", &resources))
            if CGPDFDictionaryGetDictionary(try XCTUnwrap(resources), "XObject", &objects), let objects {
                CGPDFDictionaryApplyFunction(objects, { _, object, info in
                    guard let info else { return }
                    var stream: CGPDFStreamRef?
                    guard CGPDFObjectGetValue(object, .stream, &stream), let stream,
                          let dictionary = CGPDFStreamGetDictionary(stream) else { return }
                    var type: UnsafePointer<CChar>?, width = CGPDFInteger(0), height = CGPDFInteger(0)
                    guard CGPDFDictionaryGetName(dictionary, "Subtype", &type), let type, String(cString: type) == "Image",
                          CGPDFDictionaryGetInteger(dictionary, "Width", &width),
                          CGPDFDictionaryGetInteger(dictionary, "Height", &height) else { return }
                    Unmanaged<ImageSizes>.fromOpaque(info).takeUnretainedValue().dimensions.append([Int(width), Int(height)])
                }, Unmanaged.passUnretained(sizes).toOpaque())
            }
        }
        return sizes.dimensions.sorted { $0[0] < $1[0] }
    }


}
#endif
