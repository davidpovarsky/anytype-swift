import UIKit

/// A transient drawing position in the ORIGINAL text layout. The caller has
/// already checked the canonical live anchor and exact document/text identity.
/// Nothing here changes text, attributes, selection, focus or glyph advances.
@MainActor
enum PinkhaFootnoteGlyphPlacement {
    struct Placement {
        let value: NSAttributedString
        let rect: CGRect
        let isRightToLeft: Bool

        func draw() {
            value.draw(at: rect.origin)
        }
    }

    static func placement(number: Int, referenceRange: NSRange, in input: UITextView,
                          glyphsToShow: NSRange, origin: CGPoint,
                          color: UIColor) -> Placement? {
        let storage = input.textStorage
        guard input.markedTextRange == nil, number > 0, referenceRange.location != NSNotFound,
              referenceRange.location >= 0, referenceRange.length > 0,
              referenceRange.location <= storage.length,
              referenceRange.length <= storage.length - referenceRange.location,
              Range(referenceRange, in: storage.string) != nil else { return nil }
        let end = NSMaxRange(referenceRange)
        let terminal = (storage.string as NSString).rangeOfComposedCharacterSequence(at: end - 1)
        guard NSMaxRange(terminal) == end,
              let startPosition = input.position(from: input.beginningOfDocument, offset: terminal.location),
              let endPosition = input.position(from: input.beginningOfDocument, offset: end),
              let terminalTextRange = input.textRange(from: startPosition, to: endPosition) else { return nil }

        let layout = input.layoutManager
        let terminalGlyphs = layout.glyphRange(forCharacterRange: terminal, actualCharacterRange: nil)
        guard terminalGlyphs.location != NSNotFound, terminalGlyphs.location >= 0,
              terminalGlyphs.length > 0, terminalGlyphs.location < layout.numberOfGlyphs,
              terminalGlyphs.length <= layout.numberOfGlyphs - terminalGlyphs.location,
              NSIntersectionRange(terminalGlyphs, glyphsToShow).length > 0,
              let font = storage.attribute(.font, at: terminal.location, effectiveRange: nil) as? UIFont,
              font.pointSize.isFinite, font.pointSize > 0 else { return nil }

        // UIKit's zero-width selection handles can report LTR even for a Hebrew
        // run. The ORIGINAL layout's resolved bidi level supplies the direction.
        var bidiLevel: UInt8 = 0
        guard layout.getGlyphs(in: NSRange(location: terminalGlyphs.location, length: 1),
            glyphs: nil, properties: nil, characterIndexes: nil, bidiLevels: &bidiLevel) == 1 else { return nil }

        // Zero-width handles can acquire the next run's affinity at a bidi
        // boundary. The selected terminal character's positive-width highlight
        // stays on the actual glyph; its direction still comes from TextKit.
        let selections = input.selectionRects(for: terminalTextRange)
            .filter { !$0.isVertical && finite($0.rect) && $0.rect.width > 0 }
        guard selections.count == 1, let selection = selections.first else { return nil }
        let edge = input.convert(selection.rect, from: input.textInputView)
        guard finite(edge), edge.height > 0,
              finite(input.bounds), input.bounds.width > 0, input.bounds.height > 0 else { return nil }

        let rightToLeft = bidiLevel % 2 == 1
        // The original highlight's trailing edge is independent of the input's
        // default caret affinity, on both mixed bidi and soft-wrapped lines.
        let insertionX = rightToLeft ? edge.minX : edge.maxX
        let value = NSAttributedString(string: String(number), attributes: [
            .font: font.withSize(font.pointSize * 0.6), .foregroundColor: color
        ])
        let size = value.size()
        guard size.width.isFinite, size.height.isFinite, size.width > 0, size.height > 0,
              size.width <= input.bounds.width else { return nil }
        let spacing = max(1, font.pointSize * 0.05)
        let proposedX = rightToLeft ? insertionX - size.width - spacing : insertionX + spacing
        // Reserve no document characters or alternate layout. At a container
        // edge keep this small superscript visible within the original input.
        let x = min(max(proposedX, input.bounds.minX), input.bounds.maxX - size.width)
        let y = max(edge.minY, input.bounds.minY)
        let rect = CGRect(x: x + (origin.x - input.textContainerInset.left),
                          y: y + (origin.y - input.textContainerInset.top),
                          width: size.width, height: size.height)
        guard finite(rect) else { return nil }
        return Placement(value: value, rect: rect, isRightToLeft: rightToLeft)
    }

    private static func finite(_ rect: CGRect) -> Bool {
        !rect.isNull && !rect.isInfinite && rect.origin.x.isFinite && rect.origin.y.isFinite &&
            rect.size.width.isFinite && rect.size.height.isFinite
    }
}
