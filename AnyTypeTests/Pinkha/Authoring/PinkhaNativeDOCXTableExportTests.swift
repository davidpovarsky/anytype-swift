import Foundation
import PDFKit
import XCTest
import PinkhaKit
import ZIPFoundation
#if canImport(FoundationXML)
import FoundationXML
#endif
#if canImport(Anytype)
@testable import Anytype
#endif

/// New table-specific contracts through the original DOCX projection and ZIP adapter.
/// These checks do not substitute for Word/Pages or the original mounted App.
final class PinkhaNativeDOCXTableExportTests: XCTestCase {
    func testNativeMatrixKeepsEditableCellsAndExactPhysicalColumnOrder() async throws {
        for locale in ["he-IL", "en-US"] {
            let table = PinkhaAuthoringTable(columnIDs: ["column-z", "column-a"], rows: [
                .init(id: "row-2", isHeader: true, cellBlockIDs: ["cell-he", nil]),
                .init(id: "row-1", isHeader: false, cellBlockIDs: ["cell-en", "cell-last"])
            ])
            let texts = ["מָקוֹר Latin🙂", "English\t123\nNext", "סוֹף"]
            let cells = [
                try cell("cell-he", texts[0], direction: .rightToLeft),
                try cell("cell-en", texts[1], direction: .leftToRight),
                try cell("cell-last", texts[2], direction: .rightToLeft)
            ]
            let value = snapshot([try root("matrix", table)] + cells, locale: locale)
            let parts = try await verified(value, name: "matrix-" + locale)
            let document = try xml(try XCTUnwrap(parts["word/document.xml"]))
            let tables = document.descendants("w:tbl")
            XCTAssertEqual(tables.count, 1, "Native cells must be an editable table, not loose paragraphs")
            guard let actual = tables.first else { continue }
            XCTAssertTrue(actual.descendants("w:bidiVisual").isEmpty,
                          "Original physical columns remain left-to-right even for Hebrew text")
            XCTAssertEqual(actual.descendants("w:gridCol").count, 2)
            let rows = actual.children.filter { $0.name == "w:tr" }
            XCTAssertEqual(rows.count, 2)
            guard rows.count == 2 else { continue }
            let first = rows[0].children.filter { $0.name == "w:tc" }
            let second = rows[1].children.filter { $0.name == "w:tc" }
            XCTAssertEqual(first.map(\.wordText), [texts[0], ""])
            XCTAssertEqual(second.map(\.wordText), [texts[1], texts[2]])
            XCTAssertEqual(document.wordText, texts.joined(), "Each real cell is rendered exactly once")
            XCTAssertTrue((first + second).allSatisfy { !$0.descendants("w:p").isEmpty })
            XCTAssertEqual(first.first?.descendants("w:bidi").count, 1)
            XCTAssertEqual(second.first?.descendants("w:bidi").count, 0)
            let provenance = try xml(try XCTUnwrap(parts["customXml/item1.xml"]))
            XCTAssertEqual(provenance.descendants("block").compactMap { $0.attributes["id"] },
                           ["matrix", "cell-he", "cell-en", "cell-last"])
            XCTAssertEqual(provenance.descendants("column").compactMap { $0.attributes["id"] },
                           table.columnIDs)
            XCTAssertEqual(provenance.descendants("row").compactMap { $0.attributes["id"] },
                           ["row-2", "row-1"])
            let positions = provenance.descendants("cell")
            XCTAssertEqual(positions.count, 4)
            if positions.count == 4 {
                XCTAssertNil(positions[1].attributes["blockID"], "An absent native cell gets no invented ID")
                XCTAssertEqual(positions.map { $0.attributes["columnID"] },
                               ["column-z", "column-a", "column-z", "column-a"])
            }
            XCTAssertEqual(value.blocks.count, 4)
            XCTAssertEqual(value.blocks.first?.table, table)
            XCTAssertEqual(Array(value.blocks[1].text.text.utf8), Array(texts[0].utf8))
        }
    }

    func testOriginalCellLinksAndFootnotesKeepTheirCanonicalPlacement() async throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "table-space", objectID: "table-document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000081")!)
        let text = "שָׁלוֹם Latin🙂 סוֹף"
        let selected = (text as NSString).range(of: "Latin🙂")
        let semantic = try PinkhaSemanticText(text: text).capturing(anchor, range: selected).after
        let link = try XCTUnwrap(URL(string: "https://example.org/table?chapter=1&lang=he"))
        let spans = [PinkhaAuthoringSpan(range: selected, styles: [.bold, .underline], link: link)]
        let table = PinkhaAuthoringTable(columnIDs: ["col-one", "col-two"], rows: [
            .init(id: "row", isHeader: false, cellBlockIDs: ["source-cell", "other-cell"])
        ])
        let noteText = "הערת שׁוּלַיִם — note"
        let note = PinkhaAuthoringBlock(id: "note", text: try .init(text: noteText),
            inlineStyles: [.init(range: (noteText as NSString).range(of: "note"), styles: .italic, link: link)],
            footnoteAnchor: anchor)
        let value = snapshot([try root("source-table", table),
            .init(id: "source-cell", text: semantic, inlineStyles: spans, direction: .rightToLeft),
            try cell("other-cell", "Other", direction: .leftToRight), note])
        let parts = try await verified(value, name: "cell-note-links")
        let document = try xml(try XCTUnwrap(parts["word/document.xml"]))
        let tables = document.descendants("w:tbl")
        XCTAssertEqual(tables.count, 1)
        guard let actual = tables.first else { return }
        let cells = actual.descendants("w:tc")
        XCTAssertEqual(cells.count, 2)
        guard cells.count == 2 else { return }
        XCTAssertEqual(cells[0].wordText, text)
        XCTAssertEqual(cells[0].descendants("w:footnoteReference").map { $0.attributes["w:id"] }, ["1"])
        XCTAssertTrue(cells[1].descendants("w:footnoteReference").isEmpty)
        XCTAssertEqual(cells[0].descendants("w:r").first { $0.wordText == "Latin🙂" }?.traits,
                       [.bold, .underline])
        XCTAssertEqual(cells[0].descendants("w:hyperlink").count, 1)
        let notes = try xml(try XCTUnwrap(parts["word/footnotes.xml"]))
        XCTAssertTrue(notes.wordText.hasSuffix(noteText))
        XCTAssertEqual(notes.descendants("w:footnoteRef").count, 1)
        XCTAssertFalse(document.wordText.contains(noteText))
        for path in ["word/_rels/document.xml.rels", "word/_rels/footnotes.xml.rels"] {
            let relationships = try xml(try XCTUnwrap(parts[path]))
            XCTAssertEqual(relationships.descendants("Relationship").filter {
                $0.attributes["TargetMode"] == "External"
            }.map { $0.attributes["Target"] }, [link.absoluteString])
        }
        XCTAssertEqual(value.blocks[1].text, semantic)
        XCTAssertEqual(value.blocks[1].inlineStyles, spans)
        XCTAssertFalse(String(decoding: parts["word/document.xml"]!, as: UTF8.self).contains("pinkha-anchor"))
    }

    func testFootnoteTableUsesOriginalMarkerAndEachCellExactlyOnce() async throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "table-space", objectID: "table-document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000082")!)
        let reference = try PinkhaSemanticText(text: "מקור").capturing(anchor,
            range: .init(location: 0, length: 4)).after
        let table = PinkhaAuthoringTable(columnIDs: ["note-column-2", "note-column-1"], rows: [
            .init(id: "note-row", isHeader: false, cellBlockIDs: ["note-cell-2", "note-cell-1"])
        ])
        let value = snapshot([.init(id: "reference", text: reference),
            try root("note-table", table, note: anchor, indentationPoints: 40),
            try cell("note-cell-2", "הערה א", direction: .rightToLeft, indentationPoints: 40),
            try cell("note-cell-1", "Note B", direction: .leftToRight, indentationPoints: 40)])
        let parts = try await verified(value, name: "table-footnote-body")
        let document = try xml(try XCTUnwrap(parts["word/document.xml"]))
        let notes = try xml(try XCTUnwrap(parts["word/footnotes.xml"]))
        XCTAssertTrue(document.descendants("w:tbl").isEmpty)
        XCTAssertEqual(document.wordText, "מקור")
        XCTAssertEqual(document.descendants("w:footnoteReference").map { $0.attributes["w:id"] }, ["1"])
        let note = try XCTUnwrap(notes.descendants("w:footnote").first { $0.attributes["w:id"] == "1" })
        XCTAssertEqual(note.descendants("w:tbl").count, 1)
        guard let actual = note.descendants("w:tbl").first else { return }
        XCTAssertEqual(note.descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(note.children.first?.name, "w:p", "The original note marker leads the table")
        XCTAssertEqual(note.children.first?.descendants("w:footnoteRef").count, 1)
        XCTAssertEqual(actual.descendants("w:tc").map(\.wordText), ["הערה א", "Note B"])
        XCTAssertEqual(note.wordText, " הערה אNote B")
        XCTAssertFalse(actual.descendants("w:ind").contains { $0.attributes["w:start"] == "800" },
                       "Footnote root indentation must not be counted again inside cells")
    }

    func testLongRowsRemainSplittableAndOnlyLeadingHeadersRepeat() async throws {
        let long = String(repeating: "שָׁלוֹם Latin🙂\n", count: 400)
        let table = PinkhaAuthoringTable(columnIDs: ["column"], rows: [
            .init(id: "head-first", isHeader: true, cellBlockIDs: ["first"]),
            .init(id: "long-row", isHeader: false, cellBlockIDs: ["long"]),
            .init(id: "head-later", isHeader: true, cellBlockIDs: ["last"])
        ])
        let value = snapshot([try root("long-table", table, indentationPoints: 20),
            try cell("first", "כותרת", direction: .rightToLeft, indentationPoints: 20),
            try cell("long", long, direction: .rightToLeft, indentationPoints: 20),
            try cell("last", "כותרת מאוחרת", direction: .rightToLeft, indentationPoints: 20)])
        let parts = try await verified(value, name: "long-row-and-headers")
        let document = try xml(try XCTUnwrap(parts["word/document.xml"]))
        XCTAssertEqual(document.descendants("w:tbl").count, 1)
        guard let actual = document.descendants("w:tbl").first else { return }
        let rows = actual.children.filter { $0.name == "w:tr" }
        XCTAssertEqual(rows.count, 3)
        guard rows.count == 3 else { return }
        XCTAssertEqual(rows.map { $0.descendants("w:tblHeader").count }, [1, 0, 0])
        XCTAssertEqual(rows[1].wordText, long)
        XCTAssertEqual(rows[0].descendants("w:shd").count, 1)
        XCTAssertEqual(rows[2].descendants("w:shd").count, 1,
                       "A later native header flag remains visible without claiming repeated-header semantics")
        XCTAssertTrue(actual.descendants("w:cantSplit").isEmpty,
                      "Word's documented cantSplit overflow behavior can cut off long rows")
        XCTAssertTrue(actual.descendants("w:trHeight").isEmpty)
        XCTAssertTrue(actual.descendants("w:noWrap").isEmpty)
        let widths = actual.descendants("w:gridCol").compactMap { Int($0.attributes["w:w"] ?? "") }
        XCTAssertEqual(widths.count, 1)
        XCTAssertTrue(widths.allSatisfy { $0 > 0 })
        XCTAssertEqual(widths.reduce(0, +), 11906 - 1134 - 1134 - 400)
        let provenance = try xml(try XCTUnwrap(parts["customXml/item1.xml"]))
        XCTAssertEqual(provenance.descendants("row").map { $0.attributes["isHeader"] },
                       ["true", "false", "true"])
    }

    func testWordColumnLimitAndUnrepresentableNativeMetadataRefuseExplicitly() throws {
        let excessive = PinkhaAuthoringTable(columnIDs: (0..<64).map { "column-\($0)" },
            rows: [.init(id: "row", isHeader: false, cellBlockIDs: Array(repeating: nil, count: 64))])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: snapshot([try root("too-wide", excessive)]))) {
            guard case .unsupportedBlock = $0 as? PinkhaDocumentExportError else {
                return XCTFail("Word's 63-cell limit must have an explicit unsupported-block result: \($0)")
            }
        }
        let badMetadata = PinkhaAuthoringTable(columnIDs: ["column"],
            rows: [.init(id: "native\u{0001}row", isHeader: false, cellBlockIDs: [nil])])
        XCTAssertThrowsError(try PinkhaDOCXExport.parts(for: snapshot([try root("bad-metadata", badMetadata)]))) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
    }

    func testAdjacentOriginalTablesStaySeparateInDocumentAndFootnote() async throws {
        func matrix(_ id: String, _ cellID: String) -> PinkhaAuthoringTable {
            .init(columnIDs: [id + "-column"], rows: [
                .init(id: id + "-row", isHeader: false, cellBlockIDs: [cellID])
            ])
        }
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "table-space", objectID: "table-document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000083")!)
        let referenceText = "ראשית"
        let reference = try PinkhaSemanticText(text: referenceText).capturing(anchor,
            range: .init(location: 0, length: (referenceText as NSString).length)).after
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "reference", text: reference),
            try root("body-first", matrix("body-first", "body-cell-first")),
            try cell("body-cell-first", "טבלה ראשונה", direction: .rightToLeft),
            try root("body-second", matrix("body-second", "body-cell-second")),
            try cell("body-cell-second", "Second table", direction: .leftToRight),
            try cell("between", "פסקה מקורית בין טבלאות", direction: .rightToLeft),
            try root("body-third", matrix("body-third", "body-cell-third")),
            try cell("body-cell-third", "טבלה שלישית", direction: .rightToLeft),
            .init(id: "note-root", text: try .init(text: "הקדמת הערה"),
                  children: ["note-first", "note-second"], footnoteAnchor: anchor),
            try root("note-first", matrix("note-first", "note-cell-first")),
            try cell("note-cell-first", "הערה א", direction: .rightToLeft),
            try root("note-second", matrix("note-second", "note-cell-second")),
            try cell("note-cell-second", "Note B", direction: .leftToRight)
        ]
        let value = snapshot(blocks)
        let parts = try await verified(value, name: "adjacent-original-tables")
        let document = try xml(try XCTUnwrap(parts["word/document.xml"]))
        let body = try XCTUnwrap(document.descendants("w:body").first)
        XCTAssertEqual(body.children.map(\.name),
                       ["w:p", "w:tbl", "w:p", "w:tbl", "w:p", "w:tbl", "w:sectPr"],
                       "Word merges adjacent same-style tables unless an intervening paragraph separates them")
        XCTAssertEqual(body.descendants("w:tbl").map(\.wordText),
                       ["טבלה ראשונה", "Second table", "טבלה שלישית"])
        XCTAssertEqual(body.wordText, referenceText + "טבלה ראשונהSecond tableפסקה מקורית בין טבלאותטבלה שלישית")
        XCTAssertEqual(body.descendants("w:footnoteReference").map { $0.attributes["w:id"] }, ["1"])
        if body.children.map(\.name) == ["w:p", "w:tbl", "w:p", "w:tbl", "w:p", "w:tbl", "w:sectPr"] {
            XCTAssertEqual(body.children[2].wordText, "")
            XCTAssertTrue(body.children[2].descendants("w:r").isEmpty,
                          "The structural separator must not fabricate source text")
            XCTAssertEqual(body.children[4].wordText, "פסקה מקורית בין טבלאות")
        }

        let footnotes = try xml(try XCTUnwrap(parts["word/footnotes.xml"]))
        let note = try XCTUnwrap(footnotes.descendants("w:footnote").first { $0.attributes["w:id"] == "1" })
        XCTAssertEqual(note.children.map(\.name), ["w:p", "w:tbl", "w:p", "w:tbl"],
                       "Independent original tables remain separate inside a single native footnote")
        XCTAssertEqual(note.descendants("w:tbl").map(\.wordText), ["הערה א", "Note B"])
        XCTAssertEqual(note.wordText, " הקדמת הערההערה אNote B")
        XCTAssertEqual(note.descendants("w:footnoteRef").count, 1)
        if note.children.map(\.name) == ["w:p", "w:tbl", "w:p", "w:tbl"] {
            XCTAssertEqual(note.children[2].wordText, "")
            XCTAssertTrue(note.children[2].descendants("w:r").isEmpty)
        }
        let provenance = try xml(try XCTUnwrap(parts["customXml/item1.xml"]))
        XCTAssertEqual(provenance.descendants("block").compactMap { $0.attributes["id"] },
                       blocks.map(\.id), "Structural separators are not invented native blocks")
        XCTAssertEqual(provenance.descendants("table").count, 5)
    }

    func testOneOriginalSnapshotExportsCoherentEditableDOCXAndLinkedPDF() async throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "table-space", objectID: "table-document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000084")!)
        let sourceText = "SOURCE_CROSS_42"
        let range = NSRange(location: 0, length: (sourceText as NSString).length)
        let semantic = try PinkhaSemanticText(text: sourceText).capturing(anchor, range: range).after
        let link = try XCTUnwrap(URL(string: "https://example.org/original-table?chapter=42&lang=he"))
        let first = PinkhaAuthoringTable(columnIDs: ["physical-left", "physical-right"], rows: [
            .init(id: "header", isHeader: true, cellBlockIDs: ["heading-he", "heading-en"]),
            .init(id: "sparse", isHeader: false, cellBlockIDs: ["source", nil])
        ])
        let second = PinkhaAuthoringTable(columnIDs: ["next-column"], rows: [
            .init(id: "next-row", isHeader: false, cellBlockIDs: ["next-cell"])
        ])
        let hebrew = "כּוֹתֶרֶת מָקוֹר"
        let blocks: [PinkhaAuthoringBlock] = [
            try root("first-table", first),
            try cell("heading-he", hebrew, direction: .rightToLeft),
            try cell("heading-en", "HEADER_CROSS_42", direction: .leftToRight),
            .init(id: "source", text: semantic,
                  inlineStyles: [.init(range: range, styles: [.bold, .underline], link: link)],
                  direction: .leftToRight),
            try root("next-table", second),
            try cell("next-cell", "NEXT_CROSS_42", direction: .leftToRight),
            .init(id: "note", text: try .init(text: "FOOTNOTE_CROSS_42"),
                  direction: .leftToRight, footnoteAnchor: anchor)
        ]
        let value = snapshot(blocks)
        let beforeParts = try await Task.detached { try PinkhaDOCXExport.parts(for: value) }.value
        let pdfURL = try await Task.detached {
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(value, format: .pdf)
        }.value
        defer { try? FileManager.default.removeItem(at: pdfURL.deletingLastPathComponent()) }
        let pdfData = try Data(contentsOf: pdfURL)
        try save(pdfData, name: "coherent-native-table.pdf")
        let pdf = try XCTUnwrap(PDFDocument(data: pdfData))
        XCTAssertGreaterThan(pdf.pageCount, 0)
        var selected: [String: (PDFPage, CGRect)] = [:]
        for token in ["HEADER_CROSS_42", sourceText, "NEXT_CROSS_42", "FOOTNOTE_CROSS_42"] {
            let matches = pdf.findString(token, withOptions: [])
            XCTAssertEqual(matches.count, 1, "Original cell and note text must occur exactly once")
            let match = try XCTUnwrap(matches.first)
            let page = try XCTUnwrap(match.pages.first)
            XCTAssertEqual(match.pages.count, 1)
            let bounds = match.bounds(for: page)
            XCTAssertFalse(bounds.isNull || bounds.isEmpty)
            selected[token] = (page, bounds)
        }
        let header = try XCTUnwrap(selected["HEADER_CROSS_42"])
        let source = try XCTUnwrap(selected[sourceText])
        let next = try XCTUnwrap(selected["NEXT_CROSS_42"])
        XCTAssertTrue(header.0 === source.0 && source.0 === next.0)
        XCTAssertGreaterThan(header.1.minX, header.0.bounds(for: .mediaBox).midX)
        XCTAssertLessThan(source.1.maxX, source.0.bounds(for: .mediaBox).midX)
        XCTAssertLessThan(source.1.maxY, header.1.minY)
        XCTAssertLessThan(next.1.maxY, source.1.minY)

        var internalLinks: [(PDFPage, PDFAnnotation, PDFDestination)] = []
        var externalLinks: [(PDFPage, PDFAnnotation)] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            for annotation in page.annotations {
                if let destination = annotation.destination {
                    internalLinks.append((page, annotation, destination))
                    XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                }
                if annotation.url == link { externalLinks.append((page, annotation)) }
            }
        }
        XCTAssertEqual(internalLinks.count, 2)
        for (page, annotation, destination) in internalLinks {
            let targets = internalLinks.filter {
                $0.0 === destination.page &&
                $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
            }
            XCTAssertEqual(targets.count, 1)
            let target = try XCTUnwrap(targets.first)
            XCTAssertTrue(target.2.page === page)
            XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
        }
        XCTAssertEqual(externalLinks.count, 1)
        let external = try XCTUnwrap(externalLinks.first)
        XCTAssertEqual(external.0.selection(for: external.1.bounds)?.string, sourceText)

        let actual = try await verified(value, name: "coherent-native-table")
        XCTAssertEqual(actual, beforeParts, "PDF export must leave the original snapshot and DOCX projection unchanged")
        let document = try xml(try XCTUnwrap(actual["word/document.xml"]))
        let body = try XCTUnwrap(document.descendants("w:body").first)
        XCTAssertEqual(body.children.map(\.name), ["w:tbl", "w:p", "w:tbl", "w:sectPr"])
        let tables = body.descendants("w:tbl")
        XCTAssertEqual(tables.count, 2)
        let firstTable = try XCTUnwrap(tables.first)
        XCTAssertEqual(firstTable.descendants("w:tc").map(\.wordText),
                       [hebrew, "HEADER_CROSS_42", sourceText, ""])
        XCTAssertEqual(tables.last?.wordText, "NEXT_CROSS_42")
        XCTAssertTrue(body.descendants("w:bidiVisual").isEmpty)
        XCTAssertEqual(body.descendants("w:footnoteReference").map { $0.attributes["w:id"] }, ["1"])
        XCTAssertEqual(body.descendants("w:hyperlink").map(\.wordText), [sourceText])
        let footnotes = try xml(try XCTUnwrap(actual["word/footnotes.xml"]))
        XCTAssertEqual(footnotes.descendants("w:footnoteRef").count, 1)
        XCTAssertTrue(footnotes.wordText.hasSuffix("FOOTNOTE_CROSS_42"))
        let relationships = try xml(try XCTUnwrap(actual["word/_rels/document.xml.rels"]))
        XCTAssertEqual(relationships.descendants("Relationship").filter {
            $0.attributes["TargetMode"] == "External"
        }.map { $0.attributes["Target"] }, [link.absoluteString])
        let provenance = try xml(try XCTUnwrap(actual["customXml/item1.xml"]))
        XCTAssertEqual(provenance.descendants("block").compactMap { $0.attributes["id"] }, blocks.map(\.id))
        XCTAssertEqual(provenance.descendants("table").count, 2)
        XCTAssertEqual(provenance.descendants("cell").count, 5)
        XCTAssertEqual(provenance.descendants("cell").filter { $0.attributes["blockID"] == nil }.count, 1)
        XCTAssertEqual(value.blocks.map(\.text), blocks.map(\.text))
        XCTAssertEqual(value.blocks.map(\.inlineStyles), blocks.map(\.inlineStyles))
        XCTAssertEqual(value.blocks[0].table, first)
        XCTAssertEqual(value.blocks[4].table, second)
        // PDFKit mixed Hebrew selection and mounted device/Word acceptance remain separate gates.
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock], locale: String = "he-IL") -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "table-space", objectID: "table-document", title: "",
              localeIdentifier: locale, blocks: blocks)
    }

    private func root(_ id: String, _ table: PinkhaAuthoringTable,
                      note: PinkhaSemanticTextAnchor? = nil, indentationPoints: Double = 0) throws -> PinkhaAuthoringBlock {
        .init(id: id, text: try .init(text: ""), children: table.rows.flatMap { $0.cellBlockIDs.compactMap { $0 } },
              direction: .rightToLeft, indentationLevel: indentationPoints > 0 ? 1 : 0,
              indentationPoints: indentationPoints, footnoteAnchor: note, table: table)
    }

    private func cell(_ id: String, _ text: String, direction: PinkhaAuthoringDirection,
                      indentationPoints: Double = 0) throws -> PinkhaAuthoringBlock {
        .init(id: id, text: try .init(text: text), direction: direction,
              indentationLevel: indentationPoints > 0 ? 1 : 0, indentationPoints: indentationPoints)
    }

    private func verified(_ value: PinkhaDocumentExportSnapshot, name: String) async throws -> [String: Data] {
        let expected = try await Task.detached { try PinkhaDOCXExport.parts(for: value) }.value
        let actual = try await export(value, name: name)
        XCTAssertEqual(actual, expected, "The original native ZIP adapter must package every exact OOXML part")
        try saveParts(actual, name: name + "-parts")
        return actual
    }

    private func export(_ value: PinkhaDocumentExportSnapshot, name: String) async throws -> [String: Data] {
        let url = try await Task.detached {
            XCTAssertFalse(Thread.isMainThread)
            return try PinkhaNativeDocumentExporter.export(value, format: .docx)
        }.value
        let temporary = url.deletingLastPathComponent()
        defer { try? FileManager.default.removeItem(at: temporary) }
        try save(Data(contentsOf: url), name: name + ".docx")
        let extracted = temporary.appendingPathComponent("table-readback", isDirectory: true)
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
