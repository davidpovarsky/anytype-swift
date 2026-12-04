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

/// Reads actual archives emitted by the original native document exporter.
/// Word UI and native storage acceptance are intentionally separate gates.
final class PinkhaNativeDOCXCheckboxTests: XCTestCase {
    func testEditableControlsPreserveBothStatesDirectionsAndRichText() async throws {
        let texts = ["עִיּוּן Torah 😀 & <מקור>", "English Hebrew שלום",
                     "מַחֲשָׁבָה cafe\u{0301}", "Done with explicit strike"]
        let states = [true, false, false, true]
        let directions: [PinkhaAuthoringDirection] = [.rightToLeft, .leftToRight, .rightToLeft, .leftToRight]
        let link = try XCTUnwrap(URL(string: "https://example.org/study?x=1&lang=he"))
        let blocks = try texts.enumerated().map { index, text in
            var spans: [PinkhaAuthoringSpan] = []
            if index == 0 {
                spans = [.init(range: (text as NSString).range(of: "Torah"),
                               styles: [.bold, .italic], link: link)]
            } else if index == 3 {
                spans = [.init(range: (text as NSString).range(of: "explicit strike"), styles: [.strikethrough])]
            }
            return PinkhaAuthoringBlock(id: "task-\(index)", text: try .init(text: text),
                style: .checkbox(states[index]), inlineStyles: spans, direction: directions[index])
        }
        let result = try await export(blocks, name: "checkbox-rich")
        let paragraphs = result.document.descendants("w:p")
        XCTAssertEqual(paragraphs.count, texts.count)
        var ids: [String] = []
        for index in texts.indices {
            let paragraph = paragraphs[index]
            let control = try XCTUnwrap(paragraph.descendants("w:sdt").first)
            try assertControl(control, checked: states[index])
            ids.append(try XCTUnwrap(control.descendants("w:id").first?.attributes["w:val"]))
            XCTAssertEqual(Data(paragraph.wordText.utf8), Data(((states[index] ? "☑ " : "☐ ") + texts[index]).utf8))
            XCTAssertEqual(paragraph.children.first(where: { $0.name == "w:pPr" })?.descendants("w:bidi").count,
                           index == 0 || index == 2 ? 1 : 0)
            XCTAssertTrue(control.descendants("w:hyperlink").isEmpty)
            XCTAssertTrue(control.descendants("w:strike").isEmpty,
                          "Checked state must not invent a strike style")
        }
        XCTAssertEqual(Set(ids).count, texts.count)
        XCTAssertEqual(result.document.descendants("w:strike").count, 1,
                       "Only the original explicitly struck span is struck")
        let hyperlink = try XCTUnwrap(paragraphs[0].descendants("w:hyperlink").first)
        XCTAssertEqual(hyperlink.wordText, "Torah")
        XCTAssertEqual(hyperlink.descendants("w:b").count, 1)
        XCTAssertEqual(hyperlink.descendants("w:bCs").count, 1)
        XCTAssertEqual(hyperlink.descendants("w:i").count, 1)
        XCTAssertEqual(hyperlink.descendants("w:iCs").count, 1)
        let relationshipID = try XCTUnwrap(hyperlink.attributes["r:id"])
        let relationship = try XCTUnwrap(result.documentRelationships.descendants("Relationship")
            .first { $0.attributes["Id"] == relationshipID })
        XCTAssertEqual(relationship.attributes["Target"], link.absoluteString)
        XCTAssertEqual(relationship.attributes["TargetMode"], "External")
        try assertCheckboxNamespace(result.document)
        try assertCheckboxNamespace(result.notes)
        XCTAssertEqual(result.provenance.descendants("block").compactMap { $0.attributes["id"] },
                       blocks.map(\.id))
    }

    func testFootnoteControlsPreserveAnchorsAndInterruptOrderedLists() async throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "checkbox-space", objectID: "checkbox-object")
        let body = "עִיּוּן Torah 😀"
        let captured = try PinkhaSemanticText(text: body)
            .capturing(anchor, range: (body as NSString).range(of: "Torah")).after
        let noteText = "הערה עם נִקּוּד"
        let continued = "Continued 😀\nעוד cafe\u{0301}"
        let blocks: [PinkhaAuthoringBlock] = [
            try .init(id: "before", text: .init(text: "First"), style: .numbered(1), direction: .leftToRight),
            .init(id: "checkbox-body", text: captured, style: .checkbox(true), direction: .rightToLeft),
            try .init(id: "after", text: .init(text: "Second"), style: .numbered(2), direction: .leftToRight),
            try .init(id: "checkbox-note", text: .init(text: noteText), style: .checkbox(false),
                      children: ["continued-note"], direction: .rightToLeft, footnoteAnchor: anchor),
            try .init(id: "continued-note", text: .init(text: continued), style: .checkbox(true),
                      direction: .leftToRight)
        ]
        let result = try await export(blocks, name: "checkbox-footnotes")
        let main = result.document.descendants("w:p")
        XCTAssertEqual(main.count, 3)
        XCTAssertEqual(main[1].wordText, "☑ " + body)
        XCTAssertEqual(main[1].descendants("w:footnoteReference").compactMap { $0.attributes["w:id"] }, ["1"])
        XCTAssertEqual(main[1].descendants("w:sdt").count, 1)
        XCTAssertTrue(main[1].descendants("w:numPr").isEmpty)
        let firstID = try XCTUnwrap(main[0].descendants("w:numId").first?.attributes["w:val"])
        let nextID = try XCTUnwrap(main[2].descendants("w:numId").first?.attributes["w:val"])
        XCTAssertNotEqual(firstID, nextID, "A checkbox interrupts an editable ordered-list sequence")
        let firstNumber = try XCTUnwrap(result.numbering.descendants("w:num")
            .first { $0.attributes["w:numId"] == firstID })
        let nextNumber = try XCTUnwrap(result.numbering.descendants("w:num")
            .first { $0.attributes["w:numId"] == nextID })
        XCTAssertEqual(firstNumber.descendants("w:startOverride").first?.attributes["w:val"], "1")
        XCTAssertEqual(nextNumber.descendants("w:startOverride").first?.attributes["w:val"], "2")
        let note = try XCTUnwrap(result.notes.descendants("w:footnote").first { $0.attributes["w:id"] == "1" })
        let paragraphs = note.descendants("w:p")
        XCTAssertEqual(paragraphs.count, 2)
        XCTAssertEqual(paragraphs.map(\.wordText), [" ☐ " + noteText, "☑ " + continued])
        XCTAssertEqual(paragraphs[0].descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(paragraphs[1].descendants("w:footnoteRef").count, 0)
        try assertControl(try XCTUnwrap(paragraphs[0].descendants("w:sdt").first), checked: false)
        try assertControl(try XCTUnwrap(paragraphs[1].descendants("w:sdt").first), checked: true)
        let controls = result.document.descendants("w:sdt") + result.notes.descendants("w:sdt")
        let ids = controls.compactMap { $0.descendants("w:id").first?.attributes["w:val"] }
        XCTAssertEqual(ids.count, 3)
        XCTAssertEqual(Set(ids).count, 3, "Body and note controls need distinct Word IDs")
        XCTAssertTrue(note.descendants("w:hyperlink").isEmpty)
        XCTAssertTrue(note.descendants("w:strike").isEmpty)
    }

    func testToggleRoundTripChangesOnlyCheckboxStateAndFallbackCharacter() async throws {
        let text = "תָּזְכֹּרֶת 😀 cafe\u{0301}\n& <unchanged>"
        func block(_ checked: Bool) throws -> PinkhaAuthoringBlock {
            try .init(id: "same-native-id", text: .init(text: text), style: .checkbox(checked),
                      inlineStyles: [.init(range: (text as NSString).range(of: "cafe\u{0301}"),
                                           styles: [.underline])], direction: .rightToLeft)
        }
        let unchecked = try await export([block(false)], name: "checkbox-toggle-off")
        let checked = try await export([block(true)], name: "checkbox-toggle-on")
        let restored = try await export([block(false)], name: "checkbox-toggle-off-again")
        XCTAssertEqual(unchecked.parts, restored.parts, "The same state must reproduce identical DOCX parts")
        XCTAssertEqual(unchecked.parts.filter { $0.key != "word/document.xml" },
                       checked.parts.filter { $0.key != "word/document.xml" })
        XCTAssertNotEqual(unchecked.parts["word/document.xml"], checked.parts["word/document.xml"])
        XCTAssertEqual(unchecked.document.withoutControls, checked.document.withoutControls,
                       "Toggling a task must preserve original text, styles, IDs and document structure")
        try assertControl(try XCTUnwrap(unchecked.document.descendants("w:sdt").first), checked: false)
        try assertControl(try XCTUnwrap(checked.document.descendants("w:sdt").first), checked: true)
        XCTAssertEqual(unchecked.document.descendants("w:p").first?.wordText, "☐ " + text)
        XCTAssertEqual(checked.document.descendants("w:p").first?.wordText, "☑ " + text)
        XCTAssertEqual(checked.document.descendants("w:u").count, 1)
        XCTAssertTrue(checked.document.descendants("w:strike").isEmpty)
    }

    private func assertControl(_ control: XMLNode, checked: Bool,
                               file: StaticString = #filePath, line: UInt = #line) throws {
        let checkbox = try XCTUnwrap(control.descendants("w14:checkbox").first, file: file, line: line)
        XCTAssertEqual(checkbox.descendants("w14:checked").first?.attributes["w14:val"],
                       checked ? "1" : "0", file: file, line: line)
        XCTAssertEqual(checkbox.descendants("w14:checkedState").first?.attributes["w14:val"], "2611", file: file, line: line)
        XCTAssertEqual(checkbox.descendants("w14:uncheckedState").first?.attributes["w14:val"], "2610", file: file, line: line)
        let content = try XCTUnwrap(control.descendants("w:sdtContent").first, file: file, line: line)
        XCTAssertEqual(content.wordText, checked ? "☑" : "☐", file: file, line: line)
        XCTAssertEqual(content.wordText.unicodeScalars.count, 1,
                       "The Word checkbox extension requires one character inside the control", file: file, line: line)
        XCTAssertTrue(content.descendants("w:footnoteReference").isEmpty, file: file, line: line)
        XCTAssertTrue(content.descendants("w:hyperlink").isEmpty, file: file, line: line)
    }

    private func assertCheckboxNamespace(_ document: XMLNode) throws {
        let root = try XCTUnwrap(document.children.first)
        XCTAssertEqual(root.attributes["xmlns:w14"], "http://schemas.microsoft.com/office/word/2010/wordml")
        XCTAssertEqual(root.attributes["xmlns:mc"], "http://schemas.openxmlformats.org/markup-compatibility/2006")
        XCTAssertEqual(root.attributes["mc:Ignorable"], "w14")
    }

    private func export(_ blocks: [PinkhaAuthoringBlock], name: String) async throws -> Exported {
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "checkbox-space", objectID: "checkbox-object",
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
        let extracted = temporary.appendingPathComponent("checkbox-readback", isDirectory: true)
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
