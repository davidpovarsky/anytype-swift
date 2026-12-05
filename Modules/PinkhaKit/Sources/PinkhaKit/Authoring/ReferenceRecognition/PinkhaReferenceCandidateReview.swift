import Foundation

/// Ephemeral, read-only review of candidates already returned by the original
/// recognition service. Focusing or dismissing an occurrence never saves a link.
public struct PinkhaReferenceCandidateReview: Sendable {
    public struct Occurrence: Identifiable, Sendable {
        public let id: String
        public let ordinal: Int
        public let citation: String
        public let utf16Range: NSRange
        public let candidates: [PinkhaReferenceCandidate]
        fileprivate let visualRange: NSRange
    }

    public struct Preview: Sendable {
        public let before: String
        public let highlighted: String
        public let after: String
        /// Visual emphasis may enclose a whole grapheme when the service matched
        /// only part of it. The original candidate's range is never changed.
        public let utf16Range: NSRange
    }

    public let occurrences: [Occurrence]
    public let rejectedCandidateCount: Int
    public private(set) var focusedOccurrenceID: String?
    private let selectedText: String
    private var dismissed = Set<String>()

    public init(selectedText: String, candidates: [PinkhaReferenceCandidate]) {
        self.selectedText = selectedText
        var scalarIndices: [Int: String.Index] = [:]
        var offset = 0
        for index in selectedText.unicodeScalars.indices {
            scalarIndices[offset] = index
            offset += selectedText.unicodeScalars[index].value > 0xffff ? 2 : 1
        }
        scalarIndices[offset] = selectedText.endIndex
        let length = offset
        var boundaries = [0]
        offset = 0
        for character in selectedText {
            offset += String(character).utf16.count
            boundaries.append(offset)
        }

        var grouped: [String: [PinkhaReferenceCandidate]] = [:]
        var seen = Set<String>()
        var rejected = 0
        for candidate in candidates {
            let range = candidate.utf16Range
            // Validate without overflow or canonical Unicode equality. Only
            // exact scalar boundaries can identify bytes from this excerpt.
            guard range.location >= 0, range.length > 0,
                  range.location <= length, range.length <= length - range.location,
                  let lower = scalarIndices[range.location],
                  let upper = scalarIndices[range.location + range.length],
                  String(selectedText.unicodeScalars[lower..<upper]).utf8
                    .elementsEqual(candidate.citation.utf8) else {
                rejected += 1
                continue
            }
            guard seen.insert(candidate.id).inserted else { continue }
            let id = "\(range.location):\(range.length)"
            grouped[id, default: []].append(candidate)
        }
        let ordered = grouped.values.sorted {
            let lhs = $0[0].utf16Range, rhs = $1[0].utf16Range
            return lhs.location == rhs.location ? lhs.length < rhs.length : lhs.location < rhs.location
        }
        occurrences = ordered.enumerated().map { index, options in
            let candidate = options[0]
            let range = candidate.utf16Range
            let startIndex = Self.lowerBound(range.location, in: boundaries)
            let lower = boundaries[boundaries[startIndex] == range.location ? startIndex : startIndex - 1]
            let upper = boundaries[Self.lowerBound(range.location + range.length, in: boundaries)]
            return Occurrence(id: "\(range.location):\(range.length)", ordinal: index + 1,
                citation: candidate.citation, utf16Range: range, candidates: options,
                visualRange: NSRange(location: lower, length: upper - lower))
        }
        rejectedCandidateCount = rejected
        focusedOccurrenceID = occurrences.first?.id
    }

    public var visibleOccurrences: [Occurrence] {
        occurrences.filter { !dismissed.contains($0.id) }
    }

    public var dismissedOccurrenceCount: Int { dismissed.count }

    public var focusedOccurrence: Occurrence? {
        guard let focusedOccurrenceID, !dismissed.contains(focusedOccurrenceID) else { return nil }
        return occurrences.first { $0.id == focusedOccurrenceID }
    }

    public var preview: Preview? {
        guard let occurrence = focusedOccurrence,
              let range = Range(occurrence.visualRange, in: selectedText) else { return nil }
        return Preview(before: String(selectedText[..<range.lowerBound]),
            highlighted: String(selectedText[range]), after: String(selectedText[range.upperBound...]),
            utf16Range: occurrence.visualRange)
    }

    @discardableResult
    public mutating func focus(_ id: String?) -> Bool {
        if let id {
            guard !dismissed.contains(id), occurrences.contains(where: { $0.id == id }) else { return false }
        }
        focusedOccurrenceID = id
        return true
    }

    @discardableResult
    public mutating func focusNext() -> Bool {
        let visible = visibleOccurrences
        guard !visible.isEmpty else { return false }
        if let index = visible.firstIndex(where: { $0.id == focusedOccurrenceID }) {
            focusedOccurrenceID = visible[(index + 1) % visible.count].id
        } else {
            focusedOccurrenceID = visible[0].id
        }
        return true
    }

    @discardableResult
    public mutating func dismiss(_ id: String) -> Bool {
        guard let occurrence = occurrences.first(where: { $0.id == id }),
              dismissed.insert(id).inserted else { return false }
        if focusedOccurrenceID == id {
            let visible = visibleOccurrences
            focusedOccurrenceID = (visible.first { $0.ordinal > occurrence.ordinal } ?? visible.first)?.id
        }
        return true
    }

    public mutating func restoreDismissed() {
        dismissed.removeAll()
        if focusedOccurrenceID == nil { focusedOccurrenceID = occurrences.first?.id }
    }

    private static func lowerBound(_ value: Int, in boundaries: [Int]) -> Int {
        var low = 0, high = boundaries.count
        while low < high {
            let middle = low + (high - low) / 2
            if boundaries[middle] < value { low = middle + 1 } else { high = middle }
        }
        return low
    }
}
