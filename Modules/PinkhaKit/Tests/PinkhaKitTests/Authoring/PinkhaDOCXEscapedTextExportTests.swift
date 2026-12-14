import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit

final class PinkhaDOCXEscapedTextExportTests: XCTestCase {
    private func snapshot(_ blocks: [PinkhaAuthoringBlock], title: String = "") -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space<&>\"'\t\r\n", objectID: "document<&>\"'\t\r\n",
              title: title, localeIdentifier: "he-IL", blocks: blocks)
    }

    func testLongEscapedOriginalDocumentsPreserveAllTextAndMetadata() throws {
        let unit = "מקור בְּרָכָה & < > \" ' <\u{0338} >\u{0338} &\u{0338} Latin e\u{0301} \u{00E9} 🙂 👨‍👩‍👧‍👦 \tline\r\n"
        let text = String(repeating: unit, count: 24)
        let title = "Title <&> \" ' \t\r\nמקור"
        for count in [128, 512, 2048] {
            let blocks = try (0..<count).map { index in
                PinkhaAuthoringBlock(id: "native-\(index)<&>\"'\t\r\n",
                    text: try .init(text: "\(index) " + text),
                    direction: index.isMultiple(of: 2) ? .rightToLeft : .leftToRight)
            }
            let value = snapshot(blocks, title: title)
            var samples: [Double] = []
            var output: [String: Data] = [:]
            for _ in 0..<3 {
                let start = DispatchTime.now().uptimeNanoseconds
                output = try PinkhaDOCXExport.parts(for: value)
                samples.append(Double(DispatchTime.now().uptimeNanoseconds - start) / 1_000_000)
            }
            XCTAssertEqual(output.count, 10)
            for (path, data) in output where path.hasSuffix(".xml") || path.hasSuffix(".rels") {
                _ = try read(data)
            }
            let document = try read(XCTUnwrap(output["word/document.xml"]))
            XCTAssertEqual(document.paragraphs, count + 1)
            XCTAssertEqual(Data(document.visible.utf8), Data((title + blocks.map { $0.text.text }.joined()).utf8))
            let provenance = try read(XCTUnwrap(output["customXml/item1.xml"]))
            XCTAssertEqual(provenance.blockIDs.map { Data($0.utf8) }, blocks.map { Data($0.id.utf8) })
            XCTAssertEqual(provenance.rootAttributes["spaceID"].map { Data($0.utf8) }, Data(value.spaceID.utf8))
            XCTAssertEqual(provenance.rootAttributes["objectID"].map { Data($0.utf8) }, Data(value.objectID.utf8))
            print("DENSE_ESCAPED_DOCX_MEDIAN \(count) \(samples.sorted()[1])")
            if count == 2048 {
                for path in output.keys.sorted() {
                    print("DENSE_ESCAPED_DOCX_PART \(path) \(digest(try XCTUnwrap(output[path])))")
                }
            }
        }
    }

    func testOriginalEntitySpellingsAndScalarBoundariesRemainLiteral() throws {
        let examples = [
            "&amp; &lt; &gt; &quot; &apos; &#9; &#10; &#13;",
            "&&amp; <<tag>> \"\" '' &amp;amp; &#x1F642;",
            "\t\u{0301}\n\u{0301}\r\u{0301}&\u{0301}<\u{0301}>\u{0301}\"\u{0301}'\u{0301}",
            "\u{20}\u{D7FF}\u{E000}\u{FFFD}\u{10000}\u{10FFFF}",
            "מקור בְּרָכָה e\u{0301} \u{00E9} & 👨‍👩‍👧‍👦 ≮ <\u{0338}"
        ]
        let blocks = try examples.enumerated().map { index, text in
            PinkhaAuthoringBlock(id: "\(index):" + text, text: try .init(text: text))
        }
        let title = examples.joined(separator: "|")
        let value = snapshot(blocks, title: title)
        let output = try PinkhaDOCXExport.parts(for: value)
        for (path, data) in output where path.hasSuffix(".xml") || path.hasSuffix(".rels") {
            _ = try read(data)
        }
        let document = try read(XCTUnwrap(output["word/document.xml"]))
        XCTAssertEqual(document.paragraphs, examples.count + 1)
        XCTAssertEqual(Data(document.visible.utf8), Data((title + examples.joined()).utf8))
        let provenance = try read(XCTUnwrap(output["customXml/item1.xml"]))
        XCTAssertEqual(provenance.blockIDs.map { Data($0.utf8) }, blocks.map { Data($0.id.utf8) })
        for path in output.keys.sorted() {
            print("LITERAL_ENTITY_DOCX_PART \(path) \(digest(try XCTUnwrap(output[path])))")
        }
    }

    private func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    private func read(_ data: Data) throws -> Readback {
        let result = Readback()
        let parser = XMLParser(data: data)
        parser.shouldProcessNamespaces = false
        parser.shouldResolveExternalEntities = false
        parser.delegate = result
        guard parser.parse() else {
            throw parser.parserError ?? NSError(domain: "PinkhaDOCXEscapedTextExportTests.XML", code: 1)
        }
        return result
    }

    private final class Readback: NSObject, XMLParserDelegate {
        var visible = ""
        var paragraphs = 0
        var blockIDs: [String] = []
        var rootAttributes: [String: String] = [:]
        private var inText = false
        private var depth = 0

        func parser(_ parser: XMLParser, didStartElement elementName: String,
                    namespaceURI: String?, qualifiedName qName: String?,
                    attributes attributeDict: [String: String] = [:]) {
            if depth == 0 { rootAttributes = attributeDict }
            depth += 1
            switch elementName {
            case "w:p": paragraphs += 1
            case "w:t": inText = true
            case "w:tab": visible += "\t"
            case "w:br": visible += "\n"
            case "block": if let id = attributeDict["id"] { blockIDs.append(id) }
            default: break
            }
        }

        func parser(_ parser: XMLParser, foundCharacters string: String) {
            if inText { visible += string }
        }

        func parser(_ parser: XMLParser, didEndElement elementName: String,
                    namespaceURI: String?, qualifiedName qName: String?) {
            if elementName == "w:t" { inText = false }
            depth -= 1
        }
    }
}
