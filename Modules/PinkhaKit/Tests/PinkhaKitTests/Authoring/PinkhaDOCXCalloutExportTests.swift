import Foundation
#if canImport(FoundationXML)
import FoundationXML
#endif
import XCTest
@testable import PinkhaKit

/// Exercises the original Core projection and original OOXML writer. Native
/// UIKit capture, custom image-icon providers and Word/device rendering have
/// separate acceptance; these fixtures do not substitute those components.
final class PinkhaDOCXCalloutExportTests: XCTestCase {
    private let grey = PinkhaAuthoringTextColor(red: 242, green: 242, blue: 242)
    private let blue = PinkhaAuthoringTextColor(red: 32, green: 64, blue: 224)
    private let green = PinkhaAuthoringTextColor(red: 32, green: 128, blue: 32)

    func testEachExporterMustOptInWithoutChangingNavigationOrFootnoteValidation() throws {
        let block = PinkhaAuthoringBlock(id: "callout", text: try .init(text: "מקור"),
            callout: .init(icon: .emoji("💡"), backgroundColor: grey))
        let source = snapshot([block])
        XCTAssertThrowsError(try source.validated()) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("native callout"))
        }
        XCTAssertThrowsError(try source.validated(supportsImages: true, supportsTextColors: true)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("native callout"))
        }
        XCTAssertNoThrow(try source.validated(requireExportable: false))
        XCTAssertNoThrow(try source.validated(supportsCallouts: true))
        XCTAssertTrue(try PinkhaFootnoteProjection(snapshot: source).issues.isEmpty)
        let parts = try PinkhaDOCXExport.parts(for: source)
        XCTAssertEqual(try read(parts, "word/document.xml").paragraphs.first?.fill, "F2F2F2")
        XCTAssertEqual(source.blocks.first?.callout, block.callout)
    }

    func testOriginalUnicodeLinksColorsAndOffsetsSurviveTheSeparateIconRun() throws {
        let original = "עִיּוּן English e\u{0301} <&> 😀\tסוף\nשורה"
        let link = try XCTUnwrap(URL(string: "https://example.org/source?x=1&y=2"))
        let english = (original as NSString).range(of: "English")
        let block = PinkhaAuthoringBlock(id: "callout-e\u{0301}", text: try .init(text: original),
            inlineStyles: [.init(range: english, styles: [.bold, .italic], link: link, textColor: green)],
            direction: .rightToLeft, alignment: .justified,
            indentationLevel: 2, indentationPoints: 48, textColor: blue,
            callout: .init(icon: .emoji("💡"), backgroundColor: grey))
        let source = snapshot([block])
        let parts = try PinkhaDOCXExport.parts(for: source)
        let body = try read(parts, "word/document.xml")
        let paragraph = try XCTUnwrap(body.paragraphs.first)
        XCTAssertEqual(Data(paragraph.text.utf8), Data(("💡 " + original).utf8))
        XCTAssertEqual(paragraph.fill, "F2F2F2")
        XCTAssertTrue(paragraph.rtl)
        XCTAssertEqual(paragraph.alignment, "both")
        XCTAssertEqual(paragraph.leadingIndent, "960")
        let styled = try XCTUnwrap(paragraph.runs.first { $0.text == "English" })
        XCTAssertTrue(styled.bold)
        XCTAssertTrue(styled.italic)
        XCTAssertEqual(styled.color, green.hexRGB)
        let relationshipID = try XCTUnwrap(styled.link)
        let relationships = try read(parts, "word/_rels/document.xml.rels")
        XCTAssertEqual(relationships.elements["Relationship"]?.first { $0["Id"] == relationshipID }?["Target"],
                       link.absoluteString)
        XCTAssertEqual(paragraph.runs.first?.text, "💡 ")
        XCTAssertNil(paragraph.runs.first?.color)
        XCTAssertNil(paragraph.runs.first?.link)
        let metadata = try read(parts, "customXml/item1.xml")
        XCTAssertEqual(metadata.elements["callout"], [["iconKind": "emoji", "iconText": "💡", "backgroundRGB": "F2F2F2"]])
        XCTAssertEqual(metadata.elements["block"]?.map { Data(($0["id"] ?? "").utf8) }, [Data(block.id.utf8)])
        XCTAssertEqual(Data(source.blocks[0].text.text.utf8), Data(original.utf8))
        XCTAssertEqual(source.blocks[0].inlineStyles[0].range, english)
        try persist(parts, name: "hebrew-styled")
    }

    func testCalloutsInOriginalTableCellsAndFootnotesKeepCanonicalPlacement() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "callout-space", objectID: "callout-document",
            id: XCTUnwrap(UUID(uuidString: "10203040-5060-7080-9010-203040506070")))
        let referenceText = try PinkhaSemanticText(text: "מָקוֹר אחריו").capturing(anchor,
            range: ("מָקוֹר אחריו" as NSString).range(of: "מָקוֹר")).after
        let table = PinkhaAuthoringTable(columnIDs: ["original-left", "original-right"],
            rows: [.init(id: "original-row", isHeader: true, cellBlockIDs: ["cell-callout", "cell-plain"])])
        let source = try snapshot([
            .init(id: "body-callout", text: referenceText, direction: .rightToLeft, textColor: blue,
                  callout: .init(icon: .emoji("📖"), backgroundColor: grey)),
            .init(id: "table", text: .init(text: ""), children: ["cell-callout", "cell-plain"], table: table),
            .init(id: "cell-callout", text: .init(text: "תא e\u{0301}"), direction: .rightToLeft,
                  callout: .init(icon: .emoji("💡"), backgroundColor: green)),
            .init(id: "cell-plain", text: .init(text: "plain cell"), direction: .leftToRight),
            .init(id: "note-callout", text: .init(text: "הֶעָרָה English\nסוף"), direction: .rightToLeft,
                  footnoteAnchor: anchor, callout: .init(icon: .emoji("✍️"), backgroundColor: grey))
        ])
        let projection = try PinkhaFootnoteProjection(snapshot: source)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 1)
        let parts = try PinkhaDOCXExport.parts(for: source)
        let body = try read(parts, "word/document.xml")
        let notes = try read(parts, "word/footnotes.xml")
        XCTAssertEqual(body.elements["w:tbl"]?.count, 1)
        XCTAssertEqual(body.elements["w:footnoteReference"]?.compactMap { $0["w:id"] }, ["1"])
        XCTAssertEqual(notes.elements["w:footnoteRef"]?.count, 1)
        XCTAssertEqual(body.paragraphs.filter { $0.fill != nil }.map(\.text), ["📖 מָקוֹר אחריו", "💡 תא e\u{0301}"])
        XCTAssertEqual(notes.paragraphs.filter { $0.fill != nil }.map(\.text), [" ✍️ הֶעָרָה English\nסוף"])
        XCTAssertFalse(body.runs.map(\.text).joined().contains("הֶעָרָה"))
        XCTAssertFalse(notes.runs.map(\.text).joined().contains("plain cell"))
        XCTAssertEqual(body.runs.first { $0.noteID == "1" }?.color, blue.hexRGB)
        let metadata = try read(parts, "customXml/item1.xml")
        XCTAssertEqual(metadata.elements["callout"]?.count, 3)
        XCTAssertEqual(metadata.elements["block"]?.compactMap { $0["id"] }, source.blocks.map(\.id))
        XCTAssertEqual(metadata.elements["column"]?.compactMap { $0["id"] }, table.columnIDs)
        XCTAssertEqual(metadata.elements["cell"]?.compactMap { $0["blockID"] }, ["cell-callout", "cell-plain"])
        try persist(parts, name: "table-and-note")
    }

    func testNativeImageIconIDIsExplicitlyRefusedAndNeverReplacedByAnEmoji() throws {
        let imageID = "native-image-e\u{0301}-not-a-file-object"
        let callout = PinkhaAuthoringCallout(icon: .imageID(imageID), backgroundColor: grey)
        let source = snapshot([.init(id: "image-callout", text: try .init(text: "must survive"), callout: callout)])
        XCTAssertNoThrow(try source.validated(requireExportable: false))
        XCTAssertNoThrow(try source.validated(supportsCallouts: true))
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: source)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("native callout image icon"))
        }
        guard case .imageID(let retained) = try XCTUnwrap(source.blocks.first?.callout).icon else {
            return XCTFail("Original image icon identity was replaced")
        }
        XCTAssertEqual(Data(retained.utf8), Data(imageID.utf8))
        XCTAssertEqual(source.blocks.first?.text.text, "must survive")
    }

    func testCalloutMetadataCannotDisguiseAnotherNativeBlockKind() throws {
        let callout = PinkhaAuthoringCallout(icon: .emoji("💡"), backgroundColor: grey)
        let table = PinkhaAuthoringTable(columnIDs: ["column"],
            rows: [.init(id: "row", isHeader: false, cellBlockIDs: [nil])])
        let invalid = [
            PinkhaAuthoringBlock(id: "heading", text: try .init(text: "heading"), style: .heading(2), callout: callout),
            PinkhaAuthoringBlock(id: "table", text: try .init(text: ""), table: table, callout: callout)
        ]
        for block in invalid {
            XCTAssertThrowsError(try snapshot([block]).validated(requireExportable: false)) {
                XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
            }
            XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: snapshot([block])))
        }
        for icon in [PinkhaAuthoringCallout.Icon.emoji(""), .emoji(" \n\t"), .imageID("")] {
            let block = PinkhaAuthoringBlock(id: "invalid-icon", text: try .init(text: "body"),
                callout: .init(icon: icon, backgroundColor: grey))
            XCTAssertThrowsError(try snapshot([block]).validated(supportsCallouts: true)) {
                XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
            }
        }
    }

    func testResolvedOriginalEmojiContractDoesNotInventAUnicodeEmojiValidator() throws {
        // The original Emoji initializer accepts every trimmed nonempty string.
        // Its native caller supplies the resolved value, including the lamp.
        for value in ["💡", "A&B<source> e\u{0301}", "א\tב\nג\rד"] {
            let callout = PinkhaAuthoringCallout(icon: .emoji(value), backgroundColor: grey)
            let parts = try PinkhaDOCXExport.parts(for: snapshot([
                .init(id: "callout", text: .init(text: "body"), callout: callout)
            ]))
            let body = try read(parts, "word/document.xml")
            XCTAssertEqual(Data(body.runs.map(\.text).joined().utf8), Data((value + " body").utf8))
            let metadata = try read(parts, "customXml/item1.xml")
            XCTAssertEqual(metadata.elements["callout"]?.first?["iconKind"], "emoji")
            XCTAssertEqual(Data((metadata.elements["callout"]?.first?["iconText"] ?? "").utf8), Data(value.utf8))
        }
    }

    func testCalloutOptInPreservesOriginalColorRangeAndUnsupportedContentGates() throws {
        let callout = PinkhaAuthoringCallout(icon: .emoji("💡"), backgroundColor: grey)
        let colored = snapshot([.init(id: "body", text: try .init(text: "צבע"), textColor: blue, callout: callout)])
        XCTAssertThrowsError(try colored.validated(supportsCallouts: true)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("text color"))
        }
        XCTAssertNoThrow(try colored.validated(supportsTextColors: true, supportsCallouts: true))
        let parts = try PinkhaDOCXExport.parts(for: colored)
        XCTAssertEqual(try read(parts, "word/document.xml").runs.first { $0.text == "צבע" }?.color, blue.hexRGB)
        let restricted = snapshot(colored.blocks, restrictions: ["original unknown presentation"])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: restricted)) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("original unknown presentation"))
        }
        let splitScalar = snapshot([.init(id: "body", text: try .init(text: "😀"),
            inlineStyles: [.init(range: NSRange(location: 0, length: 1), styles: .bold)], callout: callout)])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: splitScalar))
        let foreign = try PinkhaSemanticTextAnchor(spaceID: "another-space", objectID: "callout-document")
        let wrongDocument = snapshot([.init(id: "note", text: try .init(text: "note"),
                                           footnoteAnchor: foreign, callout: callout)])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: wrongDocument)) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .wrongDocument)
        }
    }

    func testLongOriginalDocumentKeepsEveryCalloutAndOrdinaryBlockInOrder() throws {
        let blocks = try (0..<1024).map { index in
            PinkhaAuthoringBlock(id: "native-\(index)", text: try .init(text: "מָקוֹר \(index) e\u{0301} 😀"),
                direction: index.isMultiple(of: 2) ? .rightToLeft : .leftToRight,
                callout: index.isMultiple(of: 2) ? .init(icon: .emoji("💡"), backgroundColor: grey) : nil)
        }
        let source = snapshot(blocks)
        let parts = try PinkhaDOCXExport.parts(for: source)
        let body = try read(parts, "word/document.xml")
        XCTAssertEqual(body.paragraphs.count, blocks.count)
        XCTAssertEqual(body.paragraphs.map { Data($0.text.utf8) }, blocks.enumerated().map {
            Data((($0.offset.isMultiple(of: 2) ? "💡 " : "") + $0.element.text.text).utf8)
        })
        XCTAssertEqual(body.paragraphs.filter { $0.fill != nil }.count, 512)
        let metadata = try read(parts, "customXml/item1.xml")
        XCTAssertEqual(metadata.elements["block"]?.compactMap { $0["id"] }, blocks.map(\.id))
        XCTAssertEqual(metadata.elements["callout"]?.count, 512)
        XCTAssertEqual(source.blocks.map { Data($0.text.text.utf8) }, blocks.map { Data($0.text.text.utf8) })
        try persist(parts, name: "long-document")
    }

    func testNoCalloutKeepsOriginalDocumentAndProvenanceBytes() throws {
        let parts = try PinkhaDOCXExport.parts(for: snapshot([
            .init(id: "original", text: .init(text: "Original & e\u{0301}"), direction: .leftToRight)
        ]))
        let declaration = "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        let namespaces = "xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\" xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\""
        let paragraph = "<w:p><w:pPr><w:jc w:val=\"left\"/></w:pPr><w:r><w:t xml:space=\"preserve\">Original &amp; e\u{0301}</w:t></w:r></w:p>"
        let section = "<w:sectPr><w:footnotePr><w:numFmt w:val=\"decimal\"/><w:numRestart w:val=\"continuous\"/></w:footnotePr><w:pgSz w:w=\"11906\" w:h=\"16838\"/><w:pgMar w:top=\"1134\" w:right=\"1134\" w:bottom=\"1134\" w:left=\"1134\" w:header=\"567\" w:footer=\"567\"/></w:sectPr>"
        XCTAssertEqual(parts["word/document.xml"], Data((declaration + "<w:document \(namespaces)><w:body>\(paragraph)\(section)</w:body></w:document>").utf8))
        XCTAssertEqual(parts["customXml/item1.xml"], Data((declaration + "<pinkhaExport xmlns=\"urn:pinkha:export:1\" spaceID=\"callout-space\" objectID=\"callout-document\"><block id=\"original\"></block></pinkhaExport>").utf8))
        XCTAssertEqual(parts.count, 10)
        for (path, data) in parts {
            XCTAssertFalse(String(decoding: data, as: UTF8.self).contains("<callout"), path)
            _ = try read(parts, path)
        }
        try persist(parts, name: "no-callout")
    }

    @MainActor
    func testAlreadyCancelledExportDoesNotReturnPartialCalloutParts() async throws {
        let source = snapshot([.init(id: "callout", text: try .init(text: "original"),
            callout: .init(icon: .emoji("💡"), backgroundColor: grey))])
        // Both tasks use the original MainActor serial executor. Cancellation
        // occurs before this task first suspends, so the child has not run yet.
        let work = Task { @MainActor in try PinkhaDOCXExport.parts(for: source) }
        work.cancel()
        switch await work.result {
        case .success: XCTFail("Cancelled export returned parts")
        case .failure(let error): XCTAssertTrue(error is CancellationError)
        }
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock], restrictions: [String] = []) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "callout-space", objectID: "callout-document", title: "",
              localeIdentifier: "he-IL", blocks: blocks, exportRestrictions: restrictions)
    }

    private func read(_ parts: [String: Data], _ path: String) throws -> Readback {
        let result = Readback()
        let parser = XMLParser(data: try XCTUnwrap(parts[path], path))
        parser.delegate = result
        guard parser.parse() else {
            throw NSError(domain: "PinkhaDOCXCalloutExportTests.XML", code: 1,
                userInfo: [NSLocalizedDescriptionKey: "\(path): \(String(describing: parser.parserError))"])
        }
        return result
    }

    private func persist(_ parts: [String: Data], name: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_CALLOUT_ARTIFACTS"] else { return }
        let directory = URL(fileURLWithPath: root).appendingPathComponent(name, isDirectory: true)
        for (path, data) in parts {
            let target = directory.appendingPathComponent(path)
            try FileManager.default.createDirectory(at: target.deletingLastPathComponent(), withIntermediateDirectories: true)
            try data.write(to: target, options: .atomic)
        }
    }

    private final class Readback: NSObject, XMLParserDelegate {
        struct Run {
            var text = ""
            var color: String?
            var link: String?
            var noteID: String?
            var bold = false
            var italic = false
        }
        struct Paragraph {
            var fill: String?
            var rtl = false
            var alignment: String?
            var leadingIndent: String?
            var runs: [Run] = []
            var text: String { runs.map(\.text).joined() }
        }
        var elements: [String: [[String: String]]] = [:]
        var paragraphs: [Paragraph] = []
        var runs: [Run] = []
        private var paragraphIndex: Int?
        private var run: Run?
        private var link: String?
        private var inText = false

        func parser(_ parser: XMLParser, didStartElement name: String, namespaceURI: String?,
                    qualifiedName: String?, attributes: [String: String]) {
            elements[name, default: []].append(attributes)
            switch name {
            case "w:p":
                paragraphs.append(Paragraph())
                paragraphIndex = paragraphs.count - 1
            case "w:shd":
                if let paragraphIndex { paragraphs[paragraphIndex].fill = attributes["w:fill"] }
            case "w:bidi":
                if let paragraphIndex { paragraphs[paragraphIndex].rtl = true }
            case "w:jc":
                if let paragraphIndex { paragraphs[paragraphIndex].alignment = attributes["w:val"] }
            case "w:ind":
                if let paragraphIndex { paragraphs[paragraphIndex].leadingIndent = attributes["w:start"] }
            case "w:hyperlink": link = attributes["r:id"]
            case "w:r": run = Run(link: link)
            case "w:t": inText = true
            case "w:tab": run?.text += "\t"
            case "w:br": run?.text += "\n"
            case "w:color": run?.color = attributes["w:val"]
            case "w:b": run?.bold = true
            case "w:i": run?.italic = true
            case "w:footnoteReference": run?.noteID = attributes["w:id"]
            default: break
            }
        }

        func parser(_ parser: XMLParser, foundCharacters string: String) {
            if inText { run?.text += string }
        }

        func parser(_ parser: XMLParser, didEndElement name: String, namespaceURI: String?, qualifiedName: String?) {
            if name == "w:t" { inText = false }
            if name == "w:r" {
                if let run {
                    runs.append(run)
                    if let paragraphIndex { paragraphs[paragraphIndex].runs.append(run) }
                }
                run = nil
            }
            if name == "w:hyperlink" { link = nil }
            if name == "w:p" { paragraphIndex = nil }
        }
    }
}
