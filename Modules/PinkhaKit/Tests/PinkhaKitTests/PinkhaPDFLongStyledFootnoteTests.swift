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
/// qualified writer before admitting only original footnote font/decorations.
final class PinkhaPDFLongStyledFootnoteTests: XCTestCase {
    private let pointed = "בְּרָכָה"
    private let unit = "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. "
    private let reference = "מראהמקוםמקורי קריאהמקורית בתוך המסמך."
    private let referenced = "מראהמקוםמקורי1 קריאהמקורית בתוך המסמך."
    private let tail = "סיוםמסמךמקורי"
    private let note = "שורשהערהמקורית"
    private let noteGrandchild = "נכדהערהמקורית"
    private let noteReset = "בדיקתאפסמקורית"
    private let tableTail = "סיוםתאהערהמקורי"
    private let imageName = "original-long-footnote.png"
    private let external = URL(string: "https://example.org/pinkha/original?view=footnote&source=long#reference")!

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

    private func styledParagraph(repetitions: Int, size: CGFloat = 9.5) -> NSAttributedString {
        lfOriginalStyledParagraph(sourceText(repetitions: repetitions),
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
        return try PinkhaAuthoringImage(nativeObjectID: "original-long-note-file",
            fileName: imageName, data: output as Data)
    }

    private func snapshot(repetitions: Int, table: Bool, omitUnderline: Bool = false,
                          omitStrike: Bool = false) throws -> PinkhaDocumentExportSnapshot {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000004")!)
        let marked = try PinkhaSemanticText(text: reference).capturing(anchor,
            range: (reference as NSString).range(of: "מראהמקוםמקורי")).after
        let contentID = table ? "original-note-table" : "original-note-content"
        var blocks: [PinkhaAuthoringBlock] = [
            .init(id: "original-body-reference", text: marked,
                inlineStyles: [.init(range: (reference as NSString).range(of: "קריאהמקורית"),
                    styles: [.bold, .underline], link: external)], direction: .rightToLeft,
                indentationLevel: 1, indentationPoints: 20),
            try .init(id: "original-body-tail", text: .init(text: tail), direction: .rightToLeft),
            try .init(id: "original-note-root", text: .init(text: note),
                children: [contentID, "original-note-image", "original-note-reset"],
                direction: .rightToLeft, indentationLevel: 3, indentationPoints: 68,
                footnoteAnchor: anchor)
        ]
        if table {
            let grid = PinkhaAuthoringTable(columnIDs: ["long-note-column", "blank-note-column"], rows: [
                .init(id: "long-note-header", isHeader: true, cellBlockIDs: ["long-note-cell", "blank-note-cell"]),
                .init(id: "long-note-tail-row", isHeader: false, cellBlockIDs: ["note-tail-cell", nil])
            ])
            blocks.append(try .init(id: contentID, text: .init(text: ""),
                children: grid.materializedCellBlockIDs, direction: .rightToLeft,
                indentationLevel: 4, indentationPoints: 88, table: grid))
            blocks.append(try .init(id: "long-note-cell", text: .init(text: sourceText(repetitions: repetitions)),
                inlineStyles: styledSpans(repetitions: repetitions, omitUnderline: omitUnderline, omitStrike: omitStrike),
                direction: .rightToLeft))
            blocks.append(try .init(id: "blank-note-cell", text: .init(text: ""), direction: .rightToLeft))
            blocks.append(try .init(id: "note-tail-cell", text: .init(text: tableTail), direction: .rightToLeft))
        } else {
            blocks.append(try .init(id: contentID, text: .init(text: sourceText(repetitions: repetitions)),
                inlineStyles: styledSpans(repetitions: repetitions, omitUnderline: omitUnderline, omitStrike: omitStrike),
                children: ["original-note-grandchild"], direction: .rightToLeft,
                indentationLevel: 4, indentationPoints: 88))
            blocks.append(try .init(id: "original-note-grandchild", text: .init(text: noteGrandchild),
                direction: .rightToLeft, indentationLevel: 5, indentationPoints: 108))
        }
        blocks.append(try .init(id: "original-note-image", text: .init(text: ""), direction: .rightToLeft,
            indentationLevel: 4, indentationPoints: 88, image: image()))
        blocks.append(try .init(id: "original-note-reset", text: .init(text: noteReset), direction: .rightToLeft,
            indentationLevel: 0, indentationPoints: 0))
        return .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he", blocks: blocks)
    }

    func testOriginalLongStyledDescendantFootnoteExportsWithImageAndReciprocalLinks() throws {
        let long = try snapshot(repetitions: 200, table: false)
        let original = long.blocks.map { Data($0.text.text.utf8) }
        let originalStyles = long.blocks.map(\.inlineStyles)
        let originalChildren = long.blocks.map(\.children)
        XCTAssertEqual(sourceText(repetitions: 200).utf16.count, 12430)
        XCTAssertEqual(lfSHA(Data(sourceText(repetitions: 200).utf8)),
                       "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            let control = try PinkhaPDFExport.data(for: snapshot(repetitions: 16, table: false), legacyTags: legacy)
            try verify(control, repetitions: 16, table: false, artifact: "footnote-short-" + mode)
            try verifyShortDecorationPainting(control, table: false, legacy: legacy)
            do {
                let data = try PinkhaPDFExport.data(for: long, legacyTags: legacy)
                try verify(data, repetitions: 200, table: false, artifact: "footnote-long-" + mode)
            } catch {
                try saveDiagnostic(["route": "footnote", "legacy": legacy, "error": String(describing: error)],
                                   name: "footnote-long-error-" + mode)
                XCTFail("The complete original long descendant footnote must export, legacy=\(legacy): \(error)")
            }
        }
        XCTAssertEqual(long.blocks.map { Data($0.text.text.utf8) }, original)
        XCTAssertEqual(long.blocks.map(\.inlineStyles), originalStyles)
        XCTAssertEqual(long.blocks.map(\.children), originalChildren)
    }

    func testOriginalLongStyledTableInsideFootnoteExportsCanonicalRowsAndImages() throws {
        let long = try snapshot(repetitions: 200, table: true)
        let ids = long.blocks.map { Data($0.id.utf8) }
        let original = long.blocks.map { Data($0.text.text.utf8) }
        let originalStyles = long.blocks.map(\.inlineStyles)
        let originalChildren = long.blocks.map(\.children)
        XCTAssertEqual(sourceText(repetitions: 200).utf16.count, 12430)
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            let control = try PinkhaPDFExport.data(for: snapshot(repetitions: 16, table: true), legacyTags: legacy)
            try verify(control, repetitions: 16, table: true, artifact: "footnote-table-short-" + mode)
            try verifyShortDecorationPainting(control, table: true, legacy: legacy)
            do {
                let data = try PinkhaPDFExport.data(for: long, legacyTags: legacy)
                try verify(data, repetitions: 200, table: true, artifact: "footnote-table-long-" + mode)
            } catch {
                try saveDiagnostic(["route": "footnote-table", "legacy": legacy, "error": String(describing: error)],
                                   name: "footnote-table-long-error-" + mode)
                XCTFail("The complete original long footnote table cell must export, legacy=\(legacy): \(error)")
            }
        }
        XCTAssertEqual(long.blocks.map { Data($0.id.utf8) }, ids)
        XCTAssertEqual(long.blocks.map { Data($0.text.text.utf8) }, original)
        XCTAssertEqual(long.blocks.map(\.inlineStyles), originalStyles)
        XCTAssertEqual(long.blocks.map(\.children), originalChildren)
    }




    func testBoundedOriginalStyledFootnotesMatchOriginalGlyphsAndNativePainting() throws {
        let original = styledParagraph(repetitions: 200)
        _ = try lfCompareOriginalFootnoteCase("mixed-sixteen", original: original, spacing: 5)
    }

    /// This is called only for the five exact previously refused style values
    /// retained by the original styled-body fixture. All other cases stay on
    /// their original canonical-integer or unsupported-context branch.
    static func verifyApprovedOriginalFootnoteStyle(_ name: String, original: NSAttributedString,
                                                   spacing: CGFloat) throws -> [String: Any] {
        let names = ["footnote bold": "bold", "footnote italic": "italic",
                     "footnote bold italic": "bold-italic", "footnote underline": "underline",
                     "footnote strike": "strike"]
        let reference = try XCTUnwrap(names[name])
        XCTAssertEqual(spacing, 5)
        guard spacing == 5 else { throw PinkhaDocumentExportError.exportFailed }
        return try lfCompareOriginalFootnoteCase(reference, original: original, spacing: spacing)
    }

    private func verifyOriginalLongFootnoteHorizontalPlacement(_ document: PDFDocument,
                                                              table: Bool) throws -> [[String: Any]] {
        let oracle = try lfReadOriginalFootnoteOracle()
        let controls = try XCTUnwrap(oracle["originalShortIndentationControls"] as? [[String: Any]])
        XCTAssertEqual(controls.count, 2)
        var observations: [[String: Any]] = []
        for control in controls {
            let legacy = try XCTUnwrap(control["legacy"] as? Bool)
            let variants = try XCTUnwrap(control["variants"] as? [[String: Any]])
            let inset = variants.filter { $0["inset"] as? Bool == true }
            XCTAssertEqual(inset.count, 1)
            let original = try XCTUnwrap(inset.first)
            let markers = try XCTUnwrap(original["markers"] as? [String: [String: Any]])
            for token in table ? [noteReset] : [noteGrandchild, noteReset] {
                let expected = try XCTUnwrap(markers[token])
                let measured = try originalMarkerWitness(token, in: document)
                XCTAssertEqual(measured["sourceUTF8"] as? String, expected["sourceUTF8"] as? String)
                XCTAssertEqual(measured["selectedUTF8"] as? String, expected["selectedUTF8"] as? String)
                let a = try XCTUnwrap(measured["bounds"] as? [Double])
                let b = try XCTUnwrap(expected["bounds"] as? [Double])
                guard a.count == 4, b.count == 4 else { throw PinkhaDocumentExportError.exportFailed }
                // Horizontal location and the original marker shape are stable
                // across note pages. The short control's y is never substituted.
                for index in [0, 2, 3] {
                    XCTAssertEqual(a[index], b[index], accuracy: 0.05,
                                   "Original physical40/reset0 marker \(token), legacy control=\(legacy)")
                }
                observations.append(["tokenUTF8": lfHex(Data(token.utf8)), "originalLegacy": legacy,
                    "originalControl": expected, "actual": measured,
                    "comparedBoundsCoordinates": [0, 2, 3], "tolerance": 0.05,
                    "yAndFullDocumentRasterParity": "NOT_ASSERTED"])
            }
        }
        return observations
    }

    /// A small genuine original PDF is sufficient to witness the horizontal
    /// meaning of relative20/40 and reset0. Its y placement is not substituted
    /// for the long note's independently paginated continuation.
    private func originalIndentationSnapshot(inset: Bool) throws -> PinkhaDocumentExportSnapshot {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000004")!)
        let marked = try PinkhaSemanticText(text: reference).capturing(anchor,
            range: (reference as NSString).range(of: "מראהמקוםמקורי")).after
        return .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he", blocks: [
            .init(id: "indent-reference", text: marked, direction: .rightToLeft,
                  indentationLevel: 1, indentationPoints: 20),
            try .init(id: "indent-root", text: .init(text: note),
                children: ["indent-child", "indent-reset"], direction: .rightToLeft,
                indentationLevel: 3, indentationPoints: 68, footnoteAnchor: anchor),
            try .init(id: "indent-child", text: .init(text: "ילדהערהמקורית"),
                children: ["indent-grandchild"], direction: .rightToLeft,
                indentationLevel: 4, indentationPoints: inset ? 88 : 68),
            try .init(id: "indent-grandchild", text: .init(text: noteGrandchild),
                direction: .rightToLeft, indentationLevel: 5, indentationPoints: inset ? 108 : 68),
            try .init(id: "indent-reset", text: .init(text: noteReset),
                direction: .rightToLeft, indentationLevel: 0, indentationPoints: 0)
        ])
    }

    private func originalMarkerWitness(_ token: String, in document: PDFDocument) throws -> [String: Any] {
        let selections = document.findString(token, withOptions: [])
        XCTAssertEqual(selections.count, 1, token)
        guard selections.count == 1 else { throw PinkhaDocumentExportError.exportFailed }
        let selection = selections[0]
        XCTAssertEqual(selection.pages.count, 1, token)
        let page = try XCTUnwrap(selection.pages.first)
        let selected = try XCTUnwrap(selection.string)
        XCTAssertEqual(Data(selected.utf8), Data(token.utf8), token)
        let bounds = selection.bounds(for: page)
        guard bounds.minX.isFinite, bounds.minY.isFinite, bounds.maxX.isFinite, bounds.maxY.isFinite,
              !bounds.isEmpty, page.bounds(for: .mediaBox).contains(bounds) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        return ["sourceUTF8": lfHex(Data(token.utf8)), "selectedUTF8": lfHex(Data(selected.utf8)),
                "page": document.index(for: page), "bounds": lfRect(bounds)]
    }

    private func captureOriginalIndentationControls() throws -> [[String: Any]] {
        var observations: [[String: Any]] = []
        for legacy in [false, true] {
            let mode = legacy ? "legacy" : "modern"
            var variants: [[String: Any]] = []
            var zero: [String: [String: Any]] = [:]
            for inset in [false, true] {
                let snapshot = try originalIndentationSnapshot(inset: inset)
                let sourceRecords: [[String: Any]] = snapshot.blocks.map {
                    ["idUTF8": lfHex(Data($0.id.utf8)), "textUTF8": lfHex(Data($0.text.text.utf8)),
                     "absoluteLevel": $0.indentationLevel, "absolutePoints": Double($0.indentationPoints),
                     "childrenUTF8": $0.children.map { lfHex(Data($0.utf8)) }]
                }
                let originalTexts = snapshot.blocks.map { Data($0.text.text.utf8) }
                let data = try PinkhaPDFExport.data(for: snapshot, legacyTags: legacy)
                try PinkhaPDFExport.validateGeneratedStructure(data)
                let filename = "footnote-original-indentation-" + mode + (inset ? "-20-40-reset.pdf" : "-zero-reset.pdf")
                try save(data, name: filename)
                let document = try XCTUnwrap(PDFDocument(data: data))
                XCTAssertEqual(document.pageCount, 1)
                let tags = try taggedSnapshot(data)
                let actual = try XCTUnwrap(tags["actualText"] as? [String]).joined()
                let expected = referenced + "\n1. " + note + "\nילדהערהמקורית\n" + noteGrandchild + "\n" + noteReset + "\n"
                XCTAssertEqual(Data(actual.utf8), Data(expected.utf8))
                var markers: [String: [String: Any]] = [:]
                for token in ["ילדהערהמקורית", noteGrandchild, noteReset] {
                    let current = try originalMarkerWitness(token, in: document)
                    markers[token] = current
                    if inset {
                        let original = try XCTUnwrap(zero[token])
                        let before = try XCTUnwrap(original["bounds"] as? [Double])
                        let after = try XCTUnwrap(current["bounds"] as? [Double])
                        guard before.count == 4, after.count == 4 else { throw PinkhaDocumentExportError.exportFailed }
                        let expectedShift: Double = token == "ילדהערהמקורית" ? -20 : token == noteGrandchild ? -40 : 0
                        XCTAssertEqual(after[0] - before[0], expectedShift, accuracy: 0.05, token)
                        XCTAssertEqual(after[2], before[2], accuracy: 0.05, token)
                        XCTAssertEqual(after[3], before[3], accuracy: 0.05, token)
                    } else {
                        zero[token] = current
                    }
                }
                XCTAssertEqual(snapshot.blocks.map { Data($0.text.text.utf8) }, originalTexts)
                variants.append(["inset": inset, "originalSource": sourceRecords, "file": filename,
                    "bytes": data.count, "sha256": lfSHA(data), "markers": markers, "tags": tags])
            }
            observations.append(["legacy": legacy, "variants": variants, "horizontalTolerance": 0.05,
                "scope": "Original short native PDF source and horizontal20/40/reset0 only; no long-note y/pagination substitution"])
        }
        return observations
    }

    /// One finite reference capture on the unchanged original writer source.
    /// Explicit whole-context compute is confined to this test-only method.
    func testCaptureImmutableOriginalWholeStyledFootnoteOracle() throws {
        guard ProcessInfo.processInfo.environment["PINKHA_CAPTURE_STYLED_FOOTNOTE_ORACLE"] == "20261206" else {
            throw XCTSkip("Original9.5 reference capture requires its separately admitted recorded controller")
        }
        let artifactRoot = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"])
        let target = URL(fileURLWithPath: artifactRoot).appendingPathComponent("whole-styled-footnote-original-oracle.json")
        guard !FileManager.default.fileExists(atPath: target.path) else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let source = sourceText(repetitions: 200)
        XCTAssertEqual(source.utf16.count, 12430)
        XCTAssertEqual(lfSHA(Data(source.utf8)), "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235")
        let ordinary: [(String, PinkhaAuthoringInlineStyle)] = [
            ("bold", [.bold]), ("italic", [.italic]), ("bold-italic", [.bold, .italic]),
            ("underline", [.underline]), ("strike", [.strikethrough])
        ]
        var cases: [(String, NSAttributedString, [(String, CGFloat, CGFloat)])] = [
            ("mixed-sixteen", styledParagraph(repetitions: 200), [
                ("descendant-continuation", 467.28, 721.89),
                ("two-column-note-cell", 221.64, 709)
            ])
        ]
        for (name, styles) in ordinary {
            let value = lfOriginalStyledParagraph(source,
                spans: [.init(range: NSRange(location: 0, length: source.utf16.count), styles: styles)],
                size: 9.5)
            cases.append((name, value, [("original-five-style-control", 487.28, 721.89)]))
        }
        XCTAssertEqual(cases.count, 6)
        var caseBindings: [[String: Any]] = []
        for (name, original, geometries) in cases {
            try Task.checkCancellation()
            XCTAssertEqual(original.length, 12431)
            let defaultSetter = CTTypesetterCreateWithAttributedStringAndOptions(original, nil)
            // This observed result is not fabricated from the expected refusal:
            // a genuine complete-constructor success remains the original path.
            let originalDefaultReturnedNil = defaultSetter == nil
            let options = [kCTTypesetterOptionAllowUnboundedLayout: true] as CFDictionary
            let wholeSetter = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(original, options))
            let frameSetter = CTFramesetterCreateWithTypesetter(wholeSetter)
            var geometryRecords: [[String: Any]] = []
            for (geometryName, width, height) in geometries {
                try Task.checkCancellation()
                var pages: [[String: Any]] = []
                var offset = 0
                while offset < original.length {
                    try Task.checkCancellation()
                    guard pages.count < 32 else { throw PinkhaDocumentExportError.exportFailed }
                    let frame = CTFramesetterCreateFrame(frameSetter, CFRange(location: offset, length: 0),
                        CGPath(rect: CGRect(x: 0, y: 0, width: width, height: height), transform: nil), nil)
                    let visible = CTFrameGetVisibleStringRange(frame)
                    XCTAssertEqual(visible.location, offset)
                    guard visible.location == offset, visible.length > 0,
                          visible.length <= original.length - offset else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let nativeLines = CTFrameGetLines(frame) as! [CTLine]
                    guard !nativeLines.isEmpty else { throw PinkhaDocumentExportError.exportFailed }
                    var origins = [CGPoint](repeating: .zero, count: nativeLines.count)
                    CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
                    var cursor = offset, lineRecords: [[String: Any]] = [], drawLines: [LFOriginalLineDrawing] = []
                    for (index, line) in nativeLines.enumerated() {
                        let range = CTLineGetStringRange(line)
                        guard range.location == cursor, range.length > 0,
                              range.location + range.length <= visible.location + visible.length,
                              origins[index].x.isFinite, origins[index].y.isFinite else {
                            throw PinkhaDocumentExportError.exportFailed
                        }
                        var record = lfLineRecord(line)
                        record["origin"] = [Double(origins[index].x), Double(origins[index].y)]
                        record["originalStrikeOperands"] = lfOriginalStrikeOperands(line, sourceOffset: 0)
                        lineRecords.append(record)
                        drawLines.append(.init(line: line, origin: origins[index], sourceOffset: 0))
                        cursor += range.length
                    }
                    XCTAssertEqual(cursor, visible.location + visible.length)
                    let region = try lfOriginalBitmapRegion(drawLines,
                        frame: CGRect(x: 0, y: 0, width: width, height: height))
                    let raster = try lfOriginalNativeBitmap(drawLines, region: region)
                    XCTAssertGreaterThan(raster.nonWhitePixels, 0, "Every original reference page contains real native ink")
                    let compressed = try (raster.bytes as NSData).compressed(using: .zlib) as Data
                    let restored = try (compressed as NSData).decompressed(using: .zlib) as Data
                    XCTAssertEqual(restored, raster.bytes, "Lossless storage preserves every original RGBA byte")
                    guard restored == raster.bytes else { throw PinkhaDocumentExportError.exportFailed }
                    let filename = "footnote-original-\(name)-\(geometryName)-\(pages.count).rgba.deflate"
                    let url = URL(fileURLWithPath: artifactRoot).appendingPathComponent(filename)
                    guard !FileManager.default.fileExists(atPath: url.path) else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    try save(compressed, name: filename)
                    pages.append([
                        "range": lfRange(visible), "lines": lineRecords,
                        "nativeBitmap": ["file": filename, "compressedBytes": compressed.count,
                            "compressedSHA256": lfSHA(compressed), "rawBytes": raster.bytes.count,
                            "rawSHA256": lfSHA(raster.bytes), "width": raster.width, "height": raster.height,
                            "region": lfRect(region), "scale": 2, "nonWhitePixels": raster.nonWhitePixels,
                            "format": "sRGB/8-bit/premultipliedLast/byteOrder32Big/RGBA",
                            "storage": "Foundation NSData .zlib; raw DEFLATE per installed NSData.h",
                            "roundTripByteExact": true,
                            "scope": "original native CoreText bitmap component; not PDFKit/full-document pagination"]])
                    offset += visible.length
                }
                XCTAssertEqual(offset, original.length)
                let suggested = CTFramesetterSuggestFrameSizeWithConstraints(frameSetter,
                    CFRange(location: 0, length: 0), nil,
                    CGSize(width: width, height: .greatestFiniteMagnitude), nil)
                guard suggested.width.isFinite, suggested.height.isFinite, suggested.height > 0 else {
                    throw PinkhaDocumentExportError.exportFailed
                }
                geometryRecords.append(["name": geometryName, "width": Double(width), "height": Double(height),
                    "sourceUTF16": original.length, "pages": pages,
                    "suggestedSize": [Double(suggested.width), Double(suggested.height)],
                    "originalPlanningHeight": Double(ceil(suggested.height + 5))])
                print("PDF_STYLED_FOOTNOTE_ORACLE case=\(name) width=\(width) height=\(height) pages=\(pages.count) sourceUTF16=\(original.length)")
            }
            let record: [String: Any] = [
                "schema": "pinkha-original-whole-styled-footnote-case/1",
                "name": name, "sourceUTF8": lfHex(Data(original.string.utf8)),
                "defaultTypesetterReturnedNil": originalDefaultReturnedNil,
                "fontSize": 9.5, "paragraphSpacing": 5, "lineSpacing": 1.5,
                "inputStyleRuns": lfInputRuns(original), "geometries": geometryRecords]
            let bytes = try lfJSON(record)
            let filename = "whole-styled-footnote-original-\(name).json"
            let url = URL(fileURLWithPath: artifactRoot).appendingPathComponent(filename)
            guard !FileManager.default.fileExists(atPath: url.path) else { throw PinkhaDocumentExportError.exportFailed }
            try save(bytes, name: filename)
            caseBindings.append(["name": name, "file": filename, "bytes": bytes.count, "sha256": lfSHA(bytes),
                                 "defaultTypesetterReturnedNil": originalDefaultReturnedNil])
        }
        let originalInput = styledParagraph(repetitions: 200)
        XCTAssertEqual(Set(styledSpans(repetitions: 200).map { $0.styles.rawValue }).union([0]).count, 16)
        let indentationControls = try captureOriginalIndentationControls()
        let observation: [String: Any] = [
            "schema": "pinkha-original-whole-styled-footnote-oracle/1",
            "sourceUTF8": lfHex(Data(originalInput.string.utf8)), "sourceUTF16": originalInput.length,
            "fontFactory": lfOriginalFontFactoryRecords(), "cases": caseBindings,
            "testOnlyExplicitComputeOptIn": true, "productionUnboundedLayoutOption": false,
            "productionWriterSHA256": "f73523b57d2cf0e28f5c2a3b180438c54c4ae801c1bf6394da138957398b3d76",
            "pixelScope": "Native original CTLineDraw and original strike operands only; exact full RGBA. Not a PDF renderer or PDFKit replacement.",
            "dynamicFirstNoteReserveQualification": "NOT_ASSERTED",
            "originalShortIndentationControls": indentationControls,
            "fullDocumentRelative40AndReset0PhysicalQualification": "Original short control captured; candidate long-document comparison remains pending",
            "copy804AndColor69": "OPEN"]
        let bytes = try lfJSON(observation)
        try save(bytes, name: "whole-styled-footnote-original-oracle.json")
        print("PDF_STYLED_FOOTNOTE_ORACLE_SHA256 \(lfSHA(bytes))")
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
                    "decoratedSHA256": lfSHA(a.data), "originalControlSHA256": lfSHA(b.data)])
            }
            XCTAssertGreaterThan(changedPixels, 0, "The genuine original writer must actually paint \(name)")
            let artifact = "styled-footnote-short-" + (table ? "table-" : "body-") + mode + "-" + name
            try save(controlData, name: artifact + ".pdf")
            observations.append(["control": name, "changedPixels": changedPixels, "pages": pageRecords])
        }
        try saveDiagnostic(observations, name: "styled-footnote-short-decoration-" + (table ? "table-" : "body-") + mode)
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
        let noteContent = sourceText(repetitions: repetitions) + "\n" +
            (table ? "\n" + tableTail + "\n" : noteGrandchild + "\n")
        let bodyBeforeImage = referenced + "\n" + tail + "\n1. " + note + "\n" + noteContent
        let bodyAfterImage = noteReset + "\n"
        XCTAssertEqual(Data(beforeFigure.utf8), Data(bodyBeforeImage.utf8),
                       "The original Figure follows the complete original footnote content/table")
        XCTAssertEqual(Data(afterFigure.utf8), Data(bodyAfterImage.utf8),
                       "The original Figure precedes the original reset paragraph")
        let expected = bodyBeforeImage + bodyAfterImage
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
            XCTAssertLessThanOrEqual(box.maxX, 54 + (table ? (487.28 - 20) / 2 : 487.28 - 20) + 0.75)
            wordObservations.append(["page": pdf.index(for: page), "bounds": lfRect(box),
                "selectedUTF8": word.string.map { lfHex(Data($0.utf8)) } as Any? ?? NSNull(),
                "exactSourceUTF8": word.string.map { Data($0.utf8) == Data(pointed.utf8) } as Any? ?? NSNull()])
        }
        // This route's source/geometry acceptance does not relabel the separate,
        // immutable strict PDFKit copy method, which still has804 actual failures.
        for token in ["תחילתהערהמקוננת", "סיוםהערהמקוננת", "מראהמקוםמקורי", tail, note, noteReset] {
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
            pages.append(["index": index, "pixelfSHA256": rendered.sha,
                          "redPixels": rendered.red, "imagePixelBounds": rendered.redBox.map { lfRect($0) } as Any? ?? NSNull(),
                          "textUTF8": page.string.map { lfHex(Data($0.utf8)) } as Any? ?? NSNull(),
                          "bounds": lfRect(page.bounds(for: .mediaBox))])
            for annotation in page.annotations {
                XCTAssertTrue(page.bounds(for: .mediaBox).insetBy(dx: -0.01, dy: -0.01).contains(annotation.bounds))
                var record: [String: Any] = ["page": index, "bounds": lfRect(annotation.bounds)]
                if let destination = annotation.destination {
                    links.append((page, annotation, destination))
                    record["destinationPage"] = destination.page.map { pdf.index(for: $0) } ?? -1
                    record["destinationPoint"] = [Double(destination.point.x), Double(destination.point.y)]
                    XCTAssertEqual((page.selection(for: annotation.bounds)?.string ?? "").filter(\.isNumber), "1")
                }
                if let url = annotation.url {
                    externalURLs.append(url.absoluteString); record["urlUTF8"] = lfHex(Data(url.absoluteString.utf8))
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
        let precedingMatches = pdf.findString(table ? tableTail : noteGrandchild, withOptions: [])
        XCTAssertEqual(precedingMatches.count, 1)
        let preceding = try XCTUnwrap(precedingMatches.first)
        let following = try XCTUnwrap(pdf.findString(noteReset, withOptions: []).first)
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
            "page": imageLocation.page, "pixelBounds": lfRect(imageLocation.box),
            "previousMarkerPage": precedingPageIndex, "previousMarkerBounds": lfRect(preceding.bounds(for: precedingPage)),
            "followingResetPage": followingPageIndex, "followingResetBounds": lfRect(following.bounds(for: followingPage)),
            "nativeRasterRowsIncreaseWithUserY": rowsIncreaseWithUserY
        ]

        XCTAssertEqual(externalURLs.map { Data($0.utf8) }, [Data(external.absoluteString.utf8)])
        XCTAssertEqual(links.count, 2)
        var endpointContexts: [(name: String, page: PDFPage, line: CGRect)] = []
        var endpointWitnesses: [[String: Any]] = []
        for (name, token) in [("original-body-reference", "מראהמקוםמקורי"),
                              ("original-root-note", note)] {
            let matches = pdf.findString(token, withOptions: [])
            XCTAssertEqual(matches.count, 1, name)
            let marker = try XCTUnwrap(matches.first)
            XCTAssertEqual(marker.pages.count, 1, name)
            XCTAssertEqual(marker.string.map { Data($0.utf8) }, Data(token.utf8), name)
            let page = try XCTUnwrap(marker.pages.first)
            let box = marker.bounds(for: page)
            let line = try XCTUnwrap(page.selectionForLine(at: CGPoint(x: box.midX, y: box.midY)))
            let lineText = try XCTUnwrap(line.string)
            XCTAssertNotEqual((lineText as NSString).range(of: token, options: .literal).location, NSNotFound, name)
            let lineBox = line.bounds(for: page)
            XCTAssertTrue(lineBox.minX.isFinite && lineBox.minY.isFinite &&
                          lineBox.maxX.isFinite && lineBox.maxY.isFinite && !lineBox.isEmpty, name)
            XCTAssertTrue(lineBox.intersects(box), name)
            endpointContexts.append((name, page, lineBox))
            endpointWitnesses.append(["name": name, "sourceWordUTF8": lfHex(Data(token.utf8)),
                "page": pdf.index(for: page), "wordBounds": lfRect(box),
                "nativeLineBounds": lfRect(lineBox), "nativeLineUTF8": lfHex(Data(lineText.utf8))])
        }
        var reciprocalEdges: [[Int]] = [], endpointNames: [String] = []
        for (index, item) in links.enumerated() {
            let (page, annotation, destination) = item
            let targets = links.enumerated().filter {
                $0.offset != index && $0.element.1 !== annotation &&
                $0.element.0 === destination.page &&
                $0.element.1.bounds.insetBy(dx: -0.5, dy: -0.5).contains(destination.point)
            }
            XCTAssertEqual(targets.count, 1)
            let matched = try XCTUnwrap(targets.first)
            let target = matched.element
            XCTAssertFalse(annotation === target.1, "A note link cannot satisfy reciprocity by pointing to itself")
            XCTAssertTrue(target.2.page === page)
            XCTAssertTrue(annotation.bounds.insetBy(dx: -0.5, dy: -0.5).contains(target.2.point))
            reciprocalEdges.append([index, matched.offset])
            let identities = endpointContexts.filter { $0.page === page && $0.line.intersects(annotation.bounds) }
            XCTAssertEqual(identities.count, 1, "Each original numeric annotation belongs to one genuine source-marker line")
            endpointNames.append(try XCTUnwrap(identities.first).name)
        }
        XCTAssertEqual(reciprocalEdges, [[0, 1], [1, 0]], "Exactly one directed edge each way between the two distinct original annotations")
        XCTAssertEqual(Set(endpointNames), Set(["original-body-reference", "original-root-note"]))
        let longIndentation: [[String: Any]]
        if repetitions == 200 {
            longIndentation = try verifyOriginalLongFootnoteHorizontalPlacement(pdf, table: table)
        } else { longIndentation = [] }
        let signature: [String: Any] = ["tags": tags, "pages": pages, "annotations": annotations,
            "imagePlacement": imagePlacement, "reciprocalEdges": reciprocalEdges, "endpointWitnesses": endpointWitnesses,
            "originalHorizontalPlacement": longIndentation,
            "pointedWords": wordObservations, "expectedSourceUTF8": lfHex(Data(expected.utf8)),
            "copyGate": "Separate original strict804 failure remains open; this route does not normalize"]
        let signatureData = try lfJSON(signature)
        try save(signatureData, name: artifact + "-fidelity.json")
        print("PDF_LONG_STYLED_FOOTNOTE route=\(table ? "note-table" : "note-descendant") repetitions=\(repetitions) pages=\(pdf.pageCount) words=\(words.count) imageRedPixels=\(redTotal) reciprocalLinks=\(links.count) signature=\(lfSHA(signatureData))")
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
        return (lfSHA(bytes), red, redBox)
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
        try save(lfJSON(value), name: name + ".json")
    }
}
private func lfSHA(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
private func lfHex(_ data: Data) -> String { data.map { String(format: "%02x", $0) }.joined() }
private func lfRect(_ value: CGRect) -> [Double] {
    [Double(value.minX), Double(value.minY), Double(value.width), Double(value.height)]
}
private func lfJSON(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
private func lfGlyphRect(_ value: CGRect) -> [String: Any] {
    if value.isNull { return ["null": true] }
    if value.isInfinite { return ["infinite": true] }
    return ["x": Double(value.origin.x), "y": Double(value.origin.y),
            "width": Double(value.width), "height": Double(value.height)]
}

private func lfParagraphStyle(footnote: Bool) -> CTParagraphStyle {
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

private func lfOriginalParagraph(_ text: String, size: CGFloat) -> NSAttributedString {
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
    let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    let base = CTFontCreateWithName("Helvetica" as CFString, size, nil)
    let traits: CTFontSymbolicTraits = []
    let font = CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
    let style = lfParagraphStyle(footnote: size == 9.5)
    let value = NSMutableAttributedString(string: text,
        attributes: [fontKey: font, paragraphKey: style, colorKey: CGColor(gray: 0, alpha: 1)])
    // Matches the production writer's separate original terminator attributes.
    value.append(NSAttributedString(string: "\n", attributes: [fontKey: font, paragraphKey: style]))
    return value
}


private func lfOriginalFont(size: CGFloat, styles: PinkhaAuthoringInlineStyle) -> CTFont {
    // Exact unchanged original writer factory, including its nil-copy fallback.
    let base = CTFontCreateWithName((styles.contains(.code) ? "Menlo" : "Helvetica") as CFString, size, nil)
    var traits: CTFontSymbolicTraits = []
    if styles.contains(.bold) { traits.insert(.boldTrait) }
    if styles.contains(.italic) { traits.insert(.italicTrait) }
    return CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
}

private func lfOriginalStyledParagraph(_ text: String, spans: [PinkhaAuthoringSpan],
                                       size: CGFloat) -> NSAttributedString {
    let value = NSMutableAttributedString(attributedString: lfOriginalParagraph(text, size: size))
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    for span in spans {
        // Deliberately disjoint original spans. No test copy of the production
        // overlapping-style sweep generates its own expected output.
        value.addAttribute(fontKey, value: lfOriginalFont(size: size, styles: span.styles), range: span.range)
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

private func lfFontRecord(_ font: CTFont) -> [String: Any] {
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

private func lfOriginalFontFactoryRecords() -> [[String: Any]] {
    let styles: [PinkhaAuthoringInlineStyle] = [[], [.bold], [.italic], [.bold, .italic]]
    return styles.map { style in
        let font = lfOriginalFont(size: 9.5, styles: style)
        return ["sourceStyleBits": style.rawValue, "font": lfFontRecord(font)]
    }
}

private func lfInputRuns(_ text: NSAttributedString) -> [[String: Any]] {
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
            "sourceUTF8": lfHex(Data((text.string as NSString).substring(with: range).utf8)),
            "font": lfFontRecord(font),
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

private func lfLineRecord(_ line: CTLine) -> [String: Any] {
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
            "range": lfRange(CTRunGetStringRange(run)), "status": CTRunGetStatus(run).rawValue,
            "font": CTFontCopyPostScriptName(font) as String, "fontSize": Double(CTFontGetSize(font)),
            "nativeFont": lfFontRecord(font),
            "underlineStyle": (attributes[NSAttributedString.Key.underlineStyle] as? NSNumber) as Any? ?? NSNull(),
            "strikethroughStyle": (attributes[NSAttributedString.Key.strikethroughStyle] as? NSNumber) as Any? ?? NSNull(),
            "glyphs": glyphs.map(Int.init), "indices": indices,
            "positions": positions.map { [Double($0.x), Double($0.y)] },
            "advances": advances.map { [Double($0.width), Double($0.height)] },
            "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)]
        ]
    }
    return ["range": lfRange(CTLineGetStringRange(line)), "glyphCount": CTLineGetGlyphCount(line),
            "width": width, "ascent": Double(ascent), "descent": Double(descent), "leading": Double(leading),
            "trailingWhitespaceWidth": CTLineGetTrailingWhitespaceWidth(line),
            "glyphBounds": lfGlyphRect(CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])),
            "runs": runs]
}


private func lfRange(_ value: CFRange) -> [Int] { [value.location, value.length] }

private func lfOffsetLineRecord(_ line: CTLine, offset: Int) throws -> [String: Any] {
    var record = lfLineRecord(line)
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


private struct LFOriginalLineDrawing {
    let line: CTLine
    let origin: CGPoint
    let sourceOffset: Int
}

/// Same native operands as the original writer's unchanged strike branch.
/// These are recorded independently from its bounded layout input.
private func lfOriginalStrikeOperands(_ line: CTLine, sourceOffset: Int) -> [[String: Any]] {
    var values: [[String: Any]] = []
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        let attributes = CTRunGetAttributes(run) as NSDictionary
        let struck = (attributes[NSAttributedString.Key.strikethroughStyle] as? NSNumber)?.intValue ?? 0
        guard struck != 0, CTRunGetGlyphCount(run) > 0 else { continue }
        var ascent: CGFloat = 0, descent: CGFloat = 0
        let width = CGFloat(CTRunGetTypographicBounds(run, CFRange(location: 0, length: 0), &ascent, &descent, nil))
        let range = CTRunGetStringRange(run)
        let start = CTLineGetOffsetForStringIndex(line, range.location, nil)
        let end = CTLineGetOffsetForStringIndex(line, range.location + range.length, nil)
        values.append(["range": [range.location + sourceOffset, range.length],
            "start": Double(start), "end": Double(end), "typographicWidth": Double(width),
            "ascent": Double(ascent), "descent": Double(descent),
            "relativeStrokeX": Double(min(start, end)), "relativeStrokeY": Double(ascent * 0.35),
            "lineWidth": 0.6, "gray": 0, "alpha": 1])
    }
    return values
}

/// The immutable whole-context frame defines this region before a candidate
/// exists. Preserve every glyph/decor overhang plus the declared fixed1pt edge.
private func lfOriginalBitmapRegion(_ lines: [LFOriginalLineDrawing], frame: CGRect) throws -> CGRect {
    var bounds = frame
    for drawing in lines {
        guard drawing.origin.x.isFinite, drawing.origin.y.isFinite else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let glyph = CTLineGetBoundsWithOptions(drawing.line, .useGlyphPathBounds)
        if !glyph.isNull, !glyph.isEmpty {
            guard glyph.minX.isFinite, glyph.minY.isFinite, glyph.maxX.isFinite, glyph.maxY.isFinite else {
                throw PinkhaDocumentExportError.exportFailed
            }
            bounds = bounds.union(glyph.offsetBy(dx: drawing.origin.x, dy: drawing.origin.y))
        }
        for run in CTLineGetGlyphRuns(drawing.line) as! [CTRun] {
            let attributes = CTRunGetAttributes(run) as NSDictionary
            let underline = (attributes[NSAttributedString.Key.underlineStyle] as? NSNumber)?.intValue ?? 0
            guard underline != 0, CTRunGetGlyphCount(run) > 0 else { continue }
            let rawFont = try XCTUnwrap(attributes[kCTFontAttributeName] as AnyObject?)
            guard CFGetTypeID(rawFont) == CTFontGetTypeID() else { throw PinkhaDocumentExportError.exportFailed }
            let font = rawFont as! CTFont
            let position = CTFontGetUnderlinePosition(font), thickness = CTFontGetUnderlineThickness(font)
            guard position.isFinite, thickness.isFinite, thickness > 0 else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var ascent: CGFloat = 0, descent: CGFloat = 0
            let width = CGFloat(CTRunGetTypographicBounds(run, CFRange(location: 0, length: 0), &ascent, &descent, nil))
            let range = CTRunGetStringRange(run)
            let start = CTLineGetOffsetForStringIndex(drawing.line, range.location, nil)
            let end = CTLineGetOffsetForStringIndex(drawing.line, range.location + range.length, nil)
            bounds = bounds.union(CGRect(x: drawing.origin.x + min(start, end),
                y: drawing.origin.y + position - thickness, width: max(width, abs(end - start)),
                height: thickness * 2))
        }
        for operation in lfOriginalStrikeOperands(drawing.line, sourceOffset: drawing.sourceOffset) {
            guard let x = operation["relativeStrokeX"] as? Double,
                  let y = operation["relativeStrokeY"] as? Double,
                  let width = operation["typographicWidth"] as? Double,
                  [x, y, width].allSatisfy(\.isFinite), width >= 0 else {
                throw PinkhaDocumentExportError.exportFailed
            }
            bounds = bounds.union(CGRect(x: drawing.origin.x + CGFloat(x) - 0.3,
                y: drawing.origin.y + CGFloat(y) - 0.3, width: CGFloat(width) + 0.6, height: 0.6))
        }
    }
    guard bounds.minX.isFinite, bounds.minY.isFinite, bounds.maxX.isFinite, bounds.maxY.isFinite else {
        throw PinkhaDocumentExportError.exportFailed
    }
    let left = floor(bounds.minX - 1), bottom = floor(bounds.minY - 1)
    return CGRect(x: left, y: bottom, width: ceil(bounds.maxX + 1) - left,
                  height: ceil(bounds.maxY + 1) - bottom)
}

/// A reference bitmap of original public CoreText operations. It does not
/// create PDF data, change the product renderer or replace source glyphs.
private func lfOriginalNativeBitmap(_ lines: [LFOriginalLineDrawing], region: CGRect)
    throws -> (bytes: Data, width: Int, height: Int, nonWhitePixels: Int) {
    let scale: CGFloat = 2
    let width = Int(ceil(region.width * scale)), height = Int(ceil(region.height * scale))
    guard region.minX.isFinite, region.minY.isFinite, width > 0, height > 0,
          width <= 2048, height <= 2048 else { throw PinkhaDocumentExportError.exportFailed }
    let space = try XCTUnwrap(CGColorSpace(name: CGColorSpace.sRGB))
    let context = try XCTUnwrap(CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
        bytesPerRow: width * 4, space: space,
        bitmapInfo: CGBitmapInfo.byteOrder32Big.rawValue | CGImageAlphaInfo.premultipliedLast.rawValue))
    context.setFillColor(CGColor(srgbRed: 1, green: 1, blue: 1, alpha: 1))
    context.fill(CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height)))
    context.scaleBy(x: scale, y: scale)
    context.translateBy(x: -region.minX, y: -region.minY)
    context.setFillColor(CGColor(gray: 0, alpha: 1))
    context.textMatrix = .identity
    for drawing in lines {
        try Task.checkCancellation()
        context.textPosition = drawing.origin
        CTLineDraw(drawing.line, context)
        for operation in lfOriginalStrikeOperands(drawing.line, sourceOffset: drawing.sourceOffset) {
            guard let x = operation["relativeStrokeX"] as? Double,
                  let y = operation["relativeStrokeY"] as? Double,
                  let width = operation["typographicWidth"] as? Double else {
                throw PinkhaDocumentExportError.exportFailed
            }
            context.setStrokeColor(CGColor(gray: 0, alpha: 1))
            context.setLineWidth(0.6)
            context.move(to: CGPoint(x: drawing.origin.x + CGFloat(x), y: drawing.origin.y + CGFloat(y)))
            context.addLine(to: CGPoint(x: drawing.origin.x + CGFloat(x + width), y: drawing.origin.y + CGFloat(y)))
            context.strokePath()
        }
    }
    let bytes = Data(bytes: try XCTUnwrap(context.data), count: width * height * 4)
    var nonWhite = 0
    for index in stride(from: 0, to: bytes.count, by: 4) {
        if bytes[index] != 255 || bytes[index + 1] != 255 || bytes[index + 2] != 255 || bytes[index + 3] != 255 {
            nonWhite += 1
        }
    }
    return (bytes, width, height, nonWhite)
}


private let lfOriginalFootnoteOracleSHA256 = "ed0d532e4290c8d2afc801a52054d56ced68b1b6700efb2c130e3b452317a504"

private func lfFootnoteOracleDirectory() -> URL {
    var root = URL(fileURLWithPath: #filePath)
    for _ in 0..<5 { root.deleteLastPathComponent() }
    return root.appendingPathComponent("docs/validation/20261206-next-pdf-long-styled-footnote")
}

private func lfReadOriginalFootnoteOracle() throws -> [String: Any] {
    let bytes = try Data(contentsOf: lfFootnoteOracleDirectory()
        .appendingPathComponent("whole-styled-footnote-original-oracle.json"))
    XCTAssertEqual(lfSHA(bytes), lfOriginalFootnoteOracleSHA256)
    guard lfSHA(bytes) == lfOriginalFootnoteOracleSHA256 else { throw PinkhaDocumentExportError.exportFailed }
    let value = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes) as? [String: Any])
    XCTAssertEqual(value["schema"] as? String, "pinkha-original-whole-styled-footnote-oracle/1")
    XCTAssertEqual(value["productionUnboundedLayoutOption"] as? Bool, false)
    XCTAssertEqual(value["testOnlyExplicitComputeOptIn"] as? Bool, true)
    return value
}

private func lfReadBoundOriginalArtifact(_ binding: [String: Any]) throws -> Data {
    let name = try XCTUnwrap(binding["file"] as? String)
    let size = try XCTUnwrap(binding["bytes"] as? Int)
    let hash = try XCTUnwrap(binding["sha256"] as? String)
    guard name == URL(fileURLWithPath: name).lastPathComponent, !name.contains(".."),
          size > 0, size <= 64 * 1024 * 1024 else { throw PinkhaDocumentExportError.exportFailed }
    let bytes = try Data(contentsOf: lfFootnoteOracleDirectory().appendingPathComponent(name))
    XCTAssertEqual(bytes.count, size); XCTAssertEqual(lfSHA(bytes), hash)
    guard bytes.count == size, lfSHA(bytes) == hash else { throw PinkhaDocumentExportError.exportFailed }
    return bytes
}

private func lfNativePageWitness(_ page: PinkhaPDFExport.NativeParagraphPageTrace,
                                 original: NSAttributedString, sourceIndexAdjustment: Int = 0,
                                 expectsBounded: Bool)
    throws -> (records: [[String: Any]], drawings: [LFOriginalLineDrawing]) {
    var records: [[String: Any]] = [], drawings: [LFOriginalLineDrawing] = []
    for drawing in page.frames {
        if expectsBounded { XCTAssertLessThanOrEqual(drawing.text.length, 4096) }
        guard drawing.sourceOffset >= 0, drawing.sourceOffset <= original.length,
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
            let offset = drawing.sourceOffset + sourceIndexAdjustment
            let origin = CGPoint(x: box.minX + origins[index].x, y: box.minY + origins[index].y)
            var record = try lfOffsetLineRecord(lines[index], offset: offset)
            record["originalStrikeOperands"] = lfOriginalStrikeOperands(lines[index], sourceOffset: offset)
            record["origin"] = [Double(origin.x), Double(origin.y)]
            records.append(record)
            drawings.append(.init(line: lines[index], origin: origin, sourceOffset: offset))
        }
    }
    return (records, drawings)
}

private func lfCompareOriginalLines(_ actual: [[String: Any]], _ expected: [[String: Any]], label: String) throws {
    XCTAssertEqual(actual.count, expected.count, label)
    guard actual.count == expected.count else { throw PinkhaDocumentExportError.exportFailed }
    for index in actual.indices {
        var a = actual[index], b = expected[index]
        let originA = try XCTUnwrap(a.removeValue(forKey: "origin") as? [Double])
        let originB = try XCTUnwrap(b.removeValue(forKey: "origin") as? [Double])
        guard originA.count == 2, originB.count == 2 else { throw PinkhaDocumentExportError.exportFailed }
        XCTAssertEqual(lfSHA(try lfJSON(a)), lfSHA(try lfJSON(b)), "\(label) complete native glyph/run/font/index/strike record \(index)")
        for coordinate in 0..<2 {
            XCTAssertTrue(originA[coordinate].isFinite && originB[coordinate].isFinite)
            XCTAssertEqual(originA[coordinate], originB[coordinate], accuracy: 0.000001,
                           "\(label) original absolute origin \(index)/\(coordinate)")
        }
    }
}

private func lfSaveCandidateObservation(_ bytes: Data, name: String) throws {
    let root = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"])
    let url = URL(fileURLWithPath: root).appendingPathComponent(name)
    guard !FileManager.default.fileExists(atPath: url.path) else { throw PinkhaDocumentExportError.exportFailed }
    try bytes.write(to: url, options: .atomic)
}

private func lfCompareOriginalFootnoteCase(_ name: String, original: NSAttributedString,
                                          spacing: CGFloat) throws -> [String: Any] {
    let oracle = try lfReadOriginalFootnoteOracle()
    let bindings = try XCTUnwrap(oracle["cases"] as? [[String: Any]])
    let selected = bindings.filter { $0["name"] as? String == name }
    XCTAssertEqual(selected.count, 1)
    let record = try XCTUnwrap(JSONSerialization.jsonObject(with:
        lfReadBoundOriginalArtifact(try XCTUnwrap(selected.first))) as? [String: Any])
    XCTAssertEqual(record["name"] as? String, name)
    XCTAssertEqual(record["fontSize"] as? Double, 9.5)
    XCTAssertEqual(record["paragraphSpacing"] as? Double, 5)
    XCTAssertEqual(record["lineSpacing"] as? Double, 1.5)
    XCTAssertEqual(record["sourceUTF8"] as? String, lfHex(Data(original.string.utf8)))
    XCTAssertEqual(try lfJSON(lfInputRuns(original)), try lfJSON(XCTUnwrap(record["inputStyleRuns"])))
    XCTAssertEqual(try lfJSON(lfOriginalFontFactoryRecords()), try lfJSON(XCTUnwrap(oracle["fontFactory"])))
    XCTAssertEqual(spacing, 5)
    let defaultNil = CTTypesetterCreateWithAttributedStringAndOptions(original, nil) == nil
    XCTAssertEqual(defaultNil, record["defaultTypesetterReturnedNil"] as? Bool)
    let geometries = try XCTUnwrap(record["geometries"] as? [[String: Any]])
    XCTAssertEqual(geometries.count, name == "mixed-sixteen" ? 2 : 1)
    var geometryObservations: [[String: Any]] = []
    for (geometryIndex, geometry) in geometries.enumerated() {
        let width = CGFloat(try XCTUnwrap(geometry["width"] as? Double))
        let height = CGFloat(try XCTUnwrap(geometry["height"] as? Double))
        XCTAssertEqual(width, name == "mixed-sixteen" ? (geometryIndex == 0 ? 467.28 : 221.64) : 487.28)
        XCTAssertEqual(height, name == "mixed-sixteen" && geometryIndex == 1 ? 709 : 721.89)
        let pages = try XCTUnwrap(geometry["pages"] as? [[String: Any]])
        let expectedHeight = try XCTUnwrap(geometry["originalPlanningHeight"] as? Double)
        let actual = try PinkhaPDFExport.nativeParagraphPages(original, width: width, height: height, paragraphSpacing: spacing)
        XCTAssertEqual(actual.boundedParagraphs, defaultNil ? 1 : 0)
        XCTAssertEqual(Double(actual.measuredHeight), expectedHeight)
        XCTAssertEqual(actual.pages.count, pages.count)
        var cursor = 0, observations: [[String: Any]] = []
        for (pageIndex, page) in actual.pages.enumerated() {
            guard pageIndex < pages.count else { throw PinkhaDocumentExportError.exportFailed }
            let expected = pages[pageIndex]
            XCTAssertEqual(lfRange(page.range), try XCTUnwrap(expected["range"] as? [Int]))
            XCTAssertEqual(page.range.location, cursor)
            cursor += page.range.length
            let witness = try lfNativePageWitness(page, original: original, expectsBounded: defaultNil)
            try lfCompareOriginalLines(witness.records, try XCTUnwrap(expected["lines"] as? [[String: Any]]),
                label: "original9.5-\(name)-\(geometryIndex)-\(pageIndex)")
            let bitmap = try XCTUnwrap(expected["nativeBitmap"] as? [String: Any])
            let regionValues = try XCTUnwrap(bitmap["region"] as? [Double])
            guard regionValues.count == 4, regionValues.allSatisfy(\.isFinite),
                  regionValues[2] > 0, regionValues[3] > 0 else { throw PinkhaDocumentExportError.exportFailed }
            let region = CGRect(x: regionValues[0], y: regionValues[1], width: regionValues[2], height: regionValues[3])
            let compressed = try lfReadBoundOriginalArtifact([
                "file": try XCTUnwrap(bitmap["file"]),
                "bytes": try XCTUnwrap(bitmap["compressedBytes"]),
                "sha256": try XCTUnwrap(bitmap["compressedSHA256"])])
            let originalPixels = try (compressed as NSData).decompressed(using: .zlib) as Data
            XCTAssertEqual(originalPixels.count, try XCTUnwrap(bitmap["rawBytes"] as? Int))
            XCTAssertEqual(lfSHA(originalPixels), try XCTUnwrap(bitmap["rawSHA256"] as? String))
            let painted = try lfOriginalNativeBitmap(witness.drawings, region: region)
            XCTAssertEqual(painted.width, try XCTUnwrap(bitmap["width"] as? Int))
            XCTAssertEqual(painted.height, try XCTUnwrap(bitmap["height"] as? Int))
            XCTAssertGreaterThan(try XCTUnwrap(bitmap["nonWhitePixels"] as? Int), 0)
            let changed = zip(painted.bytes, originalPixels).reduce(0) { $0 + ($1.0 == $1.1 ? 0 : 1) }
            XCTAssertEqual(painted.bytes.count, originalPixels.count)
            XCTAssertEqual(changed, 0, "Every original native RGBA byte remains exact")
            XCTAssertEqual(painted.bytes, originalPixels, "No threshold, normalization, geometry fitting or byte omission")
            let candidateCompressed = try (painted.bytes as NSData).compressed(using: .zlib) as Data
            XCTAssertEqual(try (candidateCompressed as NSData).decompressed(using: .zlib) as Data, painted.bytes)
            let filename = "footnote-candidate-\(name)-\(geometryIndex)-\(pageIndex).rgba.deflate"
            try lfSaveCandidateObservation(candidateCompressed, name: filename)
            observations.append(["range": lfRange(page.range), "usedHeight": Double(page.usedHeight),
                "lines": witness.records, "bitmapRegionFromOriginal": regionValues,
                "actualBitmapFile": filename, "actualCompressedSHA256": lfSHA(candidateCompressed),
                "actualRawSHA256": lfSHA(painted.bytes), "originalRawSHA256": lfSHA(originalPixels),
                "changedRGBABytes": changed, "pixelTolerance": 0, "scope": "native component, not PDFKit or complete PDF parity"])
        }
        XCTAssertEqual(cursor, original.length)

        let last = try XCTUnwrap(pages.last)
        let range = try XCTUnwrap(last["range"] as? [Int])
        guard range.count == 2, range[0] >= 0, range[1] > 0, range[0] + range[1] == original.length else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let following = lfOriginalParagraph("פסקתבקרהמקוריתאחרי", size: 9.5)
        let tail = NSMutableAttributedString(attributedString:
            original.attributedSubstring(from: NSRange(location: range[0], length: range[1])))
        tail.append(following)
        _ = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(tail, nil))
        let originalControl = try PinkhaPDFExport.nativeParagraphPages(tail, width: width, height: height, paragraphSpacing: spacing)
        XCTAssertEqual(originalControl.boundedParagraphs, 0)
        let combined = NSMutableAttributedString(attributedString: original)
        combined.append(following)
        let combinedActual = try PinkhaPDFExport.nativeParagraphPages(combined, width: width, height: height, paragraphSpacing: spacing)
        XCTAssertEqual(combinedActual.boundedParagraphs, defaultNil ? 1 : 0)
        let standalone = try PinkhaPDFExport.nativeParagraphPages(following, width: width, height: height, paragraphSpacing: spacing)
        XCTAssertEqual(standalone.boundedParagraphs, 0)
        XCTAssertEqual(Double(combinedActual.measuredHeight), expectedHeight + Double(standalone.measuredHeight))
        let finalPages = Array(combinedActual.pages.dropFirst(actual.pages.count - 1))
        XCTAssertEqual(finalPages.count, originalControl.pages.count)
        var finalWitnesses: [[String: Any]] = []
        for (index, page) in finalPages.enumerated() {
            guard index < originalControl.pages.count else { throw PinkhaDocumentExportError.exportFailed }
            let control = originalControl.pages[index]
            XCTAssertEqual(page.range.location - range[0], control.range.location)
            XCTAssertEqual(page.range.length, control.range.length)
            XCTAssertEqual(page.usedHeight, control.usedHeight)
            let a = try lfNativePageWitness(page, original: combined, expectsBounded: defaultNil)
            let b = try lfNativePageWitness(control, original: tail, sourceIndexAdjustment: range[0], expectsBounded: false)
            try lfCompareOriginalLines(a.records, b.records, label: "whole-final-tail9.5-\(name)-\(index)")
            finalWitnesses.append(["actualRange": lfRange(page.range), "controlRange": lfRange(control.range),
                                   "usedHeight": Double(page.usedHeight), "actualLines": a.records, "originalControlLines": b.records])
        }
        geometryObservations.append(["width": Double(width), "height": Double(height),
            "originalPlanningHeight": expectedHeight, "actualPlanningHeight": Double(actual.measuredHeight),
            "pages": observations, "originalFinalTailControl": finalWitnesses])
    }
    let observation: [String: Any] = ["name": name, "originalOracleSHA256": lfOriginalFootnoteOracleSHA256,
        "originalDefaultNil": defaultNil, "geometries": geometryObservations,
        "productionUnboundedLayoutOption": false, "copy804AndColor69": "OPEN"]
    try lfSaveCandidateObservation(lfJSON(observation), name: "footnote-candidate-original-comparison-\(name).json")
    return ["name": name, "originalOracleSHA256": lfOriginalFootnoteOracleSHA256,
            "originalDefaultNil": defaultNil, "geometryCount": geometries.count,
            "nativeGlyphAndBitmapComparison": "assertions recorded in dedicated case artifact"]
}

#endif
