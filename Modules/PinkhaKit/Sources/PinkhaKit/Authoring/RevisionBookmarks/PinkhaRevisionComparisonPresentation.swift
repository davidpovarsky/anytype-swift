import Foundation

/// Transient comparison presentation only. Native history owns all reads,
/// revision IDs, restoration and durable content.
public struct PinkhaRevisionComparisonPresentation: Sendable {
    public struct Pair: Equatable, Sendable {
        public let previous: String
        public let current: String

        public init(previous: String, current: String) {
            self.previous = previous
            self.current = current
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.previous.utf8.elementsEqual(rhs.previous.utf8)
                && lhs.current.utf8.elementsEqual(rhs.current.utf8)
        }

        fileprivate var hasDistinctIDs: Bool {
            !previous.isEmpty && !current.isEmpty
                && !previous.utf8.elementsEqual(current.utf8)
        }
    }

    public struct Request: Equatable, Sendable {
        public let id: UUID
        public let pair: Pair
        fileprivate init(pair: Pair) {
            id = UUID()
            self.pair = pair
        }
    }

    public enum Phase: Sendable, Equatable {
        case notCompared, loading, completed, failed
    }

    private struct Accepted: Sendable {
        let pair: Pair
        let changes: [PinkhaRevisionTextChange]
    }

    public private(set) var activeRequest: Request?
    private var accepted: Accepted?
    private var failedPair: Pair?

    public init() {}

    /// A changed picker cannot expose a previous pair's rows, even before
    /// SwiftUI has processed an invalidation callback.
    public func changes(for pair: Pair) -> [PinkhaRevisionTextChange]? {
        guard accepted?.pair == pair else { return nil }
        return accepted?.changes
    }

    public func phase(for pair: Pair) -> Phase {
        if activeRequest?.pair == pair { return .loading }
        if accepted?.pair == pair { return .completed }
        if failedPair == pair { return .failed }
        return .notCompared
    }

    /// Called synchronously before scheduling the original comparison.
    /// A request ID is presentation identity, never a new native revision ID.
    public mutating func begin(for pair: Pair) -> Request? {
        guard pair.hasDistinctIDs, activeRequest == nil else { return nil }
        let request = Request(pair: pair)
        activeRequest = request
        accepted = nil
        failedPair = nil
        return request
    }

    @discardableResult
    public mutating func complete(_ request: Request, changes: [PinkhaRevisionTextChange],
                                  selected pair: Pair) -> Bool {
        guard activeRequest == request else { return false }
        activeRequest = nil
        guard request.pair == pair else { return false }
        accepted = Accepted(pair: pair, changes: changes)
        failedPair = nil
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Request, selected pair: Pair) -> Bool {
        guard activeRequest == request else { return false }
        activeRequest = nil
        accepted = nil
        guard request.pair == pair else { return false }
        failedPair = pair
        return true
    }

    @discardableResult
    public mutating func cancel(_ request: Request) -> Bool {
        guard activeRequest == request else { return false }
        invalidate()
        return true
    }

    /// Retire results and pending callbacks without changing the native history.
    public mutating func invalidate() {
        activeRequest = nil
        accepted = nil
        failedPair = nil
    }
}
