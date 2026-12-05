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

        public init() {}

        @discardableResult
        public mutating func begin(_ pair: Pair?) -> Request? {
            guard let pair else { invalidate(); return nil }
            if activeRequest?.pair != pair {
                activeRequest = Request(pair: pair, generation: UUID())
            }
            accepted = nil
            return activeRequest
        }

        public func request(for pair: Pair) -> Request? {
            activeRequest?.pair == pair ? activeRequest : nil
        }

        public func result(for pair: Pair) -> PinkhaSourceComparisonDifferences? {
            activeRequest?.pair == pair ? accepted : nil
        }

        @discardableResult
        public mutating func complete(_ request: Request, left: TorahTextDocument, right: TorahTextDocument) -> Bool {
            guard activeRequest == request else { return false }
            accepted = PinkhaSourceComparisonDifferences(left: left, right: right)
            return true
        }

        public mutating func invalidate() {
            activeRequest = nil
            accepted = nil
        }
    }
}
