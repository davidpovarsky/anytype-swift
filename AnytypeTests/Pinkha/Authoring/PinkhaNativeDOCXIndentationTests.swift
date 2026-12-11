import Foundation
import XCTest
import PinkhaKit
import ZIPFoundation
#if canImport(FoundationXML)
import FoundationXML
#endif
#if canImport(Anytype)
@testable import Anytype
#endif

/// Real original native DOCX archives, with the producer's transient geometry.
/// These fixtures do not claim native storage, mounted App, or Word UI acceptance.
final class PinkhaNativeDOCXIndentationTests: XCTestCase {
    func testOriginalAncestorGeometryPreservesDirectionsListsAndRichText() async throws {
        let link = try XCTUnwrap(URL(string: "https://example.org/nested?source=original"))
        let rich = "עִיּוּן Torah 😀 & <מקור>"
        let blocks: [PinkhaAuthoringBlock] = [
            try block("root", "שורש ללא הזחה"),
            try block("rtl", rich, level: 1, points: 48, direction: .rightToLeft, alignment: .center,
                      spans: [.init(range: (rich as NSString).range(of: "Torah"), styles: [.bold, .italic], link: link)]),
            try block("ltr", "English — עברית cafe\u{0301}", level: 1, points: 20, direction: .leftToRight),
            try block("bullet", "תת רשימה", style: .bullet, level: 2, points: 68),
            try block("number", "פריט מספרי", style: .numbered(7), level: 2, points: 68),
            try block("check", "משימה מסומנת", style: .checkbox(true), level: 2, points: 68),
            try block("quote", "ציטוט פנימי", style: .quote, level: 1, points: 20)
        ]
        let result = try await export(blocks, name: "native-indent-rich")
        let p = result.document.descendants("w:p")
        XCTAssertEqual(p.count, blocks.count)
        XCTAssertNil(p[0].descendants("w:ind").first)
        XCTAssertEqual(p[1].descendants("w:ind").first?.attributes["w:start"], "960")
        XCTAssertEqual(p[1].descendants("w:jc").first?.attributes["w:val"], "center")
        XCTAssertEqual(p[1].descendants("w:bidi").count, 1)
        XCTAssertEqual(p[2].descendants("w:ind").first?.attributes["w:start"], "400")
        XCTAssertTrue(p[2].descendants("w:bidi").isEmpty)
        for index in [3, 4] {
            XCTAssertEqual(p[index].descendants("w:ind").first?.attributes["w:start"], "1720")
            XCTAssertEqual(p[index].descendants("w:ind").first?.attributes["w:hanging"], "240")
            XCTAssertEqual(p[index].descendants("w:ilvl").first?.attributes["w:val"], "2")
        }
        XCTAssertEqual(p[5].descendants("w:ind").first?.attributes["w:start"], "1360")
        XCTAssertEqual(p[5].descendants("w14:checked").first?.attributes["w14:val"], "1")
        XCTAssertTrue(p[5].descendants("w:numPr").isEmpty)
        XCTAssertEqual(p[6].descendants("w:ind").first?.attributes["w:start"], "760")
        XCTAssertEqual(p[6].descendants("w:ind").first?.attributes["w:end"], "360")
        XCTAssertEqual(p.map(\.wordText), blocks.enumerated().map { $0.offset == 5 ? "☑ " + $0.element.text.text : $0.element.text.text })
        let hyperlink = try XCTUnwrap(p[1].descendants("w:hyperlink").first)
        XCTAssertEqual(hyperlink.wordText, "Torah")
        XCTAssertEqual(hyperlink.descendants("w:b").count, 1)
        XCTAssertEqual(hyperlink.descendants("w:bCs").count, 1)
        XCTAssertEqual(hyperlink.descendants("w:i").count, 1)
        let relation = try XCTUnwrap(result.documentRelationships.descendants("Relationship")
            .first { $0.attributes["Id"] == hyperlink.attributes["r:id"] })
        XCTAssertEqual(relation.attributes["Target"], link.absoluteString)
        XCTAssertEqual(result.provenance.descendants("block").compactMap { $0.attributes["id"] }, blocks.map(\.id))
        let definitions = result.numbering.descendants("w:abstractNum")
        XCTAssertEqual(definitions.count, 2)
        for definition in definitions {
            XCTAssertEqual(definition.descendants("w:lvl").compactMap { $0.attributes["w:ilvl"] }, ["0", "1", "2"])
        }
        let numbered = try XCTUnwrap(definitions.first { $0.attributes["w:abstractNumId"] == "1" })
        XCTAssertEqual(numbered.descendants("w:lvlText").compactMap { $0.attributes["w:val"] }, ["%1.", "%2.", "%3."])
    }

    func testOuterEditableNumberingResumesAfterNestedChildrenAndHonorsRestarts() async throws {
        let blocks = try [
            block("outer4", "אב ארבע", style: .numbered(4)),
            block("inner7", "ילד שבע", style: .numbered(7), level: 1, points: 20),
            block("deep10", "נכד עשר", style: .numbered(10), level: 2, points: 40),
            block("inner8", "ילד שמונה", style: .numbered(8), level: 1, points: 20),
            block("nestedBullet", "תוכן ילד", style: .bullet, level: 2, points: 40),
            block("outer5", "אב חמש", style: .numbered(5)),
            block("separator", "פסקה נפרדת"),
            block("new6", "רשימה חדשה שש", style: .numbered(6)),
            block("restart9", "קפיצה לתשע", style: .numbered(9)),
            block("newChild2", "ילד חדש שתיים", style: .numbered(2), level: 1, points: 20),
            block("outer10", "אב עשר", style: .numbered(10))
        ]
        let result = try await export(blocks, name: "native-indent-numbering")
        let p = result.document.descendants("w:p")
        func numberID(_ index: Int) throws -> String {
            try XCTUnwrap(p[index].descendants("w:numId").first?.attributes["w:val"])
        }
        XCTAssertEqual(try numberID(0), try numberID(5), "A nested child does not end the native outer sequence")
        XCTAssertEqual(try numberID(1), try numberID(3), "Returning from a grandchild retains the current child sequence")
        XCTAssertEqual(try numberID(8), try numberID(10))
        XCTAssertNotEqual(try numberID(0), try numberID(1))
        XCTAssertNotEqual(try numberID(1), try numberID(2))
        XCTAssertNotEqual(try numberID(5), try numberID(7), "A same-depth ordinary paragraph ends the prior list")
        XCTAssertNotEqual(try numberID(7), try numberID(8), "An explicit native ordinal jump starts a new list")
        XCTAssertNotEqual(try numberID(1), try numberID(9), "A different parent gets an independent child sequence")
        for (index, level, start) in [(0, 0, 4), (1, 1, 7), (2, 2, 10), (7, 0, 6), (8, 0, 9), (9, 1, 2)] {
            let id = try numberID(index)
            XCTAssertEqual(p[index].descendants("w:ilvl").first?.attributes["w:val"], String(level))
            let instance = try XCTUnwrap(result.numbering.descendants("w:num").first { $0.attributes["w:numId"] == id })
            let override = try XCTUnwrap(instance.descendants("w:lvlOverride").first)
            XCTAssertEqual(override.attributes["w:ilvl"], String(level))
            XCTAssertEqual(override.descendants("w:startOverride").first?.attributes["w:val"], String(start))
        }
        XCTAssertEqual(p.map(\.wordText), blocks.map { $0.text.text })
    }

    func testNativeFootnoteHierarchyUsesItsOwnRootAndListContext() async throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "indent-space", objectID: "indent-object")
        let body = "מקור Torah 😀"
        let marked = try PinkhaSemanticText(text: body)
            .capturing(anchor, range: (body as NSString).range(of: "Torah")).after
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "main", text: marked, style: .numbered(2), direction: .rightToLeft),
            try .init(id: "note-root", text: .init(text: "שורש הערה"),
                      style: .numbered(3), children: ["note-child", "note-next"], direction: .rightToLeft,
                      indentationLevel: 9, indentationPoints: 180, footnoteAnchor: anchor),
            try block("note-child", "ילד הערה", style: .numbered(7), level: 10, points: 228),
            try block("note-next", "המשך ילד", style: .numbered(8), level: 10, points: 228)
        ]
        let result = try await export(blocks, name: "native-indent-footnotes")
        let main = result.document.descendants("w:p")
        XCTAssertEqual(main.count, 1)
        XCTAssertEqual(main[0].descendants("w:footnoteReference").first?.attributes["w:id"], "1")
        let note = try XCTUnwrap(result.notes.descendants("w:footnote").first { $0.attributes["w:id"] == "1" })
        let p = note.descendants("w:p")
        XCTAssertEqual(p.count, 3)
        XCTAssertEqual(p[0].wordText, " שורש הערה")
        XCTAssertEqual(p[0].descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(p[0].descendants("w:ilvl").first?.attributes["w:val"], "0")
        XCTAssertNil(p[0].descendants("w:ind").first, "Absolute document ancestors must not shift a note's root")
        for child in p.dropFirst() {
            XCTAssertEqual(child.descendants("w:ilvl").first?.attributes["w:val"], "1")
            XCTAssertEqual(child.descendants("w:ind").first?.attributes["w:start"], "1320")
            XCTAssertTrue(child.descendants("w:footnoteRef").isEmpty)
        }
        let rootID = try XCTUnwrap(p[0].descendants("w:numId").first?.attributes["w:val"])
        let childID = try XCTUnwrap(p[1].descendants("w:numId").first?.attributes["w:val"])
        XCTAssertNotEqual(rootID, main[0].descendants("w:numId").first?.attributes["w:val"])
        XCTAssertNotEqual(rootID, childID)
        XCTAssertEqual(childID, p[2].descendants("w:numId").first?.attributes["w:val"])
        XCTAssertEqual(p.dropFirst().map(\.wordText), ["ילד הערה", "המשך ילד"])
    }

    func testUnrepresentableListDepthAndPageGeometryAreExplicitlyRefused() async throws {
        for (name, value) in [
            ("too-many-word-levels", try block("deep", "עמוק", style: .numbered(1), level: 9, points: 180)),
            ("outside-page", try block("wide", "מחוץ לרוחב העמוד", level: 10, points: 1000))
        ] {
            do {
                _ = try await export([value], name: name)
                XCTFail("The native exporter must refuse unsupported geometry or Word levels instead of flattening \(name)")
            } catch let error as PinkhaDocumentExportError {
                guard case .unsupportedBlock = error else {
                    return XCTFail("Expected an explicit format limitation, received \(error)")
                }
            }
        }
        let deepest = try await export([block("level-eight", "רמה תשיעית תקינה", style: .numbered(1),
                                            level: 8, points: 160)], name: "native-indent-level-eight")
        XCTAssertEqual(deepest.document.descendants("w:ilvl").first?.attributes["w:val"], "8")
        for definition in deepest.numbering.descendants("w:abstractNum") {
            XCTAssertEqual(definition.descendants("w:lvl").count, 9)
            XCTAssertEqual(definition.descendants("w:lvl").last?.attributes["w:ilvl"], "8")
        }
    }

    func testFlatNativeDocumentsKeepOriginalZeroIndentStructure() async throws {
        for (name, direction) in [("rtl", PinkhaAuthoringDirection.rightToLeft), ("ltr", .leftToRight)] {
            let blocks = try [
                block("text", "Flat עִיּוּן 😀", direction: direction),
                block("bullet", "Bullet", style: .bullet, direction: direction),
                block("four", "Four", style: .numbered(4), direction: direction),
                block("five", "Five", style: .numbered(5), direction: direction),
                block("check", "Task", style: .checkbox(false), direction: direction),
                block("quote", "Quote", style: .quote, direction: direction)
            ]
            let result = try await export(blocks, name: "native-indent-flat-" + name)
            XCTAssertTrue(result.document.descendants("w:ind").isEmpty)
            XCTAssertTrue(result.numbering.descendants("w:multiLevelType").isEmpty)
            XCTAssertEqual(result.numbering.descendants("w:lvl").compactMap { $0.attributes["w:ilvl"] }, ["0", "0"])
            let p = result.document.descendants("w:p")
            XCTAssertEqual(p[2].descendants("w:numId").first?.attributes["w:val"],
                           p[3].descendants("w:numId").first?.attributes["w:val"])
            XCTAssertEqual(p.map(\.wordText), blocks.enumerated().map {
                $0.offset == 4 ? "☐ " + $0.element.text.text : $0.element.text.text
            })
        }
    }

    private func block(_ id: String, _ text: String, style: PinkhaAuthoringBlockStyle = .paragraph,
                       level: Int = 0, points: Double = 0,
                       direction: PinkhaAuthoringDirection = .rightToLeft,
                       alignment: PinkhaAuthoringAlignment = .automatic,
                       spans: [PinkhaAuthoringSpan] = []) throws -> PinkhaAuthoringBlock {
        .init(id: id, text: try .init(text: text), style: style, inlineStyles: spans,
              direction: direction, alignment: alignment,
              indentationLevel: level, indentationPoints: points)
    }

    private func export(_ blocks: [PinkhaAuthoringBlock], name: String) async throws -> Exported {
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "indent-space", objectID: "indent-object",
            title: "", localeIdentifier: "he-IL", blocks: blocks)
        let url = try await Task.detached {
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(snapshot, format: .docx)
        }.value
        let temporary = url.deletingLastPathComponent()
        defer { try? FileManager.default.removeItem(at: temporary) }
        if let destination = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let folder = URL(fileURLWithPath: destination)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try FileManager.default.copyItem(at: url, to: folder.appendingPathComponent(name + ".docx"))
        }
        let extracted = temporary.appendingPathComponent("indentation-readback", isDirectory: true)
        try FileManager.default.createDirectory(at: extracted, withIntermediateDirectories: true)
        try FileManager.default.unzipItem(at: url, to: extracted)
        let parts = try readArchiveParts(from: extracted)
        func read(_ path: String) throws -> XMLNode {
            let reader = XMLReadback()
            let parser = XMLParser(data: try XCTUnwrap(parts[path], "Missing \(path); members: \(parts.keys.sorted())"))
            parser.shouldProcessNamespaces = false
            parser.delegate = reader
            XCTAssertTrue(parser.parse(), "\(path): \(String(describing: parser.parserError))")
            return reader.root
        }
        let result = try Exported(parts: parts, document: read("word/document.xml"),
            notes: read("word/footnotes.xml"), numbering: read("word/numbering.xml"),
            documentRelationships: read("word/_rels/document.xml.rels"), provenance: read("customXml/item1.xml"))
        return result
    }

    private func readArchiveParts(from extracted: URL) throws -> [String: Data] {
        let normalizedRoot = extracted.resolvingSymlinksInPath().standardizedFileURL
        var parts: [String: Data] = [:]
        let enumerator = try XCTUnwrap(FileManager.default.enumerator(at: normalizedRoot,
            includingPropertiesForKeys: [.isRegularFileKey]))
        for case let file as URL in enumerator {
            if try file.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true {
                let resolved = file.resolvingSymlinksInPath().standardizedFileURL
                XCTAssertTrue(resolved.pathComponents.starts(with: normalizedRoot.pathComponents))
                let key = resolved.pathComponents.dropFirst(normalizedRoot.pathComponents.count).joined(separator: "/")
                parts[key] = try Data(contentsOf: file)
            }
        }
        return parts
    }

    private struct Exported {
        let parts: [String: Data]
        let document: XMLNode
        let notes: XMLNode
        let numbering: XMLNode
        let documentRelationships: XMLNode
        let provenance: XMLNode
    }

    private final class XMLNode {
        let name: String
        let attributes: [String: String]
        var children: [XMLNode] = []
        var characters = ""
        init(_ name: String, attributes: [String: String] = [:]) {
            self.name = name; self.attributes = attributes
        }
        func descendants(_ name: String) -> [XMLNode] {
            children.flatMap { ($0.name == name ? [$0] : []) + $0.descendants(name) }
        }
        var wordText: String {
            if name == "w:t" { return characters }
            if name == "w:br" { return "\n" }
            if name == "w:tab" { return "\t" }
            return children.map(\.wordText).joined()
        }
        var withoutControls: String {
            guard name != "w:sdt" else { return "" }
            let ordered = attributes.keys.sorted().map { "\($0)=\(attributes[$0]!)" }.joined(separator: "|")
            return "<\(name):\(ordered)>" + characters + children.map(\.withoutControls).joined() + "</\(name)>"
        }
    }

    private final class XMLReadback: NSObject, XMLParserDelegate {
        let root = XMLNode("#document")
        private var stack: [XMLNode] = []
        override init() { super.init(); stack = [root] }
        func parser(_ parser: XMLParser, didStartElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?, attributes attributeDict: [String: String]) {
            let node = XMLNode(elementName, attributes: attributeDict)
            stack.last?.children.append(node)
            stack.append(node)
        }
        func parser(_ parser: XMLParser, foundCharacters string: String) { stack.last?.characters += string }
        func parser(_ parser: XMLParser, didEndElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?) { stack.removeLast() }
    }
}
