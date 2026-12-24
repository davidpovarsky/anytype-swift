import CoreGraphics
import CoreText
import Foundation

/// Draws one shaped line so that pointed Hebrew can be copied and searched.
///
/// PDF readers rebuild words from glyph positions. CoreText places a vowel
/// point a fraction of a point beside its letter, and the point has no width of
/// its own, so PDFKit read that sliver as a word space ("בְּרָ כָה"). The wide
/// ayin used under vowels was also copied as U+FB20 instead of ayin.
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
        var isPoint: Bool { PinkhaPDFPointedLine.isPoint(character) }
    }
    private struct OutlineKey: Hashable { let font: CTFont; let glyph: CGGlyph }

    private static let all = CFRange(location: 0, length: 0)
    private static let ayin: UInt16 = 0x05E2
    private var outlines: [OutlineKey: CGPath] = [:]

    func draw(_ line: CTLine, text: String, in context: CGContext) {
        guard let runs = Self.runs(line, text: text as NSString) else {
            CTLineDraw(line, context)
            return
        }
        let origin = context.textPosition
        context.saveGState()
        var points: [Glyph] = []
        for run in runs {
            guard run.contains(where: \.isPoint) else {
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
                if let plain = Self.plainAyin(for: glyph) {
                    outline(glyph, origin: origin, in: context)
                    hidden(plain, of: glyph, at: glyph.position, origin: origin, in: context)
                } else {
                    context.textPosition = origin
                    CTRunDraw(glyph.run, context, CFRange(location: glyph.index, length: 1))
                }
            }
        }
        context.restoreGState()
    }

    private func attach(_ points: inout [Glyph], to letter: Glyph, origin: CGPoint, in context: CGContext) {
        for point in points {
            outline(point, origin: origin, in: context)
            hidden(point.glyph, of: point, at: letter.position, origin: origin, in: context)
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
            // Only CTLineDraw paints underlines, and a slanted fallback run
            // carries a matrix that separate outlines would not follow.
            guard ((attributes[NSAttributedString.Key.underlineStyle] as? NSNumber)?.intValue ?? 0) == 0,
                  CTRunGetTextMatrix(run).isIdentity,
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
                                  font: font, color: color, character: text.character(at: offset))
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
        return result
    }

    private static func isPoint(_ value: UInt16) -> Bool {
        switch value {
        case 0x0591...0x05BD, 0x05BF, 0x05C1, 0x05C2, 0x05C4, 0x05C5, 0x05C7: true
        default: false
        }
    }

    private static func plainAyin(for glyph: Glyph) -> CGGlyph? {
        guard glyph.character == ayin else { return nil }
        var character = ayin, plain: CGGlyph = 0
        guard CTFontGetGlyphsForCharacters(glyph.font, &character, &plain, 1), plain != glyph.glyph else { return nil }
        return plain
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
