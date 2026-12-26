import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import XCTest
@testable import PinkhaKit

/// Real original-exporter component coverage. ISO/IEC 29500-1 17.3.2.30
/// excludes strongly left-to-right text from w:rtl. These assertions preserve
/// source and package semantics; they do not qualify Word/App/PDF rendering.
final class PinkhaDOCXMixedDirectionTests: XCTestCase {
    func testStrongLTRScriptsInHebrewRunsKeepExactTextAndParagraphDirection() throws {
        let strongLTR = ["first second", "Ελληνικά", "Кириллица", "漢字",
                         "\u{10400}", "\u{1D400}", "e\u{0301}"]
        var blocks: [PinkhaAuthoringBlock] = []
        var expectedRTLParagraphs: [Bool] = []
        for rtl in [false, true] {
            for value in strongLTR {
                for text in [value + ", מקור", "מקור, " + value] {
                    blocks.append(.init(id: "mixed-\(blocks.count)", text: try .init(text: text),
                                        direction: rtl ? .rightToLeft : .leftToRight))
                    expectedRTLParagraphs.append(rtl)
                }
            }
        }
        let value = snapshot(blocks)
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, 28)
        for (index, paragraph) in paragraphs.enumerated() {
            let run = try only(paragraph.descendants("w:r"))
            try assertRunDirection(run, rtl: false, hebrew: true)
            XCTAssertEqual(try child("w:rPr", run).children.map(\.name), ["w:lang"])
            XCTAssertEqual(Data(paragraph.visibleText.utf8), Data(blocks[index].text.text.utf8))
            let properties = try child("w:pPr", paragraph)
            XCTAssertEqual(properties.children.filter { $0.name == "w:bidi" }.count,
                           expectedRTLParagraphs[index] ? 1 : 0)
            XCTAssertEqual(try child("w:jc", properties).attributes,
                           ["w:val": expectedRTLParagraphs[index] ? "right" : "left"])
        }
        XCTAssertEqual(Data(document.visibleText.utf8), Data(blocks.map { $0.text.text }.joined().utf8))
        XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) }, blocks.map { Data($0.text.text.utf8) })
    }

    func testHebrewWeakNeutralAndNonHebrewRunsRetainOriginalBehavior() throws {
        let cases: [(String, Bool, Bool)] = [
            ("עִיּוּן שׁוּרָה", true, true),
            ("מקור 123 / 45.6 + (7)", true, true),
            ("מקור &<>\"' 🙂 — …", true, true),
            ("מקור أولى ثاني", true, true),
            ("מקור\u{200F}", true, true),
            ("first second 123", false, false),
            ("أولى ثاني", false, false),
            ("🙂 123 &<>", false, false)
        ]
        let blocks = try cases.enumerated().map { index, item in
            PinkhaAuthoringBlock(id: "control-\(index)", text: try .init(text: item.0),
                                direction: .rightToLeft)
        }
        let document = try parse(part("word/document.xml", PinkhaDOCXExport.parts(for: snapshot(blocks))))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, cases.count)
        for (index, paragraph) in paragraphs.enumerated() {
            let run = try only(paragraph.descendants("w:r"))
            try assertRunDirection(run, rtl: cases[index].1, hebrew: cases[index].2)
            XCTAssertEqual(run.children.filter { $0.name == "w:rPr" }.count, cases[index].2 ? 1 : 0)
            if cases[index].2 {
                XCTAssertEqual(try child("w:rPr", run).children.map(\.name), ["w:rtl", "w:lang"])
            }
            XCTAssertEqual(Data(paragraph.visibleText.utf8), Data(cases[index].0.utf8))
            XCTAssertEqual(try child("w:bidi", child("w:pPr", paragraph)).attributes, [:])
        }
    }

    func testMixedRichCodeKeepsFontsComplexScriptTraitsAndExactRGB() throws {
        let texts = ["Code עִיּוּן 123", "עִיּוּן 123"]
        let color = PinkhaAuthoringTextColor(red: 17, green: 34, blue: 51)
        let blocks = try texts.enumerated().map { index, text in
            PinkhaAuthoringBlock(id: "code-\(index)", text: try .init(text: text), style: .code,
                inlineStyles: [.init(range: NSRange(location: 0, length: (text as NSString).length),
                                     styles: [.bold, .italic, .underline, .strikethrough, .code],
                                     textColor: color)], direction: .rightToLeft)
        }
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        let document = try parse(part("word/document.xml", parts))
        let runs = document.descendants("w:r")
        XCTAssertEqual(runs.count, 2)
        for (index, run) in runs.enumerated() {
            let properties = try child("w:rPr", run)
            let expected = ["w:rFonts", "w:b", "w:bCs", "w:i", "w:iCs", "w:strike", "w:color", "w:u"]
                + (index == 1 ? ["w:rtl"] : []) + ["w:lang"]
            XCTAssertEqual(properties.children.map(\.name), expected)
            XCTAssertEqual(try child("w:rFonts", properties).attributes,
                           ["w:ascii": "Courier New", "w:hAnsi": "Courier New", "w:cs": "Courier New"])
            for name in ["w:b", "w:bCs", "w:i", "w:iCs", "w:strike"] {
                XCTAssertEqual(try child(name, properties).attributes, [:])
            }
            XCTAssertEqual(try child("w:color", properties).attributes, ["w:val": "112233"])
            XCTAssertEqual(try child("w:u", properties).attributes, ["w:val": "single"])
            try assertRunDirection(run, rtl: index == 1, hebrew: true)
            XCTAssertEqual(Data(run.visibleText.utf8), Data(texts[index].utf8))
        }
        let styles = try parse(part("word/styles.xml", parts))
        let code = try only(styles.descendants("w:style").filter { $0.attributes["w:styleId"] == "Code" })
        let codeProperties = try child("w:rPr", code)
        XCTAssertEqual(try child("w:rFonts", codeProperties).attributes,
                       ["w:ascii": "Courier New", "w:hAnsi": "Courier New", "w:cs": "Courier New"])
        XCTAssertEqual(try child("w:sz", codeProperties).attributes, ["w:val": "21"])
        XCTAssertEqual(try child("w:szCs", codeProperties).attributes, ["w:val": "21"])
        XCTAssertTrue(styles.descendants("w:rtl").isEmpty)
    }

    func testOriginalUTF16StyleLinkAndColorBoundariesStayExact() throws {
        let pieces = ["אב", "🙂 Aמקור", "גד"]
        let text = pieces.joined()
        let target = try XCTUnwrap(URL(string: "https://example.org/original?lang=he&edition=1"))
        let innerRange = NSRange(location: (pieces[0] as NSString).length,
                                 length: (pieces[1] as NSString).length)
        let base = PinkhaAuthoringTextColor(red: 17, green: 34, blue: 51)
        let inner = PinkhaAuthoringTextColor(red: 170, green: 187, blue: 204)
        let spans: [PinkhaAuthoringSpan] = [
            .init(range: NSRange(location: 0, length: (text as NSString).length), styles: [.bold, .code]),
            .init(range: innerRange, styles: [.italic, .underline, .strikethrough],
                  link: target, textColor: inner)
        ]
        let value = snapshot([.init(id: "overlap", text: try .init(text: text), inlineStyles: spans,
                                    direction: .rightToLeft, textColor: base)])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let runs = document.descendants("w:r")
        XCTAssertEqual(runs.map(\.visibleText), pieces)
        XCTAssertEqual(runs.map { Data($0.visibleText.utf8) }, pieces.map { Data($0.utf8) })
        for (index, run) in runs.enumerated() {
            try assertRunDirection(run, rtl: index != 1, hebrew: true)
            let properties = try child("w:rPr", run)
            XCTAssertEqual(try child("w:rFonts", properties).attributes,
                           ["w:ascii": "Courier New", "w:hAnsi": "Courier New", "w:cs": "Courier New"])
            XCTAssertEqual(try child("w:color", properties).attributes,
                           ["w:val": index == 1 ? "AABBCC" : "112233"])
            XCTAssertEqual(properties.children.map(\.name), index == 1
                ? ["w:rFonts", "w:b", "w:bCs", "w:i", "w:iCs", "w:strike", "w:color", "w:u", "w:lang"]
                : ["w:rFonts", "w:b", "w:bCs", "w:color", "w:rtl", "w:lang"])
        }
        let hyperlink = try only(document.descendants("w:hyperlink"))
        XCTAssertEqual(hyperlink.visibleText, pieces[1])
        XCTAssertEqual(hyperlink.attributes, ["r:id": "link1"])
        for name in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
            let link = try only(parse(part(name, parts)).descendants("Relationship")
                .filter { $0.attributes["Type"]?.hasSuffix("/hyperlink") == true })
            XCTAssertEqual(link.attributes["Id"], "link1")
            XCTAssertEqual(link.attributes["Target"], target.absoluteString)
            XCTAssertEqual(link.attributes["TargetMode"], "External")
        }
        XCTAssertEqual(value.blocks[0].inlineStyles.map(\.range), spans.map(\.range))
        XCTAssertEqual(Data(value.blocks[0].text.text.utf8), Data(text.utf8))
        XCTAssertEqual(Data(document.visibleText.utf8), Data(text.utf8))
    }

    func testRealFootnoteKeepsCapturedOffsetMarkerAndCompleteOriginalContent() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let text = "אב first מקור tail"
        let range = (text as NSString).range(of: "first מקור")
        let captured = try PinkhaSemanticText(text: text).capturing(anchor, range: range).after
        let noteText = "NOTE עִיּוּן 🙂"
        let childText = "סיום"
        let color = PinkhaAuthoringTextColor(red: 18, green: 52, blue: 86)
        let value = snapshot([
            .init(id: "body", text: captured, direction: .rightToLeft, textColor: color),
            .init(id: "note", text: try .init(text: noteText), style: .heading(2),
                  children: ["note-child"], direction: .rightToLeft, footnoteAnchor: anchor),
            .init(id: "note-child", text: try .init(text: childText), direction: .rightToLeft)
        ])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let paragraph = try only(document.descendants("w:p"))
        var prefix = ""
        var referencePrefixes: [String] = []
        for run in paragraph.children.filter({ $0.name == "w:r" }) {
            if !run.descendants("w:footnoteReference").isEmpty {
                referencePrefixes.append(prefix)
            }
            prefix += run.visibleText
        }
        XCTAssertEqual(referencePrefixes, [(text as NSString).substring(to: NSMaxRange(range))])
        XCTAssertEqual(try only(document.descendants("w:footnoteReference")).attributes, ["w:id": "1"])
        let marker = try only(document.descendants("w:r").filter { !$0.descendants("w:footnoteReference").isEmpty })
        XCTAssertEqual(try child("w:color", child("w:rPr", marker)).attributes, ["w:val": "123456"])
        let capturedRun = try only(document.descendants("w:r").filter { $0.visibleText == "first מקור" })
        try assertRunDirection(capturedRun, rtl: false, hebrew: true)
        let notes = try parse(part("word/footnotes.xml", parts))
        let note = try only(notes.children.filter { $0.name == "w:footnote" && $0.attributes["w:id"] == "1" })
        XCTAssertEqual(note.descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(Data(note.visibleText.utf8), Data((" " + noteText + childText).utf8))
        try assertRunDirection(only(note.descendants("w:r").filter { $0.visibleText == noteText }),
                               rtl: false, hebrew: true)
        try assertRunDirection(only(note.descendants("w:r").filter { $0.visibleText == childText }),
                               rtl: true, hebrew: true)
        XCTAssertEqual(Data(document.visibleText.utf8), Data(text.utf8))
        XCTAssertEqual(value.blocks[0].text, captured)
        let provenance = try parse(part("customXml/item1.xml", parts))
        XCTAssertEqual(provenance.attributes,
                       ["xmlns": "urn:pinkha:export:1", "spaceID": "space", "objectID": "document"])
        XCTAssertEqual(provenance.children.map { $0.attributes }, [["id": "body"], ["id": "note"], ["id": "note-child"]])
        XCTAssertTrue(provenance.children.allSatisfy { $0.children.isEmpty && $0.characters.isEmpty })
    }

    /// Without `bidiVisual` Word opens a Hebrew table with its first column on the left.
    func testRightToLeftTableIsMirroredByWordAndKeepsTheStoredCellOrder() throws {
        for rightToLeft in [false, true] {
            let table = PinkhaAuthoringTable(columnIDs: ["one", "two"],
                rows: [.init(id: "row", isHeader: false, cellBlockIDs: ["first", "second"])],
                isRightToLeft: rightToLeft)
            let blocks: [PinkhaAuthoringBlock] = [
                .init(id: "table", text: try .init(text: ""), children: table.materializedCellBlockIDs,
                      direction: .rightToLeft, table: table),
                .init(id: "first", text: try .init(text: "שיטה"), direction: .rightToLeft),
                .init(id: "second", text: try .init(text: "ראיה"), direction: .rightToLeft)
            ]
            let document = try parse(part("word/document.xml", PinkhaDOCXExport.parts(for: snapshot(blocks, title: ""))))
            let actual = try only(document.descendants("w:tbl"))
            let properties = try child("w:tblPr", actual).children.map(\.name)
            // The schema requires this position; Word reports a damaged file otherwise.
            XCTAssertEqual(properties.first, rightToLeft ? "w:bidiVisual" : "w:tblW")
            XCTAssertEqual(properties.filter { $0 == "w:bidiVisual" }.count, rightToLeft ? 1 : 0)
            XCTAssertEqual(actual.descendants("w:tc").map(\.visibleText), ["שיטה", "ראיה"])
        }
    }

    func testTitleTableAndCalloutKeepOriginalDirectionGeometryAndBlockOrder() throws {
        let title = "Title כותרת"
        let left = "Left מקור"
        let right = "Right עִיּוּן"
        let calloutText = "Callout מקור"
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"],
            rows: [.init(id: "row", isHeader: true, cellBlockIDs: ["left-cell", "right-cell"])])
        let color = PinkhaAuthoringTextColor(red: 20, green: 30, blue: 40)
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "table", text: try .init(text: ""), children: table.materializedCellBlockIDs,
                  direction: .rightToLeft, table: table),
            .init(id: "left-cell", text: try .init(text: left), direction: .leftToRight),
            .init(id: "right-cell", text: try .init(text: right), direction: .rightToLeft),
            .init(id: "callout", text: try .init(text: calloutText), direction: .rightToLeft,
                  callout: .init(icon: .emoji("📝"), backgroundColor: color)),
            .init(id: "tail", text: try .init(text: "END סוף"), direction: .leftToRight)
        ]
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks, title: title))
        let document = try parse(part("word/document.xml", parts))
        let titleParagraph = try only(document.descendants("w:p").filter { $0.visibleText == title })
        XCTAssertEqual(try child("w:pStyle", child("w:pPr", titleParagraph)).attributes, ["w:val": "Title"])
        XCTAssertEqual(try child("w:bidi", child("w:pPr", titleParagraph)).attributes, [:])
        let actualTable = try only(document.descendants("w:tbl"))
        let cells = actualTable.descendants("w:tc")
        XCTAssertEqual(cells.map(\.visibleText), [left, right])
        XCTAssertEqual(actualTable.descendants("w:gridCol").count, 2)
        XCTAssertEqual(actualTable.descendants("w:tblHeader").count, 1)
        XCTAssertEqual(try child("w:tblW", child("w:tblPr", actualTable)).attributes,
                       ["w:w": "9638", "w:type": "dxa"])
        for (index, cell) in cells.enumerated() {
            let paragraph = try only(cell.descendants("w:p"))
            XCTAssertEqual(try child("w:pPr", paragraph).children.filter { $0.name == "w:bidi" }.count, index)
            try assertRunDirection(only(paragraph.descendants("w:r")), rtl: false, hebrew: true)
        }
        let callout = try only(document.descendants("w:p").filter { $0.visibleText == "📝 " + calloutText })
        XCTAssertEqual(callout.descendants("w:r").map(\.visibleText), ["📝 ", calloutText])
        XCTAssertEqual(try child("w:shd", child("w:pPr", callout)).attributes,
                       ["w:val": "clear", "w:color": "auto", "w:fill": "141E28"])
        XCTAssertTrue(document.descendants("w:rtl").isEmpty)
        XCTAssertEqual(Data(document.visibleText.utf8),
                       Data((title + left + right + "📝 " + calloutText + "END סוף").utf8))
        let provenance = try parse(part("customXml/item1.xml", parts))
        XCTAssertEqual(provenance.children.map { $0.attributes["id"] }, blocks.map(\.id))
        XCTAssertEqual(try only(provenance.descendants("callout")).attributes,
                       ["iconKind": "emoji", "iconText": "📝", "backgroundRGB": "141E28"])
        XCTAssertEqual(provenance.descendants("cell").map { $0.attributes["blockID"] }, ["left-cell", "right-cell"])
    }

    func testExplicitBidiControlsTabsCRLFAndCombiningScalarsArePreserved() throws {
        let cases: [(String, Bool)] = [
            ("מקור\u{200E}", false),
            ("מקור\u{200F}", true),
            ("מקור\u{2066}abc\u{2069}", false),
            ("מקור\u{202E}abc\u{202C}", false),
            ("מקור\u{2067}123\u{2069}", true),
            ("מקור\tA\r\nשׁוּרָה\u{0301}🙂", false)
        ]
        let blocks = try cases.enumerated().map { index, item in
            PinkhaAuthoringBlock(id: "controls-\(index)", text: try .init(text: item.0),
                                direction: .rightToLeft)
        }
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        let document = try parse(part("word/document.xml", parts))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, cases.count)
        for (index, paragraph) in paragraphs.enumerated() {
            let run = try only(paragraph.descendants("w:r"))
            try assertRunDirection(run, rtl: cases[index].1, hebrew: true)
            XCTAssertEqual(Data(run.visibleText.utf8), Data(cases[index].0.utf8))
            XCTAssertEqual(run.descendants("w:t").map { $0.attributes["xml:space"] },
                           Array(repeating: "preserve", count: run.descendants("w:t").count))
        }
        XCTAssertEqual(document.descendants("w:tab").count, 1)
        XCTAssertEqual(document.descendants("w:br").count, 1)
        XCTAssertTrue(String(decoding: try part("word/document.xml", parts), as: UTF8.self).contains("&#13;"))
        XCTAssertEqual(blocks.map { Data($0.text.text.utf8) }, cases.map { Data($0.0.utf8) })
    }

    func testOriginalCitationLabelAndCompleteCanonicalPayloadRemainIntact() throws {
        let item = TorahAssociationItem(id: "source", kind: .ref, role: .sourceQuote,
            providerID: "fixture-provider", externalID: "opaque-external", canonicalKey: "opaque:key:1",
            labelHe: "מקור Original e\u{0301} &<>", labelEn: "Original English",
            providerPayload: "{\"retained\":[1,\"מקור\",true],\"unknown\":{\"x\":\"&<>\"}}")
        let value = snapshot([.init(id: "citation-body", text: try .init(text: "Body מקור"), citations: [item])])
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        let original = try encoder.encode(item)
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let label = TorahAssociationDisplayFormatter.label(for: item, locale: value.locale, style: value.citationStyle)
        XCTAssertEqual(label, item.labelHe)
        let citation = try only(document.descendants("w:r").filter { $0.visibleText == " (" + label + ")" })
        try assertRunDirection(citation, rtl: false, hebrew: true)
        XCTAssertEqual(try child("w:rPr", citation).children.map(\.name), ["w:i", "w:iCs", "w:lang"])
        XCTAssertEqual(Data(document.visibleText.utf8), Data(("Body מקור (" + item.labelHe + ")").utf8))
        let provenance = try parse(part("customXml/item1.xml", parts))
        let source = try only(provenance.descendants("source"))
        XCTAssertEqual(source.attributes,
                       ["id": item.id, "provider": item.providerID, "canonicalKey": item.canonicalKey,
                        "externalID": item.externalID, "labelHe": item.labelHe, "labelEn": item.labelEn ?? ""])
        let payload = try child("payload", source)
        XCTAssertEqual(payload.attributes, ["encoding": "json"])
        XCTAssertEqual(Data(payload.characters.utf8), original)
        let decoded = try JSONDecoder().decode(TorahAssociationItem.self, from: Data(payload.characters.utf8))
        XCTAssertEqual(try encoder.encode(decoded), original)
        XCTAssertEqual(try encoder.encode(value.blocks[0].citations[0]), original)
    }

    func testLongMixedDocumentKeepsAllTextAndEveryUnchangedNontextPart() throws {
        let count = 512
        let blocks = try (0..<count).map { index in
            PinkhaAuthoringBlock(id: "paragraph-\(index)",
                text: try .init(text: "Original \(index) — מקור עִיּוּן 🙂 e\u{0301}\tEND\r\n"),
                direction: index.isMultiple(of: 2) ? .rightToLeft : .leftToRight)
        }
        let controls = try blocks.enumerated().map { index, block in
            PinkhaAuthoringBlock(id: block.id, text: try .init(text: "מקור עִיּוּן \(index)"),
                                direction: block.direction)
        }
        let value = snapshot(blocks)
        let parts = try PinkhaDOCXExport.parts(for: value)
        let pureParts = try PinkhaDOCXExport.parts(for: snapshot(controls))
        XCTAssertEqual(Set(parts.keys), Set(pureParts.keys))
        XCTAssertEqual(parts.count, 10)
        for path in parts.keys where path != "word/document.xml" {
            XCTAssertEqual(try part(path, parts), try part(path, pureParts), path)
        }
        let document = try parse(part("word/document.xml", parts))
        let pure = try parse(part("word/document.xml", pureParts))
        XCTAssertEqual(document.descendants("w:p").count, count)
        XCTAssertEqual(document.descendants("w:r").count, count)
        XCTAssertEqual(document.descendants("w:lang").count, count)
        XCTAssertTrue(document.descendants("w:rtl").isEmpty)
        XCTAssertEqual(pure.descendants("w:rtl").count, count)
        XCTAssertEqual(document.descendants("w:tab").count, count)
        XCTAssertEqual(document.descendants("w:br").count, count)
        XCTAssertEqual(Data(document.visibleText.utf8), Data(blocks.map { $0.text.text }.joined().utf8))
        XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) }, blocks.map { Data($0.text.text.utf8) })
        let provenance = try parse(part("customXml/item1.xml", parts))
        XCTAssertEqual(provenance.children.map { $0.attributes["id"] }, blocks.map(\.id))
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock], title: String = "") -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: title, localeIdentifier: "he-IL", blocks: blocks)
    }

    private func assertRunDirection(_ run: Element, rtl: Bool, hebrew: Bool,
                                    file: StaticString = #filePath, line: UInt = #line) throws {
        let directions = run.descendants("w:rtl")
        XCTAssertEqual(directions.count, rtl ? 1 : 0, run.visibleText, file: file, line: line)
        if rtl {
            XCTAssertEqual(try only(directions, file: file, line: line).attributes, [:], file: file, line: line)
        }
        let languages = run.descendants("w:lang")
        XCTAssertEqual(languages.count, hebrew ? 1 : 0, run.visibleText, file: file, line: line)
        if hebrew {
            XCTAssertEqual(try only(languages, file: file, line: line).attributes,
                           ["w:bidi": "he-IL"], file: file, line: line)
        }
    }

    private func part(_ path: String, _ parts: [String: Data],
                      file: StaticString = #filePath, line: UInt = #line) throws -> Data {
        try XCTUnwrap(parts[path], path, file: file, line: line)
    }

    private func only(_ nodes: [Element], file: StaticString = #filePath,
                      line: UInt = #line) throws -> Element {
        XCTAssertEqual(nodes.count, 1, file: file, line: line)
        return try XCTUnwrap(nodes.first, file: file, line: line)
    }

    private func child(_ name: String, _ parent: Element, file: StaticString = #filePath,
                       line: UInt = #line) throws -> Element {
        try only(parent.children.filter { $0.name == name }, file: file, line: line)
    }

    private func parse(_ data: Data) throws -> Element {
        let reader = Reader()
        let parser = XMLParser(data: data)
        parser.shouldProcessNamespaces = false
        parser.shouldResolveExternalEntities = false
        parser.delegate = reader
        guard parser.parse() else {
            throw parser.parserError ?? NSError(domain: "PinkhaDOCXMixedDirectionTests.XML", code: 1)
        }
        return try only(reader.roots)
    }

    private final class Element {
        let name: String
        let attributes: [String: String]
        var children: [Element] = []
        var characters = ""
        init(name: String, attributes: [String: String]) {
            self.name = name
            self.attributes = attributes
        }
        func descendants(_ name: String) -> [Element] {
            children.flatMap { ($0.name == name ? [$0] : []) + $0.descendants(name) }
        }
        var visibleText: String {
            switch name {
            case "w:t": return characters
            case "w:tab": return "\t"
            case "w:br": return "\n"
            default: return children.map(\.visibleText).joined()
            }
        }
    }

    private final class Reader: NSObject, XMLParserDelegate {
        var roots: [Element] = []
        private var stack: [Element] = []
        func parser(_ parser: XMLParser, didStartElement elementName: String,
                    namespaceURI: String?, qualifiedName qName: String?,
                    attributes attributeDict: [String: String] = [:]) {
            let element = Element(name: elementName, attributes: attributeDict)
            if let parent = stack.last { parent.children.append(element) }
            else { roots.append(element) }
            stack.append(element)
        }
        func parser(_ parser: XMLParser, foundCharacters string: String) {
            stack.last?.characters += string
        }
        func parser(_ parser: XMLParser, didEndElement elementName: String,
                    namespaceURI: String?, qualifiedName qName: String?) {
            stack.removeLast()
        }
    }
}
