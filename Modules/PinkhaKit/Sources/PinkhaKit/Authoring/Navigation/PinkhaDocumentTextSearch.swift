import Foundation

/// Finds every occurrence of a query in the text of one open document.
/// Vowel points, cantillation, letter case and typographic quotes are ignored,
/// so an unpointed query finds a pointed word. Nothing is indexed or stored.
public enum PinkhaDocumentTextSearch {
    public struct Block: Sendable, Equatable {
        public let id: String
        public let text: String

        public init(id: String, text: String) {
            self.id = id
            self.text = text
        }
    }

    static let excerptLength = 160
    static let leadingContext = 40

    /// Runs off the main actor: a long document is folded in full on each search.
    @concurrent
    public static func candidates(for query: String, in blocks: [Block]) async throws
        -> [PinkhaDocumentSearchState.Candidate] {
        try matches(for: query, in: blocks)
    }

    static func matches(for query: String, in blocks: [Block]) throws -> [PinkhaDocumentSearchState.Candidate] {
        let phrase = Folded(query).trimmed
        guard !phrase.isEmpty else { return [] }
        let words = phrase.split(separator: Folded.space).map(Array.init)
        var result: [PinkhaDocumentSearchState.Candidate] = []
        for block in blocks {
            try Task.checkCancellation()
            let text = Folded(block.text)
            var hits = text.occurrences(of: phrase)
            if hits.isEmpty, words.count > 1 {
                // The words may be apart in the paragraph, but all of them must be there.
                let each = words.map { text.occurrences(of: $0) }
                if each.allSatisfy({ !$0.isEmpty }) { hits = merged(each.flatMap { $0 }) }
            }
            result += excerpts(of: block, text: text, hits: hits)
        }
        return result
    }

    private static func merged(_ hits: [Range<Int>]) -> [Range<Int>] {
        hits.sorted { $0.lowerBound < $1.lowerBound }.reduce(into: []) { result, hit in
            if let last = result.last, hit.lowerBound < last.upperBound {
                result[result.count - 1] = last.lowerBound..<max(last.upperBound, hit.upperBound)
            } else { result.append(hit) }
        }
    }

    /// One row holds the occurrences that are close together. A later one in a long
    /// paragraph gets a row of its own, so no occurrence is left out of the list.
    private static func excerpts(of block: Block, text: Folded, hits: [Range<Int>])
        -> [PinkhaDocumentSearchState.Candidate] {
        let source = block.text as NSString
        var result: [PinkhaDocumentSearchState.Candidate] = []
        var next = 0, floor = 0
        while next < hits.count {
            let first = hits[next]
            var start = max(floor, first.lowerBound - leadingContext)
            if start > floor,
               let space = text.scalars[start..<first.lowerBound].firstIndex(of: Folded.space) { start = space + 1 }
            var end = min(text.scalars.count, max(first.upperBound, start + excerptLength))
            if end < text.scalars.count,
               let space = text.scalars[first.upperBound..<end].lastIndex(of: Folded.space) { end = space }
            var row: [Range<Int>] = []
            while next < hits.count, hits[next].upperBound <= end {
                row.append(hits[next])
                next += 1
            }
            // A match cut by the end of the row starts the next one.
            if next < hits.count, hits[next].lowerBound < end { end = max(hits[next].lowerBound, first.upperBound) }
            let from = start == 0 ? 0 : text.starts[start]
            let to = end == text.scalars.count ? source.length : text.ends[end - 1]
            let prefix = start == 0 ? "" : "…", suffix = end == text.scalars.count ? "" : "…"
            let offset = (prefix as NSString).length - from
            result.append(.init(blockID: block.id,
                excerpt: prefix + source.substring(with: NSRange(location: from, length: to - from)) + suffix,
                highlights: row.map { hit in
                    let location = text.starts[hit.lowerBound]
                    return NSRange(location: location + offset, length: text.ends[hit.upperBound - 1] - location)
                }))
            floor = end
        }
        return result
    }

    /// Comparable scalars, each with the UTF-16 range it came from.
    private struct Folded {
        static let space: UInt32 = 0x20
        private(set) var scalars: [UInt32] = []
        private(set) var starts: [Int] = []
        private(set) var ends: [Int] = []

        init(_ text: String) {
            var offset = 0
            for scalar in text.unicodeScalars {
                let end = offset + UTF16.width(scalar)
                let folded = Self.fold(scalar)
                if folded.isEmpty || (folded == [Self.space] && scalars.last == Self.space) {
                    // Points belong to the letter before them, so a highlight covers both.
                    if !ends.isEmpty { ends[ends.count - 1] = end }
                } else {
                    for value in folded {
                        scalars.append(value)
                        starts.append(offset)
                        ends.append(end)
                    }
                }
                offset = end
            }
        }

        var trimmed: [UInt32] {
            Array(scalars.drop { $0 == Self.space }.reversed().drop { $0 == Self.space }.reversed())
        }

        func occurrences(of needle: [UInt32]) -> [Range<Int>] {
            guard let first = needle.first, needle.count <= scalars.count else { return [] }
            var result: [Range<Int>] = []
            var index = 0
            while index <= scalars.count - needle.count {
                if scalars[index] == first, scalars[index..<index + needle.count].elementsEqual(needle) {
                    result.append(index..<index + needle.count)
                    index += needle.count
                } else { index += 1 }
            }
            return result
        }

        private static func fold(_ scalar: Unicode.Scalar) -> [UInt32] {
            switch scalar.value {
            case 0x61...0x7A, 0x30...0x39, 0x05D0...0x05EA: return [scalar.value]
            case 0x41...0x5A: return [scalar.value + 0x20]
            // A maqaf joins words that learners type with a space.
            case 0x05BE: return [space]
            case 0x05F3, 0x2018, 0x2019: return [0x27]
            case 0x05F4, 0x201C, 0x201D, 0x201E: return [0x22]
            default: break
            }
            if scalar.properties.isWhitespace { return [space] }
            // Foundation's own diacritic folding leaves Hebrew points in place.
            return String(scalar).decomposedStringWithCanonicalMapping.unicodeScalars.flatMap { part -> [UInt32] in
                switch part.properties.generalCategory {
                case .nonspacingMark, .format: return []
                default: return part.properties.lowercaseMapping.unicodeScalars
                    .filter { $0.properties.generalCategory != .nonspacingMark }.map(\.value)
                }
            }
        }
    }
}
