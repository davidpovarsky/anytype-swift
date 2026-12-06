import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics)
import PDFKit
import CoreGraphics

/// Genuine original writer acceptance. The first method is frozen on the
/// qualified writer before the new bounded layout is implemented.
final class PinkhaPDFBoundedParagraphTests: XCTestCase {
    private let pointed = "בְּרָכָה"
    private let unit = "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. "
    private var originalLongNote: String {
        "תחילתהערהמקוננת " + String(repeating: unit, count: 200) + "סיוםהערהמקוננת"
    }

    private func snapshot(noteText: String) throws -> PinkhaDocumentExportSnapshot {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000001")!)
        let body = "הפניהמקורית נשארת בתוך הפסקה המקורית."
        let marked = try PinkhaSemanticText(text: body)
            .capturing(anchor, range: (body as NSString).range(of: "הפניהמקורית")).after
        let blocks: [PinkhaAuthoringBlock] = [
            .init(id: "body", text: marked, direction: .rightToLeft,
                  indentationLevel: 1, indentationPoints: 20),
            try .init(id: "note", text: .init(text: "שורשהערה"),
                children: ["note-child", "note-reset"], direction: .rightToLeft,
                indentationLevel: 3, indentationPoints: 68, footnoteAnchor: anchor),
            try .init(id: "note-child", text: .init(text: noteText),
                children: ["note-grandchild"], direction: .rightToLeft,
                indentationLevel: 4, indentationPoints: 88),
            try .init(id: "note-grandchild", text: .init(text: "נכדהערהמקורית"),
                direction: .rightToLeft, indentationLevel: 5, indentationPoints: 108),
            try .init(id: "note-reset", text: .init(text: "בדיקתאפסמקורית"),
                direction: .rightToLeft, indentationLevel: 0, indentationPoints: 0)
        ]
        return .init(spaceID: "space", objectID: "document", title: "",
                     localeIdentifier: "he", blocks: blocks)
    }

    private func save(_ data: Data, name: String) throws {
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try data.write(to: directory.appendingPathComponent(name + ".pdf"))
        }
    }

    private func wordGeometry(_ pdf: PDFDocument) throws -> [[CGRect]] {
        var words: [[CGRect]] = []
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            let text = try XCTUnwrap(page.string) as NSString
            var search = NSRange(location: 0, length: text.length)
            while search.length > 0 {
                let range = text.range(of: pointed, options: [], range: search)
                if range.location == NSNotFound { break }
                XCTAssertEqual(Data(text.substring(with: range).utf8), Data(pointed.utf8))
                let selected = try XCTUnwrap(page.selection(for: range))
                XCTAssertEqual(Data(try XCTUnwrap(selected.string).utf8), Data(pointed.utf8))
                let bounds = selected.bounds(for: page)
                XCTAssertTrue(bounds.minX.isFinite && bounds.minY.isFinite &&
                              bounds.maxX.isFinite && bounds.maxY.isFinite && !bounds.isEmpty)
                XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(bounds))
                let glyphs = (range.location..<NSMaxRange(range)).map { offset in
                    page.characterBounds(at: offset).offsetBy(dx: -bounds.minX, dy: -bounds.minY)
                }
                XCTAssertEqual(glyphs.count, pointed.utf16.count)
                for glyph in glyphs {
                    XCTAssertTrue(glyph.minX.isFinite && glyph.minY.isFinite &&
                                  glyph.maxX.isFinite && glyph.maxY.isFinite)
                }
                words.append(glyphs)
                search = NSRange(location: NSMaxRange(range), length: text.length - NSMaxRange(range))
            }
        }
        return words
    }

    func testOriginalSinglePointedFootnotePreservesFullSourceGeometryAndReciprocalLinks() throws {
        let original = originalLongNote
        XCTAssertEqual(original.utf16.count, 12430)
        XCTAssertEqual(original.unicodeScalars.count, 12430)
        XCTAssertFalse(original.contains("\n"))
        let value = try snapshot(noteText: original)
        let source = value.blocks.map { Data($0.text.text.utf8) }
        let short = try snapshot(noteText: "תחילתהערהמקוננת " + unit + "סיוםהערהמקוננת")
        for legacy in [false, true] {
            let controlData = try PinkhaPDFExport.data(for: short, legacyTags: legacy)
            try save(controlData, name: "single-paragraph-short-\(legacy ? "legacy" : "modern")")
            let control = try XCTUnwrap(PDFDocument(data: controlData))
            let expectedWords = try wordGeometry(control)
            XCTAssertEqual(expectedWords.count, 1)
            let expected = try XCTUnwrap(expectedWords.first)

            // This is the complete original200-unit paragraph, with no newlines
            // or source substitution. The qualified baseline throws here.
            let data = try PinkhaPDFExport.data(for: value, legacyTags: legacy)
            try save(data, name: "single-paragraph-long-\(legacy ? "legacy" : "modern")")
            try PinkhaPDFExport.validateGeneratedStructure(data)
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThan(pdf.pageCount, 1)
            XCTAssertLessThan(pdf.pageCount, 20)
            let tagged = try actualText(data)
            XCTAssertNotNil(Data(tagged.utf8).range(of: Data((original + "\n").utf8)))
            // The original authorized note marker is the sole inserted body
            // character; do not strip unknown content to reconstruct the source.
            let referencedBody = "הפניהמקורית1 נשארת בתוך הפסקה המקורית."
            XCTAssertNotNil(Data(tagged.utf8).range(of: Data(referencedBody.utf8)))
            for block in value.blocks where block.id != "body" {
                XCTAssertNotNil(Data(tagged.utf8).range(of: Data(block.text.text.utf8)))
            }
            for word in ["תחילתהערהמקוננת", "סיוםהערהמקוננת", "נכדהערהמקורית", "בדיקתאפסמקורית"] {
                XCTAssertEqual(pdf.findString(word, withOptions: []).count, 1)
            }
            XCTAssertEqual(pdf.findString(pointed, withOptions: []).count, 200)
            let actual = try wordGeometry(pdf)
            XCTAssertEqual(actual.count, 200)
            for (wordIndex, glyphs) in actual.enumerated() {
                XCTAssertEqual(glyphs.count, expected.count)
                for (glyphIndex, pair) in zip(glyphs, expected).enumerated() {
                    let label = "legacy=\(legacy) word=\(wordIndex) UTF16=\(glyphIndex)"
                    XCTAssertEqual(pair.0.minX, pair.1.minX, accuracy: 0.05, label)
                    XCTAssertEqual(pair.0.minY, pair.1.minY, accuracy: 0.05, label)
                    XCTAssertEqual(pair.0.width, pair.1.width, accuracy: 0.05, label)
                    XCTAssertEqual(pair.0.height, pair.1.height, accuracy: 0.05, label)
                }
            }
            func rightEdge(_ word: String) throws -> CGFloat {
                let selection = try XCTUnwrap(pdf.findString(word, withOptions: []).first)
                return selection.bounds(for: try XCTUnwrap(selection.pages.first)).maxX
            }
            let zero = try rightEdge("בדיקתאפסמקורית")
            XCTAssertEqual(try rightEdge("תחילתהערהמקוננת") - zero, -20, accuracy: 0.75)
            XCTAssertEqual(try rightEdge("נכדהערהמקורית") - zero, -40, accuracy: 0.75)
            var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
            for pageIndex in 0..<pdf.pageCount {
                let page = try XCTUnwrap(pdf.page(at: pageIndex))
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
            XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) }, source)
            print("PDF_BOUNDED_ORIGINAL_NOTE legacy=\(legacy) UTF16=12430 pointedWords=\(actual.count) pages=\(pdf.pageCount) reciprocalLinks=\(links.count)")
        }
    }

    private func actualText(_ data: Data) throws -> String {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var root: CGPDFDictionaryRef?, logical: CGPDFDictionaryRef?, children: CGPDFArrayRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        let structure = try XCTUnwrap(root)
        XCTAssertTrue(CGPDFDictionaryGetDictionary(structure, "K", &logical))
        XCTAssertTrue(CGPDFDictionaryGetArray(try XCTUnwrap(logical), "K", &children))
        let items = try XCTUnwrap(children)
        var text = ""
        for index in 0..<CGPDFArrayGetCount(items) {
            var item: CGPDFDictionaryRef?, actual: CGPDFStringRef?
            XCTAssertTrue(CGPDFArrayGetDictionary(items, index, &item))
            XCTAssertTrue(CGPDFDictionaryGetString(try XCTUnwrap(item), "ActualText", &actual))
            text += try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(actual))) as String
        }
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
}
#endif
