#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyHost
import PinkhaKit
import ProtobufMessages
import Services

/// Projection between the original Anytype text/marks model and the existing
/// Any inline parser. It neither invents source anchors nor rewrites a native
/// object. Every candidate is checked per UTF-16 unit before one text-field CAS.
enum ManagedAnyInlineCodec {
    typealias Mark = Anytype_Model_Block.Content.Text.Mark
    typealias Marks = Anytype_Model_Block.Content.Text.Marks

    private struct Style: Equatable {
        var traits: AnyInlineTraits = []
        var link: String?

        static func == (lhs: Self, rhs: Self) -> Bool {
            guard lhs.traits == rhs.traits else { return false }
            switch (lhs.link, rhs.link) {
            case (nil, nil): return true
            case let (.some(a), .some(b)): return a.utf8.elementsEqual(b.utf8)
            default: return false
            }
        }
    }

    private static let traits: [(AnyInlineTraits, Mark.TypeEnum)] = [
        (.code, .keyboard), (.bold, .bold), (.italic, .italic), (.strike, .strikethrough)
    ]

    static func read(source: String, literal: Bool,
                     spaceID: String, objectID: String) throws -> MiddlewareString {
        let parsed = try parse(source, literal: literal, spaceID: spaceID, objectID: objectID)
        if literal { return .init(text: source) }
        let projected = marks(from: styleMap(parsed))
        guard projected.marks.count <= 4096 else { throw ManagedAnyEditorError.limit }
        return .init(text: parsed.display, marks: projected)
    }

    /// Read-only semantic comparison of the ORIGINAL strict mark maps. This
    /// ignores enumeration order, not unknown fields, links, ranges or traits.
    /// It never formats, rewrites or reconstructs a Markdown source.
    static func equivalent(_ first: MiddlewareString, _ second: MiddlewareString,
                           spaceID: String, objectID: String) throws -> Bool {
        guard first.text.utf8.elementsEqual(second.text.utf8) else { return false }
        return try styleMap(first, spaceID: spaceID, objectID: objectID) ==
            styleMap(second, spaceID: spaceID, objectID: objectID)
    }

    static func replacing(source: String, literal: Bool, with value: MiddlewareString,
                          spaceID: String, objectID: String) throws -> String {
        let parsed = try parse(source, literal: literal, spaceID: spaceID, objectID: objectID)
        let wanted = try styleMap(value, spaceID: spaceID, objectID: objectID)
        if literal {
            guard wanted.allSatisfy({ $0.traits.isEmpty && $0.link == nil }) else {
                throw ManagedAnyEditorError.unsupportedInline
            }
            return value.text
        }
        let before = styleMap(parsed)
        if parsed.display.utf8.elementsEqual(value.text.utf8), before == wanted {
            return source // Preserve exact original delimiters and all source bytes.
        }

        let replacement = textDifference(from: parsed.display, to: value.text)
        let originalSemantic = try parsed.semanticText()
        let expectedSemantic = try originalSemantic.replacing(replacement.range, with: replacement.text).after

        func verify(_ candidate: String) throws -> String {
            let actual = try parse(candidate, literal: false, spaceID: spaceID, objectID: objectID)
            guard actual.display.utf8.elementsEqual(value.text.utf8), styleMap(actual) == wanted,
                  try actual.semanticText() == expectedSemantic else {
                throw ManagedAnyEditorError.unsupportedInline
            }
            return candidate
        }

        // Prefer the parser's original range-preserving edit. Formatting changes
        // use its public bounded formatter; untouched links and delimiters stay.
        if let replacementSource = try? parsed.replacing(displayRange: replacement.range,
                                                         withLiteral: replacement.text) {
            if let exact = try? verify(replacementSource) { return exact }
            if let formatted = try? applyTraits(wanted, to: replacementSource),
               let exact = try? verify(formatted) { return exact }
        }

        // Full reconstruction is limited to admitted text/mark semantics. This
        // is a candidate for this explicit text field, never an opaque payload
        // serializer. Unrepresentable links, ranges or anchors are refused.
        var candidate = AnyInlineMarkdown.escapeLiteral(value.text)
        candidate = try applyTraits(wanted, to: candidate)
        for (range, target) in linkRanges(wanted).reversed() {
            let current = AnyInlineMarkdown(candidate)
            guard let url = URL(string: target) else { throw ManagedAnyEditorError.invalidMarks }
            if PinkhaSemanticTextAnchor.isReservedMarkerURL(url) {
                candidate = try current.capturing(PinkhaSemanticTextAnchor(markerURL: url), displayRange: range)
            } else {
                let sourceRange = try current.sourceRange(for: range)
                let label = (candidate as NSString).substring(with: sourceRange)
                candidate = (candidate as NSString).replacingCharacters(in: sourceRange,
                    with: "[" + label + "](" + target + ")")
            }
        }
        return try verify(candidate)
    }

    private static func parse(_ source: String, literal: Bool,
                              spaceID: String, objectID: String) throws -> AnyInlineMarkdown {
        guard source.utf8.count <= 65_536, !source.utf8.contains(0) else {
            throw ManagedAnyEditorError.limit
        }
        let value = literal ? AnyInlineMarkdown(literal: source) : AnyInlineMarkdown(source)
        guard value.isEditable else { throw ManagedAnyEditorError.unsupportedInline }
        if !literal {
            let semantic = try value.semanticText()
            guard semantic.marks.allSatisfy({ $0.anchor.belongsTo(spaceID: spaceID, objectID: objectID) }) else {
                throw ManagedAnyEditorError.wrongDocument
            }
        }
        return value
    }

    private static func styleMap(_ parsed: AnyInlineMarkdown) -> [Style] {
        var result = Array(repeating: Style(), count: parsed.display.utf16.count)
        for run in parsed.runs {
            let style = Style(traits: run.traits, link: run.link?.absoluteString)
            for i in run.displayRange.location..<NSMaxRange(run.displayRange) { result[i] = style }
        }
        return result
    }

    private static func styleMap(_ value: MiddlewareString,
                                 spaceID: String, objectID: String) throws -> [Style] {
        guard value.text.utf8.count <= 65_536, !value.text.utf8.contains(0),
              value.marks.marks.count <= 4096, value.marks.unknownFields == .init() else {
            throw ManagedAnyEditorError.limit
        }
        let units = Array(value.text.utf16)
        var result = Array(repeating: Style(), count: units.count)
        var covered = 0
        for mark in value.marks.marks {
            let start = Int(mark.range.from), end = Int(mark.range.to)
            guard mark.hasRange, mark.unknownFields == .init(), mark.range.unknownFields == .init(),
                  start < end, boundary(start, in: units), boundary(end, in: units) else {
                throw ManagedAnyEditorError.invalidMarks
            }
            covered += end - start
            guard covered <= 1_048_576 else { throw ManagedAnyEditorError.limit }
            if let trait = traits.first(where: { $0.1 == mark.type })?.0 {
                guard mark.param.isEmpty else { throw ManagedAnyEditorError.invalidMarks }
                for i in start..<end { result[i].traits.insert(trait) }
            } else if mark.type == .link {
                let target = try link(mark.param, spaceID: spaceID, objectID: objectID)
                for i in start..<end {
                    if let previous = result[i].link, !previous.utf8.elementsEqual(target.utf8) {
                        throw ManagedAnyEditorError.invalidMarks
                    }
                    result[i].link = target
                }
            } else {
                // Underline, colors, object/mention/emoji and unknown protobuf
                // fields have no qualified native inline encoding in this path.
                throw ManagedAnyEditorError.unsupportedInline
            }
        }
        return result
    }

    private static func link(_ raw: String, spaceID: String, objectID: String) throws -> String {
        guard !raw.isEmpty, raw.utf8.count <= 8192,
              !raw.contains(where: { "() \\".contains($0) }),
              raw.unicodeScalars.allSatisfy({ !CharacterSet.controlCharacters.contains($0) }),
              let url = URL(string: raw) else { throw ManagedAnyEditorError.invalidMarks }
        if PinkhaSemanticTextAnchor.isReservedMarkerURL(url) {
            let anchor = try PinkhaSemanticTextAnchor(markerURL: url)
            guard anchor.belongsTo(spaceID: spaceID, objectID: objectID) else {
                throw ManagedAnyEditorError.wrongDocument
            }
        } else if !["http", "https"].contains(url.scheme?.lowercased() ?? "") {
            throw ManagedAnyEditorError.unsupportedInline
        }
        return url.absoluteString
    }

    private static func marks(from styles: [Style]) -> Marks {
        var result = Marks()
        for (trait, type) in traits {
            for range in ranges(styles.count, matching: { styles[$0].traits.contains(trait) }) {
                result.marks.append(mark(type, range: range, parameter: ""))
            }
        }
        for (range, target) in linkRanges(styles) {
            result.marks.append(mark(.link, range: range, parameter: target))
        }
        return result
    }

    private static func mark(_ type: Mark.TypeEnum, range: NSRange, parameter: String) -> Mark {
        var value = Mark()
        value.type = type
        value.range.from = Int32(range.location)
        value.range.to = Int32(NSMaxRange(range))
        value.param = parameter
        return value
    }

    private static func applyTraits(_ wanted: [Style], to source: String) throws -> String {
        var candidate = source
        for (trait, _) in traits {
            let current = AnyInlineMarkdown(candidate)
            guard current.isEditable, current.display.utf16.count == wanted.count else {
                throw ManagedAnyEditorError.unsupportedInline
            }
            let observed = styleMap(current)
            for range in ranges(wanted.count, matching: {
                observed[$0].traits.contains(trait) != wanted[$0].traits.contains(trait)
            }) {
                candidate = try AnyInlineMarkdown(candidate).toggling(trait, to: range)
                guard candidate.utf8.count <= 65_536 else { throw ManagedAnyEditorError.limit }
            }
        }
        return candidate
    }

    private static func linkRanges(_ styles: [Style]) -> [(NSRange, String)] {
        var result: [(NSRange, String)] = []
        var index = 0
        while index < styles.count {
            guard let target = styles[index].link else { index += 1; continue }
            let start = index
            index += 1
            while index < styles.count,
                  styles[index].link?.utf8.elementsEqual(target.utf8) == true { index += 1 }
            result.append((NSRange(location: start, length: index - start), target))
        }
        return result
    }

    private static func ranges(_ count: Int, matching: (Int) -> Bool) -> [NSRange] {
        var result: [NSRange] = []
        var index = 0
        while index < count {
            guard matching(index) else { index += 1; continue }
            let start = index
            while index < count, matching(index) { index += 1 }
            result.append(.init(location: start, length: index - start))
        }
        return result
    }

    private static func boundary(_ index: Int, in units: [UInt16]) -> Bool {
        guard index >= 0, index <= units.count else { return false }
        return index == 0 || index == units.count ||
            !((0xD800...0xDBFF).contains(units[index - 1]) && (0xDC00...0xDFFF).contains(units[index]))
    }

    private static func textDifference(from original: String, to edited: String) -> (range: NSRange, text: String) {
        let before = Array(original.utf16), after = Array(edited.utf16)
        var prefix = 0
        while prefix < min(before.count, after.count), before[prefix] == after[prefix] { prefix += 1 }
        while !boundary(prefix, in: before) || !boundary(prefix, in: after) { prefix -= 1 }
        var suffix = 0
        while suffix < before.count - prefix, suffix < after.count - prefix,
              before[before.count - suffix - 1] == after[after.count - suffix - 1] { suffix += 1 }
        while !boundary(before.count - suffix, in: before) || !boundary(after.count - suffix, in: after) { suffix -= 1 }
        let text = String(decoding: after[prefix..<(after.count - suffix)], as: UTF16.self)
        return (NSRange(location: prefix, length: before.count - prefix - suffix), text)
    }
}
#endif
