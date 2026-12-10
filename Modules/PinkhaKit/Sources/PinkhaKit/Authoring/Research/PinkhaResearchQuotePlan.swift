import Foundation
import Observation

/// A local preparation order over the complete original captured group.
/// Each explicit insertion uses the original one-request ACK consumer. The
/// order here neither moves native blocks nor chooses a new insertion cursor.
@Observable
@MainActor
public final class PinkhaResearchQuotePlan {
    public typealias Input = PinkhaResearchTopicDocuments.Input
    public typealias Request = PinkhaSourceComparisonInsertion.Request

    public enum Phase: Equatable, Sendable {
        case selecting, reviewing, validating, inserting, refreshing, stopped, retired
    }

    public enum Outcome: Equatable, Sendable {
        case pending, confirmed, unconfirmed, skipped
    }

    public enum Failure: Error, Equatable {
        case staleAction, unavailableCapture, changedInput, unavailableAcknowledgement
    }

    public struct Action: Equatable, Sendable {
        public let planID: UUID
        public let revisionID: UUID
        public let sourceID: UUID?
        fileprivate init(planID: UUID, revisionID: UUID, sourceID: UUID?) {
            self.planID = planID
            self.revisionID = revisionID
            self.sourceID = sourceID
        }
    }

    public struct Attempt: Sendable {
        public let id: UUID
        public let input: Input
        public let request: Request
        fileprivate init(input: Input, request: Request) {
            id = UUID()
            self.input = input
            self.request = request
        }
    }

    public let id = UUID()
    public private(set) var input: Input
    public private(set) var phase: Phase = .selecting
    public private(set) var selectedIDs: [UUID] = []
    public private(set) var currentID: UUID?
    public private(set) var outcomes: [UUID: Outcome] = [:]
    public private(set) var error: Error?
    public private(set) var activeAttemptID: UUID?
    private var revisionID = UUID()
    private var performingID: UUID?
    private let requests: [UUID: Request]

    public init(input: Input) {
        self.input = input
        // Qualification is performed once for this complete accepted input,
        // not once per row render. Original Request owns the transfer witness.
        requests = Dictionary(uniqueKeysWithValues: input.sources.compactMap { source in
            (try? Request(source: source)).map { (source.id, $0) }
        })
    }

    public var isBusy: Bool { activeAttemptID != nil }
    public var eligibleCount: Int { requests.count }
    public var confirmedCount: Int { outcomes.values.filter { $0 == .confirmed }.count }
    public var currentSource: PinkhaCollectedSource? { currentID.flatMap { input.source(for: $0) } }
    public func canSelect(_ sourceID: UUID) -> Bool { requests[sourceID] != nil }

    public func action(for sourceID: UUID? = nil) -> Action {
        .init(planID: id, revisionID: revisionID, sourceID: sourceID)
    }

    public func accepts(_ action: Action) -> Bool {
        action.planID == id && action.revisionID == revisionID
            && phase != .retired && phase != .stopped && !isBusy
    }

    public func invalidateActions() {
        revisionID = UUID()
    }

    @discardableResult
    public func toggle(_ action: Action) -> Bool {
        guard accepts(action), phase == .selecting, let sourceID = action.sourceID,
              requests[sourceID] != nil else { return false }
        if let index = selectedIDs.firstIndex(of: sourceID) {
            selectedIDs.remove(at: index)
        } else {
            selectedIDs.append(sourceID)
        }
        invalidateActions()
        return true
    }

    @discardableResult
    public func move(_ action: Action, by distance: Int) -> Bool {
        guard accepts(action), phase == .selecting, let sourceID = action.sourceID,
              let index = selectedIDs.firstIndex(of: sourceID), distance == -1 || distance == 1 else {
            return false
        }
        let destination = index + distance
        guard selectedIDs.indices.contains(destination) else { return false }
        selectedIDs.swapAt(index, destination)
        invalidateActions()
        return true
    }

    @discardableResult
    public func beginReview(_ action: Action) -> Bool {
        guard accepts(action), phase == .selecting, !selectedIDs.isEmpty else { return false }
        outcomes = Dictionary(uniqueKeysWithValues: selectedIDs.map { ($0, Outcome.pending) })
        currentID = selectedIDs.first
        phase = .reviewing
        invalidateActions()
        return true
    }

    @discardableResult
    public func select(_ action: Action) -> Bool {
        guard accepts(action), phase == .reviewing, let sourceID = action.sourceID,
              selectedIDs.contains(sourceID) else { return false }
        currentID = sourceID
        invalidateActions()
        return true
    }

    @discardableResult
    public func step(_ action: Action, by distance: Int) -> Bool {
        guard accepts(action), phase == .reviewing, let currentID,
              let index = selectedIDs.firstIndex(of: currentID), distance == -1 || distance == 1 else {
            return false
        }
        let destination = index + distance
        guard selectedIDs.indices.contains(destination) else { return false }
        self.currentID = selectedIDs[destination]
        invalidateActions()
        return true
    }

    @discardableResult
    public func skip(_ action: Action) -> Bool {
        guard accepts(action), phase == .reviewing, let currentID,
              action.sourceID == currentID, outcomes[currentID] == .pending else { return false }
        outcomes[currentID] = .skipped
        invalidateActions()
        return true
    }

    /// Reservation precedes Task creation. Even retirement cannot release this
    /// slot while an admitted original read/write still has not returned.
    public func reserve(_ action: Action) -> Attempt? {
        guard accepts(action), phase == .reviewing, let currentID,
              action.sourceID == currentID, outcomes[currentID] == .pending,
              let request = requests[currentID] else { return nil }
        let attempt = Attempt(input: input, request: request)
        activeAttemptID = attempt.id
        phase = .validating
        error = nil
        invalidateActions()
        return attempt
    }

    /// The caller supplies the real original full-group read and insertion
    /// closure. This is not a replacement native owner or a persistence journal.
    public func perform(_ attempt: Attempt,
                        validate: @escaping @MainActor @Sendable () async throws -> Void,
                        operation: @escaping @MainActor @Sendable (Request) async throws -> Void,
                        refresh: @escaping @MainActor @Sendable () async throws -> Input) async {
        guard activeAttemptID == attempt.id, performingID == nil else { return }
        performingID = attempt.id
        defer {
            if activeAttemptID == attempt.id {
                activeAttemptID = nil
                performingID = nil
                invalidateActions()
            }
        }
        do {
            try Task.checkCancellation()
            guard phase == .validating else { throw Failure.staleAction }
            try await validate()
            try Task.checkCancellation()
            guard phase == .validating, input == attempt.input else { throw Failure.changedInput }
            let insertion = PinkhaSourceComparisonInsertion()
            guard insertion.begin(attempt.request) else { throw Failure.staleAction }
            phase = .inserting
            let acknowledged = await insertion.perform(attempt.request, operation: operation)
            if acknowledged {
                // Preserve a real ACK even when Close/cancellation occurs during
                // the original operation. It must never become a retry button.
                outcomes[attempt.request.sourceID] = .confirmed
            } else {
                outcomes[attempt.request.sourceID] = .unconfirmed
                throw insertion.error ?? Failure.unavailableAcknowledgement
            }
            guard phase != .retired else { return }
            phase = .refreshing
            let refreshed = try await refresh()
            try Task.checkCancellation()
            guard phase == .refreshing else { throw Failure.staleAction }
            try attempt.input.validateSources(refreshed.sources, spaceID: refreshed.spaceID,
                objectID: refreshed.objectID, group: refreshed.group)
            // Only the actual original post-ACK snapshot is accepted. No local
            // UUID is used to impersonate a repository/owner generation.
            input = refreshed
            phase = .reviewing
        } catch {
            self.error = error
            if phase != .retired { phase = .stopped }
        }
    }

    public func retire() {
        phase = .retired
        invalidateActions()
        // activeAttemptID deliberately remains until perform's real return.
    }
}
