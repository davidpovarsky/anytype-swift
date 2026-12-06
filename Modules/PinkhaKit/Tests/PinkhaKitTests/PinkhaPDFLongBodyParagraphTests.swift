import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics) && canImport(ImageIO)
import PDFKit
import CoreGraphics
import CoreText
import ImageIO
import CryptoKit

/// Original full-document routes. These two method bodies are frozen on the
/// qualified writer before adding the genuine body paragraph profile.
final class PinkhaPDFLongBodyParagraphTests: XCTestCase {
    private let pointed = "בְּרָכָה"
    private let unit = "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. "
    private let reference = "מראהמקוםמקורי קריאהמקורית אחרי התמונה."
    private let referenced = "מראהמקוםמקורי1 קריאהמקורית אחרי התמונה."
    private let tail = "סיוםמסמךמקורי"
    private let note = "נוסחהערהמקורית."
    private let tableTail = "סיוםתאגופימקורי"
    private let imageName = "original-long-body.png"
    private let external = URL(string: "https://example.org/pinkha/original?view=body&source=long#reference")!

    private func sourceText(repetitions: Int) -> String {
        "תחילתהערהמקוננת " + String(repeating: unit, count: repetitions) + "סיוםהערהמקוננת"
    }

    private func image() throws -> PinkhaAuthoringImage {
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: 32, height: 16,
            bitsPerComponent: 8, bytesPerRow: 32 * 4, space: colorSpace,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 0, blue: 0, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 32, height: 16))
        let original = try XCTUnwrap(context.makeImage())
        let output = NSMutableData()
        let destination = try XCTUnwrap(CGImageDestinationCreateWithData(
            output as CFMutableData, "public.png" as CFString, 1, nil))
        CGImageDestinationAddImage(destination, original, nil)
        XCTAssertTrue(CGImageDestinationFinalize(destination))
        return try PinkhaAuthoringImage(nativeObjectID: "original-long-body-file",
            fileName: imageName, data: output as Data)
    }

    private func snapshot(repetitions: Int, table: Bool) throws -> PinkhaDocumentExportSnapshot {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000003")!)
        let marked = try PinkhaSemanticText(text: reference).capturing(anchor,
            range: (reference as NSString).range(of: "מראהמקוםמקורי")).after
        var blocks: [PinkhaAuthoringBlock] = []
        if table {
            let grid = PinkhaAuthoringTable(columnIDs: ["long-body-column", "blank-body-column"], rows: [
                .init(id: "long-body-header", isHeader: true, cellBlockIDs: ["long-body-cell", "blank-body-cell"]),
                .init(id: "long-body-tail-row", isHeader: false, cellBlockIDs: ["body-tail-cell", nil])
            ])
            blocks.append(try .init(id: "original-long-body-table", text: .init(text: ""),
                children: grid.materializedCellBlockIDs, direction: .rightToLeft, table: grid))
            blocks.append(try .init(id: "long-body-cell", text: .init(text: sourceText(repetitions: repetitions)),
                direction: .rightToLeft))
            blocks.append(try .init(id: "blank-body-cell", text: .init(text: ""), direction: .rightToLeft))
            blocks.append(try .init(id: "body-tail-cell", text: .init(text: tableTail), direction: .rightToLeft))
        } else {
            blocks.append(try .init(id: "original-long-body", text: .init(text: sourceText(repetitions: repetitions)),
                direction: .rightToLeft))
        }
        blocks.append(try .init(id: "original-body-image", text: .init(text: ""), direction: .rightToLeft,
            image: image()))
        blocks.append(.init(id: "original-body-reference", text: marked,
            inlineStyles: [.init(range: (reference as NSString).range(of: "קריאהמקורית"),
                                 styles: [.bold, .underline], link: external)], direction: .rightToLeft))
        blocks.append(try .init(id: "original-body-tail", text: .init(text: tail), direction: .rightToLeft))
        blocks.append(try .init(id: "original-body-note", text: .init(text: note),
            direction: .rightToLeft, footnoteAnchor: anchor))
        return .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he", blocks: blocks)
    }

    func testOriginalLongBodyParagraphExportsWithFollowingImageAndTrueFootnote() throws {
        let long = try snapshot(repetitions: 200, table: false)
        let original = long.blocks.map { Data($0.text.text.utf8) }
        XCTAssertEqual(sourceText(repetitions: 200).utf16.count, 12430)
        XCTAssertEqual(lbSHA(Data(sourceText(repetitions: 200).utf8)),
                       "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            let control = try PinkhaPDFExport.data(for: snapshot(repetitions: 1, table: false), legacyTags: legacy)
            try verify(control, repetitions: 1, table: false, artifact: "body-short-" + mode)
            do {
                let data = try PinkhaPDFExport.data(for: long, legacyTags: legacy)
                try verify(data, repetitions: 200, table: false, artifact: "body-long-" + mode)
            } catch {
                try saveDiagnostic(["route": "body", "legacy": legacy, "error": String(describing: error)],
                                   name: "body-long-error-" + mode)
                XCTFail("The complete original long body must export, legacy=\(legacy): \(error)")
            }
        }
        XCTAssertEqual(long.blocks.map { Data($0.text.text.utf8) }, original)
    }

    func testOriginalLongBodyTableCellExportsWithCanonicalRowsAndFollowingContent() throws {
        let long = try snapshot(repetitions: 200, table: true)
        let ids = long.blocks.map { Data($0.id.utf8) }
        let original = long.blocks.map { Data($0.text.text.utf8) }
        XCTAssertEqual(sourceText(repetitions: 200).utf16.count, 12430)
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            let control = try PinkhaPDFExport.data(for: snapshot(repetitions: 1, table: true), legacyTags: legacy)
            try verify(control, repetitions: 1, table: true, artifact: "body-table-short-" + mode)
            do {
                let data = try PinkhaPDFExport.data(for: long, legacyTags: legacy)
                try verify(data, repetitions: 200, table: true, artifact: "body-table-long-" + mode)
            } catch {
                try saveDiagnostic(["route": "body-table", "legacy": legacy, "error": String(describing: error)],
                                   name: "body-table-long-error-" + mode)
                XCTFail("The complete original long body table cell must export, legacy=\(legacy): \(error)")
            }
        }
        XCTAssertEqual(long.blocks.map { Data($0.id.utf8) }, ids)
        XCTAssertEqual(long.blocks.map { Data($0.text.text.utf8) }, original)
    }


    /// One explicitly admitted immutable reference capture. This is never a
    /// production option and is not selected by the two product baseline gates.
    func testCaptureImmutableOriginalWholeBodyCoreTextOracle() throws {
        guard ProcessInfo.processInfo.environment["PINKHA_CAPTURE_LONG_BODY_ORACLE"] == "20261206" else {
            throw XCTSkip("Finite original-reference capture is selected explicitly once by its recorded controller")
        }
        let root = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"])
        let target = URL(fileURLWithPath: root).appendingPathComponent("whole-body-original-oracle.json")
        XCTAssertFalse(FileManager.default.fileExists(atPath: target.path))
        guard !FileManager.default.fileExists(atPath: target.path) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let original = lbOriginalParagraph(sourceText(repetitions: 200), size: 12)
        XCTAssertEqual(original.length, 12431)
        XCTAssertEqual(lbSHA(Data(sourceText(repetitions: 200).utf8)),
                       "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        let defaultSetter = CTTypesetterCreateWithAttributedStringAndOptions(original, nil)
        XCTAssertNil(defaultSetter, "Record the actual default-effort refusal that motivates this strictly bounded route")
        try Task.checkCancellation()
        // The root explicitly authorized this single TEST-ONLY reference.
        // No production caller or bounded context receives this option.
        let options = [kCTTypesetterOptionAllowUnboundedLayout: true] as CFDictionary
        let wholeSetter = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(original, options))
        let frameSetter = CTFramesetterCreateWithTypesetter(wholeSetter)
        var widths: [[String: Any]] = []
        let geometries: [(String, CGFloat, CGFloat)] = [
            ("body", 487.28, 721.89),
            ("two-column-cell", 231.64, 709)
        ]
        for (name, width, height) in geometries {
            try Task.checkCancellation()
            var pages: [[String: Any]] = []
            var offset = 0
            while offset < original.length {
                try Task.checkCancellation()
                guard pages.count < 32 else { throw PinkhaDocumentExportError.exportFailed }
                let path = CGPath(rect: CGRect(x: 0, y: 0, width: width, height: height), transform: nil)
                let frame = CTFramesetterCreateFrame(frameSetter, CFRange(location: offset, length: 0), path, nil)
                let visible = CTFrameGetVisibleStringRange(frame)
                XCTAssertEqual(visible.location, offset)
                guard visible.location == offset, visible.length > 0,
                      visible.length <= original.length - offset else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                let lines = CTFrameGetLines(frame) as! [CTLine]
                guard !lines.isEmpty else { throw PinkhaDocumentExportError.exportFailed }
                var origins = [CGPoint](repeating: .zero, count: lines.count)
                CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
                var cursor = offset
                var records: [[String: Any]] = []
                for (index, line) in lines.enumerated() {
                    let range = CTLineGetStringRange(line)
                    XCTAssertEqual(range.location, cursor)
                    guard range.location == cursor, range.length > 0,
                          range.location + range.length <= visible.location + visible.length,
                          origins[index].x.isFinite, origins[index].y.isFinite else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    var value = lbLineRecord(line)
                    value["origin"] = [Double(origins[index].x), Double(origins[index].y)]
                    records.append(value)
                    cursor += range.length
                }
                XCTAssertEqual(cursor, visible.location + visible.length)
                pages.append(["range": lbRange(visible), "lines": records])
                offset += visible.length
            }
            XCTAssertEqual(offset, original.length)
            let suggested = CTFramesetterSuggestFrameSizeWithConstraints(frameSetter,
                CFRange(location: 0, length: 0), nil,
                CGSize(width: width, height: .greatestFiniteMagnitude), nil)
            guard suggested.width.isFinite, suggested.height.isFinite, suggested.height > 0 else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let record: [String: Any] = ["name": name, "width": Double(width), "height": Double(height),
                "sourceUTF16": original.length, "pages": pages,
                "suggestedSize": [Double(suggested.width), Double(suggested.height)],
                "originalPlanningHeight": Double(ceil(suggested.height + 8))]
            widths.append(record)
            print("PDF_LONG_BODY_ORACLE width=\(width) height=\(height) pages=\(pages.count) sourceUTF16=\(original.length) originalHeight=\(ceil(suggested.height + 8))")
        }
        let observation: [String: Any] = [
            "schema": "pinkha-original-whole-body-oracle-v1",
            "sourceUTF8": lbHex(Data(original.string.utf8)),
            "defaultTypesetterReturnedNil": defaultSetter == nil,
            "testOnlyExplicitComputeOptIn": true,
            "productionUnboundedLayoutOption": false,
            "font": "Helvetica", "fontSize": 12, "paragraphSpacing": 8, "lineSpacing": 3,
            "widths": widths
        ]
        let bytes = try lbJSON(observation)
        try save(bytes, name: "whole-body-original-oracle.json")
        print("PDF_LONG_BODY_ORACLE_SHA256 \(lbSHA(bytes))")
    }


    func testBoundedOriginalBodyProfilesMatchImmutableWholeOracleAndFollowingParagraph() throws {
        let original = lbOriginalParagraph(sourceText(repetitions: 200), size: 12)
        let oracle = try originalBodyOracle()
        XCTAssertEqual(oracle["sourceUTF8"] as? String, lbHex(Data(original.string.utf8)))
        XCTAssertEqual(oracle["defaultTypesetterReturnedNil"] as? Bool, true)
        XCTAssertEqual(oracle["productionUnboundedLayoutOption"] as? Bool, false)
        let widths = try XCTUnwrap(oracle["widths"] as? [[String: Any]])
        XCTAssertEqual(widths.count, 2)
        var observed: [[String: Any]] = []
        for (index, geometry) in widths.enumerated() {
            let width = CGFloat(try XCTUnwrap(geometry["width"] as? Double))
            let height = CGFloat(try XCTUnwrap(geometry["height"] as? Double))
            XCTAssertEqual(width, index == 0 ? 487.28 : 231.64)
            XCTAssertEqual(height, index == 0 ? 721.89 : 709)
            let expectedPages = try XCTUnwrap(geometry["pages"] as? [[String: Any]])
            let expectedHeight = try XCTUnwrap(geometry["originalPlanningHeight"] as? Double)
            let actual = try PinkhaPDFExport.nativeParagraphPages(original, width: width,
                height: height, paragraphSpacing: 8)
            XCTAssertEqual(actual.boundedParagraphs, 1)
            XCTAssertEqual(Double(actual.measuredHeight), expectedHeight)
            XCTAssertEqual(actual.pages.count, expectedPages.count)
            var cursor = 0, records: [[String: Any]] = []
            for (pageIndex, page) in actual.pages.enumerated() {
                guard pageIndex < expectedPages.count else { throw PinkhaDocumentExportError.exportFailed }
                let expectedPage = expectedPages[pageIndex]
                let expectedRange = try XCTUnwrap(expectedPage["range"] as? [Int])
                XCTAssertEqual(lbRange(page.range), expectedRange)
                XCTAssertEqual(page.range.location, cursor)
                cursor += page.range.length
                let expectedLines = try XCTUnwrap(expectedPage["lines"] as? [[String: Any]])
                let lines = try actualLines(page, original: original)
                try compare(lines, with: expectedLines, label: "whole-original-width\(width)-page\(pageIndex)")
                records.append(["range": lbRange(page.range), "usedHeight": Double(page.usedHeight), "lines": lines])
            }
            XCTAssertEqual(cursor, original.length)

            // This independently constructed complete final-page control keeps
            // the original paragraph tail's real rounding phase. A one-line
            // surrogate cannot supply paragraph-end spacing.
            let lastExpected = try XCTUnwrap(expectedPages.last)
            let lastRange = try XCTUnwrap(lastExpected["range"] as? [Int])
            guard lastRange.count == 2, lastRange[0] >= 0, lastRange[1] > 0,
                  lastRange[0] + lastRange[1] == original.length else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let following = lbOriginalParagraph("פסקהמקוריתאחרי", size: 12)
            let completeTail = NSMutableAttributedString(attributedString:
                original.attributedSubstring(from: NSRange(location: lastRange[0], length: lastRange[1])))
            completeTail.append(following)
            let completeControl = try PinkhaPDFExport.nativeParagraphPages(completeTail,
                width: width, height: height, paragraphSpacing: 8)
            XCTAssertEqual(completeControl.boundedParagraphs, 0)
            let combined = NSMutableAttributedString(attributedString: original)
            combined.append(following)
            let actualCombined = try PinkhaPDFExport.nativeParagraphPages(combined,
                width: width, height: height, paragraphSpacing: 8)
            XCTAssertEqual(actualCombined.boundedParagraphs, 1)
            let standaloneFollowing = try PinkhaPDFExport.nativeParagraphPages(following,
                width: width, height: height, paragraphSpacing: 8)
            XCTAssertEqual(standaloneFollowing.boundedParagraphs, 0)
            XCTAssertEqual(Double(actualCombined.measuredHeight),
                           expectedHeight + Double(standaloneFollowing.measuredHeight))
            let finalPages = Array(actualCombined.pages.dropFirst(actual.pages.count - 1))
            XCTAssertEqual(finalPages.count, completeControl.pages.count)
            var finalRecords: [[String: Any]] = []
            for (pageIndex, actualPage) in finalPages.enumerated() {
                guard pageIndex < completeControl.pages.count else { throw PinkhaDocumentExportError.exportFailed }
                let controlPage = completeControl.pages[pageIndex]
                XCTAssertEqual(actualPage.range.location - lastRange[0], controlPage.range.location)
                XCTAssertEqual(actualPage.range.length, controlPage.range.length)
                XCTAssertEqual(actualPage.usedHeight, controlPage.usedHeight)
                let actualLines = try self.actualLines(actualPage, original: combined)
                let controlLines = try self.actualLines(controlPage, original: completeTail,
                                                        sourceIndexAdjustment: lastRange[0], expectsBounded: false)
                try compare(actualLines, with: controlLines, label: "complete-final-tail-width\(width)-page\(pageIndex)")
                finalRecords.append(["actualRange": lbRange(actualPage.range),
                    "controlRange": lbRange(controlPage.range), "usedHeight": Double(actualPage.usedHeight),
                    "actualLines": actualLines, "originalCompleteControlLines": controlLines])
            }
            observed.append(["width": Double(width), "height": Double(height),
                "actualPages": records, "originalPlanningHeight": expectedHeight,
                "actualPlanningHeight": Double(actual.measuredHeight), "followingControl": finalRecords])
        }
        try saveDiagnostic(["originalOracleSHA256": Self.originalBodyOracleSHA256, "geometries": observed],
                           name: "bounded-original-body-oracle-comparison")
        print("PDF_LONG_BODY_BOUNDED_ORACLE widths=2 exactSource=12431 productionUnbounded=false")
    }

    func testUnprovedBodyProfilesAndSourceContextsRemainExcluded() throws {
        let base = sourceText(repetitions: 200)
        let textCases: [(String, String)] = [
            ("Latin", base + "A"), ("digits", base + "1"), ("bidi embedding", base + "\u{202B}"),
            ("directional isolate", base + "\u{2067}"), ("nonbreaking space", base + "\u{00A0}"),
            ("orphan niqqud", "\u{05B0}" + base), ("joiner", base + "\u{200D}"),
            ("unknown punctuation", base + "!"), ("unproved word cut", String(repeating: "א", count: 12430))
        ]
        var values = textCases.map { ($0.0, lbOriginalParagraph($0.1, size: 12)) }
        for name in ["footnote font in body metrics", "external link", "different foreground", "footnote metrics in body"] {
            let value = NSMutableAttributedString(attributedString: lbOriginalParagraph(base, size: 12))
            let full = NSRange(location: 0, length: value.length)
            if name == "footnote font in body metrics" {
                let originalFont = lbOriginalParagraph(base, size: 9.5).attribute(
                    NSAttributedString.Key(kCTFontAttributeName as String), at: 0, effectiveRange: nil)!
                value.addAttribute(NSAttributedString.Key(kCTFontAttributeName as String),
                                   value: originalFont, range: full)
            } else if name == "external link" {
                value.addAttribute(.link, value: external, range: NSRange(location: 10, length: 3))
            } else if name == "different foreground" {
                value.addAttribute(NSAttributedString.Key(kCTForegroundColorAttributeName as String),
                                   value: CGColor(srgbRed: 0.2, green: 0.3, blue: 0.4, alpha: 1), range: full)
            } else {
                value.addAttribute(NSAttributedString.Key(kCTParagraphStyleAttributeName as String),
                                   value: lbParagraphStyle(footnote: true), range: full)
            }
            values.append((name, value))
        }
        var originalWholeAccepted = 0, refused = 0
        for (name, value) in values {
            let complete = CTTypesetterCreateWithAttributedStringAndOptions(value, nil)
            if complete != nil {
                let actual = try PinkhaPDFExport.nativeParagraphPages(value, width: 487.28,
                    height: 721.89, paragraphSpacing: 8)
                XCTAssertEqual(actual.boundedParagraphs, 0, name)
                originalWholeAccepted += 1
            } else {
                XCTAssertThrowsError(try PinkhaPDFExport.nativeParagraphPages(value, width: 487.28,
                    height: 721.89, paragraphSpacing: 8), name) { error in
                    guard case PinkhaDocumentExportError.unsupportedBlock = error else {
                        return XCTFail("Unexpected original refusal for \(name): \(error)")
                    }
                }
                refused += 1
            }
        }
        XCTAssertEqual(originalWholeAccepted + refused, 13)
        print("PDF_LONG_BODY_NEGATIVE_CONTEXTS wholeAccepted=\(originalWholeAccepted) refused=\(refused) bounded=0")
    }

    // Replaced only with the separately sealed original capture before any
    // candidate test admission. Candidate output never supplies this value.
    private static let originalBodyOracleSHA256 = "9388c530d2efcf0d7d531561fec3bb3849815adafff16275ffd1afbfda27debf"

    private func originalBodyOracle() throws -> [String: Any] {
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { root.deleteLastPathComponent() }
        let file = root.appendingPathComponent(
            "docs/validation/20261206-next-pdf-long-body-paragraph/whole-body-original-oracle.json")
        let bytes = try Data(contentsOf: file)
        XCTAssertEqual(lbSHA(bytes), Self.originalBodyOracleSHA256)
        guard lbSHA(bytes) == Self.originalBodyOracleSHA256 else { throw PinkhaDocumentExportError.exportFailed }
        return try XCTUnwrap(JSONSerialization.jsonObject(with: bytes) as? [String: Any])
    }

    private func actualLines(_ page: PinkhaPDFExport.NativeParagraphPageTrace,
                             original: NSAttributedString, sourceIndexAdjustment: Int = 0,
                             expectsBounded: Bool = true) throws -> [[String: Any]] {
        var values: [[String: Any]] = []
        for drawing in page.frames {
            if expectsBounded { XCTAssertLessThanOrEqual(drawing.text.length, 4096) }
            guard drawing.sourceOffset >= 0,
                  drawing.text.length <= original.length - drawing.sourceOffset else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let expected = (original.string as NSString).substring(with:
                NSRange(location: drawing.sourceOffset, length: drawing.text.length))
            XCTAssertEqual(Data(drawing.text.string.utf8), Data(expected.utf8))
            let lines = CTFrameGetLines(drawing.frame) as! [CTLine]
            guard drawing.lineCount > 0, drawing.lineCount <= lines.count else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var origins = [CGPoint](repeating: .zero, count: drawing.lineCount)
            CTFrameGetLineOrigins(drawing.frame, CFRange(location: 0, length: drawing.lineCount), &origins)
            let box = CTFrameGetPath(drawing.frame).boundingBox
            for index in 0..<drawing.lineCount {
                var line = try lbOffsetLineRecord(lines[index], offset: drawing.sourceOffset + sourceIndexAdjustment)
                line["origin"] = [Double(box.minX + origins[index].x), Double(box.minY + origins[index].y)]
                values.append(line)
            }
        }
        return values
    }

    private func compare(_ actual: [[String: Any]], with expected: [[String: Any]], label: String) throws {
        XCTAssertEqual(actual.count, expected.count, label)
        for index in actual.indices {
            guard index < expected.count else { throw PinkhaDocumentExportError.exportFailed }
            var measured = actual[index], original = expected[index]
            let measuredOrigin = try XCTUnwrap(measured.removeValue(forKey: "origin") as? [Double])
            let originalOrigin = try XCTUnwrap(original.removeValue(forKey: "origin") as? [Double])
            guard measuredOrigin.count == 2, originalOrigin.count == 2 else {
                throw PinkhaDocumentExportError.exportFailed
            }
            // Every native glyph/run/index/font/metric remains byte-exact.
            // Native frame translation can sum floating coordinates; its
            // fixed one-millionth-point bound is chosen before this capture.
            XCTAssertEqual(lbSHA(try lbJSON(measured)), lbSHA(try lbJSON(original)), "\(label) line\(index)")
            for coordinate in 0..<2 {
                XCTAssertTrue(measuredOrigin[coordinate].isFinite && originalOrigin[coordinate].isFinite)
                XCTAssertEqual(measuredOrigin[coordinate], originalOrigin[coordinate], accuracy: 0.000001,
                               "\(label) line\(index) origin\(coordinate)")
            }
        }
    }

    private func verify(_ data: Data, repetitions: Int, table: Bool, artifact: String) throws {
        try save(data, name: artifact + ".pdf")
        try PinkhaPDFExport.validateGeneratedStructure(data)
        let pdf = try XCTUnwrap(PDFDocument(data: data))
        XCTAssertGreaterThan(pdf.pageCount, 0)
        XCTAssertLessThan(pdf.pageCount, 24)
        if repetitions == 200 { XCTAssertGreaterThan(pdf.pageCount, 1) }
        let tags = try taggedSnapshot(data)
        let roles = try XCTUnwrap(tags["roles"] as? [String])
        let actual = try XCTUnwrap(tags["actualText"] as? [String]).joined()
        let nodeTexts = try XCTUnwrap(tags["nodeActualText"] as? [Any])
        let parentIndices = try XCTUnwrap(tags["parentIndices"] as? [Int])
        let documentIndex = try XCTUnwrap(roles.indices.first { roles[$0] == "Document" })
        XCTAssertEqual(roles.filter { $0 == "Document" }.count, 1)
        let figureIndex = try XCTUnwrap(roles.indices.first { roles[$0] == "Figure" })
        XCTAssertEqual(parentIndices[figureIndex], documentIndex)
        XCTAssertEqual(parentIndices[documentIndex], -1)
        let beforeFigure = nodeTexts[..<figureIndex].compactMap { $0 as? String }.joined()
        let afterFigure = nodeTexts[(figureIndex + 1)...].compactMap { $0 as? String }.joined()
        let bodyBeforeImage = sourceText(repetitions: repetitions) + "\n" +
            (table ? "\n" + tableTail + "\n" : "")
        let bodyAfterImage = referenced + "\n" + tail + "\n1. " + note + "\n"
        XCTAssertEqual(Data(beforeFigure.utf8), Data(bodyBeforeImage.utf8),
                       "The original Figure follows the complete body/table")
        XCTAssertEqual(Data(afterFigure.utf8), Data(bodyAfterImage.utf8),
                       "The original Figure precedes the original reference and following content")
        let expected = sourceText(repetitions: repetitions) + "\n" +
            (table ? "\n" + tableTail + "\n" : "") +
            referenced + "\n" + tail + "\n1. " + note + "\n"
        XCTAssertEqual(Data(actual.utf8), Data(expected.utf8),
                       "Every original source byte, sole authorized note marker, blank cell and note prefix")
        XCTAssertEqual(roles.filter { $0 == "Figure" }.count, 1)
        XCTAssertEqual(try XCTUnwrap(tags["figureAlternatives"] as? [String]).map { Data($0.utf8) },
                       [Data(imageName.utf8)])
        if table {
            XCTAssertTrue(canonicalTable(tags, repetitions: repetitions))
            var changed = tags
            var texts = try XCTUnwrap(tags["nodeActualText"] as? [Any])
            let sourceIndex = try XCTUnwrap(texts.indices.first { index in
                guard let text = texts[index] as? String else { return false }
                return Data(text.utf8).starts(with: Data("תחילתהערהמקוננת".utf8))
            })
            texts[sourceIndex] = "מקורשונה"
            changed["nodeActualText"] = texts
            XCTAssertFalse(canonicalTable(changed, repetitions: repetitions),
                           "Per-cell exact source is required, not only role totals")
        } else {
            XCTAssertFalse(roles.contains("Table"))
        }

        let words = pdf.findString(pointed, withOptions: [])
        XCTAssertEqual(words.count, repetitions)
        var wordObservations: [[String: Any]] = []
        for word in words {
            let page = try XCTUnwrap(word.pages.first)
            let box = word.bounds(for: page)
            XCTAssertTrue(box.minX.isFinite && box.minY.isFinite &&
                          box.maxX.isFinite && box.maxY.isFinite && !box.isEmpty)
            XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(box))
            XCTAssertGreaterThanOrEqual(box.minX, 54 - 0.75)
            XCTAssertLessThanOrEqual(box.maxX, 54 + (table ? 487.28 / 2 : 487.28) + 0.75)
            wordObservations.append(["page": pdf.index(for: page), "bounds": lbRect(box),
                "selectedUTF8": word.string.map { lbHex(Data($0.utf8)) } as Any? ?? NSNull(),
                "exactSourceUTF8": word.string.map { Data($0.utf8) == Data(pointed.utf8) } as Any? ?? NSNull()])
        }
        // This route's source/geometry acceptance does not relabel the separate,
        // immutable strict PDFKit copy method, which still has804 actual failures.
        for token in ["תחילתהערהמקוננת", "סיוםהערהמקוננת", "מראהמקוםמקורי", tail, "נוסחהערהמקורית"] {
            XCTAssertEqual(pdf.findString(token, withOptions: []).count, 1, token)
        }

        var links: [(PDFPage, PDFAnnotation, PDFDestination)] = []
        var externalURLs: [String] = []
        var annotations: [[String: Any]] = []
        var pages: [[String: Any]] = []
        var redTotal = 0, redPages = 0
        var imageLocations: [(page: Int, box: CGRect)] = []
        let rowsIncreaseWithUserY = try nativeRasterRowDirection()
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let native = try XCTUnwrap(CGPDFDocument(provider))
        for index in 0..<pdf.pageCount {
            let page = try XCTUnwrap(pdf.page(at: index))
            let rendered = try raster(try XCTUnwrap(native.page(at: index + 1)),
                                      rowsIncreaseWithUserY: rowsIncreaseWithUserY)
            redTotal += rendered.red
            if rendered.red > 0 {
                redPages += 1
                imageLocations.append((index, try XCTUnwrap(rendered.redBox)))
            }
            pages.append(["index": index, "pixelsSHA256": rendered.sha,
                          "redPixels": rendered.red, "imagePixelBounds": rendered.redBox.map { lbRect($0) } as Any? ?? NSNull(),
                          "textUTF8": page.string.map { lbHex(Data($0.utf8)) } as Any? ?? NSNull(),
                          "bounds": lbRect(page.bounds(for: .mediaBox))])
            for annotation in page.annotations {
                XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(annotation.bounds))
                var record: [String: Any] = ["page": index, "bounds": lbRect(annotation.bounds)]
                if let destination = annotation.destination {
                    links.append((page, annotation, destination))
                    record["destinationPage"] = destination.page.map { pdf.index(for: $0) } ?? -1
                    record["destinationPoint"] = [Double(destination.point.x), Double(destination.point.y)]
                    XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                }
                if let url = annotation.url {
                    externalURLs.append(url.absoluteString); record["urlUTF8"] = lbHex(Data(url.absoluteString.utf8))
                }
                annotations.append(record)
            }
        }
        XCTAssertEqual(redPages, 1, "The original actual image is drawn exactly on one page")
        XCTAssertGreaterThanOrEqual(redTotal, 30 * 14, "Opaque32x16 source interior, allowing only edge antialiasing")
        XCTAssertLessThanOrEqual(redTotal, 34 * 18)

        let imageLocation = try XCTUnwrap(imageLocations.first)
        XCTAssertEqual(imageLocations.count, 1)
        XCTAssertGreaterThanOrEqual(imageLocation.box.width, 30)
        XCTAssertLessThanOrEqual(imageLocation.box.width, 34)
        XCTAssertGreaterThanOrEqual(imageLocation.box.height, 14)
        XCTAssertLessThanOrEqual(imageLocation.box.height, 18)
        let imagePage = try XCTUnwrap(pdf.page(at: imageLocation.page))
        XCTAssertTrue(imagePage.bounds(for: .mediaBox).contains(imageLocation.box))
        let precedingMatches = pdf.findString(table ? tableTail : "סיוםהערהמקוננת", withOptions: [])
        XCTAssertEqual(precedingMatches.count, 1)
        let preceding = try XCTUnwrap(precedingMatches.first)
        let following = try XCTUnwrap(pdf.findString("מראהמקוםמקורי", withOptions: []).first)
        let precedingPage = try XCTUnwrap(preceding.pages.first)
        let followingPage = try XCTUnwrap(following.pages.first)
        let precedingPageIndex = pdf.index(for: precedingPage)
        let followingPageIndex = pdf.index(for: followingPage)
        XCTAssertEqual(preceding.pages.count, 1); XCTAssertEqual(following.pages.count, 1)
        XCTAssertGreaterThanOrEqual(precedingPageIndex, 0); XCTAssertGreaterThanOrEqual(followingPageIndex, 0)
        XCTAssertLessThanOrEqual(precedingPageIndex, imageLocation.page)
        XCTAssertLessThanOrEqual(imageLocation.page, followingPageIndex)
        // A solid pixel's enclosing box differs from the actual edge by at
        // most one pixel; the original document is rendered at one pixel/pt.
        // The separate native raster control determines the row orientation.
        if precedingPageIndex == imageLocation.page {
            XCTAssertLessThanOrEqual(imageLocation.box.maxY,
                                     preceding.bounds(for: precedingPage).minY + 1)
        }
        if followingPageIndex == imageLocation.page {
            XCTAssertLessThanOrEqual(following.bounds(for: followingPage).maxY,
                                     imageLocation.box.minY + 1)
        }
        let imagePlacement: [String: Any] = [
            "page": imageLocation.page, "pixelBounds": lbRect(imageLocation.box),
            "previousMarkerPage": precedingPageIndex, "previousMarkerBounds": lbRect(preceding.bounds(for: precedingPage)),
            "followingReferencePage": followingPageIndex, "followingReferenceBounds": lbRect(following.bounds(for: followingPage)),
            "nativeRasterRowsIncreaseWithUserY": rowsIncreaseWithUserY
        ]

        XCTAssertEqual(externalURLs.map { Data($0.utf8) }, [Data(external.absoluteString.utf8)])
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
        let signature: [String: Any] = ["tags": tags, "pages": pages, "annotations": annotations,
            "imagePlacement": imagePlacement,
            "pointedWords": wordObservations, "expectedSourceUTF8": lbHex(Data(expected.utf8)),
            "copyGate": "Separate original strict804 failure remains open; this route does not normalize"]
        let signatureData = try lbJSON(signature)
        try save(signatureData, name: artifact + "-fidelity.json")
        print("PDF_LONG_BODY route=\(table ? "table" : "body") repetitions=\(repetitions) pages=\(pdf.pageCount) words=\(words.count) imageRedPixels=\(redTotal) reciprocalLinks=\(links.count) signature=\(lbSHA(signatureData))")
    }

    private func canonicalTable(_ tags: [String: Any], repetitions: Int) -> Bool {
        guard let roles = tags["roles"] as? [String],
              let parents = tags["parentIndices"] as? [Int],
              let actual = tags["nodeActualText"] as? [Any],
              roles.count == parents.count, roles.count == actual.count,
              roles.indices.allSatisfy({ parents[$0] >= -1 && parents[$0] < $0 }) else { return false }
        func children(_ parent: Int) -> [Int] { roles.indices.filter { parents[$0] == parent } }
        let documents = roles.indices.filter { roles[$0] == "Document" }
        let tables = roles.indices.filter { roles[$0] == "Table" }
        guard documents.count == 1, parents[documents[0]] == -1,
              actual[documents[0]] is NSNull, tables.count == 1,
              parents[tables[0]] == documents[0], actual[tables[0]] is NSNull else { return false }
        let rows = children(tables[0])
        guard rows.count == 2, rows.allSatisfy({ roles[$0] == "TR" }),
              roles.filter({ $0 == "TR" }).count == 2 else { return false }
        let expected = [[sourceText(repetitions: repetitions) + "\n", "\n"], [tableTail + "\n", ""]]
        for (index, row) in rows.enumerated() {
            let cells = children(row)
            guard cells.count == 2, actual[row] is NSNull else { return false }
            for (column, cell) in cells.enumerated() {
                guard roles[cell] == (index == 0 ? "TH" : "TD"), actual[cell] is NSNull else { return false }
                let spans = children(cell)
                guard spans.allSatisfy({ roles[$0] == "Span" && children($0).isEmpty && actual[$0] is String }) else { return false }
                guard Data(spans.compactMap { actual[$0] as? String }.joined().utf8) ==
                    Data(expected[index][column].utf8) else { return false }
                if index == 0, column == 1, spans.count != 1 { return false }
                if expected[index][column].isEmpty, !spans.isEmpty { return false }
            }
        }
        return roles.filter { $0 == "TH" }.count == 2 && roles.filter { $0 == "TD" }.count == 2
    }

    private func taggedSnapshot(_ data: Data) throws -> [String: Any] {
        let provider = try XCTUnwrap(CGDataProvider(data: data as CFData))
        let document = try XCTUnwrap(CGPDFDocument(provider))
        var rootValue: CGPDFDictionaryRef?
        XCTAssertTrue(CGPDFDictionaryGetDictionary(try XCTUnwrap(document.catalog), "StructTreeRoot", &rootValue))
        let root = try XCTUnwrap(rootValue)
        var nodes: [CGPDFDictionaryRef] = []
        var roles: [String] = [], parents: [Int] = [], text: [String] = [], alternatives: [String] = []
        var nodeActual: [Any] = []
        func children(_ object: CGPDFObjectRef?, depth: Int = 0) throws -> [CGPDFDictionaryRef] {
            guard let object else { return [] }
            guard depth < 16 else { throw PinkhaDocumentExportError.exportFailed }
            switch CGPDFObjectGetType(object) {
            case .dictionary:
                var value: CGPDFDictionaryRef?
                guard CGPDFObjectGetValue(object, .dictionary, &value), let value else { throw PinkhaDocumentExportError.exportFailed }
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
            guard depth < 16, nodes.count < 4096, !nodes.contains(where: { $0 == value }) else { throw PinkhaDocumentExportError.exportFailed }
            var role: UnsafePointer<CChar>?, p: CGPDFDictionaryRef?, k: CGPDFObjectRef?, original: CGPDFStringRef?, alternative: CGPDFStringRef?
            guard CGPDFDictionaryGetName(value, "S", &role), let role else { throw PinkhaDocumentExportError.exportFailed }
            XCTAssertTrue(CGPDFDictionaryGetDictionary(value, "P", &p)); XCTAssertEqual(p, parent)
            parents.append(nodes.firstIndex(where: { $0 == parent }) ?? -1)
            nodes.append(value); roles.append(String(cString: role))
            if CGPDFDictionaryGetString(value, "ActualText", &original), let original {
                let exact = try XCTUnwrap(CGPDFStringCopyTextString(original) as String?)
                text.append(exact); nodeActual.append(exact)
            } else { nodeActual.append(NSNull()) }
            if String(cString: role) == "Figure" {
                XCTAssertTrue(CGPDFDictionaryGetString(value, "Alt", &alternative))
                alternatives.append(try XCTUnwrap(CGPDFStringCopyTextString(try XCTUnwrap(alternative)) as String?))
            }
            _ = CGPDFDictionaryGetObject(value, "K", &k)
            for child in try children(k) { try walk(child, parent: value, depth: depth + 1) }
        }
        var childrenValue: CGPDFObjectRef?
        _ = CGPDFDictionaryGetObject(root, "K", &childrenValue)
        for child in try children(childrenValue) { try walk(child, parent: root, depth: 0) }
        return ["roles": roles, "parentIndices": parents, "actualText": text,
                "nodeActualText": nodeActual, "figureAlternatives": alternatives]
    }

    private func raster(_ page: CGPDFPage, rowsIncreaseWithUserY: Bool)
        throws -> (sha: String, red: Int, redBox: CGRect?) {
        let box = page.getBoxRect(.mediaBox)
        let width = Int(ceil(box.width)), height = Int(ceil(box.height))
        guard width > 0, width < 2048, height > 0, height < 2048 else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let colorSpace = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height,
            bitsPerComponent: 8, bytesPerRow: width * 4, space: colorSpace,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
        context.drawPDFPage(page)
        let bytes = Data(bytes: try XCTUnwrap(context.data), count: width * height * 4)
        var red = 0
        var minX = width, minRow = height, maxX = -1, maxRow = -1
        for index in stride(from: 0, to: bytes.count, by: 4) {
            if bytes[index] >= 252, bytes[index + 1] <= 3, bytes[index + 2] <= 3, bytes[index + 3] == 255 {
                red += 1
                let x = (index / 4) % width, row = (index / 4) / width
                minX = min(minX, x); maxX = max(maxX, x)
                minRow = min(minRow, row); maxRow = max(maxRow, row)
            }
        }
        let redBox: CGRect?
        if red > 0 {
            let y = rowsIncreaseWithUserY ? minRow : height - maxRow - 1
            redBox = CGRect(x: CGFloat(minX), y: CGFloat(y),
                            width: CGFloat(maxX - minX + 1), height: CGFloat(maxRow - minRow + 1))
        } else { redBox = nil }
        return (lbSHA(bytes), red, redBox)
    }


    /// A fixed native CGContext control establishes memory-row coordinates.
    /// No output from the document under test chooses this mapping.
    private func nativeRasterRowDirection() throws -> Bool {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: 10, height: 10,
            bitsPerComponent: 8, bytesPerRow: 40, space: space,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 10, height: 10))
        context.setFillColor(CGColor(srgbRed: 1, green: 0, blue: 0, alpha: 1))
        context.fill(CGRect(x: 2, y: 1, width: 2, height: 2))
        let data = Data(bytes: try XCTUnwrap(context.data), count: 400)
        var pixels: [(x: Int, row: Int)] = []
        for index in stride(from: 0, to: data.count, by: 4) {
            if data[index] == 255, data[index + 1] == 0, data[index + 2] == 0, data[index + 3] == 255 {
                pixels.append(((index / 4) % 10, (index / 4) / 10))
            }
        }
        XCTAssertEqual(pixels.count, 4)
        XCTAssertEqual(Set(pixels.map(\.x)), Set([2, 3]))
        let rows = Set(pixels.map(\.row))
        guard pixels.count == 4, Set(pixels.map(\.x)) == Set([2, 3]),
              rows == Set([1, 2]) || rows == Set([7, 8]) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        return rows == Set([1, 2])
    }

    private func save(_ data: Data, name: String) throws {
        if let root = ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"] {
            let directory = URL(fileURLWithPath: root)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            try data.write(to: directory.appendingPathComponent(name))
        }
    }
    private func saveDiagnostic(_ value: Any, name: String) throws {
        try save(lbJSON(value), name: name + ".json")
    }
}
private func lbSHA(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
private func lbHex(_ data: Data) -> String { data.map { String(format: "%02x", $0) }.joined() }
private func lbRect(_ value: CGRect) -> [Double] {
    [Double(value.minX), Double(value.minY), Double(value.width), Double(value.height)]
}
private func lbJSON(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
private func lbGlyphRect(_ value: CGRect) -> [String: Any] {
    if value.isNull { return ["null": true] }
    if value.isInfinite { return ["infinite": true] }
    return ["x": Double(value.origin.x), "y": Double(value.origin.y),
            "width": Double(value.width), "height": Double(value.height)]
}

private func lbParagraphStyle(footnote: Bool) -> CTParagraphStyle {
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

private func lbOriginalParagraph(_ text: String, size: CGFloat) -> NSAttributedString {
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
    let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    let base = CTFontCreateWithName("Helvetica" as CFString, size, nil)
    let traits: CTFontSymbolicTraits = []
    let font = CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
    let style = lbParagraphStyle(footnote: size == 9.5)
    let value = NSMutableAttributedString(string: text,
        attributes: [fontKey: font, paragraphKey: style, colorKey: CGColor(gray: 0, alpha: 1)])
    // Matches the production writer's separate original terminator attributes.
    value.append(NSAttributedString(string: "\n", attributes: [fontKey: font, paragraphKey: style]))
    return value
}

private func lbLineRecord(_ line: CTLine) -> [String: Any] {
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
            "range": lbRange(CTRunGetStringRange(run)), "status": CTRunGetStatus(run).rawValue,
            "font": CTFontCopyPostScriptName(font) as String, "fontSize": Double(CTFontGetSize(font)),
            "glyphs": glyphs.map(Int.init), "indices": indices,
            "positions": positions.map { [Double($0.x), Double($0.y)] },
            "advances": advances.map { [Double($0.width), Double($0.height)] },
            "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)]
        ]
    }
    return ["range": lbRange(CTLineGetStringRange(line)), "glyphCount": CTLineGetGlyphCount(line),
            "width": width, "ascent": Double(ascent), "descent": Double(descent), "leading": Double(leading),
            "trailingWhitespaceWidth": CTLineGetTrailingWhitespaceWidth(line),
            "glyphBounds": lbGlyphRect(CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])),
            "runs": runs]
}


private func lbRange(_ value: CFRange) -> [Int] { [value.location, value.length] }

private func lbOffsetLineRecord(_ line: CTLine, offset: Int) throws -> [String: Any] {
    var record = lbLineRecord(line)
    var lineRange = try XCTUnwrap(record["range"] as? [Int])
    guard lineRange.count == 2, lineRange[0] >= 0 else { throw PinkhaDocumentExportError.exportFailed }
    lineRange[0] += offset; record["range"] = lineRange
    var runs = try XCTUnwrap(record["runs"] as? [[String: Any]])
    for index in runs.indices {
        var range = try XCTUnwrap(runs[index]["range"] as? [Int])
        let indices = try XCTUnwrap(runs[index]["indices"] as? [Int])
        guard range.count == 2, range[0] >= 0, indices.allSatisfy({ $0 >= 0 }) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        range[0] += offset; runs[index]["range"] = range
        runs[index]["indices"] = indices.map { $0 + offset }
    }
    record["runs"] = runs
    return record
}

#endif
