import Foundation

/// A read-only, exact-byte display of changes inside an already accepted pair of segments.
/// Unique shared tokens provide ordered anchors. Ambiguous repeated text between anchors
/// is marked conservatively; this is not a semantic or minimum-edit-distance claim.
/// Tokenization, alignment and retained runs use linear memory and O(n log n) work,
/// avoiding an unbounded quadratic diff on long or unrelated passages.
public struct PinkhaSourceComparisonTextDifferences: Sendable {
    public struct Run: Equatable, Sendable {
        public let text: String
        public let isChanged: Bool

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.isChanged == rhs.isChanged && lhs.text.utf8.elementsEqual(rhs.text.utf8)
        }
    }

    public let left: [Run]
    public let right: [Run]

    public init(left: String, right: String) {
        guard !left.utf8.elementsEqual(right.utf8) else {
            self.left = left.isEmpty ? [] : [Run(text: left, isChanged: false)]
            self.right = right.isEmpty ? [] : [Run(text: right, isChanged: false)]
            return
        }
        let a = Self.tokens(left), b = Self.tokens(right)
        let anchors = Self.orderedAnchors(a, b)
        var lhs = Builder(), rhs = Builder()
        var aStart = 0, bStart = 0
        for anchor in anchors {
            Self.appendGap(a, aStart..<anchor.0, b, bStart..<anchor.1, left: &lhs, right: &rhs)
            lhs.append(a[anchor.0], changed: false)
            rhs.append(b[anchor.1], changed: false)
            aStart = anchor.0 + 1
            bStart = anchor.1 + 1
        }
        Self.appendGap(a, aStart..<a.count, b, bStart..<b.count, left: &lhs, right: &rhs)
        self.left = lhs.finish()
        self.right = rhs.finish()
    }

    private enum Kind { case word, whitespace, symbol }
    private struct Token {
        let text: String
        let bytes: Data
        let kind: Kind
    }

    private static func kind(_ character: Character) -> Kind {
        if character.isWhitespace { return .whitespace }
        if character.isLetter || character.isNumber { return .word }
        return .symbol
    }

    /// Every boundary is an original extended-grapheme boundary. No normalization,
    /// replacement characters, inferred words or whitespace are introduced.
    private static func tokens(_ text: String) -> [Token] {
        var result: [Token] = []
        var start = text.startIndex
        while start != text.endIndex {
            let tokenKind = kind(text[start])
            var end = text.index(after: start)
            if tokenKind != .symbol {
                while end != text.endIndex && kind(text[end]) == tokenKind {
                    end = text.index(after: end)
                }
            }
            let value = String(text[start..<end])
            result.append(Token(text: value, bytes: Data(value.utf8), kind: tokenKind))
            start = end
        }
        return result
    }

    private static func uniquePositions(_ tokens: [Token]) -> [Data: Int] {
        var positions: [Data: Int] = [:]
        for (index, token) in tokens.enumerated() where token.kind != .whitespace {
            positions[token.bytes] = positions[token.bytes] == nil ? index : -1
        }
        return positions
    }

    /// Longest ordered subsequence of tokens unique on both sides. Reordered or
    /// repeated words do not acquire an invented one-to-one correspondence.
    private static func orderedAnchors(_ left: [Token], _ right: [Token]) -> [(Int, Int)] {
        let a = uniquePositions(left), b = uniquePositions(right)
        var candidates: [(Int, Int)] = []
        for (index, token) in left.enumerated() {
            if a[token.bytes] == index, let other = b[token.bytes], other >= 0 {
                candidates.append((index, other))
            }
        }
        var tails: [Int] = []
        var tailCandidates: [Int] = []
        var predecessors: [Int] = []
        for (index, candidate) in candidates.enumerated() {
            var lower = 0, upper = tails.count
            while lower < upper {
                let middle = lower + (upper - lower) / 2
                if tails[middle] < candidate.1 { lower = middle + 1 }
                else { upper = middle }
            }
            predecessors.append(lower == 0 ? -1 : tailCandidates[lower - 1])
            if lower == tails.count {
                tails.append(candidate.1)
                tailCandidates.append(index)
            } else {
                tails[lower] = candidate.1
                tailCandidates[lower] = index
            }
        }
        var result: [(Int, Int)] = []
        var index = tailCandidates.last ?? -1
        while index >= 0 {
            result.append(candidates[index])
            index = predecessors[index]
        }
        return Array(result.reversed())
    }

    /// Exact shared prefixes/suffixes remain unmarked even where no unique
    /// anchor exists, as with repeated words. Only the remaining passage is marked.
    private static func appendGap(_ a: [Token], _ aRange: Range<Int>,
                                  _ b: [Token], _ bRange: Range<Int>,
                                  left: inout Builder, right: inout Builder) {
        var aLow = aRange.lowerBound, bLow = bRange.lowerBound
        while aLow < aRange.upperBound, bLow < bRange.upperBound,
              a[aLow].bytes == b[bLow].bytes {
            left.append(a[aLow], changed: false)
            right.append(b[bLow], changed: false)
            aLow += 1
            bLow += 1
        }
        var aHigh = aRange.upperBound, bHigh = bRange.upperBound
        while aHigh > aLow, bHigh > bLow, a[aHigh - 1].bytes == b[bHigh - 1].bytes {
            aHigh -= 1
            bHigh -= 1
        }
        left.append(a[aLow..<aHigh], changed: true)
        right.append(b[bLow..<bHigh], changed: true)
        left.append(a[aHigh..<aRange.upperBound], changed: false)
        right.append(b[bHigh..<bRange.upperBound], changed: false)
    }

    /// Join each retained run once, rather than repeatedly copying a growing
    /// string while walking thousands of unchanged anchors.
    private struct Builder {
        var runs: [Run] = []
        var fragments: [String] = []
        var currentState: Bool?

        mutating func append(_ token: Token, changed: Bool) {
            if currentState != changed {
                flush()
                currentState = changed
            }
            fragments.append(token.text)
        }

        mutating func append(_ tokens: ArraySlice<Token>, changed: Bool) {
            for token in tokens { append(token, changed: changed) }
        }

        mutating func flush() {
            if let currentState, !fragments.isEmpty {
                runs.append(Run(text: fragments.joined(), isChanged: currentState))
            }
            fragments.removeAll(keepingCapacity: true)
        }

        mutating func finish() -> [Run] {
            flush()
            return runs
        }
    }
}
