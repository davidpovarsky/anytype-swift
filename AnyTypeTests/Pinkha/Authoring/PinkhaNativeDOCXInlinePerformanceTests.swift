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

/// Exercises the actual original DOCX projection and native ZIP adapter.
/// Timing samples are diagnostic, never an environment-dependent pass threshold.
final class PinkhaNativeDOCXInlinePerformanceTests: XCTestCase {
    func testLongInlineExportPreservesSourceAndRecordsBoundedCost() async throws {
        for count in [1_024, 4_096] {
            var units: [String] = []
            var spans: [PinkhaAuthoringSpan] = []
            let choices: [PinkhaAuthoringInlineStyle] = [.bold, .italic, .underline, .strikethrough, .code]
            let link = try XCTUnwrap(URL(string: "https://example.org/source?lang=he&chapter=1"))
            var length = 0
            for index in 0..<count {
                let unit = "שָׁ🙂\(index) "
                units.append(unit)
                let range = NSRange(location: length, length: unit.utf16.count)
                spans.append(.init(range: range, styles: choices[index % choices.count],
                                   link: index % 17 == 0 ? link : nil))
                length += range.length
            }
            let text = units.joined()
            // A repeated trait overlaps every per-unit style. Ref-counted endings
            // must not remove the still-live enclosing trait.
            spans.append(.init(range: .init(location: 0, length: length), styles: .italic))
            let half = units.prefix(count / 2).reduce(0) { $0 + $1.utf16.count }
            spans.append(.init(range: .init(location: 0, length: half), styles: .italic))
            let value = snapshot([.init(id: "long-\(count)", text: try .init(text: text), inlineStyles: spans,
                                        direction: .rightToLeft)])
            let sample = try await Task.detached {
                let started = DispatchTime.now().uptimeNanoseconds
                let parts = try PinkhaDOCXExport.parts(for: value)
                let elapsed = Double(DispatchTime.now().uptimeNanoseconds - started) / 1_000_000_000
                return (parts, elapsed)
            }.value
            let parts = sample.0
            let document = try xml(try XCTUnwrap(parts["word/document.xml"]))
            let runs = document.descendants("w:r").filter { !$0.wordText.isEmpty }
            XCTAssertEqual(runs.count, count)
            XCTAssertEqual(document.wordText, text)
            for (index, run) in runs.enumerated() {
                XCTAssertEqual(run.wordText, units[index], "source unit \(index)")
                var expected = choices[index % choices.count]
                expected.formUnion(.italic)
                XCTAssertEqual(run.traits, expected, "format of source unit \(index)")
            }
            XCTAssertEqual(document.descendants("w:hyperlink").count, (count + 16) / 17)
            let relationships = try xml(try XCTUnwrap(parts["word/_rels/document.xml.rels"]))
            XCTAssertEqual(relationships.descendants("Relationship").filter {
                $0.attributes["TargetMode"] == "External"
            }.map { $0.attributes["Target"] }, [link.absoluteString])
            let record: [String: Any] = [
                "kind": "bounded-original-DOCX-cost", "units": count, "spans": spans.count,
                "utf16": length, "seconds": sample.1,
                "documentXMLBytes": parts["word/document.xml"]!.count,
                "timingIsDiagnostic": true
            ]
            let encoded = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys])
            print(String(decoding: encoded, as: UTF8.self))
            try save(encoded, name: "inline-cost-\(count).json")
            try saveParts(parts, name: "inline-parts-\(count)")
            if count == 4_096 {
                let actual = try await export(value, name: "native-long-inline")
                XCTAssertEqual(actual, parts, "The native adapter must package the exact original projection")
            }
        }
    }

    func testOverlappingInlineRunsKeepLinksAndFootnoteBoundaries() async throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "inline-space", objectID: "inline-document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000041")!)
        let source = "שָׁלוֹם\tLatin🙂 & <סוף>\n"
        let raw = source as NSString
        let selected = raw.range(of: "Latin🙂")
        let native = try PinkhaSemanticText(text: source).capturing(anchor, range: selected).after
        let link = try XCTUnwrap(URL(string: "https://example.org/reference?a=1&b=2"))
        let reserved = try XCTUnwrap(URL(string: anchor.markerString))
        let spans: [PinkhaAuthoringSpan] = [
            .init(range: .init(location: 0, length: raw.length), styles: .italic),
            .init(range: raw.range(of: "שָׁלוֹם"), styles: .bold),
            .init(range: selected, styles: [.bold, .underline], link: link),
            .init(range: raw.range(of: "Latin"), styles: .strikethrough, link: link),
            .init(range: raw.range(of: "Latin"), styles: .bold),
            .init(range: raw.range(of: "🙂"), styles: [.code, .init(rawValue: Int.min)]),
            .init(range: raw.range(of: "סוף"), styles: .underline, link: reserved)
        ]
        let noteText = "הערת שׁוּלַיִם — note"
        let note = PinkhaAuthoringBlock(id: "note", text: try .init(text: noteText),
            inlineStyles: [.init(range: (noteText as NSString).range(of: "note"), styles: .bold, link: link)],
            footnoteAnchor: anchor)
        let value = snapshot([.init(id: "source", text: native, inlineStyles: spans), note])
        let parts = try await export(value, name: "native-overlapping-inline")
        try saveParts(parts, name: "overlapping-inline-parts")
        let document = try xml(try XCTUnwrap(parts["word/document.xml"]))
        let notes = try xml(try XCTUnwrap(parts["word/footnotes.xml"]))
        XCTAssertEqual(document.wordText, source)
        XCTAssertEqual(document.descendants("w:footnoteReference").map { $0.attributes["w:id"] }, ["1"])
        XCTAssertEqual(document.descendants("w:r").first { $0.wordText == "Latin" }?.traits,
                       [.bold, .italic, .underline, .strikethrough])
        XCTAssertEqual(document.descendants("w:r").first { $0.wordText == "🙂" }?.traits,
                       [.bold, .italic, .underline, .code])
        XCTAssertEqual(document.descendants("w:r").first { $0.wordText == "סוף" }?.traits,
                       [.italic, .underline])
        XCTAssertTrue(notes.wordText.hasSuffix(noteText))
        XCTAssertEqual(notes.descendants("w:footnoteRef").count, 1)
        let relationships = try xml(try XCTUnwrap(parts["word/_rels/document.xml.rels"]))
        let external = relationships.descendants("Relationship").filter { $0.attributes["TargetMode"] == "External" }
        XCTAssertEqual(external.count, 1)
        XCTAssertEqual(external.first?.attributes["Target"], link.absoluteString)
        XCTAssertTrue(document.descendants("w:hyperlink").allSatisfy { $0.attributes["r:id"] == "link1" })
        XCTAssertFalse(String(decoding: parts["word/document.xml"]!, as: UTF8.self).contains("pinkha-anchor"))
        XCTAssertEqual(value.blocks.first?.inlineStyles, spans)
        XCTAssertEqual(value.blocks.first?.text, native)
    }

    func testOriginalRangeAndLinkRefusalsKeepTheirOrder() throws {
        let text = try PinkhaSemanticText(text: "🙂a")
        let invalid = PinkhaAuthoringSpan(range: .init(location: 1, length: 1), styles: .bold)
        let deniedURL = PinkhaAuthoringSpan(range: .init(location: 0, length: 2),
                                          link: URL(string: "file:///private/example"))
        XCTAssertThrowsError(try snapshot([.init(id: "a", text: text, inlineStyles: [deniedURL, invalid])]).validated()) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedLink)
        }
        XCTAssertThrowsError(try snapshot([.init(id: "a", text: text, inlineStyles: [invalid, deniedURL])]).validated()) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .invalidRange)
        }
        for range in [NSRange(location: -1, length: 1), .init(location: 0, length: 0),
                      .init(location: 1, length: 1), .init(location: 2, length: 2),
                      .init(location: Int.max, length: Int.max)] {
            XCTAssertThrowsError(try snapshot([.init(id: "a", text: text,
                inlineStyles: [.init(range: range, styles: .bold)])]).validated()) {
                XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .invalidRange)
            }
        }
        XCTAssertNoThrow(try snapshot([.init(id: "a", text: text,
            inlineStyles: [.init(range: .init(location: 0, length: 2), styles: .bold),
                           .init(range: .init(location: 2, length: 1), styles: .italic)])]).validated())
        XCTAssertNoThrow(try PinkhaSemanticText.validate(.init(location: 1, length: 1), in: "שׁ🙂"))
        XCTAssertThrowsError(try PinkhaSemanticText.validate(.init(location: 1, length: 1),
            in: "שׁ🙂", graphemeBoundaries: true)) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .invalidRange)
        }
        let duplicate = try XCTUnwrap(URL(string: "https://example.org/a"))
        let other = try XCTUnwrap(URL(string: "https://example.org/b"))
        let same = snapshot([.init(id: "a", text: text, inlineStyles: [
            .init(range: .init(location: 0, length: 2), styles: .bold, link: duplicate),
            .init(range: .init(location: 0, length: 2), styles: .italic, link: duplicate)])])
        XCTAssertNoThrow(try PinkhaDOCXExport.parts(for: same))
        let ambiguous = snapshot([.init(id: "a", text: text, inlineStyles: [
            .init(range: .init(location: 0, length: 2), link: duplicate),
            .init(range: .init(location: 0, length: 2), link: other)])])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: ambiguous)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "inline-space", objectID: "inline-document", title: "",
              localeIdentifier: "he-IL", blocks: blocks)
    }

    private func export(_ value: PinkhaDocumentExportSnapshot, name: String) async throws -> [String: Data] {
        let url = try await Task.detached {
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(value, format: .docx)
        }.value
        let temporary = url.deletingLastPathComponent()
        defer { try? FileManager.default.removeItem(at: temporary) }
        try save(Data(contentsOf: url), name: name + ".docx")
        let extracted = temporary.appendingPathComponent("inline-readback", isDirectory: true)
        try FileManager.default.createDirectory(at: extracted, withIntermediateDirectories: true)
        try FileManager.default.unzipItem(at: url, to: extracted)
        return try readArchiveParts(from: extracted)
    }

    private func readArchiveParts(from extracted: URL) throws -> [String: Data] {
        let root = extracted.resolvingSymlinksInPath().standardizedFileURL
        var parts: [String: Data] = [:]
        let enumerator = try XCTUnwrap(FileManager.default.enumerator(at: root,
            includingPropertiesForKeys: [.isRegularFileKey]))
        for case let file as URL in enumerator {
            if try file.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true {
                let resolved = file.resolvingSymlinksInPath().standardizedFileURL
                XCTAssertTrue(resolved.pathComponents.starts(with: root.pathComponents))
                let key = resolved.pathComponents.dropFirst(root.pathComponents.count).joined(separator: "/")
                parts[key] = try Data(contentsOf: file)
            }
        }
        return parts
    }

    private func saveParts(_ parts: [String: Data], name: String) throws {
        for (path, data) in parts { try save(data, name: name + "/" + path) }
    }

    private func save(_ data: Data, name: String) throws {
        guard let directory = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let path = URL(fileURLWithPath: directory).appendingPathComponent(name)
        try FileManager.default.createDirectory(at: path.deletingLastPathComponent(), withIntermediateDirectories: true)
        try data.write(to: path, options: .withoutOverwriting)
    }

    private func xml(_ data: Data) throws -> Node {
        let reader = Reader()
        let parser = XMLParser(data: data)
        parser.shouldProcessNamespaces = false
        parser.delegate = reader
        XCTAssertTrue(parser.parse(), "\(String(describing: parser.parserError))")
        return reader.root
    }

    private final class Node {
        let name: String
        let attributes: [String: String]
        var children: [Node] = []
        var text = ""
        init(_ name: String, attributes: [String: String] = [:]) {
            self.name = name
            self.attributes = attributes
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
        var traits: PinkhaAuthoringInlineStyle {
            var result = PinkhaAuthoringInlineStyle()
            if !descendants("w:b").isEmpty { result.insert(.bold) }
            if !descendants("w:i").isEmpty { result.insert(.italic) }
            if !descendants("w:u").isEmpty { result.insert(.underline) }
            if !descendants("w:strike").isEmpty { result.insert(.strikethrough) }
            if descendants("w:rFonts").contains(where: { $0.attributes["w:ascii"] == "Courier New" }) {
                result.insert(.code)
            }
            return result
        }
    }

    private final class Reader: NSObject, XMLParserDelegate {
        let root = Node("root")
        var stack: [Node] = []
        override init() { super.init(); stack = [root] }
        func parser(_ parser: XMLParser, didStartElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?, attributes attributeDict: [String: String] = [:]) {
            let node = Node(qName ?? elementName, attributes: attributeDict)
            stack.last?.children.append(node)
            stack.append(node)
        }
        func parser(_ parser: XMLParser, foundCharacters string: String) { stack.last?.text += string }
        func parser(_ parser: XMLParser, didEndElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?) { if stack.count > 1 { stack.removeLast() } }
    }
}
