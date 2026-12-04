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

/// Exercises actual native DOCX packaging. The fixtures are authorized
/// component snapshots, not evidence of native storage or Word UI acceptance.
final class PinkhaNativeDOCXNumberingTests: XCTestCase {
    func testConsecutiveNativeNumbersRemainOneEditableList() async throws {
        let values = ["אַרְבַּע — English 😀", "חָמֵשׁ: a & b", "שֵׁשׁ <סיום>"]
        let blocks = try values.enumerated().map { index, text in
            PinkhaAuthoringBlock(id: "item-\(index)", text: try .init(text: text),
                style: .numbered(index + 4), direction: .rightToLeft)
        }
        let exported = try await export(blocks, name: "contiguous-list")
        let paragraphs = exported.main.paragraphs
        XCTAssertEqual(paragraphs.count, values.count)
        XCTAssertEqual(paragraphs.map { Data($0.text.utf8) }, values.map { Data($0.utf8) })
        let ids = try paragraphs.map { try XCTUnwrap($0.numberingID) }
        XCTAssertEqual(Set(ids).count, 1, "Consecutive native items must share one editable numbering instance")
        XCTAssertEqual(exported.numbering.starts[ids[0]], 4)
        XCTAssertEqual(exported.numbering.starts.count, 1)
        XCTAssertTrue(paragraphs.allSatisfy(\.rightToLeft))
        XCTAssertEqual(try exported.visibleNumbers(in: paragraphs), [4, 5, 6])
    }

    func testRestartsGapsAndNonNumberedParagraphsKeepSeparateSequences() async throws {
        let styles: [PinkhaAuthoringBlockStyle] = [
            .numbered(1), .numbered(2), .numbered(1), .numbered(2),
            .paragraph, .numbered(3), .numbered(5), .numbered(6),
            .bullet, .numbered(7), .numbered(8)
        ]
        let blocks = try styles.enumerated().map { index, style in
            PinkhaAuthoringBlock(id: "boundary-\(index)", text: try .init(text: "שורה \(index)"),
                style: style, direction: .rightToLeft)
        }
        let exported = try await export(blocks, name: "list-boundaries")
        let p = exported.main.paragraphs
        XCTAssertEqual(p.count, styles.count)
        let first = try XCTUnwrap(p[0].numberingID)
        let restarted = try XCTUnwrap(p[2].numberingID)
        let interrupted = try XCTUnwrap(p[5].numberingID)
        let gap = try XCTUnwrap(p[6].numberingID)
        let afterBullet = try XCTUnwrap(p[9].numberingID)
        XCTAssertEqual(p[1].numberingID, first)
        XCTAssertEqual(p[3].numberingID, restarted)
        XCTAssertEqual(p[7].numberingID, gap)
        XCTAssertEqual(p[10].numberingID, afterBullet)
        XCTAssertEqual(Set([first, restarted, interrupted, gap, afterBullet]).count, 5)
        XCTAssertNil(p[4].numberingID)
        XCTAssertEqual(p[8].numberingID, 1, "The original bullet definition is retained")
        XCTAssertEqual([first, restarted, interrupted, gap, afterBullet].map { exported.numbering.starts[$0] },
                       [1, 1, 3, 5, 7])
        XCTAssertEqual(exported.numbering.starts.count, 5)
        XCTAssertEqual(try exported.visibleNumbers(in: p.filter { $0.numberingID != nil && $0.numberingID != 1 }),
                       [1, 2, 1, 2, 3, 5, 6, 7, 8])
        XCTAssertEqual(p.map(\.text), (0..<styles.count).map { "שורה \($0)" })
    }

    func testRealFootnoteListsDoNotContinueMainBodyOrAnotherNote() async throws {
        let a = try PinkhaSemanticTextAnchor(spaceID: "numbering-space", objectID: "numbering-object")
        let b = try PinkhaSemanticTextAnchor(spaceID: "numbering-space", objectID: "numbering-object")
        let first = try PinkhaSemanticText(text: "גוף ראשון").capturing(a, range: NSRange(location: 0, length: 3)).after
        let second = try PinkhaSemanticText(text: "גוף שני").capturing(b, range: NSRange(location: 0, length: 3)).after
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "body-a", text: first, style: .numbered(7), direction: .rightToLeft),
            .init(id: "body-b", text: second, style: .numbered(8), direction: .rightToLeft),
            try .init(id: "note-a", text: .init(text: "הערה א"), style: .numbered(1),
                      children: ["note-a-next"], direction: .rightToLeft, footnoteAnchor: a),
            try .init(id: "note-a-next", text: .init(text: "המשך א"), style: .numbered(2), direction: .rightToLeft),
            try .init(id: "note-b", text: .init(text: "הערה ב"), style: .numbered(3),
                      children: ["note-b-next"], direction: .rightToLeft, footnoteAnchor: b),
            try .init(id: "note-b-next", text: .init(text: "המשך ב"), style: .numbered(4), direction: .rightToLeft)
        ]
        let exported = try await export(blocks, name: "footnote-lists")
        let main = exported.main.paragraphs
        let noteA = exported.notes.paragraphs.filter { $0.footnoteID == 1 }
        let noteB = exported.notes.paragraphs.filter { $0.footnoteID == 2 }
        XCTAssertEqual(main.count, 2)
        XCTAssertEqual(noteA.count, 2)
        XCTAssertEqual(noteB.count, 2)
        let mainID = try XCTUnwrap(main.first?.numberingID)
        let aID = try XCTUnwrap(noteA.first?.numberingID)
        let bID = try XCTUnwrap(noteB.first?.numberingID)
        XCTAssertTrue(main.allSatisfy { $0.numberingID == mainID })
        XCTAssertTrue(noteA.allSatisfy { $0.numberingID == aID })
        XCTAssertTrue(noteB.allSatisfy { $0.numberingID == bID })
        XCTAssertEqual(Set([mainID, aID, bID]).count, 3, "Different Word stories must never share list continuation")
        XCTAssertEqual([mainID, aID, bID].map { exported.numbering.starts[$0] }, [7, 1, 3])
        XCTAssertEqual(exported.numbering.starts.count, 3)
        XCTAssertEqual(try exported.visibleNumbers(in: main), [7, 8])
        XCTAssertEqual(try exported.visibleNumbers(in: noteA), [1, 2])
        XCTAssertEqual(try exported.visibleNumbers(in: noteB), [3, 4])
        XCTAssertEqual(main.map(\.text), ["גוף ראשון", "גוף שני"])
        XCTAssertEqual(noteA.map(\.text), [" הערה א", "המשך א"])
        XCTAssertEqual(noteB.map(\.text), [" הערה ב", "המשך ב"])
        XCTAssertEqual(exported.main.footnoteReferences, [1, 2])
    }

    private func export(_ blocks: [PinkhaAuthoringBlock], name: String) async throws -> Exported {
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "numbering-space", objectID: "numbering-object",
            title: "", localeIdentifier: "he-IL", blocks: blocks)
        let url = try await Task.detached {
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(snapshot, format: .docx)
        }.value
        let temporary = url.deletingLastPathComponent()
        defer { try? FileManager.default.removeItem(at: temporary) }
        let extracted = temporary.appendingPathComponent("numbering-readback", isDirectory: true)
        try FileManager.default.createDirectory(at: extracted, withIntermediateDirectories: true)
        try FileManager.default.unzipItem(at: url, to: extracted)
        func read(_ path: String) throws -> XMLReadback {
            let reader = XMLReadback()
            let parser = XMLParser(data: try Data(contentsOf: extracted.appendingPathComponent(path)))
            parser.delegate = reader
            XCTAssertTrue(parser.parse(), "\(path): \(String(describing: parser.parserError))")
            return reader
        }
        let result = try Exported(main: read("word/document.xml"), notes: read("word/footnotes.xml"),
                                  numbering: read("word/numbering.xml"))
        let provenance = try String(contentsOf: extracted.appendingPathComponent("customXml/item1.xml"), encoding: .utf8)
        XCTAssertTrue(provenance.contains("objectID=\"numbering-object\""))
        if let destination = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let folder = URL(fileURLWithPath: destination)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try FileManager.default.copyItem(at: url, to: folder.appendingPathComponent(name + ".docx"))
        }
        return result
    }

    private struct Exported {
        let main: XMLReadback
        let notes: XMLReadback
        let numbering: XMLReadback

        /// Numbering instance semantics from ISO/IEC 29500: each independent
        /// w:num starts at its override, then advances for following paragraphs.
        func visibleNumbers(in paragraphs: [XMLReadback.Paragraph]) throws -> [Int] {
            var next: [Int: Int] = [:]
            return try paragraphs.map { paragraph in
                let id = try XCTUnwrap(paragraph.numberingID)
                let value = try XCTUnwrap(next[id] ?? numbering.starts[id])
                next[id] = value + 1
                return value
            }
        }
    }

    private final class XMLReadback: NSObject, XMLParserDelegate {
        struct Paragraph {
            var text = ""
            var numberingID: Int?
            var footnoteID: Int?
            var rightToLeft = false
        }
        var paragraphs: [Paragraph] = []
        var starts: [Int: Int] = [:]
        var footnoteReferences: [Int] = []
        private var current: Paragraph?
        private var noteID: Int?
        private var instanceID: Int?
        private var readingText = false

        func parser(_ parser: XMLParser, didStartElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?, attributes attributeDict: [String: String]) {
            switch elementName {
            case "w:footnote": noteID = attributeDict["w:id"].flatMap(Int.init)
            case "w:p": current = Paragraph(footnoteID: noteID)
            case "w:numId": current?.numberingID = attributeDict["w:val"].flatMap(Int.init)
            case "w:bidi": current?.rightToLeft = true
            case "w:t": readingText = true
            case "w:br": current?.text += "\n"
            case "w:tab": current?.text += "\t"
            case "w:num": instanceID = attributeDict["w:numId"].flatMap(Int.init)
            case "w:startOverride":
                if let id = instanceID, let value = attributeDict["w:val"].flatMap(Int.init) { starts[id] = value }
            case "w:footnoteReference":
                if let id = attributeDict["w:id"].flatMap(Int.init) { footnoteReferences.append(id) }
            default: break
            }
        }

        func parser(_ parser: XMLParser, foundCharacters string: String) {
            if readingText { current?.text += string }
        }

        func parser(_ parser: XMLParser, didEndElement elementName: String, namespaceURI: String?,
                    qualifiedName qName: String?) {
            switch elementName {
            case "w:p":
                if let paragraph = current { paragraphs.append(paragraph) }
                current = nil
            case "w:footnote": noteID = nil
            case "w:t": readingText = false
            case "w:num": instanceID = nil
            default: break
            }
        }
    }
}
