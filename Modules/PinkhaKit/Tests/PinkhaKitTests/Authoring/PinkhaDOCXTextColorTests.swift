import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import XCTest
@testable import PinkhaKit

/// Real OOXML emitted by the original writer. UIKit palette and mounted native
/// capture have separate App acceptance; these values are explicit test RGB.
final class PinkhaDOCXTextColorTests: XCTestCase {
    private typealias Color = PinkhaAuthoringTextColor
    private let red = Color(red: 224, green: 32, blue: 32)
    private let blue = Color(red: 32, green: 64, blue: 224)
    private let green = Color(red: 32, green: 128, blue: 32)
    private let base = Color(red: 48, green: 48, blue: 48)

    func testLastOriginalColorMarkWinsAndEarlierColorResumesWithoutLosingLinksOrTraits() throws {
        let url = try XCTUnwrap(URL(string: "https://example.org/original?word=1&mode=color"))
        let block = PinkhaAuthoringBlock(id: "body", text: try .init(text: "abcdefghij"),
            inlineStyles: [
                .init(range: NSRange(location: 1, length: 8), textColor: red),
                .init(range: NSRange(location: 0, length: 6), textColor: blue),
                .init(range: NSRange(location: 3, length: 2), textColor: green),
                .init(range: NSRange(location: 2, length: 6), styles: .bold),
                .init(range: NSRange(location: 4, length: 2), textColor: blue),
                .init(range: NSRange(location: 2, length: 5), link: url)
            ], textColor: base)
        let parts = try PinkhaDOCXExport.parts(for: snapshot([block]))
        let readback = try xml(parts, "word/document.xml")
        XCTAssertEqual(readback.runs.map(\.text).joined(), "abcdefghij")
        let expanded = readback.runs.flatMap { run in run.text.map { _ in run } }
        XCTAssertEqual(expanded.map(\.color), [
            blue.hexRGB, blue.hexRGB, blue.hexRGB, green.hexRGB, blue.hexRGB,
            blue.hexRGB, red.hexRGB, red.hexRGB, red.hexRGB, base.hexRGB
        ])
        XCTAssertEqual(expanded.map(\.bold), (0..<10).map { (2..<8).contains($0) })
        let hyperlink = try XCTUnwrap(expanded.dropFirst(2).first?.link)
        XCTAssertEqual(expanded.map(\.link), (0..<10).map { (2..<7).contains($0) ? hyperlink : nil })
        let rels = try text(parts, "word/_rels/document.xml.rels")
        XCTAssertTrue(rels.contains("Target=\"https://example.org/original?word=1&amp;mode=color\""))
        try persist(parts, name: "overlap")
    }

    func testHebrewEmojiFootnotesAndOriginalTableCellsRetainTextColorAndIdentities() throws {
        let source = try complexSnapshot(colored: true)
        let before = source.blocks.map { Data($0.text.text.utf8) }
        let parts = try PinkhaDOCXExport.parts(for: source)
        let document = try xml(parts, "word/document.xml")
        let footnotes = try xml(parts, "word/footnotes.xml")
        XCTAssertEqual(document.tableCount, 1)
        XCTAssertEqual(document.footnoteReferences, ["1"])
        XCTAssertEqual(footnotes.footnoteMarkers, 1)
        XCTAssertEqual(parts.count, 10)
        for expected in ["פָּתִיחַ\tEnglish 😀\nסוף", "מקור א", "Source B 😀"] {
            XCTAssertNotNil(Data(document.runs.map(\.text).joined().utf8).range(of: Data(expected.utf8)))
        }
        XCTAssertNotNil(Data(footnotes.runs.map(\.text).joined().utf8)
            .range(of: Data("הֶעָרָה English\nנוספת".utf8)))
        XCTAssertEqual(document.runs.first(where: { $0.text == "English" })?.color, green.hexRGB)
        XCTAssertEqual(document.runs.first(where: { $0.text == "מקור א" })?.color, red.hexRGB)
        XCTAssertTrue(document.runs.contains { $0.text == "מקור א" && $0.rtl })
        XCTAssertEqual(document.runs.first(where: { $0.text == "Source B" })?.color, green.hexRGB)
        XCTAssertNotNil(document.runs.first(where: { $0.text == "Source B" })?.link)
        XCTAssertEqual(footnotes.runs.first(where: { $0.text == "English" })?.color, red.hexRGB)
        XCTAssertTrue(footnotes.runs.contains { $0.text.contains("הֶעָרָה") && $0.color == green.hexRGB && $0.rtl })
        let provenance = try text(parts, "customXml/item1.xml")
        for id in ["body", "table-color", "cell-he", "cell-en", "note-color"] {
            XCTAssertTrue(provenance.contains("<block id=\"\(id)\">"))
        }
        XCTAssertTrue(provenance.contains("<column id=\"physical-left\"/>"))
        XCTAssertTrue(provenance.contains("<cell columnID=\"physical-right\" blockID=\"cell-en\"/>"))
        XCTAssertEqual(source.blocks.map { Data($0.text.text.utf8) }, before)
        try persist(parts, name: "hebrew-table-note")
    }

    func testFootnoteReferenceColorComesFromStartOfFinalOriginalFragment() throws {
        let first = try PinkhaSemanticTextAnchor(spaceID: "color-space", objectID: "color-document",
            id: XCTUnwrap(UUID(uuidString: "11203040-5060-7080-9010-203040506070")))
        let second = try PinkhaSemanticTextAnchor(spaceID: "color-space", objectID: "color-document",
            id: XCTUnwrap(UUID(uuidString: "12203040-5060-7080-9010-203040506070")))
        let firstText = try PinkhaSemanticText(text: "First",
            marks: [.init(anchor: first, range: NSRange(location: 0, length: 5))])
        let lastText = try PinkhaSemanticText(text: "target tail next",
            marks: [.init(anchor: first, range: NSRange(location: 0, length: 6)),
                    .init(anchor: second, range: NSRange(location: 7, length: 4))])
        let source = try snapshot([
            .init(id: "first-fragment", text: firstText, textColor: red),
            .init(id: "last-fragment", text: lastText, inlineStyles: [
                .init(range: NSRange(location: 0, length: 2), textColor: green),
                .init(range: NSRange(location: 2, length: 4), textColor: blue),
                .init(range: NSRange(location: 6, length: 1), textColor: red),
                .init(range: NSRange(location: 8, length: 3), textColor: blue),
                .init(range: NSRange(location: 11, length: 5), textColor: red)
            ]),
            .init(id: "first-note", text: .init(text: "הערה ראשונה"), footnoteAnchor: first),
            .init(id: "second-note", text: .init(text: "הערה שנייה"), footnoteAnchor: second)
        ])
        let projection = try PinkhaFootnoteProjection(snapshot: source)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.first?.fragments.count, 2)
        let parts = try PinkhaDOCXExport.parts(for: source)
        let readback = try xml(parts, "word/document.xml")
        let markers = readback.runs.filter { $0.noteID != nil }
        XCTAssertEqual(markers.map(\.noteID), ["1", "2"])
        XCTAssertEqual(try XCTUnwrap(markers.first(where: { $0.noteID == "1" })).color, green.hexRGB,
                       "Final fragment start, not earlier fragment, last glyph or following run")
        XCTAssertNil(try XCTUnwrap(markers.first(where: { $0.noteID == "2" })).color,
                     "An uncolored start keeps the default even when later/following glyphs are colored")
        XCTAssertEqual(readback.runs.map(\.text).joined(), "Firsttarget tail next")
        try persist(parts, name: "reference-start-colors")
    }

    func testColorCapabilityDoesNotBypassRangeStructureLinkOrOtherFormatRefusals() throws {
        let colored = try snapshot([.init(id: "body", text: .init(text: "מָקוֹר 😀"), textColor: red)])
        XCTAssertThrowsError(try colored.validated()) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("text color"))
        }
        XCTAssertNoThrow(try colored.validated(supportsTextColors: true))
        XCTAssertNoThrow(try colored.validated(requireExportable: false))
        XCTAssertNoThrow(try PinkhaFootnoteProjection(snapshot: colored))
        let unsupported = try snapshot([.init(id: "body", text: .init(text: "text"), textColor: red)],
                                       restrictions: ["background color"])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: unsupported))
        let splitEmoji = try snapshot([.init(id: "body", text: .init(text: "😀"),
            inlineStyles: [.init(range: NSRange(location: 0, length: 1), textColor: blue)])])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: splitEmoji))
        let divider = try snapshot([.init(id: "divider", text: .init(text: ""), style: .divider, textColor: red)])
        XCTAssertThrowsError(try divider.validated(supportsTextColors: true))
        let table = PinkhaAuthoringTable(columnIDs: ["column"],
            rows: [.init(id: "row", isHeader: false, cellBlockIDs: [nil])])
        let coloredStructure = try snapshot([.init(id: "table", text: .init(text: ""), table: table, textColor: red)])
        XCTAssertThrowsError(try coloredStructure.validated(supportsTextColors: true))
        let first = try XCTUnwrap(URL(string: "https://example.org/one"))
        let second = try XCTUnwrap(URL(string: "https://example.org/two"))
        let conflict = try snapshot([.init(id: "body", text: .init(text: "abcd"),
            inlineStyles: [.init(range: NSRange(location: 0, length: 4), link: first, textColor: red),
                           .init(range: NSRange(location: 1, length: 2), link: second, textColor: blue)])])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: conflict)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
    }

    func testThousandsOfNestedColorsRemainCorrectAtEveryForwardAndReverseBoundary() throws {
        let count = 2048
        let colors = [red, blue, green]
        let original = String(repeating: "x", count: count * 2)
        let spans = (0..<count).map {
            PinkhaAuthoringSpan(range: NSRange(location: $0, length: count * 2 - $0 * 2),
                                textColor: colors[$0 % colors.count])
        }
        let block = PinkhaAuthoringBlock(id: "long-native-text", text: try .init(text: original),
                                        inlineStyles: spans, textColor: base)
        let parts = try PinkhaDOCXExport.parts(for: snapshot([block]))
        let result = try xml(parts, "word/document.xml").runs
        XCTAssertEqual(result.map(\.text).joined(), original)
        let actual = result.flatMap { run in run.text.map { _ in run.color } }
        let expected = (0..<(count * 2)).map { colors[min($0, count * 2 - 1 - $0) % colors.count].hexRGB }
        XCTAssertEqual(actual, expected.map(Optional.some))
        XCTAssertEqual(block.inlineStyles.count, count)
        try persist(parts, name: "long-colors")
    }

    /// This newly added control is run once with the retained original writer
    /// and once with the color writer; the native receipt compares all ten exact
    /// serialized parts. It does not replay an already accepted suite.
    func testColorlessControlKeepsOriginalTextTablesNotesAndPackageParts() throws {
        let parts = try PinkhaDOCXExport.parts(for: complexSnapshot(colored: false))
        XCTAssertEqual(parts.count, 10)
        for path in ["word/document.xml", "word/footnotes.xml"] {
            XCTAssertTrue(try xml(parts, path).runs.allSatisfy { $0.color == nil })
        }
        XCTAssertEqual(try xml(parts, "word/document.xml").tableCount, 1)
        XCTAssertEqual(try xml(parts, "word/document.xml").footnoteReferences, ["1"])
        try persist(parts, name: "colorless-control")
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock], restrictions: [String] = []) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "color-space", objectID: "color-document", title: "",
              localeIdentifier: "he", blocks: blocks, exportRestrictions: restrictions)
    }

    private func complexSnapshot(colored: Bool) throws -> PinkhaDocumentExportSnapshot {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "color-space", objectID: "color-document",
            id: XCTUnwrap(UUID(uuidString: "10203040-5060-7080-9010-203040506070")))
        let main = "פָּתִיחַ\tEnglish 😀\nסוף"
        let note = "הֶעָרָה English\nנוספת"
        let reference = try PinkhaSemanticText(text: "מקור א",
            marks: [.init(anchor: anchor, range: NSRange(location: 0, length: "מקור א".utf16.count))])
        let sourceURL = try XCTUnwrap(URL(string: "https://example.org/original-source"))
        let table = PinkhaAuthoringTable(columnIDs: ["physical-left", "physical-right"],
            rows: [.init(id: "header-row", isHeader: true, cellBlockIDs: ["cell-he", "cell-en"])])
        return try snapshot([
            .init(id: "body", text: .init(text: main),
                  inlineStyles: [.init(range: (main as NSString).range(of: "English"), styles: .italic,
                                       textColor: colored ? green : nil)],
                  direction: .rightToLeft, textColor: colored ? blue : nil),
            .init(id: "table-color", text: .init(text: ""), children: ["cell-he", "cell-en"],
                  direction: .rightToLeft, table: table),
            .init(id: "cell-he", text: reference, direction: .rightToLeft, textColor: colored ? red : nil),
            .init(id: "cell-en", text: .init(text: "Source B 😀"),
                  inlineStyles: [.init(range: NSRange(location: 0, length: 8), link: sourceURL,
                                       textColor: colored ? green : nil)],
                  direction: .leftToRight, textColor: colored ? blue : nil),
            .init(id: "note-color", text: .init(text: note),
                  inlineStyles: [.init(range: (note as NSString).range(of: "English"), styles: .underline,
                                       textColor: colored ? red : nil)],
                  direction: .rightToLeft, footnoteAnchor: anchor, textColor: colored ? green : nil)
        ])
    }

    private func text(_ parts: [String: Data], _ path: String) throws -> String {
        String(decoding: try XCTUnwrap(parts[path]), as: UTF8.self)
    }

    private func xml(_ parts: [String: Data], _ path: String) throws -> XMLReadback {
        let reader = XMLReadback()
        let parser = XMLParser(data: try XCTUnwrap(parts[path]))
        parser.delegate = reader
        XCTAssertTrue(parser.parse(), parser.parserError?.localizedDescription ?? "Invalid OOXML")
        return reader
    }

    private func persist(_ parts: [String: Data], name: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_COLOR_ARTIFACTS"] else { return }
        let directory = URL(fileURLWithPath: root).appendingPathComponent(name, isDirectory: true)
        for (path, data) in parts {
            let target = directory.appendingPathComponent(path)
            try FileManager.default.createDirectory(at: target.deletingLastPathComponent(),
                                                    withIntermediateDirectories: true)
            try data.write(to: target, options: .atomic)
        }
    }

    private final class XMLReadback: NSObject, XMLParserDelegate {
        struct Run {
            var text = ""
            var color: String?
            var bold = false
            var rtl = false
            var link: String?
            var noteID: String?
        }
        var runs: [Run] = []
        var tableCount = 0
        var footnoteReferences: [String] = []
        var footnoteMarkers = 0
        private var current: Run?
        private var inText = false
        private var link: String?

        func parser(_ parser: XMLParser, didStartElement name: String, namespaceURI: String?,
                    qualifiedName: String?, attributes: [String: String]) {
            switch name {
            case "w:tbl": tableCount += 1
            case "w:hyperlink": link = attributes["r:id"]
            case "w:r": current = Run(link: link)
            case "w:t": inText = true
            case "w:tab": current?.text += "\t"
            case "w:br": current?.text += "\n"
            case "w:color": current?.color = attributes["w:val"]
            case "w:b": current?.bold = true
            case "w:rtl": current?.rtl = true
            case "w:footnoteReference":
                if let value = attributes["w:id"] {
                    footnoteReferences.append(value)
                    current?.noteID = value
                }
            case "w:footnoteRef": footnoteMarkers += 1
            default: break
            }
        }

        func parser(_ parser: XMLParser, foundCharacters string: String) {
            if inText { current?.text += string }
        }

        func parser(_ parser: XMLParser, didEndElement name: String, namespaceURI: String?, qualifiedName: String?) {
            if name == "w:t" { inText = false }
            if name == "w:r" {
                if let current { runs.append(current) }
                current = nil
            }
            if name == "w:hyperlink" { link = nil }
        }
    }
}
