#if canImport(PDFKit) && canImport(ImageIO) && canImport(CoreGraphics)
import Foundation
import CoreGraphics
import ImageIO
import PDFKit
import XCTest
@testable import PinkhaKit

/// Reads actual exported PDF objects, pixels, selection and annotations. These
/// cases do not replace the original mixed-copy or foreground-color gates.
final class PinkhaPDFImageExportTests: XCTestCase {
    func testOriginalPNGAndJPEGKeepPixelsAlignmentAndFigureIdentity() throws {
        for format in ["public.png", "public.jpeg"] {
            let captured = try image(width: 160, height: 80, type: format, name: "מקור image." + (format == "public.png" ? "png" : "jpg"))
            let block = try PinkhaAuthoringBlock(id: "image", text: .init(text: ""),
                direction: .rightToLeft, alignment: .right, indentationLevel: 1,
                indentationPoints: 24, image: captured)
            let value = snapshot([
                try text("before", "BEFOREIMAGE מקור", direction: .leftToRight),
                block,
                try text("after", "AFTERIMAGE המשך", direction: .leftToRight)
            ])
            let originalBytes = captured.data
            for legacy in [false, true] {
                let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
                try save(data, "\(format)-\(legacy)-aligned")
                let pdf = try XCTUnwrap(PDFDocument(data: data))
                XCTAssertEqual(pdf.pageCount, 1)
                let before = try selection("BEFOREIMAGE", pdf), after = try selection("AFTERIMAGE", pdf)
                XCTAssertTrue(before.page === after.page)
                let painted = try coloredBounds(try raster(data, page: 1))
                XCTAssertEqual(painted.width, 160, accuracy: 2)
                XCTAssertEqual(painted.height, 80, accuracy: 2)
                XCTAssertEqual(painted.maxX, 517.28, accuracy: 2,
                               "Original RTL indentation is on the right, independent of source pixel dimensions.")
                XCTAssertLessThan(painted.maxY, before.bounds.minY)
                XCTAssertGreaterThan(painted.minY, after.bounds.maxY)
                let tree = try structure(data)
                XCTAssertEqual(tree.figures, [captured.fileName])
                XCTAssertTrue(tree.text.contains("BEFOREIMAGE"))
                XCTAssertTrue(tree.text.contains("AFTERIMAGE"))
                XCTAssertFalse(tree.text.contains(captured.fileName), "Figure metadata is not invented selectable text.")
                XCTAssertEqual(try nativeImageSizes(data), [[160, 80]])
                XCTAssertEqual(captured.data, originalBytes)
                XCTAssertEqual(value.blocks[1].image, captured)
                // Red is the source's lower half; blue its upper half. The PDF
                // must draw upright encoded pixels, not mirror them vertically.
                let pixels = try raster(data, page: 1)
                XCTAssertGreaterThan(pixels.color(x: Int(painted.midX), y: Int(painted.minY + 20))[0], 180)
                XCTAssertGreaterThan(pixels.color(x: Int(painted.midX), y: Int(painted.maxY - 20))[2], 180)
            }
        }
    }

    func testTallImagesPaginateAtomicallyWithoutClippingOrLosingText() throws {
        let captured = try image(width: 200, height: 1600, type: "public.png", name: "tall-source.png")
        let value = snapshot([
            try text("before", "BEFORETALL", direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "first-image", text: .init(text: ""),
                direction: .leftToRight, alignment: .center, image: captured),
            try text("between", "BETWEENTALL", direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "second-image", text: .init(text: ""),
                direction: .rightToLeft, image: captured),
            try text("after", "AFTERTALL", direction: .leftToRight)
        ])
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try save(data, "\(legacy)-tall")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThan(pdf.pageCount, 2)
            XCTAssertLessThanOrEqual(pdf.pageCount, 6)
            let before = try selection("BEFORETALL", pdf), middle = try selection("BETWEENTALL", pdf)
            let after = try selection("AFTERTALL", pdf)
            XCTAssertLessThan(pdf.index(for: before.page), pdf.index(for: middle.page))
            XCTAssertLessThan(pdf.index(for: middle.page), pdf.index(for: after.page))
            var imagePages: [(Int, CGRect)] = []
            for page in 1...pdf.pageCount {
                if let bounds = try optionalColoredBounds(raster(data, page: page)) {
                    imagePages.append((page - 1, bounds))
                    XCTAssertGreaterThanOrEqual(bounds.minY, 60)
                    XCTAssertLessThanOrEqual(bounds.maxY, 782)
                    XCTAssertGreaterThanOrEqual(bounds.minX, 53)
                    XCTAssertLessThanOrEqual(bounds.maxX, 542)
                    XCTAssertEqual(bounds.height / bounds.width, 8, accuracy: 0.15)
                    XCTAssertGreaterThan(bounds.height, 700, "An image moves instead of shrinking into a page remainder.")
                }
            }
            XCTAssertEqual(imagePages.count, 2)
            XCTAssertLessThan(imagePages[0].0, imagePages[1].0)
            XCTAssertEqual(try structure(data).figures, [captured.fileName, captured.fileName],
                           "Distinct native blocks can reference the same original file.")
        }
    }

    func testImagesKeepNeighboringTableAndOriginalFootnoteLinks() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "image-space", objectID: "image-document",
            id: XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000093")))
        let source = try PinkhaSemanticText(text: "SOURCEIMAGE").capturing(anchor,
            range: NSRange(location: 0, length: "SOURCEIMAGE".utf16.count)).after
        let captured = try image(width: 100, height: 50, type: "public.png", name: "note-image.png")
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"],
            rows: [.init(id: "table-row", isHeader: false, cellBlockIDs: ["table-row-left", "table-row-right"])])
        let value = snapshot([
            PinkhaAuthoringBlock(id: "source", text: source, direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "body-image", text: .init(text: ""), direction: .leftToRight, image: captured),
            try PinkhaAuthoringBlock(id: "table", text: .init(text: ""), children: table.materializedCellBlockIDs, table: table),
            try text("table-row-left", "TABLELEFT", direction: .leftToRight),
            try text("table-row-right", "TABLERIGHT", direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "note", text: .init(text: ""), children: ["note-text"],
                direction: .leftToRight, footnoteAnchor: anchor, image: captured),
            try text("note-text", "NOTETEXT הערה", direction: .leftToRight)
        ])
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try save(data, "\(legacy)-table-note")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            for word in ["SOURCEIMAGE", "TABLELEFT", "TABLERIGHT", "NOTETEXT"] { _ = try selection(word, pdf) }
            let tree = try structure(data)
            XCTAssertEqual(tree.figures, [captured.fileName, captured.fileName])
            let sourceIndex = try XCTUnwrap(tree.order.firstIndex(of: "SOURCEIMAGE1\n"))
            let firstImage = try XCTUnwrap(tree.order.firstIndex(of: "Figure:" + captured.fileName))
            XCTAssertLessThan(sourceIndex, firstImage)
            var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
            for pageIndex in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: pageIndex))
                for annotation in page.annotations {
                    if let destination = annotation.destination { links.append((page, annotation, destination)) }
                }
            }
            XCTAssertEqual(links.count, 2, "The original reference and note-number return link remain reciprocal.")
            for (page, annotation, destination) in links {
                XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                let reciprocal = links.filter {
                    $0.0 === destination.page && $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
                }
                XCTAssertEqual(reciprocal.count, 1)
                XCTAssertTrue(reciprocal.first?.2.page === page)
            }
            XCTAssertTrue(tree.text.contains("NOTETEXT"))
        }
    }

    func testLegacyFigureRequiresItsRealAlternativeTextAndKeepsRawDrawing() throws {
        let captured = try image(width: 80, height: 40, type: "public.png", name: "original.png")
        let decoder = try XCTUnwrap(CGImageSourceCreateWithData(captured.data as CFData, nil))
        let cgImage = try XCTUnwrap(CGImageSourceCreateImageAtIndex(decoder, 0, nil))
        let output = NSMutableData()
        let consumer = try XCTUnwrap(CGDataConsumer(data: output as CFMutableData))
        var box = CGRect(x: 0, y: 0, width: 200, height: 200)
        let context = try XCTUnwrap(CGContext(consumer: consumer, mediaBox: &box, nil))
        context.beginPDFPage(nil)
        CGPDFContextBeginTag(context, .figure, [CGPDFTagProperty.alternativeText.rawValue: "original.png"] as CFDictionary)
        context.draw(cgImage, in: CGRect(x: 20, y: 40, width: 80, height: 40))
        CGPDFContextEndTag(context)
        context.endPDFPage(); context.closePDF()
        let raw = output as Data
        let completed = try PinkhaPDFLegacyStructure.complete(raw)
        XCTAssertEqual(try structure(completed).figures, ["original.png"])
        XCTAssertEqual(try raster(raw, page: 1).data, try raster(completed, page: 1).data)
        if completed != raw {
            XCTAssertTrue(completed.starts(with: raw), "Legacy completion preserves the complete original pixel/content bytes.")
            var missingAlt = raw
            let key = try XCTUnwrap(missingAlt.range(of: Data("/Alt (".utf8)))
            missingAlt.replaceSubrange(key, with: Data("/Bad (".utf8))
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(missingAlt))
        } else {
            XCTFail("This forced original legacy figure fixture must exercise its incomplete-tree path.")
        }

        #if compiler(>=6.4) && (os(iOS) || os(macOS))
        if #available(iOS 27.0, macOS 27.0, *) {
            let modernOutput = NSMutableData()
            let modernConsumer = try XCTUnwrap(CGDataConsumer(data: modernOutput as CFMutableData))
            let modern = try XCTUnwrap(CGContext(consumer: modernConsumer, mediaBox: &box, nil))
            let document = CGPDFStructureElement(tagType: .document)
            XCTAssertEqual(modern.addStructureTreeRootChild(document), 0)
            modern.beginPDFPage(nil)
            let figure = CGPDFStructureElement(tagType: .figure, attributes: .init(alternativeText: "original.png"))
            let item = try XCTUnwrap(modern.beginMarkedContentSequence(.figure))
            modern.draw(cgImage, in: CGRect(x: 20, y: 40, width: 80, height: 40))
            modern.endMarkedContentSequence()
            XCTAssertEqual(figure.addMarkedContentItem(item), 0)
            XCTAssertEqual(document.addChild(figure), 0)
            modern.endPDFPage(); modern.closePDF()
            let original = modernOutput as Data
            try save(original, "native-modern-figure-before")
            let canonical = try PinkhaPDFLegacyStructure.canonicalizeFigureAlternatives(original, expectedFigureCount: 1)
            try save(canonical, "native-modern-figure-after")
            XCTAssertEqual(try structure(canonical).figures, ["original.png"])
            XCTAssertEqual(try raster(original, page: 1).data, try raster(canonical, page: 1).data)
            XCTAssertTrue(canonical.starts(with: original))
            var invalid = original
            // Match the complete metadata key; /Alternate in an ICC color
            // profile is unrelated and must never be the negative fixture.
            let alternativeKey = try XCTUnwrap(invalid.range(of: Data("/AltText (".utf8)) ??
                                               invalid.range(of: Data("/Alt (".utf8)))
            invalid.replaceSubrange(alternativeKey, with: Data(repeating: 32, count: alternativeKey.count - 1) + Data([40]))
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.canonicalizeFigureAlternatives(invalid, expectedFigureCount: 1))
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.canonicalizeFigureAlternatives(original, expectedFigureCount: 2))
            // A zero-offset slot is admissible only when nobody references it.
            // Keep a real trailer /Info reference while poisoning that slot.
            let referencedHole = try zeroReferencedInfoOffset(original)
            try PinkhaPDFExport.validateGeneratedStructure(referencedHole)
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.canonicalizeFigureAlternatives(referencedHole, expectedFigureCount: 1))
        }
        #endif
    }


    private func zeroReferencedInfoOffset(_ original: Data) throws -> Data {
        let info = try XCTUnwrap(original.range(of: Data("/Info ".utf8), options: .backwards))
        let digits = original[info.upperBound...].prefix { $0 >= 48 && $0 <= 57 }
        let number = try XCTUnwrap(Int(String(decoding: digits, as: UTF8.self)))
        let header = try XCTUnwrap(original.range(of: Data("xref\n0 ".utf8), options: .backwards))
        let headerEnd = try XCTUnwrap(original[header.upperBound...].firstIndex(of: 10))
        let start = headerEnd + 1 + number * 20
        XCTAssertLessThan(start + 20, original.count)
        XCTAssertEqual(original[(start + 10)..<(start + 20)], Data(" 00000 n \n".utf8))
        XCTAssertNotEqual(original[start..<(start + 10)], Data("0000000000".utf8))
        var malformed = original
        malformed.replaceSubrange(start..<(start + 10), with: Data("0000000000".utf8))
        return malformed
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "image-space", objectID: "image-document", title: "", localeIdentifier: "he_IL", blocks: blocks)
    }

    private func text(_ id: String, _ value: String, direction: PinkhaAuthoringDirection) throws -> PinkhaAuthoringBlock {
        try .init(id: id, text: .init(text: value), direction: direction)
    }

    private func image(width: Int, height: Int, type: String, name: String) throws -> PinkhaAuthoringImage {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
            bytesPerRow: width * 4, space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(red: 1, green: 0, blue: 0, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: width, height: height / 2))
        context.setFillColor(CGColor(red: 0, green: 0, blue: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: height / 2, width: width, height: height - height / 2))
        let image = try XCTUnwrap(context.makeImage())
        let data = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(data as CFMutableData, type as CFString, 1, nil))
        CGImageDestinationAddImage(destination, image, nil)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        return try .init(nativeObjectID: "native-image-object", fileName: name, data: data as Data)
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
                    if (r > 180 && g < 70 && b < 70) || (b > 180 && r < 70 && g < 70) {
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

    private func save(_ data: Data, _ name: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let directory = URL(fileURLWithPath: root)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        try data.write(to: directory.appendingPathComponent("image-" + name + ".pdf"))
    }
}
#endif
