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
/// qualified writer before admitting only original body font/decorations.
final class PinkhaPDFLongStyledParagraphTests: XCTestCase {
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


    /// Sixteen original font/decoration combinations repeat over disjoint
    /// whole source sentences, including their ordinary trailing spaces.
    private func styledSpans(repetitions: Int, omitUnderline: Bool = false,
                             omitStrike: Bool = false) -> [PinkhaAuthoringSpan] {
        let prefix = "תחילתהערהמקוננת ".utf16.count
        let length = unit.utf16.count
        var prefixStyles: PinkhaAuthoringInlineStyle = [.bold, .italic, .underline, .strikethrough]
        if omitUnderline { prefixStyles.remove(.underline) }
        if omitStrike { prefixStyles.remove(.strikethrough) }
        let prefixSpan = PinkhaAuthoringSpan(range: NSRange(location: 0, length: prefix), styles: prefixStyles)
        let sentenceSpans: [PinkhaAuthoringSpan] = (0..<repetitions).compactMap { index in
            var styles: PinkhaAuthoringInlineStyle = []
            let bits = index % 16
            if bits & 1 != 0 { styles.insert(.bold) }
            if bits & 2 != 0 { styles.insert(.italic) }
            if bits & 4 != 0 && !omitUnderline { styles.insert(.underline) }
            if bits & 8 != 0 && !omitStrike { styles.insert(.strikethrough) }
            guard !styles.isEmpty else { return nil }
            return .init(range: NSRange(location: prefix + index * length, length: length), styles: styles)
        }
        return [prefixSpan] + sentenceSpans
    }

    private func styledParagraph(repetitions: Int, size: CGFloat = 12) -> NSAttributedString {
        lsOriginalStyledParagraph(sourceText(repetitions: repetitions),
                                  spans: styledSpans(repetitions: repetitions), size: size)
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

    private func snapshot(repetitions: Int, table: Bool, omitUnderline: Bool = false,
                          omitStrike: Bool = false) throws -> PinkhaDocumentExportSnapshot {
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
                inlineStyles: styledSpans(repetitions: repetitions, omitUnderline: omitUnderline, omitStrike: omitStrike),
                direction: .rightToLeft))
            blocks.append(try .init(id: "blank-body-cell", text: .init(text: ""), direction: .rightToLeft))
            blocks.append(try .init(id: "body-tail-cell", text: .init(text: tableTail), direction: .rightToLeft))
        } else {
            blocks.append(try .init(id: "original-long-body", text: .init(text: sourceText(repetitions: repetitions)),
                inlineStyles: styledSpans(repetitions: repetitions, omitUnderline: omitUnderline, omitStrike: omitStrike),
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

    func testOriginalLongStyledBodyExportsWithFollowingImageAndTrueFootnote() throws {
        let long = try snapshot(repetitions: 200, table: false)
        let original = long.blocks.map { Data($0.text.text.utf8) }
        XCTAssertEqual(sourceText(repetitions: 200).utf16.count, 12430)
        XCTAssertEqual(lsSHA(Data(sourceText(repetitions: 200).utf8)),
                       "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            let control = try PinkhaPDFExport.data(for: snapshot(repetitions: 16, table: false), legacyTags: legacy)
            try verify(control, repetitions: 16, table: false, artifact: "body-short-" + mode)
            try verifyShortDecorationPainting(control, table: false, legacy: legacy)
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

    func testOriginalLongStyledTableExportsWithCanonicalRowsAndFollowingContent() throws {
        let long = try snapshot(repetitions: 200, table: true)
        let ids = long.blocks.map { Data($0.id.utf8) }
        let original = long.blocks.map { Data($0.text.text.utf8) }
        XCTAssertEqual(sourceText(repetitions: 200).utf16.count, 12430)
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            let control = try PinkhaPDFExport.data(for: snapshot(repetitions: 16, table: true), legacyTags: legacy)
            try verify(control, repetitions: 16, table: true, artifact: "body-table-short-" + mode)
            try verifyShortDecorationPainting(control, table: true, legacy: legacy)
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
    func testCaptureImmutableOriginalWholeStyledCoreTextOracle() throws {
        guard ProcessInfo.processInfo.environment["PINKHA_CAPTURE_LONG_STYLED_ORACLE"] == "20261206" else {
            throw XCTSkip("Finite original-reference capture is selected explicitly once by its recorded controller")
        }
        let root = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"])
        let target = URL(fileURLWithPath: root).appendingPathComponent("whole-styled-original-oracle.json")
        XCTAssertFalse(FileManager.default.fileExists(atPath: target.path))
        guard !FileManager.default.fileExists(atPath: target.path) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let original = styledParagraph(repetitions: 200)
        XCTAssertEqual(original.length, 12431)
        XCTAssertEqual(lsSHA(Data(sourceText(repetitions: 200).utf8)),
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
                    var value = lsLineRecord(line)
                    value["origin"] = [Double(origins[index].x), Double(origins[index].y)]
                    records.append(value)
                    cursor += range.length
                }
                XCTAssertEqual(cursor, visible.location + visible.length)
                pages.append(["range": lsRange(visible), "lines": records])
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
            print("PDF_LONG_STYLED_ORACLE width=\(width) height=\(height) pages=\(pages.count) sourceUTF16=\(original.length) originalHeight=\(ceil(suggested.height + 8))")
        }
        XCTAssertEqual(Set(styledSpans(repetitions: 200).map { $0.styles.rawValue }).union([0]).count, 16)
        let observation: [String: Any] = [
            "schema": "pinkha-original-whole-styled-oracle-v1",
            "sourceUTF8": lsHex(Data(original.string.utf8)),
            "defaultTypesetterReturnedNil": defaultSetter == nil,
            "testOnlyExplicitComputeOptIn": true,
            "productionUnboundedLayoutOption": false,
            "fontFactory": lsOriginalFontFactoryRecords(),
            "inputStyleRuns": lsInputRuns(original),
            "fontSize": 12, "paragraphSpacing": 8, "lineSpacing": 3,
            "widths": widths
        ]
        let bytes = try lsJSON(observation)
        try save(bytes, name: "whole-styled-original-oracle.json")
        print("PDF_LONG_STYLED_ORACLE_SHA256 \(lsSHA(bytes))")
    }


    func testBoundedOriginalStyledProfilesMatchImmutableWholeOracleAndOriginalPainting() throws {
        let original = styledParagraph(repetitions: 200)
        let oracle = try originalStyledOracle()
        XCTAssertEqual(oracle["sourceUTF8"] as? String, lsHex(Data(original.string.utf8)))
        XCTAssertEqual(try lsJSON(lsInputRuns(original)), try lsJSON(XCTUnwrap(oracle["inputStyleRuns"])))
        XCTAssertEqual(try lsJSON(lsOriginalFontFactoryRecords()), try lsJSON(XCTUnwrap(oracle["fontFactory"])))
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
                XCTAssertEqual(lsRange(page.range), expectedRange)
                XCTAssertEqual(page.range.location, cursor)
                cursor += page.range.length
                let expectedLines = try XCTUnwrap(expectedPage["lines"] as? [[String: Any]])
                let lines = try actualLines(page, original: original)
                try compare(lines, with: expectedLines, label: "whole-original-width\(width)-page\(pageIndex)")
                records.append(["range": lsRange(page.range), "usedHeight": Double(page.usedHeight), "lines": lines])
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
            let following = lsOriginalParagraph("פסקהמקוריתאחרי", size: 12)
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
                finalRecords.append(["actualRange": lsRange(actualPage.range),
                    "controlRange": lsRange(controlPage.range), "usedHeight": Double(actualPage.usedHeight),
                    "actualLines": actualLines, "originalCompleteControlLines": controlLines])
            }
            observed.append(["width": Double(width), "height": Double(height),
                "actualPages": records, "originalPlanningHeight": expectedHeight,
                "actualPlanningHeight": Double(actual.measuredHeight), "followingControl": finalRecords])
        }
        try saveDiagnostic(["originalOracleSHA256": Self.originalStyledOracleSHA256, "geometries": observed],
                           name: "bounded-original-body-oracle-comparison")
        try verifyEveryOriginalPagePainting(oracle)
        print("PDF_LONG_STYLED_BOUNDED_ORACLE widths=2 exactSource=12431 productionUnbounded=false")
    }


    /// The original two13-case methods remain byte exact in their original files.
    /// All21 original constructed values and four later unsupported numeric values
    /// remain present. Four canonical integer controls and16 unsupported contexts
    /// stay unchanged; five formerly refused9.5 styles now execute independently
    /// witnessed positive comparisons. Historical R4's21 refusals remain retained.
    func testUnprovedFontAndDecorationContextsRemainExcluded() throws {
        let source = sourceText(repetitions: 200)
        let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
        var values: [(String, NSAttributedString, CGFloat)] = []
        func changed(_ name: String, _ attributes: [NSAttributedString.Key: Any]) {
            let value = NSMutableAttributedString(attributedString: styledParagraph(repetitions: 200))
            value.addAttributes(attributes, range: NSRange(location: 0, length: value.length - 1))
            values.append((name, value, 8))
        }
        changed("code font", [fontKey: lsOriginalFont(size: 12, styles: [.code])])
        changed("wrong body point size", [fontKey: lsOriginalFont(size: 13, styles: [.bold])])
        var matrix = CGAffineTransform(scaleX: 1.01, y: 1)
        changed("nonoriginal font matrix", [fontKey: CTFontCreateCopyWithAttributes(
            lsOriginalFont(size: 12, styles: []), 12, &matrix, nil)])
        changed("unknown kern attribute", [.kern: 0])
        changed("double underline", [.underlineStyle: NSUnderlineStyle.double.rawValue])
        changed("thick underline", [.underlineStyle: NSUnderlineStyle.thick.rawValue])
        changed("patterned underline", [.underlineStyle: NSUnderlineStyle.single.union(.patternDash).rawValue])
        changed("explicit zero underline", [.underlineStyle: 0])
        changed("boolean underline", [.underlineStyle: NSNumber(value: true)])
        changed("floating underline", [.underlineStyle: NSNumber(value: 1.0)])
        changed("string underline", [.underlineStyle: "1"])
        changed("double strike", [.strikethroughStyle: NSUnderlineStyle.double.rawValue])
        changed("boolean strike", [.strikethroughStyle: NSNumber(value: true)])
        changed("floating strike", [.strikethroughStyle: NSNumber(value: 1.0)])
        changed("unknown underline color", [.underlineColor: CGColor(gray: 0, alpha: 1)])
        changed("unknown strike color", [.strikethroughColor: CGColor(gray: 0, alpha: 1)])
        changed("fractional underline", [.underlineStyle: NSNumber(value: 1.25)])
        changed("fractional strike", [.strikethroughStyle: NSNumber(value: 1.25)])
        changed("negative underline", [.underlineStyle: NSNumber(value: -1)])
        changed("negative strike", [.strikethroughStyle: NSNumber(value: -1)])
        let footnoteStyles: [(String, PinkhaAuthoringInlineStyle)] = [
            ("bold", [.bold]), ("italic", [.italic]), ("bold italic", [.bold, .italic]),
            ("underline", [.underline]), ("strike", [.strikethrough])
        ]
        for (name, style) in footnoteStyles {
            let value = lsOriginalStyledParagraph(source,
                spans: [.init(range: NSRange(location: 0, length: source.utf16.count), styles: style)], size: 9.5)
            values.append(("footnote " + name, value, 5))
        }
        XCTAssertEqual(values.count, 25)
        // These are the same four source initializers retained in R2. Their
        // consumed native attributes are canonical integer1 on this toolchain.
        // Assert that fact, rather than attributing an initializer's lost type
        // to the value the production guard actually receives.
        let canonicalIntegers: [String: NSAttributedString.Key] = [
            "boolean underline": .underlineStyle, "floating underline": .underlineStyle,
            "boolean strike": .strikethroughStyle, "floating strike": .strikethroughStyle
        ]
        let unsupportedNumbers: [String: (NSAttributedString.Key, Double)] = [
            "fractional underline": (.underlineStyle, 1.25),
            "fractional strike": (.strikethroughStyle, 1.25),
            "negative underline": (.underlineStyle, -1),
            "negative strike": (.strikethroughStyle, -1)
        ]
        let numericWitnesses: [[String: Any]] = values.map { name, value, _ in
            let keys: [NSAttributedString.Key] = [.underlineStyle, .strikethroughStyle]
            var attributes: [[String: Any]] = []
            for key in keys {
                guard let raw = value.attribute(key, at: 0, effectiveRange: nil) as AnyObject? else { continue }
                let type = CFGetTypeID(raw)
                var record: [String: Any] = [
                    "attribute": key.rawValue, "typeID": Int(type),
                    "isCFBoolean": type == CFBooleanGetTypeID(),
                    "isCFNumber": type == CFNumberGetTypeID()
                ]
                if let number = raw as? NSNumber {
                    record["objCType"] = String(cString: number.objCType)
                    record["numberDescription"] = number.stringValue
                }
                if type == CFNumberGetTypeID() {
                    let number = raw as! CFNumber
                    var integer: Int64 = 0
                    record["cfNumberType"] = Int(CFNumberGetType(number).rawValue)
                    record["isFloatingStorage"] = CFNumberIsFloatType(number)
                    record["int64ReadLossless"] = CFNumberGetValue(number, .sInt64Type, &integer)
                    record["int64Value"] = integer
                }
                attributes.append(record)
            }
            return ["name": name, "atOriginalUTF16Offset": 0, "attributes": attributes]
        }
        try saveDiagnostic(numericWitnesses, name: "styled-negative-native-value-types")
        var acceptedWhole = 0, refused = 0, canonicalizedAccepted = 0, comparedFootnoteStyles = 0
        var observations: [[String: Any]] = []
        for (name, value, spacing) in values {
            let whole = CTTypesetterCreateWithAttributedStringAndOptions(value, nil)
            if let key = canonicalIntegers[name] {
                let originalInteger = NSMutableAttributedString(attributedString: styledParagraph(repetitions: 200))
                originalInteger.addAttribute(key, value: NSUnderlineStyle.single.rawValue,
                    range: NSRange(location: 0, length: originalInteger.length - 1))
                XCTAssertTrue(value.isEqual(to: originalInteger), name)
                var covered = 0, canonical = true
                var consumed: [[String: Any]] = []
                value.enumerateAttribute(key, in: NSRange(location: 0, length: value.length - 1),
                                         options: []) { raw, range, _ in
                    guard let raw = raw as AnyObject?, CFGetTypeID(raw) == CFNumberGetTypeID() else {
                        canonical = false
                        return
                    }
                    let number = raw as! CFNumber
                    var integer: Int64 = 0
                    let lossless = CFNumberGetValue(number, .sInt64Type, &integer)
                    let floating = CFNumberIsFloatType(number)
                    if !lossless || floating || integer != 1 { canonical = false }
                    covered += range.length
                    consumed.append(["range": [range.location, range.length], "typeID": Int(CFGetTypeID(raw)),
                        "isFloatingStorage": floating, "int64ReadLossless": lossless, "int64Value": integer])
                }
                XCTAssertTrue(canonical, name)
                XCTAssertEqual(covered, value.length - 1, name)
                guard canonical, covered == value.length - 1 else { throw PinkhaDocumentExportError.exportFailed }
                let actual = try PinkhaPDFExport.nativeParagraphPages(value, width: 487.28,
                    height: 721.89, paragraphSpacing: spacing)
                let integerControl = try PinkhaPDFExport.nativeParagraphPages(originalInteger, width: 487.28,
                    height: 721.89, paragraphSpacing: spacing)
                XCTAssertEqual(actual.boundedParagraphs, whole == nil ? 1 : 0, name)
                XCTAssertEqual(actual.boundedParagraphs, integerControl.boundedParagraphs, name)
                XCTAssertEqual(actual.measuredHeight, integerControl.measuredHeight, name)
                XCTAssertEqual(actual.pages.count, integerControl.pages.count, name)
                for (index, page) in actual.pages.enumerated() {
                    guard index < integerControl.pages.count else { throw PinkhaDocumentExportError.exportFailed }
                    let control = integerControl.pages[index]
                    XCTAssertEqual(page.range.location, control.range.location, name)
                    XCTAssertEqual(page.range.length, control.range.length, name)
                    try compare(actualLines(page, original: value, expectsBounded: whole == nil),
                        with: actualLines(control, original: originalInteger, expectsBounded: whole == nil),
                        label: "actual-canonical-integer1-\(name)-page\(index)")
                }
                canonicalizedAccepted += 1
                observations.append(["name": name, "outcome": "supported-consumed-canonical-integer1",
                    "originalWholeAccepted": whole != nil, "bounded": actual.boundedParagraphs,
                    "consumedRanges": consumed])
                continue
            }
            if footnoteStyles.contains(where: { "footnote " + $0.0 == name }) {
                let evidence = try PinkhaPDFLongStyledFootnoteTests.verifyApprovedOriginalFootnoteStyle(
                    name, original: value, spacing: spacing)
                comparedFootnoteStyles += 1
                observations.append(["name": name, "outcome": "new-original9.5-positive-comparison-executed",
                    "originalWholeAccepted": whole != nil, "reference": evidence,
                    "historicalR4": "Original five refusals remain preserved; this is the explicitly new feature disposition."])
                continue
            }
            if let (key, expected) = unsupportedNumbers[name] {
                let raw = try XCTUnwrap(value.attribute(key, at: 0, effectiveRange: nil) as AnyObject?)
                XCTAssertEqual(CFGetTypeID(raw), CFNumberGetTypeID(), name)
                guard CFGetTypeID(raw) == CFNumberGetTypeID() else { throw PinkhaDocumentExportError.exportFailed }
                let number = raw as! CFNumber
                let boxed = try XCTUnwrap(raw as? NSNumber)
                XCTAssertEqual(boxed.doubleValue, expected, name)
                XCTAssertEqual(CFNumberIsFloatType(number), expected == 1.25, name)
                guard boxed.doubleValue == expected,
                      CFNumberIsFloatType(number) == (expected == 1.25) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
            }
            if whole != nil {
                let actual = try PinkhaPDFExport.nativeParagraphPages(value, width: 487.28,
                    height: 721.89, paragraphSpacing: spacing)
                XCTAssertEqual(actual.boundedParagraphs, 0, name)
                acceptedWhole += 1
                observations.append(["name": name, "outcome": "original-whole-accepted",
                                     "originalWholeAccepted": true, "bounded": actual.boundedParagraphs])
            } else {
                do {
                    let unexpected = try PinkhaPDFExport.nativeParagraphPages(value, width: 487.28,
                        height: 721.89, paragraphSpacing: spacing)
                    XCTFail("Unsupported native context unexpectedly accepted: \(name)")
                    observations.append(["name": name, "outcome": "unexpected-acceptance",
                                         "originalWholeAccepted": false, "bounded": unexpected.boundedParagraphs])
                } catch {
                    guard case PinkhaDocumentExportError.unsupportedBlock = error else { throw error }
                    refused += 1
                    observations.append(["name": name, "outcome": "original-refusal",
                                         "originalWholeAccepted": false, "bounded": 0])
                }
            }
        }
        XCTAssertEqual(acceptedWhole + refused, 16)
        XCTAssertEqual(comparedFootnoteStyles, 5)
        XCTAssertEqual(canonicalizedAccepted, 4)
        try saveDiagnostic(observations, name: "styled-negative-contexts")
        print("PDF_LONG_STYLED_NATIVE_VALUES originalInputs=21 addedUnsupported=4 canonicalIntegerControls=\(canonicalizedAccepted) unsupported=16 comparedOriginalFootnoteStyles=\(comparedFootnoteStyles) wholeAccepted=\(acceptedWhole) refused=\(refused) old26=UNCHANGED")
    }

    private func verifyShortDecorationPainting(_ decoratedData: Data, table: Bool, legacy: Bool) throws {
        let decorated = try XCTUnwrap(CGPDFDocument(try XCTUnwrap(CGDataProvider(data: decoratedData as CFData))))
        let decoratedPDF = try XCTUnwrap(PDFDocument(data: decoratedData))
        let mode = legacy ? "legacy" : "modern"
        var observations: [[String: Any]] = []
        let pageRect = CGRect(x: 0, y: 0, width: 595.28, height: 841.89)
        for (name, omitUnderline, omitStrike) in [("without-underline", true, false), ("without-strike", false, true)] {
            let controlData = try PinkhaPDFExport.data(for: snapshot(repetitions: 16, table: table,
                omitUnderline: omitUnderline, omitStrike: omitStrike), legacyTags: legacy)
            let control = try XCTUnwrap(CGPDFDocument(try XCTUnwrap(CGDataProvider(data: controlData as CFData))))
            let controlPDF = try XCTUnwrap(PDFDocument(data: controlData))
            XCTAssertEqual(control.numberOfPages, decorated.numberOfPages)
            var changedPixels = 0, pageRecords: [[String: Any]] = []
            for index in 1...decorated.numberOfPages {
                let a = try paint(try XCTUnwrap(decorated.page(at: index)), region: pageRect)
                let b = try paint(try XCTUnwrap(control.page(at: index)), region: pageRect)
                XCTAssertEqual(a.width, b.width); XCTAssertEqual(a.height, b.height)
                XCTAssertEqual(decoratedPDF.page(at: index - 1)?.string.map { Data($0.utf8) },
                               controlPDF.page(at: index - 1)?.string.map { Data($0.utf8) })
                let delta = differingPixels(a.data, b.data)
                changedPixels += delta
                pageRecords.append(["page": index - 1, "changedPixels": delta,
                    "decoratedSHA256": lsSHA(a.data), "originalControlSHA256": lsSHA(b.data)])
            }
            XCTAssertGreaterThan(changedPixels, 0, "The genuine original writer must actually paint \(name)")
            let artifact = "styled-short-" + (table ? "table-" : "body-") + mode + "-" + name
            try save(controlData, name: artifact + ".pdf")
            observations.append(["control": name, "changedPixels": changedPixels, "pages": pageRecords])
        }
        try saveDiagnostic(observations, name: "styled-short-decoration-" + (table ? "table-" : "body-") + mode)
    }

    private func paint(_ page: CGPDFPage, region: CGRect) throws -> (data: Data, width: Int, height: Int) {
        let scale: CGFloat = 2
        let width = Int(ceil(region.width * scale)), height = Int(ceil(region.height * scale))
        guard region.minX.isFinite, region.minY.isFinite, width > 0, height > 0,
              width <= 2048, height <= 2048 else { throw PinkhaDocumentExportError.exportFailed }
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height,
            bitsPerComponent: 8, bytesPerRow: width * 4, space: space,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
        context.scaleBy(x: scale, y: scale)
        context.translateBy(x: -region.minX, y: -region.minY)
        context.drawPDFPage(page)
        return (Data(bytes: try XCTUnwrap(context.data), count: width * height * 4), width, height)
    }

    private func measuredInk(_ data: Data, width: Int, height: Int) throws -> (pixels: Int, bounds: [Int]?) {
        guard width > 0, height > 0, width <= 2048, height <= 2048,
              data.count == width * height * 4 else { throw PinkhaDocumentExportError.exportFailed }
        var count = 0, left = width, right = -1, firstRow = height, lastRow = -1
        for offset in stride(from: 0, to: data.count, by: 4) {
            if data[offset] != 255 || data[offset + 1] != 255 ||
               data[offset + 2] != 255 || data[offset + 3] != 255 {
                let x = (offset / 4) % width, row = (offset / 4) / width
                count += 1; left = min(left, x); right = max(right, x)
                firstRow = min(firstRow, row); lastRow = max(lastRow, row)
            }
        }
        return (count, count == 0 ? nil : [left, firstRow, right - left + 1, lastRow - firstRow + 1])
    }

    /// Exact opaque black is native ink; original header gray and border gray
    /// are separately measured with the same original colors and bitmap space.
    /// This classification does not remove any pixel from the RGBA comparison.
    private func measuredBlackInk(_ data: Data, width: Int, height: Int) throws -> (pixels: Int, bounds: [Int]?) {
        guard width > 0, height > 0, width <= 2048, height <= 2048,
              data.count == width * height * 4 else { throw PinkhaDocumentExportError.exportFailed }
        var count = 0, left = width, right = -1, firstRow = height, lastRow = -1
        for offset in stride(from: 0, to: data.count, by: 4) {
            if data[offset] == 0, data[offset + 1] == 0,
               data[offset + 2] == 0, data[offset + 3] == 255 {
                let x = (offset / 4) % width, row = (offset / 4) / width
                count += 1; left = min(left, x); right = max(right, x)
                firstRow = min(firstRow, row); lastRow = max(lastRow, row)
            }
        }
        return (count, count == 0 ? nil : [left, firstRow, right - left + 1, lastRow - firstRow + 1])
    }

    private func originalNativeBackgrounds() throws -> [[UInt8]] {
        let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
        let context = try XCTUnwrap(CGContext(data: nil, width: 3, height: 1,
            bitsPerComponent: 8, bytesPerRow: 12, space: space,
            bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
        // Original white canvas, original table header fill, original border.
        let colors = [CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1),
                      CGColor(gray: 0.94, alpha: 1), CGColor(gray: 0.55, alpha: 1)]
        for (index, color) in colors.enumerated() {
            context.setFillColor(color)
            context.fill(CGRect(x: CGFloat(index), y: 0, width: 1, height: 1))
        }
        let bytes = Data(bytes: try XCTUnwrap(context.data), count: 12)
        let pixels = (0..<3).map { Array(bytes[($0 * 4)..<($0 * 4 + 4)]) }
        for pixel in pixels {
            XCTAssertEqual(pixel[3], 255)
            XCTAssertGreaterThan(pixel[0], 0); XCTAssertGreaterThan(pixel[1], 0); XCTAssertGreaterThan(pixel[2], 0)
        }
        XCTAssertEqual(pixels[0], [255, 255, 255, 255])
        XCTAssertNotEqual(pixels[0], pixels[1])
        XCTAssertNotEqual(pixels[1], pixels[2])
        return pixels
    }

    private func differingPixels(_ first: Data, _ second: Data) -> Int {
        guard first.count == second.count, first.count % 4 == 0 else {
            XCTFail("Mismatched original raster dimensions")
            return Int.max
        }
        var count = 0
        for index in stride(from: 0, to: first.count, by: 4) {
            if first[index] != second[index] || first[index + 1] != second[index + 1] ||
               first[index + 2] != second[index + 2] || first[index + 3] != second[index + 3] { count += 1 }
        }
        return count
    }


    /// Genuine short controls use exactly the immutable oracle's source range
    /// and original spans translated to that range. The existing exporter
    /// still supplies all layout, drawing, tagging and native font fallback.
    private func paintingSnapshot(_ range: NSRange, table: Bool) throws -> PinkhaDocumentExportSnapshot {
        let full = sourceText(repetitions: 200) as NSString
        guard range.location >= 0, range.length > 0,
              range.location <= full.length, range.length <= full.length - range.location else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let original = full.substring(with: range)
        let spans = styledSpans(repetitions: 200).compactMap { span -> PinkhaAuthoringSpan? in
            let part = NSIntersectionRange(span.range, range)
            guard part.length > 0 else { return nil }
            return .init(range: NSRange(location: part.location - range.location, length: part.length),
                         styles: span.styles)
        }
        var blocks: [PinkhaAuthoringBlock] = []
        if table {
            let grid = PinkhaAuthoringTable(columnIDs: ["paint-left", "paint-empty"], rows: [
                .init(id: "paint-header", isHeader: true, cellBlockIDs: ["paint-cell", "paint-empty-cell"])
            ])
            blocks.append(try .init(id: "paint-table", text: .init(text: ""),
                children: grid.materializedCellBlockIDs, direction: .rightToLeft, table: grid))
            blocks.append(try .init(id: "paint-cell", text: .init(text: original),
                inlineStyles: spans, direction: .rightToLeft))
            blocks.append(try .init(id: "paint-empty-cell", text: .init(text: ""), direction: .rightToLeft))
        } else {
            blocks.append(try .init(id: "paint-body", text: .init(text: original),
                inlineStyles: spans, direction: .rightToLeft))
        }
        return .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he", blocks: blocks)
    }

    private func verifyEveryOriginalPagePainting(_ oracle: [String: Any]) throws {
        let geometries = try XCTUnwrap(oracle["widths"] as? [[String: Any]])
        let full = sourceText(repetitions: 200)
        let completeAttributed = styledParagraph(repetitions: 200)
        let backgrounds = try originalNativeBackgrounds()
        var observed: [[String: Any]] = []
        for (geometryIndex, geometry) in geometries.enumerated() {
            let table = geometryIndex == 1
            let expectedPages = try XCTUnwrap(geometry["pages"] as? [[String: Any]])
            for legacy in [false, true] {
                let mode = legacy ? "legacy" : "modern"
                let longData = try PinkhaPDFExport.data(for: paintingSnapshot(
                    NSRange(location: 0, length: full.utf16.count), table: table), legacyTags: legacy)
                let longPDF = try XCTUnwrap(CGPDFDocument(try XCTUnwrap(CGDataProvider(data: longData as CFData))))
                XCTAssertEqual(longPDF.numberOfPages, expectedPages.count)
                try save(longData, name: "styled-paint-long-" + (table ? "table-" : "body-") + mode + ".pdf")
                for (pageIndex, expectedPage) in expectedPages.enumerated() {
                    let originalRange = try XCTUnwrap(expectedPage["range"] as? [Int])
                    guard originalRange.count == 2, originalRange[0] >= 0, originalRange[1] > 0,
                          originalRange[0] + originalRange[1] <= completeAttributed.length else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let final = originalRange[0] + originalRange[1] == completeAttributed.length
                    var controlEnd = originalRange[0] + originalRange[1]
                    var nextOriginalLine: [Int]? = nil
                    if !final {
                        guard pageIndex + 1 < expectedPages.count else { throw PinkhaDocumentExportError.exportFailed }
                        let nextLines = try XCTUnwrap(expectedPages[pageIndex + 1]["lines"] as? [[String: Any]])
                        let nextLine = try XCTUnwrap(nextLines.first)
                        let nextRange = try XCTUnwrap(nextLine["range"] as? [Int])
                        guard nextRange.count == 2, nextRange[0] == controlEnd, nextRange[1] > 0,
                              nextRange[1] <= completeAttributed.length - controlEnd else {
                            throw PinkhaDocumentExportError.exportFailed
                        }
                        controlEnd += nextRange[1]
                        nextOriginalLine = nextRange
                    }
                    // Keep the original physical-page break inside a continuing
                    // paragraph. A terminal LF on the tested line changes native
                    // underline/strike endpoints even when every glyph is equal.
                    // The single lookahead line comes only from the sealed oracle.
                    let controlContainsFinalLF = controlEnd == completeAttributed.length
                    let contentRange = NSRange(location: originalRange[0],
                        length: controlEnd - originalRange[0] - (controlContainsFinalLF ? 1 : 0))
                    let controlSnapshot = try paintingSnapshot(contentRange, table: table)
                    let controlAttributed = NSMutableAttributedString(attributedString:
                        completeAttributed.attributedSubstring(from: contentRange))
                    controlAttributed.append(completeAttributed.attributedSubstring(from:
                        NSRange(location: completeAttributed.length - 1, length: 1)))
                    let expectedControl = (full as NSString).substring(with: contentRange) + "\n"
                    XCTAssertEqual(Data(controlAttributed.string.utf8), Data(expectedControl.utf8))
                    XCTAssertLessThanOrEqual(controlAttributed.length, 4096)
                    _ = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(controlAttributed, nil))
                    let controlTrace = try PinkhaPDFExport.nativeParagraphPages(controlAttributed,
                        width: table ? 231.64 : 487.28, height: table ? 709 : 721.89, paragraphSpacing: 8)
                    XCTAssertEqual(controlTrace.boundedParagraphs, 0)
                    let firstControlPage = try XCTUnwrap(controlTrace.pages.first)
                    XCTAssertEqual(firstControlPage.range.location, 0)
                    XCTAssertEqual(firstControlPage.range.length, originalRange[1])
                    let firstControlLines = try actualLines(firstControlPage, original: controlAttributed,
                        sourceIndexAdjustment: originalRange[0], expectsBounded: false)
                    let originalLines = try XCTUnwrap(expectedPage["lines"] as? [[String: Any]])
                    try compare(firstControlLines, with: originalLines,
                                label: "genuine-continuing-original-\(table)-\(mode)-page\(pageIndex)")
                    let controlData = try PinkhaPDFExport.data(for: controlSnapshot, legacyTags: legacy)
                    let controlPDF = try XCTUnwrap(CGPDFDocument(try XCTUnwrap(CGDataProvider(data: controlData as CFData))))
                    XCTAssertEqual(controlPDF.numberOfPages, final ? 1 : 2)
                    let region = try originalInkRegion(expectedPage, geometry: geometry, table: table)
                    let longPage = try XCTUnwrap(longPDF.page(at: pageIndex + 1))
                    let controlPage = try XCTUnwrap(controlPDF.page(at: 1))
                    let actual = try paint(longPage, region: region)
                    let original = try paint(controlPage, region: region)
                    XCTAssertEqual(actual.width, original.width); XCTAssertEqual(actual.height, original.height)
                    let originalNonWhite = try measuredInk(original.data, width: original.width, height: original.height)
                    let originalInk = try measuredBlackInk(original.data, width: original.width, height: original.height)
                    let background = backgrounds[table ? 1 : 0]
                    let cornerOffsets = [0, (original.width - 1) * 4,
                        (original.height - 1) * original.width * 4, original.data.count - 4]
                    let cornerPixels = cornerOffsets.map { Array(original.data[$0..<($0 + 4)]) }
                    for corner in cornerPixels { XCTAssertEqual(corner, background) }
                    XCTAssertGreaterThan(originalInk.pixels, 0, "Every genuine original page control contains visible native ink")
                    let inkBounds = try XCTUnwrap(originalInk.bounds)
                    XCTAssertGreaterThan(inkBounds[0], 0); XCTAssertGreaterThan(inkBounds[1], 0)
                    XCTAssertLessThan(inkBounds[0] + inkBounds[2], original.width)
                    XCTAssertLessThan(inkBounds[1] + inkBounds[3], original.height)
                    let changed = differingPixels(actual.data, original.data)
                    XCTAssertEqual(changed, 0, "Exact original glyph/underline/strike pixels, table=\(table), \(mode), page=\(pageIndex)")
                    XCTAssertTrue(actual.data == original.data, "All original RGBA bytes; no threshold or normalization")
                    let prefix = "styled-paint-" + (table ? "table-" : "body-") + mode + "-\(pageIndex)"
                    try save(controlData, name: prefix + "-original-control.pdf")
                    try save(actual.data, name: prefix + "-actual.rgba")
                    try save(original.data, name: prefix + "-original.rgba")
                    observed.append(["table": table, "legacy": legacy, "page": pageIndex,
                        "originalRange": originalRange, "controlSourceRange": [contentRange.location, contentRange.length],
                        "onlyExtraControlTerminator": !controlContainsFinalLF,
                        "originalNextLineRange": nextOriginalLine as Any? ?? NSNull(),
                        "controlWholeAccepted": true, "controlBoundedParagraphs": controlTrace.boundedParagraphs,
                        "controlFirstPageLines": firstControlLines, "originalBackgroundRGBA": background,
                        "originalCornerRGBA": cornerPixels, "originalNativeBackgroundPalette": backgrounds,
                        "originalNonWhitePixels": originalNonWhite.pixels,
                        "originalNonWhiteBoundsInMemoryPixels": originalNonWhite.bounds as Any? ?? NSNull(),
                        "crop": lsRect(region), "scale": 2,
                        "width": actual.width, "height": actual.height, "changedPixels": changed,
                        "originalControlInkPixels": originalInk.pixels,
                        "originalControlInkBoundsInMemoryPixels": inkBounds,
                        "actualSHA256": lsSHA(actual.data), "originalControlSHA256": lsSHA(original.data)])
                }
            }
        }
        try saveDiagnostic(["originalOracleSHA256": Self.originalStyledOracleSHA256, "pages": observed],
                           name: "styled-original-physical-painting")
    }

    private func originalInkRegion(_ page: [String: Any], geometry: [String: Any], table: Bool) throws -> CGRect {
        let width = CGFloat(try XCTUnwrap(geometry["width"] as? Double))
        let height = CGFloat(try XCTUnwrap(geometry["height"] as? Double))
        XCTAssertEqual(width, table ? 231.64 : 487.28)
        XCTAssertEqual(height, table ? 709 : 721.89)
        // Unchanged original page/content/cell-padding constants. The native
        // whole oracle's lower-left path maps to the original page coordinates.
        let x: CGFloat = table ? 60 : 54
        let translationY: CGFloat = 841.89 - 60 - (table ? 6 : 0) - height
        let lines = try XCTUnwrap(page["lines"] as? [[String: Any]])
        var low = CGFloat.greatestFiniteMagnitude, high = -CGFloat.greatestFiniteMagnitude
        var lowX = x, highX = x + width
        for line in lines {
            let origin = try XCTUnwrap(line["origin"] as? [Double])
            guard origin.count == 2, origin.allSatisfy(\.isFinite) else { throw PinkhaDocumentExportError.exportFailed }
            let baseline = translationY + CGFloat(origin[1])
            low = min(low, baseline - CGFloat(try XCTUnwrap(line["descent"] as? Double)))
            high = max(high, baseline + CGFloat(try XCTUnwrap(line["ascent"] as? Double)))
            let glyph = try XCTUnwrap(line["glyphBounds"] as? [String: Any])
            if let y = glyph["y"] as? Double, let h = glyph["height"] as? Double,
               let glyphX = glyph["x"] as? Double, let glyphWidth = glyph["width"] as? Double {
                guard [y, h, glyphX, glyphWidth].allSatisfy(\.isFinite) else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                low = min(low, baseline + CGFloat(y)); high = max(high, baseline + CGFloat(y + h))
                let nativeOriginX = x + CGFloat(origin[0])
                lowX = min(lowX, nativeOriginX + CGFloat(glyphX))
                highX = max(highX, nativeOriginX + CGFloat(glyphX + glyphWidth))
            }
            for run in try XCTUnwrap(line["runs"] as? [[String: Any]]) {
                if let underline = run["underlineStyle"] as? NSNumber, underline.intValue != 0 {
                    let font = try XCTUnwrap(run["nativeFont"] as? [String: Any])
                    let position = CGFloat(try XCTUnwrap(font["underlinePosition"] as? Double))
                    let thickness = CGFloat(try XCTUnwrap(font["underlineThickness"] as? Double))
                    guard position.isFinite, thickness.isFinite, thickness > 0 else { throw PinkhaDocumentExportError.exportFailed }
                    low = min(low, baseline + position - thickness)
                    high = max(high, baseline + position + thickness)
                }
            }
        }
        guard low.isFinite, high.isFinite, low < high else { throw PinkhaDocumentExportError.exportFailed }
        // Fixed1pt raster edge margin declared before any candidate output.
        let left = floor(lowX - 1), right = ceil(highX + 1)
        let bottom = floor(low - 1), top = ceil(high + 1)
        let box = CGRect(x: left, y: bottom, width: right - left, height: top - bottom)
        XCTAssertTrue(CGRect(x: 0, y: 0, width: 595.28, height: 841.89).contains(box))
        return box
    }

    // Replaced only with the separately sealed original capture before any
    // candidate test admission. Candidate output never supplies this value.
    private static let originalStyledOracleSHA256 = "53b2d7f0b8d18f4bc2ebe84820e433292b83f9268f8305c488e5601b6b569778"

    private func originalStyledOracle() throws -> [String: Any] {
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { root.deleteLastPathComponent() }
        let file = root.appendingPathComponent(
            "docs/validation/20261206-next-pdf-long-styled-paragraph/whole-styled-original-oracle.json")
        let bytes = try Data(contentsOf: file)
        XCTAssertEqual(lsSHA(bytes), Self.originalStyledOracleSHA256)
        guard lsSHA(bytes) == Self.originalStyledOracleSHA256 else { throw PinkhaDocumentExportError.exportFailed }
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
                var line = try lsOffsetLineRecord(lines[index], offset: drawing.sourceOffset + sourceIndexAdjustment)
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
            XCTAssertEqual(lsSHA(try lsJSON(measured)), lsSHA(try lsJSON(original)), "\(label) line\(index)")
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
            wordObservations.append(["page": pdf.index(for: page), "bounds": lsRect(box),
                "selectedUTF8": word.string.map { lsHex(Data($0.utf8)) } as Any? ?? NSNull(),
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
                          "redPixels": rendered.red, "imagePixelBounds": rendered.redBox.map { lsRect($0) } as Any? ?? NSNull(),
                          "textUTF8": page.string.map { lsHex(Data($0.utf8)) } as Any? ?? NSNull(),
                          "bounds": lsRect(page.bounds(for: .mediaBox))])
            for annotation in page.annotations {
                XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(annotation.bounds))
                var record: [String: Any] = ["page": index, "bounds": lsRect(annotation.bounds)]
                if let destination = annotation.destination {
                    links.append((page, annotation, destination))
                    record["destinationPage"] = destination.page.map { pdf.index(for: $0) } ?? -1
                    record["destinationPoint"] = [Double(destination.point.x), Double(destination.point.y)]
                    XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                }
                if let url = annotation.url {
                    externalURLs.append(url.absoluteString); record["urlUTF8"] = lsHex(Data(url.absoluteString.utf8))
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
            "page": imageLocation.page, "pixelBounds": lsRect(imageLocation.box),
            "previousMarkerPage": precedingPageIndex, "previousMarkerBounds": lsRect(preceding.bounds(for: precedingPage)),
            "followingReferencePage": followingPageIndex, "followingReferenceBounds": lsRect(following.bounds(for: followingPage)),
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
            "pointedWords": wordObservations, "expectedSourceUTF8": lsHex(Data(expected.utf8)),
            "copyGate": "Separate original strict804 failure remains open; this route does not normalize"]
        let signatureData = try lsJSON(signature)
        try save(signatureData, name: artifact + "-fidelity.json")
        print("PDF_LONG_STYLED route=\(table ? "table" : "body") repetitions=\(repetitions) pages=\(pdf.pageCount) words=\(words.count) imageRedPixels=\(redTotal) reciprocalLinks=\(links.count) signature=\(lsSHA(signatureData))")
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
        return (lsSHA(bytes), red, redBox)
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
        try save(lsJSON(value), name: name + ".json")
    }
}
private func lsSHA(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
private func lsHex(_ data: Data) -> String { data.map { String(format: "%02x", $0) }.joined() }
private func lsRect(_ value: CGRect) -> [Double] {
    [Double(value.minX), Double(value.minY), Double(value.width), Double(value.height)]
}
private func lsJSON(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
private func lsGlyphRect(_ value: CGRect) -> [String: Any] {
    if value.isNull { return ["null": true] }
    if value.isInfinite { return ["infinite": true] }
    return ["x": Double(value.origin.x), "y": Double(value.origin.y),
            "width": Double(value.width), "height": Double(value.height)]
}

private func lsParagraphStyle(footnote: Bool) -> CTParagraphStyle {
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

private func lsOriginalParagraph(_ text: String, size: CGFloat) -> NSAttributedString {
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
    let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    let base = CTFontCreateWithName("Helvetica" as CFString, size, nil)
    let traits: CTFontSymbolicTraits = []
    let font = CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
    let style = lsParagraphStyle(footnote: size == 9.5)
    let value = NSMutableAttributedString(string: text,
        attributes: [fontKey: font, paragraphKey: style, colorKey: CGColor(gray: 0, alpha: 1)])
    // Matches the production writer's separate original terminator attributes.
    value.append(NSAttributedString(string: "\n", attributes: [fontKey: font, paragraphKey: style]))
    return value
}


private func lsOriginalFont(size: CGFloat, styles: PinkhaAuthoringInlineStyle) -> CTFont {
    // Exact unchanged original writer factory, including its nil-copy fallback.
    let base = CTFontCreateWithName((styles.contains(.code) ? "Menlo" : "Helvetica") as CFString, size, nil)
    var traits: CTFontSymbolicTraits = []
    if styles.contains(.bold) { traits.insert(.boldTrait) }
    if styles.contains(.italic) { traits.insert(.italicTrait) }
    return CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
}

private func lsOriginalStyledParagraph(_ text: String, spans: [PinkhaAuthoringSpan],
                                       size: CGFloat) -> NSAttributedString {
    let value = NSMutableAttributedString(attributedString: lsOriginalParagraph(text, size: size))
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    for span in spans {
        // Deliberately disjoint original spans. No test copy of the production
        // overlapping-style sweep generates its own expected output.
        value.addAttribute(fontKey, value: lsOriginalFont(size: size, styles: span.styles), range: span.range)
        if span.styles.contains(.underline) {
            value.addAttribute(.underlineStyle, value: NSUnderlineStyle.single.rawValue, range: span.range)
        }
        if span.styles.contains(.strikethrough) {
            value.addAttribute(.strikethroughStyle, value: NSUnderlineStyle.single.rawValue, range: span.range)
        }
    }
    value.addAttributes([NSAttributedString.Key("PinkhaPDFIndentation"): 0,
                         NSAttributedString.Key("PinkhaPDFRightToLeft"): true],
                        range: NSRange(location: 0, length: value.length))
    return value
}

private func lsFontRecord(_ font: CTFont) -> [String: Any] {
    let descriptor = CTFontCopyFontDescriptor(font)
    let descriptorAttributes = CTFontDescriptorCopyAttributes(descriptor) as NSDictionary
    let normalized = CTFontCreateWithFontDescriptor(descriptor, CTFontGetSize(font), nil)
    let traits = CTFontCopyTraits(font) as NSDictionary
    var traitRecord: [String: Any] = [:]
    for key in [kCTFontSymbolicTrait, kCTFontWeightTrait, kCTFontWidthTrait, kCTFontSlantTrait] {
        traitRecord[key as String] = (traits[key] as? NSNumber) as Any? ?? NSNull()
    }
    var descriptorRecord: [String: Any] = [:]
    for key in [kCTFontNameAttribute, kCTFontFamilyNameAttribute,
                kCTFontStyleNameAttribute, kCTFontDisplayNameAttribute] {
        descriptorRecord[key as String] =
            (CTFontDescriptorCopyAttribute(descriptor, key) as? String) as Any? ?? NSNull()
    }
    descriptorRecord["size"] =
        (CTFontDescriptorCopyAttribute(descriptor, kCTFontSizeAttribute) as? NSNumber) as Any? ?? NSNull()
    let descriptorTraits = CTFontDescriptorCopyAttribute(descriptor, kCTFontTraitsAttribute) as? NSDictionary
    var normalizedTraits: [String: Any] = [:]
    for key in [kCTFontSymbolicTrait, kCTFontWeightTrait, kCTFontWidthTrait, kCTFontSlantTrait] {
        normalizedTraits[key as String] = (descriptorTraits?[key] as? NSNumber) as Any? ?? NSNull()
    }
    descriptorRecord["traits"] = normalizedTraits
    descriptorRecord["attributeKeys"] = descriptorAttributes.allKeys.compactMap { $0 as? String }.sorted()
    descriptorRecord["recreatedFontCFEqual"] = CFEqual(normalized, font)
    let matrix = CTFontGetMatrix(font)
    return [
        "postScriptName": CTFontCopyPostScriptName(font) as String,
        "familyName": CTFontCopyFamilyName(font) as String,
        "fullName": CTFontCopyFullName(font) as String,
        "size": Double(CTFontGetSize(font)), "symbolicTraits": CTFontGetSymbolicTraits(font).rawValue,
        "traits": traitRecord, "normalizedDescriptor": descriptorRecord,
        "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)],
        "ascent": Double(CTFontGetAscent(font)), "descent": Double(CTFontGetDescent(font)),
        "leading": Double(CTFontGetLeading(font)),
        "underlinePosition": Double(CTFontGetUnderlinePosition(font)),
        "underlineThickness": Double(CTFontGetUnderlineThickness(font))
    ]
}

private func lsOriginalFontFactoryRecords() -> [[String: Any]] {
    let styles: [PinkhaAuthoringInlineStyle] = [[], [.bold], [.italic], [.bold, .italic]]
    return styles.map { style in
        let font = lsOriginalFont(size: 12, styles: style)
        return ["sourceStyleBits": style.rawValue, "font": lsFontRecord(font)]
    }
}

private func lsInputRuns(_ text: NSAttributedString) -> [[String: Any]] {
    var records: [[String: Any]] = []
    text.enumerateAttributes(in: NSRange(location: 0, length: text.length), options: []) { attributes, range, _ in
        let font = attributes[NSAttributedString.Key(kCTFontAttributeName as String)] as! CTFont
        let underline = attributes[.underlineStyle] as? NSNumber
        let strike = attributes[.strikethroughStyle] as? NSNumber
        let colorValue = attributes[NSAttributedString.Key(kCTForegroundColorAttributeName as String)] as AnyObject?
        let color: CGColor?
        if let colorValue, CFGetTypeID(colorValue) == CGColor.typeID {
            color = (colorValue as! CGColor)
        } else {
            color = nil
        }
        let record: [String: Any] = [
            "range": [range.location, range.length],
            "sourceUTF8": lsHex(Data((text.string as NSString).substring(with: range).utf8)),
            "font": lsFontRecord(font),
            "underline": underline as Any? ?? NSNull(),
            "strikethrough": strike as Any? ?? NSNull(),
            "underlineNumberType": underline.map { String(cString: $0.objCType) } as Any? ?? NSNull(),
            "strikeNumberType": strike.map { String(cString: $0.objCType) } as Any? ?? NSNull(),
            "foregroundComponents": color?.components?.map(Double.init) as Any? ?? NSNull(),
            "attributeKeys": attributes.keys.map(\.rawValue).sorted()
        ]
        records.append(record)
    }
    return records
}

private func lsLineRecord(_ line: CTLine) -> [String: Any] {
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
            "range": lsRange(CTRunGetStringRange(run)), "status": CTRunGetStatus(run).rawValue,
            "font": CTFontCopyPostScriptName(font) as String, "fontSize": Double(CTFontGetSize(font)),
            "nativeFont": lsFontRecord(font),
            "underlineStyle": (attributes[NSAttributedString.Key.underlineStyle] as? NSNumber) as Any? ?? NSNull(),
            "strikethroughStyle": (attributes[NSAttributedString.Key.strikethroughStyle] as? NSNumber) as Any? ?? NSNull(),
            "glyphs": glyphs.map(Int.init), "indices": indices,
            "positions": positions.map { [Double($0.x), Double($0.y)] },
            "advances": advances.map { [Double($0.width), Double($0.height)] },
            "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)]
        ]
    }
    return ["range": lsRange(CTLineGetStringRange(line)), "glyphCount": CTLineGetGlyphCount(line),
            "width": width, "ascent": Double(ascent), "descent": Double(descent), "leading": Double(leading),
            "trailingWhitespaceWidth": CTLineGetTrailingWhitespaceWidth(line),
            "glyphBounds": lsGlyphRect(CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])),
            "runs": runs]
}


private func lsRange(_ value: CFRange) -> [Int] { [value.location, value.length] }

private func lsOffsetLineRecord(_ line: CTLine, offset: Int) throws -> [String: Any] {
    var record = lsLineRecord(line)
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
