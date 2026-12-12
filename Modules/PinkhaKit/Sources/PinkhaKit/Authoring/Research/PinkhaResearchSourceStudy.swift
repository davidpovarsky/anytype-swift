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
    public private(set) var focusedQuery: String?
    private var focusedSourceIDs: [UUID]?
    private var focusedIndices: [UUID: Int] = [:]
    public var navigationSourceIDs: [UUID] { focusedSourceIDs ?? savedSourceIDs }
    public var navigationCount: Int { navigationSourceIDs.count }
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

    /// Only the navigation list is focused. The original complete input, saved
    /// offsets, payloads and link-only witnesses remain unchanged.
    public func matchingSavedSourceIDs(_ query: String) -> [UUID] {
        indexSources(matching: query).compactMap { savedIndices[$0.id] == nil ? nil : $0.id }
    }

    public func navigationIndex(for sourceID: UUID) -> Int? {
        focusedSourceIDs == nil ? savedIndices[sourceID] : focusedIndices[sourceID]
    }

    public func focusing(matching query: String) -> Self? {
        guard query.contains(where: { !$0.isWhitespace }) else { return nil }
        let ids = matchingSavedSourceIDs(query)
        guard !ids.isEmpty else { return nil }
        var next = self
        next.focusedQuery = query
        next.focusedSourceIDs = ids
        next.focusedIndices = Dictionary(uniqueKeysWithValues: ids.enumerated().map { ($0.element, $0.offset) })
        return next
    }

    public func includingAllSavedSources() -> Self {
        var next = self
        next.focusedQuery = nil
        next.focusedSourceIDs = nil
        next.focusedIndices = [:]
        return next
    }

    /// Used only after the original return contract validates the complete
    /// ordered payload. A new snapshot generation does not erase user focus.
    fileprivate func retainingNavigation(from original: Self) -> Self {
        var next = self
        next.focusedQuery = original.focusedQuery
        next.focusedSourceIDs = original.focusedSourceIDs
        next.focusedIndices = original.focusedIndices
        return next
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
        public let navigationIndex: Int?
        public let navigationCount: Int
        public let focusedQuery: String?
        fileprivate let generation: UUID

        public var canMovePrevious: Bool { navigationIndex.map { $0 > 0 } ?? false }
        public var canMoveNext: Bool { navigationIndex.map { $0 + 1 < navigationCount } ?? false }
    }

    /// One current index over the retained full group. Returning from it requests
    /// a fresh read of the origin capture; it never restores an old card.
    public struct IndexPresentation: Identifiable, Sendable {
        public let id = UUID()
        public let originSourceID: UUID
        public let originIndex: Int
        fileprivate let generation: UUID
    }


    /// A child comparison retains its exact origin without keeping the old card
    /// alive. Only its matching, freshly validated return can create a new card.
    public struct ComparisonOrigin: Identifiable, Sendable {
        public let id = UUID()
        public let sourceID: UUID
        public let index: Int
        fileprivate let generation: UUID
    }

    public private(set) var study: PinkhaResearchSourceStudy?
    public private(set) var presentation: Presentation?
    public private(set) var indexPresentation: IndexPresentation?
    public private(set) var comparisonOrigin: ComparisonOrigin?
    public private(set) var error: Error?
    private var generation = UUID()
    private var active: Request?
    private var targetIndex: Int?
    public var isLoading: Bool { active != nil }
    public var canRetry: Bool {
        study != nil && active == nil && presentation == nil && indexPresentation == nil
            && comparisonOrigin == nil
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


    public func isCurrent(comparisonID: UUID) -> Bool {
        guard let comparisonOrigin else { return false }
        return active == nil && presentation == nil && indexPresentation == nil && study != nil
            && comparisonOrigin.id == comparisonID && comparisonOrigin.generation == generation
    }

    @discardableResult
    public mutating func beginComparison(from presentationID: UUID) -> ComparisonOrigin? {
        guard let presentation,
              isCurrent(presentationID: presentationID, sourceID: presentation.source.id) else { return nil }
        generation = UUID()
        active = nil
        self.presentation = nil
        indexPresentation = nil
        error = nil
        targetIndex = presentation.index
        let origin = ComparisonOrigin(sourceID: presentation.source.id,
            index: presentation.index, generation: generation)
        comparisonOrigin = origin
        return origin
    }

    /// Called after the child consumer's original authorized full-group read.
    /// The existing completion path creates a fresh presentation for this UUID.
    @discardableResult
    public mutating func completeComparisonReturn(_ originID: UUID,
                                                  current: PinkhaResearchSourceStudy.Input) throws -> Bool {
        guard isCurrent(comparisonID: originID), let comparisonOrigin,
              study?.savedIndex(for: comparisonOrigin.sourceID) == comparisonOrigin.index else { return false }
        let request = request(index: comparisonOrigin.index)
        return try complete(request, current: current)
    }

    @discardableResult
    public mutating func consumeComparisonReader(_ originID: UUID,
                                                 current: PinkhaResearchSourceStudy.Input) throws -> Bool {
        guard isCurrent(comparisonID: originID), let study else { return false }
        discard()
        do {
            try study.validate(current)
            return true
        } catch {
            self.error = error
            throw error
        }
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

    /// Explicitly starts the matching saved-capture set. Keep the origin when
    /// it matches; otherwise this deliberate action starts at the first match.
    /// Empty/link-only matches never consume the current index.
    public mutating func focus(matching query: String, from indexID: UUID) -> Request? {
        guard isCurrent(indexID: indexID), let indexPresentation,
              let focused = study?.focusing(matching: query),
              let first = focused.navigationSourceIDs.first else { return nil }
        let sourceID = focused.navigationIndex(for: indexPresentation.originSourceID) != nil
            ? indexPresentation.originSourceID : first
        guard let index = focused.savedIndex(for: sourceID) else { return nil }
        study = focused
        return request(index: index)
    }

    /// Returning to the complete navigation set checks the same current capture
    /// again. It never silently jumps to another saved source.
    public mutating func includeAllSavedSources(from presentationID: UUID) -> Request? {
        guard let presentation, let study, study.focusedQuery != nil,
              isCurrent(presentationID: presentationID, sourceID: presentation.source.id) else { return nil }
        self.study = study.includingAllSavedSources()
        return request(index: presentation.index)
    }

    public mutating func includeAllSavedSources(fromIndex indexID: UUID) -> Request? {
        guard isCurrent(indexID: indexID), let indexPresentation,
              let study, study.focusedQuery != nil else { return nil }
        self.study = study.includingAllSavedSources()
        return request(index: indexPresentation.originIndex)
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
                linkOnlyCount: study.linkOnlyCount,
                navigationIndex: study.navigationIndex(for: source.id),
                navigationCount: study.navigationCount, focusedQuery: study.focusedQuery,
                generation: generation)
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
        guard let position = study.navigationIndex(for: presentation.source.id) else { return nil }
        let next = position + (direction == .next ? 1 : -1)
        guard study.navigationSourceIDs.indices.contains(next),
              let originalIndex = study.savedIndex(for: study.navigationSourceIDs[next]) else { return nil }
        return request(index: originalIndex)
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
        comparisonOrigin = nil
        study = nil
        targetIndex = nil
        self.error = error
    }

    private mutating func request(index: Int) -> Request {
        presentation = nil
        indexPresentation = nil
        comparisonOrigin = nil
        error = nil
        targetIndex = index
        let request = Request(index: index, generation: generation)
        active = request
        return request
    }
}

/// One comparison child of an existing saved-source study. This value retains
/// the complete accepted group; display filtering cannot narrow its witness.
/// It neither reads a provider nor opens a reader.
public struct PinkhaResearchSourceStudyComparisonState {
    public typealias Study = PinkhaResearchSourceStudy
    public typealias Origin = PinkhaResearchSourceStudyState.ComparisonOrigin

    public enum Action: Equatable, Sendable {
        case compare(UUID)
        case returnToOrigin
        case openReader
    }

    public struct Request: Equatable, Sendable {
        public let id = UUID()
        public let action: Action
        fileprivate let generation: UUID
    }

    public struct Pair: Identifiable, Sendable {
        public let id = UUID()
        public let originSourceID: UUID
        public let partnerSourceID: UUID
        public let sources: [PinkhaCollectedSource]
    }

    public let study: Study
    public let origin: Origin
    public private(set) var pair: Pair?
    public private(set) var isPresented = false
    public private(set) var isRetired = false
    public private(set) var error: Error?
    private var generation = UUID()
    private var active: Request?
    private var readerIntent: (pairID: UUID, selection: TorahInspectorSelection)?

    public var isLoading: Bool { active != nil }
    public var canChoose: Bool { !isRetired && active == nil && pair == nil }
    public var canReturn: Bool { !isRetired && pair == nil }
    public var presentedPair: Pair? { isPresented && !isRetired ? pair : nil }
    public var originSource: PinkhaCollectedSource? { study.input.source(for: origin.sourceID) }

    public init(study: Study, origin: Origin) throws {
        guard study.savedIndex(for: origin.sourceID) == origin.index,
              try study.source(at: origin.index).id == origin.sourceID else {
            throw Study.Failure.changedPresentation
        }
        self.study = study
        self.origin = origin
    }

    /// Original UUIDs, original collected order and full capture values survive.
    /// Link-only captures are valid partners; the original renderer owns loading.
    public func candidates(matching query: String) -> [PinkhaCollectedSource] {
        study.indexSources(matching: query).filter { $0.id != origin.sourceID }
    }

    public func isCurrent(_ request: Request) -> Bool {
        !isRetired && active == request && request.generation == generation
    }

    public func isCurrent(pairID: UUID) -> Bool {
        !isRetired && active == nil && pair?.id == pairID
    }

    public mutating func beginCompare(partnerID: UUID) -> Request? {
        guard canChoose, partnerID != origin.sourceID,
              study.input.source(for: partnerID) != nil else { return nil }
        return request(.compare(partnerID))
    }

    @discardableResult
    public mutating func completeCompare(_ request: Request, current: Study.Input) throws -> Bool {
        guard isCurrent(request), case let .compare(partnerID) = request.action else { return false }
        do {
            try study.validate(current)
            guard let first = originSource, let second = study.input.source(for: partnerID),
                  first.id != second.id else { throw Study.Failure.changedPresentation }
            pair = Pair(originSourceID: first.id, partnerSourceID: second.id, sources: [first, second])
            active = nil
            isPresented = true
            error = nil
            return true
        } catch {
            retire(error: error)
            throw error
        }
    }

    /// The unchanged renderer has validated its actual pane/document/segment.
    /// Preserve its exact returned selection, rather than deriving a new range
    /// or edition from a title. Only this current child can record an intent.
    @discardableResult
    public mutating func recordReader(_ selection: TorahInspectorSelection, pairID: UUID) -> Bool {
        guard isPresented, isCurrent(pairID: pairID), readerIntent == nil else { return false }
        readerIntent = (pairID, selection)
        return true
    }

    public mutating func hide(_ pairID: UUID) {
        guard isCurrent(pairID: pairID) else { return }
        isPresented = false
    }

    /// A nil sheet binding is not dismissal. Only the matching actual callback
    /// consumes this child and starts its one authorized return or reader read.
    public mutating func didDismiss(_ pairID: UUID) -> Request? {
        guard isCurrent(pairID: pairID) else { return nil }
        let action: Action = readerIntent?.pairID == pairID ? .openReader : .returnToOrigin
        pair = nil
        isPresented = false
        return request(action, preservingReader: action == .openReader)
    }

    /// Choosing Return can retire a pending pair read. It cannot bypass an
    /// actually presented child or revive the card that opened the chooser.
    public mutating func beginReturn() -> Request? {
        guard canReturn else { return nil }
        return request(.returnToOrigin)
    }

    @discardableResult
    public mutating func completeReturn(_ request: Request, current: Study.Input) throws -> Bool {
        guard isCurrent(request), request.action == .returnToOrigin else { return false }
        retire()
        do {
            try study.validate(current)
            return true
        } catch {
            self.error = error
            throw error
        }
    }

    public mutating func consumeReader(_ request: Request, current: Study.Input) throws
        -> TorahInspectorSelection? {
        guard isCurrent(request), request.action == .openReader,
              let intent = readerIntent else { return nil }
        retire()
        do {
            try study.validate(current)
            return intent.selection
        } catch {
            self.error = error
            throw error
        }
    }

    @discardableResult
    public mutating func fail(_ failure: Error, for request: Request) -> Bool {
        guard isCurrent(request) else { return false }
        if failure is CancellationError || failure is TorahRelatedDocumentsAccessError {
            retire(error: failure)
        } else {
            active = nil
            pair = nil
            isPresented = false
            readerIntent = nil
            error = failure
        }
        return true
    }

    public mutating func retire(error: Error? = nil) {
        generation = UUID()
        active = nil
        pair = nil
        isPresented = false
        readerIntent = nil
        isRetired = true
        self.error = error
    }

    private mutating func request(_ action: Action, preservingReader: Bool = false) -> Request {
        generation = UUID()
        if !preservingReader { readerIntent = nil }
        error = nil
        let request = Request(action: action, generation: generation)
        active = request
        return request
    }
}


/// A saved-card handoff to the original source-question consumer. The old card
/// is retired by its owner before entry starts. This value owns neither a
/// repository nor an editor and cannot infer native navigation completion.
public struct PinkhaResearchSourceStudyQuestionHandoff {
    public typealias Study = PinkhaResearchSourceStudy

    public struct Origin: Sendable {
        public let id = UUID()
        public let study: Study
        public let presentationID: UUID
        public let source: PinkhaCollectedSource
        public let index: Int

        public init(study: Study, presentation: PinkhaResearchSourceStudyState.Presentation) throws {
            let source = try study.source(at: presentation.index)
            guard source.id == presentation.source.id,
                  try study.reviewInput(at: presentation.index) == presentation.input,
                  presentation.savedCount == study.savedCount,
                  presentation.totalCount == study.totalCount,
                  presentation.linkOnlyCount == study.linkOnlyCount else {
                throw Study.Failure.changedPresentation
            }
            self.study = study
            presentationID = presentation.id
            self.source = source
            index = presentation.index
        }

        /// A question edit may reload the original model and change its source
        /// generation. Do not complete an old Study request against that input.
        /// A NEW Study is allowed only after the complete old source group and
        /// raw scope match. The App separately authorizes the new input/read.
        public func replacementStudy(current: Study.Input) throws -> Study {
            try study.input.validateSources(current.sources, spaceID: current.spaceID,
                objectID: current.objectID, group: current.group)
            let replacement = try Study(input: current).retainingNavigation(from: study)
            guard replacement.savedIndex(for: source.id) == index,
                  try replacement.source(at: index).id == source.id else {
                throw Study.Failure.changedPresentation
            }
            return replacement
        }
    }

    public enum Action: Hashable, Sendable { case enterQuestions, returnToSource }

    public struct Request: Hashable, Sendable {
        public let id = UUID()
        public let action: Action
        fileprivate let generation: UUID
    }

    public struct Child: Identifiable, Sendable {
        public let id = UUID()
        public let source: PinkhaCollectedSource
    }

    public let origin: Origin
    public private(set) var child: Child?
    public private(set) var isPresented = false
    public private(set) var hasActuallyDismissed = false
    public private(set) var parentIsVisible: Bool
    public private(set) var hasAttemptedReturn = false
    public private(set) var isConsumed = false
    public private(set) var isRetired = false
    public private(set) var error: Error?
    private var generation = UUID()
    private var active: Request?
    private var entryHasStarted = false

    public init(study: Study, presentation: PinkhaResearchSourceStudyState.Presentation,
                parentIsVisible: Bool) throws {
        origin = try Origin(study: study, presentation: presentation)
        self.parentIsVisible = parentIsVisible
    }

    public var isLoading: Bool { active != nil }
    public var presentedChild: Child? {
        !isRetired && !isConsumed && isPresented ? child : nil
    }
    public var holdsChildLifetime: Bool {
        child != nil && !isRetired && !isConsumed
    }
    public var canRetryReturn: Bool {
        hasActuallyDismissed && parentIsVisible && active == nil
            && hasAttemptedReturn && !isRetired && !isConsumed
    }

    public func isCurrent(_ request: Request) -> Bool {
        active == request && request.generation == generation && !isRetired && !isConsumed
    }

    public mutating func beginEntry() -> Request? {
        guard !entryHasStarted, !isRetired, !isConsumed, parentIsVisible,
              active == nil, child == nil else { return nil }
        entryHasStarted = true
        let request = Request(action: .enterQuestions, generation: generation)
        active = request
        error = nil
        return request
    }

    @discardableResult
    public mutating func completeEntry(_ request: Request, current: Study.Input) throws -> Bool {
        guard isCurrent(request), request.action == .enterQuestions,
              parentIsVisible, child == nil else { return false }
        try origin.study.validate(current)
        child = Child(source: origin.source)
        isPresented = true
        active = nil
        error = nil
        return true
    }

    /// A nil sheet binding is only a hide request. Retain the exact child until
    /// its actual onDismiss, including while the parent is temporarily covered.
    public mutating func hide(_ childID: UUID) {
        guard child?.id == childID, !hasActuallyDismissed, !isRetired, !isConsumed else { return }
        isPresented = false
    }

    @discardableResult
    public mutating func didDismiss(_ childID: UUID) -> Bool {
        guard child?.id == childID, !hasActuallyDismissed, !isRetired, !isConsumed else { return false }
        isPresented = false
        hasActuallyDismissed = true
        return true
    }

    public mutating func parentDidAppear() {
        guard !isRetired, !isConsumed else { return }
        parentIsVisible = true
    }

    /// Disappearance never proves child dismissal. An in-flight read loses its
    /// request token; a return that already began requires an explicit retry.
    public mutating func parentDidDisappear() {
        parentIsVisible = false
        if let active {
            self.active = nil
            generation = UUID()
            error = CancellationError()
            if active.action == .enterQuestions { isRetired = true }
        }
    }

    public mutating func beginReturn(explicitRetry: Bool = false) -> Request? {
        guard hasActuallyDismissed, parentIsVisible, child != nil,
              active == nil, !isRetired, !isConsumed,
              !hasAttemptedReturn || explicitRetry else { return nil }
        hasAttemptedReturn = true
        let request = Request(action: .returnToSource, generation: generation)
        active = request
        error = nil
        return request
    }

    /// Consume before the App's restore callback. A throwing or retiring callback
    /// cannot rearm this original child or replay the completed return.
    public mutating func completeReturn(_ request: Request, current: Study.Input) throws -> Origin? {
        guard isCurrent(request), request.action == .returnToSource,
              hasActuallyDismissed, parentIsVisible else { return nil }
        _ = try origin.replacementStudy(current: current)
        active = nil
        isConsumed = true
        isPresented = false
        error = nil
        return origin
    }

    @discardableResult
    public mutating func fail(_ request: Request, error: Error) -> Bool {
        guard isCurrent(request) else { return false }
        active = nil
        self.error = error
        return true
    }

    public mutating func retire(error: Error? = nil) {
        generation = UUID()
        active = nil
        isPresented = false
        parentIsVisible = false
        isRetired = true
        self.error = error
    }
}

public extension PinkhaResearchSourceStudyState {
    /// This is an explicit NEW Study after an original authorized read. The old
    /// immutable Study.validate equality and all old request tokens stay intact.
    mutating func beginQuestionReturn(_ origin: PinkhaResearchSourceStudyQuestionHandoff.Origin,
                                      current: PinkhaResearchSourceStudy.Input) throws -> Request {
        let replacement = try origin.replacementStudy(current: current)
        discard()
        study = replacement
        return request(index: origin.index)
    }
}


/// One original TopicDocuments child of a saved-source Study. The accepted
/// full group stays intact; the current capture is only an initial display facet.
public struct PinkhaResearchSourceStudyDocumentHandoff {
    public typealias Study = PinkhaResearchSourceStudy

    public struct Origin: Sendable {
        public let id = UUID()
        public let study: Study
        public let presentationID: UUID
        public let source: PinkhaCollectedSource
        public let index: Int

        public init(study: Study, presentation: PinkhaResearchSourceStudyState.Presentation) throws {
            let source = try study.source(at: presentation.index)
            guard source.id == presentation.source.id,
                  try study.reviewInput(at: presentation.index) == presentation.input,
                  presentation.savedCount == study.savedCount,
                  presentation.totalCount == study.totalCount,
                  presentation.linkOnlyCount == study.linkOnlyCount else {
                throw Study.Failure.changedPresentation
            }
            self.study = study
            presentationID = presentation.id
            self.source = source
            index = presentation.index
        }

        /// A refreshed original model may have a different generation. Only a
        /// fully equal ordered group permits an explicitly NEW Study at return.
        public func replacementStudy(current: Study.Input) throws -> Study {
            try study.input.validateSources(current.sources, spaceID: current.spaceID,
                objectID: current.objectID, group: current.group)
            let next = try Study(input: current).retainingNavigation(from: study)
            guard next.savedIndex(for: source.id) == index,
                  try next.source(at: index).id == source.id else {
                throw Study.Failure.changedPresentation
            }
            return next
        }
    }

    public enum Action: Hashable, Sendable { case enterDocuments, returnToSource }

    public struct Request: Hashable, Sendable {
        public let id = UUID()
        public let action: Action
        fileprivate let generation: UUID
    }

    public struct Child: Identifiable, Sendable {
        public let id = UUID()
        public let source: PinkhaCollectedSource
        public let input: Study.Input
    }

    public let origin: Origin
    public private(set) var child: Child?
    public private(set) var isPresented = false
    public private(set) var hasActuallyDismissed = false
    public private(set) var parentIsVisible: Bool
    public private(set) var hasAttemptedReturn = false
    public private(set) var isConsumed = false
    public private(set) var isRetired = false
    public private(set) var error: Error?
    private var generation = UUID()
    private var active: Request?
    private var entryHasStarted = false

    public init(study: Study, presentation: PinkhaResearchSourceStudyState.Presentation,
                parentIsVisible: Bool) throws {
        origin = try Origin(study: study, presentation: presentation)
        self.parentIsVisible = parentIsVisible
    }

    public var isLoading: Bool { active != nil }
    public var presentedChild: Child? {
        !isRetired && !isConsumed && isPresented ? child : nil
    }
    public var holdsChildLifetime: Bool {
        child != nil && !isRetired && !isConsumed
    }
    public var canRetryReturn: Bool {
        hasActuallyDismissed && parentIsVisible && active == nil
            && hasAttemptedReturn && !isRetired && !isConsumed
    }

    public func isCurrent(_ request: Request) -> Bool {
        active == request && request.generation == generation && !isRetired && !isConsumed
    }

    public func isCurrent(childID: UUID) -> Bool {
        child?.id == childID && isPresented && !hasActuallyDismissed
            && active == nil && !isRetired && !isConsumed
    }

    public mutating func beginEntry() -> Request? {
        guard !entryHasStarted, parentIsVisible, active == nil, child == nil,
              !isRetired, !isConsumed else { return nil }
        entryHasStarted = true
        let request = Request(action: .enterDocuments, generation: generation)
        active = request
        error = nil
        return request
    }

    @discardableResult
    public mutating func completeEntry(_ request: Request, current: Study.Input) throws -> Bool {
        guard isCurrent(request), request.action == .enterDocuments,
              parentIsVisible, child == nil else { return false }
        try origin.study.validate(current)
        child = Child(source: origin.source, input: current)
        isPresented = true
        active = nil
        error = nil
        return true
    }

    /// A nil binding only requests hiding. It never acknowledges real dismissal.
    public mutating func hide(_ childID: UUID) {
        guard child?.id == childID, !hasActuallyDismissed, !isRetired, !isConsumed else { return }
        isPresented = false
    }

    @discardableResult
    public mutating func didDismiss(_ childID: UUID) -> Bool {
        guard child?.id == childID, !hasActuallyDismissed, !isRetired, !isConsumed else { return false }
        isPresented = false
        hasActuallyDismissed = true
        return true
    }

    public mutating func parentDidAppear() {
        guard !isRetired, !isConsumed else { return }
        parentIsVisible = true
    }

    public mutating func parentDidDisappear() {
        parentIsVisible = false
        if let active {
            self.active = nil
            generation = UUID()
            error = CancellationError()
            if active.action == .enterDocuments { isRetired = true }
        }
    }

    public mutating func beginReturn(explicitRetry: Bool = false) -> Request? {
        guard hasActuallyDismissed, parentIsVisible, child != nil,
              active == nil, !isRetired, !isConsumed,
              !hasAttemptedReturn || explicitRetry else { return nil }
        hasAttemptedReturn = true
        let request = Request(action: .returnToSource, generation: generation)
        active = request
        error = nil
        return request
    }

    public mutating func completeReturn(_ request: Request, current: Study.Input) throws -> Origin? {
        guard isCurrent(request), request.action == .returnToSource,
              hasActuallyDismissed, parentIsVisible else { return nil }
        _ = try origin.replacementStudy(current: current)
        active = nil
        isConsumed = true
        isPresented = false
        error = nil
        return origin
    }

    /// Called only after the original View has validated the complete target.
    /// Consume before native handoff. This is not a native success/close receipt.
    @discardableResult
    public mutating func consumeNativeOpen(childID: UUID, current: Study.Input) throws -> Bool {
        guard isCurrent(childID: childID) else { return false }
        try origin.study.validate(current)
        isConsumed = true
        isPresented = false
        active = nil
        error = nil
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Request, error: Error) -> Bool {
        guard isCurrent(request) else { return false }
        active = nil
        self.error = error
        return true
    }

    public mutating func retire(error: Error? = nil) {
        generation = UUID()
        active = nil
        isPresented = false
        parentIsVisible = false
        isRetired = true
        self.error = error
    }
}

public extension PinkhaResearchSourceStudyState {
    /// Preserve the old immutable Study and all old request-generation rules.
    /// This new request is issued only after the original full authorized read.
    mutating func beginDocumentReturn(_ origin: PinkhaResearchSourceStudyDocumentHandoff.Origin,
                                      current: PinkhaResearchSourceStudy.Input) throws -> Request {
        let next = try origin.replacementStudy(current: current)
        discard()
        study = next
        return request(index: origin.index)
    }
}


/// An explicit preparation intent from one actual saved-source card. This value
/// is not read, write or dismissal authority; the original App must validate its
/// parent and consume the matching outer sheet dismissal before preparing.
public struct PinkhaResearchSourceStudyQuotePreparation: Sendable {
    public enum Selection: Equatable, Sendable { case currentCapture, focusedCaptures }

    public let id = UUID()
    public let input: PinkhaResearchSourceStudy.Input
    public let cardID: UUID
    public let sourceID: UUID
    public let savedIndex: Int
    public let selection: Selection
    public let focusedQuery: String?
    public let requestedIDs: [UUID]

    public init?(state: PinkhaResearchSourceStudyState, from cardID: UUID,
                 selection: Selection) {
        guard let card = state.presentation, let study = state.study,
              state.isCurrent(presentationID: cardID, sourceID: card.source.id),
              study.savedIndex(for: card.source.id) == card.index else { return nil }
        let ids: [UUID]
        switch selection {
        case .currentCapture:
            ids = [card.source.id]
        case .focusedCaptures:
            guard study.focusedQuery != nil else { return nil }
            ids = study.navigationSourceIDs
        }
        guard !ids.isEmpty, Set(ids).count == ids.count,
              ids.allSatisfy({ study.savedIndex(for: $0) != nil }) else { return nil }
        input = study.input
        self.cardID = cardID
        sourceID = card.source.id
        savedIndex = card.index
        self.selection = selection
        focusedQuery = study.focusedQuery
        requestedIDs = ids
    }

    /// Revalidate the rendered card, explicit working set and complete input.
    /// A canonical reference or a visible row position is never capture identity.
    public func isCurrent(in state: PinkhaResearchSourceStudyState) -> Bool {
        guard let study = state.study,
              state.isCurrent(presentationID: cardID, sourceID: sourceID),
              study.input == input, study.savedIndex(for: sourceID) == savedIndex,
              study.focusedQuery.map({ Data($0.utf8) }) == focusedQuery.map({ Data($0.utf8) }) else {
            return false
        }
        switch selection {
        case .currentCapture:
            return requestedIDs == [sourceID]
        case .focusedCaptures:
            return study.focusedQuery != nil && requestedIDs == study.navigationSourceIDs
        }
    }

    /// Includes hidden, unselected and link-only members and the real generation.
    public func validate(_ current: PinkhaResearchSourceStudy.Input) throws {
        guard current == input else { throw PinkhaResearchSourceStudy.Failure.changedInput }
    }
}
