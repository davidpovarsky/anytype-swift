import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import XCTest
@testable import PinkhaKit

/// Full original DOCX output, not an index implementation test. The identical
/// fixture runs before and after the scoped reference lookup change.
final class PinkhaDOCXReferenceIndexTests: XCTestCase {
    private let spaceID = "reference-cost-space"
    private let objectID = "reference-cost-document"
    private let unit = "שָׁלוֹם e\u{0301} 😀 | "
    private let marked = "שָׁלוֹם"
    private let colors = [
        PinkhaAuthoringTextColor(red: 224, green: 32, blue: 32),
        PinkhaAuthoringTextColor(red: 32, green: 64, blue: 224)
    ]

    func testManyCanonicalReferencesPreserveAllOriginalParts() throws {
        var measurements: [[String: Any]] = []
        for distributed in [false, true] {
            for count in [128, 1024, 2048] {
                let fixture = try makeFixture(count: count, distributed: distributed)
                let sourceBytes = fixture.blocks.map { Data($0.text.text.utf8) }
                var first: [String: Data]?
                var durations: [Double] = []
                for _ in 0..<3 {
                    let start = ProcessInfo.processInfo.systemUptime
                    let parts = try PinkhaDOCXExport.parts(for: fixture)
                    durations.append(ProcessInfo.processInfo.systemUptime - start)
                    XCTAssertEqual(Set(parts.keys), Set([
                        "[Content_Types].xml", "_rels/.rels", "word/document.xml",
                        "word/_rels/document.xml.rels", "word/footnotes.xml",
                        "word/_rels/footnotes.xml.rels", "word/styles.xml",
                        "word/settings.xml", "word/numbering.xml", "customXml/item1.xml"
                    ]))
                    if let first { XCTAssertEqual(parts, first) }
                    else { first = parts }
                }
                let parts = try XCTUnwrap(first)
                let body = try read(parts, path: "word/document.xml")
                let notes = try read(parts, path: "word/footnotes.xml")
                let expectedIDs = (1...count).map(String.init)
                XCTAssertEqual(body.references, expectedIDs)
                XCTAssertEqual(body.referenceColors, (0..<count).map { Optional(colors[$0 % 2].hexRGB) })
                XCTAssertEqual(notes.noteIDs, expectedIDs)
                XCTAssertEqual(notes.noteMarkers, count)
                XCTAssertEqual(body.hyperlinks, count)
                XCTAssertEqual(Data(body.text.utf8), Data(String(repeating: unit, count: count).utf8))
                // The original renderer emits one literal space after each
                // footnote marker. Assert that layout byte as well as source bytes.
                XCTAssertEqual(Data(notes.text.utf8),
                    Data((0..<count).map { " " + noteText($0) }.joined().utf8))
                XCTAssertEqual(fixture.blocks.map { Data($0.text.text.utf8) }, sourceBytes)
                let provenance = String(decoding: try XCTUnwrap(parts["customXml/item1.xml"]), as: UTF8.self)
                for index in 0..<count {
                    XCTAssertTrue(provenance.contains("<block id=\"note-\(index)\">"))
                    if distributed { XCTAssertTrue(provenance.contains("<block id=\"body-\(index)\">")) }
                }
                if !distributed {
                    for first in stride(from: 0, to: count, by: PinkhaSemanticText.maximumMarks) {
                        XCTAssertTrue(provenance.contains("<block id=\"dense-body-\(first / PinkhaSemanticText.maximumMarks)\">"))
                    }
                }
                let mode = distributed ? "distributed" : "dense"
                try persist(parts, label: "\(mode)-\(count)")
                measurements.append(["mode": mode, "references": count,
                    "blocks": fixture.blocks.count, "whole_export_seconds": durations,
                    "median_seconds": durations.sorted()[durations.count / 2]])
                print("DOCXReferenceCost mode=\(mode) references=\(count) fullExportSeconds=\(durations); diagnostic only")
            }
        }
        if let root = ProcessInfo.processInfo.environment["PINKHA_DOCX_REFERENCE_ARTIFACTS"] {
            let data = try JSONSerialization.data(withJSONObject: measurements, options: [.prettyPrinted, .sortedKeys])
            try data.write(to: URL(fileURLWithPath: root).appendingPathComponent("measurements.json"), options: .atomic)
        }
    }

    private func makeFixture(count: Int, distributed: Bool) throws -> PinkhaDocumentExportSnapshot {
        let link = try XCTUnwrap(URL(string: "https://example.org/original-reference?edition=1&lang=he"))
        let unitLength = unit.utf16.count
        let latin = (unit as NSString).range(of: "e\u{0301}")
        var body: [PinkhaAuthoringBlock] = []
        var notes: [PinkhaAuthoringBlock] = []
        var denseMarks: [PinkhaSemanticText.Mark] = []
        var denseSpans: [PinkhaAuthoringSpan] = []
        for index in 0..<count {
            let suffix = String(index + 1, radix: 16)
            let identifier = try XCTUnwrap(UUID(uuidString:
                "10203040-5060-7080-9010-" + String(repeating: "0", count: 12 - suffix.count) + suffix))
            let anchor = try PinkhaSemanticTextAnchor(spaceID: spaceID, objectID: objectID, id: identifier)
            let offset = distributed ? 0 : (index % PinkhaSemanticText.maximumMarks) * unitLength
            let mark = PinkhaSemanticText.Mark(anchor: anchor,
                range: NSRange(location: offset, length: marked.utf16.count))
            let spans: [PinkhaAuthoringSpan] = [
                .init(range: mark.range, styles: .bold, textColor: colors[index % 2]),
                .init(range: NSRange(location: offset + latin.location, length: latin.length), link: link)
            ]
            if distributed {
                body.append(.init(id: "body-\(index)",
                    text: try .init(text: unit, marks: [mark]),
                    inlineStyles: spans, direction: .rightToLeft))
            } else {
                denseMarks.append(mark)
                denseSpans.append(contentsOf: spans)
                // Keep the original per-block marker bound. A document with
                // 2,048 references legitimately spans two dense native blocks.
                if denseMarks.count == PinkhaSemanticText.maximumMarks || index == count - 1 {
                    body.append(.init(id: "dense-body-\(index / PinkhaSemanticText.maximumMarks)",
                        text: try .init(text: String(repeating: unit, count: denseMarks.count),
                                        marks: denseMarks),
                        inlineStyles: denseSpans, direction: .rightToLeft))
                    denseMarks.removeAll(keepingCapacity: true)
                    denseSpans.removeAll(keepingCapacity: true)
                }
            }
            notes.append(.init(id: "note-\(index)", text: try .init(text: noteText(index)),
                direction: .rightToLeft, footnoteAnchor: anchor))
        }
        return .init(spaceID: spaceID, objectID: objectID, title: "",
            localeIdentifier: "he", blocks: body + notes)
    }

    private func noteText(_ index: Int) -> String { "הערה \(index) — e\u{0301} 😀" }

    private func read(_ parts: [String: Data], path: String) throws -> Readback {
        let result = Readback()
        let parser = XMLParser(data: try XCTUnwrap(parts[path]))
        parser.delegate = result
        XCTAssertTrue(parser.parse(), parser.parserError?.localizedDescription ?? "Invalid original XML")
        return result
    }

    private func persist(_ parts: [String: Data], label: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_DOCX_REFERENCE_ARTIFACTS"] else { return }
        let directory = URL(fileURLWithPath: root).appendingPathComponent(label, isDirectory: true)
        for (path, data) in parts {
            let target = directory.appendingPathComponent(path)
            try FileManager.default.createDirectory(at: target.deletingLastPathComponent(),
                withIntermediateDirectories: true)
            try data.write(to: target, options: .atomic)
        }
    }

    private final class Readback: NSObject, XMLParserDelegate {
        var text = ""
        var references: [String] = []
        var referenceColors: [String?] = []
        var noteIDs: [String] = []
        var noteMarkers = 0
        var hyperlinks = 0
        private var inText = false
        private var currentColor: String?

        func parser(_ parser: XMLParser, didStartElement name: String, namespaceURI: String?,
                    qualifiedName: String?, attributes: [String: String]) {
            switch name {
            case "w:t": inText = true
            case "w:r": currentColor = nil
            case "w:color": currentColor = attributes["w:val"]
            case "w:hyperlink": hyperlinks += 1
            case "w:footnoteReference":
                if let id = attributes["w:id"] {
                    references.append(id); referenceColors.append(currentColor)
                }
            case "w:footnote":
                if let id = attributes["w:id"], let number = Int(id), number > 0 { noteIDs.append(id) }
            case "w:footnoteRef": noteMarkers += 1
            default: break
            }
        }

        func parser(_ parser: XMLParser, foundCharacters value: String) {
            if inText { text += value }
        }

        func parser(_ parser: XMLParser, didEndElement name: String, namespaceURI: String?, qualifiedName: String?) {
            if name == "w:t" { inText = false }
        }
    }
}
