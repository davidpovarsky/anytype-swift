import Foundation
import TorahInspectorCore

/// A transient navigation map over two accepted original pane documents.
/// Exact shared references identify destinations, not equivalent text or complete books.
public struct PinkhaSourceComparisonAlignment: Sendable {
    public enum Side: Int, CaseIterable, Identifiable, Sendable {
        case first, second
        public var id: Int { rawValue }
    }

    public enum Direction: Equatable, Sendable { case previous, next }
    public enum UnavailableReason: Equatable, Sendable {
        case notLoaded
        case noSegments
        case missingProvenance
        case incompatibleSources
        case ambiguousTargets
    }
    public enum Failure: Error, Equatable, Sendable {
        case changedInput
        case changedDocument
        case missingMatch
    }

    public struct Context: Equatable, Sendable {
        public let left: PinkhaSourceComparisonInput?
        public let right: PinkhaSourceComparisonInput?
        public let leftRetry: Int
        public let rightRetry: Int
        public let generation: UUID

        public init(left: PinkhaSourceComparisonInput?, right: PinkhaSourceComparisonInput?,
                    leftRetry: Int, rightRetry: Int, generation: UUID) {
            self.left = left; self.right = right
            self.leftRetry = leftRetry; self.rightRetry = rightRetry
            self.generation = generation
        }
    }

    public struct Match: Identifiable, Sendable {
        public let id: String
        public let first: TorahTextSegment
        public let second: TorahTextSegment

        public func segment(for side: Side) -> TorahTextSegment { side == .first ? first : second }
    }


    /// Read-only row targets obtained from one fully validated accepted presentation.
    /// This immutable value may be retained by a View closure; it never authorizes
    /// an action. Explicit actions must re-read the current result ID/context and
    /// call validatedMatch with both current complete original pane documents.
    public struct NavigationSnapshot: Sendable {
        private let alignment: PinkhaSourceComparisonAlignment

        fileprivate init(_ alignment: PinkhaSourceComparisonAlignment) {
            self.alignment = alignment
        }

        public var id: UUID { alignment.id }
        public var isEmpty: Bool { alignment.matches.isEmpty }

        /// Uses the exact map that passed full context validation at acquisition.
        /// Obtain a fresh snapshot for each body evaluation or scroll event.
        public func match(for segmentID: String, on side: Side) -> Match? {
            guard let index = (side == .first ? alignment.firstTargets : alignment.secondTargets)[Data(segmentID.utf8)] else {
                return nil
            }
            return alignment.matches[index]
        }
    }

    public let id = UUID()
    public let context: Context
    public let matches: [Match]
    public let unavailableReason: UnavailableReason?
    private let left: TorahTextDocument?
    private let right: TorahTextDocument?
    private let leftWitness: Data?
    private let rightWitness: Data?
    private let positions: [Data: Int]
    private let firstTargets: [Data: Int]
    private let secondTargets: [Data: Int]

    public init(context: Context, left: TorahTextDocument?, right: TorahTextDocument?) throws {
        try Task.checkCancellation()
        guard left == nil || context.left != nil, right == nil || context.right != nil else {
            throw Failure.changedInput
        }
        self.context = context
        self.left = left; self.right = right
        leftWitness = try Self.payload(left); rightWitness = try Self.payload(right)
        let projection = try Self.align(left, right)
        unavailableReason = projection.0
        matches = projection.1
        positions = Dictionary(uniqueKeysWithValues: matches.enumerated().map { (Data($0.element.id.utf8), $0.offset) })
        firstTargets = Dictionary(uniqueKeysWithValues: matches.enumerated().map { (Data($0.element.first.id.utf8), $0.offset) })
        secondTargets = Dictionary(uniqueKeysWithValues: matches.enumerated().map { (Data($0.element.second.id.utf8), $0.offset) })
        try Task.checkCancellation()
    }

    public var isAvailable: Bool { unavailableReason == nil }
    public func document(for side: Side) -> TorahTextDocument? { side == .first ? left : right }
    public func loadedCount(for side: Side) -> Int { document(for: side)?.segments.count ?? 0 }
    /// Nil means the two panes could not be safely mapped; it is not zero coverage.
    public func unmatchedCount(for side: Side) -> Int? {
        isAvailable ? loadedCount(for: side) - matches.count : nil
    }
    public func position(of matchID: String?) -> Int? {
        matchID.flatMap { positions[Data($0.utf8)] }.map { $0 + 1 }
    }

    /// Follows the first pane's actual loaded order, retaining the second pane's
    /// independent original order and exact target. Wraps only within this map.
    public func moving(_ direction: Direction, after selectedID: String?) -> Match? {
        guard !matches.isEmpty else { return nil }
        guard let selectedID, let index = positions[Data(selectedID.utf8)] else {
            return direction == .next ? matches.first : matches.last
        }
        let step = direction == .next ? 1 : matches.count - 1
        return matches[(index + step) % matches.count]
    }

    /// Cheap lookup for the original scroll bindings. The View must retain only
    /// immutable accepted panes and retire this generation on every load/error/departure.
    /// Explicit user actions additionally call validatedMatch with both complete DTOs.
    public func match(for segmentID: String, on side: Side, context: Context) -> Match? {
        guard self.context == context,
              let index = (side == .first ? firstTargets : secondTargets)[Data(segmentID.utf8)] else { return nil }
        return matches[index]
    }

    public func validatedMatch(_ matchID: String, context: Context,
                               left: TorahTextDocument?, right: TorahTextDocument?) throws -> Match {
        guard self.context == context else { throw Failure.changedInput }
        guard try Self.payload(left) == leftWitness, try Self.payload(right) == rightWitness else {
            throw Failure.changedDocument
        }
        guard let index = positions[Data(matchID.utf8)] else { throw Failure.missingMatch }
        return matches[index]
    }

    private static func payload(_ document: TorahTextDocument?) throws -> Data? {
        try document.map {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode($0)
        }
    }

    private static func align(_ left: TorahTextDocument?, _ right: TorahTextDocument?) throws
        -> (UnavailableReason?, [Match]) {
        guard let left, let right else { return (.notLoaded, []) }
        guard let a = left.resolvedSource, let b = right.resolvedSource else { return (.missingProvenance, []) }
        do { try a.validate(); try b.validate() }
        catch { return (.missingProvenance, []) }
        guard exact(left.providerID, right.providerID),
              exact(left.providerID, a.providerID), exact(right.providerID, b.providerID),
              exact(left.canonicalRef, a.canonicalRef), exact(right.canonicalRef, b.canonicalRef),
              exact(a.stableBookID, b.stableBookID), exact(a.profileID, b.profileID),
              exact(a.generationID, b.generationID) else { return (.incompatibleSources, []) }
        // Ranges, editions, languages and segment counts may differ. Navigation
        // uses only exact shared original references, never inferred correspondence.
        guard !left.segments.isEmpty, !right.segments.isEmpty else { return (.noSegments, []) }
        guard try uniqueTargets(left.segments), try uniqueTargets(right.segments) else {
            return (.ambiguousTargets, [])
        }
        var secondByReference: [Data: TorahTextSegment] = [:]
        for segment in right.segments {
            try Task.checkCancellation()
            secondByReference[Data(segment.canonicalRef.utf8)] = segment
        }
        var matches: [Match] = []
        for segment in left.segments {
            try Task.checkCancellation()
            let key = Data(segment.canonicalRef.utf8)
            guard let second = secondByReference[key] else { continue }
            matches.append(Match(id: "alignment:" + key.base64EncodedString(), first: segment, second: second))
        }
        return (nil, matches)
    }

    private static func uniqueTargets(_ segments: [TorahTextSegment]) throws -> Bool {
        var exactIDs = Set<Data>()
        var viewIDs = Set<String>()
        for segment in segments {
            try Task.checkCancellation()
            guard segment.canonicalRef.contains(where: { !$0.isWhitespace }),
                  exact(segment.id, segment.canonicalRef),
                  exactIDs.insert(Data(segment.id.utf8)).inserted,
                  // The unchanged SwiftUI scroll bindings use String identity.
                  // Byte-distinct aliases in one pane cannot be navigated uniquely.
                  viewIDs.insert(segment.id).inserted else { return false }
        }
        return true
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool { lhs.utf8.elementsEqual(rhs.utf8) }
    private static func exact(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (.none, .none): return true
        case let (.some(a), .some(b)): return exact(a, b)
        default: return false
        }
    }

    public struct Request: Equatable, Sendable {
        public let id: UUID
        public let context: Context
    }

    /// Only a current local worker may publish the map. No repository or provider
    /// request is started by this state, a row lookup or synchronized navigation.
    public struct Presentation {
        private var pending: Request?
        private var accepted: PinkhaSourceComparisonAlignment?
        private var failed: Request?
        private var error: Error?

        public init() {}

        public mutating func begin(context: Context) -> Request {
            invalidate()
            let request = Request(id: UUID(), context: context)
            pending = request
            return request
        }
        public func isPreparing(context: Context) -> Bool { pending?.context == context }
        public func result(context: Context) -> PinkhaSourceComparisonAlignment? {
            accepted?.context == context ? accepted : nil
        }
        public func failure(context: Context) -> Error? { failed?.context == context ? error : nil }

        /// The only creation path for row-navigation snapshots. Full original
        /// context equality is performed once here, never inferred from UUID alone.
        /// Invalidating/replacing this presentation denies further acquisitions;
        /// retained snapshots remain read-only data, not action authority.
        public func navigationSnapshot(context: Context) -> NavigationSnapshot? {
            guard let accepted, accepted.context == context, accepted.isAvailable else { return nil }
            return NavigationSnapshot(accepted)
        }

        @discardableResult
        public mutating func complete(_ result: PinkhaSourceComparisonAlignment, for request: Request) -> Bool {
            guard pending == request, result.context == request.context else { return false }
            pending = nil; accepted = result
            return true
        }
        @discardableResult
        public mutating func fail(_ error: Error, for request: Request) -> Bool {
            guard pending == request else { return false }
            if error is CancellationError { invalidate() }
            else { pending = nil; failed = request; self.error = error }
            return true
        }
        public mutating func invalidate() {
            pending = nil; accepted = nil; failed = nil; error = nil
        }
    }
}
