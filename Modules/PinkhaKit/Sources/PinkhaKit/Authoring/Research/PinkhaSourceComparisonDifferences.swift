import Foundation
import TorahInspectorCore

/// Read-only text comparison of the exact, already loaded original documents.
/// It neither resolves source identities nor authorizes provider reads or text retention.
public struct PinkhaSourceComparisonDifferences: Sendable {
    public enum UnavailableReason: Equatable, Sendable {
        case missingProvenance
        case incompatibleSources
        case differentLanguages
        case incompatibleSegments
        case missingText
    }

    /// Uses only the provider's explicit actualLanguage value. Unspecified is
    /// a literal-text comparison mode, never an inferred same-language claim.
    public enum LanguageContext: Equatable, Sendable {
        case stated(String)
        case unspecified
    }

    public let unavailableReason: UnavailableReason?
    public let languageContext: LanguageContext?
    public let loadedSegmentCount: Int
    public let changedSegmentReferences: [String]
    private let changedKeys: Set<Data>
    private let orderedIndices: [Data: Int]
    private let textChanges: [Data: PinkhaSourceComparisonTextDifferences]

    public var isAvailable: Bool { unavailableReason == nil }
    public var changedSegmentCount: Int { changedSegmentReferences.count }

    public init(left: TorahTextDocument, right: TorahTextDocument) {
        guard let leftSource = left.resolvedSource, let rightSource = right.resolvedSource else {
            self.init(unavailable: .missingProvenance); return
        }
        do { try leftSource.validate(); try rightSource.validate() }
        catch { self.init(unavailable: .missingProvenance); return }
        guard Self.exact(left.providerID, right.providerID),
              Self.exact(left.providerID, leftSource.providerID),
              Self.exact(right.providerID, rightSource.providerID),
              Self.exact(left.canonicalRef, right.canonicalRef),
              Self.exact(left.canonicalRef, leftSource.canonicalRef),
              Self.exact(right.canonicalRef, rightSource.canonicalRef),
              Self.exact(left.sectionRef, right.sectionRef),
              Self.exact(leftSource.stableBookID, rightSource.stableBookID),
              Self.exact(leftSource.profileID, rightSource.profileID),
              Self.exact(leftSource.generationID, rightSource.generationID),
              Self.exact(leftSource.sectionRef, rightSource.sectionRef),
              leftSource.startLine == rightSource.startLine,
              leftSource.endLine == rightSource.endLine else {
            self.init(unavailable: .incompatibleSources); return
        }
        // The provider's broad "he"/"en" family can include other actual languages.
        // Retained excerpts currently omit actualLanguage. They can compare literal
        // loaded text, but the UI must explicitly disclose that language is unspecified.
        let comparisonLanguage: LanguageContext
        if let leftLanguage = left.version.actualLanguage,
           let rightLanguage = right.version.actualLanguage,
           leftLanguage.contains(where: { !$0.isWhitespace }),
           rightLanguage.contains(where: { !$0.isWhitespace }) {
            guard Self.exact(leftLanguage, rightLanguage) else {
                self.init(unavailable: .differentLanguages); return
            }
            comparisonLanguage = .stated(leftLanguage)
        } else {
            comparisonLanguage = .unspecified
        }
        guard !left.segments.isEmpty, left.segments.count == right.segments.count else {
            self.init(unavailable: .incompatibleSegments); return
        }
        var indices: [Data: Int] = [:]
        var viewIDs = Set<String>()
        var changed: [String] = []
        var keys = Set<Data>()
        var textChanges: [Data: PinkhaSourceComparisonTextDifferences] = [:]
        for (index, pair) in zip(left.segments, right.segments).enumerated() {
            let (a, b) = pair
            let key = Data(a.canonicalRef.utf8)
            guard !a.canonicalRef.isEmpty,
                  Self.exact(a.id, a.canonicalRef), Self.exact(b.id, b.canonicalRef),
                  Self.exact(a.canonicalRef, b.canonicalRef),
                  indices.updateValue(index, forKey: key) == nil,
                  // Existing scroll bindings use String IDs. Distinct byte IDs
                  // that collide there are unavailable, never silently merged.
                  viewIDs.insert(a.id).inserted else {
                self.init(unavailable: .incompatibleSegments); return
            }
            guard a.text.contains(where: { !$0.isWhitespace }),
                  b.text.contains(where: { !$0.isWhitespace }) else {
                self.init(unavailable: .missingText); return
            }
            if !Self.exact(a.text, b.text) {
                changed.append(a.canonicalRef)
                keys.insert(key)
                textChanges[key] = .init(left: a.text, right: b.text)
            }
        }
        self.init(loadedSegmentCount: left.segments.count, changedReferences: changed,
                  changedKeys: keys, orderedIndices: indices, textChanges: textChanges,
                  languageContext: comparisonLanguage)
    }

    public func hasDifference(at canonicalReference: String) -> Bool {
        changedKeys.contains(Data(canonicalReference.utf8))
    }

    /// Cached original text runs exist only after all original comparison admission guards pass.
    public func textDifferences(at canonicalReference: String) -> PinkhaSourceComparisonTextDifferences? {
        textChanges[Data(canonicalReference.utf8)]
    }

    /// Follows actual loaded segment order and wraps only within this accepted comparison.
    public func nextDifference(after canonicalReference: String?) -> String? {
        guard let first = changedSegmentReferences.first else { return nil }
        guard let canonicalReference, let current = orderedIndices[Data(canonicalReference.utf8)] else {
            return first
        }
        return changedSegmentReferences.first {
            (orderedIndices[Data($0.utf8)] ?? -1) > current
        } ?? first
    }

    private init(loadedSegmentCount: Int, changedReferences: [String],
                 changedKeys: Set<Data>, orderedIndices: [Data: Int],
                 textChanges: [Data: PinkhaSourceComparisonTextDifferences], languageContext: LanguageContext) {
        unavailableReason = nil
        self.languageContext = languageContext
        self.loadedSegmentCount = loadedSegmentCount
        changedSegmentReferences = changedReferences
        self.changedKeys = changedKeys
        self.orderedIndices = orderedIndices
        self.textChanges = textChanges
    }

    private init(unavailable reason: UnavailableReason) {
        unavailableReason = reason
        languageContext = nil
        loadedSegmentCount = 0
        changedSegmentReferences = []
        changedKeys = []
        orderedIndices = [:]
        textChanges = [:]
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }

    private static func exact(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (.none, .none): return true
        case let (.some(a), .some(b)): return exact(a, b)
        default: return false
        }
    }

    /// Existing pane read identities and explicit retries define this display's lifetime.
    public struct Pair: Equatable, Sendable {
        public let left: PinkhaSourceComparisonInput
        public let right: PinkhaSourceComparisonInput
        public let leftRetry: Int
        public let rightRetry: Int

        public init(left: PinkhaSourceComparisonInput, right: PinkhaSourceComparisonInput,
                    leftRetry: Int, rightRetry: Int) {
            self.left = left; self.right = right
            self.leftRetry = leftRetry; self.rightRetry = rightRetry
        }
    }

    public struct Request: Equatable, Sendable {
        public let pair: Pair
        fileprivate let generation: UUID
    }

    /// A transient cache used by the comparison View. Derived differences are built only at completion;
    /// row markers and next-difference navigation read the retained projection.
    public struct Presentation: Sendable {
        private var activeRequest: Request?
        private var accepted: PinkhaSourceComparisonDifferences?
        private var acceptedReview: Review?
        private var reviewFailure: Review.Failure?

        public init() {}

        @discardableResult
        public mutating func begin(_ pair: Pair?) -> Request? {
            guard let pair else { invalidate(); return nil }
            if activeRequest?.pair != pair {
                activeRequest = Request(pair: pair, generation: UUID())
            }
            accepted = nil
            acceptedReview = nil
            reviewFailure = nil
            return activeRequest
        }

        public func request(for pair: Pair) -> Request? {
            activeRequest?.pair == pair ? activeRequest : nil
        }

        public func result(for pair: Pair) -> PinkhaSourceComparisonDifferences? {
            activeRequest?.pair == pair ? accepted : nil
        }

        public func review(for pair: Pair) -> Review? {
            activeRequest?.pair == pair ? acceptedReview : nil
        }

        public func reviewError(for pair: Pair) -> Review.Failure? {
            activeRequest?.pair == pair ? reviewFailure : nil
        }

        @discardableResult
        public mutating func complete(_ request: Request, left: TorahTextDocument, right: TorahTextDocument) -> Bool {
            guard activeRequest == request else { return false }
            accepted = PinkhaSourceComparisonDifferences(left: left, right: right)
            acceptedReview = nil
            reviewFailure = nil
            if let accepted {
                do {
                    acceptedReview = try Review(pair: request.pair, comparison: accepted, left: left, right: right)
                } catch {
                    reviewFailure = .invalidDocumentPayload
                }
            }
            return true
        }

        public mutating func invalidate() {
            activeRequest = nil
            accepted = nil
            acceptedReview = nil
            reviewFailure = nil
        }
    }
}


extension PinkhaSourceComparisonDifferences {
    /// Review data is created by the original accepted-pair presentation. A
    /// retained review or row is not action authority: consumers must acquire
    /// the current presentation and validate both complete current pane DTOs.
    public struct Review: Sendable {
        public enum Side: Int, CaseIterable, Identifiable, Sendable {
            case first, second
            public var id: Int { rawValue }
        }
        public enum Direction: Equatable, Sendable { case previous, next }
        public enum Failure: Error, Equatable, Sendable {
            case changedPresentation, changedPair, changedDocument, missingRow, invalidDocumentPayload
        }

        public struct Row: Identifiable, Sendable {
            public let id: String
            public let loadedIndex: Int
            public let first: TorahTextSegment
            public let second: TorahTextSegment
            public let changes: PinkhaSourceComparisonTextDifferences

            public func segment(for side: Side) -> TorahTextSegment {
                side == .first ? first : second
            }
        }

        public let id: UUID
        public let pair: Pair
        public let comparison: PinkhaSourceComparisonDifferences
        public let rows: [Row]
        private let firstDocument: TorahTextDocument
        private let secondDocument: TorahTextDocument
        private let firstPayload: Data
        private let secondPayload: Data
        private let positions: [Data: Int]

        fileprivate init(pair: Pair, comparison: PinkhaSourceComparisonDifferences,
                         left: TorahTextDocument, right: TorahTextDocument) throws {
            id = UUID()
            self.pair = pair
            self.comparison = comparison
            firstDocument = left
            secondDocument = right
            firstPayload = try Self.payload(left)
            secondPayload = try Self.payload(right)
            var rows: [Row] = []
            if comparison.isAvailable {
                // The original initializer has already admitted the exact
                // ordered, unique pair. Reuse its actual changed refs and runs.
                for (index, segments) in zip(left.segments, right.segments).enumerated() {
                    guard let changes = comparison.textDifferences(at: segments.0.canonicalRef) else { continue }
                    rows.append(Row(id: "difference:" + Data(segments.0.canonicalRef.utf8).base64EncodedString(),
                                    loadedIndex: index, first: segments.0, second: segments.1, changes: changes))
                }
            }
            self.rows = rows
            positions = Dictionary(uniqueKeysWithValues:
                rows.enumerated().map { (Data($0.element.id.utf8), $0.offset) })
        }

        public func document(for side: Side) -> TorahTextDocument {
            side == .first ? firstDocument : secondDocument
        }

        /// Query folding affects display only. Canonical IDs and witnesses
        /// remain exact bytes. Unchanged passages never become difference rows.
        public func filteredRows(query: String, localeIdentifier: String) -> [Row] {
            let query = query.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !query.isEmpty else { return rows }
            let locale = Locale(identifier: localeIdentifier)
            return rows.filter { row in
                let fields: [String] = [row.first.canonicalRef, row.first.hebrewRef, row.second.hebrewRef,
                              row.first.text, row.second.text].compactMap { $0 }
                return fields.contains { field in
                    guard let range = field.range(of: query, options: [.caseInsensitive, .diacriticInsensitive],
                                                  range: nil, locale: locale) else { return false }
                    return range.lowerBound != range.upperBound
                }
            }
        }

        public func validate(pair: Pair, left: TorahTextDocument?, right: TorahTextDocument?) throws {
            guard self.pair == pair else { throw Failure.changedPair }
            guard let left, let right,
                  try Self.payload(left) == firstPayload,
                  try Self.payload(right) == secondPayload else { throw Failure.changedDocument }
        }

        public func validatedRow(_ id: String, pair: Pair,
                                 left: TorahTextDocument?, right: TorahTextDocument?) throws -> Row {
            try validate(pair: pair, left: left, right: right)
            guard let position = positions[Data(id.utf8)] else { throw Failure.missingRow }
            return rows[position]
        }

        private static func payload(_ document: TorahTextDocument) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode(document)
        }

        /// Immutable row membership with a local selection. This is display
        /// state, not permission to scroll or open an original reader.
        public struct Navigation: Sendable {
            public let id: UUID
            public let reviewID: UUID
            public let query: String
            public let localeIdentifier: String
            public let rows: [Row]
            public private(set) var selectedID: String?
            private let positions: [Data: Int]

            public init(review: Review, query: String, localeIdentifier: String, selectedID: String? = nil) {
                id = UUID()
                reviewID = review.id
                self.query = query
                self.localeIdentifier = localeIdentifier
                rows = review.filteredRows(query: query, localeIdentifier: localeIdentifier)
                positions = Dictionary(uniqueKeysWithValues:
                    rows.enumerated().map { (Data($0.element.id.utf8), $0.offset) })
                if let selectedID, let index = positions[Data(selectedID.utf8)] {
                    self.selectedID = rows[index].id
                } else {
                    self.selectedID = rows.first?.id
                }
            }

            public var position: Int? {
                selectedID.flatMap { positions[Data($0.utf8)] }.map { $0 + 1 }
            }
            public var selected: Row? {
                selectedID.flatMap { positions[Data($0.utf8)] }.map { rows[$0] }
            }

            @discardableResult
            public mutating func select(_ id: String) -> Bool {
                guard let index = positions[Data(id.utf8)] else { return false }
                selectedID = rows[index].id
                return true
            }

            public func moving(_ direction: Direction) -> Row? {
                guard !rows.isEmpty else { return nil }
                guard let selectedID, let index = positions[Data(selectedID.utf8)] else {
                    return direction == .next ? rows.first : rows.last
                }
                let step = direction == .next ? 1 : rows.count - 1
                return rows[(index + step) % rows.count]
            }
        }
    }
}
