import Foundation
import CoreText
import CoreGraphics
import CryptoKit

// A retained original-CoreText hypothesis probe, not the production exporter.
// Diagnostic-only explicit effort opt-in, isolated by an external finite controller.
// This does NOT satisfy the historical production work-limit requirement.
// No production source, bidi settings, original paragraph or shaping assertion changes.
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

func layout(_ setter: CTFramesetter, length: Int, width: CGFloat, height: CGFloat) throws -> [String: Any] {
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


func wordGlyphs(_ record: [String: Any], sourceRange: NSRange) throws -> [[String: Any]] {
    var selected: [[String: Any]] = []
    var lineIDs = Set<String>()
    let frames = record["frames"] as! [[String: Any]]
    for (frameIndex, frame) in frames.enumerated() {
        for (lineIndex, line) in (frame["lines"] as! [[String: Any]]).enumerated() {
            for run in line["runs"] as! [[String: Any]] {
                let indices = run["indices"] as! [NSNumber]
                let glyphs = run["glyphs"] as! [NSNumber]
                let positions = run["positions"] as! [[NSNumber]]
                let advances = run["advances"] as! [[NSNumber]]
                for index in indices.indices where NSLocationInRange(indices[index].intValue, sourceRange) {
                    lineIDs.insert("\(frameIndex):\(lineIndex)")
                    selected.append(["index": indices[index].intValue - sourceRange.location,
                        "glyph": glyphs[index].intValue, "font": run["font"]!,
                        "fontSize": run["fontSize"]!, "status": run["status"]!,
                        "x": positions[index][0].doubleValue, "y": positions[index][1].doubleValue,
                        "advanceX": advances[index][0].doubleValue, "advanceY": advances[index][1].doubleValue])
                }
            }
        }
    }
    guard !selected.isEmpty, lineIDs.count == 1 else {
        throw ProbeError.progress("pointed word missing or split over physical lines")
    }
    let origin = selected.compactMap { $0["x"] as? Double }.min()!
    return selected.map { value in
        var result = value; result["x"] = (value["x"] as! Double) - origin; return result
    }
}
func compareWord(_ actual: [[String: Any]], _ expected: [[String: Any]]) -> (Bool, Double) {
    guard actual.count == expected.count else { return (false, .infinity) }
    var greatest: Double = 0
    for (a, b) in zip(actual, expected) {
        for key in ["index", "glyph", "font", "fontSize", "status"] {
            if String(describing: a[key]!) != String(describing: b[key]!) { return (false, greatest) }
        }
        for key in ["x", "y", "advanceX", "advanceY"] {
            let difference = abs((a[key] as! NSNumber).doubleValue - (b[key] as! NSNumber).doubleValue)
            greatest = max(greatest, difference)
            if difference > 0.000001 { return (false, greatest) }
        }
    }
    return (true, greatest)
}

do {
    guard CommandLine.arguments.count == 4 else {
        throw ProbeError.invalidInput("output directory, retained control2 JSON and retained original long source required")
    }
    let directory = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    let controlData = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))
    let sourceData = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[3]))
    guard sha(sourceData) == "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235",
          let source = String(data: sourceData, encoding: .utf8),
          source.utf16.count == 12430, pureHebrew(source) else {
        throw ProbeError.invalidInput("exact original long source")
    }
    guard sha(controlData) == "a764e0e49f35af088d1dad5b8888fa092e272177b985e5ba2009331923c95c28" else {
        throw ProbeError.invalidInput("exact retained default control2")
    }
    let control = try JSONSerialization.jsonObject(with: controlData) as! [String: Any]
    let unit = "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. "
    let short = "תחילתהערהמקוננת " + unit + "סיוםהערהמקוננת"
    guard (control["completeLength"] as! NSNumber).intValue == short.utf16.count + 1 else {
        throw ProbeError.invalidInput("retained original short control")
    }
    let needle = "בְּרָכָה"
    let reference = try wordGlyphs(control, sourceRange: (short as NSString).range(of: needle))
    _ = try put(reference, name: "retained-reference-word.json", directory: directory)
    let options = [kCTTypesetterOptionAllowUnboundedLayout as String: kCFBooleanTrue!] as CFDictionary
    let shortParagraph = originalParagraph(short, size: 9.5)
    try Task.checkCancellation()
    guard let shortTypesetter = CTTypesetterCreateWithAttributedStringAndOptions(
        shortParagraph as CFAttributedString, options) else {
        throw ProbeError.progress("explicit-effort short control returned nil")
    }
    let newControl = try layout(CTFramesetterCreateWithTypesetter(shortTypesetter),
        length: shortParagraph.length, width: 475, height: 168)
    let newControlData = try json(newControl)
    try newControlData.write(to: directory.appendingPathComponent("explicit-effort-short-control.json"), options: .atomic)
    let shortControlEqual = newControlData == controlData
    let paragraph = originalParagraph(source, size: 9.5)
    _ = try put(["phase": "before documented explicit-effort typesetter",
                 "sourceUTF8SHA256": sha(sourceData), "paragraphUTF16": paragraph.length],
                name: "checkpoint.json", directory: directory)
    try Task.checkCancellation()
    let start = ProcessInfo.processInfo.systemUptime
    let typesetter = CTTypesetterCreateWithAttributedStringAndOptions(
        paragraph as CFAttributedString, options)
    let typesetterSeconds = ProcessInfo.processInfo.systemUptime - start
    try Task.checkCancellation()
    let framesetterStart = ProcessInfo.processInfo.systemUptime
    let setter = typesetter.map { CTFramesetterCreateWithTypesetter($0) }
    let framesetterSeconds = ProcessInfo.processInfo.systemUptime - framesetterStart
    let seconds = ProcessInfo.processInfo.systemUptime - start
    var result: [String: Any] = ["probe": "documented explicit-effort original whole-paragraph typesetter",
        "productModified": false, "featureAcceptance": false,
        "historicalWorkLimitConstraintSatisfied": false, "unboundedOptionSet": true,
        "forcedEmbeddingLevelSet": false, "disableBidiSet": false,
        "newOptionShortControls": 1, "shortControlExactlyEqualsRetainedDefault": shortControlEqual,
        "newOptionShortControlSHA256": sha(newControlData),
        "typesetterReturned": typesetter != nil, "typesetterSeconds": typesetterSeconds,
        "framesetterSeconds": framesetterSeconds, "sourceUTF16": source.utf16.count,
        "paragraphUTF16": paragraph.length, "sourceUTF8SHA256": sha(sourceData),
        "retainedControlSHA256": sha(controlData), "replayedShortControls": 0,
        "framesetterReturned": setter != nil, "constructorSeconds": seconds]
    var accepted = false
    if let setter {
        try Task.checkCancellation()
        let layoutStart = ProcessInfo.processInfo.systemUptime
        let raw = try layout(setter, length: paragraph.length, width: 475, height: 600)
        result["wholeLayoutSeconds"] = ProcessInfo.processInfo.systemUptime - layoutStart
        try Task.checkCancellation()
        let data = try json(raw)
        try data.write(to: directory.appendingPathComponent("whole-layout.json"), options: .atomic)
        let normalized = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        let text = source as NSString
        var search = NSRange(location: 0, length: text.length)
        var words: [[String: Any]] = []
        var matched = 0
        var maximumError: Double = 0
        while search.length > 0 {
            let found = text.range(of: needle, options: [], range: search)
            if found.location == NSNotFound { break }
            do {
                let actual = try wordGlyphs(normalized, sourceRange: found)
                let (equal, error) = compareWord(actual, reference)
                if equal { matched += 1 }
                if error.isFinite { maximumError = max(maximumError, error) }
                words.append(["range": [found.location, found.length], "equal": equal,
                              "maximumPositionError": error.isFinite ? error : -1, "actual": actual])
            } catch {
                words.append(["range": [found.location, found.length], "equal": false, "error": String(describing: error)])
            }
            search = NSRange(location: NSMaxRange(found), length: text.length - NSMaxRange(found))
        }
        var represented = Set<Int>()
        var glyphZero = 0
        for frame in normalized["frames"] as! [[String: Any]] {
            for line in frame["lines"] as! [[String: Any]] {
                for run in line["runs"] as! [[String: Any]] {
                    let indices = run["indices"] as! [NSNumber], glyphs = run["glyphs"] as! [NSNumber]
                    for index in indices.indices {
                        represented.insert(indices[index].intValue)
                        if glyphs[index].intValue == 0 { glyphZero += 1 }
                    }
                }
            }
        }
        let strongIndices = source.unicodeScalars.enumerated().filter { (0x05D0...0x05EA).contains($0.element.value) }.map(\.offset)
        let missingStrong = strongIndices.filter { !represented.contains($0) }
        let prefixRange = text.range(of: "תחילתהערהמקוננת"), suffixRange = text.range(of: "סיוםהערהמקוננת")
        let prefixPresent = (prefixRange.location..<NSMaxRange(prefixRange)).allSatisfy { represented.contains($0) }
        let suffixPresent = (suffixRange.location..<NSMaxRange(suffixRange)).allSatisfy { represented.contains($0) }
        let complete = (normalized["consumedLength"] as! NSNumber).intValue == paragraph.length
        result["wholeLayoutSHA256"] = sha(data); result["frameCount"] = (normalized["frames"] as! [Any]).count
        result["completeSourceCoverage"] = complete; result["pointedWords"] = words.count
        result["matchingPointedWords"] = matched; result["maximumPositionError"] = maximumError
        result["pointedWordsSHA256"] = try put(words, name: "all-pointed-words.json", directory: directory)
        result["missingStrongSourceIndices"] = missingStrong; result["zeroGlyphCount"] = glyphZero
        result["prefixMarkerRepresented"] = prefixPresent; result["suffixMarkerRepresented"] = suffixPresent
        accepted = shortControlEqual && complete && words.count == 200 && matched == 200 && missingStrong.isEmpty &&
            prefixPresent && suffixPresent && glyphZero == 0
    }
    result["documentedOptionPreservesMeasuredCase"] = accepted
    result["diagnosticSeconds"] = ProcessInfo.processInfo.systemUptime - start
    result["cancellationLimitation"] = "Task cancellation is checked before and after synchronous CoreText calls; it cannot interrupt an in-flight constructor. External process deadline/RSS enforcement is diagnostic isolation only."
    _ = try put(result, name: "result.json", directory: directory)
    print(String(data: try json(result), encoding: .utf8)!)
    exit(accepted ? 0 : 1)
} catch {
    fputs("PROBE_ERROR \(error)\n", stderr)
    exit(2)
}
