import Foundation
import TorahInspectorCore

/// Ordered study of existing saved excerpts. The original full-group input also
/// retains link-only members; no text, edition, provider read or store is added.
public struct PinkhaResearchSourceStudy: Sendable {
    public typealias Input = PinkhaResearchTopicDocuments.Input

    public enum Failure: Error, Equatable, Sendable {
        case noSavedExcerpts
        case invalidPosition
        case changedInput
        case changedPresentation
    }

    public let input: Input
    public let savedSourceIDs: [UUID]
    private let savedIndices: [UUID: Int]
    public var totalCount: Int { input.sources.count }
    public var savedCount: Int { savedSourceIDs.count }
    public var linkOnlyCount: Int { totalCount - savedCount }

    public init(input: Input) throws {
        let saved = input.sources.filter { $0.excerpt != nil }.map(\.id)
        guard !saved.isEmpty else { throw Failure.noSavedExcerpts }
        self.input = input
        savedSourceIDs = saved
        savedIndices = Dictionary(uniqueKeysWithValues: saved.enumerated().map { ($0.element, $0.offset) })
    }

    /// Capture UUIDs are identity; saved positions are only navigation offsets.
    /// Built once with this immutable input, so each native index row is O(1).
    public func savedIndex(for sourceID: UUID) -> Int? {
        savedIndices[sourceID]
    }

    /// A transient view over this exact collected group. Reuse the board's
    /// original text/label matching; results never become a new read snapshot.
    /// UUIDs, stored bytes, link-only rows and native collection order survive.
    public func indexSources(matching query: String) -> [PinkhaCollectedSource] {
        guard query.contains(where: { !$0.isWhitespace }) else { return input.sources }
        return PinkhaResearchBoardProjection(spaceID: input.spaceID,
            sources: input.sources, questions: [], related: nil, query: query).sources
    }

    public func source(at index: Int) throws -> PinkhaCollectedSource {
        guard savedSourceIDs.indices.contains(index),
              let source = input.source(for: savedSourceIDs[index]), source.excerpt != nil else {
            throw Failure.invalidPosition
        }
        return source
    }

    public func reviewInput(at index: Int) throws -> PinkhaCollectedSourceReview.Input {
        try .init(source: source(at: index), spaceID: input.spaceID, objectID: input.objectID,
                  sourceSnapshotID: input.sourceSnapshotID)
    }

    /// Exact original scope, generation and complete ordered group payload.
    /// Link-only members participate even though they have no saved text to show.
    public func validate(_ current: Input) throws {
        guard current == input else { throw Failure.changedInput }
    }
}

/// Transient presentation authority. The App supplies the original authorized
/// group read and owner checks; this value never opens a reader or writes data.
public struct PinkhaResearchSourceStudyState {
    public enum Direction: Equatable, Sendable { case previous, next }

    public struct Request: Equatable, Sendable {
        public let id = UUID()
        public let index: Int
        fileprivate let generation: UUID
    }

    public struct Presentation: Identifiable, Sendable {
        public let id = UUID()
        public let source: PinkhaCollectedSource
        public let input: PinkhaCollectedSourceReview.Input
        public let index: Int
        public let savedCount: Int
        public let totalCount: Int
        public let linkOnlyCount: Int
        fileprivate let generation: UUID

        public var canMovePrevious: Bool { index > 0 }
        public var canMoveNext: Bool { index + 1 < savedCount }
    }

    /// One current index over the retained full group. Returning from it requests
    /// a fresh read of the origin capture; it never restores an old card.
    public struct IndexPresentation: Identifiable, Sendable {
        public let id = UUID()
        public let originSourceID: UUID
        public let originIndex: Int
        fileprivate let generation: UUID
    }

    public private(set) var study: PinkhaResearchSourceStudy?
    public private(set) var presentation: Presentation?
    public private(set) var indexPresentation: IndexPresentation?
    public private(set) var error: Error?
    private var generation = UUID()
    private var active: Request?
    private var targetIndex: Int?
    public var isLoading: Bool { active != nil }
    public var canRetry: Bool {
        study != nil && active == nil && presentation == nil && indexPresentation == nil
    }

    public init() {}

    @discardableResult
    public mutating func begin(_ study: PinkhaResearchSourceStudy) -> Request {
        discard()
        self.study = study
        return request(index: 0)
    }

    public func isCurrent(_ request: Request) -> Bool {
        active == request && request.generation == generation && study != nil
    }

    /// Cheap per-presentation check. Complete payload validation stays on explicit
    /// reads/actions, rather than being repeated for each SwiftUI body evaluation.
    public func isCurrent(presentationID: UUID, sourceID: UUID) -> Bool {
        guard let presentation else { return false }
        return active == nil && study != nil && presentation.id == presentationID
            && presentation.source.id == sourceID && presentation.generation == generation
    }

    public func isCurrent(indexID: UUID) -> Bool {
        guard let indexPresentation else { return false }
        return active == nil && presentation == nil && study != nil
            && indexPresentation.id == indexID && indexPresentation.generation == generation
    }

    /// Retire every old card/request before the host displays the native index.
    /// The study and origin remain available without retaining text authority.
    @discardableResult
    public mutating func beginIndex(from presentationID: UUID) -> IndexPresentation? {
        guard let presentation,
              isCurrent(presentationID: presentationID, sourceID: presentation.source.id) else { return nil }
        generation = UUID()
        active = nil
        self.presentation = nil
        error = nil
        targetIndex = presentation.index
        let index = IndexPresentation(originSourceID: presentation.source.id,
            originIndex: presentation.index, generation: generation)
        indexPresentation = index
        return index
    }

    /// Consume the current index before any awaited original authorized read.
    /// Foreign and link-only UUIDs cannot acquire a saved-text request.
    public mutating func select(sourceID: UUID, from indexID: UUID) -> Request? {
        guard isCurrent(indexID: indexID), let index = study?.savedIndex(for: sourceID) else { return nil }
        return request(index: index)
    }

    public mutating func returnFromIndex(_ indexID: UUID) -> Request? {
        guard isCurrent(indexID: indexID), let indexPresentation else { return nil }
        return select(sourceID: indexPresentation.originSourceID, from: indexID)
    }

    @discardableResult
    public mutating func complete(_ request: Request,
                                  current: PinkhaResearchSourceStudy.Input) throws -> Bool {
        guard isCurrent(request), let study else { return false }
        do {
            try study.validate(current)
            let source = try study.source(at: request.index)
            let input = try study.reviewInput(at: request.index)
            presentation = Presentation(source: source, input: input, index: request.index,
                savedCount: study.savedCount, totalCount: study.totalCount,
                linkOnlyCount: study.linkOnlyCount, generation: generation)
            active = nil
            error = nil
            return true
        } catch {
            discard(error: error)
            throw error
        }
    }

    /// Retire the old presentation synchronously, before the host starts an
    /// awaited read for an adjacent capture. Out-of-bounds/stale menus do nothing.
    public mutating func move(_ direction: Direction, from presentationID: UUID) -> Request? {
        guard let presentation, presentation.id == presentationID, let study,
              isCurrent(presentationID: presentationID, sourceID: presentation.source.id) else { return nil }
        let next = presentation.index + (direction == .next ? 1 : -1)
        guard study.savedSourceIDs.indices.contains(next) else { return nil }
        return request(index: next)
    }

    public mutating func refresh(from presentationID: UUID) -> Request? {
        guard let presentation, presentation.id == presentationID,
              isCurrent(presentationID: presentationID, sourceID: presentation.source.id) else { return nil }
        return request(index: presentation.index)
    }

    public mutating func retry() -> Request? {
        guard canRetry, let targetIndex else { return nil }
        return request(index: targetIndex)
    }

    @discardableResult
    public mutating func fail(_ failure: Error, for request: Request) -> Bool {
        guard isCurrent(request) else { return false }
        if failure is CancellationError {
            discard()
        } else if failure is TorahRelatedDocumentsAccessError {
            discard(error: failure)
        } else {
            active = nil
            presentation = nil
            error = failure
        }
        return true
    }

    /// Consume once before the original synchronous reader handoff. Both the
    /// authorized full-group reread and original selected-capture input must
    /// match. Even a failed validation cannot rearm a retained presentation.
    @discardableResult
    public mutating func consumeReader(from presentationID: UUID,
                                       current: PinkhaResearchSourceStudy.Input,
                                       selected: PinkhaCollectedSourceReview.Input) throws -> Bool {
        guard let presentation, let study,
              isCurrent(presentationID: presentationID, sourceID: selected.sourceID) else { return false }
        discard()
        do {
            try study.validate(current)
            guard presentation.input == selected else {
                throw PinkhaResearchSourceStudy.Failure.changedPresentation
            }
            return true
        } catch {
            self.error = error
            throw error
        }
    }

    public mutating func discard(error: Error? = nil) {
        generation = UUID()
        active = nil
        presentation = nil
        indexPresentation = nil
        study = nil
        targetIndex = nil
        self.error = error
    }

    private mutating func request(index: Int) -> Request {
        presentation = nil
        indexPresentation = nil
        error = nil
        targetIndex = index
        let request = Request(index: index, generation: generation)
        active = request
        return request
    }
}
