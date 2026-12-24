import CoreGraphics
import CoreText
import Foundation

/// Draws one shaped line so that pointed Hebrew can be copied and searched.
///
/// PDF readers rebuild words from glyph positions. CoreText places a vowel
/// point a fraction of a point beside its letter, and the point has no width of
/// its own, so PDFKit read that sliver as a word space ("בְּרָ כָה"). The wide
/// ayin used under vowels was also copied as U+FB20 instead of ayin, and a font
/// that joins a letter and its point into one glyph (Arial Hebrew on iOS) was
/// copied as a presentation form that a plain text search does not match.
///
/// Such glyphs are painted as outlines exactly where CoreText put them, and the
/// same characters are written as invisible text attached to their letter.
/// Every other glyph, and every line that needs neither, is drawn by CoreText.
final class PinkhaPDFPointedLine {
    private struct Glyph {
        let run: CTRun
        let index: Int
        let glyph: CGGlyph
        let position: CGPoint
        let font: CTFont
        let color: CGColor
        let character: UInt16
        let offset: Int
        /// Plain letter to write instead of the painted one, nil when it is already plain.
        var plain: CGGlyph?
        /// Every point typed after this letter, in typing order.
        var typed: [CGGlyph] = []
        var isPoint: Bool { PinkhaPDFPointedLine.isPoint(character) }
    }
    private struct Underline { let from: CGPoint; let to: CGPoint; let width: CGFloat; let color: CGColor }
    private final class Strokes { var width: CGFloat = 1; var from = CGPoint.zero; var lines: [(CGPoint, CGPoint, CGFloat)] = [] }
    private struct OutlineKey: Hashable { let font: CTFont; let glyph: CGGlyph }

    private static let all = CFRange(location: 0, length: 0)
    private var outlines: [OutlineKey: CGPath] = [:]

    func draw(_ line: CTLine, text: String, in context: CGContext) {
        let origin = context.textPosition
        guard let runs = Self.runs(line, text: text as NSString),
              let underlines = Self.underlines(line, runs: runs, at: origin, scale: context.ctm) else {
            CTLineDraw(line, context)
            return
        }
        context.saveGState()
        var points: [Glyph] = []
        for run in runs {
            guard run.contains(where: { $0.isPoint || $0.plain != nil }) else {
                // Drawn whole: separate glyphs would split a Latin word.
                if let first = run.first { attach(&points, to: first, origin: origin, in: context) }
                context.textPosition = origin
                if let first = run.first { CTRunDraw(first.run, context, Self.all) }
                continue
            }
            for glyph in run {
                // An RTL run is stored left to right, so points precede their letter.
                if glyph.isPoint { points.append(glyph); continue }
                attach(&points, to: glyph, origin: origin, in: context)
                if let plain = glyph.plain {
                    outline(glyph, origin: origin, in: context)
                    hidden(plain, of: glyph, at: glyph.position, origin: origin, in: context)
                } else {
                    context.textPosition = origin
                    CTRunDraw(glyph.run, context, CFRange(location: glyph.index, length: 1))
                }
            }
        }
        for underline in underlines {
            context.setStrokeColor(underline.color)
            context.setLineWidth(underline.width)
            context.strokeLineSegments(between: [underline.from, underline.to])
        }
        context.restoreGState()
    }

    private func attach(_ points: inout [Glyph], to letter: Glyph, origin: CGPoint, in context: CGContext) {
        for point in points { outline(point, origin: origin, in: context) }
        // The typed points are written, not the painted ones: the font may join
        // some to the letter, and CoreText then reports a wrong index for the rest.
        // Last typed first, because the line is written from left to right.
        let written = letter.typed.isEmpty ? points.map { ($0, $0.glyph) } : letter.typed.reversed().map { (letter, $0) }
        for (source, point) in written {
            hidden(point, of: source, at: letter.position, origin: origin, in: context)
        }
        points.removeAll(keepingCapacity: true)
    }

    /// Nil keeps the whole line on the original CoreText path.
    private static func runs(_ line: CTLine, text: NSString) -> [[Glyph]]? {
        guard (0..<text.length).contains(where: { isPoint(text.character(at: $0)) }) else { return nil }
        let start = CTLineGetStringRange(line).location
        var result: [[Glyph]] = []
        for run in CTLineGetGlyphRuns(line) as! [CTRun] {
            let attributes = CTRunGetAttributes(run) as NSDictionary
            // A slanted fallback run carries a matrix that separate outlines
            // would not follow.
            guard CTRunGetTextMatrix(run).isIdentity,
                  let fontValue = attributes[kCTFontAttributeName as String] else { return nil }
            let font = fontValue as! CTFont
            let color = attributes[kCTForegroundColorAttributeName as String].map { $0 as! CGColor }
                ?? CGColor(gray: 0, alpha: 1)
            let count = CTRunGetGlyphCount(run)
            var glyphs = [CGGlyph](repeating: 0, count: count)
            var positions = [CGPoint](repeating: .zero, count: count)
            var indices = [CFIndex](repeating: 0, count: count)
            CTRunGetGlyphs(run, all, &glyphs)
            CTRunGetPositions(run, all, &positions)
            CTRunGetStringIndices(run, all, &indices)
            let rightToLeft = CTRunGetStatus(run).contains(.rightToLeft)
            var drawn: [Glyph] = []
            for index in 0..<count {
                let offset = indices[index] - start
                guard offset >= 0, offset < text.length else { return nil }
                let glyph = Glyph(run: run, index: index, glyph: glyphs[index], position: positions[index],
                                  font: font, color: color, character: text.character(at: offset), offset: offset)
                if glyph.isPoint {
                    // A point that has its own width (monospaced code) would
                    // overlap its letter in the text layer and break the word.
                    var id = glyph.glyph
                    guard rightToLeft, CTFontGetAdvancesForGlyphs(font, .horizontal, &id, nil, 1) == 0 else { return nil }
                }
                drawn.append(glyph)
            }
            result.append(drawn)
        }
        // A line cannot start with a detached point after its last letter.
        guard let last = result.last(where: { !$0.isEmpty })?.last, !last.isPoint else { return nil }
        return result.map { $0.map { withPlainText($0, text: text) } }
    }

    /// Only CTLineDraw paints underlines, and it leaves gaps around the points.
    /// It draws the line once on a scratch page, and its strokes are read back.
    private static func underlines(_ line: CTLine, runs: [[Glyph]], at origin: CGPoint, scale: CGAffineTransform) -> [Underline]? {
        let glyphs = runs.flatMap { $0 }.filter { !$0.isPoint }.sorted { $0.position.x < $1.position.x }
        guard glyphs.contains(where: {
            (((CTRunGetAttributes($0.run) as NSDictionary)[kCTUnderlineStyleAttributeName as String] as? NSNumber)?.intValue ?? 0) != 0
        }) else { return [] }
        let data = NSMutableData()
        var box = CGRect(x: 0, y: 0, width: 2_000, height: 2_000)
        guard let consumer = CGDataConsumer(data: data as CFMutableData),
              let scratch = CGContext(consumer: consumer, mediaBox: &box, nil) else { return nil }
        scratch.beginPDFPage(nil)
        // CoreText aligns the stroke to the page, so the scale has to match.
        scratch.concatenate(scale)
        scratch.textPosition = origin
        CTLineDraw(line, scratch)
        scratch.endPDFPage()
        scratch.closePDF()
        guard let provider = CGDataProvider(data: data as CFData), let page = CGPDFDocument(provider)?.page(at: 1),
              let table = CGPDFOperatorTableCreate() else { return nil }
        CGPDFOperatorTableSetCallback(table, "w") { scanner, info in
            var width: CGFloat = 0
            if CGPDFScannerPopNumber(scanner, &width) { PinkhaPDFPointedLine.strokes(info).width = width }
        }
        CGPDFOperatorTableSetCallback(table, "m") { scanner, info in
            PinkhaPDFPointedLine.strokes(info).from = PinkhaPDFPointedLine.point(scanner)
        }
        CGPDFOperatorTableSetCallback(table, "l") { scanner, info in
            let strokes = PinkhaPDFPointedLine.strokes(info)
            strokes.lines.append((strokes.from, PinkhaPDFPointedLine.point(scanner), strokes.width))
        }
        let strokes = Strokes()
        let content = CGPDFContentStreamCreateWithPage(page)
        let scanner = CGPDFScannerCreate(content, table, Unmanaged.passUnretained(strokes).toOpaque())
        guard withExtendedLifetime(strokes, { CGPDFScannerScan(scanner) }), !strokes.lines.isEmpty else { return nil }
        return strokes.lines.map { from, to, width in
            let color = glyphs.last { origin.x + $0.position.x <= from.x + 0.01 }?.color ?? CGColor(gray: 0, alpha: 1)
            return Underline(from: from, to: to, width: width, color: color)
        }
    }

    private static func strokes(_ info: UnsafeMutableRawPointer?) -> Strokes {
        Unmanaged<Strokes>.fromOpaque(info!).takeUnretainedValue()
    }

    private static func point(_ scanner: CGPDFScannerRef) -> CGPoint {
        var x: CGFloat = 0, y: CGFloat = 0
        _ = CGPDFScannerPopNumber(scanner, &y)
        _ = CGPDFScannerPopNumber(scanner, &x)
        return CGPoint(x: x, y: y)
    }

    private static func isPoint(_ value: UInt16) -> Bool {
        switch value {
        case 0x0591...0x05BD, 0x05BF, 0x05C1, 0x05C2, 0x05C4, 0x05C5, 0x05C7: true
        default: false
        }
    }

    /// Finds the letter and points behind a glyph that joins them. A font that
    /// lacks one of them keeps its own glyph and its own copied text.
    private static func withPlainText(_ glyph: Glyph, text: NSString) -> Glyph {
        guard !glyph.isPoint, (0x05D0...0x05EA).contains(glyph.character),
              let plain = nominal(glyph.character, in: glyph.font) else { return glyph }
        var result = glyph, offset = glyph.offset + 1
        while offset < text.length, isPoint(text.character(at: offset)) {
            guard var point = nominal(text.character(at: offset), in: glyph.font),
                  CTFontGetAdvancesForGlyphs(glyph.font, .horizontal, &point, nil, 1) == 0 else { return glyph }
            result.typed.append(point)
            offset += 1
        }
        result.plain = plain == glyph.glyph ? nil : plain
        return result
    }

    private static func nominal(_ character: UInt16, in font: CTFont) -> CGGlyph? {
        var character = character, glyph: CGGlyph = 0
        return CTFontGetGlyphsForCharacters(font, &character, &glyph, 1) ? glyph : nil
    }

    private func outline(_ glyph: Glyph, origin: CGPoint, in context: CGContext) {
        let key = OutlineKey(font: glyph.font, glyph: glyph.glyph)
        guard let path = outlines[key] ?? CTFontCreatePathForGlyph(glyph.font, glyph.glyph, nil) else { return }
        outlines[key] = path
        var place = CGAffineTransform(translationX: origin.x + glyph.position.x, y: origin.y + glyph.position.y)
        guard let placed = path.copy(using: &place) else { return }
        context.setFillColor(glyph.color)
        context.addPath(placed)
        context.fillPath()
    }

    private func hidden(_ id: CGGlyph, of glyph: Glyph, at position: CGPoint, origin: CGPoint, in context: CGContext) {
        context.setFillColor(glyph.color)
        context.setTextDrawingMode(.invisible)
        context.textPosition = .zero
        CTFontDrawGlyphs(glyph.font, [id], [CGPoint(x: origin.x + position.x, y: origin.y + position.y)], 1, context)
        context.setTextDrawingMode(.fill)
    }
}
