import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import XCTest
@testable import PinkhaKit

/// Exercises the original DOCX exporter, not an alternate XML writer.
/// Property order is the WordprocessingML sequence in Microsoft Open-XML-SDK
/// 431ab05cf160248cc3885a4a766026d4f8243792. These component assertions do not
/// qualify Word rendering, the original App capture, or PDF/device behavior.
final class PinkhaDOCXPropertyOrderingTests: XCTestCase {
    func testSectionPropertiesKeepOriginalPageAndFootnoteValuesInSchemaOrder() throws {
        let value = snapshot([.init(id: "body", text: try .init(text: "מקור complete"))])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let body = try only(document.descendants("w:body"))
        let section = try only(body.children.filter { $0.name == "w:sectPr" })
        XCTAssertEqual(body.children.last?.name, "w:sectPr")
        XCTAssertEqual(section.children.map(\.name), ["w:footnotePr", "w:pgSz", "w:pgMar"])
        let footnotes = try child("w:footnotePr", section)
        XCTAssertEqual(footnotes.children.map(\.name), ["w:numFmt", "w:numRestart"])
        XCTAssertEqual(try child("w:numFmt", footnotes).attributes, ["w:val": "decimal"])
        XCTAssertEqual(try child("w:numRestart", footnotes).attributes, ["w:val": "continuous"])
        XCTAssertEqual(try child("w:pgSz", section).attributes,
                       ["w:w": "11906", "w:h": "16838"])
        XCTAssertEqual(try child("w:pgMar", section).attributes,
                       ["w:top": "1134", "w:right": "1134", "w:bottom": "1134",
                        "w:left": "1134", "w:header": "567", "w:footer": "567"])
        XCTAssertEqual(document.visibleText, "מקור complete")
        XCTAssertEqual(Set(parts.keys), Set([
            "[Content_Types].xml", "_rels/.rels", "word/document.xml",
            "word/_rels/document.xml.rels", "word/footnotes.xml",
            "word/_rels/footnotes.xml.rels", "word/styles.xml", "word/settings.xml",
            "word/numbering.xml", "customXml/item1.xml"
        ]))
        try assertAllPropertySequences(document)
    }

    func testEveryNativeHeadingLevelPlacesOutlineAfterBidiIndentationAndAlignment() throws {
        let blocks = try (1...6).map { level in
            PinkhaAuthoringBlock(id: "heading-\(level)",
                text: try .init(text: "כותרת \(level) עִיּוּן"),
                style: .heading(level), direction: .rightToLeft,
                indentationLevel: 1, indentationPoints: 12)
        }
        let value = snapshot(blocks)
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, 6)
        for (index, paragraph) in paragraphs.enumerated() {
            let level = index + 1
            XCTAssertEqual(paragraph.visibleText, blocks[index].text.text)
            let properties = try child("w:pPr", paragraph)
            XCTAssertEqual(properties.children.map(\.name),
                           ["w:pStyle", "w:keepNext", "w:bidi", "w:ind", "w:jc", "w:outlineLvl"])
            XCTAssertEqual(try child("w:pStyle", properties).attributes, ["w:val": "Heading\(level)"])
            XCTAssertEqual(try child("w:keepNext", properties).attributes, [:])
            XCTAssertEqual(try child("w:bidi", properties).attributes, [:])
            XCTAssertEqual(try child("w:ind", properties).attributes, ["w:start": "240"])
            XCTAssertEqual(try child("w:jc", properties).attributes, ["w:val": "right"])
            XCTAssertEqual(try child("w:outlineLvl", properties).attributes, ["w:val": "\(index)"])
        }
        try assertAllPropertySequences(document)
        XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) },
                       blocks.map { Data($0.text.text.utf8) })
    }

    func testExplicitHeadingAlignmentRemainsIndependentOfBaseDirection() throws {
        let alignments: [(PinkhaAuthoringAlignment, String)] = [
            (.automatic, "left"), (.left, "left"), (.center, "center"),
            (.right, "right"), (.justified, "both")
        ]
        let blocks = try alignments.enumerated().map { index, pair in
            PinkhaAuthoringBlock(id: "alignment-\(index)",
                text: try .init(text: "Heading \(index)"),
                style: .heading(3), direction: .leftToRight, alignment: pair.0)
        }
        let document = try parse(part("word/document.xml", PinkhaDOCXExport.parts(for: snapshot(blocks))))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, alignments.count)
        for (index, paragraph) in paragraphs.enumerated() {
            let properties = try child("w:pPr", paragraph)
            XCTAssertEqual(properties.children.map(\.name),
                           ["w:pStyle", "w:keepNext", "w:jc", "w:outlineLvl"])
            XCTAssertEqual(try child("w:jc", properties).attributes, ["w:val": alignments[index].1])
            XCTAssertEqual(try child("w:outlineLvl", properties).attributes, ["w:val": "2"])
            XCTAssertEqual(paragraph.visibleText, blocks[index].text.text)
            XCTAssertTrue(properties.children.filter { $0.name == "w:bidi" || $0.name == "w:ind" }.isEmpty)
        }
        try assertAllPropertySequences(document)
    }

    func testEveryOriginalInlineTraitCombinationRetainsPresenceColorAndCompleteText() throws {
        let color = PinkhaAuthoringTextColor(red: 20, green: 30, blue: 40)
        var blocks: [PinkhaAuthoringBlock] = []
        var expectations: [(PinkhaAuthoringInlineStyle, Bool, Bool, String)] = []
        for mask in 0..<32 {
            for hebrew in [false, true] {
                for colored in [false, true] {
                    let text = "STYLE-\(mask)-\(hebrew)-\(colored) " + (hebrew ? "עִיּוּן" : "original")
                    let styles = PinkhaAuthoringInlineStyle(rawValue: mask)
                    blocks.append(.init(id: "combination-\(blocks.count)", text: try .init(text: text),
                        inlineStyles: [.init(range: NSRange(location: 0, length: (text as NSString).length),
                                             styles: styles, textColor: colored ? color : nil)],
                        direction: hebrew ? .rightToLeft : .leftToRight))
                    expectations.append((styles, colored, hebrew, text))
                }
            }
        }
        let value = snapshot(blocks)
        let document = try parse(part("word/document.xml", PinkhaDOCXExport.parts(for: value)))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, 128)
        for (index, paragraph) in paragraphs.enumerated() {
            let expected = expectations[index]
            let run = try only(paragraph.descendants("w:r"))
            let properties = run.children.filter { $0.name == "w:rPr" }
            let names = expectedRunProperties(expected.0, colored: expected.1, hebrew: expected.2, rtl: false)
            XCTAssertEqual(properties.count, names.isEmpty ? 0 : 1)
            XCTAssertEqual(properties.first?.children.map(\.name) ?? [], names, expected.3)
            XCTAssertEqual(Data(paragraph.visibleText.utf8), Data(expected.3.utf8))
            if expected.0.contains(.code) {
                XCTAssertEqual(try child("w:rFonts", XCTUnwrap(properties.first)).attributes,
                               ["w:ascii": "Courier New", "w:hAnsi": "Courier New", "w:cs": "Courier New"])
            }
            if expected.1 {
                XCTAssertEqual(try child("w:color", XCTUnwrap(properties.first)).attributes, ["w:val": "141E28"])
            }
            if expected.0.contains(.underline) {
                XCTAssertEqual(try child("w:u", XCTUnwrap(properties.first)).attributes, ["w:val": "single"])
            }
            if expected.2 {
                XCTAssertEqual(try child("w:lang", XCTUnwrap(properties.first)).attributes, ["w:bidi": "he-IL"])
            }
        }
        try assertAllPropertySequences(document)
        XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) },
                       expectations.map { Data($0.3.utf8) })
    }

    func testCombinedHebrewFormattingKeepsUnicodeTabsLineBreaksAndExactRGB() throws {
        let text = "עִיּוּן &<>\"' e\u{0301} 🙂\tמקור\r\nשורה שנייה"
        let color = PinkhaAuthoringTextColor(red: 17, green: 34, blue: 51)
        let value = snapshot([.init(id: "formatted", text: try .init(text: text),
            inlineStyles: [.init(range: NSRange(location: 0, length: (text as NSString).length),
                                 styles: [.bold, .italic, .underline, .strikethrough, .code],
                                 textColor: color)],
            direction: .rightToLeft)])
        let document = try parse(part("word/document.xml", PinkhaDOCXExport.parts(for: value)))
        let run = try only(document.descendants("w:r"))
        let properties = try child("w:rPr", run)
        XCTAssertEqual(properties.children.map(\.name),
                       ["w:rFonts", "w:b", "w:bCs", "w:i", "w:iCs",
                        "w:strike", "w:color", "w:u", "w:lang"])
        XCTAssertEqual(try child("w:color", properties).attributes, ["w:val": "112233"])
        XCTAssertTrue(properties.children.filter { $0.name == "w:rtl" }.isEmpty)
        XCTAssertEqual(try child("w:lang", properties).attributes, ["w:bidi": "he-IL"])
        XCTAssertEqual(run.descendants("w:tab").count, 1)
        XCTAssertEqual(run.descendants("w:br").count, 1)
        XCTAssertEqual(run.descendants("w:t").map { $0.attributes["xml:space"] }, ["preserve", "preserve", "preserve"])
        XCTAssertEqual(Data(document.visibleText.utf8), Data(text.utf8))
        XCTAssertEqual(Data(value.blocks[0].text.text.utf8), Data(text.utf8))
        try assertAllPropertySequences(document)
    }

    func testOverlappingOriginalMarksKeepRunBoundariesHyperlinksAndColorPrecedence() throws {
        let text = "ABאבCD"
        let target = try XCTUnwrap(URL(string: "https://example.org/original?x=1&y=2"))
        let baseColor = PinkhaAuthoringTextColor(red: 17, green: 34, blue: 51)
        let innerColor = PinkhaAuthoringTextColor(red: 170, green: 187, blue: 204)
        let value = snapshot([.init(id: "overlap", text: try .init(text: text),
            inlineStyles: [
                .init(range: NSRange(location: 0, length: 6), styles: [.bold, .code]),
                .init(range: NSRange(location: 1, length: 4), styles: [.underline, .strikethrough], link: target),
                .init(range: NSRange(location: 2, length: 2), styles: [.italic], textColor: innerColor)
            ], direction: .rightToLeft, textColor: baseColor)])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let runs = document.descendants("w:r")
        XCTAssertEqual(runs.map(\.visibleText), ["A", "B", "אב", "C", "D"])
        let expected = [
            ["w:rFonts", "w:b", "w:bCs", "w:color"],
            ["w:rFonts", "w:b", "w:bCs", "w:strike", "w:color", "w:u"],
            ["w:rFonts", "w:b", "w:bCs", "w:i", "w:iCs", "w:strike", "w:color", "w:u", "w:rtl", "w:lang"],
            ["w:rFonts", "w:b", "w:bCs", "w:strike", "w:color", "w:u"],
            ["w:rFonts", "w:b", "w:bCs", "w:color"]
        ]
        XCTAssertEqual(try runs.map { try child("w:rPr", $0).children.map(\.name) }, expected)
        XCTAssertEqual(try runs.map { try child("w:color", child("w:rPr", $0)).attributes["w:val"] },
                       ["112233", "112233", "AABBCC", "112233", "112233"])
        let hyperlinks = document.descendants("w:hyperlink")
        XCTAssertEqual(hyperlinks.map(\.visibleText), ["B", "אב", "C"])
        XCTAssertEqual(hyperlinks.map { $0.attributes["r:id"] }, ["link1", "link1", "link1"])
        for path in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
            let rels = try parse(part(path, parts)).descendants("Relationship")
                .filter { $0.attributes["Type"]?.hasSuffix("/hyperlink") == true }
            let link = try only(rels)
            XCTAssertEqual(link.attributes["Id"], "link1")
            XCTAssertEqual(link.attributes["Target"], target.absoluteString)
            XCTAssertEqual(link.attributes["TargetMode"], "External")
        }
        XCTAssertEqual(document.visibleText, text)
        XCTAssertEqual(value.blocks[0].inlineStyles.count, 3)
        try assertAllPropertySequences(document)
    }

    func testRealFootnoteHeadingAndReferenceKeepOriginalNumbersContentAndColor() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let sourceText = "ANCHOR מקור"
        let captured = try PinkhaSemanticText(text: sourceText)
            .capturing(anchor, range: NSRange(location: 0, length: 6)).after
        let color = PinkhaAuthoringTextColor(red: 18, green: 52, blue: 86)
        let noteText = "NOTE עִיּוּן"
        let value = snapshot([
            .init(id: "source", text: captured, inlineStyles: [
                .init(range: NSRange(location: 0, length: 6), styles: [.bold, .underline, .code])
            ], direction: .rightToLeft, textColor: color),
            .init(id: "note", text: try .init(text: noteText), style: .heading(2),
                  inlineStyles: [.init(range: NSRange(location: 0, length: (noteText as NSString).length),
                                       styles: [.italic, .strikethrough, .code])],
                  children: ["note-child"], direction: .rightToLeft,
                  indentationLevel: 2, indentationPoints: 36,
                  footnoteAnchor: anchor, textColor: color),
            .init(id: "note-child", text: try .init(text: "NOTECHILD complete"),
                  direction: .rightToLeft, indentationLevel: 3, indentationPoints: 48)
        ])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let footnotes = try parse(part("word/footnotes.xml", parts))
        let note = try only(footnotes.children.filter { $0.name == "w:footnote" && $0.attributes["w:id"] == "1" })
        let heading = try only(note.descendants("w:p").filter { $0.visibleText.contains(noteText) })
        let properties = try child("w:pPr", heading)
        XCTAssertEqual(properties.children.map(\.name),
                       ["w:pStyle", "w:keepNext", "w:bidi", "w:jc", "w:outlineLvl"])
        XCTAssertEqual(try child("w:pStyle", properties).attributes, ["w:val": "Heading2"])
        XCTAssertEqual(try child("w:outlineLvl", properties).attributes, ["w:val": "1"])
        let referenceRun = try only(document.descendants("w:r").filter { !$0.descendants("w:footnoteReference").isEmpty })
        let referenceProperties = try child("w:rPr", referenceRun)
        XCTAssertEqual(referenceProperties.children.map(\.name), ["w:rStyle", "w:color"])
        XCTAssertEqual(try child("w:color", referenceProperties).attributes, ["w:val": "123456"])
        XCTAssertEqual(try only(document.descendants("w:footnoteReference")).attributes, ["w:id": "1"])
        XCTAssertEqual(note.descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(document.visibleText, sourceText)
        XCTAssertTrue(note.visibleText.contains(noteText))
        XCTAssertTrue(note.visibleText.hasSuffix("NOTECHILD complete"))
        let childParagraph = try only(note.descendants("w:p").filter { $0.visibleText == "NOTECHILD complete" })
        XCTAssertEqual(try child("w:ind", child("w:pPr", childParagraph)).attributes, ["w:start": "240"])
        XCTAssertEqual(try parse(part("customXml/item1.xml", parts)).children.map { $0.attributes["id"] },
                       ["source", "note", "note-child"])
        XCTAssertEqual(value.blocks[0].text, captured)
        try assertAllPropertySequences(document)
        try assertAllPropertySequences(footnotes)
    }

    func testNativeTableCellsRetainOriginalGeometryHeaderAndFormattedContent() throws {
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"],
            rows: [.init(id: "row", isHeader: true, cellBlockIDs: ["left-cell", "right-cell"])])
        let color = PinkhaAuthoringTextColor(red: 20, green: 30, blue: 40)
        let leftText = "TABLELEFT עִיּוּן"
        let value = snapshot([
            .init(id: "table", text: try .init(text: ""), children: table.materializedCellBlockIDs,
                  direction: .rightToLeft, table: table),
            .init(id: "left-cell", text: try .init(text: leftText),
                  inlineStyles: [.init(range: NSRange(location: 0, length: (leftText as NSString).length),
                                       styles: [.bold, .underline, .strikethrough, .code])],
                  direction: .rightToLeft, textColor: color),
            .init(id: "right-cell", text: try .init(text: "TABLERIGHT"), direction: .leftToRight),
            .init(id: "tail", text: try .init(text: "DOCUMENTEND"))
        ])
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try parse(part("word/document.xml", parts))
        let actualTable = try only(document.descendants("w:tbl"))
        let cells = actualTable.descendants("w:tc")
        XCTAssertEqual(cells.count, 2)
        XCTAssertEqual(cells.map(\.visibleText), [leftText, "TABLERIGHT"])
        XCTAssertEqual(actualTable.descendants("w:gridCol").count, 2)
        XCTAssertEqual(actualTable.descendants("w:tblHeader").count, 1)
        XCTAssertEqual(try cells.map { try child("w:shd", child("w:tcPr", $0)).attributes["w:fill"] },
                       ["ECEFF1", "ECEFF1"])
        let widths = try cells.map { try child("w:tcW", child("w:tcPr", $0)).attributes }
        XCTAssertTrue(widths.allSatisfy { $0["w:type"] == "dxa" })
        XCTAssertEqual(widths.compactMap { Int($0["w:w"] ?? "") }.reduce(0, +), 11906 - 1134 - 1134)
        XCTAssertEqual(document.visibleText, leftText + "TABLERIGHT" + "DOCUMENTEND")
        XCTAssertEqual(try parse(part("customXml/item1.xml", parts)).children.map { $0.attributes["id"] },
                       value.blocks.map(\.id))
        XCTAssertTrue(document.descendants("w:outlineLvl").isEmpty)
        try assertAllPropertySequences(document)
    }

    func testExistingNonheadingCalloutListsAndCheckboxKeepTheirOriginalProperties() throws {
        let color = PinkhaAuthoringTextColor(red: 20, green: 30, blue: 40)
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "title", text: try .init(text: "TITLE"), style: .title, direction: .leftToRight),
            .init(id: "quote", text: try .init(text: "QUOTE מקור"), style: .quote,
                  direction: .rightToLeft, indentationLevel: 1, indentationPoints: 12),
            .init(id: "code", text: try .init(text: "CODE original"), style: .code, direction: .leftToRight),
            .init(id: "bullet", text: try .init(text: "BULLET"), style: .bullet, direction: .rightToLeft),
            .init(id: "numbered", text: try .init(text: "NUMBERED"), style: .numbered(7), direction: .rightToLeft),
            .init(id: "checkbox", text: try .init(text: "CHECKBOX"), style: .checkbox(true), direction: .rightToLeft),
            .init(id: "callout", text: try .init(text: "CALLOUT מקור"), direction: .rightToLeft,
                  indentationLevel: 1, indentationPoints: 12, textColor: color,
                  callout: .init(icon: .emoji("📝"), backgroundColor: color)),
            .init(id: "divider", text: try .init(text: ""), style: .divider),
            .init(id: "tail", text: try .init(text: "DOCUMENTEND"), direction: .leftToRight)
        ]
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        let document = try parse(part("word/document.xml", parts))
        XCTAssertTrue(document.descendants("w:outlineLvl").isEmpty)
        let callout = try only(document.descendants("w:p").filter { $0.visibleText == "📝 CALLOUT מקור" })
        let calloutProperties = try child("w:pPr", callout)
        XCTAssertEqual(calloutProperties.children.map(\.name), ["w:shd", "w:bidi", "w:ind", "w:jc"])
        XCTAssertEqual(try child("w:shd", calloutProperties).attributes,
                       ["w:val": "clear", "w:color": "auto", "w:fill": "141E28"])
        XCTAssertEqual(callout.descendants("w:r").map(\.visibleText), ["📝 ", "CALLOUT מקור"])
        XCTAssertEqual(document.descendants("w:numPr").count, 2)
        XCTAssertEqual(document.descendants("w14:checked").map { $0.attributes["w14:val"] }, ["1"])
        XCTAssertEqual(document.descendants("w:bottom").count, 1)
        for text in ["TITLE", "QUOTE מקור", "CODE original", "BULLET", "NUMBERED", "☑ CHECKBOX", "DOCUMENTEND"] {
            XCTAssertTrue(document.visibleText.contains(text), text)
        }
        let numbering = try parse(part("word/numbering.xml", parts))
        XCTAssertTrue(numbering.descendants("w:startOverride").contains { $0.attributes["w:val"] == "7" })
        let provenance = try parse(part("customXml/item1.xml", parts))
        XCTAssertEqual(provenance.children.map { $0.attributes["id"] }, blocks.map(\.id))
        XCTAssertEqual(try only(provenance.descendants("callout")).attributes,
                       ["iconKind": "emoji", "iconText": "📝", "backgroundRGB": "141E28"])
        try assertAllPropertySequences(document)
    }

    func testInvalidOriginalHeadingLevelsStillRefuseTheWholeExport() throws {
        for level in [0, 7] {
            let value = snapshot([
                .init(id: "before", text: try .init(text: "VALID BEFORE")),
                .init(id: "bad", text: try .init(text: "INVALID HEADING"), style: .heading(level)),
                .init(id: "after", text: try .init(text: "VALID AFTER"))
            ])
            XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: value)) { error in
                XCTAssertEqual(error as? PinkhaDocumentExportError, .invalidSnapshot)
            }
            XCTAssertEqual(value.blocks.map { $0.text.text }, ["VALID BEFORE", "INVALID HEADING", "VALID AFTER"])
        }
    }

    private static let paragraphPropertyOrder = [
        "w:pStyle", "w:keepNext", "w:keepLines", "w:pageBreakBefore", "w:framePr",
        "w:widowControl", "w:numPr", "w:suppressLineNumbers", "w:pBdr", "w:shd",
        "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
        "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
        "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
        "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
        "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange"
    ]
    private static let runPropertyOrder = [
        "w:rStyle", "w:rFonts", "w:b", "w:bCs", "w:i", "w:iCs", "w:caps", "w:smallCaps",
        "w:strike", "w:dstrike", "w:outline", "w:shadow", "w:emboss", "w:imprint",
        "w:noProof", "w:snapToGrid", "w:vanish", "w:webHidden", "w:color", "w:spacing",
        "w:w", "w:kern", "w:position", "w:sz", "w:szCs", "w:highlight", "w:u",
        "w:effect", "w:bdr", "w:shd", "w:fitText", "w:vertAlign", "w:rtl", "w:cs",
        "w:em", "w:lang", "w:eastAsianLayout", "w:specVanish", "w:rPrChange"
    ]

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he-IL", blocks: blocks)
    }

    private func expectedRunProperties(_ styles: PinkhaAuthoringInlineStyle,
                                       colored: Bool, hebrew: Bool, rtl: Bool) -> [String] {
        let present: [String: Bool] = [
            "w:rFonts": styles.contains(.code), "w:b": styles.contains(.bold),
            "w:bCs": styles.contains(.bold), "w:i": styles.contains(.italic),
            "w:iCs": styles.contains(.italic), "w:strike": styles.contains(.strikethrough),
            "w:color": colored, "w:u": styles.contains(.underline), "w:rtl": rtl, "w:lang": hebrew
        ]
        return Self.runPropertyOrder.filter { present[$0] == true }
    }

    private func assertAllPropertySequences(_ root: Element,
                                            file: StaticString = #filePath, line: UInt = #line) throws {
        for node in root.descendants("w:pPr") {
            assertOrdered(node, against: Self.paragraphPropertyOrder, file: file, line: line)
        }
        for node in root.descendants("w:rPr") {
            assertOrdered(node, against: Self.runPropertyOrder, file: file, line: line)
        }
        for node in root.descendants("w:sectPr") {
            assertOrdered(node, against: ["w:footnotePr", "w:pgSz", "w:pgMar"], file: file, line: line)
        }
    }

    private func assertOrdered(_ node: Element, against sequence: [String],
                               file: StaticString = #filePath, line: UInt = #line) {
        let names = node.children.map(\.name)
        XCTAssertEqual(Set(names).count, names.count, "\(node.name) duplicate properties", file: file, line: line)
        var previous = -1
        for name in names {
            guard let index = sequence.firstIndex(of: name) else {
                XCTFail("Unexpected \(node.name) child \(name)", file: file, line: line)
                continue
            }
            XCTAssertGreaterThan(index, previous, "\(node.name): \(names)", file: file, line: line)
            previous = index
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
            throw parser.parserError ?? NSError(domain: "PinkhaDOCXPropertyOrderingTests.XML", code: 1)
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
