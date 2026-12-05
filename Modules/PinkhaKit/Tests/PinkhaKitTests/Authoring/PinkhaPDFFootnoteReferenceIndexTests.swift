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

/// Product-output control for indexing native footnote references by block.
/// The same frozen test runs on the old scan and indexed writer; the receipt
/// compares complete text, pixels, structure and reciprocal-link signatures.
final class PinkhaPDFFootnoteReferenceIndexTests: XCTestCase {
    func testAdjacentReferencesAndFinalTableFragmentPreserveNativeOrder() throws {
        let anchors = try (1...4).map { value in
            try PinkhaSemanticTextAnchor(spaceID: "reference-index-space",
                objectID: "reference-index-document",
                id: XCTUnwrap(UUID(uuidString: String(format: "33102030-4050-6070-8090-%012d", value))))
        }
        let words = "😀 ALPHA BETA GAMMA"
        let native = words as NSString
        // The original native contract rejects overlapping semantic markers.
        // Preserve that rejection; the positive export uses legal adjacent spans.
        XCTAssertThrowsError(try PinkhaSemanticText(text: words, marks: [
            .init(anchor: anchors[0], range: NSUnionRange(native.range(of: "ALPHA"), native.range(of: "BETA"))),
            .init(anchor: anchors[1], range: native.range(of: "BETA"))
        ])) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .overlappingMarkers)
        }
        let body = try PinkhaSemanticText(text: words, marks: [
            .init(anchor: anchors[0], range: native.range(of: "ALPHA")),
            .init(anchor: anchors[1], range: native.range(of: "BETA")),
            .init(anchor: anchors[2], range: native.range(of: "GAMMA"))
        ])
        let table = PinkhaAuthoringTable(columnIDs: ["first-column", "last-column"],
            rows: [.init(id: "row", isHeader: true, cellBlockIDs: ["first-cell", "last-cell"])])
        let first = try PinkhaSemanticText(text: "FIRSTFRAGMENT", marks: [
            .init(anchor: anchors[3], range: NSRange(location: 0, length: 13))
        ])
        let last = try PinkhaSemanticText(text: "TARGET REST", marks: [
            .init(anchor: anchors[3], range: NSRange(location: 0, length: 6))
        ])
        var blocks: [PinkhaAuthoringBlock] = [
            .init(id: "body", text: body, style: .numbered(12), direction: .leftToRight),
            try .init(id: "table", text: .init(text: ""), children: table.materializedCellBlockIDs,
                      direction: .rightToLeft, table: table),
            .init(id: "first-cell", text: first, direction: .leftToRight),
            .init(id: "last-cell", text: last, direction: .leftToRight),
            try .init(id: "hebrew", text: .init(text: "עִיּוּן מָקוֹר"), direction: .rightToLeft),
            try .init(id: "unicode", text: .init(text: "e\u{0301} UNICODE"), direction: .leftToRight)
        ]
        for (index, anchor) in anchors.enumerated() {
            blocks.append(try .init(id: "note-\(index + 1)", text: .init(text: "NOTEWORD\(index + 1)"),
                direction: .leftToRight, footnoteAnchor: anchor))
        }
        let source = PinkhaDocumentExportSnapshot(spaceID: "reference-index-space",
            objectID: "reference-index-document", title: "", localeIdentifier: "he_IL", blocks: blocks)
        let original = witness(source)
        let projection = try PinkhaFootnoteProjection(snapshot: source)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.map(\.number), [1, 2, 3, 4])
        XCTAssertEqual(projection.entries.map(\.referenceBlockID), ["body", "body", "body", "last-cell"])
        XCTAssertLessThan(projection.entries[0].referenceUTF16Offset, projection.entries[1].referenceUTF16Offset)
        XCTAssertEqual(projection.entries[3].fragments.count, 2)
        for legacy in [false, true] {
            let name = "pdf-reference-index-\(legacy ? "legacy" : "modern")"
            let data = try PinkhaPDFExport.data(for: source, legacyTags: legacy)
            try save(data, name: name + ".pdf")
            try PinkhaPDFExport.validateGeneratedStructure(data)
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertEqual(pdf.pageCount, 1)
            let tags = try taggedSnapshot(data)
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            XCTAssertTrue(logical.contains("😀 ALPHA1 BETA2 GAMMA3"),
                          "Adjacent references retain original source order after the list prefix")
            XCTAssertTrue(logical.contains("TARGET4 REST"),
                          "A multi-block anchor inserts only at the end of its final table fragment")
            XCTAssertTrue(logical.contains("עִיּוּן מָקוֹר"))
            XCTAssertTrue(logical.contains("e\u{0301} UNICODE"))
            for number in 1...4 {
                XCTAssertEqual(pdf.findString("NOTEWORD\(number)", withOptions: []).count, 1)
                XCTAssertTrue(logical.contains("NOTEWORD\(number)"))
            }
            let page = try XCTUnwrap(pdf.page(at: 0))
            let links = page.annotations.filter { $0.destination != nil && $0.url == nil }
            XCTAssertEqual(links.count, 8, "Every original reference has one forward and one return link")
            for link in links {
                let destination = try XCTUnwrap(link.destination)
                XCTAssertTrue(destination.page === page)
                XCTAssertTrue(links.contains { other in
                    other !== link && other.bounds.insetBy(dx: -2, dy: -2).contains(destination.point)
                }, "Every native destination is within a reciprocal marker rectangle")
            }
            try record(data, name: name)
            XCTAssertEqual(witness(source), original)
        }
    }

    private func witness(_ source: PinkhaDocumentExportSnapshot) -> [String] {
        source.blocks.map { block in
            [block.id, block.text.text, String(describing: block.text.marks),
             String(describing: block.inlineStyles), String(describing: block.style),
             String(describing: block.direction), String(describing: block.table),
             String(describing: block.footnoteAnchor), block.children.joined(separator: "|")]
                .joined(separator: "\u{1f}")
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
            guard depth < 16, nodes.count < 4096, !nodes.contains(where: { $0 == value }) else {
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
