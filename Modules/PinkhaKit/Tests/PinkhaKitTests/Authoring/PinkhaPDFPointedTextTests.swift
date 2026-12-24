#if canImport(PDFKit)
import CoreGraphics
import Foundation
import PDFKit
import XCTest
@testable import PinkhaKit

/// Pointed Hebrew must leave the PDF as whole words. Before
/// PinkhaPDFPointedLine about half of these words were split by a false space.
/// Scalars are compared, because String equality hides a presentation form
/// that other programs' plain search would miss.
final class PinkhaPDFPointedTextTests: XCTestCase {
    private let words = ("וּבְּרָכָה הֶעָרָה בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ עַל פְּנֵי תְהוֹם "
        + "וְרוּחַ מְרַחֶפֶת הַמָּיִם שְׁמַע יִשְׂרָאֵל עֲבוֹדָה עֵץ צִוָּה לָנוּ מֹשֶׁה קְהִלַּת יַעֲקֹב דָּבָר חָכְמָה זָכָר וְחֹשֶׁךְ").split(separator: " ").map(String.init)

    private func same(_ first: String, _ second: String) -> Bool {
        first.unicodeScalars.elementsEqual(second.unicodeScalars)
    }

    func testPointedWordsStayWholeInBodyHeadingAndFootnote() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "pointed", objectID: "words")
        let text = words.joined(separator: " ")
        let body = try PinkhaSemanticText(text: text).capturing(anchor, range: NSRange(location: 0, length: words[0].utf16.count)).after
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "pointed", objectID: "words", title: "",
            localeIdentifier: "he-IL", blocks: [
                .init(id: "heading", text: try .init(text: "הִלְכוֹת שַׁבָּת"), style: .heading(1), direction: .rightToLeft),
                .init(id: "body", text: body, direction: .rightToLeft),
                .init(id: "note", text: try .init(text: text), direction: .rightToLeft, footnoteAnchor: anchor)
            ])
        for legacy in [false, true] {
            let pdf = try XCTUnwrap(PDFDocument(data: PinkhaPDFExport.data(for: snapshot, legacyTags: legacy)))
            let found = (pdf.string ?? "").split(whereSeparator: \.isWhitespace).map(String.init)
            for word in ["הִלְכוֹת", "שַׁבָּת"] { XCTAssertEqual(found.filter { same($0, word) }.count, 1, word) }
            // The first word carries the note number in the body.
            for word in words.dropFirst() { XCTAssertEqual(found.filter { same($0, word) }.count, 2, word) }
            XCTAssertFalse((pdf.string ?? "").unicodeScalars.contains("\u{FB20}"))
        }
    }

    func testUnpointedWordBesidePointedTextStaysSearchable() throws {
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "pointed", objectID: "mixed", title: "",
            localeIdentifier: "he-IL", blocks: [
                .init(id: "ltr", text: try .init(text: "NOTEONE הֶעָרָה"), direction: .leftToRight),
                .init(id: "rtl", text: try .init(text: "תּוֹרָה English עוד"), direction: .rightToLeft)
            ])
        let pdf = try XCTUnwrap(PDFDocument(data: PinkhaPDFExport.data(for: snapshot)))
        for word in ["NOTEONE", "הֶעָרָה", "תּוֹרָה", "English", "עוד"] {
            XCTAssertEqual(pdf.findString(word, withOptions: []).count, 1, word)
        }
    }

    func testUnderlineAndTypingOrderOfPointsDoNotChangeTheText() throws {
        // The same letter with qamats before dagesh, and with dagesh before qamats.
        let qamatsFirst = "צִו\u{05B8}\u{05BC}ה", dageshFirst = "צִו\u{05BC}\u{05B8}ה"
        let text = "עֶרֶב \(qamatsFirst) \(dageshFirst) English בְּרָכָה"
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "pointed", objectID: "underlined", title: "",
            localeIdentifier: "he-IL", blocks: [
                .init(id: "plain", text: try .init(text: text), direction: .rightToLeft),
                .init(id: "underlined", text: try .init(text: text),
                      inlineStyles: [.init(range: NSRange(location: 0, length: text.utf16.count), styles: .underline)],
                      direction: .rightToLeft)
            ])
        let pdf = try XCTUnwrap(PDFDocument(data: PinkhaPDFExport.data(for: snapshot)))
        let found = (pdf.string ?? "").split(whereSeparator: \.isWhitespace).map(String.init)
        for word in text.split(separator: " ").map(String.init) {
            XCTAssertEqual(found.filter { same($0, word) }.count, 2, word)
        }
    }

    func testPointedTextLooksTheSameAsPlainCoreText() throws {
        let line = try XCTUnwrap(CTLineCreateWithAttributedString(NSAttributedString(string: words.joined(separator: " "),
            attributes: [NSAttributedString.Key(kCTFontAttributeName as String): CTFontCreateWithName("Helvetica" as CFString, 24, nil)])) as CTLine?)
        func pixels(_ draw: (CGContext) -> Void) throws -> [UInt8] {
            let context = try XCTUnwrap(CGContext(data: nil, width: 1900, height: 80, bitsPerComponent: 8, bytesPerRow: 1900,
                space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue))
            context.setFillColor(gray: 1, alpha: 1)
            context.fill(CGRect(x: 0, y: 0, width: 1900, height: 80))
            context.setShouldSmoothFonts(false)
            context.setShouldSubpixelPositionFonts(true)
            context.setShouldSubpixelQuantizeFonts(false)
            context.textPosition = CGPoint(x: 10, y: 30)
            draw(context)
            return Array(UnsafeRawBufferPointer(start: try XCTUnwrap(context.data), count: 1900 * 80))
        }
        let original = try pixels { CTLineDraw(line, $0) }
        let pointed = try pixels { PinkhaPDFPointedLine().draw(line, text: words.joined(separator: " "), in: $0) }
        let ink = original.reduce(0) { $0 + 255 - Int($1) }
        let difference = zip(original, pointed).reduce(0) { $0 + abs(Int($1.0) - Int($1.1)) }
        XCTAssertGreaterThan(ink, 0)
        XCTAssertLessThan(Double(difference) / Double(ink), 0.03, "Only antialiasing may differ")
    }
}
#endif
