#if canImport(PDFKit) && canImport(CoreGraphics)
import Foundation
import CoreGraphics
import PDFKit
import XCTest
@testable import PinkhaKit

/// Real CoreText/CoreGraphics output read through the original Apple PDFKit/CGPDF APIs.
final class PinkhaPDFTableExportTests: XCTestCase {
    func testNativeTablePreservesPhysicalColumnsCellTextAndOriginalLinks() throws {
        let anchor = try noteAnchor("00000000-0000-0000-0000-000000000081")
        let alphaText = "מָקוֹר AlphaCell דוגמה"
        let alpha = try PinkhaSemanticText(text: alphaText).capturing(anchor,
            range: NSRange(location: 0, length: alphaText.utf16.count)).after
        let betaText = "BetaCell English 123"
        let url = try XCTUnwrap(URL(string: "https://example.org/original-table-cell"))
        let table = PinkhaAuthoringTable(columnIDs: ["column-left", "column-right"], rows: [
            .init(id: "row-header", isHeader: true,
                  cellBlockIDs: ["row-header-column-left", "row-header-column-right"]),
            .init(id: "row-body", isHeader: false,
                  cellBlockIDs: [nil, "row-body-column-right"])
        ])
        let cells = [
            PinkhaAuthoringBlock(id: "row-header-column-left", text: alpha,
                style: .checkbox(false), direction: .rightToLeft),
            try PinkhaAuthoringBlock(id: "row-header-column-right", text: .init(text: betaText),
                style: .numbered(12), inlineStyles: [
                    .init(range: (betaText as NSString).range(of: "BetaCell"),
                          styles: [.bold, .underline], link: url)
                ], direction: .leftToRight),
            try PinkhaAuthoringBlock(id: "row-body-column-right",
                text: .init(text: "GammaCell נִיקּוּד"), direction: .leftToRight)
        ]
        let note = try PinkhaAuthoringBlock(id: "note", text: .init(text: "Original note הערה"),
                                            direction: .leftToRight, footnoteAnchor: anchor)
        let value = snapshot([try root(table)] + cells + [note])
        let originalText = value.blocks.map(\.text)
        let originalStyles = value.blocks.map(\.inlineStyles)
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try save(data, name: "table-columns-\(legacy ? "legacy" : "modern")")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            let left = try selected("AlphaCell", in: pdf)
            let right = try selected("BetaCell", in: pdf)
            let lower = try selected("GammaCell", in: pdf)
            XCTAssertTrue(left.page === right.page)
            XCTAssertTrue(lower.page === right.page)
            XCTAssertEqual(left.bounds.midY, right.bounds.midY, accuracy: 12.5,
                           "The two original cells share one physical table row.")
            let midpoint = right.page.bounds(for: .mediaBox).midX
            XCTAssertLessThan(left.bounds.maxX, midpoint)
            XCTAssertGreaterThan(right.bounds.minX, midpoint)
            XCTAssertGreaterThan(lower.bounds.minX, midpoint)
            XCTAssertLessThan(lower.bounds.maxY, min(left.bounds.minY, right.bounds.minY))
            let external = (0..<pdf.pageCount).flatMap { index -> [(PDFPage, PDFAnnotation)] in
                guard let page = pdf.page(at: index) else { return [] }
                return page.annotations.filter { $0.url == url }.map { (page, $0) }
            }
            XCTAssertEqual(external.count, 1)
            let link = try XCTUnwrap(external.first)
            let selectedLink = link.0.selection(for: link.1.bounds)?.string ?? ""
            XCTAssertTrue(selectedLink.contains("BetaCell"))
            XCTAssertFalse(selectedLink.contains("12"), "Generated list prefixes are outside original inline links.")
            XCTAssertFalse(selectedLink.contains("☐"))
            try assertReciprocalNote(in: pdf)
            let logical = try actualText(data)
            for block in cells + [note] { XCTAssertTrue(logical.contains(block.text.text)) }
            XCTAssertEqual(logical.filter { $0 == "☐" }.count, 1)
            XCTAssertFalse(logical.contains("\u{FFFC}"))
            XCTAssertEqual(value.blocks.map(\.text), originalText)
            XCTAssertEqual(value.blocks.map(\.inlineStyles), originalStyles)
            XCTAssertEqual(value.blocks[0].table, table)
            XCTAssertNil(value.blocks[0].table?.rows[1].cellBlockIDs[0])
            print("PDF_NATIVE_TABLE columns legacy=\(legacy) pages=\(pdf.pageCount) cells=3 sparse=1 links=1 noteLinks=2")
        }
    }

    func testWholeNativeRowsPaginateWithoutClippingOrDuplicateCells() throws {
        let letters = Array("ABCDEFGHIJKLMNOPQRSTUVWX").map(String.init)
        var rows: [PinkhaAuthoringTable.Row] = []
        var cells: [PinkhaAuthoringBlock] = []
        for (index, letter) in letters.enumerated() {
            let rowID = "row-\(index)"
            rows.append(.init(id: rowID, isHeader: index == 0,
                              cellBlockIDs: ["\(rowID)-left", "\(rowID)-right"]))
            let left = ["TableRow\(letter)Left מָקוֹר",
                        "פסקה מקורית בטבלה עם נִיקּוּד",
                        "עוד פסקה מקורית שנשמרת במלואה",
                        "CellLeftFinish\(letter)"].joined(separator: "\n")
            let right = ["TableRow\(letter)Right English",
                         "Original cell paragraph keeps its text.",
                         "A further original paragraph stays inside this row.",
                         "CellRightFinish\(letter)"].joined(separator: "\n")
            cells.append(try PinkhaAuthoringBlock(id: "\(rowID)-left", text: .init(text: left),
                                                  direction: .rightToLeft))
            cells.append(try PinkhaAuthoringBlock(id: "\(rowID)-right", text: .init(text: right),
                                                  direction: .leftToRight))
        }
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"], rows: rows)
        let value = snapshot([try root(table)] + cells)
        let original = value.blocks.map(\.text)
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try save(data, name: "table-pagination-\(legacy ? "legacy" : "modern")")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThan(pdf.pageCount, 1)
            XCTAssertLessThan(pdf.pageCount, 20, "Whole rows must make bounded progress without empty-page loops.")
            for letter in letters {
                let left = try selected("TableRow\(letter)Left", in: pdf)
                let right = try selected("TableRow\(letter)Right", in: pdf)
                let leftEnd = try selected("CellLeftFinish\(letter)", in: pdf)
                let rightEnd = try selected("CellRightFinish\(letter)", in: pdf)
                XCTAssertTrue(left.page === right.page, "Both original cells stay on the same page.")
                XCTAssertTrue(leftEnd.page === left.page, "A PDF table row is never silently split.")
                XCTAssertTrue(rightEnd.page === left.page)
                XCTAssertEqual(left.bounds.midY, right.bounds.midY, accuracy: 12.5)
                let bounds = left.page.bounds(for: .mediaBox)
                XCTAssertLessThan(left.bounds.maxX, bounds.midX)
                XCTAssertGreaterThan(right.bounds.minX, bounds.midX)
                for word in [left, right, leftEnd, rightEnd] {
                    XCTAssertGreaterThanOrEqual(word.bounds.minX, 53)
                    XCTAssertLessThanOrEqual(word.bounds.maxX, bounds.maxX - 53)
                    XCTAssertGreaterThan(word.bounds.minY, 59)
                    XCTAssertLessThan(word.bounds.maxY, bounds.maxY - 59)
                }
            }
            let logical = try actualText(data)
            for block in cells { XCTAssertTrue(logical.contains(block.text.text)) }
            XCTAssertFalse(logical.contains("\u{FFFC}"))
            XCTAssertEqual(value.blocks.map(\.text), original)
            XCTAssertEqual(value.blocks[0].table, table)
            print("PDF_NATIVE_TABLE pagination legacy=\(legacy) pages=\(pdf.pageCount) rows=24 cells=48")
        }
    }

    func testTableFootnoteBodyAndCompleteOversizedRowPagination() throws {
        let anchor = try noteAnchor("00000000-0000-0000-0000-000000000082")
        let sourceText = "NoteAnchor"
        let source = try PinkhaSemanticText(text: sourceText).capturing(anchor,
            range: NSRange(location: 0, length: sourceText.utf16.count)).after
        let table = PinkhaAuthoringTable(columnIDs: ["left", "right"], rows: [
            .init(id: "note-row", isHeader: false, cellBlockIDs: ["note-row-left", "note-row-right"])
        ])
        let noteRoot = try root(table, footnote: anchor)
        let left = try PinkhaAuthoringBlock(id: "note-row-left", text: .init(text: "NoteLeft מָקוֹר"),
                                            direction: .rightToLeft)
        let right = try PinkhaAuthoringBlock(id: "note-row-right", text: .init(text: "NoteRight original text"),
                                             direction: .leftToRight)
        let value = snapshot([PinkhaAuthoringBlock(id: "source", text: source, direction: .leftToRight),
                              noteRoot, left, right])
        let longText = (0..<80).map { "Original bounded paragraph \($0) מָקוֹר" }.joined(separator: "\n")
        let oversized = snapshot([try root(table),
            try PinkhaAuthoringBlock(id: "note-row-left", text: .init(text: longText), direction: .leftToRight),
            right])
        _ = try oversized.validated()
        for legacy in [false, true] {
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try save(data, name: "table-note-\(legacy ? "legacy" : "modern")")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            let a = try selected("NoteLeft", in: pdf), b = try selected("NoteRight", in: pdf)
            XCTAssertTrue(a.page === b.page)
            XCTAssertEqual(a.bounds.midY, b.bounds.midY, accuracy: 12.5)
            XCTAssertLessThan(a.bounds.maxX, a.page.bounds(for: .mediaBox).midX)
            XCTAssertGreaterThan(b.bounds.minX, b.page.bounds(for: .mediaBox).midX)
            try assertReciprocalNote(in: pdf)
            let logical = try actualText(data)
            XCTAssertTrue(logical.contains(left.text.text))
            XCTAssertTrue(logical.contains(right.text.text))
            XCTAssertEqual(value.blocks[1].table, table)
            // A valid row fits a full page even when its original footnote needs
            // following pages. Reserving later note text must not strand this row.
            let deferredAnchor = try noteAnchor("00000000-0000-0000-0000-000000000083")
            let tallText = (["TallRowStart"] +
                (0..<22).map { "Original table row paragraph \($0)" } + ["TallRowEnd"])
                .joined(separator: "\n")
            let tallSemantic = try PinkhaSemanticText(text: tallText).capturing(deferredAnchor,
                range: NSRange(location: 0, length: tallText.utf16.count)).after
            let deferredNoteText = ((0..<72).map { "Original note paragraph \($0)" } + ["DeferredNoteEnd"])
                .joined(separator: "\n")
            let deferred = snapshot([try root(table),
                PinkhaAuthoringBlock(id: "note-row-left", text: tallSemantic, direction: .leftToRight),
                try PinkhaAuthoringBlock(id: "note-row-right", text: .init(text: "DeferredRight"),
                                          direction: .leftToRight),
                try PinkhaAuthoringBlock(id: "deferred-note", text: .init(text: deferredNoteText),
                    direction: .leftToRight, footnoteAnchor: deferredAnchor)])
            let deferredData = try PinkhaPDFExport.data(for: deferred, legacyTags: legacy)
            try save(deferredData, name: "table-deferred-note-\(legacy ? "legacy" : "modern")")
            let deferredPDF = try XCTUnwrap(PDFDocument(data: deferredData))
            let tallStart = try selected("TallRowStart", in: deferredPDF)
            let tallEnd = try selected("TallRowEnd", in: deferredPDF)
            let side = try selected("DeferredRight", in: deferredPDF)
            let noteEnd = try selected("DeferredNoteEnd", in: deferredPDF)
            XCTAssertTrue(tallStart.page === tallEnd.page)
            XCTAssertTrue(tallStart.page === side.page)
            XCTAssertEqual(tallStart.bounds.midY, side.bounds.midY, accuracy: 12.5)
            XCTAssertGreaterThan(deferredPDF.index(for: noteEnd.page), deferredPDF.index(for: tallStart.page))
            XCTAssertLessThan(deferredPDF.pageCount, 12)
            try assertReciprocalNote(in: deferredPDF)
            let deferredLogical = try actualText(deferredData)
            XCTAssertTrue(deferredLogical.contains(tallText))
            XCTAssertTrue(deferredLogical.contains(deferredNoteText))
            let oversizedData = try PinkhaPDFExport.data(for: oversized, legacyTags: legacy)
            try save(oversizedData, name: "table-oversized-complete-\(legacy ? "legacy" : "modern")")
            let oversizedPDF = try XCTUnwrap(PDFDocument(data: oversizedData))
            XCTAssertGreaterThan(oversizedPDF.pageCount, 1)
            XCTAssertLessThan(oversizedPDF.pageCount, 12)
            let oversizedLogical = try actualText(oversizedData)
            var originalPages: [Int] = []
            for index in 0..<80 {
                let paragraph = "Original bounded paragraph \(index) מָקוֹר"
                XCTAssertEqual(oversizedLogical.components(separatedBy: paragraph).count - 1, 1,
                               "Every complete original paragraph, including niqqud, must remain exactly once.")
                let item = try selected("Original bounded paragraph \(index) ", in: oversizedPDF)
                let leftColumn = CGRect(x: 54, y: 60, width: 487.28 / 2, height: 721.89)
                XCTAssertTrue(leftColumn.insetBy(dx: -0.5, dy: -0.5).contains(item.bounds))
                XCTAssertTrue(item.page.bounds(for: .mediaBox).contains(item.bounds))
                originalPages.append(oversizedPDF.index(for: item.page))
            }
            XCTAssertEqual(originalPages, originalPages.sorted())
            XCTAssertLessThan(try XCTUnwrap(originalPages.first), try XCTUnwrap(originalPages.last))
            let originalRight = try selected("NoteRight", in: oversizedPDF)
            XCTAssertEqual(oversizedLogical.components(separatedBy: right.text.text).count - 1, 1)
            XCTAssertEqual(oversizedPDF.index(for: originalRight.page), try XCTUnwrap(originalPages.first))
            XCTAssertTrue(CGRect(x: 54 + 487.28 / 2, y: 60, width: 487.28 / 2,
                                 height: 721.89).contains(originalRight.bounds))
            XCTAssertEqual(oversized.blocks[0].table, table)
            XCTAssertEqual(oversized.blocks[1].text.text, longText)
            XCTAssertEqual(oversized.blocks[2].text.text, right.text.text)
            XCTAssertEqual(oversized.blocks.map(\.id), ["table", "note-row-left", "note-row-right"])
            print("PDF_NATIVE_TABLE note legacy=\(legacy) pages=\(pdf.pageCount) noteLinks=2 oversizedRowChecked=true")
        }
    }

    /// Without this a learner reads a Hebrew table from its last column to its first.
    func testRightToLeftTablePaintsTheFirstColumnOnTheRight() throws {
        let cells = try [("a", "FirstCell"), ("b", "MiddleCell"), ("c", "LastCell")].map {
            try PinkhaAuthoringBlock(id: $0.0, text: .init(text: $0.1), direction: .leftToRight)
        }
        for rightToLeft in [false, true] {
            let table = PinkhaAuthoringTable(columnIDs: ["1", "2", "3"], rows: [
                .init(id: "row", isHeader: false, cellBlockIDs: ["a", "b", "c"])
            ], isRightToLeft: rightToLeft)
            for legacy in [false, true] {
                let data = try PinkhaPDFExport.data(for: snapshot([try root(table)] + cells), legacyTags: legacy)
                let pdf = try XCTUnwrap(PDFDocument(data: data))
                let first = try selected("FirstCell", in: pdf).bounds
                let middle = try selected("MiddleCell", in: pdf).bounds
                let last = try selected("LastCell", in: pdf).bounds
                let (left, right) = rightToLeft ? (last, first) : (first, last)
                XCTAssertLessThan(left.maxX, middle.minX)
                XCTAssertLessThan(middle.maxX, right.minX)
                let logical = try actualText(data)
                let positions = try ["FirstCell", "MiddleCell", "LastCell"].map {
                    try XCTUnwrap(logical.range(of: $0)).lowerBound
                }
                XCTAssertEqual(positions, positions.sorted(), "Copying and VoiceOver keep the stored order")
            }
        }
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "table-space", objectID: "table-document", title: "",
              localeIdentifier: "he_IL", blocks: blocks)
    }

    private func root(_ table: PinkhaAuthoringTable,
                      footnote: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaAuthoringBlock {
        try .init(id: "table", text: .init(text: ""),
                  children: table.materializedCellBlockIDs, direction: .rightToLeft,
                  footnoteAnchor: footnote, table: table)
    }

    private func noteAnchor(_ id: String) throws -> PinkhaSemanticTextAnchor {
        try .init(spaceID: "table-space", objectID: "table-document", id: XCTUnwrap(UUID(uuidString: id)))
    }

    private func selected(_ word: String, in pdf: PDFDocument) throws -> (page: PDFPage, bounds: CGRect) {
        let matches = pdf.findString(word, withOptions: [])
        XCTAssertEqual(matches.count, 1, "Original cell text \(word) must remain selectable exactly once.")
        let selection = try XCTUnwrap(matches.first)
        let page = try XCTUnwrap(selection.pages.first)
        XCTAssertEqual(selection.pages.count, 1)
        let bounds = selection.bounds(for: page)
        XCTAssertFalse(bounds.isNull || bounds.isEmpty)
        return (page, bounds)
    }

    private func assertReciprocalNote(in pdf: PDFDocument) throws {
        var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            for annotation in page.annotations {
                if let destination = annotation.destination {
                    links.append((page, annotation, destination))
                    XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                }
            }
        }
        XCTAssertEqual(links.count, 2)
        for (page, annotation, destination) in links {
            let targets = links.filter {
                $0.0 === destination.page &&
                $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
            }
            XCTAssertEqual(targets.count, 1)
            let target = try XCTUnwrap(targets.first)
            XCTAssertTrue(target.2.page === page)
            XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
        }
    }

    private func save(_ data: Data, name: String) throws {
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try data.write(to: directory.appendingPathComponent(name + ".pdf"))
        }
    }

    private func actualText(_ data: Data) throws -> String {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var root: CGPDFDictionaryRef?, children: CGPDFObjectRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        let structure = try XCTUnwrap(root)
        XCTAssertTrue(CGPDFDictionaryGetObject(structure, "K", &children))
        // Modern tagging has one Document dictionary. The original legacy
        // path can have an array of span children at the structure root.
        let text = try structureText(try XCTUnwrap(children))
        var parents: CGPDFDictionaryRef?, rows: CGPDFArrayRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(structure, "ParentTree", &parents))
        XCTAssertTrue(CGPDFDictionaryGetArray(try XCTUnwrap(parents), "Nums", &rows))
        let numbers = try XCTUnwrap(rows)
        XCTAssertEqual(CGPDFArrayGetCount(numbers), document.numberOfPages * 2)
        for index in 0..<document.numberOfPages {
            let page = try XCTUnwrap(document.page(at: index + 1)?.dictionary)
            var key = CGPDFInteger(-1), rowKey = CGPDFInteger(-1), row: CGPDFArrayRef?
            XCTAssertTrue(CGPDFDictionaryGetInteger(page, "StructParents", &key))
            XCTAssertTrue(CGPDFArrayGetInteger(numbers, index * 2, &rowKey))
            XCTAssertEqual(key, rowKey)
            XCTAssertTrue(CGPDFArrayGetArray(numbers, index * 2 + 1, &row))
            let entries = try XCTUnwrap(row)
            for mcid in 0..<CGPDFArrayGetCount(entries) {
                var object: CGPDFObjectRef?
                XCTAssertTrue(CGPDFArrayGetObject(entries, mcid, &object))
                if CGPDFObjectGetType(try XCTUnwrap(object)) == .null { continue }
                var item: CGPDFDictionaryRef?, owningPage: CGPDFDictionaryRef?, identifier = CGPDFInteger(-1)
                XCTAssertTrue(CGPDFArrayGetDictionary(entries, mcid, &item))
                let element = try XCTUnwrap(item)
                XCTAssertTrue(CGPDFDictionaryGetDictionary(element, "Pg", &owningPage))
                XCTAssertEqual(owningPage, page)
                XCTAssertTrue(CGPDFDictionaryGetInteger(element, "K", &identifier))
                XCTAssertEqual(identifier, mcid)
            }
        }
        return text
    }

    private func structureText(_ object: CGPDFObjectRef, depth: Int = 0) throws -> String {
        guard depth < 16 else {
            XCTFail("Unexpected recursive structure hierarchy in the original generated PDF.")
            throw PinkhaDocumentExportError.exportFailed
        }
        switch CGPDFObjectGetType(object) {
        case .dictionary:
            var value: CGPDFDictionaryRef?
            XCTAssertTrue(CGPDFObjectGetValue(object, .dictionary, &value))
            let dictionary = try XCTUnwrap(value)
            var actual: CGPDFStringRef?
            if CGPDFDictionaryGetString(dictionary, "ActualText", &actual) {
                return try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(actual))) as String
            }
            var children: CGPDFObjectRef?
            XCTAssertTrue(CGPDFDictionaryGetObject(dictionary, "K", &children))
            return try structureText(try XCTUnwrap(children), depth: depth + 1)
        case .array:
            var value: CGPDFArrayRef?
            XCTAssertTrue(CGPDFObjectGetValue(object, .array, &value))
            let array = try XCTUnwrap(value)
            var text = ""
            for index in 0..<CGPDFArrayGetCount(array) {
                var child: CGPDFObjectRef?
                XCTAssertTrue(CGPDFArrayGetObject(array, index, &child))
                text += try structureText(try XCTUnwrap(child), depth: depth + 1)
            }
            return text
        default:
            XCTFail("Original text structure leaf must expose ActualText.")
            throw PinkhaDocumentExportError.exportFailed
        }
    }
}
#endif
