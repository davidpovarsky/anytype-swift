import Foundation
import CoreGraphics
import PDFKit
import XCTest
import ZIPFoundation
#if canImport(FoundationXML)
import FoundationXML
#endif
#if canImport(AppKit)
import AppKit
#elseif canImport(UIKit)
import UIKit
#endif
@testable import PinkhaKit
#if canImport(Anytype)
@testable import Anytype
#endif

/// One immutable snapshot through both ORIGINAL native exporters. This is an
/// artifact/adapter case, not mounted capture, native palette or Word acceptance.
/// Whole words and note labels are checked by their painted ink, see assertPainted.
final class PinkhaNativeTextColorCrossFormatTests: XCTestCase {
    private typealias Color = PinkhaAuthoringTextColor
    private let red = Color(red: 224, green: 32, blue: 48)
    private let blue = Color(red: 24, green: 64, blue: 224)
    private let green = Color(red: 16, green: 144, blue: 48)
    private let black = Color(red: 0, green: 0, blue: 0)

    func testSameOriginalSnapshotPreservesColorsTextTableAndReciprocalNotesInDOCXAndPDF() async throws {
        let sourceURL = try XCTUnwrap(URL(string: "https://example.org/original-color-source?chapter=7&lang=he"))
        let snapshot = try fixture(sourceURL: sourceURL)
        let originalIDs = snapshot.blocks.map { Data($0.id.utf8) }
        let originalText = snapshot.blocks.map { Data($0.text.text.utf8) }
        let originalMarks = snapshot.blocks.map(\.text)
        let originalStyles = snapshot.blocks.map(\.inlineStyles)
        let originalTables = snapshot.blocks.map(\.table)
        let originalColors = snapshot.blocks.map(\.textColor)

        _ = try snapshot.validated(supportsTextColors: true)
        let projection = try PinkhaFootnoteProjection(snapshot: snapshot)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 2)
        let first = try XCTUnwrap(projection.entries.first)
        XCTAssertEqual(first.fragments.map(\.blockID), ["earlier", "final-fragment"])
        XCTAssertEqual(first.referenceBlockID, "final-fragment")
        XCTAssertEqual(first.referenceUTF16Offset, 6)
        XCTAssertEqual(first.fragments.last?.range, NSRange(location: 0, length: 6))
        XCTAssertEqual(projection.entries.last?.referenceUTF16Offset, 12)
        // Both multi-block fragments precede the table carrier and are adjacent
        // in the original projection; no resolver/topology relaxation is used.
        XCTAssertEqual(Array(snapshot.blocks.prefix(2).map(\.id)), ["earlier", "final-fragment"])

        let expectedParts = try await Task.detached {
            try PinkhaDOCXExport.parts(for: snapshot)
        }.value
        let docxURL = try await Task.detached {
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(snapshot, format: .docx)
        }.value
        defer { try? FileManager.default.removeItem(at: docxURL.deletingLastPathComponent()) }
        try save(Data(contentsOf: docxURL), name: "same-original-colors.docx")
        let extracted = docxURL.deletingLastPathComponent().appendingPathComponent("exact-readback", isDirectory: true)
        try FileManager.default.createDirectory(at: extracted, withIntermediateDirectories: true)
        try FileManager.default.unzipItem(at: docxURL, to: extracted)
        let actualParts = try readArchiveParts(from: extracted)
        try saveParts(actualParts)
        XCTAssertEqual(Set(actualParts.keys), Set(expectedParts.keys))
        XCTAssertEqual(actualParts, expectedParts, "Every actual ZIP part must equal the original writer output")
        XCTAssertEqual(actualParts.count, 10)

        let pdfURL = try await Task.detached {
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(snapshot, format: .pdf)
        }.value
        defer { try? FileManager.default.removeItem(at: pdfURL.deletingLastPathComponent()) }
        let pdfData = try Data(contentsOf: pdfURL)
        try save(pdfData, name: "same-original-colors.pdf")
        try PinkhaPDFExport.validateGeneratedStructure(pdfData)
        let pdf = try XCTUnwrap(PDFDocument(data: pdfData))
        let structure = try structureReadback(pdfData)
        try save(try JSONSerialization.data(withJSONObject: [
            "sourceBlockIDs": snapshot.blocks.map(\.id),
            "sourceTextUTF8Base64": originalText.map { $0.base64EncodedString() },
            "pdfKitText": pdf.string ?? "",
            "taggedActualText": structure.text,
            "structureRoles": structure.roles,
            "pageCount": pdf.pageCount
        ], options: [.prettyPrinted, .sortedKeys]), name: "same-original-colors-text.json")
        XCTAssertEqual(pdf.pageCount, 1, "This bounded fixture has one short table and two short notes")

        try checkDOCX(actualParts, snapshot: snapshot, sourceURL: sourceURL)
        var samples: [ColorSample] = []
        for (token, color) in [("FIRSTFRAGMENT", red), ("English", green), ("CELLLINK", red),
                               ("תּוֹרָה", green), ("NOTEONE", blue), ("NOTETWO", red)] {
            let selection = try unique(token, in: pdf)
            let page = try XCTUnwrap(selection.pages.first)
            try assertPainted(color, in: selection.bounds(for: page), on: page, token)
        }
        samples.append(try colorSample(unique("TARGET", in: pdf), label: "Final fragment has different start/end colors",
            expected: [green, green, blue, blue, blue, blue]))
        samples.append(try colorSample(unique("TRAIL", in: pdf), label: "Second fragment starts uncolored",
            expected: [black, blue, blue, blue, blue]))
        // Color-font pixels are not asserted to be monochrome. The original
        // astral source and its actual PDFKit text are nevertheless retained.
        _ = try unique("😀", in: pdf)

        let page = try XCTUnwrap(pdf.page(at: 0))
        let internalLinks = page.annotations.filter { $0.destination != nil && $0.url == nil }
        XCTAssertEqual(internalLinks.count, 4)
        var numberedLinks: [String: [PDFAnnotation]] = [:]
        for annotation in internalLinks {
            let selected = try XCTUnwrap(page.selection(for: annotation.bounds))
            let raw = try XCTUnwrap(selected.string)
            let number = raw.trimmingCharacters(in: .whitespacesAndNewlines)
            XCTAssertTrue(["1", "2"].contains(number))
            XCTAssertEqual(Data(raw.utf8), Data(number.utf8), "The marker rectangle must select only the ordinal")
            numberedLinks[number, default: []].append(annotation)
        }
        XCTAssertEqual(Set(numberedLinks.keys), ["1", "2"])
        for number in ["1", "2"] {
            let pair = try XCTUnwrap(numberedLinks[number]).sorted { $0.bounds.midY > $1.bounds.midY }
            XCTAssertEqual(pair.count, 2)
            guard pair.count == 2 else { continue }
            let forward = pair[0], reverse = pair[1]
            let forwardDestination = try XCTUnwrap(forward.destination)
            let reverseDestination = try XCTUnwrap(reverse.destination)
            XCTAssertTrue(forwardDestination.page === page && reverseDestination.page === page)
            XCTAssertTrue(reverse.bounds.insetBy(dx: -2, dy: -2).contains(forwardDestination.point))
            XCTAssertTrue(forward.bounds.insetBy(dx: -2, dy: -2).contains(reverseDestination.point))
            samples.append(try colorSample(XCTUnwrap(page.selection(for: forward.bounds)),
                label: "Forward " + number + " samples the START of the final original fragment",
                expected: [number == "1" ? green : black]))
            try assertPainted(black, in: reverse.bounds, on: page, "Return " + number + " is the default synthetic note label")
        }
        let externalLinks = page.annotations.filter { $0.url == sourceURL }
        XCTAssertEqual(externalLinks.count, 1)
        let external = try XCTUnwrap(externalLinks.first)
        let externalSelection = try XCTUnwrap(page.selection(for: external.bounds))
        XCTAssertEqual(Data((externalSelection.string ?? "").utf8), Data("CELLLINK".utf8))
        try assertPainted(red, in: externalSelection.bounds(for: page), on: page, "Original external source link")

        // Save every observed PDFKit unit/color before asserting.
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        try save(encoder.encode(samples), name: "same-original-colors-pdfkit-rgba.json")
        for sample in samples { assertColors(sample) }

        let logical = Data(structure.text.joined().utf8)
        for text in ["FIRSTFRAGMENT", "TARGET1 TRAIL2 NEXT", snapshot.blocks[2].text.text,
                     "CELLLINK", "תּוֹרָה", "NOTEONE הֶעָרָה", "NOTETWO"] {
            XCTAssertNotNil(logical.range(of: Data(text.utf8)), "Exact source bytes in original ActualText: " + text)
        }
        #if compiler(>=6.4)
        if #available(macOS 27.0, iOS 27.0, *) {
            XCTAssertEqual(structure.roles.filter { $0 == "Table" }.count, 1)
            XCTAssertEqual(structure.roles.filter { $0 == "TR" }.count, 1)
            XCTAssertEqual(structure.roles.filter { $0 == "TH" }.count, 2)
        }
        #endif

        let afterParts = try await Task.detached { try PinkhaDOCXExport.parts(for: snapshot) }.value
        XCTAssertEqual(afterParts, expectedParts, "PDF export must not alter the original DOCX projection")
        XCTAssertEqual(snapshot.blocks.map { Data($0.id.utf8) }, originalIDs)
        XCTAssertEqual(snapshot.blocks.map { Data($0.text.text.utf8) }, originalText)
        XCTAssertEqual(snapshot.blocks.map(\.text), originalMarks)
        XCTAssertEqual(snapshot.blocks.map(\.inlineStyles), originalStyles)
        XCTAssertEqual(snapshot.blocks.map(\.table), originalTables)
        XCTAssertEqual(snapshot.blocks.map(\.textColor), originalColors)
        // Mixed-script PDFKit copy, mounted capture, UIKit palette and App/Word
        // acceptance remain separate; retaining ActualText is not their PASS.
    }

    /// PDFKit reports the foreground of a neighbouring letter when it reorders a
    /// line that mixes Hebrew and Latin, although the page is painted correctly.
    /// Every pixel must be a blend of white and the expected color.
    private func assertPainted(_ color: Color, in bounds: CGRect, on page: PDFPage, _ message: String,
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
        let ink: [Double] = [255 - Double(color.red), 255 - Double(color.green), 255 - Double(color.blue)]
        let total: Double = ink[0] + ink[1] + ink[2]
        var strongest = 0.0, foreign = 0
        for index in stride(from: 0, to: bytes.count, by: 4) {
            let pixel: [Double] = [255 - Double(bytes[index]), 255 - Double(bytes[index + 1]), 255 - Double(bytes[index + 2])]
            let share: Double = (pixel[0] + pixel[1] + pixel[2]) / total
            strongest = max(strongest, share)
            if (0..<3).contains(where: { abs(pixel[$0] - share * ink[$0]) > 12 }) { foreign += 1 }
        }
        XCTAssertEqual(strongest, 1, accuracy: 0.05, message, file: file, line: line)
        XCTAssertEqual(foreign, 0, message + ": pixels of another color", file: file, line: line)
    }

    private func fixture(sourceURL: URL) throws -> PinkhaDocumentExportSnapshot {
        let first = try PinkhaSemanticTextAnchor(spaceID: "cross-color-space", objectID: "cross-color-document",
            id: XCTUnwrap(UUID(uuidString: "10102030-4050-6070-8090-101020304061")))
        let second = try PinkhaSemanticTextAnchor(spaceID: "cross-color-space", objectID: "cross-color-document",
            id: XCTUnwrap(UUID(uuidString: "10102030-4050-6070-8090-101020304062")))
        let earlier = try PinkhaSemanticText(text: "FIRSTFRAGMENT",
            marks: [.init(anchor: first, range: NSRange(location: 0, length: 13))])
        let final = try PinkhaSemanticText(text: "TARGET TRAIL NEXT", marks: [
            .init(anchor: first, range: NSRange(location: 0, length: 6)),
            .init(anchor: second, range: NSRange(location: 7, length: 5))
        ])
        let hebrew = "פָּתִיחַ English 😀\nסוֹף"
        let table = PinkhaAuthoringTable(columnIDs: ["physical-left", "physical-right"],
            rows: [.init(id: "original-header", isHeader: true, cellBlockIDs: ["cell-left", "cell-right"])])
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "earlier", text: earlier, direction: .leftToRight, textColor: red),
            .init(id: "final-fragment", text: final, inlineStyles: [
                .init(range: NSRange(location: 0, length: 2), styles: .bold, textColor: green),
                .init(range: NSRange(location: 2, length: 4), textColor: blue),
                .init(range: NSRange(location: 6, length: 1), textColor: red),
                .init(range: NSRange(location: 8, length: 4), textColor: blue),
                .init(range: NSRange(location: 12, length: 5), textColor: red)
            ], direction: .leftToRight),
            .init(id: "hebrew", text: try .init(text: hebrew),
                inlineStyles: [.init(range: (hebrew as NSString).range(of: "English"), styles: .italic, textColor: green)],
                direction: .rightToLeft, textColor: blue),
            .init(id: "table", text: try .init(text: ""), children: table.materializedCellBlockIDs,
                direction: .rightToLeft, table: table),
            .init(id: "cell-left", text: try .init(text: "CELLLINK"),
                inlineStyles: [.init(range: NSRange(location: 0, length: 8), styles: .underline, link: sourceURL)],
                direction: .leftToRight, textColor: red),
            .init(id: "cell-right", text: try .init(text: "תּוֹרָה"),
                direction: .rightToLeft, textColor: green),
            .init(id: "note-one", text: try .init(text: "NOTEONE הֶעָרָה"),
                direction: .leftToRight, footnoteAnchor: first, textColor: blue),
            .init(id: "note-two", text: try .init(text: "NOTETWO"),
                direction: .leftToRight, footnoteAnchor: second, textColor: red)
        ]
        return .init(spaceID: "cross-color-space", objectID: "cross-color-document", title: "",
                     localeIdentifier: "he_IL", blocks: blocks)
    }

    private func checkDOCX(_ parts: [String: Data], snapshot: PinkhaDocumentExportSnapshot, sourceURL: URL) throws {
        let document = try xml(XCTUnwrap(parts["word/document.xml"]))
        let body = try XCTUnwrap(document.descendants("w:body").first)
        XCTAssertEqual(body.children.map(\.name), ["w:p", "w:p", "w:p", "w:tbl", "w:sectPr"])
        let expectedBody = snapshot.blocks.filter { $0.footnoteAnchor == nil }.map { $0.text.text }.joined()
        XCTAssertEqual(Data(body.wordText.utf8), Data(expectedBody.utf8))
        let table = try XCTUnwrap(body.descendants("w:tbl").first)
        XCTAssertEqual(table.descendants("w:tc").map(\.wordText), ["CELLLINK", "תּוֹרָה"])
        XCTAssertEqual(table.descendants("w:tblHeader").count, 1)
        XCTAssertTrue(table.descendants("w:bidiVisual").isEmpty)
        for (text, color) in [("FIRSTFRAGMENT", red), ("TA", green), ("RGET", blue),
                               ("English", green), ("CELLLINK", red), ("תּוֹרָה", green)] {
            let runs = body.descendants("w:r").filter { Data($0.wordText.utf8) == Data(text.utf8) }
            XCTAssertEqual(runs.count, 1, "Original text run " + text)
            XCTAssertEqual(runs.first?.descendants("w:color").first?.attributes["w:val"], color.hexRGB)
        }
        XCTAssertTrue(body.descendants("w:r").contains { $0.wordText == "TA" && !$0.descendants("w:b").isEmpty })
        XCTAssertTrue(body.descendants("w:r").contains { $0.wordText == "English" && !$0.descendants("w:i").isEmpty })
        XCTAssertTrue(body.descendants("w:r").contains { $0.wordText == "CELLLINK" && !$0.descendants("w:u").isEmpty })
        let markers = body.descendants("w:r").filter { !$0.descendants("w:footnoteReference").isEmpty }
        XCTAssertEqual(markers.count, 2)
        for (id, color) in [("1", Optional(green.hexRGB)), ("2", nil)] {
            let run = try XCTUnwrap(markers.first { $0.descendants("w:footnoteReference").first?.attributes["w:id"] == id })
            XCTAssertEqual(run.descendants("w:color").first?.attributes["w:val"], color,
                           "Native reference color uses final-fragment START, not final glyph")
        }
        let notes = try xml(XCTUnwrap(parts["word/footnotes.xml"]))
        for (id, text, color) in [("1", "NOTEONE הֶעָרָה", blue), ("2", "NOTETWO", red)] {
            let note = try XCTUnwrap(notes.descendants("w:footnote").first { $0.attributes["w:id"] == id })
            XCTAssertEqual(Data(note.wordText.utf8), Data((" " + text).utf8))
            let marker = try XCTUnwrap(note.descendants("w:r").first { !$0.descendants("w:footnoteRef").isEmpty })
            XCTAssertTrue(marker.descendants("w:color").isEmpty, "The synthetic note label has no copied body color")
            let content = try XCTUnwrap(note.descendants("w:r").first { $0.wordText == text })
            XCTAssertEqual(content.descendants("w:color").first?.attributes["w:val"], color.hexRGB)
        }
        let relationships = try xml(XCTUnwrap(parts["word/_rels/document.xml.rels"]))
        XCTAssertEqual(relationships.descendants("Relationship").filter { $0.attributes["TargetMode"] == "External" }
            .compactMap { $0.attributes["Target"] }, [sourceURL.absoluteString])
        XCTAssertEqual(body.descendants("w:hyperlink").map(\.wordText), ["CELLLINK"])
        let provenance = try xml(XCTUnwrap(parts["customXml/item1.xml"]))
        let root = try XCTUnwrap(provenance.descendants("pinkhaExport").first)
        XCTAssertEqual(root.attributes["spaceID"], snapshot.spaceID)
        XCTAssertEqual(root.attributes["objectID"], snapshot.objectID)
        XCTAssertEqual(root.descendants("block").compactMap { $0.attributes["id"].map { Data($0.utf8) } },
                       snapshot.blocks.map { Data($0.id.utf8) })
        XCTAssertEqual(root.descendants("column").compactMap { $0.attributes["id"] }, ["physical-left", "physical-right"])
        XCTAssertEqual(root.descendants("cell").compactMap { $0.attributes["blockID"] }, ["cell-left", "cell-right"])
    }

    private struct ColorSample: Codable {
        let label: String
        let selectedText: String
        let attributedText: String
        let utf16: [UInt16]
        let rgba: [[Double]?]
        let expectedRGB: [[UInt8]]
    }

    private func colorSample(_ selection: PDFSelection, label: String, expected: [Color]) throws -> ColorSample {
        let attributed = try XCTUnwrap(selection.attributedString, label)
        var rgba: [[Double]?] = []
        for index in 0..<attributed.length {
            let value = attributed.attribute(.foregroundColor, at: index, effectiveRange: nil)
            #if canImport(AppKit)
            if let color = (value as? NSColor)?.usingColorSpace(.sRGB) {
                rgba.append([color.redComponent, color.greenComponent, color.blueComponent, color.alphaComponent].map(Double.init))
            } else { rgba.append(nil) }
            #elseif canImport(UIKit)
            if let color = value as? UIColor, let space = CGColorSpace(name: CGColorSpace.sRGB),
               let converted = color.cgColor.converted(to: space, intent: .defaultIntent, options: nil),
               let components = converted.components {
                rgba.append(components.map(Double.init))
            } else { rgba.append(nil) }
            #endif
        }
        return .init(label: label, selectedText: selection.string ?? "", attributedText: attributed.string,
            utf16: Array(attributed.string.utf16), rgba: rgba,
            expectedRGB: expected.map { [$0.red, $0.green, $0.blue] })
    }

    private func assertColors(_ sample: ColorSample, file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertEqual(Data(sample.selectedText.utf8), Data(sample.attributedText.utf8), sample.label, file: file, line: line)
        XCTAssertEqual(sample.utf16.count, sample.expectedRGB.count, sample.label, file: file, line: line)
        XCTAssertEqual(sample.rgba.count, sample.expectedRGB.count, sample.label, file: file, line: line)
        for (actual, expected) in zip(sample.rgba, sample.expectedRGB) {
            XCTAssertNotNil(actual, sample.label, file: file, line: line)
            guard let actual, actual.count == 4 else {
                XCTFail("Missing native sRGB RGBA: " + sample.label, file: file, line: line)
                continue
            }
            for (channel, expected) in zip(actual.prefix(3), expected) {
                XCTAssertEqual(channel * 255, Double(expected), accuracy: 2, sample.label, file: file, line: line)
            }
            XCTAssertEqual(actual[3], 1, accuracy: 0.001, sample.label, file: file, line: line)
        }
    }

    private func unique(_ token: String, in pdf: PDFDocument) throws -> PDFSelection {
        let matches = pdf.findString(token, withOptions: [])
        XCTAssertEqual(matches.count, 1, "Actual PDFKit selection for " + token)
        let selected = try XCTUnwrap(matches.first)
        XCTAssertEqual(Data((selected.string ?? "").utf8), Data(token.utf8))
        return selected
    }

    private func readArchiveParts(from extracted: URL) throws -> [String: Data] {
        let root = extracted.resolvingSymlinksInPath().standardizedFileURL
        let enumerator = try XCTUnwrap(FileManager.default.enumerator(at: root, includingPropertiesForKeys: [.isRegularFileKey]))
        var parts: [String: Data] = [:]
        // This original ZIP readback stays synchronous: DirectoryEnumerator's
        // iterator must not be used from the async test's isolation context.
        for case let file as URL in enumerator {
            if try file.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true {
                let resolved = file.resolvingSymlinksInPath().standardizedFileURL
                XCTAssertTrue(resolved.pathComponents.starts(with: root.pathComponents))
                let name = resolved.pathComponents.dropFirst(root.pathComponents.count).joined(separator: "/")
                XCTAssertNil(parts.updateValue(try Data(contentsOf: file), forKey: name))
            }
        }
        return parts
    }

    private func saveParts(_ parts: [String: Data]) throws {
        for (path, data) in parts { try save(data, name: "same-original-colors-parts/" + path) }
    }

    private func save(_ data: Data, name: String) throws {
        guard let path = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let url = URL(fileURLWithPath: path, isDirectory: true).appendingPathComponent(name)
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try data.write(to: url, options: .withoutOverwriting)
    }

    private func structureReadback(_ data: Data) throws -> (roles: [String], text: [String]) {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var seen: [CGPDFDictionaryRef] = [], roles: [String] = [], text: [String] = []
        func children(_ object: CGPDFObjectRef?, depth: Int = 0) throws -> [CGPDFDictionaryRef] {
            guard let object else { return [] }
            guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
            switch CGPDFObjectGetType(object) {
            case .dictionary:
                var value: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &value), let value else { throw PinkhaDocumentExportError.exportFailed }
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
            guard depth < 16, seen.count < 1024, !seen.contains(where: { $0 == value }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var name: UnsafePointer<CChar>?, actual: CGPDFStringRef?, p: CGPDFDictionaryRef?, k: CGPDFObjectRef?
            guard CGPDFDictionaryGetName(value, "S", &name), let name else { throw PinkhaDocumentExportError.exportFailed }
            XCTAssertTrue(CGPDFDictionaryGetDictionary(value, "P", &p))
            XCTAssertEqual(p, parent)
            seen.append(value); roles.append(String(cString: name))
            if CGPDFDictionaryGetString(value, "ActualText", &actual), let actual {
                text.append(try XCTUnwrap(CGPDFStringCopyTextString(actual) as String?))
            }
            _ = CGPDFDictionaryGetObject(value, "K", &k)
            for child in try children(k) { try walk(child, parent: value, depth: depth + 1) }
        }
        var k: CGPDFObjectRef?
        _ = CGPDFDictionaryGetObject(root, "K", &k)
        for child in try children(k) { try walk(child, parent: root, depth: 0) }
        return (roles, text)
    }

    private func xml(_ data: Data) throws -> Node {
        let reader = Reader()
        let parser = XMLParser(data: data)
        parser.shouldProcessNamespaces = false
        parser.delegate = reader
        XCTAssertTrue(parser.parse(), String(describing: parser.parserError))
        return reader.root
    }

    private final class Node {
        let name: String
        let attributes: [String: String]
        var children: [Node] = []
        var text = ""
        init(_ name: String, attributes: [String: String] = [:]) {
            self.name = name; self.attributes = attributes
        }
        func descendants(_ name: String) -> [Node] {
            children.flatMap { ($0.name == name ? [$0] : []) + $0.descendants(name) }
        }
        var wordText: String {
            if name == "w:t" { return text }
            if name == "w:br" { return "\n" }
            if name == "w:tab" { return "\t" }
            return children.map(\.wordText).joined()
        }
    }

    private final class Reader: NSObject, XMLParserDelegate {
        let root = Node("root")
        private var stack: [Node] = []
        override init() { super.init(); stack = [root] }
        func parser(_ parser: XMLParser, didStartElement name: String, namespaceURI: String?,
                    qualifiedName: String?, attributes: [String: String]) {
            let node = Node(qualifiedName ?? name, attributes: attributes)
            stack.last?.children.append(node); stack.append(node)
        }
        func parser(_ parser: XMLParser, foundCharacters string: String) { stack.last?.text += string }
        func parser(_ parser: XMLParser, didEndElement name: String, namespaceURI: String?, qualifiedName: String?) {
            if stack.count > 1 { stack.removeLast() }
        }
    }
}
