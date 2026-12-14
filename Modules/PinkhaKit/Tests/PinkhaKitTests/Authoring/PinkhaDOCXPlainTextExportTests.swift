import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit

final class PinkhaDOCXPlainTextExportTests: XCTestCase {
    private func snapshot(_ blocks: [PinkhaAuthoringBlock], title: String = "",
                          space: String = "space", object: String = "document") -> PinkhaDocumentExportSnapshot {
        .init(spaceID: space, objectID: object, title: title, localeIdentifier: "he-IL", blocks: blocks)
    }

    private func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    func testLongPlainOriginalDocumentsKeepEveryScalarAndCompletePartBytes() throws {
        let unit = "מקור בְּרָכָה שלום Latin e\u{0301} \u{00E9} 🙂 👨‍👩‍👧‍👦 123 — "
        let text = String(repeating: unit, count: 24)
        for count in [128, 512, 2048] {
            let blocks = try (0..<count).map { index in
                PinkhaAuthoringBlock(id: "native-\(index)",
                    text: try .init(text: "\(index) " + text),
                    direction: index.isMultiple(of: 2) ? .rightToLeft : .leftToRight)
            }
            let value = snapshot(blocks)
            var samples: [Double] = []
            var output: [String: Data] = [:]
            for _ in 0..<3 {
                let start = DispatchTime.now().uptimeNanoseconds
                output = try PinkhaDOCXExport.parts(for: value)
                samples.append(Double(DispatchTime.now().uptimeNanoseconds - start) / 1_000_000)
            }
            XCTAssertEqual(output.count, 10)
            let document = try read(XCTUnwrap(output["word/document.xml"]))
            XCTAssertEqual(document.paragraphs, count)
            XCTAssertEqual(Data(document.visible.utf8), Data(blocks.map { $0.text.text }.joined().utf8))
            let provenance = try read(XCTUnwrap(output["customXml/item1.xml"]))
            XCTAssertEqual(provenance.blockIDs.map { Data($0.utf8) }, blocks.map { Data($0.id.utf8) })
            XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) }, blocks.map { Data($0.text.text.utf8) })
            print("PLAIN_DOCX_MEDIAN \(count) \(samples.sorted()[1])")
            if count == 2048 {
                for path in output.keys.sorted() {
                    print("PLAIN_DOCX_PART \(path) \(digest(try XCTUnwrap(output[path])))")
                }
            }
        }
    }

    func testReservedCharactersWhitespaceAndOriginalAttributesRoundTripExactly() throws {
        let reserved = "A&B <source> \"quoted\" 'single' \tline\r\nבְּרָכָה e\u{0301} 🙂"
        let title = "Title <&> \" ' \t\r\nמקור"
        let identity = "block<&>\"'\t\r\n"
        let block = PinkhaAuthoringBlock(id: identity, text: try .init(text: reserved))
        let value = snapshot([block], title: title, space: "space<&>\"'\t\r\n", object: "object<&>\"'\t\r\n")
        let output = try PinkhaDOCXExport.parts(for: value)
        let document = try read(XCTUnwrap(output["word/document.xml"]))
        XCTAssertEqual(document.paragraphs, 2)
        XCTAssertEqual(Data(document.visible.utf8), Data((title + reserved).utf8))
        let provenance = try read(XCTUnwrap(output["customXml/item1.xml"]))
        XCTAssertEqual(provenance.blockIDs.map { Data($0.utf8) }, [Data(identity.utf8)])
        XCTAssertEqual(provenance.rootAttributes["spaceID"].map { Data($0.utf8) }, Data(value.spaceID.utf8))
        XCTAssertEqual(provenance.rootAttributes["objectID"].map { Data($0.utf8) }, Data(value.objectID.utf8))
        for path in output.keys.sorted() {
            print("ESCAPED_DOCX_PART \(path) \(digest(try XCTUnwrap(output[path])))")
        }
    }


    func testCanonicalSymbolVariantsKeepExactSourceScalarsThroughNativeXML() throws {
        let symbols = ["\u{226E}", "\u{226F}", "<\u{0338}", ">\u{0338}",
                       "\u{2260}", "=\u{0338}", "\u{00A0}", "\u{2028}", "\u{2029}", "🙂"]
        let blocks = try symbols.enumerated().map { index, symbol in
            PinkhaAuthoringBlock(id: "\(index):" + symbol,
                                text: try .init(text: "before " + symbol + " after"))
        }
        let title = symbols.joined(separator: "|")
        let value = snapshot(blocks, title: title, space: title, object: title)
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try read(XCTUnwrap(parts["word/document.xml"]))
        XCTAssertEqual(Data(document.visible.utf8), Data((title + blocks.map { $0.text.text }.joined()).utf8))
        let provenance = try read(XCTUnwrap(parts["customXml/item1.xml"]))
        XCTAssertEqual(provenance.blockIDs.map { Data($0.utf8) }, blocks.map { Data($0.id.utf8) })
        XCTAssertEqual(provenance.rootAttributes["spaceID"].map { Data($0.utf8) }, Data(title.utf8))
        XCTAssertEqual(provenance.rootAttributes["objectID"].map { Data($0.utf8) }, Data(title.utf8))
        for path in parts.keys.sorted() {
            print("SYMBOL_DOCX_PART \(path) \(digest(try XCTUnwrap(parts[path])))")
        }
    }


    func testCombiningMarksOnEveryReservedScalarRemainExactTextAndMetadata() throws {
        let symbols = ["&\u{0338}", "<\u{0338}", ">\u{0338}", "\"\u{0338}",
                       "'\u{0338}", "\t\u{0338}", "\n\u{0338}", "\r\u{0338}"]
        let blocks = try symbols.enumerated().map { index, symbol in
            PinkhaAuthoringBlock(id: "\(index):" + symbol,
                                text: try .init(text: "before " + symbol + " after"))
        }
        let title = symbols.joined(separator: "|")
        let value = snapshot(blocks, title: title, space: title, object: title)
        let parts = try PinkhaDOCXExport.parts(for: value)
        let document = try read(XCTUnwrap(parts["word/document.xml"]))
        XCTAssertEqual(document.paragraphs, symbols.count + 1)
        XCTAssertEqual(Data(document.visible.utf8), Data((title + blocks.map { $0.text.text }.joined()).utf8))
        let provenance = try read(XCTUnwrap(parts["customXml/item1.xml"]))
        XCTAssertEqual(provenance.blockIDs.map { Data($0.utf8) }, blocks.map { Data($0.id.utf8) })
        XCTAssertEqual(provenance.rootAttributes["spaceID"].map { Data($0.utf8) }, Data(title.utf8))
        XCTAssertEqual(provenance.rootAttributes["objectID"].map { Data($0.utf8) }, Data(title.utf8))
        for path in parts.keys.sorted() {
            print("COMBINING_DOCX_PART \(path) \(digest(try XCTUnwrap(parts[path])))")
        }
    }

    func testForbiddenXMLScalarsRefuseTheWholeOriginalExportAcrossTextAndIdentity() throws {
        let valid = PinkhaAuthoringBlock(id: "native", text: try .init(text: "מקור safe"))
        for scalar: UInt32 in [0, 1, 8, 11, 12, 14, 31, 0xFFFE, 0xFFFF] {
            let invalid = "before" + String(try XCTUnwrap(UnicodeScalar(scalar))) + "after"
            let badText = PinkhaAuthoringBlock(id: "native", text: try .init(text: invalid))
            let badID = PinkhaAuthoringBlock(id: invalid, text: valid.text)
            for value in [snapshot([badText]), snapshot([valid], title: invalid),
                          snapshot([badID]), snapshot([valid], space: invalid),
                          snapshot([valid], object: invalid)] {
                XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: value), "U+\(String(scalar, radix: 16))") {
                    XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
                }
            }
        }
    }

    private func read(_ data: Data) throws -> Readback {
        let result = Readback()
        let parser = XMLParser(data: data)
        parser.shouldProcessNamespaces = false
        parser.shouldResolveExternalEntities = false
        parser.delegate = result
        guard parser.parse() else {
            print("DOCX_XML_PARSE_FAILURE line=\(parser.lineNumber) column=\(parser.columnNumber) bytes=\(data.count)")
            print("DOCX_XML_PARSE_FAILURE_BASE64 \(data.base64EncodedString())")
            throw parser.parserError ?? NSError(domain: "PinkhaDOCXPlainTextExportTests.XML", code: 1)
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
