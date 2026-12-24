#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(CoreText)
import Foundation
import CoreGraphics
import CoreText
import CryptoKit
import PDFKit
import XCTest
#if canImport(AppKit)
import AppKit
#elseif canImport(UIKit)
import UIKit
#endif
@testable import PinkhaKit

/// Read actual original CoreGraphics PDFs through PDFKit and a native raster.
final class PinkhaPDFTextColorExportTests: XCTestCase {
    private let red = PinkhaAuthoringTextColor(red: 224, green: 32, blue: 48)
    private let blue = PinkhaAuthoringTextColor(red: 24, green: 64, blue: 224)
    private let green = PinkhaAuthoringTextColor(red: 16, green: 144, blue: 48)
    private let gray = PinkhaAuthoringTextColor(red: 104, green: 104, blue: 104)
    private let black = PinkhaAuthoringTextColor(red: 0, green: 0, blue: 0)

    func testNativeColorOrderReopensOuterColorsAndKeepsSyntheticPrefixes() throws {
        let text = "GRAYONE REDONE BLUEONE GREENONE BLUETWO REDTWO GRAYTWO"
        let native = text as NSString
        let outer = NSUnionRange(native.range(of: "REDONE"), native.range(of: "REDTWO"))
        let inner = NSUnionRange(native.range(of: "BLUEONE"), native.range(of: "BLUETWO"))
        let link = try XCTUnwrap(URL(string: "https://example.org/original-color-source"))
        let source = snapshot([
            try .init(id: "overlap", text: .init(text: text), inlineStyles: [
                .init(range: outer, textColor: red),
                .init(range: inner, textColor: blue),
                .init(range: native.range(of: "GREENONE"), textColor: green),
                .init(range: outer, styles: .bold),
                .init(range: native.range(of: "GREENONE"), styles: .underline, link: link),
                .init(range: native.range(of: "REDTWO"), styles: .strikethrough)
            ], direction: .leftToRight, textColor: gray),
            try .init(id: "hebrew", text: .init(text: "מָקוֹר"), direction: .rightToLeft, textColor: blue),
            try .init(id: "checked", text: .init(text: "CHECKED"), style: .checkbox(true),
                      direction: .leftToRight, textColor: gray),
            try .init(id: "bullet", text: .init(text: "BULLETWORD"), style: .bullet,
                      direction: .leftToRight, textColor: red),
            try .init(id: "numbered", text: .init(text: "NUMBERWORD"), style: .numbered(12),
                      direction: .leftToRight, textColor: green)
        ])
        let witness = witness(source)
        for legacy in [false, true] {
            let name = "native-foreground-overlap-\(legacy ? "legacy" : "modern")"
            let (data, pdf) = try export(source, legacy: legacy, name: name)
            XCTAssertEqual(pdf.pageCount, 1)
            for (token, color) in [("GRAYONE", gray), ("REDONE", red), ("BLUEONE", blue),
                                  ("GREENONE", green), ("BLUETWO", blue), ("REDTWO", red),
                                  ("GRAYTWO", gray), ("מָקוֹר", blue), ("CHECKED", gray),
                                  ("BULLETWORD", red), ("NUMBERWORD", green)] {
                try assertColor(color, selection: unique(token, in: pdf), context: name + ": " + token)
            }
            for prefix in ["☑", "•", "12."] {
                try assertColor(black, selection: unique(prefix, in: pdf), context: name + ": prefix " + prefix)
            }
            let urls = (0..<pdf.pageCount).flatMap { pdf.page(at: $0)?.annotations ?? [] }
                .filter { $0.url == link }
            XCTAssertFalse(urls.isEmpty)
            for annotation in urls {
                let page = try XCTUnwrap(annotation.page)
                let selected = try XCTUnwrap(page.selection(for: annotation.bounds))
                XCTAssertEqual(selected.string?.trimmingCharacters(in: .whitespacesAndNewlines), "GREENONE")
                try assertColor(green, selection: selected, context: "Original linked foreground")
            }
            let raster = try raster(data)
            for color in [red, blue, green] {
                XCTAssertGreaterThan(nearPixelCount(color, in: raster), 10, "Real painted \(color.hexRGB)")
            }
            let tags = try taggedSnapshot(data)
            XCTAssertTrue((tags["actualText"] as? [String] ?? []).joined().contains(text))
            try record(data, name: name)
            XCTAssertEqual(self.witness(source), witness)
        }
        let restricted = snapshot(source.blocks, restrictions: ["background color"])
        XCTAssertThrowsError(try PinkhaPDFExport.data(for: restricted))
        let invalid = snapshot([try .init(id: "bad-range", text: .init(text: "😀"),
            inlineStyles: [.init(range: NSRange(location: 0, length: 1), textColor: red)])])
        XCTAssertThrowsError(try PinkhaPDFExport.data(for: invalid))
    }

    func testFinalFragmentStartColorsReferenceWhileNoteLabelsKeepDefaults() throws {
        let source = try referenceFixture(colored: true)
        let before = witness(source)
        let projection = try PinkhaFootnoteProjection(snapshot: source)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.first?.fragments.count, 2)
        for legacy in [false, true] {
            let name = "native-foreground-reference-\(legacy ? "legacy" : "modern")"
            let (data, pdf) = try export(source, legacy: legacy, name: name)
            XCTAssertEqual(pdf.pageCount, 1)
            try assertColor(red, selection: unique("FIRSTFRAGMENT", in: pdf), context: "Earlier fragment")
            try assertColor(green, selection: unique("CELLRIGHT", in: pdf), context: "Original right cell")
            try assertColor(blue, selection: unique("NOTEONE", in: pdf), context: "First note text")
            try assertColor(red, selection: unique("NOTETWO", in: pdf), context: "Second note text")
            let page = try XCTUnwrap(pdf.page(at: 0))
            let links = page.annotations.filter { $0.destination != nil && $0.url == nil }
            XCTAssertEqual(links.count, 4, "Two real forward and two return annotations")
            var forward: [String: PDFAnnotation] = [:]
            var reverse: [String: PDFAnnotation] = [:]
            for annotation in links {
                let selection = try XCTUnwrap(page.selection(for: annotation.bounds))
                let number = try XCTUnwrap(selection.string?.trimmingCharacters(in: .whitespacesAndNewlines))
                XCTAssertTrue(["1", "2"].contains(number), "Shaped marker rectangle selects only its ordinal")
                if annotation.bounds.midY > page.bounds(for: .mediaBox).midY {
                    XCTAssertNil(forward.updateValue(annotation, forKey: number))
                    try assertColor(number == "1" ? green : black, selection: selection,
                                    context: "Reference color from final fragment START")
                } else {
                    XCTAssertNil(reverse.updateValue(annotation, forKey: number))
                    try assertPaintedBlack(annotation.bounds, on: page, "Synthetic note label stays default")
                }
            }
            XCTAssertEqual(Set(forward.keys), ["1", "2"])
            XCTAssertEqual(Set(reverse.keys), ["1", "2"])
            for number in ["1", "2"] {
                let f = try XCTUnwrap(forward[number]), r = try XCTUnwrap(reverse[number])
                let fd = try XCTUnwrap(f.destination), rd = try XCTUnwrap(r.destination)
                XCTAssertTrue(fd.page === page && rd.page === page)
                XCTAssertTrue(r.bounds.insetBy(dx: -2, dy: -2).contains(fd.point))
                XCTAssertTrue(f.bounds.insetBy(dx: -2, dy: -2).contains(rd.point))
            }
            let tags = try taggedSnapshot(data)
            let roles = tags["roles"] as? [String] ?? []
            #if compiler(>=6.4)
            if #available(macOS 27.0, iOS 27.0, *), !legacy {
                XCTAssertEqual(roles.filter { $0 == "Table" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TR" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TH" }.count, 3)
            }
            #endif
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            XCTAssertTrue(logical.contains("TARGET1 TRAIL2 NEXT"))
            XCTAssertTrue(logical.contains("CELLRIGHT"))
            XCTAssertTrue(logical.contains("NOTEONE"))
            XCTAssertEqual(witness(source), before)
            try record(data, name: name)
        }
    }

    /// A new control, run on the retained Writer and candidate with identical
    /// coordinated model/DOCX inputs. The receipt compares every saved signature.
    func testColorlessControlPreservesOriginalPaintTextLinksAndTableStructure() throws {
        let source = try referenceFixture(colored: false)
        let before = witness(source)
        for legacy in [false, true] {
            let name = "native-foreground-colorless-\(legacy ? "legacy" : "modern")"
            let (data, pdf) = try export(source, legacy: legacy, name: name)
            XCTAssertEqual(pdf.pageCount, 1)
            for token in ["FIRSTFRAGMENT", "CELLRIGHT", "NOTEONE", "NOTETWO"] {
                try assertColor(black, selection: unique(token, in: pdf), context: name + ": " + token)
            }
            XCTAssertEqual(try XCTUnwrap(pdf.page(at: 0)).annotations.filter { $0.destination != nil }.count, 4)
            try record(data, name: name)
            XCTAssertEqual(witness(source), before)
        }
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock], restrictions: [String] = []) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "foreground-space", objectID: "foreground-document", title: "",
              localeIdentifier: "he_IL", blocks: blocks, exportRestrictions: restrictions)
    }

    /// PDFKit reports a shifted foreground when it reorders a line that mixes
    /// Hebrew and Latin, although the page paints the label black. Read the ink.
    private func assertPaintedBlack(_ bounds: CGRect, on page: PDFPage, _ message: String,
                                    file: StaticString = #filePath, line: UInt = #line) throws {
        let scale: CGFloat = 6, width = Int(ceil(bounds.width * scale)), height = Int(ceil(bounds.height * scale))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
            bytesPerRow: width * 4, space: XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB)),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: width, height: height))
        context.scaleBy(x: scale, y: scale)
        context.translateBy(x: -bounds.minX, y: -bounds.minY)
        page.draw(with: .mediaBox, to: context)
        let bytes = UnsafeRawBufferPointer(start: try XCTUnwrap(context.data), count: width * height * 4)
        var darkest = [255, 255, 255]
        for index in stride(from: 0, to: bytes.count, by: 4) {
            let pixel: [Int] = [Int(bytes[index]), Int(bytes[index + 1]), Int(bytes[index + 2])]
            let sum: Int = pixel[0] + pixel[1] + pixel[2]
            if sum < darkest[0] + darkest[1] + darkest[2] { darkest = pixel }
        }
        XCTAssertLessThan(max(darkest[0], darkest[1], darkest[2]), 40, "\(message): \(darkest)", file: file, line: line)
    }

    private func referenceFixture(colored: Bool) throws -> PinkhaDocumentExportSnapshot {
        let first = try PinkhaSemanticTextAnchor(spaceID: "foreground-space", objectID: "foreground-document",
            id: XCTUnwrap(UUID(uuidString: "10102030-4050-6070-8090-101020304051")))
        let second = try PinkhaSemanticTextAnchor(spaceID: "foreground-space", objectID: "foreground-document",
            id: XCTUnwrap(UUID(uuidString: "10102030-4050-6070-8090-101020304052")))
        let earlier = try PinkhaSemanticText(text: "FIRSTFRAGMENT",
            marks: [.init(anchor: first, range: NSRange(location: 0, length: 13))])
        let final = try PinkhaSemanticText(text: "TARGET TRAIL NEXT", marks: [
            .init(anchor: first, range: NSRange(location: 0, length: 6)),
            .init(anchor: second, range: NSRange(location: 7, length: 5))
        ])
        let table = PinkhaAuthoringTable(columnIDs: ["earlier-column", "physical-left", "physical-right"],
            rows: [.init(id: "header", isHeader: true, cellBlockIDs: ["earlier", "cell-left", "cell-right"])])
        return snapshot([
            try .init(id: "table", text: .init(text: ""), children: table.materializedCellBlockIDs,
                      direction: .rightToLeft, table: table),
            .init(id: "earlier", text: earlier, direction: .leftToRight, textColor: colored ? red : nil),
            .init(id: "cell-left", text: final, inlineStyles: [
                .init(range: NSRange(location: 0, length: 2), styles: .bold, textColor: colored ? green : nil),
                .init(range: NSRange(location: 2, length: 4), textColor: colored ? blue : nil),
                .init(range: NSRange(location: 6, length: 1), textColor: colored ? red : nil),
                .init(range: NSRange(location: 8, length: 4), textColor: colored ? blue : nil),
                .init(range: NSRange(location: 12, length: 5), textColor: colored ? red : nil)
            ], direction: .leftToRight),
            try .init(id: "cell-right", text: .init(text: "CELLRIGHT"), style: .checkbox(false),
                      direction: .leftToRight, textColor: colored ? green : nil),
            try .init(id: "note-one", text: .init(text: "NOTEONE הֶעָרָה"),
                      direction: .leftToRight, footnoteAnchor: first, textColor: colored ? blue : nil),
            try .init(id: "note-two", text: .init(text: "NOTETWO"),
                      direction: .leftToRight, footnoteAnchor: second, textColor: colored ? red : nil)
        ])
    }

    private func witness(_ source: PinkhaDocumentExportSnapshot) -> [String] {
        source.blocks.map { block in
            [block.id, block.text.text, String(describing: block.text.marks),
             String(describing: block.inlineStyles), String(describing: block.textColor),
             String(describing: block.table), block.children.joined(separator: "|")].joined(separator: "\u{1f}")
        }
    }

    private func export(_ source: PinkhaDocumentExportSnapshot, legacy: Bool, name: String) throws -> (Data, PDFDocument) {
        let data = try PinkhaPDFExport.data(for: source, legacyTags: legacy)
        try save(data, name: name + ".pdf")
        try PinkhaPDFExport.validateGeneratedStructure(data)
        return (data, try XCTUnwrap(PDFDocument(data: data)))
    }

    private func unique(_ token: String, in pdf: PDFDocument) throws -> PDFSelection {
        let matches = pdf.findString(token, withOptions: [])
        XCTAssertEqual(matches.count, 1, "Actual PDFKit selection for \(token)")
        return try XCTUnwrap(matches.first)
    }

    private func assertColor(_ expected: PinkhaAuthoringTextColor, selection: PDFSelection,
                             context: String, file: StaticString = #filePath, line: UInt = #line) throws {
        let text = try XCTUnwrap(selection.attributedString, context, file: file, line: line)
        XCTAssertGreaterThan(text.length, 0, context, file: file, line: line)
        for index in 0..<text.length {
            let value = text.attribute(.foregroundColor, at: index, effectiveRange: nil)
            #if canImport(AppKit)
            let native = try XCTUnwrap(value as? NSColor, context, file: file, line: line)
            let color = try XCTUnwrap(native.usingColorSpace(.sRGB), context, file: file, line: line)
            let channels = [color.redComponent, color.greenComponent, color.blueComponent, color.alphaComponent]
            #elseif canImport(UIKit)
            let native = try XCTUnwrap(value as? UIColor, context, file: file, line: line)
            let color = try XCTUnwrap(native.cgColor.converted(to: XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB)),
                intent: .defaultIntent, options: nil), context, file: file, line: line)
            let channels = try XCTUnwrap(color.components, context, file: file, line: line)
            #endif
            XCTAssertEqual(channels.count, 4, context, file: file, line: line)
            for (actual, channel) in zip(channels.prefix(3), [expected.red, expected.green, expected.blue]) {
                XCTAssertEqual(Double(actual) * 255, Double(channel), accuracy: 2, context, file: file, line: line)
            }
            XCTAssertEqual(Double(channels[3]), 1, accuracy: 0.001, context, file: file, line: line)
        }
    }

    private func raster(_ data: Data) throws -> Data {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let cg = try XCTUnwrap(CGPDFDocument(provider))
        var combined = Data()
        for pageIndex in 1...cg.numberOfPages {
            let page = try XCTUnwrap(cg.page(at: pageIndex))
            let box = page.getBoxRect(.mediaBox)
            let width = Int(ceil(box.width)), height = Int(ceil(box.height))
            var bitmap = Data(count: width * height * 4)
            try bitmap.withUnsafeMutableBytes { bytes in
                let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
                let context = try XCTUnwrap(CGContext(data: bytes.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: space,
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1))
                context.fill(CGRect(x: 0, y: 0, width: width, height: height))
                context.drawPDFPage(page)
            }
            combined.append(bitmap)
        }
        return combined
    }

    private func nearPixelCount(_ color: PinkhaAuthoringTextColor, in raster: Data) -> Int {
        raster.withUnsafeBytes { raw in
            let bytes = raw.bindMemory(to: UInt8.self)
            var count = 0
            for i in stride(from: 0, to: bytes.count, by: 4) {
                if abs(Int(bytes[i]) - Int(color.red)) <= 4 &&
                   abs(Int(bytes[i + 1]) - Int(color.green)) <= 4 &&
                   abs(Int(bytes[i + 2]) - Int(color.blue)) <= 4 &&
                   bytes[i + 3] == 255 { count += 1 }
            }
            return count
        }
    }

    private func taggedSnapshot(_ data: Data) throws -> [String: Any] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var nodes: [CGPDFDictionaryRef] = []
        var roles: [String] = [], text: [String] = [], parents: [Int] = []
        func children(_ object: CGPDFObjectRef?, depth: Int = 0) throws -> [CGPDFDictionaryRef] {
            guard let object else { return [] }
            guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
            switch CGPDFObjectGetType(object) {
            case .dictionary:
                var value: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &value), let value else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                var role: UnsafePointer<CChar>?, type: UnsafePointer<CChar>?
                if CGPDFDictionaryGetName(value, "S", &role) { return [value] }
                if CGPDFDictionaryGetName(value, "Type", &type), let type, String(cString: type) == "MCR" { return [] }
                throw PinkhaDocumentExportError.exportFailed
            case .array:
                var value: CGPDFArrayRef?
                guard CGPDFObjectGetValue(object, .array, &value), let value else { throw PinkhaDocumentExportError.exportFailed }
                var result: [CGPDFDictionaryRef] = []
                for index in 0..<CGPDFArrayGetCount(value) {
                    var item: CGPDFObjectRef?
                    guard CGPDFArrayGetObject(value, index, &item) else { throw PinkhaDocumentExportError.exportFailed }
                    result += try children(item, depth: depth + 1)
                }
                return result
            case .integer, .null: return []
            default: throw PinkhaDocumentExportError.exportFailed
            }
        }
        func walk(_ value: CGPDFDictionaryRef, parent: CGPDFDictionaryRef, depth: Int) throws {
            guard depth < 16, nodes.count < 1024, !nodes.contains(where: { $0 == value }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var name: UnsafePointer<CChar>?, actual: CGPDFStringRef?, p: CGPDFDictionaryRef?, k: CGPDFObjectRef?
            guard CGPDFDictionaryGetName(value, "S", &name), let name else { throw PinkhaDocumentExportError.exportFailed }
            XCTAssertTrue(CGPDFDictionaryGetDictionary(value, "P", &p))
            XCTAssertEqual(p, parent)
            parents.append(nodes.firstIndex(where: { $0 == parent }) ?? -1)
            nodes.append(value); roles.append(String(cString: name))
            if CGPDFDictionaryGetString(value, "ActualText", &actual), let actual {
                text.append(try XCTUnwrap(CGPDFStringCopyTextString(actual) as String?))
            }
            _ = CGPDFDictionaryGetObject(value, "K", &k)
            for child in try children(k) { try walk(child, parent: value, depth: depth + 1) }
        }
        var k: CGPDFObjectRef?
        _ = CGPDFDictionaryGetObject(root, "K", &k)
        for child in try children(k) { try walk(child, parent: root, depth: 0) }
        return ["roles": roles, "parentIndices": parents, "actualText": text]
    }

    private func record(_ data: Data, name: String) throws {
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        var links: [[String: Any]] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            for annotation in page.annotations {
                let destination = annotation.destination
                links.append(["page": index,
                    "bounds": [annotation.bounds.minX, annotation.bounds.minY, annotation.bounds.width, annotation.bounds.height].map(Double.init),
                    "url": annotation.url?.absoluteString ?? "",
                    "destinationPage": destination?.page.map { pdf.index(for: $0) } ?? -1,
                    "destinationPoint": [destination?.point.x ?? 0, destination?.point.y ?? 0].map(Double.init),
                    "text": page.selection(for: annotation.bounds)?.string ?? ""])
            }
        }
        let signature: [String: Any] = ["pageCount": pdf.pageCount, "text": pdf.string ?? "",
            "rasterSHA256": SHA256.hash(data: try raster(data)).map { String(format: "%02x", $0) }.joined(),
            "structure": try taggedSnapshot(data), "annotations": links]
        try save(try JSONSerialization.data(withJSONObject: signature, options: [.prettyPrinted, .sortedKeys]),
                 name: name + "-signature.json")
    }

    private func save(_ data: Data, name: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let url = URL(fileURLWithPath: root, isDirectory: true).appendingPathComponent(name)
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try data.write(to: url, options: .atomic)
    }
}
#endif
