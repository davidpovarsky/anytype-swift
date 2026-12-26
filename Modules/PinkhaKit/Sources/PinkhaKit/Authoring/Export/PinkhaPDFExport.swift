#if canImport(CoreText) && canImport(CoreGraphics)
import Foundation
import CoreText
import CoreGraphics
import ImageIO
#if canImport(UIKit)
import UIKit
#elseif canImport(AppKit)
import AppKit
#endif

/// Selectable vector text, native CoreText shaping and real page footnotes.
/// The same authorized snapshot feeds DOCX and PDF; no rasterized document.
public enum PinkhaPDFExport {
    public static func data(for snapshot: PinkhaDocumentExportSnapshot) throws -> Data {
        try data(for: snapshot, legacyTags: false)
    }

    // Exercise the existing older-platform tagging path on a current native SDK.
    // The public export entry always chooses tagging by platform availability.
    static func data(for snapshot: PinkhaDocumentExportSnapshot, legacyTags: Bool) throws -> Data {
        let generated = try generatedData(for: snapshot, legacyTags: legacyTags)
        let data: Data
        if let outlines = generated.outlines {
            data = try PinkhaPDFLegacyStructure.complete(generated.data, outlines: outlines,
                tables: generated.tables, modernFigureCount: generated.modernFigureCount)
        } else if let witness = generated.tables {
            data = try PinkhaPDFLegacyStructure.complete(generated.data, tables: witness)
        } else {
            data = try PinkhaPDFLegacyStructure.complete(generated.data)
        }
        try validateGeneratedStructure(data)
        return data
    }

    /// The original writer and its ephemeral legacy proof remain one operation.
    /// Internal access lets native acceptance retain the untouched generated file.
    static func generatedData(for snapshot: PinkhaDocumentExportSnapshot, legacyTags: Bool)
        throws -> (data: Data, tables: PinkhaPDFLegacyStructure.TableWitness?,
                   outlines: PinkhaPDFLegacyStructure.OutlineWitness?, modernFigureCount: Int?) {
        let snapshot = try snapshot.validated(supportsImages: true, supportsTextColors: true)
        let projection = try PinkhaFootnoteProjection(snapshot: snapshot)
        guard projection.issues.isEmpty else { throw PinkhaDocumentExportError.unresolvedFootnotes }
        var writer = Writer(snapshot: snapshot, projection: projection, legacyTags: legacyTags)
        let raw = try writer.render()
        return (raw, writer.legacyTableCapture?.sealed(for: raw), writer.outlineWitness(for: raw), writer.modernFigureCount)
    }

    /// Read the actual generated PDF with the public platform parser. Some
    /// legacy tagging implementations emit unresolved structure-tree references;
    /// never return such a file merely because its painted pages look correct.
    static func validateGeneratedStructure(_ data: Data) throws {
        try Task.checkCancellation()
        guard let provider = CGDataProvider(data: data as CFData),
              let document = CGPDFDocument(provider), document.numberOfPages > 0,
              let catalog = document.catalog else { throw PinkhaDocumentExportError.exportFailed }
        var structure: CGPDFDictionaryRef?
        guard CGPDFDictionaryGetDictionary(catalog, "StructTreeRoot", &structure),
              let structure else { throw PinkhaDocumentExportError.exportFailed }
        var parents: CGPDFDictionaryRef?
        guard CGPDFDictionaryGetDictionary(structure, "ParentTree", &parents),
              parents != nil else { throw PinkhaDocumentExportError.exportFailed }
        var identifiers: CGPDFObjectRef?
        if CGPDFDictionaryGetObject(structure, "IDTree", &identifiers) {
            var resolved: CGPDFDictionaryRef?
            guard CGPDFDictionaryGetDictionary(structure, "IDTree", &resolved),
                  resolved != nil else { throw PinkhaDocumentExportError.exportFailed }
        }
    }


    /// Resolves validated half-open source spans once in boundary order. A
    /// count per raw style bit preserves overlapping/unknown OptionSet bits;
    /// the minimum original link index preserves first-link masking semantics.
    private struct InlineStyleSweep {
        struct Run {
            let range: NSRange
            let styles: PinkhaAuthoringInlineStyle
            let link: URL?
            let textColor: PinkhaAuthoringTextColor?
        }
        private struct Event {
            let offset: Int
            let span: Int
            let starts: Bool
        }
        private let spans: [PinkhaAuthoringSpan]
        private let events: [Event]
        private var eventIndex = 0
        private var position = 0
        private var bitCounts = Array(repeating: 0, count: UInt.bitWidth)
        private var activeBits: UInt = 0
        private var active: [Bool]
        private var linkHeap: [Int] = []
        private var colorHeap: [Int] = []

        init(_ spans: [PinkhaAuthoringSpan]) {
            self.spans = spans
            active = Array(repeating: false, count: spans.count)
            var events: [Event] = []
            events.reserveCapacity(spans.count * 2)
            for (index, span) in spans.enumerated() {
                events.append(.init(offset: span.range.location, span: index, starts: true))
                events.append(.init(offset: NSMaxRange(span.range), span: index, starts: false))
            }
            self.events = events.sorted {
                if $0.offset != $1.offset { return $0.offset < $1.offset }
                if $0.starts != $1.starts { return !$0.starts }
                return $0.span < $1.span
            }
        }

        mutating func next(length: Int) -> Run? {
            guard position < length else { return nil }
            while eventIndex < events.count, events[eventIndex].offset == position {
                let event = events[eventIndex]
                let span = spans[event.span]
                active[event.span] = event.starts
                var bits = UInt(bitPattern: span.styles.rawValue)
                while bits != 0 {
                    let bit = bits.trailingZeroBitCount
                    let mask = UInt(1) << bit
                    bitCounts[bit] += event.starts ? 1 : -1
                    if bitCounts[bit] > 0 { activeBits |= mask } else { activeBits &= ~mask }
                    bits &= bits - 1
                }
                if event.starts, span.link != nil { insertLink(event.span) }
                if event.starts, span.textColor != nil { insertColor(event.span) }
                eventIndex += 1
            }
            while let first = linkHeap.first, !active[first] { removeFirstLink() }
            while let last = colorHeap.first, !active[last] { removeFirstColor() }
            // Snapshot validation guarantees nonempty, in-bounds ranges, so
            // after all events here the next event strictly advances.
            let end = eventIndex < events.count ? events[eventIndex].offset : length
            let range = NSRange(location: position, length: end - position)
            position = end
            return Run(range: range, styles: .init(rawValue: Int(bitPattern: activeBits)),
                       link: linkHeap.first.flatMap { spans[$0].link },
                       textColor: colorHeap.first.flatMap { spans[$0].textColor })
        }

        private mutating func insertLink(_ index: Int) {
            linkHeap.append(index)
            var child = linkHeap.count - 1
            while child > 0 {
                let parent = (child - 1) / 2
                guard linkHeap[child] < linkHeap[parent] else { break }
                linkHeap.swapAt(child, parent)
                child = parent
            }
        }

        private mutating func removeFirstLink() {
            let last = linkHeap.removeLast()
            guard !linkHeap.isEmpty else { return }
            linkHeap[0] = last
            var parent = 0
            while parent * 2 + 1 < linkHeap.count {
                var child = parent * 2 + 1
                if child + 1 < linkHeap.count, linkHeap[child + 1] < linkHeap[child] { child += 1 }
                guard linkHeap[child] < linkHeap[parent] else { break }
                linkHeap.swapAt(child, parent)
                parent = child
            }
        }

        // Native foreground precedence is the last original active color,
        // independently of style and first-link precedence.
        private mutating func insertColor(_ index: Int) {
            colorHeap.append(index)
            var child = colorHeap.count - 1
            while child > 0 {
                let parent = (child - 1) / 2
                guard colorHeap[child] > colorHeap[parent] else { break }
                colorHeap.swapAt(child, parent)
                child = parent
            }
        }

        private mutating func removeFirstColor() {
            let last = colorHeap.removeLast()
            guard !colorHeap.isEmpty else { return }
            colorHeap[0] = last
            var parent = 0
            while parent * 2 + 1 < colorHeap.count {
                var child = parent * 2 + 1
                if child + 1 < colorHeap.count, colorHeap[child + 1] > colorHeap[child] { child += 1 }
                guard colorHeap[child] > colorHeap[parent] else { break }
                colorHeap.swapAt(child, parent)
                parent = child
            }
        }
    }

    private struct Reference { let offset: Int; let number: Int }

    private struct TableRowDrawing {
        let box: CGRect
        let columns: Int
        let header: Bool
        let isEmpty: Bool
        let tableID: String
        let rowID: String
        let cellFrames: [Range<Int>]
        let cellOriginals: [String?]
        let cellSourceRanges: [Range<Int>]
    }

    private struct ImageDrawing {
        let image: CGImage
        let box: CGRect
        let fileName: String
        let orientation: PinkhaAuthoringImage.Orientation
    }

    private enum DrawingItem {
        case text(Int)
        case table(Int)
        case image(Int)
    }

    /// A captured image is one atomic layout item. Its complete decoded pixels
    /// keep their aspect ratio, and it moves to the next page rather than being
    /// squeezed into the remaining space or silently clipped.
    private final class ImageLayout {
        let image: CGImage
        let fileName: String
        let orientation: PinkhaAuthoringImage.Orientation
        let displaySize: CGSize
        let alignment: PinkhaAuthoringAlignment
        let rtl: Bool
        let maximumHeight: CGFloat
        let spacing: CGFloat

        init(_ payload: PinkhaAuthoringImage, alignment: PinkhaAuthoringAlignment,
             rtl: Bool, maximumHeight: CGFloat, spacing: CGFloat) throws {
            try Task.checkCancellation()
            guard let source = CGImageSourceCreateWithData(payload.data as CFData, nil),
                  let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
                  image.width == payload.pixelWidth, image.height == payload.pixelHeight else {
                throw PinkhaDocumentExportError.exportFailed
            }
            self.image = image; self.fileName = payload.fileName
            self.orientation = payload.orientation
            self.displaySize = CGSize(width: payload.displayPixelWidth, height: payload.displayPixelHeight)
            self.alignment = alignment; self.rtl = rtl
            self.maximumHeight = maximumHeight; self.spacing = spacing
        }

        func size(width: CGFloat) throws -> CGSize {
            let scale = min(1, width / displaySize.width, maximumHeight / displaySize.height)
            guard scale.isFinite, scale > 0 else { throw PinkhaDocumentExportError.exportFailed }
            return CGSize(width: displaySize.width * scale, height: displaySize.height * scale)
        }

        func height(width: CGFloat) throws -> CGFloat { ceil(try size(width: width).height) + spacing }

        func drawing(in box: CGRect, pageHeight: CGFloat) throws -> ImageDrawing {
            let size = try size(width: box.width)
            let x: CGFloat
            switch alignment {
            case .left: x = box.minX
            case .right: x = box.maxX - size.width
            case .center: x = box.midX - size.width / 2
            case .automatic, .justified: x = rtl ? box.maxX - size.width : box.minX
            }
            return ImageDrawing(image: image,
                box: CGRect(x: x, y: pageHeight - box.minY - size.height, width: size.width, height: size.height),
                fileName: fileName, orientation: orientation)
        }
    }

    /// The attributed context may start within one original paragraph. Native
    /// line indices stay local to this exact context; sourceOffset identifies
    /// its unchanged position in the original layout. Only an artificial final
    /// lookahead line is excluded from rendering.
    private struct NativeTextFrame {
        let frame: CTFrame
        let text: NSAttributedString
        let sourceOffset: Int
        let lineCount: Int?

        init(frame: CTFrame, text: NSAttributedString, sourceOffset: Int, lineCount: Int? = nil) {
            self.frame = frame; self.text = text; self.sourceOffset = sourceOffset
            self.lineCount = lineCount
        }
    }

    private struct TextPage {
        let frames: [NativeTextFrame]
        let tableRows: [TableRowDrawing]
        let images: [ImageDrawing]
        let drawingOrder: [DrawingItem]
        let range: CFRange
        let usedHeight: CGFloat
    }

    /// Layout only: every materialized cell uses the same complete-paragraph
    /// CoreText engine as ordinary text. A missing native cell stays missing.
    private final class TableRowLayout {
        private struct Fragment {
            let width: CGFloat
            let height: CGFloat
            let ranges: [Range<Int>]
        }

        let tableID: String
        let id: String
        let cells: [ParagraphLayout?]
        let isHeader: Bool
        /// Paints the first cell on the right. Cells, frames and tags keep the stored order.
        let isRightToLeft: Bool
        private let padding: CGFloat = 6
        private let fragment: Fragment?

        init(tableID: String, id: String, cells: [ParagraphLayout?], isHeader: Bool, isRightToLeft: Bool) {
            self.tableID = tableID; self.id = id; self.cells = cells; self.isHeader = isHeader
            self.isRightToLeft = isRightToLeft
            fragment = nil
        }

        private init(original: TableRowLayout, fragment: Fragment) {
            tableID = original.tableID; id = original.id; cells = original.cells
            isHeader = original.isHeader; isRightToLeft = original.isRightToLeft; self.fragment = fragment
        }

        func height(width: CGFloat) throws -> CGFloat {
            if let fragment {
                guard width == fragment.width else { throw PinkhaDocumentExportError.exportFailed }
                return fragment.height
            }
            let columnWidth = width / CGFloat(cells.count)
            let innerWidth = columnWidth - padding * 2
            guard innerWidth.isFinite, innerWidth > 0 else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native table columns leave no text width in the PDF page.")
            }
            var height: CGFloat = 16
            for cell in cells {
                try Task.checkCancellation()
                if let cell { height = max(height, try cell.height(width: innerWidth)) }
            }
            return ceil(height + padding * 2)
        }

        /// Only a row taller than a fresh page gets continuation carriers.
        /// Every carrier shares the complete original cell typesetters and IDs;
        /// the visible UTF-16 ranges never become replacement source blocks.
        func fragments(width: CGFloat, maximumHeight: CGFloat) throws -> [TableRowLayout] {
            guard fragment == nil, maximumHeight.isFinite, maximumHeight > padding * 2 else {
                throw PinkhaDocumentExportError.exportFailed
            }
            if try height(width: width) <= maximumHeight { return [self] }
            let budget = floor(maximumHeight)
            let innerWidth = width / CGFloat(cells.count) - padding * 2
            let inner = CGRect(x: padding, y: padding, width: innerWidth, height: budget - padding * 2)
            var offsets = Array(repeating: 0, count: cells.count)
            var result: [TableRowLayout] = []
            while cells.enumerated().contains(where: { offsets[$0.offset] < ($0.element?.text.length ?? 0) }) {
                try Task.checkCancellation()
                var ranges: [Range<Int>] = []
                var allFinished = true
                var used: CGFloat = 16
                var advanced = false
                for (column, cell) in cells.enumerated() {
                    try Task.checkCancellation()
                    let start = offsets[column]
                    guard let cell, start < cell.text.length else {
                        ranges.append(start..<start)
                        continue
                    }
                    let page = try cell.makePage(from: start, in: inner)
                    let end = start + page.range.length
                    guard page.range.location == start, end > start, end <= cell.text.length else {
                        throw PinkhaDocumentExportError.unsupportedBlock("Native table row \(id) cannot advance its original cell text on a fresh PDF page.")
                    }
                    ranges.append(start..<end)
                    offsets[column] = end
                    advanced = true
                    allFinished = allFinished && end == cell.text.length
                    used = max(used, page.usedHeight)
                }
                guard advanced else { throw PinkhaDocumentExportError.exportFailed }
                // Incomplete cells keep the exact planning height. The final
                // fragment may release unused space to the next original row.
                let height = allFinished ? min(budget, ceil(used + padding * 2)) : budget
                result.append(TableRowLayout(original: self,
                    fragment: Fragment(width: width, height: height, ranges: ranges)))
            }
            guard !result.isEmpty else { throw PinkhaDocumentExportError.exportFailed }
            return result
        }

        var sourceRanges: [Range<Int>] {
            fragment?.ranges ?? cells.map { 0..<($0?.text.length ?? 0) }
        }

        func containsReference(at offset: Int, column: Int) -> Bool {
            fragment?.ranges[column].contains(offset) ?? true
        }

        func frames(in box: CGRect) throws -> (frames: [NativeTextFrame], cells: [Range<Int>]) {
            let width = box.width / CGFloat(cells.count)
            var frames: [NativeTextFrame] = []
            var cellFrames: [Range<Int>] = []
            for (column, cell) in cells.enumerated() {
                try Task.checkCancellation()
                let start = frames.count
                guard let cell else { cellFrames.append(start..<start); continue }
                let range = fragment?.ranges[column] ?? (0..<cell.text.length)
                guard !range.isEmpty else { cellFrames.append(start..<start); continue }
                let position = isRightToLeft ? cells.count - 1 - column : column
                let inner = CGRect(x: box.minX + CGFloat(position) * width + padding,
                    y: box.minY + padding, width: width - padding * 2, height: box.height - padding * 2)
                let page = try cell.makePage(from: range.lowerBound, in: inner)
                guard page.range.location == range.lowerBound, page.range.length == range.count else {
                    throw PinkhaDocumentExportError.unsupportedBlock("Native table row \(id) cannot fit its complete planned cell text in the PDF page.")
                }
                frames.append(contentsOf: page.frames)
                cellFrames.append(start..<frames.count)
            }
            return (frames, cellFrames)
        }
    }

    /// Keep CoreText's work limit enabled. Try the complete original paragraph
    /// first. Only a refused, precisely admitted plain Hebrew paragraph may use
    /// bounded original context; all paragraph identities and source offsets
    /// remain intact through native line and page layout.
    private final class ParagraphLayout {
        let text: NSAttributedString
        let pageHeight: CGFloat
        let paragraphSpacing: CGFloat
        let ranges: [NSRange]
        private enum ParagraphSource {
            case complete(CTFramesetter)
            case bounded(BoundedParagraph)
        }
        private var sources: [Int: ParagraphSource] = [:]
        var boundedParagraphCount: Int {
            sources.values.reduce(0) { total, source in
                if case .bounded = source { return total + 1 }
                return total
            }
        }

        /// A strictly admitted original paragraph retains its complete source.
        /// Native windows supply shaping context only; their final lookahead line
        /// never becomes a rendered or persisted replacement paragraph.
        private final class BoundedParagraph {
            private struct Window {
                let range: NSRange
                let text: NSAttributedString
                let setter: CTFramesetter
            }
            struct Page {
                let frames: [NativeTextFrame]
                let range: CFRange
                let usedHeight: CGFloat
            }
            let text: NSAttributedString
            let pageHeight: CGFloat
            let paragraphSpacing: CGFloat
            private var recent: [Window] = []
            private var heights: [CGFloat: CGFloat] = [:]
            private static let limit = 4096

            init(_ text: NSAttributedString, pageHeight: CGFloat, paragraphSpacing: CGFloat) {
                self.text = text; self.pageHeight = pageHeight
                self.paragraphSpacing = paragraphSpacing
            }

            /// Only the original note-number metadata can admit ASCII prefix
            /// digits. Ordinary body digits or an unrelated link are not a root.
            private struct GeneratedRootPrefix {
                let digits: NSRange
                let length: Int
                let destination: String
                let target: String
                let hasNumberedList: Bool
            }

            private static func generatedRootPrefix(_ text: NSAttributedString,
                                                    paragraphSpacing: CGFloat) -> GeneratedRootPrefix? {
                guard paragraphSpacing == 5 else { return nil }
                let string = text.string as NSString
                func positiveNumber(at start: Int) -> (number: String, end: Int)? {
                    var end = start
                    while end < string.length, (0x30...0x39).contains(string.character(at: end)) { end += 1 }
                    guard end > start, end + 2 <= string.length,
                          string.character(at: end) == 0x2E,
                          string.character(at: end + 1) == 0x20 else { return nil }
                    let number = string.substring(with: NSRange(location: start, length: end - start))
                    guard let value = Int(number), value > 0, String(value) == number else { return nil }
                    return (number, end + 2)
                }
                guard let note = positiveNumber(at: 0) else { return nil }
                let digits = NSRange(location: 0, length: note.number.utf16.count)
                let destination = "pinkha-footnote-\(note.number)"
                let target = "pinkha-footnote-reference-\(note.number)"
                var destinationRange = NSRange(), targetRange = NSRange()
                guard text.attribute(destinationKey, at: 0, effectiveRange: &destinationRange) as? String == destination,
                      text.attribute(targetKey, at: 0, effectiveRange: &targetRange) as? String == target,
                      destinationRange == digits, targetRange == digits else { return nil }
                let list = positiveNumber(at: note.end)
                return GeneratedRootPrefix(digits: digits, length: list?.end ?? note.end,
                    destination: destination, target: target, hasNumberedList: list != nil)
            }

            /// These are the same seven settings as the original right-aligned
            /// 9.5-point footnote factory. A generated root must equal that exact
            /// original style before a temporary continuation style is created.
            private static func rootParagraphStyle(firstLineIndent: CGFloat,
                                                   continuationIndent: CGFloat) -> CTParagraphStyle {
                var direction = CTWritingDirection.rightToLeft
                var alignment = CTTextAlignment.right
                var spacing: CGFloat = 5
                var lineSpacing: CGFloat = 1.5
                var head = continuationIndent
                var tail: CGFloat = 0
                var firstLine = firstLineIndent
                return withUnsafePointer(to: &direction) { directionPtr in
                    withUnsafePointer(to: &alignment) { alignmentPtr in
                        withUnsafePointer(to: &spacing) { spacingPtr in
                            withUnsafePointer(to: &lineSpacing) { linePtr in
                                withUnsafePointer(to: &head) { headPtr in
                                    withUnsafePointer(to: &tail) { tailPtr in
                                        withUnsafePointer(to: &firstLine) { firstPtr in
                                            let settings = [
                                                CTParagraphStyleSetting(spec: .baseWritingDirection, valueSize: MemoryLayout<CTWritingDirection>.size, value: directionPtr),
                                                CTParagraphStyleSetting(spec: .alignment, valueSize: MemoryLayout<CTTextAlignment>.size, value: alignmentPtr),
                                                CTParagraphStyleSetting(spec: .paragraphSpacing, valueSize: MemoryLayout<CGFloat>.size, value: spacingPtr),
                                                CTParagraphStyleSetting(spec: .lineSpacingAdjustment, valueSize: MemoryLayout<CGFloat>.size, value: linePtr),
                                                CTParagraphStyleSetting(spec: .headIndent, valueSize: MemoryLayout<CGFloat>.size, value: headPtr),
                                                CTParagraphStyleSetting(spec: .tailIndent, valueSize: MemoryLayout<CGFloat>.size, value: tailPtr),
                                                CTParagraphStyleSetting(spec: .firstLineHeadIndent, valueSize: MemoryLayout<CGFloat>.size, value: firstPtr)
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

            static func admits(_ text: NSAttributedString, paragraphSpacing: CGFloat) -> Bool {
                let fontSize: CGFloat
                let lineSpacing: CGFloat
                switch paragraphSpacing {
                case 5: fontSize = 9.5; lineSpacing = 1.5
                case 8: fontSize = 12; lineSpacing = 3
                default: return false
                }
                guard text.length > limit,
                      text.string.utf16.count == text.length else { return false }
                let generatedRoot = generatedRootPrefix(text, paragraphSpacing: paragraphSpacing)
                let scalars = Array(text.string.unicodeScalars)
                var sawLetter = false, attachedToBase = false
                var hasHebrewPunctuation = false
                for (index, scalar) in scalars.enumerated() {
                    // This prefix is ASCII, so its scalar and UTF-16 lengths
                    // coincide. The source body keeps every original filter.
                    if index < (generatedRoot?.length ?? 0) { continue }
                    switch scalar.value {
                    case 0x05D0...0x05EA:
                        sawLetter = true; attachedToBase = true
                    case 0x0591...0x05BD, 0x05BF, 0x05C1...0x05C2, 0x05C4...0x05C5, 0x05C7:
                        guard attachedToBase else { return false }
                    case 0x05BE, 0x05C0, 0x05C3, 0x05F3, 0x05F4:
                        // These five punctuation scalars have strong RTL bidi
                        // direction; they are not bases for combining marks.
                        // Keep this extension on the plain body12/8/3 profile.
                        guard paragraphSpacing == 8 else { return false }
                        hasHebrewPunctuation = true
                        attachedToBase = false
                    case 0x20, 0x2E:
                        attachedToBase = false
                    case 0x0A where index == scalars.count - 1:
                        attachedToBase = false
                    default: return false
                    }
                }
                guard sawLetter, scalars.last?.value == 0x0A else { return false }
                let first = text.attributes(at: 0, effectiveRange: nil)
                guard let fontValue = first[fontKey] as AnyObject?,
                      CFGetTypeID(fontValue) == CTFontGetTypeID(),
                      let styleValue = first[paragraphKey] as AnyObject?,
                      CFGetTypeID(styleValue) == CTParagraphStyleGetTypeID() else { return false }
                let font = fontValue as! CTFont
                let style = styleValue as! CTParagraphStyle
                // Only the exact original factories for the already-proved
                // body12/8/3 or footnote9.5/5/1.5 profile are eligible.
                let originalFonts: [CTFont] = [
                    PinkhaPDFExport.font(size: fontSize),
                    PinkhaPDFExport.font(size: fontSize, styles: [.bold]),
                    PinkhaPDFExport.font(size: fontSize, styles: [.italic]),
                    PinkhaPDFExport.font(size: fontSize, styles: [.bold, .italic])
                ]
                guard CTFontGetSize(font) == fontSize,
                      originalFonts.contains(where: { CFEqual(font, $0) }) else { return false }
                if hasHebrewPunctuation, !CFEqual(font, originalFonts[0]) { return false }
                var direction = CTWritingDirection.natural
                var alignment = CTTextAlignment.natural
                guard CTParagraphStyleGetValueForSpecifier(style, .baseWritingDirection,
                    MemoryLayout<CTWritingDirection>.size, &direction), direction == .rightToLeft,
                      CTParagraphStyleGetValueForSpecifier(style, .alignment,
                    MemoryLayout<CTTextAlignment>.size, &alignment), alignment == .right else { return false }
                let metrics: [(CTParagraphStyleSpecifier, CGFloat)] = [
                    (.paragraphSpacing, paragraphSpacing), (.lineSpacingAdjustment, lineSpacing),
                    (.tailIndent, 0), (.firstLineHeadIndent, 0)
                ]
                for (key, expected) in metrics {
                    var actual: CGFloat = .nan
                    guard CTParagraphStyleGetValueForSpecifier(style, key, MemoryLayout<CGFloat>.size, &actual),
                          actual == expected else { return false }
                }
                var allowed: Set<NSAttributedString.Key> = [
                    fontKey, paragraphKey, colorKey, indentationKey, rightToLeftKey,
                    .underlineStyle, .strikethroughStyle
                ]
                if generatedRoot != nil { allowed.formUnion([destinationKey, targetKey]) }
                let black = CGColor(gray: 0, alpha: 1)
                let originalIndent = first[indentationKey] as? NSNumber
                let originalRTL = first[rightToLeftKey] as? Bool
                guard originalRTL == nil || originalRTL == true else { return false }
                var admitted = true
                text.enumerateAttributes(in: NSRange(location: 0, length: text.length), options: []) { values, range, stop in
                    guard Set(values.keys).isSubset(of: allowed),
                          let nextFont = values[fontKey] as AnyObject?,
                          CFGetTypeID(nextFont) == CTFontGetTypeID(),
                          originalFonts.contains(where: { CFEqual(nextFont, $0) }),
                          (!hasHebrewPunctuation || CFEqual(nextFont, originalFonts[0])),
                          (!hasHebrewPunctuation || (values[.underlineStyle] == nil && values[.strikethroughStyle] == nil)),
                          let nextStyle = values[paragraphKey] as AnyObject?,
                          CFGetTypeID(nextStyle) == CTParagraphStyleGetTypeID(), CFEqual(nextStyle, style),
                          values[indentationKey] as? NSNumber == originalIndent,
                          values[rightToLeftKey] as? Bool == originalRTL else {
                        admitted = false; stop.pointee = true; return
                    }
                    if let generatedRoot {
                        if range.location < generatedRoot.digits.length {
                            guard NSMaxRange(range) <= generatedRoot.digits.length,
                                  values[destinationKey] as? String == generatedRoot.destination,
                                  values[targetKey] as? String == generatedRoot.target else {
                                admitted = false; stop.pointee = true; return
                            }
                        } else if values[destinationKey] != nil || values[targetKey] != nil {
                            admitted = false; stop.pointee = true; return
                        }
                    }
                    let decorationKeys: [NSAttributedString.Key] = [.underlineStyle, .strikethroughStyle]
                    for key in decorationKeys {
                        if let value = values[key] as AnyObject? {
                            guard CFGetTypeID(value) == CFNumberGetTypeID() else {
                                admitted = false; stop.pointee = true; return
                            }
                            let number = value as! CFNumber
                            var raw: Int64 = 0
                            guard !CFNumberIsFloatType(number),
                                  CFNumberGetValue(number, .sInt64Type, &raw),
                                  raw == Int64(NSUnderlineStyle.single.rawValue) else {
                                admitted = false; stop.pointee = true; return
                            }
                        }
                    }
                    if let color = values[colorKey] as AnyObject? {
                        if CFGetTypeID(color) != CGColor.typeID || !CFEqual(color, black) {
                            admitted = false; stop.pointee = true
                        }
                    } else if range.location != text.length - 1 || range.length != 1 {
                        admitted = false; stop.pointee = true
                    }
                }
                guard admitted else { return false }
                var head: CGFloat = .nan
                guard CTParagraphStyleGetValueForSpecifier(style, .headIndent,
                    MemoryLayout<CGFloat>.size, &head) else { return false }
                guard let generatedRoot else { return head == 0 }
                // A note root is relative to itself. Descendant indentation
                // remains on the separately qualified original Hebrew path.
                guard originalIndent?.doubleValue == 0, originalRTL == true else { return false }
                var continuation: CGFloat = 0
                if generatedRoot.hasNumberedList {
                    // Reproduce the original two measurements: attributed()
                    // first measures the list prefix with its zero-indent
                    // style, then render() measures the combined note/list
                    // prefix with that original intermediate paragraph style.
                    let noteEnd = generatedRoot.digits.length + 2
                    let list = NSMutableAttributedString(attributedString: text.attributedSubstring(
                        from: NSRange(location: noteEnd, length: generatedRoot.length - noteEnd)))
                    list.addAttribute(paragraphKey,
                        value: rootParagraphStyle(firstLineIndent: 0, continuationIndent: 0),
                        range: NSRange(location: 0, length: list.length))
                    let listIndent = CGFloat(CTLineGetTypographicBounds(
                        CTLineCreateWithAttributedString(list), nil, nil, nil))
                    guard listIndent.isFinite, listIndent > 0 else { return false }
                    let prefix = NSMutableAttributedString(attributedString: text.attributedSubstring(
                        from: NSRange(location: 0, length: generatedRoot.length)))
                    prefix.addAttribute(paragraphKey,
                        value: rootParagraphStyle(firstLineIndent: 0, continuationIndent: listIndent),
                        range: NSRange(location: 0, length: prefix.length))
                    continuation = CGFloat(CTLineGetTypographicBounds(
                        CTLineCreateWithAttributedString(prefix), nil, nil, nil))
                    guard continuation.isFinite, continuation > 0 else { return false }
                }
                return head == continuation && CFEqual(style,
                    rootParagraphStyle(firstLineIndent: 0, continuationIndent: continuation))
            }

            /// Continuations use boundaries selected by an actual native line.
            /// Plain-body Hebrew maqaf can end that line without a following
            /// space. Artificial context windows still end at ordinary spaces.
            private func admitsNativeContinuation(at offset: Int) -> Bool {
                guard offset > 0, offset <= text.length else { return false }
                let previous = (text.string as NSString).character(at: offset - 1)
                return previous == 0x20 || (paragraphSpacing == 8 && previous == 0x05BE)
            }

            private func window(from start: Int) throws -> Window {
                try Task.checkCancellation()
                let string = text.string as NSString
                guard start >= 0, start < text.length,
                      start == 0 || admitsNativeContinuation(at: start) else {
                    throw PinkhaDocumentExportError.unsupportedBlock("The original paragraph has no proved bounded context boundary.")
                }
                // A native line may end after maqaf within a compound. Keep
                // that compound's original prefix as shaping context, while
                // the native frame starts at the actual continuation offset.
                var contextStart = start
                while contextStart > 0, string.character(at: contextStart - 1) != 0x20 {
                    contextStart -= 1
                }
                if let saved = recent.first(where: { $0.range.location == contextStart }) { return saved }
                var end = min(text.length, contextStart + Self.limit)
                if end < text.length {
                    while end > contextStart, string.character(at: end - 1) != 0x20 { end -= 1 }
                }
                guard end > start, end - contextStart <= Self.limit else {
                    throw PinkhaDocumentExportError.unsupportedBlock("The original paragraph has no safe bounded ordinary-space context.")
                }
                let range = NSRange(location: contextStart, length: end - contextStart)
                let substring = text.attributedSubstring(from: range)
                let original: NSAttributedString
                if start > 0,
                   let root = Self.generatedRootPrefix(text, paragraphSpacing: paragraphSpacing),
                   root.hasNumberedList {
                    guard let value = text.attribute(paragraphKey, at: 0, effectiveRange: nil) as AnyObject?,
                          CFGetTypeID(value) == CTParagraphStyleGetTypeID() else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let style = value as! CTParagraphStyle
                    var head: CGFloat = .nan
                    guard CTParagraphStyleGetValueForSpecifier(style, .headIndent,
                        MemoryLayout<CGFloat>.size, &head), head.isFinite, head > 0,
                          CFEqual(style, Self.rootParagraphStyle(firstLineIndent: 0, continuationIndent: head)) else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let continuation = NSMutableAttributedString(attributedString: substring)
                    continuation.addAttribute(paragraphKey,
                        value: Self.rootParagraphStyle(firstLineIndent: head, continuationIndent: head),
                        range: NSRange(location: 0, length: continuation.length))
                    original = continuation
                } else {
                    original = substring
                }
                guard let typesetter = CTTypesetterCreateWithAttributedStringAndOptions(original, nil) else {
                    throw PinkhaDocumentExportError.unsupportedBlock("CoreText refused a bounded original paragraph context.")
                }
                let result = Window(range: range, text: original,
                                    setter: CTFramesetterCreateWithTypesetter(typesetter))
                recent.append(result)
                if recent.count > 2 { recent.removeFirst() }
                return result
            }

            private func lineEnd(_ line: CTLine, window: Window) throws -> Int {
                let range = CTLineGetStringRange(line)
                let end = window.range.location + range.location + range.length
                guard range.location >= 0, range.length > 0, end > window.range.location,
                      end <= NSMaxRange(window.range),
                      end == text.length || admitsNativeContinuation(at: end) else {
                    throw PinkhaDocumentExportError.unsupportedBlock("A native line would split unproved original paragraph context.")
                }
                return end
            }

            func page(from start: Int, in box: CGRect, sourceOffset: Int) throws -> Page {
                var frames: [NativeTextFrame] = []
                var cursor = start, top = box.minY
                var expectedFirstBaseline: CGFloat?
                while cursor < text.length, top < box.maxY {
                    try Task.checkCancellation()
                    let context = try window(from: cursor)
                    let localStart = cursor - context.range.location
                    let remaining = CGRect(x: box.minX, y: top, width: box.width, height: box.maxY - top)
                    let path = CGRect(x: remaining.minX, y: pageHeight - remaining.maxY,
                                      width: remaining.width, height: remaining.height)
                    let frame = CTFramesetterCreateFrame(context.setter, CFRange(location: localStart, length: 0),
                                                         CGPath(rect: path, transform: nil), nil)
                    let visible = CTFrameGetVisibleStringRange(frame)
                    guard visible.location == localStart, visible.length >= 0,
                          visible.length <= context.text.length - localStart else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    if visible.length == 0 { break }
                    let lines = CTFrameGetLines(frame) as! [CTLine]
                    guard !lines.isEmpty else { throw PinkhaDocumentExportError.exportFailed }
                    var origins = [CGPoint](repeating: .zero, count: lines.count)
                    CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
                    if let expectedFirstBaseline {
                        guard path.minY + origins[0].y == expectedFirstBaseline else {
                            throw PinkhaDocumentExportError.unsupportedBlock("Bounded native paragraph baselines do not continue exactly.")
                        }
                    }
                    let artificialEnd = NSMaxRange(context.range) < text.length && visible.location + visible.length == context.text.length
                    let count = lines.count - (artificialEnd ? 1 : 0)
                    guard count > 0 else {
                        throw PinkhaDocumentExportError.unsupportedBlock("Bounded paragraph context has no complete line before lookahead.")
                    }
                    var end = cursor
                    for line in lines.prefix(count) {
                        let range = CTLineGetStringRange(line)
                        guard context.range.location + range.location == end else {
                            throw PinkhaDocumentExportError.exportFailed
                        }
                        end = try lineEnd(line, window: context)
                    }
                    frames.append(.init(frame: frame, text: context.text,
                        sourceOffset: sourceOffset + context.range.location, lineCount: count))
                    cursor = end
                    if artificialEnd {
                        let advance = origins[0].y - origins[count].y
                        guard advance.isFinite, advance > 0, top + advance > top else {
                            throw PinkhaDocumentExportError.exportFailed
                        }
                        // This is the real next native baseline from the same
                        // frame, not paragraph spacing or an inferred font pitch.
                        expectedFirstBaseline = path.minY + origins[count].y
                        top += advance
                        continue
                    }
                    if cursor == text.length {
                        let height = try ParagraphLayout.usedHeight(frame, setter: context.setter, localStart: localStart,
                            visibleLength: visible.length, in: remaining, paragraphSpacing: paragraphSpacing,
                            precedingHeight: top - box.minY)
                        return Page(frames: frames, range: CFRange(location: start, length: cursor - start),
                                    usedHeight: height)
                    }
                    break // the actual physical page, not the source window, ended
                }
                return Page(frames: frames, range: CFRange(location: start, length: cursor - start),
                            usedHeight: max(0, top - box.minY))
            }

            func height(width: CGFloat) throws -> CGFloat {
                if let cached = heights[width] { return cached }
                var cursor = 0
                var advance: CGFloat = 0
                var firstInset: CGFloat?
                while cursor < text.length {
                    try Task.checkCancellation()
                    let context = try window(from: cursor)
                    let localStart = cursor - context.range.location
                    let size = CTFramesetterSuggestFrameSizeWithConstraints(context.setter,
                        CFRange(location: localStart, length: 0), nil,
                        CGSize(width: width, height: .greatestFiniteMagnitude), nil)
                    guard size.height.isFinite, size.height > 0 else { throw PinkhaDocumentExportError.exportFailed }
                    let height = max(pageHeight, ceil(size.height + paragraphSpacing + 1))
                    let path = CGPath(rect: CGRect(x: 0, y: 0, width: width, height: height), transform: nil)
                    let frame = CTFramesetterCreateFrame(context.setter, CFRange(location: localStart, length: 0), path, nil)
                    let visible = CTFrameGetVisibleStringRange(frame)
                    guard visible.location == localStart, visible.length == context.text.length - localStart else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    let lines = CTFrameGetLines(frame) as! [CTLine]
                    guard !lines.isEmpty else { throw PinkhaDocumentExportError.exportFailed }
                    var origins = [CGPoint](repeating: .zero, count: lines.count)
                    CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
                    let inset = height - origins[0].y
                    guard inset.isFinite, firstInset == nil || firstInset == inset else {
                        throw PinkhaDocumentExportError.unsupportedBlock("Bounded native paragraph metrics changed across context.")
                    }
                    firstInset = inset
                    if NSMaxRange(context.range) == text.length {
                        let result = ceil(advance + size.height + paragraphSpacing)
                        guard result.isFinite, result > 0 else { throw PinkhaDocumentExportError.exportFailed }
                        heights[width] = result
                        return result
                    }
                    guard lines.count > 1 else {
                        throw PinkhaDocumentExportError.unsupportedBlock("Bounded paragraph context has no measured lookahead.")
                    }
                    let step = origins[0].y - origins[lines.count - 1].y
                    guard step.isFinite, step > 0, advance + step > advance else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    advance += step
                    cursor = try lineEnd(lines[lines.count - 2], window: context)
                }
                throw PinkhaDocumentExportError.exportFailed
            }
        }


        init(_ text: NSAttributedString, pageHeight: CGFloat, paragraphSpacing: CGFloat) throws {
            self.text = text
            self.pageHeight = pageHeight
            self.paragraphSpacing = paragraphSpacing
            let string = text.string as NSString
            var ranges: [NSRange] = []
            var start = 0
            while start < string.length {
                try Task.checkCancellation()
                var end = 0
                string.getParagraphStart(nil, end: &end, contentsEnd: nil, for: NSRange(location: start, length: 0))
                guard end > start else { throw PinkhaDocumentExportError.exportFailed }
                ranges.append(NSRange(location: start, length: end - start))
                start = end
            }
            self.ranges = ranges
        }

        private func source(_ index: Int) throws -> ParagraphSource {
            if let cached = sources[index] { return cached }
            try Task.checkCancellation()
            let paragraph = text.attributedSubstring(from: ranges[index])
            let result: ParagraphSource
            if let typesetter = CTTypesetterCreateWithAttributedStringAndOptions(paragraph, nil) {
                result = .complete(CTFramesetterCreateWithTypesetter(typesetter))
            } else if BoundedParagraph.admits(paragraph, paragraphSpacing: paragraphSpacing) {
                result = .bounded(BoundedParagraph(paragraph, pageHeight: pageHeight,
                                                   paragraphSpacing: paragraphSpacing))
            } else {
                throw PinkhaDocumentExportError.unsupportedBlock("CoreText could not safely lay out the complete native paragraph at UTF-16 offset \(ranges[index].location).")
            }
            sources[index] = result
            return result
        }

        private func paragraphBox(_ index: Int, in box: CGRect) throws -> CGRect {
            let offset = ranges[index].location
            let inset = (text.attribute(indentationKey, at: offset, effectiveRange: nil) as? NSNumber)?.doubleValue ?? 0
            guard inset.isFinite, inset >= 0, inset < Double(box.width) else {
                throw PinkhaDocumentExportError.unsupportedBlock("Native indentation leaves no text width in the PDF page.")
            }
            let rtl = text.attribute(rightToLeftKey, at: offset, effectiveRange: nil) as? Bool == true
            return CGRect(x: box.minX + (rtl ? 0 : CGFloat(inset)), y: box.minY,
                          width: box.width - CGFloat(inset), height: box.height)
        }

        private func keepsWithNext(_ index: Int) -> Bool {
            text.attribute(keepWithNextKey, at: ranges[index].location, effectiveRange: nil) as? Bool == true
        }

        /// Use the same original paragraph frames and advance as normal layout.
        /// The first body line is enough; a long body may continue on later pages.
        private func keepGroupFits(from first: Int, in box: CGRect) throws -> Bool {
            var top = box.minY
            var index = first
            while index < ranges.count {
                try Task.checkCancellation()
                guard top < box.maxY else { return false }
                let remaining = try paragraphBox(index, in:
                    CGRect(x: box.minX, y: top, width: box.width, height: box.maxY - top))
                let path = CGRect(x: remaining.minX, y: pageHeight - remaining.maxY,
                                  width: remaining.width, height: remaining.height)
                if let row = tableRow(index) {
                    return try row.height(width: remaining.width) <= remaining.height
                }
                if let image = image(index) {
                    return try image.height(width: remaining.width) <= remaining.height
                }
                switch try source(index) {
                case .complete(let setter):
                    let frame = CTFramesetterCreateFrame(setter, CFRange(location: 0, length: 0),
                                                         CGPath(rect: path, transform: nil), nil)
                    let visible = CTFrameGetVisibleStringRange(frame)
                    guard visible.length > 0 else { return false }
                    if !keepsWithNext(index) { return true }
                    guard visible.location == 0, visible.length == ranges[index].length else { return false }
                    top += try Self.usedHeight(frame, setter: setter, localStart: 0,
                        visibleLength: visible.length, in: remaining, paragraphSpacing: paragraphSpacing)
                case .bounded(let bounded):
                    let page = try bounded.page(from: 0, in: remaining, sourceOffset: ranges[index].location)
                    guard page.range.length > 0 else { return false }
                    if !keepsWithNext(index) { return true }
                    guard page.range.location == 0, page.range.length == ranges[index].length else { return false }
                    top += page.usedHeight
                }
                index += 1
            }
            return true
        }

        private static func usedHeight(_ frame: CTFrame, setter: CTFramesetter, localStart: Int,
                                       visibleLength: Int, in remaining: CGRect,
                                       paragraphSpacing: CGFloat, precedingHeight: CGFloat = 0) throws -> CGFloat {
            guard precedingHeight.isFinite, precedingHeight >= 0 else { throw PinkhaDocumentExportError.exportFailed }
            let size = CTFramesetterSuggestFrameSizeWithConstraints(setter, CFRange(location: localStart, length: visibleLength), nil,
                CGSize(width: remaining.width, height: .greatestFiniteMagnitude), nil)
            let lines = CTFrameGetLines(frame) as! [CTLine]
            var origins = [CGPoint](repeating: .zero, count: lines.count)
            CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
            var textHeight: CGFloat = 0
            if let last = lines.last, let origin = origins.last {
                var descent: CGFloat = 0
                _ = CTLineGetTypographicBounds(last, nil, &descent, nil)
                textHeight = remaining.height - origin.y + descent
            }
            // Context-window advances are part of this one original paragraph.
            // Round only once at its actual end, including a fractional advance.
            let used = ceil(precedingHeight + max(size.height, textHeight + paragraphSpacing))
            guard used.isFinite && used > 0 else { throw PinkhaDocumentExportError.exportFailed }
            return used
        }

        private func tableRow(_ index: Int) -> TableRowLayout? {
            text.attribute(tableRowKey, at: ranges[index].location, effectiveRange: nil) as? TableRowLayout
        }

        private func image(_ index: Int) -> ImageLayout? {
            text.attribute(imageKey, at: ranges[index].location, effectiveRange: nil) as? ImageLayout
        }

        private func paragraphIndex(at offset: Int) -> Int {
            var low = 0, high = ranges.count
            while low < high {
                let middle = (low + high) / 2
                if NSMaxRange(ranges[middle]) <= offset { low = middle + 1 } else { high = middle }
            }
            return low
        }

        /// Stop before the original paragraph that owns a deferred reference,
        /// including preceding headings that must stay with that paragraph.
        /// This is a source boundary, never a slice of its CoreText context.
        func boundaryBeforeKeepGroup(containing offset: Int) throws -> Int? {
            var index = paragraphIndex(at: offset)
            guard index < ranges.count, ranges[index].location <= offset else { return nil }
            while index > 0, keepsWithNext(index - 1) {
                try Task.checkCancellation()
                index -= 1
            }
            return ranges[index].location
        }

        func tableRowRange(at offset: Int) -> CFRange? {
            let index = paragraphIndex(at: offset)
            guard index < ranges.count, ranges[index].location == offset, tableRow(index) != nil else { return nil }
            return CFRange(location: offset, length: ranges[index].length)
        }

        func imageRange(at offset: Int) -> CFRange? {
            let index = paragraphIndex(at: offset)
            guard index < ranges.count, ranges[index].location == offset, image(index) != nil else { return nil }
            return CFRange(location: offset, length: ranges[index].length)
        }

        func makePage(from offset: Int, in box: CGRect, until endOffset: Int? = nil) throws -> TextPage {
            var frames: [NativeTextFrame] = []
            var tableRows: [TableRowDrawing] = []
            var images: [ImageDrawing] = []
            var drawingOrder: [DrawingItem] = []
            var cursor = offset
            var top = box.minY
            var index = paragraphIndex(at: offset)
            while index < ranges.count && top < box.maxY && cursor < (endOffset ?? text.length) {
                try Task.checkCancellation()
                let range = ranges[index]
                let available = CGRect(x: box.minX, y: top, width: box.width, height: box.maxY - top)
                let remaining = try paragraphBox(index, in: available)
                if let row = tableRow(index) {
                    let height = try row.height(width: remaining.width)
                    guard height <= remaining.height else { break }
                    let rowBox = CGRect(x: remaining.minX, y: remaining.minY, width: remaining.width, height: height)
                    let start = frames.count
                    let rendered = try row.frames(in: rowBox)
                    frames.append(contentsOf: rendered.frames)
                    drawingOrder.append(.table(tableRows.count))
                    tableRows.append(.init(box: CGRect(x: rowBox.minX, y: pageHeight - rowBox.maxY,
                        width: rowBox.width, height: rowBox.height), columns: row.cells.count,
                        header: row.isHeader, isEmpty: row.cells.allSatisfy { $0 == nil },
                        tableID: row.tableID, rowID: row.id, cellFrames: rendered.cells.map {
                            (start + $0.lowerBound)..<(start + $0.upperBound)
                        }, cellOriginals: row.cells.map { $0?.text.string }, cellSourceRanges: row.sourceRanges))
                    cursor = NSMaxRange(range)
                    top += height
                    index += 1
                    continue
                }
                if let image = image(index) {
                    let height = try image.height(width: remaining.width)
                    guard height <= remaining.height else { break }
                    drawingOrder.append(.image(images.count))
                    images.append(try image.drawing(in: remaining, pageHeight: pageHeight))
                    cursor = NSMaxRange(range)
                    top += height
                    index += 1
                    continue
                }
                let paragraph = text.attributedSubstring(from: range)
                let source = try source(index)
                let path = CGRect(x: remaining.minX, y: pageHeight - remaining.maxY, width: remaining.width, height: remaining.height)
                let localStart = cursor - range.location
                if localStart == 0, (!frames.isEmpty || !tableRows.isEmpty || !images.isEmpty), keepsWithNext(index) {
                    let fitsCurrent = try keepGroupFits(from: index, in: available)
                    if !fitsCurrent, try keepGroupFits(from: index, in: box) {
                        // Defer only from a nonempty page, and only when the
                        // complete group fits on a fresh page. Oversized groups
                        // retain the original incremental layout and progress.
                        break
                    }
                }
                if case .bounded(let bounded) = source {
                    let page = try bounded.page(from: localStart, in: remaining, sourceOffset: range.location)
                    guard page.range.location == localStart, page.range.length >= 0,
                          page.range.length <= range.length - localStart else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    guard page.range.length > 0 else { break }
                    for frame in page.frames {
                        drawingOrder.append(.text(frames.count))
                        frames.append(frame)
                    }
                    cursor += page.range.length
                    if cursor < NSMaxRange(range) { break }
                    top += page.usedHeight
                    index += 1
                    continue
                }
                guard case .complete(let setter) = source else { throw PinkhaDocumentExportError.exportFailed }
                let frame = CTFramesetterCreateFrame(setter, CFRange(location: localStart, length: 0), CGPath(rect: path, transform: nil), nil)
                let visible = CTFrameGetVisibleStringRange(frame)
                guard visible.length > 0 else { break }
                drawingOrder.append(.text(frames.count))
                frames.append(.init(frame: frame, text: paragraph, sourceOffset: range.location))
                cursor += visible.length
                if cursor < NSMaxRange(range) { break }
                top += try Self.usedHeight(frame, setter: setter, localStart: localStart,
                    visibleLength: visible.length, in: remaining, paragraphSpacing: paragraphSpacing)
                index += 1
            }
            return TextPage(frames: frames, tableRows: tableRows, images: images, drawingOrder: drawingOrder,
                            range: CFRange(location: offset, length: cursor - offset), usedHeight: max(0, top - box.minY))
        }

        func height(width: CGFloat) throws -> CGFloat {
            var height: CGFloat = 0
            for index in ranges.indices {
                try Task.checkCancellation()
                let box = try paragraphBox(index, in: CGRect(x: 0, y: 0, width: width, height: 1))
                if let row = tableRow(index) {
                    height += try row.height(width: box.width)
                    continue
                }
                if let image = image(index) {
                    height += try image.height(width: box.width)
                    continue
                }
                switch try source(index) {
                case .complete(let setter):
                    let size = CTFramesetterSuggestFrameSizeWithConstraints(setter, CFRange(location: 0, length: 0), nil,
                        CGSize(width: box.width, height: .greatestFiniteMagnitude), nil)
                    guard size.height.isFinite else { throw PinkhaDocumentExportError.exportFailed }
                    height += ceil(size.height + paragraphSpacing)
                case .bounded(let bounded):
                    height += try bounded.height(width: box.width)
                }
            }
            return height
        }
    }

    /// Native acceptance observes the same private paragraph layout used by
    /// the writer, including consumed source ranges and undrawn lookahead.
    struct NativeParagraphPageTrace {
        let range: CFRange
        let frames: [(frame: CTFrame, text: NSAttributedString, sourceOffset: Int, lineCount: Int)]
        let usedHeight: CGFloat
    }

    static func nativeParagraphPages(_ text: NSAttributedString, width: CGFloat,
                                     height: CGFloat, paragraphSpacing: CGFloat)
        throws -> (pages: [NativeParagraphPageTrace], boundedParagraphs: Int, measuredHeight: CGFloat) {
        guard width.isFinite, width > 0, height.isFinite, height > 0 else {
            throw PinkhaDocumentExportError.exportFailed
        }
        let layout = try ParagraphLayout(text, pageHeight: height, paragraphSpacing: paragraphSpacing)
        let measuredHeight = try layout.height(width: width)
        let box = CGRect(x: 0, y: 0, width: width, height: height)
        var pages: [NativeParagraphPageTrace] = []
        var offset = 0
        while offset < text.length {
            try Task.checkCancellation()
            let page = try layout.makePage(from: offset, in: box)
            guard page.range.location == offset, page.range.length > 0,
                  page.range.length <= text.length - offset else {
                throw PinkhaDocumentExportError.exportFailed
            }
            pages.append(.init(range: page.range, frames: page.frames.map {
                ($0.frame, $0.text, $0.sourceOffset, $0.lineCount ?? (CTFrameGetLines($0.frame) as! [CTLine]).count)
            }, usedHeight: page.usedHeight))
            offset += page.range.length
        }
        return (pages, layout.boundedParagraphCount, measuredHeight)
    }

    private struct PendingNotes { let layout: ParagraphLayout; let offset: Int }
    private typealias TaggedLineRenderer = (CTLine, String) throws -> Void
    private struct TaggedRenderers {
        let line: TaggedLineRenderer
        let emptyRow: (TableRowDrawing) throws -> Void
        let image: (ImageDrawing) throws -> Void
        let tableRow: ((TableRowDrawing) throws -> [TaggedLineRenderer])?

        init(line: @escaping TaggedLineRenderer,
             emptyRow: @escaping (TableRowDrawing) throws -> Void,
             image: @escaping (ImageDrawing) throws -> Void,
             tableRow: ((TableRowDrawing) throws -> [TaggedLineRenderer])? = nil) {
            self.line = line; self.emptyRow = emptyRow; self.image = image; self.tableRow = tableRow
        }
    }

    /// Native outline entries use the same first shaped line as the body.
    /// These identities are export-only; no source block or stored anchor changes.
    private final class OutlineNode {
        let source: PinkhaPDFLegacyStructure.OutlineWitness.Source
        let pageNumber: Int
        let ordinal: Int
        let actual: String
        let bounds: CGRect
        var children: [OutlineNode] = []
        var level: Int { source.level }

        init(source: PinkhaPDFLegacyStructure.OutlineWitness.Source, pageNumber: Int,
             ordinal: Int, actual: String, bounds: CGRect) {
            self.source = source; self.pageNumber = pageNumber
            self.ordinal = ordinal; self.actual = actual; self.bounds = bounds
        }

        var dictionary: [CFString: Any] {
            var result: [CFString: Any] = [
                kCGPDFOutlineTitle: source.title,
                kCGPDFOutlineDestination: pageNumber,
                kCGPDFOutlineDestinationRect: bounds.dictionaryRepresentation
            ]
            if !children.isEmpty { result[kCGPDFOutlineChildren] = children.map(\.dictionary) }
            return result
        }
    }

    private struct Writer {
        let snapshot: PinkhaDocumentExportSnapshot
        let projection: PinkhaFootnoteProjection
        let legacyTags: Bool
        let referencesByBlock: [String: [PinkhaFootnoteProjection.Entry]]
        let outlineIndicesByBlock: [String: Int]
        let page = CGRect(x: 0, y: 0, width: 595.28, height: 841.89)
        let content = CGRect(x: 54, y: 60, width: 487.28, height: 721.89)
        var references: [Reference] = []
        var notes: [Int: NSAttributedString] = [:]
        var destinations = Set<String>()
        var legacyTableCapture: PinkhaPDFLegacyStructure.TableCapture?
        var outlinePageNumber = 0
        var emittedOutlineNames = Set<String>()
        var outlineNodes: [OutlineNode] = []
        var outlineSources: [PinkhaPDFLegacyStructure.OutlineWitness.Source] = []
        var outlineSourcesByName: [String: PinkhaPDFLegacyStructure.OutlineWitness.Source] = [:]
        var outlineLineOrdinal = 0
        var modernFigureCount: Int?

        init(snapshot: PinkhaDocumentExportSnapshot, projection: PinkhaFootnoteProjection,
             legacyTags: Bool) {
            self.snapshot = snapshot
            self.projection = projection
            self.legacyTags = legacyTags
            outlineIndicesByBlock = Dictionary(uniqueKeysWithValues: snapshot.blocks.enumerated().map {
                ($0.element.id, $0.offset)
            })
            // Group once, preserving the original projection order within each
            // block. The same stable offset sort retains equal-position markers.
            referencesByBlock = Dictionary(grouping: projection.entries, by: \.referenceBlockID)
                .mapValues { entries in
                    entries.sorted { $0.referenceUTF16Offset < $1.referenceUTF16Offset }
                }
        }


        func outlineSource(_ block: PinkhaAuthoringBlock, generatedTitle: Bool = false)
            -> PinkhaPDFLegacyStructure.OutlineWitness.Source? {
            let level: Int
            switch block.style {
            case .title: level = 0
            case .heading(let value): level = value
            default: return nil
            }
            guard block.table == nil, block.image == nil,
                  !block.text.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
            if generatedTitle {
                return .init(name: "pinkha-outline-document-title", sourceID: nil, sourceIndex: nil,
                             title: block.text.text, level: level)
            }
            guard let index = outlineIndicesByBlock[block.id] else { return nil }
            return .init(name: "pinkha-outline-block-\(index)", sourceID: block.id, sourceIndex: index,
                         title: block.text.text, level: level)
        }

        func outlineWitness(for raw: Data) -> PinkhaPDFLegacyStructure.OutlineWitness? {
            guard !outlineNodes.isEmpty else { return nil }
            let lines = outlineNodes.map {
                PinkhaPDFLegacyStructure.OutlineWitness.Line(source: $0.source, page: $0.pageNumber,
                    ordinal: $0.ordinal, actual: $0.actual, bounds: $0.bounds,
                    point: CGPoint(x: $0.bounds.minX, y: $0.bounds.maxY))
            }
            return PinkhaPDFLegacyStructure.OutlineWitness(sources: outlineSources, lines: lines,
                rawDigest: Data()).sealed(for: raw)
        }

        mutating func render() throws -> Data {
            let body = NSMutableAttributedString(string: "")
            let byID = Dictionary(uniqueKeysWithValues: snapshot.blocks.map { ($0.id, $0) })
            let cellIDs = Set(snapshot.blocks.flatMap { $0.table?.materializedCellBlockIDs ?? [] })
            let blocks = snapshot.blocks.filter { !projection.bodyBlockIDs.contains($0.id) && !cellIDs.contains($0.id) }
            if !snapshot.title.isEmpty && !blocks.contains(where: { $0.style == .title }) {
                let title = try PinkhaAuthoringBlock(id: "export-title", text: PinkhaSemanticText(text: snapshot.title), style: .title)
                if let source = outlineSource(title, generatedTitle: true) { outlineSources.append(source) }
                body.append(attributed(title, footnote: false, generatedTitle: true))
            }
            for block in blocks {
                if let table = block.table {
                    for id in table.rows.flatMap(\.cellBlockIDs).compactMap({ $0 }) {
                        guard let cell = byID[id] else { throw PinkhaDocumentExportError.exportFailed }
                        if let source = outlineSource(cell) { outlineSources.append(source) }
                    }
                } else if let source = outlineSource(block) { outlineSources.append(source) }
            }
            for source in outlineSources {
                guard outlineSourcesByName.updateValue(source, forKey: source.name) == nil else {
                    throw PinkhaDocumentExportError.exportFailed
                }
            }
            for block in blocks {
                try Task.checkCancellation()
                if block.table != nil {
                    try appendTable(block, to: body, footnote: false, blocksByID: byID)
                } else if block.image != nil {
                    try appendImage(block, to: body, footnote: false)
                } else {
                    let (text, matching) = try referencedText(block)
                    for reference in matching {
                        references.append(.init(offset: body.length + reference.offset, number: reference.number))
                    }
                    body.append(text)
                }
            }
            guard body.length > 0 else { throw PinkhaDocumentExportError.emptyDocument }
            for entry in projection.entries {
                try Task.checkCancellation()
                let root = entry.bodyBlocks[0]
                let first = attributed(root, footnote: true, relativeTo: root)
                var attributes = first.attributes(at: 0, effectiveRange: nil)
                // The note number navigates to its reference. It must not
                // inherit an external URL from the first source word.
                attributes[.link] = nil
                if root.textColor != nil || root.inlineStyles.contains(where: { $0.textColor != nil }) {
                    // This synthetic label keeps the original export default;
                    // the following original note text retains its own color.
                    attributes[colorKey] = CGColor(srgbRed: 0, green: 0, blue: 0, alpha: 1)
                }
                let text = NSMutableAttributedString(string: "\(entry.number). ", attributes: attributes)
                text.addAttributes([
                    destinationKey: "pinkha-footnote-\(entry.number)",
                    targetKey: "pinkha-footnote-reference-\(entry.number)"
                ], range: NSRange(location: 0, length: String(entry.number).utf16.count))
                text.append(first)
                alignListContinuations(text, block: root, footnote: true,
                    prefixLength: "\(entry.number). ".utf16.count + listPrefix(root.style).utf16.count)
                if root.table != nil {
                    // A genuine table note starts with the original note number
                    // and any table-level citations, then its whole native rows.
                    try appendTable(root, to: text, footnote: true, relativeTo: root,
                                    blocksByID: byID, includeCitations: false)
                }
                if root.image != nil {
                    try appendImage(root, to: text, footnote: true, relativeTo: root, includeCitations: false)
                }
                for block in entry.bodyBlocks.dropFirst() where !cellIDs.contains(block.id) {
                    if block.table != nil {
                        try appendTable(block, to: text, footnote: true, relativeTo: root, blocksByID: byID)
                    } else if block.image != nil {
                        try appendImage(block, to: text, footnote: true, relativeTo: root)
                    } else {
                        text.append(attributed(block, footnote: true, relativeTo: root))
                    }
                }
                notes[entry.number] = text
            }
            let output = NSMutableData()
            guard let consumer = CGDataConsumer(data: output as CFMutableData) else { throw PinkhaDocumentExportError.exportFailed }
            var mediaBox = page
            let canonicalSources = snapshot.blocks.flatMap(\.citations).map { "\($0.providerID):\($0.canonicalKey)" }.joined(separator: "; ")
            let metadata: [CFString: Any] = [
                kCGPDFContextTitle: snapshot.title,
                kCGPDFContextCreator: "Pinkha",
                kCGPDFContextSubject: "Native document export",
                kCGPDFContextKeywords: canonicalSources
            ]
            guard let context = CGContext(consumer: consumer, mediaBox: &mediaBox, metadata as CFDictionary) else {
                throw PinkhaDocumentExportError.exportFailed
            }
            let taggers = try tagRenderers(in: context)
            let layout = try ParagraphLayout(body, pageHeight: page.height, paragraphSpacing: 8)
            var offset = 0
            var pendingNotes: PendingNotes?
            var pageNumber = 0
            while offset < body.length || pendingNotes != nil {
                try Task.checkCancellation()
                pageNumber += 1
                outlinePageNumber = pageNumber
                outlineLineOrdinal = 0
                context.beginPDFPage(nil)
                legacyTableCapture?.page = pageNumber
                if let pending = pendingNotes {
                    let frame = try pending.layout.makePage(from: pending.offset, in: content)
                    let consumed = frame.range.length
                    guard consumed > 0 else {
                        context.endPDFPage()
                        if pending.layout.tableRowRange(at: pending.offset) != nil {
                            throw PinkhaDocumentExportError.unsupportedBlock("The original native table row does not fit on a fresh PDF page.")
                        }
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    try draw(frame, in: context, taggers: taggers)
                    let next = pending.offset + consumed
                    pendingNotes = next < pending.layout.text.length ? PendingNotes(layout: pending.layout, offset: next) : nil
                } else {
                    let initial = try layout.makePage(from: offset, in: content)
                    if initial.range.length == 0, layout.tableRowRange(at: offset) != nil {
                        context.endPDFPage()
                        throw PinkhaDocumentExportError.unsupportedBlock("The original native table row does not fit on a fresh PDF page.")
                    }
                    let candidateNotes = noteText(in: initial.range)
                    var reserve = try noteReserve(for: candidateNotes)
                    var bodyBox = CGRect(x: content.minX, y: content.minY, width: content.width,
                                         height: content.height - (reserve > 0 ? reserve + 18 : 0))
                    var bodyFrame = try layout.makePage(from: offset, in: bodyBox)
                    if bodyFrame.range.length == 0, let firstRow = layout.tableRowRange(at: offset) ?? layout.imageRange(at: offset) {
                        // Later rows' notes cannot prevent a page-fitting first
                        // row from making progress. Reserve only this row's notes.
                        reserve = try noteReserve(for: noteText(in: firstRow))
                        bodyBox.size.height = content.height - (reserve > 0 ? reserve + 18 : 0)
                        bodyFrame = try layout.makePage(from: offset, in: bodyBox,
                                                       until: firstRow.location + firstRow.length)
                        if bodyFrame.range.length == 0 {
                            // The whole row fits a full page, but not together
                            // with its note. Its original note continues next page.
                            reserve = 0
                            bodyFrame = try layout.makePage(from: offset, in: content,
                                                           until: firstRow.location + firstRow.length)
                        }
                    }
                    // An excluded later reference must not reserve space for
                    // the still-unreferenced prefix. Make one bounded expansion,
                    // stopping before that reference's original paragraph/group.
                    // Never reintroduce a reference or iterate reserve estimates.
                    if reserve > 0, bodyFrame.range.length > 0 {
                        let end = bodyFrame.range.location + bodyFrame.range.length
                        let initialEnd = initial.range.location + initial.range.length
                        if let deferred = references.filter({ $0.offset >= end && $0.offset < initialEnd })
                            .map(\.offset).min(),
                           let boundary = try layout.boundaryBeforeKeepGroup(containing: deferred), boundary > end {
                            let retained = references.indices.filter {
                                references[$0].offset >= offset && references[$0].offset < end
                            }
                            let reduced = try noteReserve(for: noteText(in: bodyFrame.range))
                            if reduced < reserve {
                                try Task.checkCancellation()
                                let expandedBox = CGRect(x: content.minX, y: content.minY, width: content.width,
                                    height: content.height - (reduced > 0 ? reduced + 18 : 0))
                                let expanded = try layout.makePage(from: offset, in: expandedBox, until: boundary)
                                let expandedEnd = expanded.range.location + expanded.range.length
                                let expandedReferences = references.indices.filter {
                                    references[$0].offset >= offset && references[$0].offset < expandedEnd
                                }
                                if expanded.range.location == offset, expanded.range.length > bodyFrame.range.length,
                                   expandedEnd <= boundary, expandedReferences == retained {
                                    reserve = reduced
                                    bodyBox = expandedBox
                                    bodyFrame = expanded
                                }
                            }
                        }
                    }
                    let visible = bodyFrame.range
                    guard visible.length > 0 else { context.endPDFPage(); throw PinkhaDocumentExportError.exportFailed }
                    try draw(bodyFrame, in: context, taggers: taggers)
                    let actualNotes = noteText(in: visible)
                    if actualNotes.length > 0, reserve == 0 {
                        pendingNotes = PendingNotes(layout: try ParagraphLayout(actualNotes,
                            pageHeight: page.height, paragraphSpacing: 5), offset: 0)
                    } else if actualNotes.length > 0 {
                        let noteBox = CGRect(x: content.minX, y: content.maxY - reserve,
                                             width: content.width, height: reserve)
                        context.saveGState()
                        context.setStrokeColor(CGColor(gray: 0.5, alpha: 1))
                        context.setLineWidth(0.5)
                        context.move(to: CGPoint(x: content.minX, y: page.height - noteBox.minY + 6))
                        context.addLine(to: CGPoint(x: content.maxX, y: page.height - noteBox.minY + 6))
                        context.strokePath()
                        context.restoreGState()
                        let noteLayout = try ParagraphLayout(actualNotes, pageHeight: page.height, paragraphSpacing: 5)
                        let noteFrame = try noteLayout.makePage(from: 0, in: noteBox)
                        let consumed = noteFrame.range.length
                        guard consumed > 0 else { context.endPDFPage(); throw PinkhaDocumentExportError.exportFailed }
                        try draw(noteFrame, in: context, taggers: taggers)
                        if consumed < actualNotes.length {
                            pendingNotes = PendingNotes(layout: noteLayout, offset: consumed)
                        }
                    }
                    offset += visible.length
                }
                let number = NSAttributedString(string: String(pageNumber), attributes: [fontKey: font(size: 9), colorKey: CGColor(gray: 0.4, alpha: 1)])
                let line = CTLineCreateWithAttributedString(number)
                context.textPosition = CGPoint(x: page.midX - CGFloat(CTLineGetTypographicBounds(line, nil, nil, nil)) / 2, y: 28)
                CTLineDraw(line, context)
                context.endPDFPage()
            }
            guard outlineNodes.count == outlineSources.count else { throw PinkhaDocumentExportError.exportFailed }
            setOutline(in: context)
            context.closePDF()
            guard output.length > 0 else { throw PinkhaDocumentExportError.exportFailed }
            #if compiler(>=6.4) && (os(iOS) || os(macOS))
            if #available(iOS 27.0, macOS 27.0, *), !legacyTags {
                let count = snapshot.blocks.filter { $0.image != nil }.count
                modernFigureCount = count
                if count > 0 && outlineNodes.isEmpty {
                    return try PinkhaPDFLegacyStructure.canonicalizeFigureAlternatives(
                        output as Data, expectedFigureCount: count)
                }
            }
            #endif
            return output as Data
        }

        func noteReserve(for notes: NSAttributedString) throws -> CGFloat {
            guard notes.length > 0 else { return 0 }
            return min(content.height * 0.45,
                try ParagraphLayout(notes, pageHeight: page.height, paragraphSpacing: 5).height(width: content.width) + 8)
        }

        func referencedText(_ block: PinkhaAuthoringBlock, relativeTo root: PinkhaAuthoringBlock? = nil)
            throws -> (NSMutableAttributedString, [Reference]) {
            let text = attributed(block, footnote: false, relativeTo: root)
            let matching = referencesByBlock[block.id] ?? []
            // PDF prefixes remain layout only. Original semantic ranges never move.
            let prefix = listPrefix(block.style).utf16.count
            let hasTextColors = block.textColor != nil || block.inlineStyles.contains { $0.textColor != nil }
            var result: [Reference] = []
            var shift = 0
            for entry in matching {
                result.append(.init(offset: prefix + entry.referenceUTF16Offset + shift, number: entry.number))
                shift += String(entry.number).utf16.count
            }
            for entry in matching.reversed() {
                let position = prefix + entry.referenceUTF16Offset
                var attributes = text.attributes(at: min(position, text.length - 1), effectiveRange: nil)
                attributes[fontKey] = font(size: 8)
                attributes[.baselineOffset] = 5
                attributes[.link] = nil
                if hasTextColors {
                    // The native reference samples the START of the final
                    // source fragment; its insertion remains at the END.
                    guard let fragment = entry.fragments.last,
                          fragment.blockID.utf8.elementsEqual(block.id.utf8),
                          fragment.range.location >= 0,
                          fragment.range.location < block.text.text.utf16.count else {
                        throw PinkhaDocumentExportError.unresolvedFootnotes
                    }
                    attributes[colorKey] = text.attribute(colorKey, at: prefix + fragment.range.location,
                        effectiveRange: nil) ?? CGColor(srgbRed: 0, green: 0, blue: 0, alpha: 1)
                }
                attributes[destinationKey] = "pinkha-footnote-reference-\(entry.number)"
                attributes[targetKey] = "pinkha-footnote-\(entry.number)"
                text.insert(NSAttributedString(string: String(entry.number), attributes: attributes), at: position)
            }
            return (text, result)
        }

        mutating func appendTable(_ block: PinkhaAuthoringBlock, to text: NSMutableAttributedString,
                                  footnote: Bool, relativeTo root: PinkhaAuthoringBlock? = nil,
                                  blocksByID: [String: PinkhaAuthoringBlock], includeCitations: Bool = true) throws {
            guard let table = block.table else { throw PinkhaDocumentExportError.invalidSnapshot }
            if includeCitations, !block.citations.isEmpty {
                text.append(attributed(block, footnote: footnote, relativeTo: root))
            }
            let indentation = block.exportIndentation(relativeTo: root).points
            for row in table.rows {
                try Task.checkCancellation()
                var cells: [ParagraphLayout?] = []
                var rowReferences: [(column: Int, reference: Reference)] = []
                for (column, id) in row.cellBlockIDs.enumerated() {
                    guard let id else { cells.append(nil); continue }
                    guard let cell = blocksByID[id] else { throw PinkhaDocumentExportError.invalidSnapshot }
                    let cellText: NSAttributedString
                    if footnote {
                        cellText = attributed(cell, footnote: true, relativeTo: block)
                    } else {
                        let (rendered, matching) = try referencedText(cell, relativeTo: block)
                        cellText = rendered
                        rowReferences.append(contentsOf: matching.map { (column, $0) })
                    }
                    cells.append(try ParagraphLayout(cellText, pageHeight: page.height, paragraphSpacing: footnote ? 5 : 8))
                }
                let layout = TableRowLayout(tableID: block.id, id: row.id, cells: cells, isHeader: row.isHeader,
                                            isRightToLeft: table.isRightToLeft)
                let fragments = try layout.fragments(width: content.width - CGFloat(indentation), maximumHeight: content.height)
                for fragment in fragments {
                    for item in rowReferences where fragment.containsReference(at: item.reference.offset, column: item.column) {
                        // A note belongs only to the continuation containing its
                        // original shaped marker, never to every row fragment.
                        references.append(.init(offset: text.length, number: item.reference.number))
                    }
                    // Layout carriers never enter persisted block identities,
                    // CoreText, copied source text or logical ActualText.
                    text.append(NSAttributedString(string: "\n", attributes: [
                        tableRowKey: fragment,
                        indentationKey: indentation,
                        rightToLeftKey: block.direction.isRightToLeft(locale: snapshot.locale)
                    ]))
                }
            }
        }

        func appendImage(_ block: PinkhaAuthoringBlock, to text: NSMutableAttributedString,
                         footnote: Bool, relativeTo root: PinkhaAuthoringBlock? = nil,
                         includeCitations: Bool = true) throws {
            guard let payload = block.image else { throw PinkhaDocumentExportError.invalidSnapshot }
            if includeCitations, !block.citations.isEmpty {
                text.append(attributed(block, footnote: footnote, relativeTo: root))
            }
            let spacing: CGFloat = footnote ? 5 : 8
            let layout = try ImageLayout(payload, alignment: block.alignment,
                rtl: block.direction.isRightToLeft(locale: snapshot.locale),
                maximumHeight: floor(content.height - spacing), spacing: spacing)
            // As for a native table row, the carrier never enters CoreText,
            // selectable text or ActualText. The PDF contains a real image.
            text.append(NSAttributedString(string: "\n", attributes: [
                imageKey: layout, indentationKey: block.exportIndentation(relativeTo: root).points,
                rightToLeftKey: block.direction.isRightToLeft(locale: snapshot.locale)
            ]))
        }

        func noteText(in range: CFRange) -> NSAttributedString {
            let output = NSMutableAttributedString(string: "")
            for reference in references where reference.offset >= range.location && reference.offset < range.location + range.length {
                if let note = notes[reference.number] { output.append(note) }
            }
            return output
        }

        func attributed(_ block: PinkhaAuthoringBlock, footnote: Bool,
                        relativeTo root: PinkhaAuthoringBlock? = nil,
                        generatedTitle: Bool = false) -> NSMutableAttributedString {
            let size: CGFloat
            switch block.style {
            case .title: size = 23
            case .heading(let level): size = CGFloat(max(13, 21 - level))
            default: size = footnote ? 9.5 : 12
            }
            let rtl = block.direction.isRightToLeft(locale: snapshot.locale)
            let paragraph = paragraphStyle(rtl: rtl, alignment: block.alignment, footnote: footnote, quote: block.style == .quote)
            let prefix = listPrefix(block.style)
            let baseStyles: PinkhaAuthoringInlineStyle
            switch block.style {
            case .heading, .title: baseStyles = [.bold]
            case .quote: baseStyles = [.italic]
            case .code: baseStyles = [.code]
            default: baseStyles = []
            }
            let baseFont = font(size: size, styles: baseStyles)
            let hasTextColors = block.textColor != nil || block.inlineStyles.contains { $0.textColor != nil }
            // Keep the original gray default for colorless source. Already-colored
            // content uses the same explicit sRGB space for its black defaults.
            let defaultColor = hasTextColors ? CGColor(srgbRed: 0, green: 0, blue: 0, alpha: 1)
                : CGColor(gray: 0, alpha: 1)
            let text = NSMutableAttributedString(string: prefix + block.text.text, attributes: [
                fontKey: baseFont, paragraphKey: paragraph,
                colorKey: defaultColor
            ])
            var fonts = [baseStyles: baseFont]
            var sweep = InlineStyleSweep(block.inlineStyles)
            let length = block.text.text.utf16.count
            let prefixLength = prefix.utf16.count
            while let run = sweep.next(length: length) {
                let target = NSRange(location: run.range.location + prefixLength, length: run.range.length)
                let styles = baseStyles.union(run.styles)
                let selectedFont: CTFont
                if let cached = fonts[styles] {
                    selectedFont = cached
                } else {
                    selectedFont = font(size: size, styles: styles)
                    fonts[styles] = selectedFont
                }
                text.addAttribute(fontKey, value: selectedFont, range: target)
                // The last active original color wins; style and link marks
                // do not reset it. Source prefixes keep their default color.
                if let color = run.textColor ?? block.textColor {
                    text.addAttribute(colorKey, value: CGColor(srgbRed: CGFloat(color.red) / 255,
                        green: CGFloat(color.green) / 255, blue: CGFloat(color.blue) / 255, alpha: 1), range: target)
                }
                if styles.contains(.underline) { text.addAttribute(.underlineStyle, value: NSUnderlineStyle.single.rawValue, range: target) }
                if styles.contains(.strikethrough) { text.addAttribute(.strikethroughStyle, value: NSUnderlineStyle.single.rawValue, range: target) }
                // The first active original URL still masks all later ones,
                // including when it is a reserved semantic marker.
                if let url = run.link, !PinkhaSemanticTextAnchor.isReservedMarkerURL(url) {
                    text.addAttribute(.link, value: url, range: target)
                }
            }
            if !block.citations.isEmpty {
                let citations = block.citations.map { TorahAssociationDisplayFormatter.label(for: $0, locale: snapshot.locale, style: snapshot.citationStyle) }.joined(separator: "; ")
                text.append(NSAttributedString(string: " (\(citations))", attributes: [fontKey: font(size: size, styles: [.italic]), paragraphKey: paragraph]))
            }
            text.append(NSAttributedString(string: "\n", attributes: [fontKey: font(size: size), paragraphKey: paragraph]))
            text.addAttributes([
                indentationKey: block.exportIndentation(relativeTo: root).points,
                rightToLeftKey: rtl
            ], range: NSRange(location: 0, length: text.length))
            switch block.style {
            case .title, .heading:
                text.addAttribute(keepWithNextKey, value: true, range: NSRange(location: 0, length: text.length))
            default: break
            }
            alignListContinuations(text, block: block, footnote: footnote, prefixLength: prefix.utf16.count)
            if !footnote, let source = outlineSource(block, generatedTitle: generatedTitle) {
                text.addAttributes([
                    outlineNameKey: source.name, outlineSourceKey: block.id,
                    outlineLevelKey: source.level, outlineTitleKey: source.title
                ], range: NSRange(location: 0, length: text.length))
            }
            return text
        }

        func setOutline(in context: CGContext) {
            guard !outlineNodes.isEmpty else { return }
            var roots: [OutlineNode] = [], ancestors: [OutlineNode] = []
            for node in outlineNodes {
                // Skipped levels attach to their actual preceding ancestor.
                while let previous = ancestors.last, previous.level >= node.level { ancestors.removeLast() }
                if let parent = ancestors.last { parent.children.append(node) }
                else { roots.append(node) }
                ancestors.append(node)
            }
            CGPDFContextSetOutline(context, [kCGPDFOutlineChildren: roots.map(\.dictionary)] as CFDictionary)
        }

        /// The original editor places the marker beside one text view. Keep
        /// wrapped lines and later source paragraphs in that same content column.
        /// Measure the existing prefix with its actual font, including note numbers.
        func alignListContinuations(_ text: NSMutableAttributedString, block: PinkhaAuthoringBlock,
                                    footnote: Bool, prefixLength: Int) {
            switch block.style {
            case .bullet, .numbered, .checkbox: break
            default: return
            }
            let prefix = text.attributedSubstring(from: NSRange(location: 0, length: prefixLength))
            let width = CGFloat(CTLineGetTypographicBounds(CTLineCreateWithAttributedString(prefix), nil, nil, nil))
            let source = text.string as NSString
            var start = 0
            while start < source.length {
                var end = 0
                source.getParagraphStart(nil, end: &end, contentsEnd: nil, for: NSRange(location: start, length: 0))
                // ParagraphLayout retains the throwing progress guard.
                guard end > start else { break }
                let paragraph = paragraphStyle(rtl: block.direction.isRightToLeft(locale: snapshot.locale),
                    alignment: block.alignment, footnote: footnote, quote: false,
                    firstLineIndent: start == 0 ? 0 : width, continuationIndent: width)
                text.addAttribute(paragraphKey, value: paragraph, range: NSRange(location: start, length: end - start))
                start = end
            }
        }

        func paragraphStyle(rtl: Bool, alignment: PinkhaAuthoringAlignment, footnote: Bool, quote: Bool,
                            firstLineIndent: CGFloat = 0, continuationIndent: CGFloat = 0) -> CTParagraphStyle {
            var direction: CTWritingDirection = rtl ? .rightToLeft : .leftToRight
            var textAlignment: CTTextAlignment
            switch alignment {
            case .automatic: textAlignment = rtl ? .right : .left
            case .left: textAlignment = .left
            case .right: textAlignment = .right
            case .center: textAlignment = .center
            case .justified: textAlignment = .justified
            }
            var spacing: CGFloat = footnote ? 5 : 8
            var lineSpacing: CGFloat = footnote ? 1.5 : 3
            var head: CGFloat = quote ? 18 : continuationIndent
            var tail: CGFloat = quote ? -18 : 0
            var firstLine = firstLineIndent
            return withUnsafePointer(to: &direction) { directionPtr in
                withUnsafePointer(to: &textAlignment) { alignmentPtr in
                    withUnsafePointer(to: &spacing) { spacingPtr in
                        withUnsafePointer(to: &lineSpacing) { linePtr in
                            withUnsafePointer(to: &head) { headPtr in
                                withUnsafePointer(to: &tail) { tailPtr in
                                    withUnsafePointer(to: &firstLine) { firstPtr in
                                        let settings = [
                                            CTParagraphStyleSetting(spec: .baseWritingDirection, valueSize: MemoryLayout<CTWritingDirection>.size, value: directionPtr),
                                            CTParagraphStyleSetting(spec: .alignment, valueSize: MemoryLayout<CTTextAlignment>.size, value: alignmentPtr),
                                            CTParagraphStyleSetting(spec: .paragraphSpacing, valueSize: MemoryLayout<CGFloat>.size, value: spacingPtr),
                                            CTParagraphStyleSetting(spec: .lineSpacingAdjustment, valueSize: MemoryLayout<CGFloat>.size, value: linePtr),
                                            CTParagraphStyleSetting(spec: .headIndent, valueSize: MemoryLayout<CGFloat>.size, value: headPtr),
                                            CTParagraphStyleSetting(spec: .tailIndent, valueSize: MemoryLayout<CGFloat>.size, value: tailPtr),
                                            CTParagraphStyleSetting(spec: .firstLineHeadIndent, valueSize: MemoryLayout<CGFloat>.size, value: firstPtr)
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

        mutating func tagRenderers(in context: CGContext) throws -> TaggedRenderers {
            let pointed = PinkhaPDFPointedLine()
            #if compiler(>=6.4) && (os(iOS) || os(macOS))
            if #available(iOS 27.0, macOS 27.0, *), !legacyTags {
                let document = CGPDFStructureElement(tagType: .document, attributes: .init(
                    title: snapshot.title, language: .init(identifier: snapshot.localeIdentifier)))
                guard context.addStructureTreeRootChild(document) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                let line: TaggedLineRenderer = { line, actual in
                    let element = CGPDFStructureElement(tagType: .span, attributes: .init(actualText: actual))
                    guard let content = context.beginMarkedContentSequence(.span) else { throw PinkhaDocumentExportError.exportFailed }
                    pointed.draw(line, text: actual, in: context)
                    context.endMarkedContentSequence()
                    guard element.addMarkedContentItem(content) == 0,
                          document.addChild(element) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                }
                // Keep one native table element across physical pages. Cells
                // own their original shaped line spans in physical column order.
                var tables: [String: CGPDFStructureElement] = [:]
                var rowCells: [String: [String: [CGPDFStructureElement]]] = [:]
                let tableRow: (TableRowDrawing) throws -> [TaggedLineRenderer] = { row in
                    let table: CGPDFStructureElement
                    if let existing = tables[row.tableID] {
                        table = existing
                    } else {
                        table = CGPDFStructureElement(tagType: .table)
                        guard document.addChild(table) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                        tables[row.tableID] = table
                    }
                    let cells: [CGPDFStructureElement]
                    if let existing = rowCells[row.tableID]?[row.rowID] {
                        guard existing.count == row.columns else { throw PinkhaDocumentExportError.exportFailed }
                        cells = existing
                    } else {
                        let rowElement = CGPDFStructureElement(tagType: .tableRow)
                        guard table.addChild(rowElement) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                        cells = try (0..<row.columns).map { _ in
                            let cell = CGPDFStructureElement(tagType: row.header ? .tableHeaderCell : .tableDataCell)
                            guard rowElement.addChild(cell) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                            return cell
                        }
                        rowCells[row.tableID, default: [:]][row.rowID] = cells
                    }
                    return cells.map { cell -> TaggedLineRenderer in
                        return { line, actual in
                            let element = CGPDFStructureElement(tagType: .span, attributes: .init(actualText: actual))
                            guard let content = context.beginMarkedContentSequence(.span) else { throw PinkhaDocumentExportError.exportFailed }
                            pointed.draw(line, text: actual, in: context)
                            context.endMarkedContentSequence()
                            guard element.addMarkedContentItem(content) == 0,
                                  cell.addChild(element) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                        }
                    }
                }
                return TaggedRenderers(line: line, emptyRow: { row in
                    // Empty source cells have no replacement text. Associate
                    // their real vector grid with the original native structure.
                    let element = CGPDFStructureElement(tagType: .span, attributes: .init(actualText: ""))
                    guard let content = context.beginMarkedContentSequence(.span) else { throw PinkhaDocumentExportError.exportFailed }
                    Self.paintTableRow(row, in: context)
                    context.endMarkedContentSequence()
                    guard element.addMarkedContentItem(content) == 0,
                          document.addChild(element) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                }, image: { image in
                    let element = CGPDFStructureElement(tagType: .figure, attributes: .init(alternativeText: image.fileName))
                    guard let content = context.beginMarkedContentSequence(.figure) else { throw PinkhaDocumentExportError.exportFailed }
                    Self.paintImage(image, in: context)
                    context.endMarkedContentSequence()
                    guard element.addMarkedContentItem(content) == 0,
                          document.addChild(element) == 0 else { throw PinkhaDocumentExportError.exportFailed }
                }, tableRow: tableRow)
            }
            #endif
            let originals = snapshot.blocks.compactMap { block -> PinkhaPDFLegacyStructure.TableWitness.Original? in
                block.table.map { .init(id: block.id, table: $0) }
            }
            let capture = originals.isEmpty ? nil : PinkhaPDFLegacyStructure.TableCapture(originals: originals)
            legacyTableCapture = capture
            let line: TaggedLineRenderer = { line, actual in
                let properties: [CFString: Any] = [CGPDFTagProperty.actualText.rawValue: actual]
                CGPDFContextBeginTag(context, .span, properties as CFDictionary)
                pointed.draw(line, text: actual, in: context)
                CGPDFContextEndTag(context)
            }
            let ordinaryLine: TaggedLineRenderer = { shaped, actual in
                capture?.span(actual)
                try line(shaped, actual)
            }
            let tableRow: ((TableRowDrawing) throws -> [TaggedLineRenderer])?
            if let capture {
                tableRow = { row in
                    let index = try capture.row(tableID: row.tableID, rowID: row.rowID,
                        header: row.header, texts: row.cellOriginals, ranges: row.cellSourceRanges)
                    // These genuine native containers are balanced on this page
                    // and contain no paint. Original flat Span drawing follows.
                    CGPDFContextBeginTag(context, .table, [:] as CFDictionary)
                    CGPDFContextBeginTag(context, .tableRow, [:] as CFDictionary)
                    for _ in 0..<row.columns {
                        CGPDFContextBeginTag(context, row.header ? .tableHeaderCell : .tableDataCell, [:] as CFDictionary)
                        CGPDFContextEndTag(context)
                    }
                    CGPDFContextEndTag(context)
                    CGPDFContextEndTag(context)
                    return (0..<row.columns).map { column -> TaggedLineRenderer in
                        return { shaped, actual in
                            capture.span(actual, fragment: index, column: column)
                            try line(shaped, actual)
                        }
                    }
                }
            } else { tableRow = nil }
            return TaggedRenderers(line: ordinaryLine, emptyRow: { row in
                capture?.span("")
                let properties: [CFString: Any] = [CGPDFTagProperty.actualText.rawValue: ""]
                CGPDFContextBeginTag(context, .span, properties as CFDictionary)
                Self.paintTableRow(row, in: context)
                CGPDFContextEndTag(context)
            }, image: { image in
                capture?.figure(image.fileName)
                let properties: [CFString: Any] = [CGPDFTagProperty.alternativeText.rawValue: image.fileName]
                CGPDFContextBeginTag(context, .figure, properties as CFDictionary)
                Self.paintImage(image, in: context)
                CGPDFContextEndTag(context)
            }, tableRow: tableRow)
        }

        private static func paintImage(_ image: ImageDrawing, in context: CGContext) {
            context.saveGState()
            if image.orientation == .up {
                // Keep the previously qualified upright painting byte-for-byte.
                context.draw(image.image, in: image.box)
            } else {
                // The original CGImage still contains the provider's encoded
                // pixels. Transform only the drawing coordinate system; no
                // normalized/reencoded image or replacement renderer is created.
                let size = image.orientation.swapsDimensions
                    ? CGSize(width: image.box.height, height: image.box.width)
                    : image.box.size
                let w = size.width, h = size.height
                let transform: CGAffineTransform
                switch image.orientation {
                case .up: transform = .identity
                case .upMirrored:
                    transform = CGAffineTransform(a: -1, b: 0, c: 0, d: 1, tx: w, ty: 0)
                case .down:
                    transform = CGAffineTransform(a: -1, b: 0, c: 0, d: -1, tx: w, ty: h)
                case .downMirrored:
                    transform = CGAffineTransform(a: 1, b: 0, c: 0, d: -1, tx: 0, ty: h)
                case .leftMirrored:
                    transform = CGAffineTransform(a: 0, b: -1, c: -1, d: 0, tx: h, ty: w)
                case .right:
                    transform = CGAffineTransform(a: 0, b: -1, c: 1, d: 0, tx: 0, ty: w)
                case .rightMirrored:
                    transform = CGAffineTransform(a: 0, b: 1, c: 1, d: 0, tx: 0, ty: 0)
                case .left:
                    transform = CGAffineTransform(a: 0, b: 1, c: -1, d: 0, tx: h, ty: 0)
                }
                context.translateBy(x: image.box.minX, y: image.box.minY)
                context.concatenate(transform)
                context.draw(image.image, in: CGRect(origin: .zero, size: size))
            }
            context.restoreGState()
        }

        private static func paintTableRow(_ row: TableRowDrawing, in context: CGContext) {
            context.saveGState()
            if row.header {
                // Preserve the native header flag with a neutral print fill;
                // it does not add bold or alter the original cell formatting.
                context.setFillColor(CGColor(gray: 0.94, alpha: 1))
                context.fill(row.box)
            }
            context.setStrokeColor(CGColor(gray: 0.55, alpha: 1))
            context.setLineWidth(0.5)
            context.stroke(row.box)
            for column in 1..<row.columns {
                let x = row.box.minX + row.box.width * CGFloat(column) / CGFloat(row.columns)
                context.move(to: CGPoint(x: x, y: row.box.minY))
                context.addLine(to: CGPoint(x: x, y: row.box.maxY))
            }
            context.strokePath()
            context.restoreGState()
        }

        mutating func draw(_ page: TextPage, in context: CGContext, taggers: TaggedRenderers) throws {
            if !page.images.isEmpty {
                // Original text/table painting is reused in physical source
                // order so Figure elements remain in their correct position.
                for item in page.drawingOrder {
                    try Task.checkCancellation()
                    switch item {
                    case .text(let index):
                        let frame = page.frames[index]
                        try draw(frame, in: context, taggedLine: taggers.line)
                    case .image(let index):
                        try taggers.image(page.images[index])
                    case .table(let index):
                        let row = page.tableRows[index]
                        if row.isEmpty { try taggers.emptyRow(row) }
                        else { Self.paintTableRow(row, in: context) }
                        let cells = try taggers.tableRow?(row)
                        for (column, range) in row.cellFrames.enumerated() {
                            for frameIndex in range {
                                let frame = page.frames[frameIndex]
                                try draw(frame, in: context, taggedLine: cells?[column] ?? taggers.line)
                            }
                        }
                    }
                }
                return
            }
            for row in page.tableRows {
                try Task.checkCancellation()
                if row.isEmpty {
                    try taggers.emptyRow(row)
                } else {
                    Self.paintTableRow(row, in: context)
                }
            }
            if let tableRow = taggers.tableRow {
                var index = 0
                for row in page.tableRows {
                    guard let start = row.cellFrames.first?.lowerBound,
                          row.cellFrames.count == row.columns,
                          start >= index, start <= page.frames.count else {
                        throw PinkhaDocumentExportError.exportFailed
                    }
                    while index < start {
                        let frame = page.frames[index]
                        try draw(frame, in: context, taggedLine: taggers.line)
                        index += 1
                    }
                    let cells = try tableRow(row)
                    for (column, range) in row.cellFrames.enumerated() {
                        guard range.lowerBound == index, range.upperBound <= page.frames.count else {
                            throw PinkhaDocumentExportError.exportFailed
                        }
                        for frameIndex in range {
                            let frame = page.frames[frameIndex]
                            try draw(frame, in: context, taggedLine: cells[column])
                        }
                        index = range.upperBound
                    }
                }
                while index < page.frames.count {
                    let frame = page.frames[index]
                    try draw(frame, in: context, taggedLine: taggers.line)
                    index += 1
                }
                return
            }
            for frame in page.frames {
                try draw(frame, in: context, taggedLine: taggers.line)
            }
        }

        mutating func draw(_ drawing: NativeTextFrame, in context: CGContext, taggedLine: TaggedLineRenderer) throws {
            let frame = drawing.frame
            let text = drawing.text
            let originalLines = CTFrameGetLines(frame) as! [CTLine]
            let count = drawing.lineCount ?? originalLines.count
            guard count >= 0, count <= originalLines.count else { throw PinkhaDocumentExportError.exportFailed }
            let lines = drawing.lineCount == nil ? originalLines : Array(originalLines.prefix(count))
            context.saveGState()
            context.textMatrix = .identity
            var origins = [CGPoint](repeating: .zero, count: lines.count)
            CTFrameGetLineOrigins(frame, CFRange(location: 0, length: drawing.lineCount ?? 0), &origins)
            let box = CTFrameGetPath(frame).boundingBox
            let logicalText = text.string as NSString
            for (index, line) in lines.enumerated() {
                // CoreText emits RTL glyphs in visual order. Public tagged-PDF
                // ActualText retains the original logical Unicode, including
                // combining marks, for selection and accessible extraction.
                let range = CTLineGetStringRange(line)
                let actual = logicalText.substring(with: NSRange(location: range.location, length: range.length))
                let origin = CGPoint(x: box.minX + origins[index].x, y: box.minY + origins[index].y)
                context.textPosition = origin
                try taggedLine(line, actual)
                let ordinal = outlineLineOrdinal
                outlineLineOrdinal += 1
                let metadata = text.attributes(at: range.location, effectiveRange: nil)
                if let name = metadata[outlineNameKey] as? String,
                   let sourceID = metadata[outlineSourceKey] as? String,
                   let title = metadata[outlineTitleKey] as? String,
                   let level = (metadata[outlineLevelKey] as? NSNumber)?.intValue,
                   !emittedOutlineNames.contains(name) {
                    // An outline targets the original drawn glyphs. Typographic
                    // side bearings can fall outside PDFKit's selectable line.
                    let bounds = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
                        .offsetBy(dx: origin.x, dy: origin.y)
                    // Empty source lines still draw, tag and advance above.
                    // Consume the heading identity only at its first glyph line.
                    if !bounds.isNull, !bounds.isEmpty {
                        guard bounds.minX.isFinite, bounds.minY.isFinite,
                              bounds.maxX.isFinite, bounds.maxY.isFinite, outlinePageNumber > 0,
                              let source = outlineSourcesByName[name], source.name.utf8.elementsEqual(name.utf8),
                              (source.sourceID ?? "export-title").utf8.elementsEqual(sourceID.utf8),
                              source.title.utf8.elementsEqual(title.utf8), source.level == level,
                              emittedOutlineNames.insert(name).inserted,
                              destinations.insert(name).inserted else { throw PinkhaDocumentExportError.exportFailed }
                        context.addDestination(name as CFString, at: CGPoint(x: bounds.minX, y: bounds.maxY))
                        outlineNodes.append(.init(source: source, pageNumber: outlinePageNumber,
                                                  ordinal: ordinal, actual: actual, bounds: bounds))
                    }
                }
                for run in CTLineGetGlyphRuns(line) as! [CTRun] {
                    let attrs = CTRunGetAttributes(run) as NSDictionary
                    let url = attrs[NSAttributedString.Key.link] as? URL
                    let destination = attrs[destinationKey] as? String
                    let target = attrs[targetKey] as? String
                    let struck = (attrs[NSAttributedString.Key.strikethroughStyle] as? NSNumber)?.intValue ?? 0
                    guard url != nil || destination != nil || target != nil || struck != 0 else { continue }
                    let count = CTRunGetGlyphCount(run)
                    guard count > 0 else { continue }
                    var ascent: CGFloat = 0, descent: CGFloat = 0
                    let width = CGFloat(CTRunGetTypographicBounds(run, CFRange(location: 0, length: 0), &ascent, &descent, nil))
                    var positions = [CGPoint](repeating: .zero, count: count)
                    var advances = [CGSize](repeating: .zero, count: count)
                    CTRunGetPositions(run, CFRange(location: 0, length: 0), &positions)
                    CTRunGetAdvances(run, CFRange(location: 0, length: 0), &advances)
                    // Use shaped glyph positions, including superscript
                    // baselines. Logical caret endpoints can cross a bidi
                    // boundary and place a marker's hotspot on adjacent text.
                    var minX = CGFloat.greatestFiniteMagnitude, maxX = -CGFloat.greatestFiniteMagnitude
                    var minY = CGFloat.greatestFiniteMagnitude, maxY = -CGFloat.greatestFiniteMagnitude
                    for (position, advance) in zip(positions, advances) {
                        minX = min(minX, position.x, position.x + advance.width)
                        maxX = max(maxX, position.x, position.x + advance.width)
                        minY = min(minY, position.y)
                        maxY = max(maxY, position.y)
                    }
                    let rect = CGRect(x: origin.x + minX, y: origin.y + minY - descent,
                                      width: maxX - minX, height: maxY - minY + ascent + descent)
                    if let destination, destinations.insert(destination).inserted {
                        context.addDestination(destination as CFString, at: CGPoint(x: rect.minX, y: rect.maxY))
                    }
                    if let target { context.setDestination(target as CFString, for: rect) }
                    if let url { context.setURL(url as CFURL, for: rect) }
                    if struck != 0 {
                        // Keep the original stroke placement independent from
                        // the shaped glyph rectangles used for annotations.
                        let range = CTRunGetStringRange(run)
                        let start = CTLineGetOffsetForStringIndex(line, range.location, nil)
                        let end = CTLineGetOffsetForStringIndex(line, range.location + range.length, nil)
                        let strokeX = origin.x + min(start, end)
                        context.setStrokeColor(CGColor(gray: 0, alpha: 1))
                        context.setLineWidth(0.6)
                        let y = box.minY + origins[index].y + ascent * 0.35
                        context.move(to: CGPoint(x: strokeX, y: y))
                        context.addLine(to: CGPoint(x: strokeX + width, y: y))
                        context.strokePath()
                    }
                }
            }
            context.restoreGState()
        }

        func listPrefix(_ style: PinkhaAuthoringBlockStyle) -> String {
            switch style {
            case .bullet: "• "
            case .numbered(let number): "\(number). "
            case .checkbox(let checked): checked ? "☑ " : "☐ "
            case .divider: "────────────────────────"
            default: ""
            }
        }
    }

    private static let outlineNameKey = NSAttributedString.Key("PinkhaPDFOutlineName")
    private static let outlineSourceKey = NSAttributedString.Key("PinkhaPDFOutlineSource")
    private static let outlineLevelKey = NSAttributedString.Key("PinkhaPDFOutlineLevel")
    private static let outlineTitleKey = NSAttributedString.Key("PinkhaPDFOutlineTitle")
    private static let imageKey = NSAttributedString.Key("PinkhaPDFImage")
    private static let tableRowKey = NSAttributedString.Key("PinkhaPDFTableRow")
    private static let indentationKey = NSAttributedString.Key("PinkhaPDFIndentation")
    private static let rightToLeftKey = NSAttributedString.Key("PinkhaPDFRightToLeft")
    private static let keepWithNextKey = NSAttributedString.Key("PinkhaPDFKeepWithNext")
    private static let destinationKey = NSAttributedString.Key("PinkhaPDFDestination")
    private static let targetKey = NSAttributedString.Key("PinkhaPDFTarget")
    private static let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
    private static let colorKey = NSAttributedString.Key(kCTForegroundColorAttributeName as String)
    private static let paragraphKey = NSAttributedString.Key(kCTParagraphStyleAttributeName as String)

    private static func font(size: CGFloat, styles: PinkhaAuthoringInlineStyle = []) -> CTFont {
        // Helvetica's native Hebrew fallback preserves pointed-word geometry
        // and selectable Unicode; Arial introduces gaps within pointed words.
        let base = CTFontCreateWithName((styles.contains(.code) ? "Menlo" : "Helvetica") as CFString, size, nil)
        var traits: CTFontSymbolicTraits = []
        if styles.contains(.bold) { traits.insert(.boldTrait) }
        if styles.contains(.italic) { traits.insert(.italicTrait) }
        return CTFontCreateCopyWithSymbolicTraits(base, size, nil, traits, traits) ?? base
    }
}
#endif
