import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
#if canImport(CoreGraphics) && canImport(ImageIO)
import CoreGraphics
import ImageIO
#endif
import XCTest
@testable import PinkhaKit

/// Genuine component coverage of the original exporter and native snapshot.
/// The original editor uses bodyRegular plus a two-point accent100 marker.
/// Word border joining, wrapping and visual parity still require Word acceptance.
final class PinkhaDOCXQuotePresentationTests: XCTestCase {
    func testQuoteStyleDoesNotInventItalicWhileExplicitRunsRemainItalic() throws {
        let text = "Plain רגיל / marked נטוי"
        let marked = (text as NSString).range(of: "marked נטוי")
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "quote", text: try .init(text: text), style: .quote,
                  inlineStyles: [.init(range: marked, styles: .italic)], direction: .rightToLeft),
            .init(id: "plain", text: try .init(text: text),
                  inlineStyles: [.init(range: marked, styles: .italic)], direction: .rightToLeft)
        ]
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        let styles = try parse(part("word/styles.xml", parts))
        let quoteStyle = try only(styles.children.filter { $0.attributes["w:styleId"] == "Quote" })
        XCTAssertEqual(quoteStyle.attributes, ["w:type": "paragraph", "w:styleId": "Quote"])
        XCTAssertEqual(quoteStyle.children.map(\.name), ["w:name", "w:basedOn", "w:pPr"])
        XCTAssertEqual(try child("w:name", quoteStyle).attributes, ["w:val": "Quote"])
        XCTAssertEqual(try child("w:basedOn", quoteStyle).attributes, ["w:val": "Normal"])
        XCTAssertEqual(try child("w:ind", child("w:pPr", quoteStyle)).attributes,
                       ["w:left": "360", "w:right": "360"])
        let defaults = try child("w:docDefaults", styles)
        let normal = try only(styles.children.filter { $0.attributes["w:styleId"] == "Normal" })
        for node in [quoteStyle, defaults, normal] {
            XCTAssertTrue(node.descendants("w:i").isEmpty)
            XCTAssertTrue(node.descendants("w:iCs").isEmpty)
        }
        let document = try parse(part("word/document.xml", parts))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, 2)
        let quote = try XCTUnwrap(paragraphs.first)
        let plain = try XCTUnwrap(paragraphs.last)
        try assertQuote(quote, rtl: true)
        XCTAssertEqual(quote.descendants("w:r").map(\.visibleText), ["Plain רגיל / ", "marked נטוי"])
        XCTAssertEqual(quote.descendants("w:r").map(\.treeValue), plain.descendants("w:r").map(\.treeValue))
        for (index, run) in quote.descendants("w:r").enumerated() {
            XCTAssertEqual(run.descendants("w:i").count, index == 1 ? 1 : 0)
            XCTAssertEqual(run.descendants("w:iCs").count, index == 1 ? 1 : 0)
        }
        XCTAssertEqual(Data(document.visibleText.utf8), Data((text + text).utf8))
        XCTAssertEqual(blocks[0].inlineStyles, [.init(range: marked, styles: .italic)])
    }

    func testPhysicalQuoteBorderFollowsOriginalResolvedParagraphDirection() throws {
        let alignments: [(PinkhaAuthoringAlignment, String?)] = [
            (.automatic, nil), (.left, "left"), (.center, "center"),
            (.right, "right"), (.justified, "both")
        ]
        for locale in ["he-IL", "en-US"] {
            let directions: [(PinkhaAuthoringDirection, Bool)] = [
                (.automatic, locale == "he-IL"), (.rightToLeft, true), (.leftToRight, false)
            ]
            for (direction, rtl) in directions {
                for (alignment, aligned) in alignments {
                    // Content and explicit alignment must not select the physical side.
                    let text = rtl ? "English first, מקור" : "מקור עִיּוּן first"
                    let block = PinkhaAuthoringBlock(id: "quote", text: try .init(text: text),
                        style: .quote, direction: direction, alignment: alignment)
                    let document = try parse(part("word/document.xml",
                        PinkhaDOCXExport.parts(for: snapshot([block], locale: locale))))
                    let paragraph = try only(document.descendants("w:p"))
                    try assertQuote(paragraph, rtl: rtl)
                    let properties = try child("w:pPr", paragraph)
                    XCTAssertEqual(properties.children.map(\.name),
                                   ["w:pStyle", "w:pBdr"] + (rtl ? ["w:bidi"] : []) + ["w:jc"])
                    XCTAssertEqual(try child("w:jc", properties).attributes,
                                   ["w:val": aligned ?? (rtl ? "right" : "left")])
                    XCTAssertEqual(Data(paragraph.visibleText.utf8), Data(text.utf8))
                    XCTAssertTrue(paragraph.descendants("w:i").isEmpty)
                    XCTAssertTrue(paragraph.descendants("w:iCs").isEmpty)
                }
            }
        }
    }

    func testNativeAccentAndTwoPointBarPreserveInheritedAndNestedIndents() throws {
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "flat", text: try .init(text: "FLAT"), style: .quote,
                  direction: .leftToRight),
            .init(id: "nested", text: try .init(text: "NESTED"), style: .quote,
                  children: ["deeper"], direction: .rightToLeft,
                  indentationLevel: 1, indentationPoints: 12),
            .init(id: "deeper", text: try .init(text: "DEEPER"), style: .quote,
                  direction: .leftToRight, indentationLevel: 2, indentationPoints: 36)
        ]
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        let document = try parse(part("word/document.xml", parts))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.map(\.visibleText), ["FLAT", "NESTED", "DEEPER"])
        for (index, paragraph) in paragraphs.enumerated() {
            try assertQuote(paragraph, rtl: index == 1)
            let properties = try child("w:pPr", paragraph)
            if index == 0 {
                XCTAssertTrue(properties.children.filter { $0.name == "w:ind" }.isEmpty)
            } else {
                XCTAssertEqual(try child("w:ind", properties).attributes,
                               ["w:start": index == 1 ? "600" : "1080", "w:end": "360"])
                XCTAssertEqual(properties.children.map(\.name),
                               ["w:pStyle", "w:pBdr"] + (index == 1 ? ["w:bidi"] : []) + ["w:ind", "w:jc"])
            }
        }
        let styles = try parse(part("word/styles.xml", parts))
        let quote = try only(styles.children.filter { $0.attributes["w:styleId"] == "Quote" })
        XCTAssertEqual(try child("w:ind", child("w:pPr", quote)).attributes,
                       ["w:left": "360", "w:right": "360"])
        XCTAssertEqual(blocks.map(\.indentationLevel), [0, 1, 2])
        XCTAssertEqual(blocks.map(\.indentationPoints), [0, 12, 36])
        XCTAssertEqual(try parse(part("customXml/item1.xml", parts)).children.map { $0.attributes["id"] },
                       blocks.map(\.id))
    }

    func testRichQuotedContentRetainsExactStylesColorsLinksAndUTF16Boundaries() throws {
        let text = "A🙂אבCD"
        let linkRange = (text as NSString).range(of: "🙂אב")
        let innerRange = (text as NSString).range(of: "אב")
        XCTAssertEqual(linkRange, NSRange(location: 1, length: 4))
        XCTAssertEqual(innerRange, NSRange(location: 3, length: 2))
        let url = try XCTUnwrap(URL(string: "https://example.org/original?x=1&y=2"))
        let base = PinkhaAuthoringTextColor(red: 17, green: 34, blue: 51)
        let inner = PinkhaAuthoringTextColor(red: 170, green: 187, blue: 204)
        let spans: [PinkhaAuthoringSpan] = [
            .init(range: NSRange(location: 0, length: (text as NSString).length), styles: [.bold, .code]),
            .init(range: linkRange, styles: [.underline, .strikethrough], link: url),
            .init(range: innerRange, styles: .italic, textColor: inner)
        ]
        let block = PinkhaAuthoringBlock(id: "rich-quote", text: try .init(text: text),
            style: .quote, inlineStyles: spans, direction: .rightToLeft, textColor: base)
        let parts = try PinkhaDOCXExport.parts(for: snapshot([block]))
        let document = try parse(part("word/document.xml", parts))
        let paragraph = try only(document.descendants("w:p"))
        try assertQuote(paragraph, rtl: true)
        let runs = paragraph.descendants("w:r")
        XCTAssertEqual(runs.map(\.visibleText), ["A", "🙂", "אב", "CD"])
        let expected = [
            ["w:rFonts", "w:b", "w:bCs", "w:color"],
            ["w:rFonts", "w:b", "w:bCs", "w:strike", "w:color", "w:u"],
            ["w:rFonts", "w:b", "w:bCs", "w:i", "w:iCs", "w:strike", "w:color", "w:u", "w:rtl", "w:lang"],
            ["w:rFonts", "w:b", "w:bCs", "w:color"]
        ]
        XCTAssertEqual(try runs.map { try child("w:rPr", $0).children.map(\.name) }, expected)
        XCTAssertEqual(try runs.map { try child("w:color", child("w:rPr", $0)).attributes["w:val"] },
                       ["112233", "112233", "AABBCC", "112233"])
        for run in runs {
            XCTAssertEqual(try child("w:rFonts", child("w:rPr", run)).attributes,
                           ["w:ascii": "Courier New", "w:hAnsi": "Courier New", "w:cs": "Courier New"])
        }
        XCTAssertEqual(paragraph.descendants("w:hyperlink").map(\.visibleText), ["🙂", "אב"])
        XCTAssertEqual(paragraph.descendants("w:hyperlink").map { $0.attributes["r:id"] }, ["link1", "link1"])
        for path in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
            let rel = try only(parse(part(path, parts)).descendants("Relationship")
                .filter { $0.attributes["Type"]?.hasSuffix("/hyperlink") == true })
            XCTAssertEqual(rel.attributes,
                           ["Id": "link1", "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                            "Target": url.absoluteString, "TargetMode": "External"])
        }
        XCTAssertEqual(Data(paragraph.visibleText.utf8), Data(text.utf8))
        XCTAssertEqual(block.inlineStyles, spans)
        XCTAssertEqual(block.textColor, base)
    }

    func testQuotedFootnoteBodiesRetainRealMarkersOrderAndFullOriginalContent() throws {
        let first = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: XCTUnwrap(UUID(uuidString: "11111111-1111-4111-8111-111111111111")))
        let second = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: XCTUnwrap(UUID(uuidString: "22222222-2222-4222-8222-222222222222")))
        let text = "FIRST אב SECOND complete"
        let captured = try PinkhaSemanticText(text: text)
            .capturing(first, range: (text as NSString).range(of: "FIRST")).after
            .capturing(second, range: (text as NSString).range(of: "SECOND")).after
        let note1 = "הערה ראשונה complete"
        let note2 = "Second note עִיּוּן"
        let color = PinkhaAuthoringTextColor(red: 17, green: 34, blue: 51)
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "body", text: captured, style: .quote, direction: .rightToLeft, textColor: color),
            .init(id: "first-note", text: try .init(text: note1), style: .quote,
                  children: ["first-child"], direction: .rightToLeft,
                  indentationLevel: 3, indentationPoints: 60, footnoteAnchor: first),
            .init(id: "first-child", text: try .init(text: "CHILD אב"), style: .quote,
                  direction: .leftToRight, indentationLevel: 4, indentationPoints: 84),
            .init(id: "second-note", text: try .init(text: note2), style: .quote,
                  inlineStyles: [.init(range: NSRange(location: 0, length: (note2 as NSString).length), styles: .italic)],
                  direction: .leftToRight, footnoteAnchor: second)
        ]
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        let document = try parse(part("word/document.xml", parts))
        let body = try only(document.descendants("w:p"))
        try assertQuote(body, rtl: true)
        XCTAssertEqual(Data(body.visibleText.utf8), Data(text.utf8))
        XCTAssertEqual(body.descendants("w:footnoteReference").map { $0.attributes["w:id"] }, ["1", "2"])
        let references = body.descendants("w:r").filter { !$0.descendants("w:footnoteReference").isEmpty }
        XCTAssertEqual(references.count, 2)
        for reference in references {
            XCTAssertEqual(try child("w:rPr", reference).children.map(\.name), ["w:rStyle", "w:color"])
            XCTAssertEqual(try child("w:color", child("w:rPr", reference)).attributes, ["w:val": "112233"])
        }
        let footnotes = try parse(part("word/footnotes.xml", parts))
        XCTAssertEqual(footnotes.children.map { $0.attributes["w:id"] }, ["-1", "0", "1", "2"])
        let firstNote = try only(footnotes.children.filter { $0.attributes["w:id"] == "1" })
        let secondNote = try only(footnotes.children.filter { $0.attributes["w:id"] == "2" })
        let firstParagraphs = firstNote.descendants("w:p")
        XCTAssertEqual(firstParagraphs.map(\.visibleText), [" " + note1, "CHILD אב"])
        XCTAssertEqual(firstNote.descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(secondNote.descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(secondNote.visibleText, " " + note2)
        try assertQuote(XCTUnwrap(firstParagraphs.first), rtl: true)
        let childParagraph = try XCTUnwrap(firstParagraphs.last)
        try assertQuote(childParagraph, rtl: false)
        XCTAssertEqual(try child("w:ind", child("w:pPr", childParagraph)).attributes,
                       ["w:start": "840", "w:end": "360"])
        XCTAssertTrue(try child("w:pPr", XCTUnwrap(firstParagraphs.first))
            .children.filter { $0.name == "w:ind" }.isEmpty)
        try assertQuote(only(secondNote.descendants("w:p")), rtl: false)
        XCTAssertEqual(secondNote.descendants("w:i").count, 1)
        XCTAssertEqual(secondNote.descendants("w:iCs").count, 1)
        XCTAssertTrue(firstNote.descendants("w:i").isEmpty)
        XCTAssertEqual(footnotes.descendants("w:pBdr").count, 3)
        XCTAssertEqual(try parse(part("customXml/item1.xml", parts)).children.map { $0.attributes["id"] },
                       blocks.map(\.id))
        XCTAssertEqual(blocks[0].text, captured)
    }

    func testQuotesDoNotChangeNeighbouringNativeContentAndPackageProvenance() throws {
        let image = try nativeImage()
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"],
            rows: [.init(id: "header", isHeader: true, cellBlockIDs: ["cell-left", "cell-right"])])
        let item = TorahAssociationItem(id: "source", kind: .ref, role: .sourceQuote,
            providerID: "fixture-provider", externalID: "opaque-external", canonicalKey: "opaque:key:1",
            labelHe: "מקור Original e\u{0301} &<>", labelEn: "Original English",
            providerPayload: "{\"retained\":[1,\"מקור\",true],\"unknown\":{\"x\":\"&<>\"}}")
        let color = PinkhaAuthoringTextColor(red: 20, green: 30, blue: 40)
        func blocks(quoted: Bool) throws -> [PinkhaAuthoringBlock] {
            [
                .init(id: "heading", text: try .init(text: "HEADING"), style: .heading(2)),
                .init(id: "quote-first", text: try .init(text: "Quote one מקור"),
                      style: quoted ? .quote : .paragraph, direction: .rightToLeft, citations: [item]),
                .init(id: "checkbox", text: try .init(text: "CHECKBOX"), style: .checkbox(true)),
                .init(id: "table", text: try .init(text: ""), children: table.materializedCellBlockIDs, table: table),
                .init(id: "cell-left", text: try .init(text: "LEFT אב"), direction: .rightToLeft, textColor: color),
                .init(id: "cell-right", text: try .init(text: "RIGHT"), direction: .leftToRight),
                .init(id: "number-one", text: try .init(text: "NUMBER ONE"), style: .numbered(1)),
                .init(id: "quote-second", text: try .init(text: "Quote two אב"),
                      style: quoted ? .quote : .paragraph, direction: .leftToRight),
                .init(id: "number-two", text: try .init(text: "NUMBER TWO"), style: .numbered(2)),
                .init(id: "image-one", text: try .init(text: ""), image: image),
                .init(id: "image-two", text: try .init(text: ""), image: image),
                .init(id: "callout", text: try .init(text: "CALLOUT"), textColor: color,
                      callout: .init(icon: .emoji("📝"), backgroundColor: color)),
                .init(id: "divider", text: try .init(text: ""), style: .divider),
                .init(id: "tail", text: try .init(text: "DOCUMENT END"))
            ]
        }
        let value = snapshot(try blocks(quoted: true), title: "TITLE")
        let parts = try PinkhaDOCXExport.parts(for: value)
        let control = try PinkhaDOCXExport.parts(for: snapshot(blocks(quoted: false), title: "TITLE"))
        XCTAssertEqual(Set(parts.keys), Set(control.keys))
        for path in parts.keys where path != "word/document.xml" {
            XCTAssertEqual(try part(path, parts), try part(path, control), path)
        }
        var body = String(decoding: try part("word/document.xml", parts), as: UTF8.self)
        for edge in ["right", "left"] {
            let quoteProperties = "<w:pStyle w:val=\"Quote\"/><w:pBdr><w:\(edge) w:val=\"single\" w:sz=\"16\" w:space=\"15\" w:color=\"377AFF\"/></w:pBdr>"
            XCTAssertEqual(body.components(separatedBy: quoteProperties).count - 1, 1)
            body = body.replacingOccurrences(of: quoteProperties, with: "")
        }
        XCTAssertEqual(Data(body.utf8), try part("word/document.xml", control))
        let document = try parse(part("word/document.xml", parts))
        let quotes = document.descendants("w:p").filter {
            $0.descendants("w:pStyle").contains { $0.attributes["w:val"] == "Quote" }
        }
        XCTAssertEqual(quotes.count, 2)
        try assertQuote(XCTUnwrap(quotes.first), rtl: true)
        try assertQuote(XCTUnwrap(quotes.last), rtl: false)
        XCTAssertEqual(document.descendants("w:tbl").count, 1)
        XCTAssertEqual(document.descendants("w:tc").map(\.visibleText), ["LEFT אב", "RIGHT"])
        XCTAssertEqual(document.descendants("w:pBdr").flatMap { $0.descendants("w:bottom") }.count, 1)
        XCTAssertEqual(document.descendants("w14:checked").map { $0.attributes["w14:val"] }, ["1"])
        XCTAssertEqual(document.descendants("wp:docPr").map { $0.attributes["id"] }, ["1", "2"])
        XCTAssertEqual(document.descendants("a:blip").map { $0.attributes["r:embed"] }, ["image1", "image1"])
        XCTAssertEqual(try part("word/media/image1.png", parts), image.data)
        XCTAssertEqual(parts.keys.filter { $0.hasPrefix("word/media/") }.count, 1)
        let provenance = try parse(part("customXml/item1.xml", parts))
        XCTAssertEqual(provenance.children.map { $0.attributes["id"] }, value.blocks.map(\.id))
        XCTAssertEqual(provenance.descendants("image").map { $0.attributes["mediaPart"] },
                       ["word/media/image1.png", "word/media/image1.png"])
        let payload = try child("payload", only(provenance.descendants("source")))
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        let original = try encoder.encode(item)
        XCTAssertEqual(Data(payload.characters.utf8), original)
        XCTAssertEqual(try encoder.encode(JSONDecoder().decode(TorahAssociationItem.self,
            from: Data(payload.characters.utf8))), original)
        let label = TorahAssociationDisplayFormatter.label(for: item, locale: value.locale, style: value.citationStyle)
        XCTAssertEqual(label, item.labelHe)
        XCTAssertEqual(quotes.first?.visibleText, "Quote one מקור (" + item.labelHe + ")")
        let citationRun = try only(XCTUnwrap(quotes.first).descendants("w:r")
            .filter { $0.visibleText == " (" + item.labelHe + ")" })
        XCTAssertEqual(citationRun.descendants("w:i").count, 1)
        XCTAssertEqual(citationRun.descendants("w:iCs").count, 1)
        XCTAssertTrue(document.visibleText.hasPrefix("TITLEHEADING"))
        XCTAssertTrue(document.visibleText.hasSuffix("📝 CALLOUTDOCUMENT END"))
    }

    func testQuoteLineBreaksTabsControlsAndCombiningTextAreExact() throws {
        let texts = [
            "", " leading and trailing ", "\tA\tאב\t", "FIRST\r\nSECOND\rTHIRD\n",
            "עִיּוּן e\u{0301} 🙂 &<>\"'", "אב\u{2066}English\u{2069} \u{202E}123\u{202C}"
        ]
        for (index, text) in texts.enumerated() {
            let value = snapshot([.init(id: "quote-\(index)", text: try .init(text: text),
                                       style: .quote, direction: .rightToLeft)])
            let parts = try PinkhaDOCXExport.parts(for: value)
            let paragraph = try only(parse(part("word/document.xml", parts)).descendants("w:p"))
            try assertQuote(paragraph, rtl: true)
            XCTAssertEqual(Data(paragraph.visibleText.utf8), Data(text.utf8))
            XCTAssertEqual(paragraph.descendants("w:tab").count, text.filter { $0 == "\t" }.count)
            XCTAssertEqual(paragraph.descendants("w:br").count, text.unicodeScalars.filter { $0.value == 10 }.count)
            XCTAssertTrue(paragraph.descendants("w:t").allSatisfy { $0.attributes["xml:space"] == "preserve" })
            XCTAssertEqual(Data(value.blocks[0].text.text.utf8), Data(text.utf8))
        }
        for invalid in ["\u{0}", "\u{8}", "\u{B}", "\u{C}", "\u{FFFE}"] {
            let value = snapshot([.init(id: "invalid", text: try .init(text: "BEFORE" + invalid + "AFTER"),
                                       style: .quote)])
            XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: value)) { error in
                XCTAssertEqual(error as? PinkhaDocumentExportError, .invalidSnapshot)
            }
        }
        let emoji = "🙂"
        let invalidRange = snapshot([.init(id: "bad-range", text: try .init(text: emoji), style: .quote,
            inlineStyles: [.init(range: NSRange(location: 1, length: 1), styles: .italic)])])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: invalidRange))
        let badLink = try XCTUnwrap(URL(string: "ftp://example.org/original"))
        let invalidLink = snapshot([.init(id: "bad-link", text: try .init(text: "QUOTE"), style: .quote,
            inlineStyles: [.init(range: NSRange(location: 0, length: 5), link: badLink)])])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: invalidLink)) { error in
            XCTAssertEqual(error as? PinkhaDocumentExportError, .unsupportedLink)
        }
    }

    func testLongQuotedDocumentPreservesEveryOccurrenceAndBoundary() throws {
        let count = 512
        let blocks = try (0..<count).map { index in
            let text = "Quote \(index) — מקור עִיּוּן English 🙂 e\u{0301}\tEND\r\n"
            let spans: [PinkhaAuthoringSpan] = index.isMultiple(of: 3) ?
                [.init(range: (text as NSString).range(of: "English"), styles: .italic)] : []
            return PinkhaAuthoringBlock(id: "quote-\(index)", text: try .init(text: text),
                style: .quote, inlineStyles: spans,
                direction: index.isMultiple(of: 2) ? .rightToLeft : .leftToRight)
        }
        let controls = blocks.map {
            PinkhaAuthoringBlock(id: $0.id, text: $0.text, inlineStyles: $0.inlineStyles, direction: $0.direction)
        }
        let parts = try PinkhaDOCXExport.parts(for: snapshot(blocks))
        let controlParts = try PinkhaDOCXExport.parts(for: snapshot(controls))
        XCTAssertEqual(parts.count, 10)
        XCTAssertEqual(Set(parts.keys), Set(controlParts.keys))
        for path in parts.keys where path != "word/document.xml" {
            XCTAssertEqual(try part(path, parts), try part(path, controlParts), path)
        }
        let document = try parse(part("word/document.xml", parts))
        let paragraphs = document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, count)
        XCTAssertEqual(document.descendants("w:pBdr").count, count)
        for (index, paragraph) in paragraphs.enumerated() {
            try assertQuote(paragraph, rtl: index.isMultiple(of: 2))
            XCTAssertEqual(Data(paragraph.visibleText.utf8), Data(blocks[index].text.text.utf8))
            XCTAssertEqual(paragraph.descendants("w:i").count, index.isMultiple(of: 3) ? 1 : 0)
            XCTAssertEqual(paragraph.descendants("w:iCs").count, index.isMultiple(of: 3) ? 1 : 0)
        }
        XCTAssertEqual(document.descendants("w:tab").count, count)
        XCTAssertEqual(document.descendants("w:br").count, count)
        XCTAssertEqual(Data(document.visibleText.utf8), Data(blocks.map { $0.text.text }.joined().utf8))
        XCTAssertEqual(paragraphs.first?.visibleText, blocks.first?.text.text)
        XCTAssertEqual(paragraphs.last?.visibleText, blocks.last?.text.text)
        XCTAssertEqual(try parse(part("customXml/item1.xml", parts)).children.map { $0.attributes["id"] },
                       blocks.map(\.id))
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock], title: String = "",
                          locale: String = "he-IL") -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: title, localeIdentifier: locale, blocks: blocks)
    }

    private func assertQuote(_ paragraph: Element, rtl: Bool,
                             file: StaticString = #filePath, line: UInt = #line) throws {
        let properties = try child("w:pPr", paragraph, file: file, line: line)
        XCTAssertEqual(try child("w:pStyle", properties, file: file, line: line).attributes,
                       ["w:val": "Quote"], file: file, line: line)
        let border = try child("w:pBdr", properties, file: file, line: line)
        let side = try only(border.children, file: file, line: line)
        XCTAssertEqual(side.name, rtl ? "w:right" : "w:left", file: file, line: line)
        XCTAssertEqual(side.attributes,
                       ["w:val": "single", "w:sz": "16", "w:space": "15", "w:color": "377AFF"],
                       file: file, line: line)
        XCTAssertEqual(properties.children.filter { $0.name == "w:bidi" }.count, rtl ? 1 : 0,
                       file: file, line: line)
        let order = ["w:pStyle", "w:pBdr", "w:bidi", "w:ind", "w:jc"]
        let names = properties.children.map(\.name)
        XCTAssertEqual(Set(names).count, names.count, file: file, line: line)
        var previous = -1
        for name in names {
            let index = try XCTUnwrap(order.firstIndex(of: name), name, file: file, line: line)
            XCTAssertGreaterThan(index, previous, file: file, line: line)
            previous = index
        }
    }

    private func nativeImage() throws -> PinkhaAuthoringImage {
        #if canImport(CoreGraphics) && canImport(ImageIO)
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: 2, height: 2, bitsPerComponent: 8,
            bytesPerRow: 8, space: colorSpace,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
        context.setFillColor(CGColor(srgbRed: 0.2, green: 0.4, blue: 0.8, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 2, height: 2))
        let bitmap = try XCTUnwrap(context.makeImage())
        let data = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(data as CFMutableData,
                                                                        "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(destination, bitmap, nil)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        let image = try PinkhaAuthoringImage(nativeObjectID: "original-image", fileName: "original.png", data: data as Data)
        XCTAssertEqual(image.data, data as Data)
        XCTAssertEqual(image.orientation, .up)
        return image
        #else
        throw PinkhaDocumentExportError.unsupportedBlock("This genuine image fixture requires the original Apple ImageIO decoder")
        #endif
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
            throw parser.parserError ?? NSError(domain: "PinkhaDOCXQuotePresentationTests.XML", code: 1)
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
        var treeValue: String {
            name + "|" + attributes.keys.sorted().map { $0 + "=" + (attributes[$0] ?? "") }.joined(separator: "|") +
                "|" + characters + "[" + children.map(\.treeValue).joined(separator: ",") + "]"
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
