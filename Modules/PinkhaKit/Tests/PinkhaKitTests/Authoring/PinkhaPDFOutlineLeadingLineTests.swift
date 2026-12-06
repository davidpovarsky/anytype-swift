#if canImport(PDFKit) && canImport(CoreGraphics)
import Foundation
import CoreGraphics
import CryptoKit
import PDFKit
import XCTest
@testable import PinkhaKit

final class PinkhaPDFOutlineLeadingLineTests: XCTestCase {
    func testHeadingTargetsFirstOriginalGlyphLineAfterPreservedEmptyLines() throws {
        let directory = URL(fileURLWithPath: try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"]))
        let cases: [(name: String, prefix: String, generated: Bool)] = [
            ("control", "", false),
            ("leading-heading", "\n \t\n", false),
            ("leading-title", "\n \t\n", true),
            ("continued-heading", String(repeating: "\n", count: 80), false)
        ]
        var results: [[String: Any]] = []
        for item in cases {
            let heading = item.prefix + "Original heading שָׁלוֹם"
            let blocks: [PinkhaAuthoringBlock]
            if item.generated {
                blocks = [
                    try .init(id: "blank-heading", text: .init(text: " \t\n"), style: .heading(2)),
                    try .init(id: "body", text: .init(text: "OriginalFollowingBody"), direction: .leftToRight)
                ]
            } else {
                blocks = [
                    try .init(id: "heading", text: .init(text: heading), style: .heading(1), direction: .leftToRight),
                    try .init(id: "body", text: .init(text: "OriginalFollowingBody"), direction: .leftToRight)
                ]
            }
            let snapshot = PinkhaDocumentExportSnapshot(spaceID: "leading-outline", objectID: "document",
                title: item.generated ? heading : "", localeIdentifier: "he_IL", blocks: blocks)
            let expectedText = (item.generated ? heading + "\n" : "") + blocks.map { $0.text.text + "\n" }.joined()
            let sourceIDs = snapshot.blocks.map(\.id)
            let sourceUTF8 = snapshot.blocks.map { Data($0.text.text.utf8) }
            for legacy in [false, true] {
                do {
                    let generated = try PinkhaPDFExport.generatedData(for: snapshot, legacyTags: legacy)
                    let witness = try XCTUnwrap(generated.outlines)
                    XCTAssertEqual(witness.sources.count, 1)
                    XCTAssertEqual(witness.lines.count, 1)
                    XCTAssertEqual(witness.sources[0].sourceID, item.generated ? nil : "heading")
                    XCTAssertTrue(witness.sources[0].title.utf8.elementsEqual(heading.utf8))
                    let line = try XCTUnwrap(witness.lines.first)
                    XCTAssertTrue(line.actual.contains("Original heading"))
                    if item.name == "continued-heading" {
                        XCTAssertGreaterThan(line.page, 1, "Blank source lines retain their real pagination.")
                    } else if !item.prefix.isEmpty {
                        XCTAssertGreaterThan(line.ordinal, 0, "Blank original Spans precede the first drawn glyph line.")
                    }
                    let completed = try PinkhaPDFLegacyStructure.complete(generated.data, outlines: witness,
                        tables: generated.tables, modernFigureCount: generated.modernFigureCount)
                    try PinkhaPDFExport.validateGeneratedStructure(completed)
                    XCTAssertTrue(completed.starts(with: generated.data))
                    XCTAssertEqual(try fidelity(generated.data), try fidelity(completed))
                    let actual = try completeActualText(completed)
                    XCTAssertTrue(actual.utf8.elementsEqual(expectedText.utf8),
                        "All leading blank lines and original code units survive in the actual Span structure.")
                    let pdf = try XCTUnwrap(PDFDocument(data: completed))
                    XCTAssertGreaterThan(pdf.pageCount, 0); XCTAssertLessThan(pdf.pageCount, 12)
                    let root = try XCTUnwrap(pdf.outlineRoot)
                    XCTAssertEqual(root.numberOfChildren, 1)
                    let entry = try XCTUnwrap(root.child(at: 0))
                    XCTAssertTrue((entry.label ?? "").utf8.elementsEqual(heading.utf8))
                    XCTAssertEqual(entry.numberOfChildren, 0)
                    let destination = try XCTUnwrap(entry.destination), page = try XCTUnwrap(destination.page)
                    XCTAssertEqual(pdf.index(for: page) + 1, line.page)
                    XCTAssertEqual(destination.point.x, line.point.x, accuracy: 0.0001)
                    XCTAssertEqual(destination.point.y, line.point.y, accuracy: 0.0001)
                    let selected = page.selectionForLine(at: CGPoint(x: destination.point.x + 1,
                                                                    y: destination.point.y - 3))?.string ?? ""
                    XCTAssertTrue(selected.contains("Original heading"), selected)
                    XCTAssertEqual(pdf.findString("OriginalFollowingBody", withOptions: []).count, 1)
                    XCTAssertEqual(snapshot.blocks.map(\.id), sourceIDs)
                    XCTAssertEqual(snapshot.blocks.map { Data($0.text.text.utf8) }, sourceUTF8)
                    let name = "\(item.name)-\(legacy)"
                    try generated.data.write(to: directory.appendingPathComponent(name + "-raw.pdf"))
                    try completed.write(to: directory.appendingPathComponent(name + "-completed.pdf"))
                    let signature = SHA256.hash(data: try fidelity(completed)).map { String(format: "%02x", $0) }.joined()
                    results.append(["case": item.name, "legacy": legacy, "result": "rendered", "pages": pdf.pageCount,
                        "page": line.page, "ordinal": line.ordinal, "point": [line.point.x, line.point.y].map(Double.init),
                        "sourceUTF8": Data(expectedText.utf8).base64EncodedString(),
                        "nativeActualTextUTF8": Data(actual.utf8).base64EncodedString(),
                        "fidelitySHA": signature, "selected": selected])
                } catch {
                    results.append(["case": item.name, "legacy": legacy, "error": String(describing: error)])
                    XCTFail("Original leading-line case \(item.name), legacy \(legacy): \(error)")
                }
            }
        }
        try JSONSerialization.data(withJSONObject: results, options: [.prettyPrinted, .sortedKeys])
            .write(to: directory.appendingPathComponent("leading-line-results.json"))
        XCTAssertEqual(results.count, 8)
    }

    private func completeActualText(_ data: Data) throws -> String {
        let document = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: data as CFData))))
        let catalog = try XCTUnwrap(document.catalog)
        var root: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        func text(_ node: CGPDFDictionaryRef, depth: Int) throws -> String {
            guard depth < 32 else { throw PinkhaDocumentExportError.exportFailed }
            var role: UnsafePointer<CChar>?
            if CGPDFDictionaryGetName(node, "S", &role), let role, String(cString: role) == "Span" {
                var value: CGPDFStringRef?
                XCTAssertTrue(CGPDFDictionaryGetString(node, "ActualText", &value))
                return try XCTUnwrap(CGPDFStringCopyTextString(XCTUnwrap(value))) as String
            }
            var single: CGPDFDictionaryRef?, array: CGPDFArrayRef?
            if CGPDFDictionaryGetDictionary(node, "K", &single), let single {
                return try text(single, depth: depth + 1)
            }
            if CGPDFDictionaryGetArray(node, "K", &array), let array {
                var result = ""
                for index in 0..<CGPDFArrayGetCount(array) {
                    var child: CGPDFDictionaryRef?
                    XCTAssertTrue(CGPDFArrayGetDictionary(array, index, &child))
                    result += try text(XCTUnwrap(child), depth: depth + 1)
                }
                return result
            }
            return ""
        }
        return try text(XCTUnwrap(root), depth: 0)
    }

    private func fidelity(_ data: Data) throws -> Data {
        let cg = try XCTUnwrap(CGPDFDocument(XCTUnwrap(CGDataProvider(data: data as CFData))))
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        var pixels: [String] = [], annotations: [[String: Any]] = [], characters: [[String: Any]] = []
        for index in 0..<pdf.pageCount {
            let native = try XCTUnwrap(cg.page(at: index + 1)), page = try XCTUnwrap(pdf.page(at: index))
            let box = native.getBoxRect(.mediaBox), width = Int(ceil(box.width)), height = Int(ceil(box.height))
            var bitmap = Data(count: width * height * 4)
            try bitmap.withUnsafeMutableBytes { bytes in
                let context = try XCTUnwrap(CGContext(data: bytes.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1)); context.fill(box); context.drawPDFPage(native)
            }
            pixels.append(SHA256.hash(data: bitmap).map { String(format: "%02x", $0) }.joined())
            for character in 0..<page.numberOfCharacters {
                let box = page.characterBounds(at: character)
                characters.append(["page": index, "index": character, "bounds": String(describing: box)])
            }
            for annotation in page.annotations {
                let destination = annotation.destination
                annotations.append(["page": index, "bounds": [annotation.bounds.minX, annotation.bounds.minY,
                    annotation.bounds.width, annotation.bounds.height].map(Double.init),
                    "url": annotation.url?.absoluteString ?? "",
                    "targetPage": destination?.page.map { pdf.index(for: $0) } ?? -1,
                    "targetPoint": [destination?.point.x ?? 0, destination?.point.y ?? 0].map(Double.init),
                    "selected": page.selection(for: annotation.bounds)?.string ?? ""])
            }
        }
        return try JSONSerialization.data(withJSONObject: ["pixels": pixels, "characters": characters,
            "annotations": annotations, "textUTF8": Data((pdf.string ?? "").utf8).base64EncodedString(),
            "pages": pdf.pageCount], options: [.sortedKeys])
    }

}
#endif
