#if canImport(CoreText) && canImport(CoreGraphics) && canImport(PDFKit)
import Foundation
import CoreText
import CoreGraphics
import PDFKit
import XCTest
@testable import PinkhaKit

final class PinkhaPDFLegacyActualTextTests: XCTestCase {
    func testNativeCombiningClusterKeepsItsExactDrawingAndReplacementText() throws {
        let source = "BEFORE e\u{301} AFTER"
        let output = NSMutableData()
        let consumer = try XCTUnwrap(CGDataConsumer(data: output as CFMutableData))
        var box = CGRect(x: 0, y: 0, width: 300, height: 180)
        let context = try XCTUnwrap(CGContext(consumer: consumer, mediaBox: &box, nil))
        context.beginPDFPage(nil)
        let text = NSAttributedString(string: source, attributes: [
            NSAttributedString.Key(kCTFontAttributeName as String): CTFontCreateWithName("Helvetica" as CFString, 18, nil),
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): CGColor(gray: 0, alpha: 1)
        ])
        CGPDFContextBeginTag(context, .span, [CGPDFTagProperty.actualText.rawValue: source] as CFDictionary)
        context.textPosition = CGPoint(x: 20, y: 100)
        CTLineDraw(CTLineCreateWithAttributedString(text), context)
        CGPDFContextEndTag(context)
        context.endPDFPage(); context.closePDF()
        let original = output as Data
        let replacements = try nestedReplacements(original)
        XCTAssertEqual(replacements, ["e\u{301}"], "The native fixture must reproduce CoreText's real local replacement Span.")
        XCTAssertThrowsError(try PinkhaPDFExport.validateGeneratedStructure(original))
        let completed = try PinkhaPDFLegacyStructure.complete(original)
        XCTAssertTrue(completed.starts(with: original))
        try PinkhaPDFExport.validateGeneratedStructure(completed)
        XCTAssertEqual(try nestedReplacements(completed), replacements)
        XCTAssertEqual(try pixels(original), try pixels(completed))
        XCTAssertEqual(try XCTUnwrap(PDFDocument(data: original)?.string),
                       try XCTUnwrap(PDFDocument(data: completed)?.string))
        let native = try document(completed), catalog = try XCTUnwrap(native.catalog)
        var root: CGPDFDictionaryRef?, logical: CGPDFDictionaryRef?, children: CGPDFArrayRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        XCTAssertTrue(CGPDFDictionaryGetDictionary(try XCTUnwrap(root), "K", &logical))
        XCTAssertTrue(CGPDFDictionaryGetArray(try XCTUnwrap(logical), "K", &children))
        let values = try XCTUnwrap(children)
        XCTAssertEqual(CGPDFArrayGetCount(values), 1, "A local replacement is not a second owned structure element.")
        var element: CGPDFDictionaryRef?, actual: CGPDFStringRef?
        XCTAssertTrue(CGPDFArrayGetDictionary(values, 0, &element))
        XCTAssertTrue(CGPDFDictionaryGetString(try XCTUnwrap(element), "ActualText", &actual))
        let exact = try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(actual))) as String
        XCTAssertEqual(Data(exact.utf8), Data(source.utf8))
        try save(original, "native-combining-before")
        try save(completed, "native-combining-after")
    }

    func testLocalReplacementCannotAddIdentityOrHideAnUnknownNestedSequence() throws {
        let valid = "/P << /MCID 1 >> BDC BT /F1 12 Tf 20 100 Td (A) Tj /Span << /ActualText (B) >> BDC (B) Tj EMC ET EMC"
        let original = fixture(content: valid)
        let completed = try PinkhaPDFLegacyStructure.complete(original)
        XCTAssertTrue(completed.starts(with: original))
        XCTAssertEqual(try pixels(original), try pixels(completed))
        let invalid: [(String, String)] = [
            ("nested real MCID", valid.replacingOccurrences(of: "/ActualText (B)", with: "/ActualText (B) /MCID 2")),
            ("nested duplicate MCID", valid.replacingOccurrences(of: "/ActualText (B)", with: "/ActualText (B) /MCID 1")),
            ("nested identifier only", valid.replacingOccurrences(of: "/ActualText (B)", with: "/MCID 1")),
            ("unknown property", valid.replacingOccurrences(of: "/ActualText (B)", with: "/ActualText (B) /Unknown true")),
            ("wrong replacement type", valid.replacingOccurrences(of: "/ActualText (B)", with: "/ActualText null")),
            ("wrong nested tag", valid.replacingOccurrences(of: "/Span <<", with: "/Figure <<")),
            ("bare nested mark", valid.replacingOccurrences(of: "/Span << /ActualText (B) >> BDC", with: "/Span BMC")),
            ("extra close", valid + " EMC"),
            ("missing close", String(valid.dropLast(3))),
            ("deeper nested replacement", valid.replacingOccurrences(of: "(B) Tj", with: "/Span << /ActualText (C) >> BDC (B) Tj EMC")),
            ("replacement outside owner", "/Span << /ActualText (B) >> BDC (B) Tj EMC"),
            ("duplicate outer identity", valid + " /P << /MCID 1 >> BDC EMC")
        ]
        for (reason, stream) in invalid {
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(fixture(content: stream)), reason)
        }
        // Figure alternatives never grant a local text replacement authority.
        let underFigure = valid.replacingOccurrences(of: "/P << /MCID", with: "/Figure << /MCID")
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(fixture(content: underFigure, figure: true)))
    }

    /// A small parser fixture in the exact fresh legacy dialect. It exercises
    /// hostile operators independently of CoreText's safe native emitter; the
    /// first test above remains the actual native-rendering regression.
    private func fixture(content: String, figure: Bool = false) -> Data {
        let text = Data(content.utf8)
        var stream = Data("<< /Length \(text.count) >>\nstream\n".utf8)
        stream.append(text); stream.append(contentsOf: "\nendstream".utf8)
        let objects: [Int: Data] = [
            1: Data("<< /Type /Catalog /Pages 2 0 R /StructTreeRoot 6 0 R >>".utf8),
            2: Data("<< /Type /Pages /Kids [3 0 R] /Count 1 >>".utf8),
            3: Data("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 180] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>".utf8),
            4: stream,
            5: Data("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>".utf8),
            6: Data("<< /Type /StructTreeRoot /K 7 0 R /ParentTree 9 0 R /IDTree 10 0 R >>".utf8),
            7: Data("<< /Type /StructElem /S /Document /P 6 0 R /K [8 0 R] >>".utf8),
            8: Data(("<< /Type /StructElem /S /\(figure ? "Figure" : "Span") /P 7 0 R /Pg 3 0 R /K 1 /\(figure ? "Alt" : "ActualText") (AB) >>").utf8)
        ]
        var result = Data("%PDF-1.7\n".utf8), offsets = Array(repeating: 0, count: 11)
        for number in 1...8 {
            offsets[number] = result.count
            result.append(contentsOf: "\(number) 0 obj\n".utf8)
            result.append(objects[number]!)
            result.append(contentsOf: "\nendobj\n".utf8)
        }
        let xref = result.count
        result.append(contentsOf: "xref\n0 11\n0000000000 65535 f \n".utf8)
        for number in 1...10 {
            result.append(contentsOf: String(format: "%010lld 00000 n \n", Int64(offsets[number])).utf8)
        }
        result.append(contentsOf: "trailer\n<< /Size 11 /Root 1 0 R >>\nstartxref\n\(xref)\n%%EOF\n".utf8)
        return result
    }

    private final class ReplacementWitness {
        var depth = 0
        var values: [String] = []
    }

    private func nestedReplacements(_ data: Data) throws -> [String] {
        let page = try XCTUnwrap(document(data).page(at: 1))
        let table = try XCTUnwrap(CGPDFOperatorTableCreate())
        defer { CGPDFOperatorTableRelease(table) }
        let content = CGPDFContentStreamCreateWithPage(page)
        defer { CGPDFContentStreamRelease(content) }
        let witness = ReplacementWitness()
        CGPDFOperatorTableSetCallback(table, "BDC") { scanner, info in
            guard let info else { return }
            let witness = Unmanaged<ReplacementWitness>.fromOpaque(info).takeUnretainedValue()
            var dictionary: CGPDFDictionaryRef?, tag: UnsafePointer<CChar>?
            guard CGPDFScannerPopDictionary(scanner, &dictionary), let dictionary,
                  CGPDFScannerPopName(scanner, &tag), let tag else { return }
            if witness.depth == 1 && String(cString: tag) == "Span" {
                var actual: CGPDFStringRef?
                if CGPDFDictionaryGetString(dictionary, "ActualText", &actual),
                   let actual, let value = CGPDFStringCopyTextString(actual) {
                    witness.values.append(value as String)
                }
            }
            witness.depth += 1
        }
        CGPDFOperatorTableSetCallback(table, "EMC") { _, info in
            guard let info else { return }
            Unmanaged<ReplacementWitness>.fromOpaque(info).takeUnretainedValue().depth -= 1
        }
        let scanner = CGPDFScannerCreate(content, table, Unmanaged.passUnretained(witness).toOpaque())
        defer { CGPDFScannerRelease(scanner) }
        XCTAssertTrue(CGPDFScannerScan(scanner))
        XCTAssertEqual(witness.depth, 0)
        return witness.values
    }

    private func document(_ data: Data) throws -> CGPDFDocument {
        try XCTUnwrap(CGPDFDocument(try XCTUnwrap(CGDataProvider(data: data as CFData))))
    }

    private func pixels(_ data: Data) throws -> Data {
        let page = try XCTUnwrap(document(data).page(at: 1))
        let context = try XCTUnwrap(CGContext(data: nil, width: 300, height: 180,
            bitsPerComponent: 8, bytesPerRow: 1200, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(gray: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 300, height: 180))
        context.drawPDFPage(page)
        return Data(bytes: try XCTUnwrap(context.data), count: 1200 * 180)
    }

    private func save(_ data: Data, _ name: String) throws {
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try data.write(to: directory.appendingPathComponent(name + ".pdf"), options: .atomic)
        }
    }
}
#endif
