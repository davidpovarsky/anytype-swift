import Foundation

/// Transient consent and outcome for removing ONE name from the ORIGINAL native
/// revision bookmark list. This value has no storage, writer or history authority.
public struct PinkhaRevisionNameRemovalPresentation: Sendable {
    public struct Scope: Equatable, Sendable {
        public let controllerID: UUID
        public let presentationID: UUID
        public let historyGeneration: UUID
        public let objectID: String
        public let spaceID: String

        public init(controllerID: UUID, presentationID: UUID, historyGeneration: UUID,
                    objectID: String, spaceID: String) {
            self.controllerID = controllerID
            self.presentationID = presentationID
            self.historyGeneration = historyGeneration
            self.objectID = objectID
            self.spaceID = spaceID
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.controllerID == rhs.controllerID
                && lhs.presentationID == rhs.presentationID
                && lhs.historyGeneration == rhs.historyGeneration
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
        }

        fileprivate var isValid: Bool { !objectID.isEmpty && !spaceID.isEmpty }
    }

    public struct Review: Identifiable, Equatable, Sendable {
        public let id: UUID
        public let scope: Scope
        public let bookmark: PinkhaRevisionBookmark

        fileprivate init(scope: Scope, bookmark: PinkhaRevisionBookmark) {
            id = UUID()
            self.scope = scope
            self.bookmark = bookmark
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.id == rhs.id && lhs.scope == rhs.scope
                && PinkhaRevisionNameRemovalPresentation.sameBookmark(lhs.bookmark, rhs.bookmark)
        }
    }

    public struct Request: Identifiable, Equatable, Sendable {
        public let id: UUID
        public let review: Review
        fileprivate init(review: Review) { id = UUID(); self.review = review }
    }

    public struct RefreshRequest: Identifiable, Equatable, Sendable {
        public let id: UUID
        public let review: Review
        fileprivate init(review: Review) { id = UUID(); self.review = review }
    }

    public enum Outcome: Equatable, Sendable {
        case acknowledged
        /// The original remove call was not entered.
        case notStarted
        /// The original call was entered but did not return acknowledgement.
        /// The name may already have been removed; do not automatically retry.
        case unconfirmed
    }

    public private(set) var review: Review?
    public private(set) var outcome: Outcome?
    public private(set) var requiresRefresh = false
    /// A successful fresh read can observe a name restored by another original
    /// operation. Its presence does not reverse the earlier per-call outcome.
    public private(set) var selectedNameIsPresentAfterRefresh: Bool?
    private var request: Request?
    private var refreshRequest: RefreshRequest?
    private var enteredOriginalOperation = false

    public init() {}

    public var isRemoving: Bool { request != nil }
    public var isRefreshing: Bool { refreshRequest != nil }
    public var isConfirmationPresented: Bool {
        review != nil && request == nil && refreshRequest == nil && outcome == nil
    }
    public var canRefresh: Bool {
        review != nil && outcome != nil && requiresRefresh && !isRemoving && !isRefreshing
    }

    /// Opaque IDs and user-visible names are never normalized or trimmed here.
    public static func sameBookmark(_ lhs: PinkhaRevisionBookmark,
                                    _ rhs: PinkhaRevisionBookmark) -> Bool {
        lhs.id.utf8.elementsEqual(rhs.id.utf8)
            && lhs.nativeRevisionID.utf8.elementsEqual(rhs.nativeRevisionID.utf8)
            && lhs.name.utf8.elementsEqual(rhs.name.utf8)
            && lhs.createdAt == rhs.createdAt
    }

    /// The unchanged store removes by its existing String ID contract. Refuse
    /// an ambiguous canonical-ID candidate and require the single selected row
    /// to match every reviewed byte/value before entering that original API.
    public static func containsExactBookmark(_ expected: PinkhaRevisionBookmark,
                                            in bookmarks: [PinkhaRevisionBookmark]) -> Bool {
        guard !expected.id.isEmpty, !expected.nativeRevisionID.isEmpty, !expected.name.isEmpty else {
            return false
        }
        var found: PinkhaRevisionBookmark?
        for bookmark in bookmarks where bookmark.id == expected.id {
            guard found == nil else { return false }
            found = bookmark
        }
        return found.map { sameBookmark(expected, $0) } == true
    }

    /// A new explicit choice may replace a settled, refreshed result. An active
    /// operation or unrefreshed uncertain list cannot silently become new consent.
    @discardableResult
    public mutating func present(_ bookmark: PinkhaRevisionBookmark, scope: Scope,
                                 displayedBookmarks: [PinkhaRevisionBookmark]) -> Review? {
        guard !isRemoving, !isRefreshing, !requiresRefresh, scope.isValid,
              Self.containsExactBookmark(bookmark, in: displayedBookmarks) else { return nil }
        let value = Review(scope: scope, bookmark: bookmark)
        review = value
        outcome = nil
        selectedNameIsPresentAfterRefresh = nil
        return value
    }

    @discardableResult
    public mutating func cancelConfirmation(_ expected: Review) -> Bool {
        guard isConfirmationPresented, review == expected else { return false }
        review = nil
        return true
    }

    /// Synchronous admission, before the App schedules its owned Task. The
    /// dialog's later dismissal callback cannot cancel this admitted request.
    public mutating func begin(_ expected: Review) -> Request? {
        guard isConfirmationPresented, review == expected else { return nil }
        let value = Request(review: expected)
        request = value
        enteredOriginalOperation = false
        selectedNameIsPresentAfterRefresh = nil
        return value
    }

    public func isCurrent(_ expected: Request) -> Bool {
        request == expected && review == expected.review
    }

    /// Mark only immediately before the actual original remove call. This
    /// records entry, not whether its underlying native RPC was dispatched.
    @discardableResult
    public mutating func markOriginalOperationStarted(_ expected: Request) -> Bool {
        guard isCurrent(expected), !enteredOriginalOperation else { return false }
        enteredOriginalOperation = true
        return true
    }

    /// Only a normal original return acknowledges removal. No Task cancellation
    /// check can turn that observed return into a failed/unconfirmed mutation.
    @discardableResult
    public mutating func acknowledge(_ completed: Request) -> Bool {
        guard request == completed, enteredOriginalOperation else { return false }
        request = nil
        enteredOriginalOperation = false
        guard review == completed.review else { return false }
        outcome = .acknowledged
        requiresRefresh = true
        return true
    }

    @discardableResult
    public mutating func fail(_ failed: Request) -> Bool {
        guard request == failed else { return false }
        let result: Outcome = enteredOriginalOperation ? .unconfirmed : .notStarted
        request = nil
        enteredOriginalOperation = false
        guard review == failed.review else { return false }
        outcome = result
        requiresRefresh = true
        return true
    }

    /// This is a read-only retry. It cannot produce a new removal Request.
    public mutating func beginRefresh(_ expected: Review, scope: Scope) -> RefreshRequest? {
        guard canRefresh, review == expected, expected.scope == scope else { return nil }
        let value = RefreshRequest(review: expected)
        refreshRequest = value
        return value
    }

    public func isCurrent(_ expected: RefreshRequest) -> Bool {
        refreshRequest == expected && review == expected.review
    }

    @discardableResult
    public mutating func completeRefresh(_ completed: RefreshRequest,
                                        bookmarks: [PinkhaRevisionBookmark]) -> Bool {
        guard isCurrent(completed) else { return false }
        refreshRequest = nil
        requiresRefresh = false
        selectedNameIsPresentAfterRefresh = bookmarks.contains {
            $0.id == completed.review.bookmark.id
        }
        return true
    }

    @discardableResult
    public mutating func failRefresh(_ failed: RefreshRequest) -> Bool {
        guard isCurrent(failed) else { return false }
        refreshRequest = nil
        requiresRefresh = true
        // In particular, retain an actual acknowledged removal.
        return true
    }

    /// Retire UI authority on actual departure/replacement. Keep an unfinished
    /// admitted removal until its actual completion/failure retires that request;
    /// the App separately retains and drains its own real Task handle.
    public mutating func retire() {
        review = nil
        outcome = nil
        requiresRefresh = false
        selectedNameIsPresentAfterRefresh = nil
        refreshRequest = nil
    }
}
