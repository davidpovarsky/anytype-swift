import Foundation
import TorahInspectorCore

/// Individual occurrences in already saved excerpts of one original group.
/// This value neither reads a provider nor changes the retained text or edition.
public struct PinkhaResearchExcerptFind: Sendable {
    public typealias Input = PinkhaResearchTopicDocuments.Input
    public static let maximumMatches = 4096

    public enum Failure: Error, Equatable, Sendable {
        case emptyQuery
        case noSavedExcerpts
        case changedInput
        case invalidPosition
        case changedPresentation
        case zeroLengthMatch
    }

    public struct Context: Equatable, Sendable {
        public let input: Input
        public let query: String
        public let localeIdentifier: String

        public init(input: Input, query: String, localeIdentifier: String) throws {
            guard !PinkhaResearchExcerptFind.normalizedQuery(query).isEmpty else {
                throw Failure.emptyQuery
            }
            self.input = input
            self.query = query
            self.localeIdentifier = localeIdentifier
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.input == rhs.input
                && lhs.query.utf8.elementsEqual(rhs.query.utf8)
                && lhs.localeIdentifier.utf8.elementsEqual(rhs.localeIdentifier.utf8)
        }
    }

    public struct MatchID: Hashable, Sendable {
        public let sourceID: UUID
        public let occurrence: Int
    }

    public struct Snippet: Sendable {
        public let before: String
        public let matched: String
        public let after: String
        public let omittedBefore: Bool
        public let omittedAfter: Bool
    }

    public struct Match: Identifiable, Sendable {
        public let id: MatchID
        /// Ordinal in the complete original group, including link-only members.
        public let sourceIndex: Int
        /// Coordinates in the unmodified original excerpt, not its preview.
        public let range: NSRange
        public let snippet: Snippet
    }

    public let context: Context
    public let matches: [Match]
    public let isTruncated: Bool
    public let savedSourceCount: Int
    public var totalSourceCount: Int { context.input.sources.count }
    public var linkOnlyCount: Int { totalSourceCount - savedSourceCount }

    public init(context: Context) throws {
        try Task.checkCancellation()
        let saved = context.input.sources.filter { $0.excerpt != nil }.count
        guard saved > 0 else { throw Failure.noSavedExcerpts }
        self.context = context
        savedSourceCount = saved
        let found = try Self.find(context)
        matches = found.matches
        isTruncated = found.truncated
    }

    public func validate(_ current: Context) throws {
        guard context == current else { throw Failure.changedInput }
    }

    public func match(at index: Int) throws -> Match {
        guard matches.indices.contains(index) else { throw Failure.invalidPosition }
        return matches[index]
    }

    public func source(at index: Int) throws -> PinkhaCollectedSource {
        let match = try match(at: index)
        guard context.input.sources.indices.contains(match.sourceIndex),
              let source = context.input.source(for: match.id.sourceID),
              context.input.sources[match.sourceIndex].id == source.id, source.excerpt != nil else {
            throw Failure.invalidPosition
        }
        return source
    }

    public func reviewInput(at index: Int) throws -> PinkhaCollectedSourceReview.Input {
        try .init(source: source(at: index), spaceID: context.input.spaceID,
                  objectID: context.input.objectID, sourceSnapshotID: context.input.sourceSnapshotID)
    }

    public static func normalizedQuery(_ query: String) -> String {
        query.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    private static func find(_ context: Context) throws -> (matches: [Match], truncated: Bool) {
        let needle = normalizedQuery(context.query)
        let locale = Locale(identifier: context.localeIdentifier)
        var matches: [Match] = []
        for (sourceIndex, source) in context.input.sources.enumerated() {
            try Task.checkCancellation()
            guard let text = source.excerpt?.text else { continue }
            var cursor = text.startIndex
            var occurrence = 0
            while cursor < text.endIndex {
                try Task.checkCancellation()
                guard let range = text.range(of: needle, options: [.caseInsensitive, .diacriticInsensitive],
                                             range: cursor..<text.endIndex, locale: locale) else { break }
                guard range.lowerBound < range.upperBound else { throw Failure.zeroLengthMatch }
                // The limit alone is not evidence of truncation. Observe one
                // additional genuine occurrence before reporting a partial list.
                if matches.count == maximumMatches { return (matches, true) }
                matches.append(Match(id: MatchID(sourceID: source.id, occurrence: occurrence),
                    sourceIndex: sourceIndex, range: NSRange(range, in: text),
                    snippet: snippet(text, range: range)))
                occurrence += 1
                cursor = range.upperBound
            }
        }
        return (matches, false)
    }

    private static func snippet(_ text: String, range: Range<String.Index>) -> Snippet {
        let prefix = text[..<range.lowerBound].suffix(60)
        let hit = text[range].prefix(80)
        let fullHit = hit.endIndex == range.upperBound
        let suffix = fullHit ? text[range.upperBound...].prefix(60) : text[range.upperBound..<range.upperBound]
        return Snippet(before: String(prefix), matched: String(hit), after: String(suffix),
            omittedBefore: prefix.startIndex != text.startIndex,
            omittedAfter: !fullHit || suffix.endIndex != text.endIndex)
    }
}

/// Per-search and per-occurrence authority. The App supplies the original native
/// group read and presenter checks; this state never opens a reader or writes.
public struct PinkhaResearchExcerptFindState {
    public enum Direction: Equatable, Sendable { case previous, next }

    public struct SearchRequest: Equatable, Sendable {
        public let id = UUID()
        public let context: PinkhaResearchExcerptFind.Context
        fileprivate let generation: UUID
    }

    public struct ReadRequest: Equatable, Sendable {
        public let id = UUID()
        public let index: Int
        fileprivate let generation: UUID
    }

    public struct Presentation: Identifiable, Sendable {
        public let id = UUID()
        public let source: PinkhaCollectedSource
        public let input: PinkhaCollectedSourceReview.Input
        public let match: PinkhaResearchExcerptFind.Match
        public let index: Int
        public let matchCount: Int
        public let isTruncated: Bool
        fileprivate let generation: UUID

        public var canMovePrevious: Bool { index > 0 }
        public var canMoveNext: Bool { index + 1 < matchCount }
    }

    public private(set) var context: PinkhaResearchExcerptFind.Context?
    public private(set) var result: PinkhaResearchExcerptFind?
    public private(set) var presentation: Presentation?
    public private(set) var error: Error?
    private var generation = UUID()
    private var activeSearch: SearchRequest?
    private var activeRead: ReadRequest?

    public init() {}

    public var isSearching: Bool { activeSearch != nil }
    public var isLoading: Bool { activeSearch != nil || activeRead != nil }

    @discardableResult
    public mutating func begin(_ context: PinkhaResearchExcerptFind.Context) -> SearchRequest {
        discard()
        self.context = context
        let request = SearchRequest(context: context, generation: generation)
        activeSearch = request
        return request
    }

    public func isCurrent(_ request: SearchRequest) -> Bool {
        activeSearch == request && request.generation == generation && context == request.context
    }

    public func isCurrent(_ request: ReadRequest) -> Bool {
        activeRead == request && request.generation == generation && result != nil
    }

    /// Cheap generation check for View evaluation; full input comparison occurs
    /// on explicit reads, navigation and the original reader handoff.
    public func isCurrent(presentationID: UUID, sourceID: UUID) -> Bool {
        guard let presentation else { return false }
        return !isLoading && result != nil && presentation.id == presentationID
            && presentation.source.id == sourceID && presentation.generation == generation
    }

    @discardableResult
    public mutating func complete(_ result: PinkhaResearchExcerptFind, for request: SearchRequest,
                                  current: PinkhaResearchExcerptFind.Context) throws -> Bool {
        guard isCurrent(request), result.context == request.context else { return false }
        do {
            try result.validate(current)
            self.result = result
            activeSearch = nil
            error = nil
            if result.matches.isEmpty { presentation = nil }
            else { presentation = try makePresentation(result, index: 0) }
            return true
        } catch {
            discard(error: error)
            throw error
        }
    }

    @discardableResult
    public mutating func complete(_ request: ReadRequest,
                                  current: PinkhaResearchExcerptFind.Context) throws -> Bool {
        guard isCurrent(request), let result else { return false }
        do {
            try result.validate(current)
            presentation = try makePresentation(result, index: request.index)
            activeRead = nil
            error = nil
            return true
        } catch {
            discard(error: error)
            throw error
        }
    }

    public mutating func move(_ direction: Direction, from presentationID: UUID,
                              current: PinkhaResearchExcerptFind.Context) throws -> ReadRequest? {
        guard let presentation, presentation.id == presentationID, let result,
              isCurrent(presentationID: presentationID, sourceID: presentation.source.id) else { return nil }
        do { try result.validate(current) }
        catch { discard(error: error); throw error }
        let next = presentation.index + (direction == .next ? 1 : -1)
        guard result.matches.indices.contains(next) else { return nil }
        return request(index: next)
    }

    public mutating func refresh(from presentationID: UUID,
                                 current: PinkhaResearchExcerptFind.Context) throws -> ReadRequest? {
        guard let presentation, presentation.id == presentationID, let result,
              isCurrent(presentationID: presentationID, sourceID: presentation.source.id) else { return nil }
        do { try result.validate(current) }
        catch { discard(error: error); throw error }
        return request(index: presentation.index)
    }

    @discardableResult
    public mutating func fail(_ failure: Error, for request: SearchRequest) -> Bool {
        guard isCurrent(request) else { return false }
        discard(error: failure is CancellationError ? nil : failure)
        return true
    }

    @discardableResult
    public mutating func fail(_ failure: Error, for request: ReadRequest) -> Bool {
        guard isCurrent(request) else { return false }
        discard(error: failure is CancellationError ? nil : failure)
        return true
    }

    /// A valid current identity is consumed before either full-input comparison
    /// can fail. A retained callback therefore cannot open the reader twice.
    @discardableResult
    public mutating func consumeReader(from presentationID: UUID,
                                       current: PinkhaResearchExcerptFind.Context,
                                       selected: PinkhaCollectedSourceReview.Input) throws -> Bool {
        guard let presentation, let result,
              isCurrent(presentationID: presentationID, sourceID: selected.sourceID) else { return false }
        discard()
        do {
            try result.validate(current)
            guard presentation.input == selected else { throw PinkhaResearchExcerptFind.Failure.changedPresentation }
            return true
        } catch {
            self.error = error
            throw error
        }
    }

    public mutating func discard(error: Error? = nil) {
        generation = UUID()
        activeSearch = nil
        activeRead = nil
        context = nil
        result = nil
        presentation = nil
        self.error = error
    }

    private mutating func request(index: Int) -> ReadRequest {
        // Retire this card synchronously before the host starts its awaited read.
        presentation = nil
        error = nil
        let request = ReadRequest(index: index, generation: generation)
        activeRead = request
        return request
    }

    private func makePresentation(_ result: PinkhaResearchExcerptFind, index: Int) throws -> Presentation {
        try Presentation(source: result.source(at: index), input: result.reviewInput(at: index),
            match: result.match(at: index), index: index, matchCount: result.matches.count,
            isTruncated: result.isTruncated, generation: generation)
    }
}
