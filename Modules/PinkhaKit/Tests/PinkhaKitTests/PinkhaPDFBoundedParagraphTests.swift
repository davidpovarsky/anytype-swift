import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics)
import PDFKit
import CoreGraphics
import CoreText
import CryptoKit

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
                // These offsets belong to page.string's logical UTF16 domain.
                // The retained original-PDF inspection proves that numeric
                // characterBounds indices select different content in these PDFs.
                let glyphs = try (range.location..<NSMaxRange(range)).map { offset in
                    let selectedUnit = try XCTUnwrap(page.selection(for:
                        NSRange(location: offset, length: 1)))
                    return selectedUnit.bounds(for: page)
                        .offsetBy(dx: -bounds.minX, dy: -bounds.minY)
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


    func testOriginalCompleteTailControlExplainsRejectedSpacingPremise() throws {
        let original = bpOriginalParagraph(originalLongNote, size: 9.5)
        let following = bpOriginalParagraph("ממשיכהפסקהמקורית עם מקור נוסף.", size: 9.5)
        XCTAssertEqual(bpSHA(Data(originalLongNote.utf8)),
            "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        let cases = [(name: "original-final-page", range: NSRange(location: 10112, length: 2319), lines: 22),
                     (name: "rejected-one-line-premise", range: NSRange(location: 12328, length: 103), lines: 1)]
        var casesJSON: [[String: Any]] = []
        var gaps: [CGFloat] = []
        var candidateHeightPremises: [CGFloat] = []
        for item in cases {
            let tail = original.attributedSubstring(from: item.range)
            let paragraphs = [tail, following]
            let combined = NSMutableAttributedString(attributedString: tail)
            combined.append(following)
            let trace = try PinkhaPDFExport.nativeParagraphPages(combined, width: 475,
                height: 600, paragraphSpacing: 5)
            XCTAssertEqual(trace.boundedParagraphs, 0)
            XCTAssertEqual(trace.pages.count, 1)
            let page = try XCTUnwrap(trace.pages.first)
            let actualLines = try bpLines(page)
            XCTAssertEqual(actualLines.count, item.lines + 1)

            // Independent original complete-paragraph path from baseline2ea:
            // default nil typesetter; real CTFrame; ceil(max(suggested height,
            // last native baseline + descent + paragraph spacing)).
            // This control never invokes the new bounded paragraph source.
            var top: CGFloat = 0
            var sourceOffset = 0
            var originalRecords: [[String: Any]] = []
            var originalOrigins: [CGPoint] = []
            var suggestedHeights: [CGFloat] = []
            var originalUsedHeights: [CGFloat] = []
            for paragraph in paragraphs {
                let typesetter = try XCTUnwrap(
                    CTTypesetterCreateWithAttributedStringAndOptions(paragraph, nil))
                let setter = CTFramesetterCreateWithTypesetter(typesetter)
                let remaining = CGRect(x: 0, y: top, width: 475, height: 600 - top)
                let path = CGRect(x: remaining.minX, y: 600 - remaining.maxY,
                                  width: remaining.width, height: remaining.height)
                let frame = CTFramesetterCreateFrame(setter, CFRange(location: 0, length: 0),
                                                     CGPath(rect: path, transform: nil), nil)
                let visible = CTFrameGetVisibleStringRange(frame)
                XCTAssertEqual(visible.location, 0)
                XCTAssertEqual(visible.length, paragraph.length)
                let lines = CTFrameGetLines(frame) as! [CTLine]
                var origins = [CGPoint](repeating: .zero, count: lines.count)
                CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
                for (index, line) in lines.enumerated() {
                    originalRecords.append(try bpOriginalOffsetRecord(line, offset: sourceOffset))
                    originalOrigins.append(CGPoint(x: path.minX + origins[index].x,
                                                   y: path.minY + origins[index].y))
                }
                let size = CTFramesetterSuggestFrameSizeWithConstraints(setter,
                    CFRange(location: 0, length: visible.length), nil,
                    CGSize(width: remaining.width, height: CGFloat.greatestFiniteMagnitude), nil)
                let last = try XCTUnwrap(lines.last)
                let origin = try XCTUnwrap(origins.last)
                var descent: CGFloat = 0
                _ = CTLineGetTypographicBounds(last, nil, &descent, nil)
                let textHeight = remaining.height - origin.y + descent
                let used = ceil(max(size.height, textHeight + 5))
                XCTAssertTrue(used.isFinite && used > 0)
                suggestedHeights.append(size.height)
                originalUsedHeights.append(used)
                top += used
                sourceOffset += paragraph.length
            }
            XCTAssertEqual(try bpJSON(actualLines.map(\.record)), try bpJSON(originalRecords))
            XCTAssertEqual(actualLines.map(\.origin), originalOrigins)
            XCTAssertEqual(page.usedHeight, top)
            let expectedMeasured = suggestedHeights.reduce(CGFloat.zero) { $0 + ceil($1 + 5) }
            XCTAssertEqual(trace.measuredHeight, expectedMeasured)
            XCTAssertEqual(sourceOffset, combined.length)

            // Index translation is observational only; no source or CTLine is changed.
            var globalRecords: [[String: Any]] = []
            for drawing in page.frames {
                let lines = CTFrameGetLines(drawing.frame) as! [CTLine]
                for line in lines.prefix(drawing.lineCount) {
                    globalRecords.append(try bpOriginalOffsetRecord(line,
                        offset: item.range.location + drawing.sourceOffset))
                }
            }
            let gap = originalOrigins[item.lines - 1].y - originalOrigins[item.lines].y
            gaps.append(gap)
            let prefixAdvance: CGFloat = item.lines == 22 ? 1200 : 1462.5
            let premise = ceil(prefixAdvance + suggestedHeights[0] + 5) + ceil(suggestedHeights[1] + 5)
            candidateHeightPremises.append(premise)
            casesJSON.append([
                "name": item.name, "sourceRange": [item.range.location, item.range.length],
                "defaultWholeTypesetters": 2, "boundedParagraphs": trace.boundedParagraphs,
                "lineCount": actualLines.count, "sourceUTF16": combined.length,
                "sourceSHA256": bpSHA(Data(combined.string.utf8)),
                "suggestedHeights": suggestedHeights.map(Double.init),
                "originalUsedHeights": originalUsedHeights.map(Double.init),
                "originalMeasuredHeight": Double(expectedMeasured),
                "originalPhysicalPageUsedHeight": Double(top),
                "originalBaselineGap": Double(gap),
                "immutableOraclePrefixAdvance": Double(prefixAdvance),
                "heightPremise": Double(premise),
                "lineOrigins": originalOrigins.map { [Double($0.x), Double($0.y)] },
                "linesWithOriginalSourceIndices": globalRecords
            ])
        }
        XCTAssertNotEqual(gaps[0], gaps[1],
                          "The original ceil is tied to paragraph baseline phase, not a universal one-line gap.")
        XCTAssertNotEqual(candidateHeightPremises[0], candidateHeightPremises[1],
                          "Adding a fractional advance to an already rounded one-line suggestion is not an original height oracle.")
        let data = try bpJSON([
            "source": "f31b563 product; independent baseline2ea complete-paragraph formula",
            "defaultWorkLimitPreserved": true, "productSourceChanged": false,
            "cases": casesJSON
        ])
        try saveDiagnostic(data, fileName: "original-complete-tail-spacing-controls.json")
        print("PDF_ORIGINAL_COMPLETE_TAIL_CONTROL gaps=\(gaps) heightPremises=\(candidateHeightPremises)")
    }

    private func saveDiagnostic(_ data: Data, fileName: String) throws {
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try data.write(to: directory.appendingPathComponent(fileName))
        }
    }

    func testOriginalParagraphPaginationMatchesSealedWholeContextOracle() throws {
        XCTAssertEqual(bpSHA(Data(originalLongNote.utf8)),
            "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        let paragraph = bpOriginalParagraph(originalLongNote, size: 9.5)
        let trace = try PinkhaPDFExport.nativeParagraphPages(paragraph, width: 475,
                                                            height: 600, paragraphSpacing: 5)
        XCTAssertEqual(trace.boundedParagraphs, 1)
        XCTAssertEqual(trace.pages.count, 3)
        XCTAssertEqual(trace.pages.map { [$0.range.location, $0.range.length] },
                       [[0, 5054], [5054, 5058], [10112, 2319]])
        var frames: [[String: Any]] = []
        var lineCounts: [Int] = []
        var consumed = 0
        for page in trace.pages {
            XCTAssertEqual(page.range.location, consumed)
            consumed += page.range.length
            let lines = try bpLines(page)
            lineCounts.append(lines.count)
            frames.append(["visibleRange": bpRange(page.range),
                "lineOrigins": lines.map { [Double($0.origin.x), Double($0.origin.y)] },
                "lines": lines.map(\.record)])
            for drawing in page.frames {
                XCTAssertLessThanOrEqual(drawing.text.length, 4096)
            }
        }
        XCTAssertEqual(consumed, paragraph.length)
        XCTAssertEqual(lineCounts, [48, 48, 22])
        let record: [String: Any] = [
            "completeLength": paragraph.length, "consumedLength": consumed,
            "width": 475.0, "height": 600.0, "frames": frames
        ]
        let actual = try bpJSON(record)
        try saveDiagnostic(actual, fileName: "bounded-original-pagination.json")
        // SHA of the immutable, independently rendered original whole-paragraph
        // oracle, not a record produced or fitted by the bounded implementation.
        // It binds all118 line/run glyph IDs, fonts, status, indices, positions,
        // advances, widths and both x/y origins on all three original pages.
        XCTAssertEqual(bpSHA(actual),
            "4934d5c0bad8d552370983a0f739219056730bd6b3bb045e9dcf48f9e3c4d5f4")
        XCTAssertEqual(Data(paragraph.string.utf8), Data((originalLongNote + "\n").utf8))
        print("PDF_BOUNDED_PAGINATION pages=\(trace.pages.count) lines=\(lineCounts.reduce(0,+)) completeUTF16=\(consumed) SHA256=\(bpSHA(actual))")
    }

    func testOriginalEndSpacingAndFollowingParagraphMatchNativeShortControl() throws {
        let original = bpOriginalParagraph(originalLongNote, size: 9.5)
        let following = bpOriginalParagraph("ממשיכהפסקהמקורית עם מקור נוסף.", size: 9.5)
        let combined = NSMutableAttributedString(attributedString: original)
        combined.append(following)
        let trace = try PinkhaPDFExport.nativeParagraphPages(combined, width: 475,
                                                            height: 600, paragraphSpacing: 5)
        XCTAssertEqual(trace.boundedParagraphs, 1)
        XCTAssertEqual(trace.pages.count, 3)
        let lastPage = try XCTUnwrap(trace.pages.last)
        let lines = try bpLines(lastPage)
        // Last original line range from immutable oracle4934d5, before any
        // bounded implementation: [12328,103], origin[23.754638671875,328.5].
        let last = try XCTUnwrap(lines.first { ($0.record["range"] as? [Int]) == [12328, 103] })
        let next = try XCTUnwrap(lines.first { ($0.record["range"] as? [Int])?.first == original.length })

        let tail = original.attributedSubstring(from: NSRange(location: 10112, length: 2319))
        let controlText = NSMutableAttributedString(attributedString: tail)
        controlText.append(following)
        let control = try PinkhaPDFExport.nativeParagraphPages(controlText, width: 475,
                                                              height: 600, paragraphSpacing: 5)
        XCTAssertEqual(control.boundedParagraphs, 0)
        XCTAssertEqual(control.pages.count, 1)
        let controlLines = try bpLines(try XCTUnwrap(control.pages.first))
        XCTAssertEqual(controlLines.count, 23)
        XCTAssertEqual(lines.count, controlLines.count)
        let controlLastOriginal = try XCTUnwrap(controlLines.dropLast().last)
        let controlNext = try XCTUnwrap(controlLines.last)
        XCTAssertEqual(last.origin.y - next.origin.y, controlLastOriginal.origin.y - controlNext.origin.y)
        XCTAssertEqual(next.origin.x, controlNext.origin.x)
        XCTAssertEqual(lines.map(\.origin), controlLines.map(\.origin))
        var originalControlRecords: [[String: Any]] = []
        for drawing in try XCTUnwrap(control.pages.first).frames {
            let originalLines = CTFrameGetLines(drawing.frame) as! [CTLine]
            for line in originalLines.prefix(drawing.lineCount) {
                originalControlRecords.append(try bpOriginalOffsetRecord(line,
                    offset: 10112 + drawing.sourceOffset))
            }
        }
        XCTAssertEqual(try bpJSON(lines.map(\.record)), try bpJSON(originalControlRecords))

        let tailTypesetter = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(tail, nil))
        let nextTypesetter = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(following, nil))
        let tailSize = CTFramesetterSuggestFrameSizeWithConstraints(CTFramesetterCreateWithTypesetter(tailTypesetter),
            CFRange(location: 0, length: 0), nil, CGSize(width: 475, height: CGFloat.greatestFiniteMagnitude), nil)
        let nextSize = CTFramesetterSuggestFrameSizeWithConstraints(CTFramesetterCreateWithTypesetter(nextTypesetter),
            CFRange(location: 0, length: 0), nil, CGSize(width: 475, height: CGFloat.greatestFiniteMagnitude), nil)
        // Original oracle4934d5 puts the final page's first baseline at1209
        // versus9 on page1: advance1200. The independent default complete-tail
        // control R4 (e608ff33) preserves the same22-line rounding phase.
        // A separately rounded one-line tail plus1462.5 was disproved in R4.
        let expectedOriginalHeight: CGFloat = ceil(CGFloat(1200) + tailSize.height + 5)
        let expectedFollowingHeight: CGFloat = ceil(nextSize.height + 5)
        let expected = expectedOriginalHeight + expectedFollowingHeight
        XCTAssertEqual(trace.measuredHeight, expected)
        XCTAssertEqual(Data(combined.string.utf8), Data((originalLongNote + "\n" + following.string).utf8))
        let record: [String: Any] = [
            "actualHeight": Double(trace.measuredHeight), "expectedOriginalHeight": Double(expected),
            "actualParagraphGap": Double(last.origin.y - next.origin.y),
            "originalShortParagraphGap": Double(controlLastOriginal.origin.y - controlNext.origin.y),
            "pages": trace.pages.count, "sourceUTF16": combined.length
        ]
        try saveDiagnostic(try bpJSON(record), fileName: "bounded-original-end-spacing.json")
        print("PDF_BOUNDED_END_SPACING \(record)")
    }

    func testUnprovedContextsNeverSelectBoundedParagraphLayout() throws {
        let base = originalLongNote
        let stringCases: [(String, String)] = [
            ("Latin", base + "A"), ("digits", base + "1"), ("bidi embedding", base + "\u{202B}"),
            ("directional isolate", base + "\u{2067}"), ("nonbreaking space", base + "\u{00A0}"),
            ("orphan niqqud", "\u{05B0}" + base), ("joiner", base + "\u{200D}"),
            ("unknown punctuation", base + "!"), ("unproved word cut", String(repeating: "א", count: 12430))
        ]
        var values = stringCases.map { ($0.0, bpOriginalParagraph($0.1, size: 9.5)) }
        for name in ["different font", "external link", "different foreground", "unproved paragraph metric"] {
            let text = NSMutableAttributedString(attributedString: bpOriginalParagraph(base, size: 9.5))
            let full = NSRange(location: 0, length: text.length)
            if name == "different font" {
                text.addAttribute(NSAttributedString.Key(kCTFontAttributeName as String),
                    value: CTFontCreateWithName("Helvetica" as CFString, 12, nil), range: full)
            } else if name == "external link" {
                text.addAttribute(.link, value: try XCTUnwrap(URL(string: "https://example.org/original")),
                                  range: NSRange(location: 10, length: 3))
            } else if name == "different foreground" {
                text.addAttribute(NSAttributedString.Key(kCTForegroundColorAttributeName as String),
                                  value: CGColor(srgbRed: 0.2, green: 0.3, blue: 0.4, alpha: 1), range: full)
            } else {
                text.addAttribute(NSAttributedString.Key(kCTParagraphStyleAttributeName as String),
                                  value: bpParagraphStyle(footnote: false), range: full)
            }
            values.append((name, text))
        }
        var wholeAccepted = 0, refused = 0
        for (name, text) in values {
            let whole = CTTypesetterCreateWithAttributedStringAndOptions(text, nil)
            if whole != nil {
                let actual = try PinkhaPDFExport.nativeParagraphPages(text, width: 475,
                                                                     height: 600, paragraphSpacing: 5)
                XCTAssertEqual(actual.boundedParagraphs, 0, name)
                wholeAccepted += 1
            } else {
                XCTAssertThrowsError(try PinkhaPDFExport.nativeParagraphPages(text, width: 475,
                                                                             height: 600, paragraphSpacing: 5), name) { error in
                    guard case PinkhaDocumentExportError.unsupportedBlock = error else {
                        return XCTFail("Unexpected refusal for \(name): \(error)")
                    }
                }
                refused += 1
            }
        }
        XCTAssertEqual(wholeAccepted + refused, 13)
        print("PDF_BOUNDED_NEGATIVE_CONTEXTS originalWholeAccepted=\(wholeAccepted) refused=\(refused) bounded=0")
    }


    func testOriginalKeepGroupDefersHeadingWithFirstBoundedFootnoteLine() throws {
        let prefix = NSMutableAttributedString(string: "")
        for _ in 0..<26 { prefix.append(bpOriginalParagraph("מילוימקורי בשורה קצרה.", size: 9.5)) }
        let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
        let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
        let plain = CTFontCreateWithName("Helvetica" as CFString, 19, nil)
        let bold = CTFontCreateCopyWithSymbolicTraits(plain, 19, nil, .boldTrait, .boldTrait) ?? plain
        let style = bpParagraphStyle(footnote: true)
        // Exact attributes of the original writer's footnote heading2,
        // including its separate original unbolded paragraph terminator.
        let heading = NSMutableAttributedString(string: "כותרתמקורית",
            attributes: [fontKey: bold, paragraphKey: style,
                         NSAttributedString.Key(kCTForegroundColorAttributeName as String): CGColor(gray: 0, alpha: 1)])
        heading.append(NSAttributedString(string: "\n", attributes: [fontKey: plain, paragraphKey: style]))
        heading.addAttributes([NSAttributedString.Key("PinkhaPDFKeepWithNext"): true,
            NSAttributedString.Key("PinkhaPDFIndentation"): 0,
            NSAttributedString.Key("PinkhaPDFRightToLeft"): true],
            range: NSRange(location: 0, length: heading.length))
        let prefixControl = try PinkhaPDFExport.nativeParagraphPages(prefix, width: 475,
                                                                     height: 1000, paragraphSpacing: 5)
        let headingControl = try PinkhaPDFExport.nativeParagraphPages(heading, width: 475,
                                                                      height: 1000, paragraphSpacing: 5)
        XCTAssertEqual(prefixControl.boundedParagraphs, 0)
        XCTAssertEqual(headingControl.boundedParagraphs, 0)
        // Boundary comes only from genuine short original controls: enough
        // for the prefix and heading, with no room for the following first line.
        let height = prefixControl.measuredHeight + headingControl.measuredHeight
        let value = NSMutableAttributedString(attributedString: prefix)
        value.append(heading)
        value.append(bpOriginalParagraph(originalLongNote, size: 9.5))
        let original = Data(value.string.utf8)
        let actual = try PinkhaPDFExport.nativeParagraphPages(value, width: 475,
                                                             height: height, paragraphSpacing: 5)
        XCTAssertEqual(actual.boundedParagraphs, 1)
        XCTAssertGreaterThan(actual.pages.count, 2)
        let first = try XCTUnwrap(actual.pages.first)
        XCTAssertEqual(first.range.location, 0)
        XCTAssertEqual(first.range.length, prefix.length)
        XCTAssertGreaterThan(actual.pages.count, 1)
        let second = actual.pages[1]
        XCTAssertEqual(second.range.location, prefix.length)
        let lines = try bpLines(second)
        XCTAssertEqual((try XCTUnwrap(lines.first).record["range"] as? [Int])?.first, prefix.length)
        XCTAssertTrue(lines.contains { ($0.record["range"] as? [Int])?.first == prefix.length + heading.length })
        XCTAssertEqual(actual.pages.reduce(0) { $0 + $1.range.length }, value.length)
        XCTAssertEqual(Data(value.string.utf8), original)
        print("PDF_BOUNDED_KEEP_GROUP prefixUTF16=\(prefix.length) pageHeight=\(height) pages=\(actual.pages.count)")
    }

    func testOriginalLongFootnoteCellKeepsCanonicalRowsEmptyCellsAndReturn() throws {
        let noteAnchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000002")!)
        let body = "מראהמקורלטבלה"
        let semantic = try PinkhaSemanticText(text: body).capturing(noteAnchor,
            range: NSRange(location: 0, length: body.utf16.count)).after
        let table = PinkhaAuthoringTable(columnIDs: ["long-column", "blank-column", "absent-column"], rows: [
            .init(id: "original-pointed-row", isHeader: true, cellBlockIDs: ["original-long-cell", "original-blank-cell", nil]),
            .init(id: "original-final-row", isHeader: false, cellBlockIDs: ["original-final-cell", nil, nil])
        ])
        let value = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document", title: "",
            localeIdentifier: "he", blocks: [
                .init(id: "original-table-source", text: semantic, direction: .rightToLeft),
                try .init(id: "original-long-note-table", text: .init(text: ""),
                    children: table.materializedCellBlockIDs, direction: .rightToLeft,
                    footnoteAnchor: noteAnchor, table: table),
                try .init(id: "original-long-cell", text: .init(text: originalLongNote), direction: .rightToLeft),
                try .init(id: "original-blank-cell", text: .init(text: ""), direction: .rightToLeft),
                try .init(id: "original-final-cell", text: .init(text: "סיוםטבלהמקורית"), direction: .rightToLeft)
            ])
        let original = value.blocks.map { (Data($0.id.utf8), Data($0.text.text.utf8)) }
        for legacy in [false, true] {
            let generated = try PinkhaPDFExport.generatedData(for: value, legacyTags: legacy)
            XCTAssertNil(generated.outlines)
            let data: Data
            if let witness = generated.tables {
                let fragments = witness.fragments.filter { $0.rowID == "original-pointed-row" }
                XCTAssertGreaterThan(fragments.count, 1)
                var end = 0
                for (index, fragment) in fragments.enumerated() {
                    XCTAssertEqual(fragment.tableID, "original-long-note-table")
                    XCTAssertTrue(fragment.header)
                    XCTAssertEqual(fragment.columnIDs, table.columnIDs)
                    XCTAssertEqual(fragment.cells.count, 3)
                    let cell = fragment.cells[0]
                    XCTAssertEqual(cell.sourceID, "original-long-cell")
                    XCTAssertEqual(Data(try XCTUnwrap(cell.original).utf8), Data((originalLongNote + "\n").utf8))
                    XCTAssertEqual(cell.range.lowerBound, end)
                    XCTAssertGreaterThan(cell.range.upperBound, end)
                    end = cell.range.upperBound
                    let blank = fragment.cells[1], absent = fragment.cells[2]
                    XCTAssertEqual(blank.sourceID, "original-blank-cell")
                    XCTAssertEqual(Data(try XCTUnwrap(blank.original).utf8), Data("\n".utf8))
                    XCTAssertEqual(blank.range, index == 0 ? 0..<1 : 1..<1)
                    XCTAssertNil(absent.sourceID)
                    XCTAssertNil(absent.original)
                    XCTAssertEqual(absent.range, 0..<0)
                }
                XCTAssertEqual(end, originalLongNote.utf16.count + 1)
                data = try PinkhaPDFLegacyStructure.complete(generated.data, tables: witness)
            } else {
                XCTAssertFalse(legacy)
                data = try PinkhaPDFLegacyStructure.complete(generated.data)
            }
            XCTAssertTrue(data.starts(with: generated.data))
            try PinkhaPDFExport.validateGeneratedStructure(data)
            try save(generated.data, name: "bounded-footnote-table-raw-\(legacy)")
            try save(data, name: "bounded-footnote-table-\(legacy)")
            let pdf = try XCTUnwrap(PDFDocument(data: data))
            XCTAssertGreaterThan(pdf.pageCount, 2)
            XCTAssertLessThan(pdf.pageCount, 20)
            let tags = try boundedTaggedSnapshot(data)
            let roles = try XCTUnwrap(tags["roles"] as? [String])
            XCTAssertEqual(roles.filter { $0 == "Table" }.count, 1)
            XCTAssertEqual(roles.filter { $0 == "TR" }.count, 2)
            XCTAssertEqual(roles.filter { $0 == "TH" }.count, 3)
            XCTAssertEqual(roles.filter { $0 == "TD" }.count, 3)
            XCTAssertTrue(boundedCanonicalTableGraph(tags), "Exact ordered rows and per-cell source assignment")
            try saveDiagnostic(try bpJSON(tags), fileName: "bounded-footnote-table-tags-\(legacy).json")
            let parents = try XCTUnwrap(tags["parentIndices"] as? [Int])
            let tableNode = try XCTUnwrap(roles.firstIndex(of: "Table"))
            let rows = roles.indices.filter { parents[$0] == tableNode }
            XCTAssertEqual(rows.count, 2)
            let firstRow = try XCTUnwrap(rows.first)
            let secondRow = try XCTUnwrap(rows.dropFirst().first)
            let reversedRows = try boundedSwappingSubtrees(firstRow, secondRow, in: tags)
            XCTAssertFalse(boundedCanonicalTableGraph(reversedRows),
                           "Equal role totals and source substrings cannot admit reversed original rows")
            let cells = roles.indices.filter { parents[$0] == firstRow }
            XCTAssertEqual(cells.count, 3)
            let misplacedCell = try boundedSwappingSubtrees(try XCTUnwrap(cells.first),
                try XCTUnwrap(cells.dropFirst().first), in: tags)
            XCTAssertFalse(boundedCanonicalTableGraph(misplacedCell),
                           "The complete original paragraph must remain owned by its original first cell")
            let actualText = (try XCTUnwrap(tags["actualText"] as? [String])).joined()
            XCTAssertNotNil(Data(actualText.utf8).range(of: Data((originalLongNote + "\n").utf8)))
            XCTAssertNotNil(Data(actualText.utf8).range(of: Data("סיוםטבלהמקורית\n".utf8)))
            for token in ["תחילתהערהמקוננת", "סיוםהערהמקוננת", "סיוםטבלהמקורית"] {
                XCTAssertEqual(pdf.findString(token, withOptions: []).count, 1)
            }
            let words = pdf.findString(pointed, withOptions: [])
            XCTAssertEqual(words.count, 200)
            for word in words {
                let page = try XCTUnwrap(word.pages.first)
                let bounds = word.bounds(for: page)
                XCTAssertTrue(bounds.minX.isFinite && bounds.minY.isFinite &&
                              bounds.maxX.isFinite && bounds.maxY.isFinite && !bounds.isEmpty)
                XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(bounds))
                XCTAssertGreaterThanOrEqual(bounds.minX, 54 - 0.75)
                XCTAssertLessThanOrEqual(bounds.maxX, 54 + 487.28 / 3 + 0.75)
            }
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
                    $0.0 === destination.page && $0.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
                }
                XCTAssertEqual(targets.count, 1)
                let target = try XCTUnwrap(targets.first)
                XCTAssertTrue(target.2.page === page)
                XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
            }
            XCTAssertEqual(value.blocks.map { Data($0.id.utf8) }, original.map(\.0))
            XCTAssertEqual(value.blocks.map { Data($0.text.text.utf8) }, original.map(\.1))
            print("PDF_BOUNDED_TABLE legacy=\(legacy) pages=\(pdf.pageCount) pointedWords=\(words.count) originalRows=2 reciprocalLinks=\(links.count)")
        }
    }


    /// Validate the real native tree in its original traversal order. The
    /// expected cells are independent original fixture source values.
    private func boundedCanonicalTableGraph(_ tags: [String: Any]) -> Bool {
        guard let roles = tags["roles"] as? [String],
              let parents = tags["parentIndices"] as? [Int],
              let actual = tags["nodeActualText"] as? [Any],
              roles.count == parents.count, roles.count == actual.count,
              actual.allSatisfy({ $0 is String || $0 is NSNull }),
              roles.indices.allSatisfy({ parents[$0] >= -1 && parents[$0] < $0 }) else { return false }
        func children(_ parent: Int) -> [Int] { roles.indices.filter { parents[$0] == parent } }
        let documents = roles.indices.filter { roles[$0] == "Document" }
        let tables = roles.indices.filter { roles[$0] == "Table" }
        guard documents.count == 1, tables.count == 1,
              parents[documents[0]] == -1, parents[tables[0]] == documents[0],
              actual[documents[0]] is NSNull, actual[tables[0]] is NSNull else { return false }
        let rows = children(tables[0])
        guard rows.count == 2, rows.allSatisfy({ roles[$0] == "TR" }),
              roles.filter({ $0 == "TR" }).count == 2 else { return false }
        let expected = [[originalLongNote + "\n", "\n", ""], ["סיוםטבלהמקורית\n", "", ""]]
        var cellCount = 0
        for (rowIndex, row) in rows.enumerated() {
            guard actual[row] is NSNull else { return false }
            let cells = children(row)
            guard cells.count == 3 else { return false }
            cellCount += cells.count
            for (column, cell) in cells.enumerated() {
                guard roles[cell] == (rowIndex == 0 ? "TH" : "TD"),
                      actual[cell] is NSNull else { return false }
                let spans = children(cell)
                guard spans.allSatisfy({ roles[$0] == "Span" && children($0).isEmpty && actual[$0] is String }) else {
                    return false
                }
                let value = spans.compactMap { actual[$0] as? String }.joined()
                guard Data(value.utf8) == Data(expected[rowIndex][column].utf8) else { return false }
                if expected[rowIndex][column].isEmpty {
                    guard spans.isEmpty else { return false } // nil cells have no materialized line
                } else if rowIndex == 0, column == 1 {
                    guard spans.count == 1 else { return false } // real empty source has exactly its original LF
                }
            }
        }
        return cellCount == 6 && roles.filter { $0 == "TH" || $0 == "TD" }.count == 6
    }

    /// A checker mutation only: permute two adjacent whole native subtrees and
    /// translate every parent index. Original PDF bytes are never changed.
    private func boundedSwappingSubtrees(_ first: Int, _ second: Int,
                                        in tags: [String: Any]) throws -> [String: Any] {
        let roles = try XCTUnwrap(tags["roles"] as? [String])
        let parents = try XCTUnwrap(tags["parentIndices"] as? [Int])
        let actual = try XCTUnwrap(tags["nodeActualText"] as? [Any])
        guard roles.count == parents.count, roles.count == actual.count,
              roles.indices.allSatisfy({ parents[$0] >= -1 && parents[$0] < $0 }) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        func subtree(_ node: Int) -> [Int] {
            roles.indices.filter { index in
                var current = index
                while current >= 0 {
                    if current == node { return true }
                    current = parents[current]
                }
                return false
            }
        }
        let a = subtree(first), b = subtree(second)
        XCTAssertEqual(parents[first], parents[second])
        XCTAssertEqual(a, Array(first..<(first + a.count)))
        XCTAssertEqual(b, Array(second..<(second + b.count)))
        XCTAssertEqual(first + a.count, second)
        let order = Array(0..<first) + b + a + Array((second + b.count)..<roles.count)
        XCTAssertEqual(Set(order), Set(roles.indices))
        let newIndices = Dictionary(uniqueKeysWithValues: order.enumerated().map { ($0.element, $0.offset) })
        var result = tags
        result["roles"] = order.map { roles[$0] }
        result["parentIndices"] = try order.map { parents[$0] < 0 ? -1 : try XCTUnwrap(newIndices[parents[$0]]) }
        result["nodeActualText"] = order.map { actual[$0] }
        // Keep the original joined-text list intentionally: the old aggregate
        // substring/role-count checker would accept this ownership mutation.
        return result
    }

    private func boundedTaggedSnapshot(_ data: Data) throws -> [String: Any] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        let catalog = try XCTUnwrap(document.catalog)
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var nodes: [CGPDFDictionaryRef] = []
        var roles: [String] = [], text: [String] = [], parents: [Int] = []
        var nodeActualText: [Any] = []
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
                let original = try XCTUnwrap(CGPDFStringCopyTextString(actual) as String?)
                text.append(original); nodeActualText.append(original)
            } else {
                nodeActualText.append(NSNull())
            }
            _ = CGPDFDictionaryGetObject(value, "K", &k)
            for child in try children(k) { try walk(child, parent: value, depth: depth + 1) }
        }
        var k: CGPDFObjectRef?
        _ = CGPDFDictionaryGetObject(root, "K", &k)
        for child in try children(k) { try walk(child, parent: root, depth: 0) }
        return ["roles": roles, "parentIndices": parents, "actualText": text, "nodeActualText": nodeActualText]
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
private enum BoundedParagraphFixtureError: Error { case invalidNativeIndex }

private func bpRange(_ value: CFRange) -> [Int] { [value.location, value.length] }
private func bpRect(_ value: CGRect) -> [String: Any] {
    if value.isNull { return ["null": true] }
    if value.isInfinite { return ["infinite": true] }
    return ["x": Double(value.origin.x), "y": Double(value.origin.y),
            "width": Double(value.width), "height": Double(value.height)]
}

private func bpParagraphStyle(footnote: Bool) -> CTParagraphStyle {
    var direction: CTWritingDirection = .rightToLeft
    var alignment: CTTextAlignment = .right
    var spacing: CGFloat = footnote ? 5 : 8
    var lineSpacing: CGFloat = footnote ? 1.5 : 3
    var head: CGFloat = 0
    var tail: CGFloat = 0
    var firstLine: CGFloat = 0
    return withUnsafePointer(to: &direction) { directionPointer in
        withUnsafePointer(to: &alignment) { alignmentPointer in
            withUnsafePointer(to: &spacing) { spacingPointer in
                withUnsafePointer(to: &lineSpacing) { linePointer in
                    withUnsafePointer(to: &head) { headPointer in
                        withUnsafePointer(to: &tail) { tailPointer in
                            withUnsafePointer(to: &firstLine) { firstPointer in
                                let settings = [
                                    CTParagraphStyleSetting(spec: .baseWritingDirection, valueSize: MemoryLayout<CTWritingDirection>.size, value: directionPointer),
                                    CTParagraphStyleSetting(spec: .alignment, valueSize: MemoryLayout<CTTextAlignment>.size, value: alignmentPointer),
                                    CTParagraphStyleSetting(spec: .paragraphSpacing, valueSize: MemoryLayout<CGFloat>.size, value: spacingPointer),
                                    CTParagraphStyleSetting(spec: .lineSpacingAdjustment, valueSize: MemoryLayout<CGFloat>.size, value: linePointer),
                                    CTParagraphStyleSetting(spec: .headIndent, valueSize: MemoryLayout<CGFloat>.size, value: headPointer),
                                    CTParagraphStyleSetting(spec: .tailIndent, valueSize: MemoryLayout<CGFloat>.size, value: tailPointer),
                                    CTParagraphStyleSetting(spec: .firstLineHeadIndent, valueSize: MemoryLayout<CGFloat>.size, value: firstPointer)
                                ]
                                return CTParagraphStyleCreate(settings, settings.count)
                            }
                        }
                    }
                }
            }
        }
    }
}

private func bpOriginalParagraph(_ text: String, size: CGFloat) -> NSAttributedString {
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
    let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    let font = CTFontCreateWithName("Helvetica" as CFString, size, nil)
    let style = bpParagraphStyle(footnote: size == 9.5)
    let value = NSMutableAttributedString(string: text,
        attributes: [fontKey: font, paragraphKey: style, colorKey: CGColor(gray: 0, alpha: 1)])
    // Matches the production writer's separate original terminator attributes.
    value.append(NSAttributedString(string: "\n", attributes: [fontKey: font, paragraphKey: style]))
    return value
}

private func bpLineRecord(_ line: CTLine) -> [String: Any] {
    var ascent: CGFloat = 0, descent: CGFloat = 0, leading: CGFloat = 0
    let width = CTLineGetTypographicBounds(line, &ascent, &descent, &leading)
    let runs = (CTLineGetGlyphRuns(line) as! [CTRun]).map { run -> [String: Any] in
        let count = CTRunGetGlyphCount(run)
        var glyphs = [CGGlyph](repeating: 0, count: count)
        var positions = [CGPoint](repeating: .zero, count: count)
        var advances = [CGSize](repeating: .zero, count: count)
        var indices = [CFIndex](repeating: 0, count: count)
        CTRunGetGlyphs(run, CFRange(location: 0, length: 0), &glyphs)
        CTRunGetPositions(run, CFRange(location: 0, length: 0), &positions)
        CTRunGetAdvances(run, CFRange(location: 0, length: 0), &advances)
        CTRunGetStringIndices(run, CFRange(location: 0, length: 0), &indices)
        let attributes = CTRunGetAttributes(run) as NSDictionary
        let font = attributes[kCTFontAttributeName] as! CTFont
        let matrix = CTRunGetTextMatrix(run)
        return [
            "range": bpRange(CTRunGetStringRange(run)), "status": CTRunGetStatus(run).rawValue,
            "font": CTFontCopyPostScriptName(font) as String, "fontSize": Double(CTFontGetSize(font)),
            "glyphs": glyphs.map(Int.init), "indices": indices,
            "positions": positions.map { [Double($0.x), Double($0.y)] },
            "advances": advances.map { [Double($0.width), Double($0.height)] },
            "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)]
        ]
    }
    return ["range": bpRange(CTLineGetStringRange(line)), "glyphCount": CTLineGetGlyphCount(line),
            "width": width, "ascent": Double(ascent), "descent": Double(descent), "leading": Double(leading),
            "trailingWhitespaceWidth": CTLineGetTrailingWhitespaceWidth(line),
            "glyphBounds": bpRect(CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])),
            "runs": runs]
}

private func bpOriginalOffsetRecord(_ line: CTLine, offset: Int) throws -> [String: Any] {
    var record = bpLineRecord(line)
    var lineRange = record["range"] as! [Int]
    lineRange[0] += offset
    record["range"] = lineRange
    var runs = record["runs"] as! [[String: Any]]
    for index in runs.indices {
        var runRange = runs[index]["range"] as! [Int]
        runRange[0] += offset
        runs[index]["range"] = runRange
        let indices = runs[index]["indices"] as! [Int]
        guard indices.allSatisfy({ $0 >= 0 }) else {
            throw BoundedParagraphFixtureError.invalidNativeIndex
        }
        runs[index]["indices"] = indices.map { $0 + offset }
    }
    record["runs"] = runs
    return record
}


private func bpSHA(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
}
private func bpJSON(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
private func bpLines(_ page: PinkhaPDFExport.NativeParagraphPageTrace) throws
    -> [(record: [String: Any], origin: CGPoint)] {
    var result: [(record: [String: Any], origin: CGPoint)] = []
    for drawing in page.frames {
        let lines = CTFrameGetLines(drawing.frame) as! [CTLine]
        XCTAssertGreaterThan(drawing.lineCount, 0)
        XCTAssertLessThanOrEqual(drawing.lineCount, lines.count)
        var origins = [CGPoint](repeating: .zero, count: drawing.lineCount)
        CTFrameGetLineOrigins(drawing.frame, CFRange(location: 0, length: drawing.lineCount), &origins)
        let path = CTFrameGetPath(drawing.frame).boundingBox
        for index in 0..<drawing.lineCount {
            result.append((try bpOriginalOffsetRecord(lines[index], offset: drawing.sourceOffset),
                CGPoint(x: path.minX + origins[index].x, y: path.minY + origins[index].y)))
        }
    }
    return result
}

#endif
