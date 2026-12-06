import Foundation
import CoreText
import CoreGraphics
import CryptoKit

// Explicit Tools-only bounded context comparison; never the production exporter.
// Every new CoreText constructor retains its default effort policy (nil options).
// Source windows are visible diagnostic inputs, not replacement paragraphs.
// No PDF, pagination, original-source identity or general-Unicode acceptance claim.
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
    var sawLetter = false
    var hasBase = false
    for (index, scalar) in scalars.enumerated() {
        switch scalar.value {
        case 0x05D0...0x05EA:
            sawLetter = true; hasBase = true
        case 0x0591...0x05BD, 0x05BF, 0x05C1...0x05C2, 0x05C4...0x05C5, 0x05C7:
            guard hasBase else { return false }
        case 0x20, 0x2E:
            hasBase = false
        case 0x0A where index == scalars.count - 1:
            hasBase = false
        default:
            return false
        }
    }
    return sawLetter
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

let windowLimit = 4096

/// All offsets are exact original UTF-16 positions. A nonfinal cut includes an
/// existing ordinary space. No terminator, character or attribute is invented.
func sourceWindow(_ string: NSString, from start: Int) throws -> NSRange {
    guard start >= 0, start < string.length,
          start == 0 || string.character(at: start - 1) == 0x20 else {
        throw ProbeError.invalidInput("unsafe source-window start")
    }
    var end = min(string.length, start + windowLimit)
    if end < string.length {
        while end > start, string.character(at: end - 1) != 0x20 { end -= 1 }
    }
    guard end > start, end - start <= windowLimit,
          end == string.length || string.character(at: end - 1) == 0x20 else {
        throw ProbeError.invalidInput("no safe bounded ordinary-space cut")
    }
    return NSRange(location: start, length: end - start)
}

/// Native line/run positions stay unchanged. Only CoreText's local source
/// ranges and string indices are translated to the original paragraph offset.
func originalOffsetRecord(_ line: CTLine, offset: Int) throws -> [String: Any] {
    var record = lineRecord(line)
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
            throw ProbeError.progress("native source index is not represented")
        }
        runs[index]["indices"] = indices.map { $0 + offset }
    }
    record["runs"] = runs
    return record
}

/// The last line at an artificial source-window end is never accepted. At
/// least one complete native lookahead line remains available in that case.
/// Windows are not pages, and this diagnostic does not place or draw them.
func boundedContext(_ paragraph: NSAttributedString) throws -> [String: Any] {
    guard pureHebrew(paragraph.string) else {
        throw ProbeError.invalidInput("unproved context")
    }
    let string = paragraph.string as NSString
    let path = CGPath(rect: CGRect(x: 0, y: 0, width: 475, height: 600), transform: nil)
    var cursor = 0
    var frames: [[String: Any]] = []
    while cursor < string.length {
        try Task.checkCancellation()
        guard frames.count < 512 else { throw ProbeError.progress("finite window cap") }
        let range = try sourceWindow(string, from: cursor)
        let window = paragraph.attributedSubstring(from: range)
        guard let typesetter = CTTypesetterCreateWithAttributedStringAndOptions(window, nil) else {
            throw ProbeError.progress("bounded native constructor rejected window \(range.location):\(range.length)")
        }
        let setter = CTFramesetterCreateWithTypesetter(typesetter)
        let frame = CTFramesetterCreateFrame(setter, CFRange(location: 0, length: 0), path, nil)
        let visible = CTFrameGetVisibleStringRange(frame)
        guard visible.location == 0, visible.length > 0, visible.length <= window.length else {
            throw ProbeError.progress("bounded native frame does not advance")
        }
        let lines = CTFrameGetLines(frame) as! [CTLine]
        guard !lines.isEmpty else { throw ProbeError.progress("native frame has no lines") }
        var origins = [CGPoint](repeating: .zero, count: lines.count)
        CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
        let reachesArtificialEnd = NSMaxRange(range) < string.length && visible.length == range.length
        let acceptedCount = lines.count - (reachesArtificialEnd ? 1 : 0)
        guard acceptedCount > 0 else { throw ProbeError.progress("no complete line before lookahead") }
        var records: [[String: Any]] = []
        var next = cursor
        for line in lines.prefix(acceptedCount) {
            let local = CTLineGetStringRange(line)
            guard local.location + range.location == next, local.length > 0,
                  local.location + local.length <= visible.length else {
                throw ProbeError.progress("noncontiguous original line coverage")
            }
            records.append(try originalOffsetRecord(line, offset: range.location))
            next += local.length
        }
        guard next > cursor, next <= string.length,
              next == string.length || string.character(at: next - 1) == 0x20 else {
            throw ProbeError.progress("native line boundary is not a proved safe cut")
        }
        var value: [String: Any] = [
            "originalWindowRange": [range.location, range.length],
            "windowUTF8SHA256": sha(Data(window.string.utf8)),
            "nativeVisibleRange": [visible.location, visible.length],
            "visibleRange": [cursor, next - cursor],
            "nativeLineCount": lines.count, "acceptedLineCount": acceptedCount,
            "discardedArtificialEndLine": reachesArtificialEnd,
            "lines": records,
            "lineOrigins": origins.prefix(acceptedCount).map { [Double($0.x), Double($0.y)] }
        ]
        if reachesArtificialEnd {
            value["lookaheadLine"] = try originalOffsetRecord(lines.last!, offset: range.location)
            value["lookaheadOrigin"] = [Double(origins.last!.x), Double(origins.last!.y)]
        }
        frames.append(value)
        cursor = next
    }
    return ["scope": "native line context only; windows are not pagination",
        "completeLength": paragraph.length, "consumedLength": cursor,
        "width": 475, "height": 600, "windowLimitUTF16": windowLimit,
        "constructorOptions": "nil", "frames": frames]
}

func rejectionWitnesses() throws -> [[String: Any]] {
    let inputs: [(String, String)] = [
        ("mixedLatin", "ברכה English"),
        ("digits", "ברכה 12"),
        ("bidiOverride", "ברכה\u{202E}מילה"),
        ("isolate", "ברכה\u{2067}מילה\u{2069}"),
        ("orphanMark", "\u{05B0}ברכה"),
        ("markAfterSpace", "ברכה \u{05B0}מילה"),
        ("nonbreakingSpace", "ברכה\u{00A0}מילה"),
        ("joiner", "ברכה\u{200D}מילה"),
        ("interiorParagraphSeparator", "ברכה\nמילה"),
        ("emoji", "ברכה 😀")
    ]
    var result = inputs.map { name, text in
        ["name": name, "rejected": !pureHebrew(text),
         "sourceUTF8SHA256": sha(Data(text.utf8)),
         "nativeConstructors": 0] as [String: Any]
    }
    let word = "בְּרָכָה" as NSString
    for (name, string, start) in [
        ("insideBaseMarkCluster", word, 1),
        ("insideWord", "ברכה מילה" as NSString, 2),
        ("oversizedWordWithoutSpace", String(repeating: "א", count: windowLimit + 1) as NSString, 0)
    ] {
        var rejected = false
        do { _ = try sourceWindow(string, from: start) }
        catch { rejected = true }
        result.append(["name": name, "rejected": rejected,
                       "sourceUTF8SHA256": sha(Data((string as String).utf8)), "nativeConstructors": 0])
    }
    guard result.allSatisfy({ $0["rejected"] as? Bool == true }) else {
        throw ProbeError.invalidInput("a rejection witness was admitted")
    }
    return result
}

do {
    guard CommandLine.arguments.count == 5 else {
        throw ProbeError.invalidInput("output, exact original source, control and whole-layout oracle required")
    }
    let directory = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    let sourceData = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[2]))
    let controlData = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[3]))
    let oracleData = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[4]))
    guard sha(sourceData) == "c75168fd5682dbb49fb934119c5d1c096fc1137a2a55d95a7e59c09afebd9235",
          sha(controlData) == "a764e0e49f35af088d1dad5b8888fa092e272177b985e5ba2009331923c95c28",
          sha(oracleData) == "4934d5c0bad8d552370983a0f739219056730bd6b3bb045e9dcf48f9e3c4d5f4",
          let source = String(data: sourceData, encoding: .utf8),
          source.utf16.count == 12430, pureHebrew(source) else {
        throw ProbeError.invalidInput("immutable retained input bindings")
    }
    let control = try JSONSerialization.jsonObject(with: controlData) as! [String: Any]
    let oracle = try JSONSerialization.jsonObject(with: oracleData) as! [String: Any]
    let expectedFrames = oracle["frames"] as! [[String: Any]]
    let expectedLines = expectedFrames.flatMap { $0["lines"] as! [[String: Any]] }
    let expectedOrigins = expectedFrames.flatMap { $0["lineOrigins"] as! [[NSNumber]] }
    guard expectedFrames.count == 3, expectedLines.count == 118,
          (oracle["completeLength"] as! NSNumber).intValue == 12431,
          (oracle["consumedLength"] as! NSNumber).intValue == 12431,
          (oracle["width"] as! NSNumber).doubleValue == 475,
          (oracle["height"] as! NSNumber).doubleValue == 600 else {
        throw ProbeError.invalidInput("retained whole-layout shape")
    }
    let rejected = try rejectionWitnesses()
    let rejectedSHA = try put(rejected, name: "rejection-witnesses.json", directory: directory)
    let unit = "תוכן הערה מקורי ממשיך בשורות ארוכות עם עברית מנוקדת בְּרָכָה. "
    let short = "תחילתהערהמקוננת " + unit + "סיוםהערהמקוננת"
    let shortParagraph = originalParagraph(short, size: 9.5)
    guard let shortTypesetter = CTTypesetterCreateWithAttributedStringAndOptions(shortParagraph, nil) else {
        throw ProbeError.progress("original short bounded constructor rejected")
    }
    let shortResult = try layout(CTFramesetterCreateWithTypesetter(shortTypesetter),
        length: shortParagraph.length, width: 475, height: 168)
    let shortData = try json(shortResult)
    try shortData.write(to: directory.appendingPathComponent("short-control.json"), options: .atomic)
    let paragraph = originalParagraph(source, size: 9.5)
    let start = ProcessInfo.processInfo.systemUptime
    let actualData = try json(boundedContext(paragraph))
    try actualData.write(to: directory.appendingPathComponent("bounded-window-layout.json"), options: .atomic)
    let actual = try JSONSerialization.jsonObject(with: actualData) as! [String: Any]
    let frames = actual["frames"] as! [[String: Any]]
    let actualLines = frames.flatMap { $0["lines"] as! [[String: Any]] }
    let actualOrigins = frames.flatMap { $0["lineOrigins"] as! [[NSNumber]] }
    var comparison: [[String: Any]] = []
    var lineMatches = 0
    for index in 0..<max(actualLines.count, expectedLines.count) {
        guard index < actualLines.count, index < expectedLines.count else {
            comparison.append(["line": index, "exact": false, "missing": index >= actualLines.count ? "actual" : "oracle"])
            continue
        }
        let a = try json(actualLines[index]), e = try json(expectedLines[index])
        let sameHorizontalOrigin = actualOrigins[index][0].doubleValue == expectedOrigins[index][0].doubleValue
        let exact = a == e && sameHorizontalOrigin
        if exact { lineMatches += 1 }
        comparison.append(["line": index, "exact": exact, "actualSHA256": sha(a), "oracleSHA256": sha(e),
                           "actualRange": actualLines[index]["range"]!, "oracleRange": expectedLines[index]["range"]!,
                           "sameHorizontalOrigin": sameHorizontalOrigin,
                           "actualOrigin": actualOrigins[index], "oracleOrigin": expectedOrigins[index]])
    }
    let linesSHA = try put(comparison, name: "all-line-comparison.json", directory: directory)
    let needle = "בְּרָכָה"
    let reference = try wordGlyphs(control, sourceRange: (short as NSString).range(of: needle))
    var search = NSRange(location: 0, length: (source as NSString).length)
    var words: [[String: Any]] = []
    var matchingWords = 0
    var maximumError: Double = 0
    while search.length > 0 {
        let found = (source as NSString).range(of: needle, options: [], range: search)
        if found.location == NSNotFound { break }
        let actualWord = try wordGlyphs(actual, sourceRange: found)
        let (equal, error) = compareWord(actualWord, reference)
        if equal { matchingWords += 1 }
        if error.isFinite { maximumError = max(maximumError, error) }
        words.append(["range": [found.location, found.length], "equal": equal,
                      "maximumPositionError": error.isFinite ? error : -1, "glyphs": actualWord])
        search = NSRange(location: NSMaxRange(found), length: (source as NSString).length - NSMaxRange(found))
    }
    let wordSHA = try put(words, name: "all-pointed-words.json", directory: directory)
    let accepted = actualLines.count == 118 && lineMatches == 118 && shortData == controlData
        && words.count == 200 && matchingWords == 200 && maximumError == 0
        && (actual["consumedLength"] as! NSNumber).intValue == 12431
    let result: [String: Any] = [
        "probe": "bounded original CoreText window context equivalence",
        "productModified": false, "featureAcceptance": false, "paginationAcceptance": false,
        "unboundedOptionSet": false, "forcedEmbeddingLevelSet": false, "disableBidiSet": false,
        "allConstructorsDefaultBounded": true, "windowLimitUTF16": windowLimit,
        "constructorWindowCount": frames.count, "nativeShortControls": 1, "replayedOld18Controls": 0,
        "shortControlExactlyEqualsRetainedDefault": shortData == controlData,
        "shortControlSHA256": sha(shortData), "sourceUTF8SHA256": sha(sourceData),
        "sourceUTF16": source.utf16.count, "completeOriginalUTF16Coverage": 12431,
        "originalOracleSHA256": sha(oracleData), "originalOracleWasReplayed": false,
        "expectedLines": expectedLines.count, "actualLines": actualLines.count,
        "exactMatchingLines": lineMatches, "allLineComparisonSHA256": linesSHA,
        "pointedWords": words.count, "matchingPointedWords": matchingWords,
        "maximumPointedWordPositionError": maximumError, "pointedWordsSHA256": wordSHA,
        "rejectionWitnesses": rejected.count, "allRejectionWitnessesRefused": true,
        "rejectionWitnessSHA256": rejectedSHA, "layoutSHA256": sha(actualData),
        "seconds": ProcessInfo.processInfo.systemUptime - start,
        "diagnosticAllowsNextExplicitPaginationInvestigation": accepted,
        "limitation": "Exact line context on this explicit restricted input is not proof of general shaping, original PDF pagination/spacing, identity, copy or product acceptance."
    ]
    _ = try put(result, name: "result.json", directory: directory)
    print(String(data: try json(result), encoding: .utf8)!)
    exit(accepted ? 0 : 1)
} catch {
    fputs("BOUNDED_WINDOW_PROBE_ERROR: \(error)\n", stderr)
    exit(2)
}
