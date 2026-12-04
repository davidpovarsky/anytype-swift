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

/// Native PDF export measurements and a separate exact-output control. Timing is
/// diagnostic, never a machine-speed acceptance threshold. The hard breaks below
/// are original fixture content; the production paragraph/work guard is unchanged.
final class PinkhaPDFInlineConstructionTests: XCTestCase {
    func testMarkedParagraphCostRetainsEverySourceTokenAndOutputSignature() throws {
        var measurements: [[String: Any]] = []
        for count in [1_024, 4_096] {
            let fixture = try markedFixture(count: count)
            let before = witness(fixture.source)
            XCTAssertEqual(fixture.source.blocks.count, 1)
            XCTAssertEqual(fixture.source.blocks[0].inlineStyles.count, count)
            XCTAssertEqual(fixture.source.blocks[0].text.text.components(separatedBy: "\n").count, count / 8)
            XCTAssertLessThan(fixture.source.blocks[0].text.text.utf8.count, PinkhaSemanticText.maximumUTF8Bytes)
            for repetition in 0..<3 {
                let name = "pdf-inline-cost-\(count)-\(repetition)"
                let start = ContinuousClock.now
                let data = try PinkhaPDFExport.data(for: fixture.source)
                let elapsed = start.duration(to: .now)
                let components = elapsed.components
                let seconds = Double(components.seconds) + Double(components.attoseconds) / 1e18
                XCTAssertTrue(seconds.isFinite && seconds > 0)
                // Preserve the real artifact before reading it or asserting output.
                try save(data, name: name + ".pdf")
                let pdf = try XCTUnwrap(PDFDocument(data: data))
                XCTAssertGreaterThan(pdf.pageCount, 1, "The large source really crosses pages")
                XCTAssertLessThan(pdf.pageCount, count / 8, "No empty-page progress loop")
                var selectedTokens: [String] = []
                for pageIndex in 0..<pdf.pageCount {
                    let page = try XCTUnwrap(pdf.page(at: pageIndex))
                    let pageTokens = (page.string ?? "").split(whereSeparator: \.isWhitespace).map(String.init)
                    XCTAssertGreaterThan(pageTokens.count, 1, "Every page has original body content and its folio")
                    XCTAssertEqual(pageTokens.last, String(pageIndex + 1), "The original final page footer is exact")
                    selectedTokens.append(contentsOf: pageTokens.dropLast())
                }
                XCTAssertEqual(selectedTokens, fixture.tokens, "Every original body token stays selectable, once and in order")
                let tags = try taggedSnapshot(data)
                let actualTokens = (tags["actualText"] as? [String] ?? [])
                    .joined().split(whereSeparator: \.isWhitespace).map(String.init)
                XCTAssertEqual(actualTokens, fixture.tokens, "Logical source and source hard breaks survive tagging")
                let links = (0..<pdf.pageCount).flatMap { pdf.page(at: $0)?.annotations ?? [] }
                    .compactMap(\.url)
                XCTAssertEqual(links.count, (count + 127) / 128)
                XCTAssertEqual(Set(links), [fixture.link])
                try record(data, name: name)
                XCTAssertEqual(witness(fixture.source), before)
                measurements.append(["spans": count, "repetition": repetition, "seconds": seconds,
                                     "pages": pdf.pageCount, "utf16": fixture.source.blocks[0].text.text.utf16.count,
                                     "sourceParagraphs": count / 8, "pdfBytes": data.count])
            }
        }
        let report: [String: Any] = [
            "scope": "Original complete PDF export; attributed construction is not separately timed.",
            "productionParagraphSplit": false,
            "timingIsDiagnostic": true,
            "measurements": measurements
        ]
        try save(try JSONSerialization.data(withJSONObject: report, options: [.prettyPrinted, .sortedKeys]),
                 name: "pdf-inline-cost-measurements.json")
    }

    func testOverlappingStylesFirstLinkMaskAndNativeFootnotesRemainExact() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "inline-cost-space", objectID: "inline-cost-document",
            id: XCTUnwrap(UUID(uuidString: "33102030-4050-6070-8090-101020304051")))
        let text = "BASE BOLD BOTH ITALIC FIRST SECOND MASKED REOPEN CODE LAST"
        let native = text as NSString
        let first = try XCTUnwrap(URL(string: "https://example.org/original-first-link"))
        let second = try XCTUnwrap(URL(string: "https://example.org/original-second-link"))
        func range(_ word: String) -> NSRange { native.range(of: word) }
        func through(_ first: String, _ last: String) -> NSRange {
            NSUnionRange(range(first), range(last))
        }
        let masked = range("MASKED")
        let content = try PinkhaSemanticText(text: text, marks: [.init(anchor: anchor, range: masked)])
        let source = snapshot([
            .init(id: "overlap", text: content, style: .numbered(12), inlineStyles: [
                .init(range: through("BOLD", "BOTH"), styles: .bold),
                .init(range: through("BOTH", "ITALIC"), styles: .italic),
                .init(range: through("FIRST", "REOPEN"), styles: .underline),
                .init(range: range("SECOND"), styles: .strikethrough),
                .init(range: range("CODE"), styles: .code),
                .init(range: range("LAST"), styles: .init(rawValue: Int.min)),
                // A reserved first link masks a later ordinary link on the same
                // original range. Selecting external links before masking changes it.
                .init(range: masked, link: try anchor.markerURL()),
                .init(range: through("FIRST", "SECOND"), link: first),
                .init(range: through("SECOND", "REOPEN"), link: second),
                .init(range: range("FIRST"), link: first)
            ], direction: .leftToRight),
            try .init(id: "hebrew", text: .init(text: "עִיּוּן מָקוֹר"),
                inlineStyles: [.init(range: NSRange(location: 0, length: "עִיּוּן".utf16.count), styles: .bold)],
                direction: .rightToLeft),
            try .init(id: "unicode", text: .init(text: "😀 e\u{0301} UNICODE"),
                inlineStyles: [.init(range: NSRange(location: 0, length: 2), styles: .bold),
                               .init(range: NSRange(location: 3, length: 2), styles: .underline)],
                direction: .leftToRight),
            try .init(id: "note", text: .init(text: "FOOTNOTEWORDS"), inlineStyles: [
                .init(range: NSRange(location: 0, length: 4), styles: .italic),
                .init(range: NSRange(location: 4, length: 9), styles: .bold)
            ], direction: .leftToRight, footnoteAnchor: anchor)
        ])
        let before = witness(source)
        XCTAssertTrue(try PinkhaFootnoteProjection(snapshot: source).issues.isEmpty)
        for legacy in [false, true] {
            let name = "pdf-inline-control-\(legacy ? "legacy" : "modern")"
            let data = try PinkhaPDFExport.data(for: source, legacyTags: legacy)
            try save(data, name: name + ".pdf")
            try PinkhaPDFExport.validateGeneratedStructure(data)
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertEqual(pdf.pageCount, 1)
            for (word, bold, italic) in [
                ("BASE", false, false), ("BOLD", true, false), ("BOTH", true, true),
                ("ITALIC", false, true), ("FIRST", false, false), ("LAST", false, false)
            ] {
                try assertFont(word, bold: bold, italic: italic, in: pdf)
            }
            let page = try XCTUnwrap(pdf.page(at: 0))
            let ordinary = page.annotations.filter { $0.url != nil }
            XCTAssertFalse(ordinary.isEmpty)
            for annotation in ordinary {
                let selected = (page.selection(for: annotation.bounds)?.string ?? "")
                    .trimmingCharacters(in: .whitespacesAndNewlines)
                XCTAssertFalse(selected.contains("12"), "Synthetic list prefix is outside ordinary links")
                XCTAssertFalse(selected.contains("MASKED"), "The first reserved link masks the later external link")
                if annotation.url == first {
                    XCTAssertTrue(selected.split(whereSeparator: \.isWhitespace).allSatisfy { ["FIRST", "SECOND"].contains(String($0)) })
                } else {
                    XCTAssertEqual(annotation.url, second)
                    XCTAssertTrue(selected.isEmpty || selected == "REOPEN", "Original intervening spaces may have a separate link run")
                }
            }
            for (word, expected) in [("FIRST", first), ("SECOND", first), ("REOPEN", second)] {
                let bounds = try unique(word, in: pdf).bounds(for: page)
                let hits = ordinary.filter { $0.bounds.intersects(bounds) && $0.bounds.intersection(bounds).width > bounds.width / 2 }
                XCTAssertFalse(hits.isEmpty, "An actual external annotation covers \(word)")
                XCTAssertTrue(hits.allSatisfy { $0.url == expected }, "First original active link wins for \(word)")
            }
            let internalLinks = page.annotations.filter { $0.destination != nil && $0.url == nil }
            XCTAssertEqual(internalLinks.count, 2)
            let ordered = internalLinks.sorted { $0.bounds.midY > $1.bounds.midY }
            let forward = try XCTUnwrap(ordered.first), reverse = try XCTUnwrap(ordered.last)
            for annotation in ordered {
                XCTAssertEqual(page.selection(for: annotation.bounds)?.string?.trimmingCharacters(in: .whitespacesAndNewlines), "1")
            }
            let destination = try XCTUnwrap(forward.destination), back = try XCTUnwrap(reverse.destination)
            XCTAssertTrue(destination.page === page && back.page === page)
            XCTAssertTrue(reverse.bounds.insetBy(dx: -2, dy: -2).contains(destination.point))
            XCTAssertTrue(forward.bounds.insetBy(dx: -2, dy: -2).contains(back.point))
            let tags = try taggedSnapshot(data)
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            XCTAssertTrue(logical.contains("MASKED1 REOPEN"))
            XCTAssertTrue(logical.contains("עִיּוּן מָקוֹר"))
            XCTAssertTrue(logical.contains("😀 e\u{0301} UNICODE"))
            XCTAssertTrue(logical.contains("FOOTNOTEWORDS"))
            try record(data, name: name)
            XCTAssertEqual(witness(source), before)
        }

        // Preserve original UTF16 scalar/range and range-before-URL error order.
        let bad = try XCTUnwrap(URL(string: "file:///unexportable"))
        let invalidScalar = snapshot([try .init(id: "bad", text: .init(text: "😀"),
            inlineStyles: [.init(range: NSRange(location: 0, length: 1), link: bad)])])
        XCTAssertThrowsError(try PinkhaPDFExport.data(for: invalidScalar)) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .invalidRange)
        }
        let invalidLink = snapshot([try .init(id: "bad", text: .init(text: "😀"),
            inlineStyles: [.init(range: NSRange(location: 0, length: 2), link: bad)])])
        XCTAssertThrowsError(try PinkhaPDFExport.data(for: invalidLink)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedLink)
        }
    }

    private func markedFixture(count: Int) throws -> (source: PinkhaDocumentExportSnapshot, tokens: [String], link: URL) {
        let alphabet = Array("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        let link = try XCTUnwrap(URL(string: "https://example.org/original-inline-cost"))
        let styles: [PinkhaAuthoringInlineStyle] = [.bold, .italic, .underline, .strikethrough, .code, []]
        var text = "", tokens: [String] = [], spans: [PinkhaAuthoringSpan] = []
        for index in 0..<count {
            var value = index
            var letters = Array(repeating: Character("A"), count: 4)
            for position in (0..<4).reversed() {
                letters[position] = alphabet[value % 26]
                value /= 26
            }
            let token = "W" + String(letters)
            let location = text.utf16.count
            text += token; tokens.append(token)
            spans.append(.init(range: NSRange(location: location, length: token.utf16.count),
                               styles: styles[index % styles.count], link: index % 128 == 0 ? link : nil))
            if index + 1 < count { text += (index + 1) % 8 == 0 ? "\n" : " " }
        }
        return (snapshot([try .init(id: "marked", text: .init(text: text), inlineStyles: spans,
                                    direction: .leftToRight)]), tokens, link)
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "inline-cost-space", objectID: "inline-cost-document", title: "",
              localeIdentifier: "he_IL", blocks: blocks)
    }

    private func witness(_ source: PinkhaDocumentExportSnapshot) -> [String] {
        source.blocks.map {
            [$0.id, $0.text.text, String(describing: $0.text.marks),
             String(describing: $0.inlineStyles), String(describing: $0.style),
             String(describing: $0.direction), String(describing: $0.footnoteAnchor)]
                .joined(separator: "\u{1f}")
        }
    }

    private func unique(_ token: String, in pdf: PDFDocument) throws -> PDFSelection {
        let matches = pdf.findString(token, withOptions: [])
        XCTAssertEqual(matches.count, 1, "Actual PDFKit selection for \(token)")
        return try XCTUnwrap(matches.first)
    }

    private func assertFont(_ token: String, bold: Bool, italic: Bool, in pdf: PDFDocument) throws {
        let text = try XCTUnwrap(unique(token, in: pdf).attributedString)
        XCTAssertGreaterThan(text.length, 0)
        for index in 0..<text.length {
            #if canImport(AppKit)
            let font = try XCTUnwrap(text.attribute(.font, at: index, effectiveRange: nil) as? NSFont)
            #elseif canImport(UIKit)
            let font = try XCTUnwrap(text.attribute(.font, at: index, effectiveRange: nil) as? UIFont)
            #endif
            let traits = CTFontGetSymbolicTraits(font as CTFont)
            XCTAssertEqual(traits.contains(.boldTrait), bold, token)
            XCTAssertEqual(traits.contains(.italicTrait), italic, token)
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
