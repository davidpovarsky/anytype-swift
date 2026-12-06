import Foundation
import TorahInspectorCore
#if canImport(CoreTransferable) && canImport(UniformTypeIdentifiers) && !os(Windows)
import CoreTransferable
import UniformTypeIdentifiers
#endif

/// Transient review of the original transfers in one user-initiated drop.
/// This is not a basket, provider, canonical index or persistence acknowledgement.
public struct PinkhaResearchSourceDrop: Sendable {
    public struct Scope: Equatable, Sendable {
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
    }

    public enum Phase: Equatable, Sendable {
        case waiting, loading, ready, reviewing, saving, saved, failed, paused, skipped, unconfirmed
    }

    public struct Entry: Identifiable, Sendable {
        public let id: UUID
        public let position: Int
        public fileprivate(set) var phase: Phase = .waiting
        public fileprivate(set) var transfer: TorahSourceTransfer?
        public fileprivate(set) var failure: String?
        fileprivate var witness: Data?
        fileprivate var loadingID: UUID?
        fileprivate var savingID: UUID?

        public var canReview: Bool { phase == .ready || phase == .unconfirmed }
        public var canRetryLoading: Bool { phase == .waiting || phase == .failed || phase == .paused }
        public var canSkip: Bool {
            phase != .saved && phase != .skipped && phase != .saving && phase != .reviewing
        }
    }

    public struct LoadRequest: Identifiable, Equatable, Sendable {
        public let id: UUID
        public let batchID: UUID
        public let entryID: UUID
        public let scope: Scope
    }

    /// A distinct sheet identity even when two original transfers have the same
    /// legacy id, source reference, edition, or exact content.
    public struct Review: Identifiable, Equatable, Sendable {
        public let id: UUID
        public let batchID: UUID
        public let entryID: UUID
        public let scope: Scope
        public let transfer: TorahSourceTransfer
        fileprivate let witness: Data

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.id == rhs.id && lhs.batchID == rhs.batchID && lhs.entryID == rhs.entryID
                && lhs.scope == rhs.scope && lhs.witness == rhs.witness
        }
    }

    public struct Submission: Identifiable, Sendable {
        public let id: UUID
        public let review: Review
    }

    public enum Failure: Error { case staleRequest }

    public let id: UUID
    public let scope: Scope
    public private(set) var entries: [Entry]
    public private(set) var isRetired = false
    private var review: Review?

    public init(scope: Scope, count: Int) {
        self.id = UUID()
        self.scope = scope
        entries = (0..<max(0, count)).map { Entry(id: UUID(), position: $0) }
    }

    public var presentationID: UUID? { review?.id }
    public var hasPendingSave: Bool { entries.contains { $0.savingID != nil } }
    public var hasPendingLoads: Bool { entries.contains { $0.phase == .loading } }
    public var hasQueuedLoads: Bool { entries.contains { $0.phase == .loading || $0.phase == .waiting } }
    public var hasPausedLoads: Bool { entries.contains { $0.phase == .paused } }
    public var savedCount: Int { entries.filter { $0.phase == .saved }.count }
    public var skippedCount: Int { entries.filter { $0.phase == .skipped }.count }
    public var failedCount: Int { entries.filter { $0.phase == .failed }.count }
    public var canClear: Bool { review == nil && !hasPendingSave }

    /// One original representation at a time; the full ordered batch is retained.
    /// A paused queue is not restarted by a late callback or an unrelated save.
    public mutating func dequeueLoad(in currentScope: Scope, canStart: Bool) -> LoadRequest? {
        guard canStart, !isRetired, scope == currentScope, !hasPendingSave, !hasPendingLoads,
              let next = entries.first(where: { $0.phase == .waiting }) else { return nil }
        return beginLoading(next.id)
    }

    @discardableResult
    public mutating func enqueueRetry(_ entryID: UUID, in currentScope: Scope) -> Bool {
        guard !isRetired, scope == currentScope, let index = index(of: entryID),
              entries[index].canRetryLoading else { return false }
        entries[index].phase = .waiting
        return true
    }

    public mutating func resumePausedLoads(in currentScope: Scope) {
        guard !isRetired, scope == currentScope else { return }
        for index in entries.indices where entries[index].phase == .paused {
            entries[index].phase = .waiting
        }
    }

    // Internal request primitive also used by adversarial out-of-order fixtures.
    // The public consumer admission path is the bounded dequeue above.
    mutating func beginLoading(_ entryID: UUID) -> LoadRequest? {
        guard !isRetired, let index = index(of: entryID), entries[index].canRetryLoading else { return nil }
        let request = LoadRequest(id: UUID(), batchID: id, entryID: entryID, scope: scope)
        entries[index].loadingID = request.id
        entries[index].phase = .loading
        entries[index].failure = nil
        return request
    }

    /// Arrival order never changes the original drop order. No transfer is
    /// deduplicated here; the original repository alone owns collection identity.
    @discardableResult
    public mutating func receive(_ result: Result<TorahSourceTransfer, any Error>,
                                 for request: LoadRequest, in currentScope: Scope) -> Bool {
        guard !isRetired, request.batchID == id, request.scope == scope,
              scope == currentScope, let index = index(of: request.entryID),
              entries[index].phase == .loading, entries[index].loadingID == request.id else { return false }
        entries[index].loadingID = nil
        do {
            let transfer = try result.get()
            let witness = try Self.bytes(transfer)
            entries[index].transfer = transfer
            entries[index].witness = witness
            entries[index].phase = .ready
            entries[index].failure = nil
        } catch {
            entries[index].phase = .failed
            entries[index].failure = error.localizedDescription
        }
        return true
    }

    public mutating func beginReview(_ entryID: UUID, in currentScope: Scope) -> Review? {
        guard !isRetired, scope == currentScope, review == nil, !hasPendingSave,
              let index = index(of: entryID), entries[index].canReview,
              let transfer = entries[index].transfer, let witness = entries[index].witness else { return nil }
        let request = Review(id: UUID(), batchID: id, entryID: entryID, scope: scope,
                             transfer: transfer, witness: witness)
        review = request
        entries[index].phase = .reviewing
        return request
    }

    /// Cheap presentation check. The immutable review and exact transfer witness
    /// are validated again only on the explicit save action.
    public func isPresenting(_ reviewID: UUID) -> Bool { review?.id == reviewID }

    public mutating func beginSubmission(_ request: Review, transfer: TorahSourceTransfer,
                                          in currentScope: Scope) throws -> Submission {
        let index = try validateReview(request, transfer: transfer, in: currentScope)
        guard entries[index].savingID == nil,
              entries[index].phase == .reviewing || entries[index].phase == .unconfirmed else {
            throw Failure.staleRequest
        }
        let submission = Submission(id: UUID(), review: request)
        entries[index].savingID = submission.id
        entries[index].phase = .saving
        entries[index].failure = nil
        return submission
    }

    /// Call inside the original owner's mutation closure, after its real queue
    /// admission. Dismissal, retirement, retargeting or a different attempt fails.
    public func validate(_ submission: Submission, transfer: TorahSourceTransfer,
                         in currentScope: Scope) throws {
        let index = try validateReview(submission.review, transfer: transfer, in: currentScope)
        guard entries[index].phase == .saving, entries[index].savingID == submission.id else {
            throw Failure.staleRequest
        }
    }

    /// Only the caller that awaited the original durable operation supplies ACK.
    /// A real late ACK is recorded for its own attempt even after dismissal; a
    /// thrown/uncertain operation remains explicitly unconfirmed.
    @discardableResult
    public mutating func finish(_ submission: Submission, acknowledged: Bool, failure: String? = nil) -> Bool {
        guard submission.review.batchID == id, submission.review.scope == scope,
              let index = index(of: submission.review.entryID),
              entries[index].savingID == submission.id,
              entries[index].witness == submission.review.witness else { return false }
        entries[index].savingID = nil
        entries[index].phase = acknowledged ? .saved : .unconfirmed
        entries[index].failure = acknowledged ? nil : failure
        return true
    }

    /// Only the actual sheet dismissal releases the presentation slot.
    /// A stale callback cannot retire a subsequent review of the same source.
    @discardableResult
    public mutating func didDismiss(_ reviewID: UUID) -> Bool {
        guard let current = review, current.id == reviewID else { return false }
        review = nil
        if let index = index(of: current.entryID), entries[index].phase == .reviewing {
            entries[index].phase = .unconfirmed
        }
        return true
    }

    public mutating func pauseLoads() {
        for index in entries.indices where entries[index].phase == .loading || entries[index].phase == .waiting {
            entries[index].loadingID = nil
            entries[index].phase = .paused
        }
    }

    @discardableResult
    public mutating func skip(_ entryID: UUID) -> Bool {
        guard !isRetired, let index = index(of: entryID), entries[index].canSkip,
              review?.entryID != entryID, entries[index].savingID == nil else { return false }
        entries[index].loadingID = nil
        entries[index].phase = .skipped
        entries[index].failure = nil
        return true
    }

    public mutating func retire() {
        isRetired = true
        pauseLoads()
        // Keep the active presentation and an already admitted original write
        // identifiable until real dismissal/result; do not invent cancellation.
    }

    private func index(of entryID: UUID) -> Int? { entries.firstIndex { $0.id == entryID } }

    private func validateReview(_ request: Review, transfer: TorahSourceTransfer,
                                in currentScope: Scope) throws -> Int {
        guard !isRetired, scope == currentScope, request.scope == scope,
              request.batchID == id, review == request,
              let index = index(of: request.entryID), entries[index].witness == request.witness,
              try Self.bytes(transfer) == request.witness else { throw Failure.staleRequest }
        return index
    }

    private static func bytes(_ transfer: TorahSourceTransfer) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(transfer)
    }
}

#if canImport(CoreTransferable) && canImport(UniformTypeIdentifiers) && !os(Windows)
public extension PinkhaResearchSourceDrop {
    static func supports(_ provider: NSItemProvider) -> Bool {
        provider.hasItemConformingToTypeIdentifier(UTType.torahSource.identifier)
    }

    /// Consume the original Transferable/CodableRepresentation. No JSON decoder,
    /// proxy text import, provider fetch, schema or substitute request is added.
    @discardableResult
    static func load(_ provider: NSItemProvider,
                     completion: @escaping @Sendable (Result<TorahSourceTransfer, any Error>) -> Void) -> Progress {
        provider.loadTransferable(type: TorahSourceTransfer.self, completionHandler: completion)
    }
}
#endif
