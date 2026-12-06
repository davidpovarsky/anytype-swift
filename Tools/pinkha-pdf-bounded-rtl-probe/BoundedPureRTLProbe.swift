import Foundation
import CoreText
import CoreGraphics
import CryptoKit

// A retained original-CoreText hypothesis probe, not the production exporter.
// Both constructors retain Apple's work limit. No source text is split or edited.
enum ProbeError: Error { case progress(String), invalidInput(String) }

func sha(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
func json(_ value: Any) throws -> Data {
    try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
}
func put(_ value: Any, name: String, directory: URL) throws -> String {
    let data = try json(value)
    try data.write(to: directory.appendingPathComponent(name), options: .atomic)
    return sha(data)
}
func range(_ value: CFRange) -> [Int] { [value.location, value.length] }
func rect(_ value: CGRect) -> [String: Any] {
    if value.isNull { return ["null": true] }
    if value.isInfinite { return ["infinite": true] }
    return ["x": Double(value.origin.x), "y": Double(value.origin.y),
            "width": Double(value.width), "height": Double(value.height)]
}

// Deliberately narrow set: Hebrew letters/marks, ordinary spaces/full stops,
// and one final linefeed. Original base direction is supplied separately.
func pureHebrew(_ value: String) -> Bool {
    let scalars = Array(value.unicodeScalars)
    var letter = false
    for (index, scalar) in scalars.enumerated() {
        switch scalar.value {
        case 0x05D0...0x05EA: letter = true
        case 0x0591...0x05BD, 0x05BF, 0x05C1...0x05C2, 0x05C4...0x05C5, 0x05C7, 0x20, 0x2E: break
        case 0x0A where index == scalars.count - 1: break
        default: return false
        }
    }
    return letter
}

func paragraphStyle(footnote: Bool) -> CTParagraphStyle {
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

func originalParagraph(_ text: String, size: CGFloat) -> NSAttributedString {
    let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)
    let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    let font = CTFontCreateWithName("Helvetica" as CFString, size, nil)
    let style = paragraphStyle(footnote: size == 9.5)
    let value = NSMutableAttributedString(string: text,
        attributes: [fontKey: font, paragraphKey: style, colorKey: CGColor(gray: 0, alpha: 1)])
    // Matches the production writer's separate original terminator attributes.
    value.append(NSAttributedString(string: "\n", attributes: [fontKey: font, paragraphKey: style]))
    return value
}

func lineRecord(_ line: CTLine) -> [String: Any] {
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
            "range": range(CTRunGetStringRange(run)), "status": CTRunGetStatus(run).rawValue,
            "font": CTFontCopyPostScriptName(font) as String, "fontSize": Double(CTFontGetSize(font)),
            "glyphs": glyphs.map(Int.init), "indices": indices,
            "positions": positions.map { [Double($0.x), Double($0.y)] },
            "advances": advances.map { [Double($0.width), Double($0.height)] },
            "matrix": [Double(matrix.a), Double(matrix.b), Double(matrix.c), Double(matrix.d), Double(matrix.tx), Double(matrix.ty)]
        ]
    }
    return ["range": range(CTLineGetStringRange(line)), "glyphCount": CTLineGetGlyphCount(line),
            "width": width, "ascent": Double(ascent), "descent": Double(descent), "leading": Double(leading),
            "trailingWhitespaceWidth": CTLineGetTrailingWhitespaceWidth(line),
            "glyphBounds": rect(CTLineGetBoundsWithOptions(line, [.useGlyphPathBounds])),
            "runs": runs]
}

func layout(_ typesetter: CTTypesetter, length: Int, width: CGFloat, height: CGFloat) throws -> [String: Any] {
    let setter = CTFramesetterCreateWithTypesetter(typesetter)
    let path = CGPath(rect: CGRect(x: 0, y: 0, width: width, height: height), transform: nil)
    var offset = 0
    var frames: [[String: Any]] = []
    while offset < length {
        guard frames.count < 512 else { throw ProbeError.progress("512 frame cap") }
        let frame = CTFramesetterCreateFrame(setter, CFRange(location: offset, length: 0), path, nil)
        let visible = CTFrameGetVisibleStringRange(frame)
        guard visible.location == offset, visible.length > 0,
              visible.location + visible.length <= length else {
            throw ProbeError.progress("nonadvancing complete-paragraph frame \(visible.location):\(visible.length)")
        }
        let lines = CTFrameGetLines(frame) as! [CTLine]
        var origins = [CGPoint](repeating: .zero, count: lines.count)
        CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
        frames.append(["visibleRange": range(visible),
                       "lineOrigins": origins.map { [Double($0.x), Double($0.y)] },
                       "lines": lines.map(lineRecord)])
        offset += visible.length
    }
    return ["completeLength": length, "consumedLength": offset,
            "width": Double(width), "height": Double(height), "frames": frames]
}

func constructor(_ paragraph: NSAttributedString, forced: Bool) -> (CTTypesetter?, Double) {
    let options: CFDictionary? = forced ? [
        kCTTypesetterOptionForcedEmbeddingLevel: NSNumber(value: 1),
        kCTTypesetterOptionAllowUnboundedLayout: NSNumber(value: false)
    ] as CFDictionary : nil
    let start = ProcessInfo.processInfo.systemUptime
    let setter = CTTypesetterCreateWithAttributedStringAndOptions(paragraph, options)
    return (setter, ProcessInfo.processInfo.systemUptime - start)
}

do {
    guard CommandLine.arguments.count == 2 else { throw ProbeError.invalidInput("one output directory required") }
    let directory = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    let unit = "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. "
    func source(_ count: Int) -> String {
        "תחילתהערהמקוננת " + String(repeating: unit, count: count) + "סיוםהערהמקוננת"
    }
    let forbidden = ["שלום 12", "שלום Latin", "שלום\u{202E}מקור", "שלום\u{2067}מקור\u{2069}", "שלום😀", "שלום\tמקור", "שלום\nמקור"]
    guard forbidden.allSatisfy({ !pureHebrew($0) }) else { throw ProbeError.invalidInput("subset guard") }
    var controls: [[String: Any]] = []
    var controlsEqual = true
    var controlNumber = 0
    for count in [1, 4, 16, 50] {
        for size in [CGFloat(9.5), CGFloat(12)] {
            for width in [CGFloat(218), CGFloat(475)] {
                controlNumber += 1
                let original = originalParagraph(source(count), size: size)
                guard pureHebrew(original.string) else { throw ProbeError.invalidInput("original source subset") }
                let (normal, normalSeconds) = constructor(original, forced: false)
                let (forced, forcedSeconds) = constructor(original, forced: true)
                var record: [String: Any] = ["number": controlNumber, "repeatCount": count, "fontSize": Double(size),
                    "width": Double(width), "utf16Length": original.length,
                    "defaultCreated": normal != nil, "forcedCreated": forced != nil,
                    "defaultCreateSeconds": normalSeconds, "forcedCreateSeconds": forcedSeconds]
                if let normal, let forced {
                    let normalOutput = try layout(normal, length: original.length, width: width, height: 168)
                    let forcedOutput = try layout(forced, length: original.length, width: width, height: 168)
                    let a = try put(normalOutput, name: "control-\(controlNumber)-default.json", directory: directory)
                    let b = try put(forcedOutput, name: "control-\(controlNumber)-forced.json", directory: directory)
                    record["defaultSHA256"] = a; record["forcedSHA256"] = b; record["equal"] = a == b
                    controlsEqual = controlsEqual && a == b
                } else { record["equal"] = false; controlsEqual = false }
                controls.append(record)
            }
        }
    }
    for text in [" אָב מֶלֶךְ שָׁלוֹם בְּרָכָה.  ", "בְּרָכָה . שָׁלוֹם . מֶלֶךְ"] {
        controlNumber += 1
        let original = originalParagraph(text, size: 9.5)
        guard pureHebrew(original.string) else { throw ProbeError.invalidInput("pointed control subset") }
        let (normal, _) = constructor(original, forced: false), (forced, _) = constructor(original, forced: true)
        var record: [String: Any] = ["number": controlNumber, "text": text, "defaultCreated": normal != nil, "forcedCreated": forced != nil]
        if let normal, let forced {
            let a = try put(layout(normal, length: original.length, width: 84, height: 168), name: "control-\(controlNumber)-default.json", directory: directory)
            let b = try put(layout(forced, length: original.length, width: 84, height: 168), name: "control-\(controlNumber)-forced.json", directory: directory)
            record["defaultSHA256"] = a; record["forcedSHA256"] = b; record["equal"] = a == b
            controlsEqual = controlsEqual && a == b
        } else { record["equal"] = false; controlsEqual = false }
        controls.append(record)
    }
    let longSource = source(200)
    guard longSource.utf16.count == 12430, longSource.unicodeScalars.count == 12430,
          pureHebrew(longSource) else { throw ProbeError.invalidInput("exact original 12430 source") }
    let original = originalParagraph(longSource, size: 9.5)
    try Data(longSource.utf8).write(to: directory.appendingPathComponent("original-long-source.txt"), options: .atomic)
    let (normal, normalSeconds) = constructor(original, forced: false)
    let (forced, forcedSeconds) = constructor(original, forced: true)
    var long: [String: Any] = ["sourceUTF16": longSource.utf16.count, "sourceScalars": longSource.unicodeScalars.count,
        "paragraphUTF16": original.length, "sourceUTF8SHA256": sha(Data(longSource.utf8)),
        "defaultCreated": normal != nil, "forcedCreated": forced != nil,
        "defaultCreateSeconds": normalSeconds, "forcedCreateSeconds": forcedSeconds]
    if let normal {
        long["defaultLayoutSHA256"] = try put(layout(normal, length: original.length, width: 475, height: 600),
            name: "long-default-layout.json", directory: directory)
    }
    if let forced {
        long["forcedLayoutSHA256"] = try put(layout(forced, length: original.length, width: 475, height: 600),
            name: "long-forced-layout.json", directory: directory)
    }
    let qualifies = controlsEqual && normal == nil && forced != nil
    let result: [String: Any] = ["probe": "bounded pure-Hebrew whole-paragraph level-one hypothesis",
        "productModified": false, "unboundedLayout": false, "defaultOptions": "nil",
        "forcedOptions": ["ForcedEmbeddingLevel": 1, "AllowUnboundedLayout": false],
        "controls": controls, "controlsEqual": controlsEqual, "excludedInputs": forbidden,
        "originalLong": long, "hypothesisQualifiesForProductInvestigation": qualifies]
    _ = try put(result, name: "result.json", directory: directory)
    print(String(data: try json(result), encoding: .utf8)!)
    exit(qualifies ? 0 : 1)
} catch {
    fputs("PROBE_ERROR \(error)\n", stderr)
    exit(2)
}
