#if canImport(CoreText) && canImport(CoreGraphics) && canImport(PDFKit)
import Foundation
import CoreText
import CoreGraphics
import PDFKit
import CryptoKit
import XCTest
@testable import PinkhaKit

/// Actual original PDF output: whole oversized cells, original identity,
/// reciprocal notes and modern row ownership. No replacement document engine.
final class PinkhaPDFLargeTableRowTests: XCTestCase {
    func testOversizedBodyRowPreservesEveryCellReferenceAndOriginalIdentity() throws {
        let first = try anchor("11000000-0000-0000-0000-000000000001")
        let second = try anchor("11000000-0000-0000-0000-000000000002")
        let leftTokens = (0..<90).map { marker("Left", $0) }
        let rightTokens = (0..<65).map { marker("Right", $0) }
        let leftParagraphs = ["מָקוֹר שְׂמָאלִי"] + leftTokens.map { $0 + " original source" } + ["😀 LeftEnd e\u{301}"]
        let rightParagraphs = ["מָקוֹר יְמָנִי"] + rightTokens.map { $0 + " original source" } + ["RightEnd"]
        let leftText = leftParagraphs.joined(separator: "\n")
        let rightText = rightParagraphs.joined(separator: "\n")
        let leftReference = leftTokens[62], rightReference = rightTokens[35]
        let leftRange = (leftText as NSString).range(of: leftReference)
        let rightRange = (rightText as NSString).range(of: rightReference)
        let leftSemantic = try PinkhaSemanticText(text: leftText).capturing(first, range: leftRange).after
        let rightSemantic = try PinkhaSemanticText(text: rightText).capturing(second, range: rightRange).after
        let sourceURL = try XCTUnwrap(URL(string: "https://example.org/original-table-row-source"))
        let linkRange = (leftText as NSString).range(of: leftTokens[50])
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right", "missing"], rows: [
            .init(id: "original-long-row", isHeader: true, cellBlockIDs: ["left-cell", "right-cell", nil]),
            .init(id: "original-footer-row", isHeader: false, cellBlockIDs: ["footer-left", "footer-right", nil])
        ])
        let value = snapshot([
            try tableRoot(table, id: "body-table"),
            .init(id: "left-cell", text: leftSemantic, inlineStyles: [.init(range: linkRange, styles: .bold, link: sourceURL)], direction: .leftToRight),
            .init(id: "right-cell", text: rightSemantic, direction: .leftToRight),
            try .init(id: "footer-left", text: .init(text: "FooterLeft"), direction: .leftToRight),
            try .init(id: "footer-right", text: .init(text: "FooterRight"), style: .checkbox(true), direction: .leftToRight),
            try .init(id: "first-note", text: .init(text: "BodyFootnoteOne"), direction: .leftToRight, footnoteAnchor: first),
            try .init(id: "second-note", text: .init(text: "BodyFootnoteTwo"), direction: .leftToRight, footnoteAnchor: second)
        ])
        let original = witness(value)
        let projection = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 2)
        for legacy in [false, true] {
            let name = "large-body-row-" + (legacy ? "legacy" : "modern")
            let (data, pdf) = try export(value, legacy: legacy, name: name)
            XCTAssertGreaterThan(pdf.pageCount, 2)
            XCTAssertLessThan(pdf.pageCount, 18)
            for token in leftTokens { try assertCell(token, column: 0, columns: 3, in: pdf) }
            for token in rightTokens { try assertCell(token, column: 1, columns: 3, in: pdf) }
            for token in ["LeftEnd", "FooterLeft"] { try assertCell(token, column: 0, columns: 3, in: pdf) }
            for token in ["RightEnd", "FooterRight"] { try assertCell(token, column: 1, columns: 3, in: pdf) }
            let firstLeft = try unique(leftTokens[0], in: pdf)
            let firstRight = try unique(rightTokens[0], in: pdf)
            XCTAssertTrue(firstLeft.pages.first === firstRight.pages.first)
            let firstPage = try XCTUnwrap(firstLeft.pages.first)
            XCTAssertEqual(firstLeft.bounds(for: firstPage).midY, firstRight.bounds(for: firstPage).midY, accuracy: 1)
            let lastLeftPage = try XCTUnwrap(unique("LeftEnd", in: pdf).pages.first)
            XCTAssertGreaterThan(pdf.index(for: lastLeftPage), pdf.index(for: firstPage))
            let footerPage = try XCTUnwrap(unique("FooterLeft", in: pdf).pages.first)
            XCTAssertGreaterThanOrEqual(pdf.index(for: footerPage), pdf.index(for: lastLeftPage))
            try assertReciprocalNotes(in: pdf, expected: ["1", "2"])
            _ = try unique("BodyFootnoteOne", in: pdf)
            _ = try unique("BodyFootnoteTwo", in: pdf)
            var external: [PDFAnnotation] = []
            for index in 0..<pdf.pageCount {
                external += try XCTUnwrap(pdf.page(at: index)).annotations.filter { $0.url == sourceURL }
            }
            XCTAssertEqual(external.count, 1)
            let linked = try XCTUnwrap(external.first)
            let linkedPage = try XCTUnwrap(linked.page)
            XCTAssertEqual(linkedPage.selection(for: linked.bounds)?.string, leftTokens[50])
            let tags = try taggedSnapshot(data)
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            for paragraph in leftParagraphs {
                try assertOnce(paragraph.replacingOccurrences(of: leftReference, with: leftReference + "1"), in: logical)
            }
            for paragraph in rightParagraphs {
                try assertOnce(paragraph.replacingOccurrences(of: rightReference, with: rightReference + "2"), in: logical)
            }
            if !legacy {
                let roles = tags["roles"] as? [String] ?? []
                XCTAssertEqual(roles.filter { $0 == "Table" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TR" }.count, 2, "Physical continuation must not invent another logical row")
                XCTAssertEqual(roles.filter { $0 == "TH" }.count, 3)
                XCTAssertEqual(roles.filter { $0 == "TD" }.count, 3)
                XCTAssertTrue(logical.contains(leftText.replacingOccurrences(of: leftReference, with: leftReference + "1") + "\n"))
                XCTAssertTrue(logical.contains(rightText.replacingOccurrences(of: rightReference, with: rightReference + "2") + "\n"))
            }
            XCTAssertEqual(witness(value), original)
            try record(data, name: name)
        }
    }

    func testOversizedOriginalFootnoteRowPreservesEveryParagraphAndReturn() throws {
        let noteAnchor = try anchor("22000000-0000-0000-0000-000000000001")
        let sourceText = "FootnoteSourceOriginal"
        let source = try PinkhaSemanticText(text: sourceText).capturing(noteAnchor,
            range: NSRange(location: 0, length: sourceText.utf16.count)).after
        let leftTokens = (0..<110).map { marker("NoteLeft", $0) }
        let rightTokens = (0..<55).map { marker("NoteRight", $0) }
        let leftParagraphs = ["הֶעָרָה אֲרֻכָּה"] + leftTokens.map { $0 + " original paragraph" } + ["NoteLeftEnd 😀"]
        let rightParagraphs = ["RightNoteStart"] + rightTokens.map { $0 + " original paragraph" } + ["NoteRightEnd"]
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right", "missing"], rows: [
            .init(id: "original-note-row", isHeader: false, cellBlockIDs: ["note-left", "note-right", nil])
        ])
        let value = snapshot([
            .init(id: "source", text: source, direction: .leftToRight),
            try tableRoot(table, id: "note-table", footnote: noteAnchor),
            try .init(id: "note-left", text: .init(text: leftParagraphs.joined(separator: "\n")), direction: .leftToRight),
            try .init(id: "note-right", text: .init(text: rightParagraphs.joined(separator: "\n")), direction: .leftToRight)
        ])
        let original = witness(value)
        for legacy in [false, true] {
            let name = "large-footnote-row-" + (legacy ? "legacy" : "modern")
            let (data, pdf) = try export(value, legacy: legacy, name: name)
            XCTAssertGreaterThan(pdf.pageCount, 2)
            XCTAssertLessThan(pdf.pageCount, 14)
            for token in leftTokens { try assertCell(token, column: 0, columns: 3, in: pdf) }
            for token in rightTokens { try assertCell(token, column: 1, columns: 3, in: pdf) }
            let first = try XCTUnwrap(unique(leftTokens[0], in: pdf).pages.first)
            let last = try XCTUnwrap(unique("NoteLeftEnd", in: pdf).pages.first)
            XCTAssertGreaterThan(pdf.index(for: last), pdf.index(for: first))
            try assertReciprocalNotes(in: pdf, expected: ["1"])
            let tags = try taggedSnapshot(data)
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            for paragraph in leftParagraphs + rightParagraphs { try assertOnce(paragraph, in: logical) }
            if !legacy {
                let roles = tags["roles"] as? [String] ?? []
                XCTAssertEqual(roles.filter { $0 == "Table" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TR" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TD" }.count, 3)
                XCTAssertTrue(logical.contains(leftParagraphs.joined(separator: "\n") + "\n"))
                XCTAssertTrue(logical.contains(rightParagraphs.joined(separator: "\n") + "\n"))
            }
            XCTAssertEqual(witness(value), original)
            try record(data, name: name)
        }
    }

    func testOneCompleteRTLCellParagraphContinuesWithOriginalBidiContext() throws {
        let noteAnchor = try anchor("44000000-0000-0000-0000-000000000001")
        let tokens = (0..<180).map { marker("Flow", $0) }
        let originalText = "תְּחִלַּת פִּסְקָה " + tokens.map { $0 + " מָקוֹר" }.joined(separator: " ") + " סִיּוּם 😀 e\u{301}"
        XCTAssertFalse(originalText.contains("\n"), "This fixture must remain one complete original paragraph.")
        let referenceRange = (originalText as NSString).range(of: tokens[115])
        let semantic = try PinkhaSemanticText(text: originalText).capturing(noteAnchor, range: referenceRange).after
        let styleRange = (originalText as NSString).range(of: tokens[67])
        let table = PinkhaAuthoringTable(columnIDs: ["flow-left-column", "flow-right-column"], rows: [
            .init(id: "original-paragraph-row", isHeader: false, cellBlockIDs: ["flow-cell", "flow-side"])
        ])
        let source = snapshot([
            try tableRoot(table, id: "paragraph-table"),
            .init(id: "flow-cell", text: semantic, inlineStyles: [.init(range: styleRange, styles: .bold)],
                  direction: .rightToLeft),
            try .init(id: "flow-side", text: .init(text: "SingleParagraphSide"), direction: .leftToRight),
            try .init(id: "flow-note", text: .init(text: "SingleParagraphNote"), direction: .leftToRight,
                      footnoteAnchor: noteAnchor)
        ])
        let original = witness(source)
        for legacy in [false, true] {
            let name = "one-rtl-paragraph-row-" + (legacy ? "legacy" : "modern")
            let (data, pdf) = try export(source, legacy: legacy, name: name)
            XCTAssertGreaterThan(pdf.pageCount, 1)
            XCTAssertLessThan(pdf.pageCount, 12)
            var pages: [Int] = []
            for token in tokens {
                try assertCell(token, column: 0, columns: 2, in: pdf)
                pages.append(pdf.index(for: try XCTUnwrap(unique(token, in: pdf).pages.first)))
            }
            XCTAssertEqual(pages, pages.sorted())
            XCTAssertLessThan(try XCTUnwrap(pages.first), try XCTUnwrap(pages.last))
            try assertCell("SingleParagraphSide", column: 1, columns: 2, in: pdf)
            try assertReciprocalNotes(in: pdf, expected: ["1"])
            let tags = try taggedSnapshot(data)
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            let side = "SingleParagraphSide\n", note = "1. SingleParagraphNote\n"
            try assertOnce(side, in: logical)
            try assertOnce(note, in: logical)
            let cellText = logical.replacingOccurrences(of: side, with: "")
                .replacingOccurrences(of: note, with: "")
            let expected = originalText.replacingOccurrences(of: tokens[115], with: tokens[115] + "1") + "\n"
            XCTAssertTrue(cellText.utf8.elementsEqual(expected.utf8),
                          "The complete original paragraph, niqqud, emoji and decomposed Unicode must survive every physical continuation.")
            if !legacy {
                let roles = tags["roles"] as? [String] ?? []
                XCTAssertEqual(roles.filter { $0 == "Table" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TR" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TD" }.count, 2)
            }
            XCTAssertEqual(witness(source), original)
            try record(data, name: name)
        }
    }

    func testPageFittingRowControlRetainsWholeNativeOutput() throws {
        let noteAnchor = try anchor("33000000-0000-0000-0000-000000000001")
        let source = try PinkhaSemanticText(text: "ControlLeft e\u{301}").capturing(noteAnchor,
            range: NSRange(location: 0, length: "ControlLeft".utf16.count)).after
        let table = PinkhaAuthoringTable(columnIDs: ["control-column-left", "control-column-right", "control-column-missing"], rows: [
            .init(id: "control-header", isHeader: true, cellBlockIDs: ["left", "right", nil]),
            .init(id: "control-bottom", isHeader: false, cellBlockIDs: [nil, "bottom", nil])
        ])
        let value = snapshot([
            try tableRoot(table, id: "control-table"),
            .init(id: "left", text: source, direction: .leftToRight),
            try .init(id: "right", text: .init(text: "ControlRight שָׁלוֹם"), direction: .leftToRight),
            try .init(id: "bottom", text: .init(text: "ControlBottom"), style: .checkbox(true), direction: .leftToRight),
            try .init(id: "note", text: .init(text: "ControlNote מָקוֹר"), direction: .leftToRight, footnoteAnchor: noteAnchor)
        ])
        let original = witness(value)
        for legacy in [false, true] {
            let name = "table-row-control-" + (legacy ? "legacy" : "modern")
            let (data, pdf) = try export(value, legacy: legacy, name: name)
            XCTAssertEqual(pdf.pageCount, 1)
            try assertCell("ControlLeft", column: 0, columns: 3, in: pdf)
            try assertCell("ControlRight", column: 1, columns: 3, in: pdf)
            try assertCell("ControlBottom", column: 1, columns: 3, in: pdf)
            _ = try unique("ControlNote", in: pdf)
            try assertReciprocalNotes(in: pdf, expected: ["1"])
            XCTAssertEqual(witness(value), original)
            try record(data, name: name)
        }
    }

    func testPageFittingMaterializedEmptyAndNilCellsRetainNativeOutput() throws {
        let table = PinkhaAuthoringTable(columnIDs: ["empty-control-left", "empty-control-center", "empty-control-right"], rows: [
            .init(id: "empty-control-header", isHeader: true, cellBlockIDs: ["empty-first", "empty-filled", nil]),
            .init(id: "empty-control-bottom", isHeader: false, cellBlockIDs: ["empty-last", nil, nil])
        ])
        let source = snapshot([
            try tableRoot(table, id: "empty-control-table"),
            try .init(id: "empty-first", text: .init(text: ""), direction: .rightToLeft),
            try .init(id: "empty-filled", text: .init(text: "EmptyControlFilled"), direction: .leftToRight),
            try .init(id: "empty-last", text: .init(text: ""), direction: .leftToRight)
        ])
        let original = witness(source)
        for legacy in [false, true] {
            let name = "materialized-empty-control-" + (legacy ? "legacy" : "modern")
            let (data, pdf) = try export(source, legacy: legacy, name: name)
            XCTAssertEqual(pdf.pageCount, 1)
            try assertCell("EmptyControlFilled", column: 1, columns: 3, in: pdf)
            let tags = try taggedSnapshot(data)
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            XCTAssertEqual(logical.filter { !$0.isWhitespace }, "EmptyControlFilled")
            if !legacy {
                let roles = tags["roles"] as? [String] ?? []
                XCTAssertEqual(roles.filter { $0 == "Table" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TR" }.count, 2)
                XCTAssertEqual(roles.filter { $0 == "TH" }.count, 3)
                XCTAssertEqual(roles.filter { $0 == "TD" }.count, 3)
            }
            XCTAssertEqual(witness(source), original)
            XCTAssertEqual(source.blocks[0].children, ["empty-first", "empty-filled", "empty-last"])
            XCTAssertNil(source.blocks[0].table?.rows[0].cellBlockIDs[2])
            XCTAssertTrue(source.blocks[1].text.text.isEmpty)
            XCTAssertTrue(source.blocks[3].text.text.isEmpty)
            try record(data, name: name)
        }
    }

    func testMarkerAtActualFragmentBoundaryOwnsExactlyOneNote() throws {
        let tokens = (0..<90).map { marker("Boundary", $0) }
        let originalText = tokens.joined(separator: "\n")
        let table = PinkhaAuthoringTable(columnIDs: ["boundary-left-column", "boundary-right-column", "boundary-missing-column"], rows: [
            .init(id: "boundary-original-row", isHeader: false, cellBlockIDs: ["boundary-left", "boundary-right", nil])
        ])
        let plain = snapshot([
            try tableRoot(table, id: "boundary-table"),
            try .init(id: "boundary-left", text: .init(text: originalText), direction: .leftToRight),
            try .init(id: "boundary-right", text: .init(text: "BoundarySide"), direction: .leftToRight)
        ])
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            let (_, probe) = try export(plain, legacy: legacy, name: "boundary-original-layout-" + mode)
            var firstContinued: Int?
            for index in tokens.indices {
                let page = try XCTUnwrap(unique(tokens[index], in: probe).pages.first)
                if probe.index(for: page) > 0 { firstContinued = index; break }
            }
            let boundary = try XCTUnwrap(firstContinued)
            XCTAssertGreaterThan(boundary, 0)
            let priorPage = try XCTUnwrap(unique(tokens[boundary - 1], in: probe).pages.first)
            let nextPage = try XCTUnwrap(unique(tokens[boundary], in: probe).pages.first)
            XCTAssertLessThan(probe.index(for: priorPage), probe.index(for: nextPage))
            let insertion = (originalText as NSString).range(of: tokens[boundary]).location
            XCTAssertGreaterThan(insertion, 0)
            XCTAssertEqual((originalText as NSString).character(at: insertion - 1), 10)
            let noteAnchor = try anchor("55000000-0000-0000-0000-000000000001")
            // This genuine semantic capture ends at the first continued
            // paragraph. The marker starts that fragment, at the previous
            // fragment's exclusive end; there is no private layout oracle.
            let semantic = try PinkhaSemanticText(text: originalText).capturing(noteAnchor,
                range: NSRange(location: 0, length: insertion)).after
            let source = snapshot([
                try tableRoot(table, id: "boundary-table"),
                .init(id: "boundary-left", text: semantic, direction: .leftToRight),
                try .init(id: "boundary-right", text: .init(text: "BoundarySide"), direction: .leftToRight),
                try .init(id: "boundary-note", text: .init(text: "BoundaryFootnote"), direction: .leftToRight,
                          footnoteAnchor: noteAnchor)
            ])
            let original = witness(source)
            let name = "exact-marker-boundary-" + mode
            let (data, pdf) = try export(source, legacy: legacy, name: name)
            XCTAssertLessThan(pdf.pageCount, 12)
            for token in tokens { try assertCell(token, column: 0, columns: 3, in: pdf) }
            let previous = try XCTUnwrap(unique(tokens[boundary - 1], in: pdf).pages.first)
            let continued = try unique(tokens[boundary], in: pdf)
            let continuedPage = try XCTUnwrap(continued.pages.first)
            XCTAssertEqual(pdf.index(for: previous), probe.index(for: priorPage))
            XCTAssertEqual(pdf.index(for: continuedPage), probe.index(for: nextPage))
            XCTAssertLessThan(pdf.index(for: previous), pdf.index(for: continuedPage))
            try assertReciprocalNotes(in: pdf, expected: ["1"])
            let bodyMarkers = continuedPage.annotations.filter { $0.destination != nil && $0.url == nil }
            XCTAssertEqual(bodyMarkers.count, 1)
            let marker = try XCTUnwrap(bodyMarkers.first)
            XCTAssertEqual(continuedPage.selection(for: marker.bounds)?.string, "1")
            XCTAssertLessThanOrEqual(marker.bounds.maxX, continued.bounds(for: continuedPage).minX + 0.5)
            let notePage = try XCTUnwrap(unique("BoundaryFootnote", in: pdf).pages.first)
            XCTAssertGreaterThan(pdf.index(for: notePage), pdf.index(for: continuedPage))
            let tags = try taggedSnapshot(data)
            let logical = (tags["actualText"] as? [String] ?? []).joined()
            try assertOnce("BoundarySide\n", in: logical)
            try assertOnce("1. BoundaryFootnote\n", in: logical)
            let cell = logical.replacingOccurrences(of: "BoundarySide\n", with: "")
                .replacingOccurrences(of: "1. BoundaryFootnote\n", with: "")
            let originalString = originalText as NSString
            let expected = originalString.substring(to: insertion) + "1" +
                originalString.substring(from: insertion) + "\n"
            XCTAssertTrue(cell.utf8.elementsEqual(expected.utf8))
            if !legacy {
                let roles = tags["roles"] as? [String] ?? []
                XCTAssertEqual(roles.filter { $0 == "TR" }.count, 1)
                XCTAssertEqual(roles.filter { $0 == "TD" }.count, 3)
            }
            XCTAssertEqual(witness(source), original)
            try record(data, name: name)
        }
    }

    private func marker(_ prefix: String, _ index: Int) -> String {
        prefix + String(UnicodeScalar(97 + index / 26)!) + String(UnicodeScalar(97 + index % 26)!)
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "large-row-space", objectID: "large-row-document", title: "",
              localeIdentifier: "he_IL", blocks: blocks)
    }

    private func anchor(_ identifier: String) throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "large-row-space", objectID: "large-row-document",
                  id: XCTUnwrap(UUID(uuidString: identifier)))
    }

    private func tableRoot(_ table: PinkhaAuthoringTable, id: String,
                           footnote: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaAuthoringBlock {
        try .init(id: id, text: .init(text: ""), children: table.materializedCellBlockIDs,
                  direction: .rightToLeft, footnoteAnchor: footnote, table: table)
    }

    private func witness(_ source: PinkhaDocumentExportSnapshot) -> [String] {
        source.blocks.map {
            [$0.id, $0.text.text, String(describing: $0.text.marks),
             String(describing: $0.inlineStyles), String(describing: $0.style),
             String(describing: $0.direction), String(describing: $0.footnoteAnchor),
             String(describing: $0.table), $0.children.joined(separator: "|")].joined(separator: "\u{1f}")
        }
    }

    private func export(_ source: PinkhaDocumentExportSnapshot, legacy: Bool, name: String) throws -> (Data, PDFDocument) {
        let data = try PinkhaPDFExport.data(for: source, legacyTags: legacy)
        try save(data, name: name + ".pdf")
        try PinkhaPDFExport.validateGeneratedStructure(data)
        return (data, try XCTUnwrap(PDFDocument(data: data)))
    }

    private func unique(_ token: String, in pdf: PDFDocument) throws -> PDFSelection {
        let found = pdf.findString(token, withOptions: [])
        XCTAssertEqual(found.count, 1, "Original token must be selectable exactly once: \(token)")
        return try XCTUnwrap(found.first)
    }

    private func assertCell(_ token: String, column: Int, columns: Int, in pdf: PDFDocument) throws {
        let selected = try unique(token, in: pdf)
        XCTAssertEqual(selected.pages.count, 1)
        let page = try XCTUnwrap(selected.pages.first)
        let bounds = selected.bounds(for: page)
        XCTAssertFalse(bounds.isNull || bounds.isEmpty)
        let width: CGFloat = 487.28 / CGFloat(columns)
        let cell = CGRect(x: 54 + CGFloat(column) * width, y: 60, width: width, height: 721.89)
        XCTAssertTrue(cell.insetBy(dx: -0.5, dy: -0.5).contains(bounds), "\(token): \(bounds) outside \(cell)")
        XCTAssertTrue(page.bounds(for: .mediaBox).contains(bounds))
    }

    private func assertOnce(_ paragraph: String, in text: String) throws {
        XCTAssertEqual(text.components(separatedBy: paragraph).count - 1, 1,
                       "Exact original paragraph must appear once in ActualText: \(paragraph)")
    }

    private func assertReciprocalNotes(in pdf: PDFDocument, expected: Set<String>) throws {
        var links: [(PDFPage, PDFAnnotation, PDFDestination, String)] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            for annotation in page.annotations where annotation.url == nil {
                guard let destination = annotation.destination else { continue }
                let text = try XCTUnwrap(page.selection(for: annotation.bounds)?.string)
                XCTAssertTrue(expected.contains(text), "Original shaped marker selects exactly its ordinal: \(text)")
                links.append((page, annotation, destination, text))
            }
        }
        XCTAssertEqual(links.count, expected.count * 2)
        XCTAssertEqual(Set(links.map { $0.3 }), expected)
        for (page, annotation, destination, number) in links {
            let targets = links.filter {
                $0.0 === destination.page && $0.3 == number &&
                $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
            }
            XCTAssertEqual(targets.count, 1)
            let target = try XCTUnwrap(targets.first)
            XCTAssertTrue(target.2.page === page)
            XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
        }
    }

    private func raster(_ data: Data) throws -> Data {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let cg = try XCTUnwrap(CGPDFDocument(provider))
        var combined = Data()
        for pageIndex in 1...cg.numberOfPages {
            let page = try XCTUnwrap(cg.page(at: pageIndex))
            let box = page.getBoxRect(.mediaBox)
            let width = Int(ceil(box.width)), height = Int(ceil(box.height))
            var bitmap = Data(count: width * height * 4)
            try bitmap.withUnsafeMutableBytes { bytes in
                let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
                let context = try XCTUnwrap(CGContext(data: bytes.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: space,
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1))
                context.fill(CGRect(x: 0, y: 0, width: width, height: height))
                context.drawPDFPage(page)
            }
            combined.append(bitmap)
        }
        return combined
    }

    private func taggedSnapshot(_ data: Data) throws -> [String: Any] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var nodes: [CGPDFDictionaryRef] = []
        var roles: [String] = [], text: [String] = [], parents: [Int] = []
        func children(_ object: CGPDFObjectRef?, depth: Int = 0) throws -> [CGPDFDictionaryRef] {
            guard let object else { return [] }
            guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
            switch CGPDFObjectGetType(object) {
            case .dictionary:
                var value: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &value), let value else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                var role: UnsafePointer<CChar>?, type: UnsafePointer<CChar>?
                if CGPDFDictionaryGetName(value, "S", &role) { return [value] }
                if CGPDFDictionaryGetName(value, "Type", &type), let type, String(cString: type) == "MCR" { return [] }
                throw PinkhaDocumentExportError.exportFailed
            case .array:
                var value: CGPDFArrayRef?
                guard CGPDFObjectGetValue(object, .array, &value), let value else { throw PinkhaDocumentExportError.exportFailed }
                var result: [CGPDFDictionaryRef] = []
                for index in 0..<CGPDFArrayGetCount(value) {
                    var item: CGPDFObjectRef?
                    guard CGPDFArrayGetObject(value, index, &item) else { throw PinkhaDocumentExportError.exportFailed }
                    result += try children(item, depth: depth + 1)
                }
                return result
            case .integer, .null: return []
            default: throw PinkhaDocumentExportError.exportFailed
            }
        }
        func walk(_ value: CGPDFDictionaryRef, parent: CGPDFDictionaryRef, depth: Int) throws {
            guard depth < 16, nodes.count < 4096, !nodes.contains(where: { $0 == value }) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var name: UnsafePointer<CChar>?, actual: CGPDFStringRef?, p: CGPDFDictionaryRef?, k: CGPDFObjectRef?
            guard CGPDFDictionaryGetName(value, "S", &name), let name else { throw PinkhaDocumentExportError.exportFailed }
            XCTAssertTrue(CGPDFDictionaryGetDictionary(value, "P", &p))
            XCTAssertEqual(p, parent)
            parents.append(nodes.firstIndex(where: { $0 == parent }) ?? -1)
            nodes.append(value); roles.append(String(cString: name))
            if CGPDFDictionaryGetString(value, "ActualText", &actual), let actual {
                text.append(try XCTUnwrap(CGPDFStringCopyTextString(actual) as String?))
            }
            _ = CGPDFDictionaryGetObject(value, "K", &k)
            for child in try children(k) { try walk(child, parent: value, depth: depth + 1) }
        }
        var k: CGPDFObjectRef?
        _ = CGPDFDictionaryGetObject(root, "K", &k)
        for child in try children(k) { try walk(child, parent: root, depth: 0) }
        return ["roles": roles, "parentIndices": parents, "actualText": text]
    }

    private func record(_ data: Data, name: String) throws {
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        var links: [[String: Any]] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            for annotation in page.annotations {
                let destination = annotation.destination
                links.append(["page": index,
                    "bounds": [annotation.bounds.minX, annotation.bounds.minY, annotation.bounds.width, annotation.bounds.height].map(Double.init),
                    "url": annotation.url?.absoluteString ?? "",
                    "destinationPage": destination?.page.map { pdf.index(for: $0) } ?? -1,
                    "destinationPoint": [destination?.point.x ?? 0, destination?.point.y ?? 0].map(Double.init),
                    "text": page.selection(for: annotation.bounds)?.string ?? ""])
            }
        }
        let signature: [String: Any] = ["pageCount": pdf.pageCount, "text": pdf.string ?? "",
            "rasterSHA256": SHA256.hash(data: try raster(data)).map { String(format: "%02x", $0) }.joined(),
            "structure": try taggedSnapshot(data), "annotations": links]
        try save(try JSONSerialization.data(withJSONObject: signature, options: [.prettyPrinted, .sortedKeys]),
                 name: name + "-signature.json")
    }

    private func save(_ data: Data, name: String) throws {
        guard let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] else { return }
        let url = URL(fileURLWithPath: root, isDirectory: true).appendingPathComponent(name)
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try data.write(to: url, options: .atomic)
    }
}
#endif
