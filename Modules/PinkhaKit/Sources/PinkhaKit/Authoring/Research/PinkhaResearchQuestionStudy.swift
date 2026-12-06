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

    public enum ActionKind: Equatable, Sendable { case previous, next, open, edit }
    public enum Phase: Equatable, Sendable { case reviewing, checking, dismissingReview, checkingEditor, editing, refreshing, retired }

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

        /// Full original payload checks happen at explicit action time, including
        /// after the real review dismissal before the original editor is opened.
        public func validate(questions: [PinkhaOpenQuestion], spaceID: String, objectID: String) throws {
            guard scope == Scope(spaceID: spaceID, objectID: objectID) else {
                throw PinkhaResearchError.invalidScope
            }
            try source.validate(questions: questions, scope: scope)
            if target != source { try target.validate(questions: questions, scope: scope) }
        }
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
        if let questionID {
            guard let start = captured.firstIndex(where: { $0.id == questionID }) else {
                throw PinkhaResearchError.missingItem
            }
            index = start
        } else {
            index = 0
        }
        self.snapshotID = snapshotID
    }

    public var current: Entry { entries[index] }
    public var hasPrevious: Bool { index > 0 }
    public var hasNext: Bool { index + 1 < entries.count }
    public var missingCount: Int { entries.lazy.filter(\.isMissing).count }
    public var visibleReviewID: UUID? { reviewIsVisible && phase != .retired ? reviewID : nil }

    public func validateScope(spaceID: String, objectID: String) throws {
        guard scope == Scope(spaceID: spaceID, objectID: objectID) else {
            throw PinkhaResearchError.invalidScope
        }
    }

    public mutating func begin(_ kind: ActionKind) -> Action? {
        guard phase == .reviewing, !needsRefresh else { return nil }
        let targetIndex: Int
        switch kind {
        case .previous:
            guard hasPrevious else { return nil }
            targetIndex = index - 1
        case .next:
            guard hasNext else { return nil }
            targetIndex = index + 1
        case .open, .edit:
            guard !current.isMissing else { return nil }
            targetIndex = index
        }
        let request = Action(id: UUID(), sessionID: id, snapshotID: snapshotID,
                             scope: scope, kind: kind, source: current, target: entries[targetIndex],
                             epoch: epoch, targetIndex: targetIndex)
        action = request
        phase = .checking
        return request
    }

    /// The caller must finish the original authorized read before acceptance.
    /// This method fences late, duplicate and superseded read completions.
    @discardableResult
    public mutating func accept(_ request: Action) -> Bool {
        guard phase == .checking, matches(request) else { return false }
        index = request.targetIndex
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
        guard phase == .checking || phase == .checkingEditor, matches(request) else { return false }
        action = nil
        needsRefresh = true
        phase = .reviewing
        if !reviewIsVisible { showReview() }
        return true
    }

    /// SwiftUI's binding may become nil before the actual dismissal completes.
    /// It cannot admit an editor or acknowledge a write.
    public mutating func hideReview(_ presentationID: UUID) {
        guard presentationID == reviewID else { return }
        if phase == .reviewing || phase == .checking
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
        guard phase == .reviewing || phase == .checking || phase == .dismissingReview else { return nil }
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
        epoch = UUID()
    }

    private mutating func startRefresh() -> Refresh {
        let request = Refresh(id: UUID(), sessionID: id, epoch: epoch,
                              originatingReviewID: reviewIsVisible ? reviewID : nil)
        refresh = request
        needsRefresh = true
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

    private func matches(_ request: Refresh) -> Bool {
        request.sessionID == id && request.epoch == epoch && refresh?.id == request.id
    }
}
