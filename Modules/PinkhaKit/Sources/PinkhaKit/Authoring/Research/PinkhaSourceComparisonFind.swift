import Foundation
import TorahInspectorCore

/// A transient find projection over accepted, already loaded comparison text.
/// It does not search a provider, authorize reads, retain new text or alter sources.
public struct PinkhaSourceComparisonFind: Sendable {
    public enum Side: Int, CaseIterable, Identifiable, Sendable {
        case first, second
        public var id: Int { rawValue }
    }

    public enum Direction: Equatable, Sendable { case previous, next }
    public enum Availability: Equatable, Sendable {
        case notLoaded
        case noSegments
        case ambiguousTargets
        case searched(Int)
    }

    public enum Failure: Error, Equatable, Sendable {
        case emptyQuery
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
        public let localeIdentifier: String

        public init(left: PinkhaSourceComparisonInput?, right: PinkhaSourceComparisonInput?,
                    leftRetry: Int, rightRetry: Int, generation: UUID, localeIdentifier: String) {
            self.left = left; self.right = right
            self.leftRetry = leftRetry; self.rightRetry = rightRetry
            self.generation = generation; self.localeIdentifier = localeIdentifier
        }

        public func input(for side: Side) -> PinkhaSourceComparisonInput? { side == .first ? left : right }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.left == rhs.left && lhs.right == rhs.right
                && lhs.leftRetry == rhs.leftRetry && lhs.rightRetry == rhs.rightRetry
                && lhs.generation == rhs.generation
                && lhs.localeIdentifier.utf8.elementsEqual(rhs.localeIdentifier.utf8)
        }
    }

    public struct Match: Identifiable, Sendable {
        public let id: String
        public let side: Side
        public let segment: TorahTextSegment
        /// Original UTF-16 coordinates of the first textual hit in this passage.
        public let range: NSRange
        public let snippet: String
    }

    public let id = UUID()
    public let context: Context
    public let query: String
    public let matches: [Match]
    private let left: TorahTextDocument?
    private let right: TorahTextDocument?
    private let leftWitness: Data?
    private let rightWitness: Data?
    private let leftAvailability: Availability
    private let rightAvailability: Availability
    private let positions: [String: Int]

    public init(query: String, context: Context,
                left: TorahTextDocument?, right: TorahTextDocument?) throws {
        try Task.checkCancellation()
        let needle = Self.normalizedQuery(query)
        guard !needle.isEmpty else { throw Failure.emptyQuery }
        self.context = context
        self.query = needle
        self.left = left; self.right = right
        leftWitness = try Self.payload(left); rightWitness = try Self.payload(right)
        let first = try Self.find(needle, side: .first, document: left, context: context)
        let second = try Self.find(needle, side: .second, document: right, context: context)
        leftAvailability = first.0; rightAvailability = second.0
        matches = first.1 + second.1
        positions = Dictionary(uniqueKeysWithValues: matches.enumerated().map { ($0.element.id, $0.offset) })
    }

    public func document(for side: Side) -> TorahTextDocument? { side == .first ? left : right }
    public func availability(for side: Side) -> Availability {
        side == .first ? leftAvailability : rightAvailability
    }

    /// Matches are passages, not a count of individual occurrences within a passage.
    /// Follow each original array's order, first pane then second, without sorting or deduping text.
    public func moving(_ direction: Direction, after selectedID: String?) -> Match? {
        guard !matches.isEmpty else { return nil }
        guard let selectedID, let index = positions[selectedID] else {
            return direction == .next ? matches.first : matches.last
        }
        let step = direction == .next ? 1 : matches.count - 1
        return matches[(index + step) % matches.count]
    }

    /// Run this full check only for an explicit user action. The body uses the
    /// accepted Context/generation; it never re-encodes source documents.
    public func validatedMatch(_ matchID: String, context: Context, query: String,
                               left: TorahTextDocument?, right: TorahTextDocument?) throws -> Match {
        guard self.context == context,
              self.query.utf8.elementsEqual(Self.normalizedQuery(query).utf8) else {
            throw Failure.changedInput
        }
        guard try Self.payload(left) == leftWitness, try Self.payload(right) == rightWitness else {
            throw Failure.changedDocument
        }
        guard let index = positions[matchID] else { throw Failure.missingMatch }
        return matches[index]
    }

    public static func normalizedQuery(_ query: String) -> String {
        query.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    private static func payload(_ document: TorahTextDocument?) throws -> Data? {
        try document.map {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode($0)
        }
    }

    private static func find(_ query: String, side: Side, document: TorahTextDocument?,
                             context: Context) throws -> (Availability, [Match]) {
        guard let document else { return (.notLoaded, []) }
        guard context.input(for: side) != nil else { throw Failure.changedInput }
        guard !document.segments.isEmpty else { return (.noSegments, []) }
        var exactIDs = Set<Data>()
        var scrollIDs = Set<String>()
        for segment in document.segments {
            try Task.checkCancellation()
            guard !segment.id.isEmpty, segment.id.utf8.elementsEqual(segment.canonicalRef.utf8),
                  exactIDs.insert(Data(segment.id.utf8)).inserted,
                  // The existing SwiftUI scroll binding uses String IDs. Byte-
                  // distinct aliases which collide there are not navigable.
                  scrollIDs.insert(segment.id).inserted else {
                return (.ambiguousTargets, [])
            }
        }
        var matches: [Match] = []
        let locale = Locale(identifier: context.localeIdentifier)
        for segment in document.segments {
            try Task.checkCancellation()
            guard let range = segment.text.range(of: query, options: [.caseInsensitive, .diacriticInsensitive],
                                                 locale: locale) else { continue }
            let id = String(side.rawValue) + ":" + Data(segment.id.utf8).base64EncodedString()
            // A short visible preview begins at the actual original hit. The
            // complete unmodified segment remains in the pane and in this value.
            matches.append(Match(id: id, side: side, segment: segment,
                range: NSRange(range, in: segment.text),
                snippet: String(segment.text[range.lowerBound...].prefix(160))))
        }
        return (.searched(document.segments.count), matches)
    }

    public struct Request: Equatable, Sendable {
        public let id: UUID
        public let context: Context
        public let query: String

        fileprivate func matches(context: Context, query: String) -> Bool {
            self.context == context
                && self.query.utf8.elementsEqual(PinkhaSourceComparisonFind.normalizedQuery(query).utf8)
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.id == rhs.id && lhs.matches(context: rhs.context, query: rhs.query)
        }
    }

    /// Used by the actual View while its cancellable, local-only worker scans.
    /// Duplicate completions and old errors cannot replace a newer accepted result.
    public struct Presentation {
        private var pending: Request?
        private var accepted: PinkhaSourceComparisonFind?
        private var failed: Request?
        private var error: Error?

        public init() {}

        public mutating func begin(context: Context, query: String) -> Request {
            invalidate()
            let request = Request(id: UUID(), context: context, query: Self.needle(query))
            pending = request
            return request
        }

        public func isSearching(context: Context, query: String) -> Bool {
            pending?.matches(context: context, query: query) == true
        }

        public func result(context: Context, query: String) -> PinkhaSourceComparisonFind? {
            guard let accepted, accepted.context == context,
                  accepted.query.utf8.elementsEqual(Self.needle(query).utf8) else { return nil }
            return accepted
        }

        public func failure(context: Context, query: String) -> Error? {
            failed?.matches(context: context, query: query) == true ? error : nil
        }

        @discardableResult
        public mutating func complete(_ result: PinkhaSourceComparisonFind, for request: Request) -> Bool {
            guard pending == request, request.matches(context: result.context, query: result.query) else { return false }
            pending = nil
            accepted = result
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

        private static func needle(_ query: String) -> String {
            PinkhaSourceComparisonFind.normalizedQuery(query)
        }
    }
}
