#if canImport(CoreGraphics) && canImport(PDFKit)
import XCTest
import CoreGraphics
import PDFKit
import CryptoKit
@testable import PinkhaKit

@MainActor
final class PinkhaPDFLegacyStructureTests: XCTestCase {
    private func fixture(_ name: String) throws -> Data {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "pdf")
            ?? Bundle.module.url(forResource: name, withExtension: "pdf", subdirectory: "Fixtures"))
        return try Data(contentsOf: url)
    }

    func testRealLegacyCompletionPreservesEveryDrawingByteAndMapsActualContent() throws {
        let original = try fixture("PinkhaAuthoringLegacyTagsPublic20261203")
        let completed = try PinkhaPDFLegacyStructure.complete(original)
        XCTAssertEqual(completed.prefix(original.count), original)
        let beforeIDs = try fileIDs(original), afterIDs = try fileIDs(completed)
        XCTAssertEqual(afterIDs[0], beforeIDs[0], "The permanent file identifier must survive the update")
        XCTAssertNotEqual(afterIDs[1], beforeIDs[1], "The changing identifier must identify the completed content")
        try assertMappedNativeStructure(completed, expectedItems: 33)
        XCTAssertEqual(try renderedPixels(original), try renderedPixels(completed))
        let before = try XCTUnwrap(PDFDocument(data: original)?.string)
        let after = try XCTUnwrap(PDFDocument(data: completed)?.string)
        XCTAssertEqual(Data(before.utf8), Data(after.utf8))
        // A non-zero Data index must not change byte offsets in the PDF file.
        var envelope = Data(repeating: 0xA5, count: 37)
        envelope.append(original)
        let slice = envelope[37...]
        XCTAssertEqual(slice.startIndex, 37)
        XCTAssertEqual(try PinkhaPDFLegacyStructure.complete(slice), completed)
    }

    func testUnknownOrInconsistentLegacyGraphsAreNeverPromoted() throws {
        let original = try fixture("PinkhaAuthoringLegacyTagsPublic20261203")
        let mutations: [(String, String)] = [
            ("/IDTree 21 0 R", "/IDTree 20 0 R"),
            ("/S /Span", "/S /Note"),
            ("/ActualText", "/ID        "),
            ("/K 33  >>", "/K 32  >>"),
            ("/K 33  >>", "/K 99  >>"),
            ("/Pg 1 0 R", "/Pg 2 0 R"),
            ("/Info 66 0 R", "/Prev 66 0 R"),
            ("/Info 66 0 R", "/Info 21 0 R"),
            ("/Info 66 0 R", "/Info 20 0 R"),
            ("/Parent 2 0 R", "/Parent 8 0 R")
        ]
        for (old, new) in mutations {
            XCTAssertEqual(old.utf8.count, new.utf8.count)
            var malformed = original
            let range = try XCTUnwrap(malformed.range(of: Data(old.utf8)))
            malformed.replaceSubrange(range, with: new.utf8)
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(malformed), old)
        }
        // Preserve every byte offset while replacing the first literal
        // ActualText value with a PDF value of the wrong type.
        let start = try XCTUnwrap(original.range(of: Data("/ActualText ".utf8))).upperBound
        let nextKey = try XCTUnwrap(original.range(of: Data("\n/K ".utf8), in: start..<original.endIndex)).lowerBound
        let span = start..<nextKey
        XCTAssertGreaterThan(span.count, 4)
        for token in ["null", "42"] {
            var malformed = original
            let replacement = Data(token.utf8) + Data(repeating: 32, count: span.count - token.utf8.count)
            malformed.replaceSubrange(span, with: replacement)
            XCTAssertEqual(malformed.count, original.count)
            XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(malformed), "ActualText " + token)
        }
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(Data(original.dropLast(8))))
        var trailing = original; trailing.append(contentsOf: "unexpected trailer".utf8)
        XCTAssertThrowsError(try PinkhaPDFLegacyStructure.complete(trailing))
    }

    func testOriginalModernStructureRemainsByteIdentical() throws {
        let original = try fixture("PinkhaAuthoringStructuredTagsPublic20261204")
        XCTAssertEqual(try PinkhaPDFLegacyStructure.complete(original), original)
    }

    func testOriginalWriterCompletesLegacyTagsWithRealFootnotes() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let originalText = "שָׁלוֹם מקור Native SOURCE"
        let text = try PinkhaSemanticText(text: originalText)
            .capturing(anchor, range: NSRange(location: 0, length: originalText.utf16.count)).after
        let note = "הערת שׁוּלַיִם עם נִקּוּד"
        var blocks: [PinkhaAuthoringBlock] = [.init(id: "body", text: text)]
        for index in 0..<60 {
            blocks.append(try .init(id: "paragraph-\(index)", text: .init(text: "פסקה מקורית \(index) — עברית English")))
        }
        blocks.append(try .init(id: "footnote", text: .init(text: note), footnoteAnchor: anchor))
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
            title: "בדיקת יצוא", localeIdentifier: "he-IL", blocks: blocks)
        let before = snapshot.blocks.map { Data($0.text.text.utf8) }
        let output = try PinkhaPDFExport.data(for: snapshot, legacyTags: true)
        try PinkhaPDFExport.validateGeneratedStructure(output)
        let document = try XCTUnwrap(PDFDocument(data: output))
        XCTAssertGreaterThan(document.pageCount, 1)
        let structureText = try logicalStructureText(output)
        XCTAssertTrue(structureText.joined().contains(note))
        XCTAssertTrue(structureText.joined().contains("Native SOURCE"))
        try assertMappedNativeStructure(output, expectedItems: structureText.count)
        XCTAssertEqual(snapshot.blocks.map { Data($0.text.text.utf8) }, before)
        XCTAssertEqual(snapshot.blocks.first?.text.marks, text.marks)
        // The exact renderer output before completion still has the known
        // unresolved legacy graph. The caller returned its completed update.
        let firstEOF = try XCTUnwrap(output.range(of: Data("%%EOF\n".utf8)))
        let original = Data(output[..<firstEOF.upperBound])
        XCTAssertLessThan(original.count, output.count)
        XCTAssertThrowsError(try PinkhaPDFExport.validateGeneratedStructure(original))
        XCTAssertEqual(try renderedPixels(original), try renderedPixels(output))
    }

    private func logicalStructureText(_ data: Data) throws -> [String] {
        let document = try XCTUnwrap(CGPDFDocument(try XCTUnwrap(CGDataProvider(data: data as CFData))))
        let catalog = try XCTUnwrap(document.catalog)
        var root: CGPDFDictionaryRef?, logicalDocument: CGPDFDictionaryRef?, children: CGPDFArrayRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        XCTAssertTrue(CGPDFDictionaryGetDictionary(try XCTUnwrap(root), "K", &logicalDocument))
        XCTAssertTrue(CGPDFDictionaryGetArray(try XCTUnwrap(logicalDocument), "K", &children))
        let items = try XCTUnwrap(children)
        return try (0..<CGPDFArrayGetCount(items)).map { index in
            var item: CGPDFDictionaryRef?, actual: CGPDFStringRef?
            XCTAssertTrue(CGPDFArrayGetDictionary(items, index, &item))
            XCTAssertTrue(CGPDFDictionaryGetString(try XCTUnwrap(item), "ActualText", &actual))
            return try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(actual))) as String
        }
    }


    private func fileIDs(_ data: Data) throws -> [Data] {
        // These checked-in fresh CoreGraphics fixtures use hex byte strings.
        let marker = try XCTUnwrap(data.range(of: Data("/ID [".utf8), options: .backwards))
        let end = try XCTUnwrap(data.range(of: Data("]".utf8), in: marker.upperBound..<data.endIndex))
        let content = String(decoding: data[marker.upperBound..<end.lowerBound], as: UTF8.self)
        let tokens = content.split(whereSeparator: { $0 == "<" || $0 == ">" || $0.isWhitespace })
        XCTAssertEqual(tokens.count, 2)
        return tokens.map { Data($0.utf8) }
    }

    private func assertMappedNativeStructure(_ data: Data, expectedItems: Int) throws {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var root: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &root))
        let structure = try XCTUnwrap(root)
        var parent: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(structure, "ParentTree", &parent))
        let parents = try XCTUnwrap(parent)
        var unused: CGPDFObjectRef?
        XCTAssertFalse(CGPDFDictionaryGetObject(structure, "IDTree", &unused))
        var numbers: CGPDFArrayRef?
        XCTAssertTrue(CGPDFDictionaryGetArray(parents, "Nums", &numbers))
        let nums = try XCTUnwrap(numbers)
        XCTAssertEqual(CGPDFArrayGetCount(nums), document.numberOfPages * 2)
        var mapped = 0
        for index in 1...document.numberOfPages {
            let page = try XCTUnwrap(document.page(at: index))
            let dictionary = try XCTUnwrap(page.dictionary)
            var key = CGPDFInteger(-1), treeKey = CGPDFInteger(-1)
            XCTAssertTrue(CGPDFDictionaryGetInteger(dictionary, "StructParents", &key))
            XCTAssertEqual(key, index - 1)
            XCTAssertTrue(CGPDFArrayGetInteger(nums, (index - 1) * 2, &treeKey))
            XCTAssertEqual(treeKey, key)
            var item: CGPDFArrayRef?
            XCTAssertTrue(CGPDFArrayGetArray(nums, (index - 1) * 2 + 1, &item))
            let row = try XCTUnwrap(item)
            for mcid in 0..<CGPDFArrayGetCount(row) {
                var object: CGPDFObjectRef?
                XCTAssertTrue(CGPDFArrayGetObject(row, mcid, &object))
                let value = try XCTUnwrap(object)
                if CGPDFObjectGetType(value) == .null { continue }
                var element: CGPDFDictionaryRef?
                XCTAssertTrue(CGPDFArrayGetDictionary(row, mcid, &element))
                let node = try XCTUnwrap(element)
                var identifier = CGPDFInteger(-1); var owningPage: CGPDFDictionaryRef?
                XCTAssertTrue(CGPDFDictionaryGetInteger(node, "K", &identifier))
                XCTAssertEqual(identifier, mcid)
                XCTAssertTrue(CGPDFDictionaryGetDictionary(node, "Pg", &owningPage))
                XCTAssertEqual(owningPage, dictionary)
                var actual: CGPDFStringRef?
                XCTAssertTrue(CGPDFDictionaryGetString(node, "ActualText", &actual))
                XCTAssertGreaterThan(CGPDFStringGetLength(try XCTUnwrap(actual)), 0)
                mapped += 1
            }
        }
        XCTAssertEqual(mapped, expectedItems)
    }

    private func renderedPixels(_ data: Data) throws -> [Data] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        return try (1...document.numberOfPages).map { index in
            let page = try XCTUnwrap(document.page(at: index))
            let width = 298, height = 421
            var pixels = [UInt8](repeating: 0, count: width * height * 4)
            return try pixels.withUnsafeMutableBytes { bytes in
                let context = try XCTUnwrap(CGContext(data: bytes.baseAddress, width: width, height: height,
                    bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
                context.setFillColor(CGColor(gray: 1, alpha: 1))
                context.fill(CGRect(x: 0, y: 0, width: width, height: height))
                let box = page.getBoxRect(.mediaBox)
                context.scaleBy(x: CGFloat(width) / box.width, y: CGFloat(height) / box.height)
                context.drawPDFPage(page)
                return Data(bytes)
            }
        }
    }
}
#endif
