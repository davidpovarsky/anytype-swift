import Foundation

/// A transient, ordered working set captured from the current document's filtered
/// questions. It owns no storage and never treats a sheet dismissal as a save.
public struct PinkhaResearchQuestionStudy: Sendable {
    public struct Scope: Hashable, Sendable {
        public let spaceID: String
        public let objectID: String

        public init(spaceID: String, objectID: String) {
            self.spaceID = spaceID
            self.objectID = objectID
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(Data(spaceID.utf8))
            hasher.combine(Data(objectID.utf8))
        }
    }

    public struct Entry: Hashable, Sendable, Identifiable {
        public let input: PinkhaResearchQuestionSources.Input
        public let isMissing: Bool
        public var id: UUID { input.question.id }
        public var question: PinkhaOpenQuestion { input.question }

        fileprivate func validate(questions: [PinkhaOpenQuestion], scope: Scope) throws {
            if isMissing {
                guard !questions.contains(where: { $0.id == id }) else {
                    throw PinkhaResearchError.writeConflict
                }
            } else {
                try input.validate(questions: questions, spaceID: scope.spaceID, objectID: scope.objectID)
            }
        }
    }

    public enum ActionKind: Equatable, Sendable { case previous, next, open, edit, select(UUID), changeState }
    public enum Phase: Equatable, Sendable { case reviewing, selecting, checking, savingState, dismissingReview, checkingEditor, editing, refreshing, retired }

    public struct Action: Identifiable, Sendable {
        public let id: UUID
        public let sessionID: UUID
        public let snapshotID: UUID
        public let scope: Scope
        public let kind: ActionKind
        public let source: Entry
        public let target: Entry
        fileprivate let epoch: UUID
        fileprivate let targetIndex: Int
        fileprivate let capturedEntries: [Entry]?
        // A pending focus is adopted only after this original full-input read.
        fileprivate var focusedSelection: FocusedWorkingSet? = nil

        /// Full original payload checks happen at explicit action time, including
        /// after the real review dismissal before the original editor is opened.
        public func validate(questions: [PinkhaOpenQuestion], spaceID: String, objectID: String) throws {
            guard scope == Scope(spaceID: spaceID, objectID: objectID) else {
                throw PinkhaResearchError.invalidScope
            }
            if let capturedEntries {
                // The index keeps the whole captured authority, including rows
                // outside the visible viewport. Group once for a linear read.
                let byID = Dictionary(grouping: questions, by: \.id)
                for entry in capturedEntries {
                    try entry.validate(questions: byID[entry.id] ?? [], scope: scope)
                }
                return
            }
            try source.validate(questions: questions, scope: scope)
            if target != source { try target.validate(questions: questions, scope: scope) }
        }
    }

    /// A transient ticket for the same visible review. The original sheet and
    /// its dismissal/editor callbacks keep their presentation identity.
    public struct NavigationIndex: Identifiable, Sendable {
        public let id: UUID
        public let sessionID: UUID
        public let snapshotID: UUID
        public let scope: Scope
        public let originQuestionID: UUID
        fileprivate let epoch: UUID
    }

    public struct Editor: Identifiable, Sendable {
        public let id: UUID
        public let sessionID: UUID
        public let input: PinkhaResearchQuestionSources.Input
    }

    public struct Refresh: Identifiable, Sendable {
        public let id: UUID
        public let sessionID: UUID
        fileprivate let epoch: UUID
        /// Nil only for the intentional hidden refresh after editor dismissal.
        fileprivate let originatingReviewID: UUID?
    }

    public let id = UUID()
    public let scope: Scope
    public private(set) var entries: [Entry]
    public private(set) var snapshotID: UUID
    public private(set) var index: Int
    public private(set) var phase: Phase = .reviewing
    public private(set) var needsRefresh = false
    public private(set) var reviewID = UUID()
    public private(set) var reviewIsVisible = true
    public private(set) var editor: Editor?
    public private(set) var navigationIndex: NavigationIndex?
    public private(set) var reviewContentID = UUID()
    public private(set) var focusedWorkingSet: FocusedWorkingSet?
    public private(set) var focusRevision = UUID()
    public private(set) var cardRevision = UUID()
    // Captured membership/order never changes, even when refresh marks missing
    // rows. UUID lookup is independent of text, kind and current array content.
    private let indexByQuestionID: [UUID: Int]
    private var epoch = UUID()
    private var action: Action?
    private var refresh: Refresh?

    public init(questions: [PinkhaOpenQuestion], spaceID: String, objectID: String,
                snapshotID: UUID, startingAt questionID: UUID? = nil) throws {
        scope = .init(spaceID: spaceID, objectID: objectID)
        guard !questions.isEmpty, !spaceID.isEmpty, !objectID.isEmpty else {
            throw PinkhaResearchError.missingItem
        }
        guard Set(questions.map(\.id)).count == questions.count else {
            throw PinkhaResearchError.writeConflict
        }
        let captured = try questions.map { question in
            let input = try PinkhaResearchQuestionSources.Input(question: question, questionSnapshotID: snapshotID)
            try input.validate(questions: [question], spaceID: spaceID, objectID: objectID)
            return Entry(input: input, isMissing: false)
        }
        entries = captured
        indexByQuestionID = Dictionary(uniqueKeysWithValues:
            captured.enumerated().map { ($0.element.id, $0.offset) })
        if let questionID {
            guard let start = indexByQuestionID[questionID] else {
                throw PinkhaResearchError.missingItem
            }
            index = start
        } else {
            index = 0
        }
        self.snapshotID = snapshotID
    }

    public var current: Entry { entries[index] }
    public var hasPrevious: Bool {
        if let focus = focusedWorkingSet { return focus.previousIndex(before: index) != nil }
        return index > 0
    }
    public var hasNext: Bool {
        if let focus = focusedWorkingSet { return focus.nextIndex(after: index) != nil }
        return index + 1 < entries.count
    }
    public var missingCount: Int { entries.lazy.filter(\.isMissing).count }
    public var visibleReviewID: UUID? { reviewIsVisible && phase != .retired ? reviewID : nil }

    public func validateScope(spaceID: String, objectID: String) throws {
        guard scope == Scope(spaceID: spaceID, objectID: objectID) else {
            throw PinkhaResearchError.invalidScope
        }
    }

    public func position(of questionID: UUID) -> Int? { indexByQuestionID[questionID] }

    public mutating func beginNavigationIndex() -> NavigationIndex? {
        guard phase == .reviewing, !needsRefresh, reviewIsVisible else { return nil }
        let ticket = NavigationIndex(id: UUID(), sessionID: id, snapshotID: snapshotID,
                                     scope: scope, originQuestionID: current.id, epoch: epoch)
        // Retire callbacks from the old card immediately, including returning to
        // this same question. The outer sheet's reviewID stays unchanged.
        reviewContentID = UUID()
        navigationIndex = ticket
        phase = .selecting
        return ticket
    }

    /// Selection and returning to the origin both require the original
    /// authorized read. Moving to checking consumes this ticket before awaiting.
    /// The index stays visible, disabled, until that read accepts or fails.
    public mutating func beginSelection(_ questionID: UUID, from ticket: NavigationIndex) -> Action? {
        guard phase == .selecting, matches(ticket),
              let targetIndex = indexByQuestionID[questionID] else { return nil }
        let request = Action(id: UUID(), sessionID: id, snapshotID: snapshotID,
                             scope: scope, kind: .select(questionID), source: current,
                             target: entries[targetIndex], epoch: epoch,
                             targetIndex: targetIndex, capturedEntries: entries)
        action = request
        phase = .checking
        return request
    }

    /// A synchronous failed authority check returns to the retained original
    /// card with an explicit refresh requirement; it never accepts a target.
    @discardableResult
    public mutating func invalidateNavigationIndex(_ ticket: NavigationIndex) -> Bool {
        guard phase == .selecting, matches(ticket) else { return false }
        navigationIndex = nil
        needsRefresh = true
        phase = .reviewing
        return true
    }

    /// A state change belongs to this visible card and the complete captured set.
    /// It is neither navigation nor an acknowledgement of a native write.
    public mutating func beginStateChange(from contentID: UUID) -> Action? {
        guard phase == .reviewing, !needsRefresh, reviewIsVisible,
              navigationIndex == nil, reviewContentID == contentID,
              !current.isMissing else { return nil }
        let request = Action(id: UUID(), sessionID: id, snapshotID: snapshotID,
                             scope: scope, kind: .changeState, source: current,
                             target: current, epoch: epoch, targetIndex: index,
                             capturedEntries: entries)
        action = request
        cardRevision = UUID()
        phase = .checking
        return request
    }

    /// Called after the unchanged authorized read. Consume write admission before
    /// awaiting the original throwing save; preserve the accepted display values.
    public mutating func beginStateWrite(_ request: Action, at date: Date) -> PinkhaOpenQuestion? {
        guard phase == .checking, request.kind == .changeState,
              matches(request) else { return nil }
        var updated = request.source.question
        updated.state = updated.state == .resolved ? .open : .resolved
        updated.updatedAt = date
        phase = .savingState
        return updated
    }

    /// Only the original save acknowledgement admits the existing fresh read.
    /// The read, not this callback, supplies the state shown in the retained card.
    public mutating func completeStateWrite(_ request: Action) -> Refresh? {
        guard phase == .savingState, request.kind == .changeState,
              matches(request) else { return nil }
        action = nil
        reviewContentID = UUID()
        return startRefresh()
    }

    public mutating func begin(_ kind: ActionKind) -> Action? {
        guard phase == .reviewing, !needsRefresh else { return nil }
        let targetIndex: Int
        switch kind {
        case .previous:
            guard hasPrevious else { return nil }
            targetIndex = focusedWorkingSet?.previousIndex(before: index) ?? index - 1
        case .next:
            guard hasNext else { return nil }
            targetIndex = focusedWorkingSet?.nextIndex(after: index) ?? index + 1
        case .open, .edit:
            guard !current.isMissing else { return nil }
            targetIndex = index
        case .select, .changeState:
            // Selection and state changes require their own captured tickets.
            return nil
        }
        let request = Action(id: UUID(), sessionID: id, snapshotID: snapshotID,
                             scope: scope, kind: kind, source: current, target: entries[targetIndex],
                             epoch: epoch, targetIndex: targetIndex,
                             capturedEntries: focusedWorkingSet == nil ? nil : entries)
        action = request
        cardRevision = UUID()
        phase = .checking
        return request
    }

    /// The caller must finish the original authorized read before acceptance.
    /// This method fences late, duplicate and superseded read completions.
    @discardableResult
    public mutating func accept(_ request: Action) -> Bool {
        guard phase == .checking, request.kind != .changeState, matches(request) else { return false }
        index = request.targetIndex
        navigationIndex = nil
        if let focusedSelection = request.focusedSelection {
            focusedWorkingSet = focusedSelection
            focusRevision = UUID()
        }
        // Retire earlier rendered actions without changing the original
        // content-ID contract used by removal and state-write continuations.
        cardRevision = UUID()
        if request.kind == .edit {
            phase = .dismissingReview
            reviewIsVisible = false
        } else {
            action = nil
            phase = .reviewing
        }
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Action) -> Bool {
        guard phase == .checking || phase == .checkingEditor || phase == .savingState,
              matches(request) else { return false }
        action = nil
        navigationIndex = nil
        needsRefresh = true
        cardRevision = UUID()
        phase = .reviewing
        if !reviewIsVisible { showReview() }
        return true
    }

    /// SwiftUI's binding may become nil before the actual dismissal completes.
    /// It cannot admit an editor or acknowledge a write.
    public mutating func hideReview(_ presentationID: UUID) {
        guard presentationID == reviewID else { return }
        if phase == .reviewing || phase == .selecting || phase == .checking || phase == .savingState
            || (phase == .refreshing && refresh?.originatingReviewID == presentationID) {
            // Closing a visible refresh also retires it; its late completion
            // cannot recreate this presentation. A hidden post-editor refresh
            // has no originating visible review and survives its old callbacks.
            retire()
        } else {
            reviewIsVisible = false
        }
    }

    public mutating func reviewDidDismiss(_ presentationID: UUID) -> Action? {
        guard presentationID == reviewID else { return nil }
        if phase == .refreshing, refresh?.originatingReviewID == presentationID {
            retire()
            return nil
        }
        guard phase == .reviewing || phase == .selecting || phase == .checking || phase == .savingState
            || phase == .dismissingReview else { return nil }
        reviewIsVisible = false
        guard phase == .dismissingReview, let action else {
            retire()
            return nil
        }
        phase = .checkingEditor
        return action
    }

    /// Called only after a second native scope/full-payload check, after the real
    /// dismissal. The unchanged editor receives the original expected question.
    public mutating func admitEditor(_ request: Action) -> Editor? {
        guard phase == .checkingEditor, request.kind == .edit,
              matches(request), !request.target.isMissing else { return nil }
        let ticket = Editor(id: UUID(), sessionID: id, input: request.target.input)
        editor = ticket
        action = nil
        phase = .editing
        return ticket
    }

    public mutating func editorPresentationFailed(_ editorID: UUID) {
        guard phase == .editing, editor?.id == editorID else { return }
        editor = nil
        needsRefresh = true
        phase = .reviewing
        showReview()
    }

    /// Both Cancel and Save use this path. Only a fresh original metadata read
    /// tells the review what is currently stored; dismissal makes no save claim.
    public mutating func editorDidDismiss(_ editorID: UUID) -> Refresh? {
        guard phase == .editing, editor?.id == editorID else { return nil }
        editor = nil
        return startRefresh()
    }

    public mutating func beginRefresh() -> Refresh? {
        guard phase == .reviewing else { return nil }
        return startRefresh()
    }

    /// Called only after the original confirmed removal acknowledges success.
    /// Keep the captured set and last accepted text until its authorized reread;
    /// acknowledgement alone does not prove that the next read will be absent.
    public mutating func beginRefreshAfterRemoval(of expected: Entry, from contentID: UUID) -> Refresh? {
        guard phase == .reviewing, reviewIsVisible, navigationIndex == nil,
              reviewContentID == contentID, current == expected, !expected.isMissing else { return nil }
        // Retire callbacks from this card before starting the existing refresh.
        // The outer review presentation and captured UUID/order stay unchanged.
        reviewContentID = UUID()
        return startRefresh()
    }

    @discardableResult
    public mutating func complete(_ request: Refresh, questions: [PinkhaOpenQuestion],
                                  snapshotID: UUID, spaceID: String, objectID: String) throws -> Bool {
        guard phase == .refreshing, matches(request) else { return false }
        try validateScope(spaceID: spaceID, objectID: objectID)
        guard snapshotID != self.snapshotID else { throw PinkhaResearchError.missingItem }
        let byID = Dictionary(grouping: questions, by: \.id)
        let refreshed = try entries.map { entry -> Entry in
            let matching = byID[entry.id] ?? []
            guard matching.count <= 1 else { throw PinkhaResearchError.writeConflict }
            guard let question = matching.first else {
                // Keep the last accepted text visible, explicitly unavailable.
                return Entry(input: entry.input, isMissing: true)
            }
            let input = try PinkhaResearchQuestionSources.Input(question: question, questionSnapshotID: snapshotID)
            try input.validate(questions: [question], spaceID: spaceID, objectID: objectID)
            return Entry(input: input, isMissing: false)
        }
        entries = refreshed
        self.snapshotID = snapshotID
        if let focus = focusedWorkingSet {
            focusedWorkingSet = FocusedWorkingSet(
                filter: focus.filter,
                matchingEntries: focus.filter.matchingEntries(in: refreshed, scope: scope),
                capturedEntries: refreshed)
            focusRevision = UUID()
        }
        // Keep the original content-ID/removal continuation contract. The
        // accepted snapshot and local card revision retire old rendered actions.
        // Becoming hidden never auto-advances the original full position.
        cardRevision = UUID()
        needsRefresh = false
        epoch = UUID()
        refresh = nil
        phase = .reviewing
        if !reviewIsVisible { showReview() }
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Refresh) -> Bool {
        guard phase == .refreshing, matches(request) else { return false }
        refresh = nil
        cardRevision = UUID()
        phase = .reviewing
        if !reviewIsVisible { showReview() }
        return true
    }

    public mutating func retire() {
        phase = .retired
        needsRefresh = true
        reviewIsVisible = false
        action = nil
        editor = nil
        refresh = nil
        navigationIndex = nil
        reviewContentID = UUID()
        focusedWorkingSet = nil
        focusRevision = UUID()
        cardRevision = UUID()
        epoch = UUID()
    }

    private mutating func startRefresh() -> Refresh {
        let request = Refresh(id: UUID(), sessionID: id, epoch: epoch,
                              originatingReviewID: reviewIsVisible ? reviewID : nil)
        refresh = request
        needsRefresh = true
        cardRevision = UUID()
        phase = .refreshing
        return request
    }

    private mutating func showReview() {
        reviewID = UUID()
        reviewIsVisible = true
    }

    private func matches(_ request: Action) -> Bool {
        request.sessionID == id && request.epoch == epoch && request.snapshotID == snapshotID
            && action?.id == request.id && request.scope == scope
            && entries.indices.contains(request.targetIndex)
            && entries[request.targetIndex] == request.target
    }

    private func matches(_ ticket: NavigationIndex) -> Bool {
        ticket.sessionID == id && ticket.epoch == epoch && ticket.snapshotID == snapshotID
            && ticket.scope == scope && navigationIndex?.id == ticket.id
            && ticket.originQuestionID == current.id
    }

    private func matches(_ request: Refresh) -> Bool {
        request.sessionID == id && request.epoch == epoch && refresh?.id == request.id
    }
}


// MARK: - Focused navigation inside the captured question working set

extension PinkhaResearchQuestionStudy {
    /// Display choices only. They never replace the captured entries or native
    /// authority carried by the original NavigationIndex and Action.
    public enum NavigationAvailability: String, CaseIterable, Hashable, Sendable {
        case all, available, missing
    }

    public struct NavigationFilter: Sendable, Equatable {
        public var query: String
        public var questionKind: PinkhaQuestionKind?
        public var includesResolved: Bool
        public var availability: NavigationAvailability

        public init(query: String = "", questionKind: PinkhaQuestionKind? = nil,
                    includesResolved: Bool = true,
                    availability: NavigationAvailability = .all) {
            self.query = query
            self.questionKind = questionKind
            self.includesResolved = includesResolved
            self.availability = availability
        }

        public var isActive: Bool {
            query.contains { !$0.isWhitespace } || questionKind != nil
                || !includesResolved || availability != .all
        }

        /// Search matching may ignore case/diacritics; action identity may not.
        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.query.utf8.elementsEqual(rhs.query.utf8)
                && lhs.questionKind == rhs.questionKind
                && lhs.includesResolved == rhs.includesResolved
                && lhs.availability == rhs.availability
        }
    }

    public enum FilteredNavigationTarget: Sendable {
        case question(UUID), origin
    }

    public struct FilteredNavigationIndex: Sendable, Identifiable {
        public let id = UUID()
        public let index: NavigationIndex
        public let filter: NavigationFilter
        public let entries: [Entry]
        public let capturedCount: Int
        public let capturedMissingCount: Int
        private let originalEntries: [Entry]
        private let visibleIDs: Set<UUID>
        private let reviewID: UUID

        public init(study: PinkhaResearchQuestionStudy, index: NavigationIndex,
                    filter: NavigationFilter) throws {
            guard study.reviewIsVisible, study.matches(index),
                  study.phase == .selecting || study.phase == .checking else {
                throw PinkhaResearchError.missingItem
            }
            self.index = index
            self.filter = filter
            originalEntries = study.entries
            capturedCount = study.entries.count
            capturedMissingCount = study.entries.lazy.filter(\.isMissing).count
            reviewID = study.reviewID

            entries = filter.matchingEntries(in: study.entries, scope: study.scope)
            visibleIDs = Set(entries.map(\.id))
        }

        /// Cheap presentation identity. The action boundary below also checks
        /// every captured payload, including entries outside the visible filter.
        public func matchesPresentation(in study: PinkhaResearchQuestionStudy) -> Bool {
            study.reviewIsVisible && study.reviewID == reviewID
                && study.matches(index)
                && (study.phase == .selecting || study.phase == .checking)
        }

        public func validate(in study: PinkhaResearchQuestionStudy,
                             currentFilter: NavigationFilter) throws {
            try Task.checkCancellation()
            guard study.phase == .selecting, matchesPresentation(in: study),
                  filter == currentFilter, study.entries == originalEntries else {
                throw PinkhaResearchError.missingItem
            }
        }

        /// The return action intentionally accepts an origin hidden by the
        /// filter. Both results still go through the unchanged beginSelection.
        public func target(_ target: FilteredNavigationTarget,
                           in study: PinkhaResearchQuestionStudy,
                           currentFilter: NavigationFilter) throws -> UUID {
            try validate(in: study, currentFilter: currentFilter)
            switch target {
            case .question(let id):
                guard visibleIDs.contains(id) else { throw PinkhaResearchError.missingItem }
                return id
            case .origin:
                return index.originQuestionID
            }
        }
    }
}


// MARK: - Sustained focused study with complete captured authority

extension PinkhaResearchQuestionStudy.NavigationFilter {
    /// Shared by the original index and the accepted focused view. The original
    /// board performs query/kind/state matching once per accepted input/filter.
    fileprivate func matchingEntries(
        in entries: [PinkhaResearchQuestionStudy.Entry],
        scope: PinkhaResearchQuestionStudy.Scope
    ) -> [PinkhaResearchQuestionStudy.Entry] {
        let matches = PinkhaResearchBoardProjection(
            spaceID: scope.spaceID, sources: [],
            questions: entries.map(\.question), related: nil,
            query: query, includesResolved: includesResolved,
            questionKind: questionKind)
        let matchingIDs = Set(matches.questions.map(\.id))
        return entries.filter { entry in
            guard matchingIDs.contains(entry.id) else { return false }
            switch availability {
            case .all: return true
            case .available: return !entry.isMissing
            case .missing: return entry.isMissing
            }
        }
    }
}

extension PinkhaResearchQuestionStudy {
    /// A local navigation subset, never a replacement authority input. Its
    /// indices always refer to the complete captured entries in original order.
    public struct FocusedWorkingSet: Sendable, Identifiable {
        public let id = UUID()
        public let filter: NavigationFilter
        public let questionIDs: [UUID]
        public let capturedCount: Int
        private let indices: [Int]
        private let membership: Set<UUID>

        fileprivate init(filter: NavigationFilter, matchingEntries: [Entry],
                         capturedEntries: [Entry]) {
            let matchingIDs = Set(matchingEntries.map(\.id))
            let positions = capturedEntries.indices.filter { matchingIDs.contains(capturedEntries[$0].id) }
            self.filter = filter
            membership = matchingIDs
            indices = positions
            questionIDs = positions.map { capturedEntries[$0].id }
            capturedCount = capturedEntries.count
        }

        public func contains(_ questionID: UUID) -> Bool { membership.contains(questionID) }
        public func position(of questionID: UUID) -> Int? { questionIDs.firstIndex(of: questionID) }

        fileprivate func previousIndex(before index: Int) -> Int? { indices.last { $0 < index } }
        fileprivate func nextIndex(after index: Int) -> Int? { indices.first { $0 > index } }
    }

    /// Captured when the actual review actions are rendered, before admission.
    /// This is local presentation identity; native authorization stays original.
    public struct RenderedCard: Equatable, Sendable {
        public let sessionID: UUID
        public let questionID: UUID
        public let snapshotID: UUID
        public let reviewID: UUID
        public let contentID: UUID
        public let focusRevision: UUID
        public let cardRevision: UUID
    }

    public var renderedCard: RenderedCard {
        .init(sessionID: id, questionID: current.id, snapshotID: snapshotID,
              reviewID: reviewID, contentID: reviewContentID,
              focusRevision: focusRevision, cardRevision: cardRevision)
    }

    public func acceptsRenderedCard(_ card: RenderedCard) -> Bool {
        phase == .reviewing && reviewIsVisible && navigationIndex == nil
            && card == renderedCard
    }

    /// Explicitly studies the displayed matches. A current matching question is
    /// retained; otherwise the first actual displayed UUID is the initial target.
    /// The existing Action checks every captured payload before focus acceptance.
    public mutating func beginFocusedStudy(
        from projection: FilteredNavigationIndex, currentFilter: NavigationFilter
    ) throws -> Action? {
        try projection.validate(in: self, currentFilter: currentFilter)
        guard let first = projection.entries.first else { return nil }
        let target = projection.entries.contains { $0.id == current.id } ? current.id : first.id
        guard var request = beginSelection(target, from: projection.index) else { return nil }
        request.focusedSelection = FocusedWorkingSet(
            filter: currentFilter, matchingEntries: projection.entries, capturedEntries: entries)
        action = request
        return request
    }

    /// Clearing a focus is a local display change. It keeps the current accepted
    /// question, full UUID order and any refresh requirement; it is not a read ACK.
    @discardableResult
    public mutating func clearFocusedWorkingSet(from card: RenderedCard) -> Bool {
        guard acceptsRenderedCard(card), focusedWorkingSet != nil else { return false }
        focusedWorkingSet = nil
        focusRevision = UUID()
        reviewContentID = UUID()
        return true
    }
}
