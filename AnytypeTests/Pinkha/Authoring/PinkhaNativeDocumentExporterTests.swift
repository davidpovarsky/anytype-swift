import Foundation
import XCTest
import PinkhaKit
import ZIPFoundation
#if canImport(FoundationXML)
import FoundationXML
#endif
#if canImport(PDFKit)
import PDFKit
#endif
#if canImport(Anytype)
@testable import Anytype
#endif

/// Runs the original app export adapter and the original pinned ZIPFoundation.
/// The input is a component fixture, not evidence of native storage acceptance.
final class PinkhaNativeDocumentExporterTests: XCTestCase {
    func testActualDOCXArchivePreservesFootnotesAndCanonicalSource() async throws {
        let space = "acceptance-space", object = "original-export-api"
        let source = TorahAssociationItem(id: "source", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: "Berakhot 27b", canonicalKey: "Berakhot 27b",
            labelHe: "ברכות כ״ז ע״ב", labelEn: "Berakhot 27b")
        var blocks: [PinkhaAuthoringBlock] = []
        var notes: [PinkhaAuthoringBlock] = []
        for index in 0..<40 {
            let value = "פסקה \(index): עִיּוּן ובְּרָכָה — English text, 15/16. כתיבה תורנית עם הערות שוליים, מקור מדויק ועיצוב הנשמר במסמך הניתן לעריכה."
            var text = try PinkhaSemanticText(text: value)
            if index % 16 == 0 {
                let anchor = try PinkhaSemanticTextAnchor(spaceID: space, objectID: object)
                text = try text.capturing(anchor, range: NSRange(location: 0, length: 5)).after
                notes.append(try .init(id: "note-\(index)", text: .init(text: "הערת שׁוּלַיִם \(index) — exact source attribution, ברכות כ״ז ע״ב."),
                    direction: .rightToLeft, footnoteAnchor: anchor, citations: [source]))
            }
            blocks.append(.init(id: "paragraph-\(index)", text: text,
                inlineStyles: [
                    .init(range: NSRange(location: 0, length: 5), styles: [.bold]),
                    .init(range: (value as NSString).range(of: "English"), styles: [.italic, .underline], link: URL(string: "https://www.sefaria.org/Berakhot.27b"))
                ], direction: .rightToLeft, citations: index == 0 ? [source] : []))
        }
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: space, objectID: object,
            title: "בדיקת ייצוא מקורית — Pinkha", localeIdentifier: "he-IL", blocks: blocks + notes)
        let output = try await Task.detached { () throws -> URL in
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(snapshot, format: .docx)
        }.value
        let temporary = output.deletingLastPathComponent()
        defer { try? FileManager.default.removeItem(at: temporary) }
        XCTAssertGreaterThan(try Data(contentsOf: output).count, 1000)
        let extracted = temporary.appendingPathComponent("readback", isDirectory: true)
        try FileManager.default.createDirectory(at: extracted, withIntermediateDirectories: true)
        try FileManager.default.unzipItem(at: output, to: extracted)
        let main = try String(contentsOf: extracted.appendingPathComponent("word/document.xml"), encoding: .utf8)
        let footnotes = try String(contentsOf: extracted.appendingPathComponent("word/footnotes.xml"), encoding: .utf8)
        let sourcePayload = try String(contentsOf: extracted.appendingPathComponent("customXml/item1.xml"), encoding: .utf8)
        XCTAssertEqual(main.components(separatedBy: "<w:footnoteReference ").count - 1, 3)
        XCTAssertEqual(footnotes.components(separatedBy: "<w:footnoteRef/>").count - 1, 3)
        XCTAssertFalse(main.contains("הערת שׁוּלַיִם"))
        // Bold and ordinary text live in distinct OOXML runs. Verify their
        // actual joined text rather than expecting contiguous XML markup.
        let textReader = DocumentTextReader()
        let mainParser = XMLParser(data: Data(main.utf8))
        mainParser.delegate = textReader
        XCTAssertTrue(mainParser.parse())
        XCTAssertTrue(textReader.text.contains("פסקה 39"))
        XCTAssertTrue(main.contains("בְּרָכָה"))
        XCTAssertTrue(main.contains("<w:hyperlink"))
        XCTAssertTrue(footnotes.contains("הערת שׁוּלַיִם 32"))
        XCTAssertTrue(sourcePayload.contains("canonicalKey=\"Berakhot 27b\""))
        XCTAssertTrue(sourcePayload.contains("<payload encoding=\"json\">"))
        for path in ["word/document.xml", "word/footnotes.xml", "word/_rels/document.xml.rels", "customXml/item1.xml"] {
            let data = try Data(contentsOf: extracted.appendingPathComponent(path))
            let parser = XMLParser(data: data)
            XCTAssertTrue(parser.parse(), "\(path): \(String(describing: parser.parserError))")
        }
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try FileManager.default.copyItem(at: output, to: directory.appendingPathComponent("pinkha-native-export.docx"))
        }
    }


    func testActualDOCXAndPDFRetainVerifiedDafRangeInRealFootnote() async throws {
        // Exact public /api/ref/Berakhot%2015b-16a response captured 2026-12-04.
        // SHA256 58e19b19ef49289192618b6134041d72e5eb289f70d8921635e7f22f64a2ecbe.
        let resolverPayload = #"{"is_ref": true, "normalized": "Berakhot 15b-16a", "hebrew": "ברכות ט״ו ב-ט״ז א", "url_ref": "Berakhot.15b-16a", "index_title": "Berakhot", "node_type": "JaggedArrayNode", "navigation_refs": {"shortest_path_to_root": ["Berakhot"], "first_available_section_ref": "Berakhot 15b-16a", "prev_section_ref": "Berakhot 15a", "next_section_ref": "Berakhot 16b"}, "depth": 2, "address_types": ["Talmud", "Integer"], "section_names": ["Daf", "Line"], "start_indexes": [30], "start_labels": ["15b"], "end_indexes": [31], "end_labels": ["16a"]}"#
        let space = "formatter-acceptance", object = "verified-range-export"
        let item = TorahAssociationItem(id: "verified-reference", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: "Berakhot 15b-16a", canonicalKey: "Berakhot 15b-16a",
            labelHe: "ברכות ט״ו ב-ט״ז א", labelEn: "Berakhot 15b-16a", providerPayload: resolverPayload)
        let anchor = try PinkhaSemanticTextAnchor(spaceID: space, objectID: object)
        let body = try PinkhaSemanticText(text: "עיון ובְּרָכָה").capturing(anchor, range: NSRange(location: 0, length: 4)).after
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: space, objectID: object,
            title: "מראי מקומות מאומתים", localeIdentifier: "he-IL", blocks: [
                .init(id: "body", text: body, direction: .rightToLeft),
                try .init(id: "note", text: .init(text: "מראה מקום מאומת"), direction: .rightToLeft,
                          footnoteAnchor: anchor, citations: [item])
            ])
        let docx = try await Task.detached { try PinkhaNativeDocumentExporter.export(snapshot, format: .docx) }.value
        defer { try? FileManager.default.removeItem(at: docx.deletingLastPathComponent()) }
        let readback = docx.deletingLastPathComponent().appendingPathComponent("readback")
        try FileManager.default.createDirectory(at: readback, withIntermediateDirectories: true)
        try FileManager.default.unzipItem(at: docx, to: readback)
        let main = try String(contentsOf: readback.appendingPathComponent("word/document.xml"), encoding: .utf8)
        let notes = try String(contentsOf: readback.appendingPathComponent("word/footnotes.xml"), encoding: .utf8)
        let source = try String(contentsOf: readback.appendingPathComponent("customXml/item1.xml"), encoding: .utf8)
        XCTAssertEqual(main.components(separatedBy: "<w:footnoteReference ").count - 1, 1)
        XCTAssertEqual(notes.components(separatedBy: "<w:footnoteRef/>").count - 1, 1)
        XCTAssertTrue(notes.contains("ברכות ט״ו ע״ב-ט״ז ע״א"))
        XCTAssertTrue(main.contains("בְּרָכָה"))
        XCTAssertTrue(source.contains("canonicalKey=\"Berakhot 15b-16a\""))
        for xml in [main, notes, source] { XCTAssertTrue(XMLParser(data: Data(xml.utf8)).parse()) }

        let pdfURL = try await Task.detached { try PinkhaNativeDocumentExporter.export(snapshot, format: .pdf) }.value
        defer { try? FileManager.default.removeItem(at: pdfURL.deletingLastPathComponent()) }
        #if canImport(PDFKit)
        let pdf = try XCTUnwrap(PDFDocument(url: pdfURL))
        let copied = try XCTUnwrap(pdf.string)
        XCTAssertTrue(copied.contains("בְּרָכָה"))
        XCTAssertTrue(copied.contains("מראה מקום מאומת"))
        XCTAssertTrue(copied.contains("ברכות ט״ו ע״ב-ט״ז ע״א"))
        #endif
        XCTAssertTrue(item.providerPayload!.utf8.elementsEqual(resolverPayload.utf8))
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try FileManager.default.copyItem(at: docx, to: directory.appendingPathComponent("pinkha-formatted-reference.docx"))
            try FileManager.default.copyItem(at: pdfURL, to: directory.appendingPathComponent("pinkha-formatted-reference.pdf"))
        }
    }


    func testNativeDOCXXMLRejectionLeavesSourceAndTemporaryStorageUnchanged() async throws {
        let original = "לפני\u{000B}אחרי"
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "xml-acceptance", objectID: "original-export-api",
            title: "שימור תוכן", localeIdentifier: "he-IL",
            blocks: [.init(id: "body", text: try .init(text: original), direction: .rightToLeft)])
        let fileManager = FileManager.default
        let temporary = fileManager.temporaryDirectory
        func exports() throws -> Set<String> {
            Set(try fileManager.contentsOfDirectory(atPath: temporary.path).filter { $0.hasPrefix("pinkha-export-") })
        }
        let before = try exports()
        var returned: URL?
        do {
            returned = try await Task.detached {
                try PinkhaNativeDocumentExporter.export(snapshot, format: .docx)
            }.value
        } catch {
            XCTAssertEqual(error as? PinkhaDocumentExportError, .invalidSnapshot)
        }
        if let returned {
            defer { try? fileManager.removeItem(at: returned.deletingLastPathComponent()) }
            if let directory = ProcessInfo.processInfo.environment["PINKHA_DOCX_PRESERVATION_ARTIFACTS"] {
                let root = URL(fileURLWithPath: directory)
                try fileManager.createDirectory(at: root, withIntermediateDirectories: true)
                try fileManager.copyItem(at: returned, to: root.appendingPathComponent("baseline-truncated.docx"))
            }
            XCTFail("The original adapter returned a successful DOCX after silently deleting a source character.")
        }
        XCTAssertEqual(Data(snapshot.blocks[0].text.text.utf8), Data(original.utf8))
        XCTAssertEqual(try exports(), before, "Rejected export must remove its temporary package and output directory.")
    }

    func testNativeDOCXCodeParagraphRetainsComplexScriptFontAndSize() async throws {
        let hebrew = "תָּא שְׁמַע", latin = "let value = 15", ordinary = "פסקה רגילה"
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "complex-script-acceptance",
            objectID: "code-paragraphs", title: "", localeIdentifier: "he-IL", blocks: [
                .init(id: "hebrew-code", text: try .init(text: hebrew), style: .code, direction: .rightToLeft),
                .init(id: "latin-code", text: try .init(text: latin), style: .code, direction: .leftToRight),
                .init(id: "ordinary", text: try .init(text: ordinary), direction: .rightToLeft)
            ])
        let archive = try await complexScriptArchive(snapshot, name: "code-paragraphs.docx")
        defer { try? FileManager.default.removeItem(at: archive.deletingLastPathComponent()) }
        let main = try OOXMLReadback.read(archive.appendingPathComponent("word/document.xml"))
        let styles = try OOXMLReadback.read(archive.appendingPathComponent("word/styles.xml"))
        let paragraphs = main.descendants("w:p")
        for (text, isComplex, expectedFont, expectedSize) in [
            (hebrew, true, "Courier New", "21"),
            (latin, false, "Courier New", "21"),
            (ordinary, true, "Arial", "24")
        ] {
            let paragraph = try XCTUnwrap(paragraphs.first { Data($0.contentText.utf8) == Data(text.utf8) })
            let run = try XCTUnwrap(paragraph.descendants("w:r").first)
            XCTAssertEqual(run.first("w:rPr")?.first("w:rtl") != nil, isComplex)
            let format = effectiveDOCXFormat(run: run, paragraph: paragraph, styles: styles, complex: isComplex)
            XCTAssertEqual(format.font, expectedFont, "The actual archive must retain the intended font for \(text)")
            XCTAssertEqual(format.halfPoints, expectedSize, "Code size must not change with the script")
            XCTAssertEqual(Data(paragraph.contentText.utf8), Data(text.utf8))
        }
        XCTAssertEqual(snapshot.blocks.map { Data($0.text.text.utf8) },
                       [hebrew, latin, ordinary].map { Data($0.utf8) })
    }

    func testNativeDOCXInlineCodeAndRealFootnoteKeepComplexScriptFormatting() async throws {
        let code = "בְּרָכָה", noteText = "הֶעָרָה בְּכְתַב קוֹד"
        let bodyText = "טקסט " + code + " רגיל"
        let space = "complex-script-acceptance", object = "inline-and-footnote"
        let anchor = try PinkhaSemanticTextAnchor(spaceID: space, objectID: object)
        let body = try PinkhaSemanticText(text: bodyText)
            .capturing(anchor, range: NSRange(location: 0, length: 4)).after
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: space, objectID: object,
            title: "", localeIdentifier: "he-IL", blocks: [
                .init(id: "body", text: body,
                      inlineStyles: [.init(range: (bodyText as NSString).range(of: code),
                                           styles: [.code, .bold, .italic])], direction: .rightToLeft),
                .init(id: "note", text: try .init(text: noteText), style: .code,
                      direction: .rightToLeft, footnoteAnchor: anchor)
            ])
        let archive = try await complexScriptArchive(snapshot, name: "inline-code-footnote.docx")
        defer { try? FileManager.default.removeItem(at: archive.deletingLastPathComponent()) }
        let main = try OOXMLReadback.read(archive.appendingPathComponent("word/document.xml"))
        let notes = try OOXMLReadback.read(archive.appendingPathComponent("word/footnotes.xml"))
        let styles = try OOXMLReadback.read(archive.appendingPathComponent("word/styles.xml"))
        let paragraph = try XCTUnwrap(main.descendants("w:p").first)
        let codeRun = try XCTUnwrap(paragraph.descendants("w:r").first { Data($0.contentText.utf8) == Data(code.utf8) })
        let ordinaryRun = try XCTUnwrap(paragraph.descendants("w:r").first { $0.contentText == "טקסט" })
        let inline = effectiveDOCXFormat(run: codeRun, paragraph: paragraph, styles: styles, complex: true)
        XCTAssertEqual(inline.font, "Courier New")
        XCTAssertEqual(inline.halfPoints, "24", "Inline code retains its surrounding paragraph's size")
        XCTAssertNotNil(codeRun.first("w:rPr")?.first("w:rtl"))
        XCTAssertNotNil(codeRun.first("w:rPr")?.first("w:bCs"))
        XCTAssertNotNil(codeRun.first("w:rPr")?.first("w:iCs"))
        let ordinary = effectiveDOCXFormat(run: ordinaryRun, paragraph: paragraph, styles: styles, complex: true)
        XCTAssertEqual(ordinary.font, "Arial")
        XCTAssertEqual(ordinary.halfPoints, "24")
        XCTAssertEqual(main.descendants("w:footnoteReference").count, 1)
        XCTAssertEqual(notes.descendants("w:footnoteRef").count, 1)
        let note = try XCTUnwrap(notes.descendants("w:footnote").first { $0.attributes["w:id"] == "1" })
        let noteParagraph = try XCTUnwrap(note.first("w:p"))
        let noteRun = try XCTUnwrap(noteParagraph.descendants("w:r").first { Data($0.contentText.utf8) == Data(noteText.utf8) })
        let noteFormat = effectiveDOCXFormat(run: noteRun, paragraph: noteParagraph, styles: styles, complex: true)
        XCTAssertEqual(noteFormat.font, "Courier New")
        XCTAssertEqual(noteFormat.halfPoints, "21")
        XCTAssertEqual(Data(paragraph.contentText.utf8), Data(bodyText.utf8))
        XCTAssertEqual(Data(noteRun.contentText.utf8), Data(noteText.utf8))
        XCTAssertEqual(snapshot.blocks.map { Data($0.text.text.utf8) },
                       [bodyText, noteText].map { Data($0.utf8) })
    }

    /// Reuse the original adapter/ZIP dependency and retain the actual archive
    /// before assertions, so a failing baseline remains independently inspectable.
    private func complexScriptArchive(_ snapshot: PinkhaDocumentExportSnapshot, name: String) async throws -> URL {
        let output = try await Task.detached {
            try PinkhaNativeDocumentExporter.export(snapshot, format: .docx)
        }.value
        do {
            if let path = ProcessInfo.processInfo.environment["PINKHA_DOCX_COMPLEX_SCRIPT_ARTIFACTS"] {
                let root = URL(fileURLWithPath: path)
                try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
                try FileManager.default.copyItem(at: output, to: root.appendingPathComponent(name))
            }
            let extracted = output.deletingLastPathComponent().appendingPathComponent("readback")
            try FileManager.default.createDirectory(at: extracted, withIntermediateDirectories: true)
            try FileManager.default.unzipItem(at: output, to: extracted)
            return extracted
        } catch {
            try? FileManager.default.removeItem(at: output.deletingLastPathComponent())
            throw error
        }
    }

    /// Resolve the actual archive's declared paragraph/run style inheritance.
    /// This checks OOXML formatting semantics, not a claim about a Word renderer.
    private func effectiveDOCXFormat(run: OOXMLReadback.Node, paragraph: OOXMLReadback.Node,
                                     styles: OOXMLReadback.Node, complex: Bool)
        -> (font: String?, halfPoints: String?) {
        let definitions = styles.children.filter { $0.name == "w:style" }
        var layers: [OOXMLReadback.Node] = []
        if let defaults = styles.first("w:docDefaults")?.first("w:rPrDefault")?.first("w:rPr") {
            layers.append(defaults)
        }
        var inherited: [OOXMLReadback.Node] = []
        var styleID = paragraph.first("w:pPr")?.first("w:pStyle")?.attributes["w:val"] ?? "Normal"
        var seen = Set<String>()
        while seen.insert(styleID).inserted,
              let style = definitions.first(where: { $0.attributes["w:styleId"] == styleID }) {
            if let properties = style.first("w:rPr") { inherited.append(properties) }
            guard let parent = style.first("w:basedOn")?.attributes["w:val"] else { break }
            styleID = parent
        }
        layers.append(contentsOf: inherited.reversed())
        if let properties = run.first("w:rPr") { layers.append(properties) }
        var font: String?, halfPoints: String?
        for layer in layers {
            if let value = layer.first("w:rFonts")?.attributes[complex ? "w:cs" : "w:ascii"] { font = value }
            if let value = layer.first(complex ? "w:szCs" : "w:sz")?.attributes["w:val"] { halfPoints = value }
        }
        return (font, halfPoints)
    }

    private final class OOXMLReadback: NSObject, XMLParserDelegate {
        final class Node {
            let name: String
            let attributes: [String: String]
            var children: [Node] = []
            var text = ""
            init(name: String, attributes: [String: String]) {
                self.name = name; self.attributes = attributes
            }
            var contentText: String { text + children.map(\.contentText).joined() }
            func first(_ name: String) -> Node? { children.first { $0.name == name } }
            func descendants(_ name: String) -> [Node] {
                children.flatMap { ($0.name == name ? [$0] : []) + $0.descendants(name) }
            }
        }
        private var root: Node?
        private var stack: [Node] = []
        static func read(_ url: URL) throws -> Node {
            let reader = OOXMLReadback()
            let parser = XMLParser(data: try Data(contentsOf: url))
            parser.delegate = reader
            XCTAssertTrue(parser.parse(), "\(url.lastPathComponent): \(String(describing: parser.parserError))")
            return try XCTUnwrap(reader.root)
        }
        func parser(_ parser: XMLParser, didStartElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?, attributes attributeDict: [String: String] = [:]) {
            let node = Node(name: elementName, attributes: attributeDict)
            if let parent = stack.last { parent.children.append(node) } else { root = node }
            stack.append(node)
        }
        func parser(_ parser: XMLParser, foundCharacters string: String) { stack.last?.text += string }
        func parser(_ parser: XMLParser, didEndElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?) { _ = stack.popLast() }
    }

    private final class DocumentTextReader: NSObject, XMLParserDelegate {
        var text = ""
        func parser(_ parser: XMLParser, foundCharacters string: String) {
            text += string
        }
    }
}
