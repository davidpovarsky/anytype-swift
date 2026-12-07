import Foundation
import XCTest
@testable import PinkhaKit
#if canImport(PDFKit) && canImport(CoreGraphics)
import PDFKit
import CoreGraphics
import CoreText
import CryptoKit

/// Additive component evidence for the genuine generated note-root path. The
/// original two full-document methods and every older negative remain separate.
final class PinkhaPDFNumberedRootContextTests: XCTestCase {
    func testCaptureImmutableOriginalNumberedRootOracle() throws {
        guard ProcessInfo.processInfo.environment["PINKHA_CAPTURE_NUMBERED_ROOT_ORACLE"] == "20261206" else {
            throw XCTSkip("Requires a separately admitted original-writer reference capture")
        }
        let writer = try Data(contentsOf: nrcPackageRoot().appendingPathComponent(
            "Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift"))
        let originalFixture = try Data(contentsOf: URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent().appendingPathComponent("PinkhaPDFLongNumberedRootFootnoteTests.swift"))
        XCTAssertEqual(nrcSHA(writer), nrcOriginalWriterSHA)
        XCTAssertEqual(nrcSHA(originalFixture), nrcOriginalDocumentFixtureSHA)
        guard nrcSHA(writer) == nrcOriginalWriterSHA,
              nrcSHA(originalFixture) == nrcOriginalDocumentFixtureSHA else {
            throw PinkhaDocumentExportError.exportFailed
        }
        XCTAssertEqual(nrcSource(200).utf16.count, 12430)
        XCTAssertEqual(nrcSHA(Data(nrcSource(200).utf8)), nrcOriginalSourceSHA)
        var bindings: [[String: Any]] = []
        for number in [1, 12] {
            for list in [false, true] {
                try Task.checkCancellation()
                let input = try nrcOriginalRoot(number: number, listNumber: list ? 7 : nil)
                try nrcVerifyOriginalInput(input)
                let before = try nrcJSON(nrcInputRuns(input.text))
                let defaultNil = CTTypesetterCreateWithAttributedStringAndOptions(input.text, nil) == nil
                // This finite TEST-ONLY original whole context is never used by
                // the product, the candidate comparison or the negative cases.
                let options = [kCTTypesetterOptionAllowUnboundedLayout: true] as CFDictionary
                let typesetter = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(input.text, options))
                let setter = CTFramesetterCreateWithTypesetter(typesetter)
                var geometries: [[String: Any]] = []
                for geometry in nrcGeometries {
                    geometries.append(try nrcCaptureGeometry(input, setter: setter, geometry: geometry))
                }
                XCTAssertEqual(try nrcJSON(nrcInputRuns(input.text)), before)
                let record: [String: Any] = [
                    "schema": "pinkha-original-numbered-root-case/1", "name": input.name,
                    "noteNumber": number, "listNumber": input.listNumber as Any? ?? NSNull(),
                    "sourceUTF8": nrcHex(Data(input.text.string.utf8)), "sourceUTF16": input.text.length,
                    "sourceBlockUTF8": nrcHex(Data(input.block.text.text.utf8)),
                    "originalListPrefixWidth": Double(input.listWidth),
                    "originalCombinedPrefixWidth": Double(input.headIndent),
                    "inputRuns": nrcInputRuns(input.text), "defaultTypesetterReturnedNil": defaultNil,
                    "geometries": geometries]
                let bytes = try nrcJSON(record), file = "numbered-root-original-\(input.name).json"
                try nrcSave(bytes, name: file)
                bindings.append(["name": input.name, "file": file, "bytes": bytes.count,
                    "sha256": nrcSHA(bytes), "defaultTypesetterReturnedNil": defaultNil])
            }
        }
        XCTAssertEqual(bindings.count, 4)
        let manifest: [String: Any] = [
            "schema": "pinkha-original-numbered-root-oracle/1", "cases": bindings,
            "originalWriterSHA256": nrcOriginalWriterSHA,
            "originalDocumentFixtureSHA256": nrcOriginalDocumentFixtureSHA,
            "originalSourceSHA256": nrcOriginalSourceSHA,
            "testOnlyExplicitWholeContextOption": true, "productionUnboundedLayoutOption": false,
            "absoluteOriginTolerance": 0.000001, "RGBAByteTolerance": 0,
            "paragraphProfile": ["fontSize": 9.5, "paragraphSpacing": 5, "lineSpacing": 1.5],
            "secondGeometryScope": "Constant-height component, not the dynamic first-note/full-page sequence",
            "copy804": "OPEN", "color69": "OPEN", "fullPDFPaintingAndApp": "NOT_ASSERTED"]
        let bytes = try nrcJSON(manifest)
        try nrcSave(bytes, name: "numbered-root-original-oracle.json")
        print("PDF_NUMBERED_ROOT_ORACLE_SHA256 \(nrcSHA(bytes))")
    }

    func testBoundedGeneratedRootsMatchImmutableOriginalContextAndPainting() throws {
        let oracle = try nrcReadOracle()
        let bindings = try XCTUnwrap(oracle["cases"] as? [[String: Any]])
        XCTAssertEqual(bindings.count, 4)
        var names: [String] = []
        for number in [1, 12] {
            for list in [false, true] {
                let input = try nrcOriginalRoot(number: number, listNumber: list ? 7 : nil)
                try nrcVerifyOriginalInput(input)
                names.append(input.name)
                let matches = bindings.filter { $0["name"] as? String == input.name }
                XCTAssertEqual(matches.count, 1)
                let original = try XCTUnwrap(JSONSerialization.jsonObject(with:
                    nrcReadArtifact(try XCTUnwrap(matches.first))) as? [String: Any])
                XCTAssertEqual(original["schema"] as? String, "pinkha-original-numbered-root-case/1")
                XCTAssertEqual(original["name"] as? String, input.name)
                XCTAssertEqual(original["noteNumber"] as? Int, input.number)
                XCTAssertEqual(original["listNumber"] as? Int, input.listNumber)
                XCTAssertEqual(original["sourceUTF8"] as? String, nrcHex(Data(input.text.string.utf8)))
                XCTAssertEqual(original["sourceUTF16"] as? Int, input.text.length)
                XCTAssertEqual(original["sourceBlockUTF8"] as? String, nrcHex(Data(input.block.text.text.utf8)))
                XCTAssertEqual(try nrcJSON(XCTUnwrap(original["inputRuns"])), try nrcJSON(nrcInputRuns(input.text)))
                XCTAssertEqual(original["originalListPrefixWidth"] as? Double, Double(input.listWidth))
                XCTAssertEqual(original["originalCombinedPrefixWidth"] as? Double, Double(input.headIndent))
                let defaultNil = CTTypesetterCreateWithAttributedStringAndOptions(input.text, nil) == nil
                XCTAssertEqual(original["defaultTypesetterReturnedNil"] as? Bool, defaultNil)
                let geometries = try XCTUnwrap(original["geometries"] as? [[String: Any]])
                XCTAssertEqual(geometries.count, nrcGeometries.count)
                guard geometries.count == nrcGeometries.count else { throw PinkhaDocumentExportError.exportFailed }
                var observations: [[String: Any]] = []
                for index in geometries.indices {
                    observations.append(try nrcCompareGeometry(input, original: geometries[index],
                        geometry: nrcGeometries[index], defaultNil: defaultNil))
                }
                try nrcSave(nrcJSON(["name": input.name, "oracleSHA256": nrcOriginalOracleSHA,
                    "geometries": observations, "copy804": "OPEN", "color69": "OPEN",
                    "dynamicFirstNoteReserveAndFullPDFPainting": "NOT_ASSERTED"]),
                    name: "numbered-root-candidate-\(input.name).json")
            }
        }
        XCTAssertEqual(Set(bindings.compactMap { $0["name"] as? String }), Set(names))
    }

    func testUnprovedGeneratedRootPrefixesAndContinuationContextsRemainExcluded() throws {
        let cases = try nrcNegativeInputs()
        XCTAssertEqual(cases.count, 25)
        XCTAssertEqual(Set(cases.map { $0.0 }).count, cases.count)
        var observations: [[String: Any]] = [], refused = 0, complete = 0
        for (name, input) in cases {
            try Task.checkCancellation()
            XCTAssertGreaterThan(input.length, 4096, name)
            let before = try nrcJSON(nrcInputRuns(input))
            let bytes = Data(input.string.utf8)
            let defaultNil = CTTypesetterCreateWithAttributedStringAndOptions(input, nil) == nil
            var disposition: String
            do {
                let actual = try PinkhaPDFExport.nativeParagraphPages(input, width: 487.28,
                    height: 721.89, paragraphSpacing: 5)
                XCTAssertFalse(defaultNil, "\(name): a refused unproved context cannot use the new bounded route")
                XCTAssertEqual(actual.boundedParagraphs, 0, name)
                var cursor = 0
                for page in actual.pages {
                    XCTAssertEqual(page.range.location, cursor, name)
                    XCTAssertGreaterThan(page.range.length, 0, name)
                    cursor += page.range.length
                }
                XCTAssertEqual(cursor, input.length, name)
                complete += 1; disposition = "original-whole-default-success"
            } catch let error as PinkhaDocumentExportError {
                guard case .unsupportedBlock = error else { throw error }
                XCTAssertTrue(defaultNil, "\(name): keep the observed original complete-constructor result")
                refused += 1; disposition = "original-unsupportedBlock"
            }
            XCTAssertEqual(Data(input.string.utf8), bytes, name)
            XCTAssertEqual(try nrcJSON(nrcInputRuns(input)), before, name)
            observations.append(["name": name, "sourceUTF8": nrcHex(bytes),
                "inputRuns": nrcInputRuns(input), "defaultTypesetterReturnedNil": defaultNil,
                "disposition": disposition])
        }
        XCTAssertEqual(refused + complete, cases.count)
        try nrcSave(nrcJSON(["schema": "pinkha-numbered-root-negative-contexts/1", "cases": observations,
            "refused": refused, "originalWholeSuccess": complete, "boundedAcceptancePermitted": false,
            "allOlder26AndStyled25Controls": "Unchanged separate fixtures"]),
            name: "numbered-root-negative-contexts.json")
    }
}

private let nrcOriginalWriterSHA = "fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79"
private let nrcOriginalDocumentFixtureSHA = "68d2dfe689139678fb49cb97115206ffecea8fd24bb1567214aac93f64688abc"
private let nrcOriginalSourceSHA = "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235"
private let nrcOriginalOracleSHA = "70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402"
private let nrcFontKey = NSAttributedString.Key(kCTFontAttributeName as String)
private let nrcParagraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
private let nrcColorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
private let nrcDestinationKey = NSAttributedString.Key("PinkhaPDFDestination")
private let nrcTargetKey = NSAttributedString.Key("PinkhaPDFTarget")
private let nrcIndentKey = NSAttributedString.Key("PinkhaPDFIndentation")
private let nrcRTLKey = NSAttributedString.Key("PinkhaPDFRightToLeft")

private struct NRCGeometry: Sendable {
    let name: String
    let width: CGFloat
    let height: CGFloat
}
private let nrcGeometries: [NRCGeometry] = [
    .init(name: "whole-page", width: 487.28, height: 721.89),
    .init(name: "constant-note-cap", width: 487.28, height: 324.8505)
]
private struct NRCOriginalRoot {
    let number: Int
    let listNumber: Int?
    let block: PinkhaAuthoringBlock
    let text: NSAttributedString
    let listWidth: CGFloat
    let headIndent: CGFloat
    var name: String { "note\(number)-" + (listNumber.map { "list\($0)" } ?? "plain") }
}

private func nrcSource(_ repetitions: Int) -> String {
    "תחילתהערהמקוננת " + String(repeating:
        "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. ", count: repetitions) + "סיוםהערהמקוננת"
}

/// Test-only transcription of the ORIGINAL attributed → render prefix →
/// alignListContinuations path, pinned to fa657. It does not call, copy or infer
/// the candidate admission/window algorithm. Every source block is original.
private func nrcOriginalRoot(number: Int, listNumber: Int?, source: String? = nil) throws -> NRCOriginalRoot {
    let uuid = try XCTUnwrap(UUID(uuidString: String(format: "00000000-0000-0000-0000-%012d", number)))
    let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document", id: uuid)
    let block = try PinkhaAuthoringBlock(id: "numbered-root-note-\(number)",
        text: PinkhaSemanticText(text: source ?? nrcSource(200)),
        style: listNumber.map { .numbered($0) } ?? .paragraph,
        direction: .rightToLeft, footnoteAnchor: anchor)
    let font = nrcOriginalFont(size: 9.5, styles: [])
    let paragraph = nrcStyle()
    let prefix = listNumber.map { "\($0). " } ?? ""
    let first = NSMutableAttributedString(string: prefix + block.text.text,
        attributes: [nrcFontKey: font, nrcParagraphKey: paragraph, nrcColorKey: CGColor(gray: 0, alpha: 1)])
    // Exact separate original terminator; no synthetic foreground color.
    first.append(NSAttributedString(string: "\n", attributes: [nrcFontKey: font, nrcParagraphKey: paragraph]))
    first.addAttributes([nrcIndentKey: block.exportIndentation(relativeTo: block).points,
        nrcRTLKey: block.direction.isRightToLeft(locale: Locale(identifier: "he"))],
        range: NSRange(location: 0, length: first.length))
    let listWidth = nrcAlignListContinuations(first, block: block, prefixLength: prefix.utf16.count)
    var attributes = first.attributes(at: 0, effectiveRange: nil)
    attributes[.link] = nil
    let notePrefix = "\(number). "
    let text = NSMutableAttributedString(string: notePrefix, attributes: attributes)
    text.addAttributes([nrcDestinationKey: "pinkha-footnote-\(number)",
        nrcTargetKey: "pinkha-footnote-reference-\(number)"],
        range: NSRange(location: 0, length: String(number).utf16.count))
    text.append(first)
    let head = nrcAlignListContinuations(text, block: block,
        prefixLength: notePrefix.utf16.count + prefix.utf16.count)
    return .init(number: number, listNumber: listNumber, block: block,
        text: NSAttributedString(attributedString: text), listWidth: listWidth, headIndent: head)
}

private func nrcAlignListContinuations(_ text: NSMutableAttributedString,
                                     block: PinkhaAuthoringBlock, prefixLength: Int) -> CGFloat {
    switch block.style {
    case .numbered: break
    default: return 0
    }
    let prefix = text.attributedSubstring(from: NSRange(location: 0, length: prefixLength))
    let width = CGFloat(CTLineGetTypographicBounds(CTLineCreateWithAttributedString(prefix), nil, nil, nil))
    let source = text.string as NSString
    var start = 0
    while start < source.length {
        var end = 0
        source.getParagraphStart(nil, end: &end, contentsEnd: nil, for: NSRange(location: start, length: 0))
        guard end > start else { break }
        text.addAttribute(nrcParagraphKey,
            value: nrcStyle(first: start == 0 ? 0 : width, head: width),
            range: NSRange(location: start, length: end - start))
        start = end
    }
    return width
}

private func nrcVerifyOriginalInput(_ input: NRCOriginalRoot) throws {
    XCTAssertTrue([1, 12].contains(input.number))
    XCTAssertTrue(input.listNumber == nil || input.listNumber == 7)
    let expected = "\(input.number). " + (input.listNumber.map { "\($0). " } ?? "") + nrcSource(200) + "\n"
    XCTAssertEqual(Data(input.text.string.utf8), Data(expected.utf8))
    XCTAssertEqual(input.text.length, 12431 + String(input.number).utf16.count + 2 + (input.listNumber == nil ? 0 : 3))
    let digits = NSRange(location: 0, length: String(input.number).utf16.count)
    var destinationRange = NSRange(), targetRange = NSRange()
    XCTAssertEqual(input.text.attribute(nrcDestinationKey, at: 0, effectiveRange: &destinationRange) as? String,
        "pinkha-footnote-\(input.number)")
    XCTAssertEqual(input.text.attribute(nrcTargetKey, at: 0, effectiveRange: &targetRange) as? String,
        "pinkha-footnote-reference-\(input.number)")
    XCTAssertEqual(destinationRange, digits); XCTAssertEqual(targetRange, digits)
    input.text.enumerateAttributes(in: NSRange(location: 0, length: input.text.length), options: []) { values, range, _ in
        if range.location >= digits.length {
            XCTAssertNil(values[nrcDestinationKey]); XCTAssertNil(values[nrcTargetKey])
        }
    }
    let raw = try XCTUnwrap(input.text.attribute(nrcParagraphKey, at: 0, effectiveRange: nil) as AnyObject?)
    guard CFGetTypeID(raw) == CTParagraphStyleGetTypeID() else { throw PinkhaDocumentExportError.exportFailed }
    let style = raw as! CTParagraphStyle
    var first: CGFloat = .nan, head: CGFloat = .nan
    XCTAssertTrue(CTParagraphStyleGetValueForSpecifier(style, .firstLineHeadIndent, MemoryLayout<CGFloat>.size, &first))
    XCTAssertTrue(CTParagraphStyleGetValueForSpecifier(style, .headIndent, MemoryLayout<CGFloat>.size, &head))
    XCTAssertEqual(first, 0); XCTAssertEqual(head, input.headIndent)
    if input.listNumber == nil { XCTAssertEqual(head, 0); XCTAssertEqual(input.listWidth, 0) }
    else { XCTAssertGreaterThan(head, 0); XCTAssertGreaterThan(input.listWidth, 0) }
    XCTAssertTrue(CFEqual(style, nrcStyle(head: input.headIndent)))
}

private func nrcStyle(first: CGFloat = 0, head: CGFloat = 0,
                      before: CGFloat? = nil) -> CTParagraphStyle {
    var direction = CTWritingDirection.rightToLeft, alignment = CTTextAlignment.right
    var spacing: CGFloat = 5, lineSpacing: CGFloat = 1.5, tail: CGFloat = 0
    var headValue = head, firstValue = first, beforeValue = before ?? 0
    return withUnsafePointer(to: &direction) { directionPtr in
        withUnsafePointer(to: &alignment) { alignmentPtr in
            withUnsafePointer(to: &spacing) { spacingPtr in
                withUnsafePointer(to: &lineSpacing) { linePtr in
                    withUnsafePointer(to: &headValue) { headPtr in
                        withUnsafePointer(to: &tail) { tailPtr in
                            withUnsafePointer(to: &firstValue) { firstPtr in
                                withUnsafePointer(to: &beforeValue) { beforePtr in
                                    var settings = [
                                        CTParagraphStyleSetting(spec: .baseWritingDirection, valueSize: MemoryLayout<CTWritingDirection>.size, value: directionPtr),
                                        CTParagraphStyleSetting(spec: .alignment, valueSize: MemoryLayout<CTTextAlignment>.size, value: alignmentPtr),
                                        CTParagraphStyleSetting(spec: .paragraphSpacing, valueSize: MemoryLayout<CGFloat>.size, value: spacingPtr),
                                        CTParagraphStyleSetting(spec: .lineSpacingAdjustment, valueSize: MemoryLayout<CGFloat>.size, value: linePtr),
                                        CTParagraphStyleSetting(spec: .headIndent, valueSize: MemoryLayout<CGFloat>.size, value: headPtr),
                                        CTParagraphStyleSetting(spec: .tailIndent, valueSize: MemoryLayout<CGFloat>.size, value: tailPtr),
                                        CTParagraphStyleSetting(spec: .firstLineHeadIndent, valueSize: MemoryLayout<CGFloat>.size, value: firstPtr)
                                    ]
                                    if before != nil {
                                        settings.append(CTParagraphStyleSetting(spec: .paragraphSpacingBefore,
                                            valueSize: MemoryLayout<CGFloat>.size, value: beforePtr))
                                    }
                                    return CTParagraphStyleCreate(settings, settings.count)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

private func nrcStyleRecord(_ style: CTParagraphStyle) -> [String: Any] {
    var record: [String: Any] = [:]
    var direction = CTWritingDirection.natural, alignment = CTTextAlignment.natural
    let directionRead = CTParagraphStyleGetValueForSpecifier(style, .baseWritingDirection,
        MemoryLayout<CTWritingDirection>.size, &direction)
    let alignmentRead = CTParagraphStyleGetValueForSpecifier(style, .alignment,
        MemoryLayout<CTTextAlignment>.size, &alignment)
    if directionRead { record["baseWritingDirection"] = Int(direction.rawValue) }
    else { record["baseWritingDirection"] = NSNull() }
    if alignmentRead { record["alignment"] = Int(alignment.rawValue) }
    else { record["alignment"] = NSNull() }
    let fields: [(String, CTParagraphStyleSpecifier)] = [
        ("paragraphSpacing", .paragraphSpacing), ("lineSpacingAdjustment", .lineSpacingAdjustment),
        ("headIndent", .headIndent), ("tailIndent", .tailIndent), ("firstLineHeadIndent", .firstLineHeadIndent),
        ("paragraphSpacingBefore", .paragraphSpacingBefore), ("defaultTabInterval", .defaultTabInterval)
    ]
    for (name, specifier) in fields {
        var value: CGFloat = .nan
        let present = CTParagraphStyleGetValueForSpecifier(style, specifier, MemoryLayout<CGFloat>.size, &value)
        if present && value.isFinite { record[name] = Double(value) }
        else { record[name] = NSNull() }
    }
    return record
}

private func nrcInputRuns(_ text: NSAttributedString) -> [[String: Any]] {
    var records: [[String: Any]] = []
    text.enumerateAttributes(in: NSRange(location: 0, length: text.length), options: []) { values, range, _ in
        let font = values[nrcFontKey] as! CTFont, paragraph = values[nrcParagraphKey] as! CTParagraphStyle
        let colorValue = values[nrcColorKey] as AnyObject?
        let color: CGColor?
        if let colorValue, CFGetTypeID(colorValue) == CGColor.typeID { color = (colorValue as! CGColor) }
        else { color = nil }
        records.append(["range": [range.location, range.length],
            "sourceUTF8": nrcHex(Data((text.string as NSString).substring(with: range).utf8)),
            "font": nrcFontRecord(font), "paragraph": nrcStyleRecord(paragraph),
            "destination": values[nrcDestinationKey] as Any? ?? NSNull(),
            "target": values[nrcTargetKey] as Any? ?? NSNull(),
            "indentation": values[nrcIndentKey] as Any? ?? NSNull(),
            "RTL": values[nrcRTLKey] as Any? ?? NSNull(),
            "externalLink": (values[.link] as? URL)?.absoluteString as Any? ?? NSNull(),
            "foregroundComponents": color?.components?.map(Double.init) as Any? ?? NSNull(),
            "attributeKeys": values.keys.map(\.rawValue).sorted()])
    }
    return records
}

private func nrcCaptureGeometry(_ input: NRCOriginalRoot, setter: CTFramesetter,
                                geometry: NRCGeometry) throws -> [String: Any] {
    let box = CGRect(x: 0, y: 0, width: geometry.width, height: geometry.height)
    var pages: [[String: Any]] = [], offset = 0
    while offset < input.text.length {
        try Task.checkCancellation()
        guard pages.count < 32 else { throw PinkhaDocumentExportError.exportFailed }
        let frame = CTFramesetterCreateFrame(setter, CFRange(location: offset, length: 0),
            CGPath(rect: box, transform: nil), nil)
        let visible = CTFrameGetVisibleStringRange(frame)
        guard visible.location == offset, visible.length > 0,
              visible.length <= input.text.length - offset else { throw PinkhaDocumentExportError.exportFailed }
        let lines = CTFrameGetLines(frame) as! [CTLine]
        guard !lines.isEmpty else { throw PinkhaDocumentExportError.exportFailed }
        var origins = [CGPoint](repeating: .zero, count: lines.count)
        CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
        var cursor = offset, records: [[String: Any]] = [], drawings: [NRCOriginalLineDrawing] = []
        for (index, line) in lines.enumerated() {
            let range = CTLineGetStringRange(line)
            guard range.location == cursor, range.length > 0,
                  range.location + range.length <= offset + visible.length,
                  origins[index].x.isFinite, origins[index].y.isFinite else {
                throw PinkhaDocumentExportError.exportFailed
            }
            var record = nrcLineRecord(line)
            record["origin"] = [Double(origins[index].x), Double(origins[index].y)]
            record["originalStrikeOperands"] = nrcOriginalStrikeOperands(line, sourceOffset: 0)
            records.append(record)
            drawings.append(.init(line: line, origin: origins[index], sourceOffset: 0))
            cursor += range.length
        }
        XCTAssertEqual(cursor, offset + visible.length)
        let region = try nrcOriginalBitmapRegion(drawings, frame: box)
        let bitmap = try nrcOriginalNativeBitmap(drawings, region: region)
        XCTAssertGreaterThan(bitmap.nonWhitePixels, 0, "Every original reference page has native ink")
        let compressed = try (bitmap.bytes as NSData).compressed(using: .zlib) as Data
        let restored = try (compressed as NSData).decompressed(using: .zlib) as Data
        XCTAssertEqual(restored, bitmap.bytes)
        guard restored == bitmap.bytes else { throw PinkhaDocumentExportError.exportFailed }
        let name = "numbered-root-original-\(input.name)-\(geometry.name)-\(pages.count).rgba.deflate"
        try nrcSave(compressed, name: name)
        pages.append(["range": nrcRange(visible), "lines": records,
            "nativeBitmap": ["file": name, "bytes": compressed.count, "sha256": nrcSHA(compressed),
                "rawBytes": bitmap.bytes.count, "rawSHA256": nrcSHA(bitmap.bytes),
                "width": bitmap.width, "height": bitmap.height, "region": nrcRect(region),
                "nonWhitePixels": bitmap.nonWhitePixels, "scale": 2,
                "format": "sRGB/8-bit/premultipliedLast/byteOrder32Big/RGBA",
                "storage": "Foundation NSData .zlib; raw DEFLATE per installed NSData.h",
                "roundTripByteExact": true]])
        offset += visible.length
    }
    XCTAssertEqual(offset, input.text.length)
    XCTAssertGreaterThan(pages.count, 1, "The reference must observe actual page continuation")
    let suggested = CTFramesetterSuggestFrameSizeWithConstraints(setter,
        CFRange(location: 0, length: 0), nil,
        CGSize(width: geometry.width, height: .greatestFiniteMagnitude), nil)
    guard suggested.width.isFinite, suggested.height.isFinite, suggested.height > 0 else {
        throw PinkhaDocumentExportError.exportFailed
    }
    let tail = try nrcCaptureOriginalTail(input, geometry: geometry, last: XCTUnwrap(pages.last))
    print("PDF_NUMBERED_ROOT_ORACLE case=\(input.name) geometry=\(geometry.name) pages=\(pages.count) sourceUTF16=\(input.text.length)")
    return ["name": geometry.name, "width": Double(geometry.width), "height": Double(geometry.height),
        "pages": pages, "suggestedSize": [Double(suggested.width), Double(suggested.height)],
        "originalPlanningHeight": Double(ceil(suggested.height + 5)), "originalCompleteTail": tail]
}

private struct NRCPageWitness {
    let records: [[String: Any]]
    let drawings: [NRCOriginalLineDrawing]
    let contexts: [[String: Any]]
}

private func nrcPageWitness(_ page: PinkhaPDFExport.NativeParagraphPageTrace,
                            original: NSAttributedString, rootLength: Int,
                            rootHeadIndent: CGFloat, bounded: Bool, indexAdjustment: Int = 0) throws -> NRCPageWitness {
    var records: [[String: Any]] = [], drawings: [NRCOriginalLineDrawing] = [], contexts: [[String: Any]] = []
    var cursor = page.range.location + indexAdjustment
    for drawing in page.frames {
        guard drawing.sourceOffset >= 0, drawing.sourceOffset <= original.length,
              drawing.text.length <= original.length - drawing.sourceOffset else {
            throw PinkhaDocumentExportError.exportFailed
        }
        if bounded && drawing.sourceOffset < rootLength { XCTAssertLessThanOrEqual(drawing.text.length, 4096) }
        let sourceRange = NSRange(location: drawing.sourceOffset, length: drawing.text.length)
        let expected = NSMutableAttributedString(attributedString: original.attributedSubstring(from: sourceRange))
        let continuation = bounded && rootHeadIndent > 0 && drawing.sourceOffset > 0 && drawing.sourceOffset < rootLength
        if continuation {
            expected.addAttribute(nrcParagraphKey, value: nrcStyle(first: rootHeadIndent, head: rootHeadIndent),
                range: NSRange(location: 0, length: expected.length))
        }
        XCTAssertEqual(Data(drawing.text.string.utf8), Data(expected.string.utf8))
        XCTAssertTrue(drawing.text.isEqual(to: expected),
            "Only the prescribed temporary continuation first-line style may differ; all other native attributes stay exact")
        let lines = CTFrameGetLines(drawing.frame) as! [CTLine]
        guard drawing.lineCount > 0, drawing.lineCount <= lines.count else { throw PinkhaDocumentExportError.exportFailed }
        var origins = [CGPoint](repeating: .zero, count: drawing.lineCount)
        CTFrameGetLineOrigins(drawing.frame, CFRange(location: 0, length: drawing.lineCount), &origins)
        let box = CTFrameGetPath(drawing.frame).boundingBox
        for index in 0..<drawing.lineCount {
            let offset = drawing.sourceOffset + indexAdjustment
            let range = CTLineGetStringRange(lines[index])
            guard range.location + offset == cursor, range.length > 0 else { throw PinkhaDocumentExportError.exportFailed }
            let origin = CGPoint(x: box.minX + origins[index].x, y: box.minY + origins[index].y)
            guard origin.x.isFinite, origin.y.isFinite else { throw PinkhaDocumentExportError.exportFailed }
            var record = try nrcOffsetLineRecord(lines[index], offset: offset)
            record["origin"] = [Double(origin.x), Double(origin.y)]
            record["originalStrikeOperands"] = nrcOriginalStrikeOperands(lines[index], sourceOffset: offset)
            records.append(record)
            drawings.append(.init(line: lines[index], origin: origin, sourceOffset: offset))
            cursor += range.length
        }
        contexts.append(["sourceRange": [drawing.sourceOffset + indexAdjustment, drawing.text.length],
            "lineCount": drawing.lineCount, "nativeFrameLineCount": lines.count,
            "temporaryContinuationFirstLine": continuation, "inputRuns": nrcInputRuns(drawing.text)])
    }
    XCTAssertEqual(cursor, page.range.location + page.range.length + indexAdjustment)
    return .init(records: records, drawings: drawings, contexts: contexts)
}

private func nrcCompareLines(_ actual: [[String: Any]], _ expected: [[String: Any]], label: String) throws {
    XCTAssertEqual(actual.count, expected.count, label)
    guard actual.count == expected.count else { throw PinkhaDocumentExportError.exportFailed }
    for index in actual.indices {
        var a = actual[index], b = expected[index]
        let originA = try XCTUnwrap(a.removeValue(forKey: "origin") as? [Double])
        let originB = try XCTUnwrap(b.removeValue(forKey: "origin") as? [Double])
        guard originA.count == 2, originB.count == 2 else { throw PinkhaDocumentExportError.exportFailed }
        XCTAssertEqual(try nrcJSON(a), try nrcJSON(b), "\(label) complete native record \(index)")
        for coordinate in 0..<2 {
            XCTAssertTrue(originA[coordinate].isFinite && originB[coordinate].isFinite)
            XCTAssertEqual(originA[coordinate], originB[coordinate], accuracy: 0.000001,
                "\(label) absolute original origin \(index)/\(coordinate)")
        }
    }
}

private func nrcFollowingParagraph() -> NSAttributedString {
    let font = nrcOriginalFont(size: 9.5, styles: []), style = nrcStyle()
    let value = NSMutableAttributedString(string: "פסקתבקרהמקוריתאחרי",
        attributes: [nrcFontKey: font, nrcParagraphKey: style, nrcColorKey: CGColor(gray: 0, alpha: 1)])
    value.append(NSAttributedString(string: "\n", attributes: [nrcFontKey: font, nrcParagraphKey: style]))
    value.addAttributes([nrcIndentKey: 0, nrcRTLKey: true], range: NSRange(location: 0, length: value.length))
    return value
}

private func nrcOriginalTail(_ input: NRCOriginalRoot, range: [Int]) throws -> NSAttributedString {
    guard range.count == 2, range[0] > 0, range[1] > 0, range[0] + range[1] == input.text.length else {
        throw PinkhaDocumentExportError.exportFailed
    }
    let tail = NSMutableAttributedString(attributedString: input.text.attributedSubstring(
        from: NSRange(location: range[0], length: range[1])))
    if input.listNumber != nil {
        // A standalone original native continuation begins in the already
        // measured content column. Its entire page must first match the
        // immutable whole-context page before it can serve as a spacing oracle.
        tail.addAttribute(nrcParagraphKey, value: nrcStyle(first: input.headIndent, head: input.headIndent),
            range: NSRange(location: 0, length: tail.length))
    }
    return tail
}

private func nrcCaptureOriginalTail(_ input: NRCOriginalRoot, geometry: NRCGeometry,
                                   last: [String: Any]) throws -> [String: Any] {
    let range = try XCTUnwrap(last["range"] as? [Int])
    let tail = try nrcOriginalTail(input, range: range)
    XCTAssertLessThanOrEqual(tail.length, 4096)
    _ = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(tail, nil))
    let original = try PinkhaPDFExport.nativeParagraphPages(tail,
        width: geometry.width, height: geometry.height, paragraphSpacing: 5)
    XCTAssertEqual(original.boundedParagraphs, 0)
    XCTAssertEqual(original.pages.count, 1)
    let page = try XCTUnwrap(original.pages.first)
    XCTAssertEqual(page.range.location, 0); XCTAssertEqual(page.range.length, tail.length)
    let witness = try nrcPageWitness(page, original: tail, rootLength: 0,
        rootHeadIndent: 0, bounded: false, indexAdjustment: range[0])
    try nrcCompareLines(witness.records, try XCTUnwrap(last["lines"] as? [[String: Any]]),
        label: "original-complete-final-tail-\(input.name)-\(geometry.name)")
    let following = nrcFollowingParagraph()
    let combined = NSMutableAttributedString(attributedString: tail)
    combined.append(following)
    _ = try XCTUnwrap(CTTypesetterCreateWithAttributedStringAndOptions(combined, nil))
    let complete = try PinkhaPDFExport.nativeParagraphPages(combined,
        width: geometry.width, height: geometry.height, paragraphSpacing: 5)
    let standalone = try PinkhaPDFExport.nativeParagraphPages(following,
        width: geometry.width, height: geometry.height, paragraphSpacing: 5)
    XCTAssertEqual(complete.boundedParagraphs, 0); XCTAssertEqual(standalone.boundedParagraphs, 0)
    var pages: [[String: Any]] = []
    for controlPage in complete.pages {
        let control = try nrcPageWitness(controlPage, original: combined, rootLength: 0,
            rootHeadIndent: 0, bounded: false, indexAdjustment: range[0])
        pages.append(["range": [controlPage.range.location + range[0], controlPage.range.length],
            "usedHeight": Double(controlPage.usedHeight), "lines": control.records, "contexts": control.contexts])
    }
    return ["range": range, "sourceUTF8": nrcHex(Data(combined.string.utf8)),
        "tailOnlyUsedHeight": Double(page.usedHeight), "tailOnlyLines": witness.records,
        "tailOnlyMeasuredHeight": Double(original.measuredHeight),
        "withFollowingMeasuredHeight": Double(complete.measuredHeight),
        "standaloneFollowingMeasuredHeight": Double(standalone.measuredHeight),
        "withFollowingPages": pages, "defaultWholeConstructorsAccepted": true,
        "tailOnlyNativeLinesComparedToWholeReference": true]
}

private func nrcCompareGeometry(_ input: NRCOriginalRoot, original: [String: Any],
                                geometry: NRCGeometry, defaultNil: Bool) throws -> [String: Any] {
    XCTAssertEqual(original["name"] as? String, geometry.name)
    XCTAssertEqual(original["width"] as? Double, Double(geometry.width))
    XCTAssertEqual(original["height"] as? Double, Double(geometry.height))
    let pages = try XCTUnwrap(original["pages"] as? [[String: Any]])
    let expectedHeight = try XCTUnwrap(original["originalPlanningHeight"] as? Double)
    let before = try nrcJSON(nrcInputRuns(input.text))
    let actual = try PinkhaPDFExport.nativeParagraphPages(input.text,
        width: geometry.width, height: geometry.height, paragraphSpacing: 5)
    XCTAssertEqual(actual.boundedParagraphs, defaultNil ? 1 : 0)
    XCTAssertEqual(Double(actual.measuredHeight), expectedHeight)
    XCTAssertEqual(actual.pages.count, pages.count)
    guard actual.pages.count == pages.count else { throw PinkhaDocumentExportError.exportFailed }
    var cursor = 0, contexts = 0, resumed = 0, artificial = 0, observations: [[String: Any]] = []
    for (index, page) in actual.pages.enumerated() {
        XCTAssertEqual(nrcRange(page.range), try XCTUnwrap(pages[index]["range"] as? [Int]))
        XCTAssertEqual(page.range.location, cursor)
        cursor += page.range.length
        let witness = try nrcPageWitness(page, original: input.text, rootLength: input.text.length,
            rootHeadIndent: input.headIndent, bounded: defaultNil)
        try nrcCompareLines(witness.records, try XCTUnwrap(pages[index]["lines"] as? [[String: Any]]),
            label: "numbered-root-\(input.name)-\(geometry.name)-\(index)")
        contexts += page.frames.count
        if defaultNil { resumed += page.frames.filter { $0.sourceOffset > 0 }.count }
        if defaultNil { artificial += max(0, page.frames.count - 1) }
        let bitmap = try XCTUnwrap(pages[index]["nativeBitmap"] as? [String: Any])
        let regionValues = try XCTUnwrap(bitmap["region"] as? [Double])
        guard regionValues.count == 4, regionValues.allSatisfy(\.isFinite),
              regionValues[2] > 0, regionValues[3] > 0 else { throw PinkhaDocumentExportError.exportFailed }
        let region = CGRect(x: regionValues[0], y: regionValues[1], width: regionValues[2], height: regionValues[3])
        let compressed = try nrcReadArtifact(bitmap)
        let originalPixels = try (compressed as NSData).decompressed(using: .zlib) as Data
        XCTAssertEqual(originalPixels.count, try XCTUnwrap(bitmap["rawBytes"] as? Int))
        XCTAssertEqual(nrcSHA(originalPixels), try XCTUnwrap(bitmap["rawSHA256"] as? String))
        XCTAssertGreaterThan(try XCTUnwrap(bitmap["nonWhitePixels"] as? Int), 0)
        let painted = try nrcOriginalNativeBitmap(witness.drawings, region: region)
        XCTAssertEqual(painted.width, try XCTUnwrap(bitmap["width"] as? Int))
        XCTAssertEqual(painted.height, try XCTUnwrap(bitmap["height"] as? Int))
        XCTAssertEqual(painted.bytes.count, originalPixels.count)
        let changed = zip(painted.bytes, originalPixels).reduce(0) { $0 + ($1.0 == $1.1 ? 0 : 1) }
        XCTAssertEqual(changed, 0); XCTAssertEqual(painted.bytes, originalPixels)
        let candidateCompressed = try (painted.bytes as NSData).compressed(using: .zlib) as Data
        XCTAssertEqual(try (candidateCompressed as NSData).decompressed(using: .zlib) as Data, painted.bytes)
        let file = "numbered-root-candidate-\(input.name)-\(geometry.name)-\(index).rgba.deflate"
        try nrcSave(candidateCompressed, name: file)
        observations.append(["range": nrcRange(page.range), "usedHeight": Double(page.usedHeight),
            "lines": witness.records, "contexts": witness.contexts, "originalRegion": regionValues,
            "candidateBitmap": ["file": file, "bytes": candidateCompressed.count, "sha256": nrcSHA(candidateCompressed),
                "rawBytes": painted.bytes.count, "rawSHA256": nrcSHA(painted.bytes)],
            "originalRawSHA256": try XCTUnwrap(bitmap["rawSHA256"]), "changedRGBABytes": changed])
    }
    XCTAssertEqual(cursor, input.text.length)
    if defaultNil {
        XCTAssertGreaterThan(resumed, 0, "Observe actual later source windows, including physical-page resumes")
        if geometry.name == "whole-page" {
            XCTAssertGreaterThan(artificial, 0, "The original long page must actually exercise an artificial context boundary")
        }
    }
    let tail = try XCTUnwrap(original["originalCompleteTail"] as? [String: Any])
    XCTAssertEqual(Double(try XCTUnwrap(actual.pages.last).usedHeight),
        try XCTUnwrap(tail["tailOnlyUsedHeight"] as? Double))
    let range = try XCTUnwrap(tail["range"] as? [Int])
    guard range.count == 2, range[0] + range[1] == input.text.length else { throw PinkhaDocumentExportError.exportFailed }
    let combined = NSMutableAttributedString(attributedString: input.text)
    combined.append(nrcFollowingParagraph())
    let combinedActual = try PinkhaPDFExport.nativeParagraphPages(combined,
        width: geometry.width, height: geometry.height, paragraphSpacing: 5)
    XCTAssertEqual(combinedActual.boundedParagraphs, defaultNil ? 1 : 0)
    XCTAssertEqual(Double(combinedActual.measuredHeight),
        expectedHeight + (try XCTUnwrap(tail["standaloneFollowingMeasuredHeight"] as? Double)))
    let finalActual = Array(combinedActual.pages.dropFirst(actual.pages.count - 1))
    let finalExpected = try XCTUnwrap(tail["withFollowingPages"] as? [[String: Any]])
    XCTAssertEqual(finalActual.count, finalExpected.count)
    guard finalActual.count == finalExpected.count else { throw PinkhaDocumentExportError.exportFailed }
    var spacingObservations: [[String: Any]] = []
    for index in finalActual.indices {
        let page = finalActual[index]
        XCTAssertEqual(nrcRange(page.range), try XCTUnwrap(finalExpected[index]["range"] as? [Int]))
        XCTAssertEqual(Double(page.usedHeight), try XCTUnwrap(finalExpected[index]["usedHeight"] as? Double))
        let witness = try nrcPageWitness(page, original: combined, rootLength: input.text.length,
            rootHeadIndent: input.headIndent, bounded: defaultNil)
        try nrcCompareLines(witness.records, try XCTUnwrap(finalExpected[index]["lines"] as? [[String: Any]]),
            label: "numbered-root-final-spacing-\(input.name)-\(geometry.name)-\(index)")
        spacingObservations.append(["range": nrcRange(page.range), "usedHeight": Double(page.usedHeight),
            "lines": witness.records, "contexts": witness.contexts])
    }
    XCTAssertEqual(try nrcJSON(nrcInputRuns(input.text)), before)
    return ["name": geometry.name, "width": Double(geometry.width), "height": Double(geometry.height),
        "originalPlanningHeight": expectedHeight, "actualPlanningHeight": Double(actual.measuredHeight),
        "contextCount": contexts, "laterContextCount": resumed, "artificialBoundaryCount": artificial,
        "pages": observations, "originalCompleteTailComparison": spacingObservations,
        "absoluteOriginTolerance": 0.000001, "RGBAByteTolerance": 0]
}

private func nrcNegativeInputs() throws -> [(String, NSAttributedString)] {
    let plain = try nrcOriginalRoot(number: 1, listNumber: nil)
    let list = try nrcOriginalRoot(number: 1, listNumber: 7)
    let digit = NSRange(location: 0, length: 1)
    var cases: [(String, NSAttributedString)] = []
    func change(_ name: String, _ input: NSAttributedString,
                _ operation: (NSMutableAttributedString) -> Void) {
        let value = NSMutableAttributedString(attributedString: input)
        operation(value)
        cases.append((name, NSAttributedString(attributedString: value)))
    }
    change("missing-destination", plain.text) { $0.removeAttribute(nrcDestinationKey, range: digit) }
    change("missing-target", plain.text) { $0.removeAttribute(nrcTargetKey, range: digit) }
    change("mismatching-destination-number", plain.text) {
        $0.addAttribute(nrcDestinationKey, value: "pinkha-footnote-2", range: digit)
    }
    change("crossed-reference-target", plain.text) {
        $0.addAttribute(nrcTargetKey, value: "pinkha-footnote-reference-2", range: digit)
    }
    change("destination-extends-into-period", plain.text) {
        $0.addAttribute(nrcDestinationKey, value: "pinkha-footnote-1", range: NSRange(location: 0, length: 2))
    }
    change("target-extends-into-period", plain.text) {
        $0.addAttribute(nrcTargetKey, value: "pinkha-footnote-reference-1", range: NSRange(location: 0, length: 2))
    }
    change("second-reciprocal-marker-in-source", plain.text) {
        $0.addAttributes([nrcDestinationKey: "pinkha-footnote-1", nrcTargetKey: "pinkha-footnote-reference-1"],
            range: NSRange(location: 3, length: 1))
    }
    change("nonstring-destination", plain.text) { $0.addAttribute(nrcDestinationKey, value: 42, range: digit) }
    change("ordinary-digits-without-generated-metadata", plain.text) {
        $0.removeAttribute(nrcDestinationKey, range: NSRange(location: 0, length: $0.length))
        $0.removeAttribute(nrcTargetKey, range: NSRange(location: 0, length: $0.length))
    }
    cases.append(("plain-source-number-is-not-a-numbered-list",
        try nrcOriginalRoot(number: 1, listNumber: nil, source: "7. " + nrcSource(200)).text))
    for (name, numberText) in [("zero-note-prefix", "0"), ("signed-note-prefix", "-1"),
                                ("leading-zero-note-prefix", "01")] {
        var attributes = plain.text.attributes(at: 0, effectiveRange: nil)
        attributes[nrcDestinationKey] = nil; attributes[nrcTargetKey] = nil
        let value = NSMutableAttributedString(string: numberText + ". ", attributes: attributes)
        value.addAttributes([nrcDestinationKey: "pinkha-footnote-\(numberText)",
            nrcTargetKey: "pinkha-footnote-reference-\(numberText)"],
            range: NSRange(location: 0, length: numberText.utf16.count))
        value.append(plain.text.attributedSubstring(from: NSRange(location: 3, length: plain.text.length - 3)))
        cases.append((name, NSAttributedString(attributedString: value)))
    }
    change("leading-zero-list-prefix", list.text) {
        $0.replaceCharacters(in: NSRange(location: 3, length: 1), with: "07")
        _ = nrcAlignListContinuations($0, block: list.block, prefixLength: 7)
    }
    let external = try XCTUnwrap(URL(string: "https://example.org/numbered-root/unsupported"))
    change("external-URL-in-source", plain.text) {
        $0.addAttribute(.link, value: external, range: NSRange(location: 3, length: 1))
    }
    change("unknown-native-key", plain.text) {
        $0.addAttribute(NSAttributedString.Key("UnprovedNumberedRootAttribute"), value: "preserved",
            range: NSRange(location: 3, length: 1))
    }
    change("wrong-consumed-combined-head-width", list.text) {
        $0.addAttribute(nrcParagraphKey, value: nrcStyle(head: list.headIndent + 1),
            range: NSRange(location: 0, length: $0.length))
    }
    change("first-line-incorrectly-starts-in-continuation-column", list.text) {
        $0.addAttribute(nrcParagraphKey, value: nrcStyle(first: list.headIndent, head: list.headIndent),
            range: NSRange(location: 0, length: $0.length))
    }
    let beforeStyle = nrcStyle(before: 1)
    var consumedBefore: CGFloat = .nan
    XCTAssertTrue(CTParagraphStyleGetValueForSpecifier(beforeStyle, .paragraphSpacingBefore,
        MemoryLayout<CGFloat>.size, &consumedBefore))
    XCTAssertEqual(consumedBefore, 1)
    change("unproved-paragraph-setting-before", plain.text) {
        $0.addAttribute(nrcParagraphKey, value: beforeStyle, range: NSRange(location: 0, length: $0.length))
    }
    change("nonzero-root-relative-indentation", plain.text) {
        $0.addAttribute(nrcIndentKey, value: 20, range: NSRange(location: 0, length: $0.length))
    }
    change("false-native-RTL-metadata", plain.text) {
        $0.addAttribute(nrcRTLKey, value: false, range: NSRange(location: 0, length: $0.length))
    }
    change("orphan-mark-after-generated-prefix", plain.text) {
        let mark = NSAttributedString(string: "\u{05B0}", attributes: $0.attributes(at: 3, effectiveRange: nil))
        $0.insert(mark, at: 3)
    }
    cases.append(("actual-numbered-zero-root-unproved", try nrcOriginalRoot(number: 1, listNumber: 0).text))
    cases.append(("actual-numbered-negative-root-unproved", try nrcOriginalRoot(number: 1, listNumber: -7).text))
    cases.append(("mixed-Latin-after-generated-prefix",
        try nrcOriginalRoot(number: 1, listNumber: nil, source: nrcSource(200) + " A").text))
    return cases
}

private func nrcPackageRoot() -> URL {
    var root = URL(fileURLWithPath: #filePath)
    for _ in 0..<3 { root.deleteLastPathComponent() }
    return root
}

private func nrcOracleDirectory() -> URL {
    var root = URL(fileURLWithPath: #filePath)
    for _ in 0..<5 { root.deleteLastPathComponent() }
    return root.appendingPathComponent("docs/validation/20261206-next-pdf-long-numbered-root-footnote")
}

private func nrcSave(_ bytes: Data, name: String) throws {
    guard name == URL(fileURLWithPath: name).lastPathComponent, !name.contains("..") else {
        throw PinkhaDocumentExportError.exportFailed
    }
    let root = try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_AUTHORING_ARTIFACTS"])
    let url = URL(fileURLWithPath: root).appendingPathComponent(name)
    guard !FileManager.default.fileExists(atPath: url.path) else { throw PinkhaDocumentExportError.exportFailed }
    try bytes.write(to: url, options: .atomic)
}

private func nrcReadArtifact(_ binding: [String: Any]) throws -> Data {
    let name = try XCTUnwrap(binding["file"] as? String)
    let size = try XCTUnwrap(binding["bytes"] as? Int)
    let hash = try XCTUnwrap(binding["sha256"] as? String)
    guard name == URL(fileURLWithPath: name).lastPathComponent, !name.contains(".."),
          size > 0, size <= 64 * 1024 * 1024 else { throw PinkhaDocumentExportError.exportFailed }
    let bytes = try Data(contentsOf: nrcOracleDirectory().appendingPathComponent(name))
    XCTAssertEqual(bytes.count, size); XCTAssertEqual(nrcSHA(bytes), hash)
    guard bytes.count == size, nrcSHA(bytes) == hash else { throw PinkhaDocumentExportError.exportFailed }
    return bytes
}

private func nrcReadOracle() throws -> [String: Any] {
    guard nrcOriginalOracleSHA.count == 64 else {
        XCTFail("The original immutable reference has not been separately captured, sealed and statically pinned")
        throw PinkhaDocumentExportError.exportFailed
    }
    let bytes = try Data(contentsOf: nrcOracleDirectory().appendingPathComponent("numbered-root-original-oracle.json"))
    XCTAssertEqual(nrcSHA(bytes), nrcOriginalOracleSHA)
    guard nrcSHA(bytes) == nrcOriginalOracleSHA else { throw PinkhaDocumentExportError.exportFailed }
    let value = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes) as? [String: Any])
    XCTAssertEqual(value["schema"] as? String, "pinkha-original-numbered-root-oracle/1")
    XCTAssertEqual(value["originalWriterSHA256"] as? String, nrcOriginalWriterSHA)
    XCTAssertEqual(value["originalDocumentFixtureSHA256"] as? String, nrcOriginalDocumentFixtureSHA)
    XCTAssertEqual(value["originalSourceSHA256"] as? String, nrcOriginalSourceSHA)
    XCTAssertEqual(value["testOnlyExplicitWholeContextOption"] as? Bool, true)
    XCTAssertEqual(value["productionUnboundedLayoutOption"] as? Bool, false)
    XCTAssertEqual(value["absoluteOriginTolerance"] as? Double, 0.000001)
    XCTAssertEqual(value["RGBAByteTolerance"] as? Int, 0)
    return value
}

// Recording and bitmap helpers below retain the qualified original operations.
private func nrcSHA(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
private func nrcHex(_ data: Data) -> String { data.map { String(format: "%02x", $0) }.joined() }
private func nrcRect(_ value: CGRect) -> [Double] {
    [Double(value.minX), Double(value.minY), Double(value.width), Double(value.height)]
}
private func nrcJSON(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
private func nrcGlyphRect(_ value: CGRect) -> [String: Any] {
    if value.isNull { return ["null": true] }
    if value.isInfinite { return ["infinite": true] }
    return ["x": Double(value.origin.x), "y": Double(value.origin.y),
            "width": Double(value.width), "height": Double(value.height)]
}

private func nrcOriginalFont(size: CGFloat, styles: PinkhaAuthoringInlineStyle) -> CTFont {
    // Exact unchanged original writer factory, including its nil-copy fallback.
    let base = CTFontCreateWithName((styles.contains(.code) ? "Menlo" : "Helvetica") as CFString, size, nil)
    var traits: CTFontSymbolicTraits = []
    if styles.contains(.bold) { traits.insert(.boldTrait) }
    if styles.contains(.italic) { traits.insert(.italicTrait) }
    return CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
}

private func nrcFontRecord(_ font: CTFont) -> [String: Any] {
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

private func nrcLineRecord(_ line: CTLine) -> [String: Any] {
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
            "range": nrcRange(CTRunGetStringRange(run)), "status": CTRunGetStatus(run).rawValue,
            "font": CTFontCopyPostScriptName(font) as String, "fontSize": Double(CTFontGetSize(font)),
            "nativeFont": nrcFontRecord(font),
            "underlineStyle": (attributes[NSAttributedString.Key.underlineStyle] as? NSNumber) as Any? ?? NSNull(),
            "strikethroughStyle": (attributes[NSAttributedString.Key.strikethroughStyle] as? NSNumber) as Any? ?? NSNull(),
            "glyphs": glyphs.map(Int.init), "indices": indices,
            "positions": positions.map { [Double($0.x), Double($0.y)] },
            "advances": advances.map { [Double($0.width), Double($0.height)] },
            "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)]
        ]
    }
    return ["range": nrcRange(CTLineGetStringRange(line)), "glyphCount": CTLineGetGlyphCount(line),
            "width": width, "ascent": Double(ascent), "descent": Double(descent), "leading": Double(leading),
            "trailingWhitespaceWidth": CTLineGetTrailingWhitespaceWidth(line),
            "glyphBounds": nrcGlyphRect(CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])),
            "runs": runs]
}


private func nrcRange(_ value: CFRange) -> [Int] { [value.location, value.length] }

private func nrcOffsetLineRecord(_ line: CTLine, offset: Int) throws -> [String: Any] {
    var record = nrcLineRecord(line)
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


private struct NRCOriginalLineDrawing {
    let line: CTLine
    let origin: CGPoint
    let sourceOffset: Int
}

/// Same native operands as the original writer's unchanged strike branch.
/// These are recorded independently from its bounded layout input.
private func nrcOriginalStrikeOperands(_ line: CTLine, sourceOffset: Int) -> [[String: Any]] {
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
private func nrcOriginalBitmapRegion(_ lines: [NRCOriginalLineDrawing], frame: CGRect) throws -> CGRect {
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
        for operation in nrcOriginalStrikeOperands(drawing.line, sourceOffset: drawing.sourceOffset) {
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
private func nrcOriginalNativeBitmap(_ lines: [NRCOriginalLineDrawing], region: CGRect)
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
        for operation in nrcOriginalStrikeOperands(drawing.line, sourceOffset: drawing.sourceOffset) {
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




#endif
