import Foundation

/// Transient presentation of excerpts returned by the original native search.
/// It owns no index, document content, permission, or persistent query history.
public struct PinkhaDocumentSearchState: Sendable, Equatable {
    public enum Phase: Sendable, Equatable {
        case idle, loading, results, refreshRequired, failed
    }

    public struct Request: Sendable, Equatable {
        public let id: UUID
        public let query: String
        fileprivate init(query: String) {
            id = UUID()
            self.query = query
        }
    }

    public struct Candidate: Sendable, Equatable {
        public let blockID: String
        public let excerpt: String
        public let highlights: [NSRange]

        public init(blockID: String, excerpt: String, highlights: [NSRange]) {
            self.blockID = blockID
            self.excerpt = excerpt
            self.highlights = highlights
        }
    }

    public struct Match: Sendable, Equatable, Identifiable {
        /// Presentation identity only; navigation always uses the original blockID.
        public let id: String
        public let blockID: String
        public let excerpt: String
        public let highlights: [NSRange]
    }

    public private(set) var query = ""
    public private(set) var phase: Phase = .idle
    public private(set) var activeRequest: Request?
    /// Associates displayed results with the original accepted request.
    /// Internal presentation identity; it grants no native search authority.
    private(set) var completedRequestID: UUID?
    public private(set) var matches: [Match] = []

    public init() {}

    public var hasQuery: Bool { query.contains { !$0.isWhitespace } }

    /// Canonically equal but byte-distinct queries are different native requests.
    @discardableResult
    public mutating func updateQuery(_ value: String) -> Bool {
        guard !query.utf8.elementsEqual(value.utf8) else { return false }
        query = value
        activeRequest = nil
        completedRequestID = nil
        matches = []
        phase = .idle
        return true
    }

    /// Call synchronously before scheduling the original asynchronous read.
    public mutating func begin() -> Request? {
        guard hasQuery, activeRequest == nil else { return nil }
        let request = Request(query: query)
        activeRequest = request
        completedRequestID = nil
        matches = []
        phase = .loading
        return request
    }

    public func isCurrent(_ request: Request) -> Bool {
        activeRequest?.id == request.id
            && activeRequest?.query.utf8.elementsEqual(request.query.utf8) == true
            && query.utf8.elementsEqual(request.query.utf8)
    }

    @discardableResult
    public mutating func finish(_ request: Request, candidates: [Candidate],
                                liveTextBlockIDs: Set<String>) -> Bool {
        guard isCurrent(request) else { return false }
        matches = candidates.enumerated().compactMap { index, candidate in
            guard !candidate.blockID.isEmpty, !candidate.excerpt.isEmpty,
                  let live = liveTextBlockIDs.firstIndex(of: candidate.blockID),
                  liveTextBlockIDs[live].utf8.elementsEqual(candidate.blockID.utf8) else { return nil }
            let utf16 = Array(candidate.excerpt.utf16)
            let ranges = candidate.highlights.filter { range in
                guard range.location >= 0, range.location <= utf16.count,
                      range.length > 0, range.length <= utf16.count - range.location,
                      Self.isScalarBoundary(range.location, in: utf16),
                      Self.isScalarBoundary(range.location + range.length, in: utf16) else { return false }
                return Range(range, in: candidate.excerpt) != nil
            }
            // Preserve repeated excerpts for one block; the provider does not
            // promise one result per block or a complete occurrence count.
            let bytes = Data(candidate.blockID.utf8).base64EncodedString()
            return Match(id: "\(index):\(bytes)", blockID: candidate.blockID,
                         excerpt: candidate.excerpt, highlights: ranges)
        }
        activeRequest = nil
        completedRequestID = request.id
        phase = .results
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Request) -> Bool {
        guard isCurrent(request) else { return false }
        activeRequest = nil
        completedRequestID = nil
        matches = []
        phase = .failed
        return true
    }

    /// Called by the actual document update stream or when the search leaves view.
    /// Retain the user's transient query, but never retain a stale native excerpt.
    public mutating func invalidateResults() {
        let hadSearch = phase != .idle
        activeRequest = nil
        completedRequestID = nil
        matches = []
        phase = hasQuery && hadSearch ? .refreshRequired : .idle
    }

    public mutating func reset() {
        query = ""
        activeRequest = nil
        completedRequestID = nil
        matches = []
        phase = .idle
    }

    /// String range conversion can retain an offset within a UTF-16 surrogate
    /// pair. Native highlight offsets must also begin and end on scalar boundaries.
    private static func isScalarBoundary(_ offset: Int, in utf16: [UInt16]) -> Bool {
        guard offset > 0, offset < utf16.count else { return true }
        return !(0xD800...0xDBFF).contains(utf16[offset - 1])
            || !(0xDC00...0xDFFF).contains(utf16[offset])
    }
}
