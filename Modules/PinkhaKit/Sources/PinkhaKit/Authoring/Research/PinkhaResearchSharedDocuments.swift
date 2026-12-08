import Foundation
import TorahInspectorCore

/// A read-only intersection of two separately authorized original link snapshots.
/// It is presentation data, not an index, an atomic read or a completeness claim.
public struct PinkhaResearchSharedDocuments: Sendable {
    public enum Side: Int, CaseIterable, Identifiable, Sendable {
        case first, second
        public var id: Int { rawValue }
    }

    public enum Failure: Error, Equatable, Sendable {
        case chooseDifferentSources
        case changedSource
        case invalidReturnedRecord
        case changedRelationship
    }

    public struct Input: Equatable, Sendable {
        public let spaceID: String
        public let objectID: String
        public let sourceSnapshotID: UUID
        public let first: PinkhaCollectedSource
        public let second: PinkhaCollectedSource
        private let firstSelection: TorahInspectorSelection
        private let secondSelection: TorahInspectorSelection
        private let firstPayload: Data
        private let secondPayload: Data

        public init(first: PinkhaCollectedSource, second: PinkhaCollectedSource,
                    spaceID: String, objectID: String, sourceSnapshotID: UUID) throws {
            guard !spaceID.isEmpty, !objectID.isEmpty else { throw PinkhaResearchError.invalidScope }
            let firstSelection = try TorahAssociationInspectorSelection.resolve(first.association)
            let secondSelection = try TorahAssociationInspectorSelection.resolve(second.association)
            guard !firstSelection.providerID.isEmpty, !secondSelection.providerID.isEmpty,
                  !firstSelection.relationshipRef.isEmpty, !secondSelection.relationshipRef.isEmpty else {
                throw PinkhaResearchError.invalidSource
            }
            // T5 queries canonical provider/reference identity, independently of
            // a retained edition. Two captures of that same source are one query.
            guard first.id != second.id,
                  !Self.exact(firstSelection.providerID, secondSelection.providerID)
                    || !Self.exact(firstSelection.relationshipRef, secondSelection.relationshipRef) else {
                throw Failure.chooseDifferentSources
            }
            self.spaceID = spaceID
            self.objectID = objectID
            self.sourceSnapshotID = sourceSnapshotID
            self.first = first
            self.second = second
            self.firstSelection = firstSelection
            self.secondSelection = secondSelection
            firstPayload = try Self.payload(first)
            secondPayload = try Self.payload(second)
        }

        public func source(for side: Side) -> PinkhaCollectedSource { side == .first ? first : second }
        public func selection(for side: Side) -> TorahInspectorSelection {
            side == .first ? firstSelection : secondSelection
        }

        public func validateScope(spaceID: String, objectID: String) throws {
            guard Self.exact(self.spaceID, spaceID), Self.exact(self.objectID, objectID) else {
                throw PinkhaResearchError.invalidScope
            }
        }

        /// Full capture payloads are checked on explicit reads/actions, never
        /// reconstructed from labels or compared using normalized String equality.
        public func validateSources(_ sources: [PinkhaCollectedSource],
                                    spaceID: String, objectID: String) throws {
            try validateScope(spaceID: spaceID, objectID: objectID)
            for side in Side.allCases {
                let selected = source(for: side)
                let current = sources.filter { $0.id == selected.id }
                guard current.count == 1, let value = current.first,
                      try Self.payload(value) == (side == .first ? firstPayload : secondPayload) else {
                    throw Failure.changedSource
                }
            }
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.sourceSnapshotID == rhs.sourceSnapshotID
                && Self.exact(lhs.spaceID, rhs.spaceID)
                && Self.exact(lhs.objectID, rhs.objectID)
                && lhs.firstPayload == rhs.firstPayload && lhs.secondPayload == rhs.secondPayload
        }

        private static func payload(_ source: PinkhaCollectedSource) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode(source)
        }

        private static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    }

    public struct Match: Identifiable, Sendable {
        public let id: String
        public let spaceID: String
        public let objectID: String
        public let first: [TorahRelatedDocument]
        public let second: [TorahRelatedDocument]

        public func records(for side: Side) -> [TorahRelatedDocument] { side == .first ? first : second }
    }

    public let input: Input
    public let firstSnapshot: TorahRelatedDocumentsSnapshot
    public let secondSnapshot: TorahRelatedDocumentsSnapshot
    public let matches: [Match]

    public init(input: Input, first: TorahRelatedDocumentsSnapshot,
                second: TorahRelatedDocumentsSnapshot) throws {
        try Self.validate(first, input: input, side: .first)
        try Self.validate(second, input: input, side: .second)
        self.input = input
        firstSnapshot = first
        secondSnapshot = second
        let left = Self.groups(first.documents)
        let right = Self.groups(second.documents)
        matches = left.compactMap { key, records -> Match? in
            guard let other = right[key], let original = records.first else { return nil }
            // Base64 has no colon; the pair is unambiguous and preserves bytes.
            let id = Data(original.spaceID.utf8).base64EncodedString()
                + ":" + Data(original.objectID.utf8).base64EncodedString()
            return Match(id: id, spaceID: original.spaceID, objectID: original.objectID,
                         first: records, second: other)
        }.sorted {
            let a = $0.first.first?.title ?? ""
            let b = $1.first.first?.title ?? ""
            let order = a.compare(b, options: [.caseInsensitive, .diacriticInsensitive, .numeric])
            if order != .orderedSame { return order == .orderedAscending }
            return $0.objectID.utf8.lexicographicallyPrecedes($1.objectID.utf8)
        }
    }

    public static func validate(_ snapshot: TorahRelatedDocumentsSnapshot, input: Input, side: Side) throws {
        let reference = input.selection(for: side).relationshipRef
        for document in snapshot.documents {
            guard document.spaceID.utf8.elementsEqual(input.spaceID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
            guard !document.id.isEmpty, !document.objectID.isEmpty,
                  document.sourceReference.utf8.elementsEqual(reference.utf8) else {
                throw Failure.invalidReturnedRecord
            }
        }
    }

    /// The UI asks again against freshly read snapshots before invoking the
    /// original openDocument route. An unlinked or retargeted record cannot pass.
    public func validatedTarget(_ expected: TorahRelatedDocument, side: Side) throws -> TorahRelatedDocument {
        let witness = RecordIdentity(expected)
        for match in matches where match.objectID.utf8.elementsEqual(expected.objectID.utf8) {
            if let original = match.records(for: side).first(where: { RecordIdentity($0) == witness }) {
                return original
            }
        }
        throw Failure.changedRelationship
    }

    private static func groups(_ documents: [TorahRelatedDocument]) -> [Data: [TorahRelatedDocument]] {
        var groups: [Data: [TorahRelatedDocument]] = [:]
        var seen = Set<RecordIdentity>()
        for document in documents where seen.insert(RecordIdentity(document)).inserted {
            groups[Data(document.objectID.utf8), default: []].append(document)
        }
        return groups
    }

    /// Includes every original public field. Only byte-identical duplicate rows
    /// collapse; document, note and block targets retain their actual records.
    private struct RecordIdentity: Hashable {
        let strings: [Data?]
        let kind: TorahRelatedDocumentKind
        let updatedAtBits: UInt64?
        let canUnlink: Bool

        init(_ value: TorahRelatedDocument) {
            strings = [value.id, value.spaceID, value.objectID, value.title, value.snippet,
                       value.sourceReference, value.blockID, value.typeID, value.iconEmoji,
                       value.iconName, value.iconImageID].map { $0.map { Data($0.utf8) } }
            kind = value.kind
            updatedAtBits = value.updatedAt.map { $0.timeIntervalSinceReferenceDate.bitPattern }
            canUnlink = value.canUnlink
        }
    }
}

/// Both sides retain their own original coverage, limitations and failure.
/// Any lifetime barrier retires the entire pair before late callbacks can run.
public struct PinkhaResearchSharedDocumentsLoadState {
    public struct Request: Equatable, Sendable {
        fileprivate let id = UUID()
        fileprivate let input: PinkhaResearchSharedDocuments.Input
        fileprivate let first: PinkhaResearchRelatedLoadState.Request
        fileprivate let second: PinkhaResearchRelatedLoadState.Request
    }


    /// A single explicitly retried side. The other side remains its original
    /// independently read snapshot; this token grants no native read authority.
    public struct RetryRequest: Equatable, Sendable {
        fileprivate let id = UUID()
        fileprivate let input: PinkhaResearchSharedDocuments.Input
        public let side: PinkhaResearchSharedDocuments.Side
        fileprivate let request: PinkhaResearchRelatedLoadState.Request
    }

    public private(set) var input: PinkhaResearchSharedDocuments.Input?
    public private(set) var review: PinkhaResearchSharedDocuments?
    public private(set) var error: Error?
    private var first = PinkhaResearchRelatedLoadState()
    private var second = PinkhaResearchRelatedLoadState()
    private var request: Request?
    private var retryRequest: RetryRequest?

    public init() {}
    public var isLoading: Bool { first.isLoading || second.isLoading }

    public func snapshot(for side: PinkhaResearchSharedDocuments.Side) -> TorahRelatedDocumentsSnapshot? {
        side == .first ? first.snapshot : second.snapshot
    }

    public func failure(for side: PinkhaResearchSharedDocuments.Side) -> Error? {
        side == .first ? first.error : second.error
    }

    public func isLoading(_ side: PinkhaResearchSharedDocuments.Side) -> Bool {
        side == .first ? first.isLoading : second.isLoading
    }

    public mutating func begin(_ input: PinkhaResearchSharedDocuments.Input) -> Request {
        discard()
        self.input = input
        func identity(_ side: PinkhaResearchSharedDocuments.Side) -> PinkhaResearchRelatedLoadState.Identity {
            .init(spaceID: input.spaceID, objectID: input.objectID,
                  captureID: input.source(for: side).id, selection: input.selection(for: side))
        }
        let value = Request(input: input, first: first.begin(for: identity(.first)),
                            second: second.begin(for: identity(.second)))
        request = value
        return value
    }

    public func isCurrent(_ request: Request) -> Bool { self.request == request && input == request.input }

    @discardableResult
    public mutating func complete(_ snapshot: TorahRelatedDocumentsSnapshot,
                                 side: PinkhaResearchSharedDocuments.Side, for request: Request) throws -> Bool {
        guard isCurrent(request), isLoading(side) else { return false }
        do {
            try PinkhaResearchSharedDocuments.validate(snapshot, input: request.input, side: side)
            if side == .first { _ = try first.complete(snapshot, for: request.first) }
            else { _ = try second.complete(snapshot, for: request.second) }
            try finishIfTerminal()
            return true
        } catch {
            if side == .first { first.fail(error, for: request.first) }
            else { second.fail(error, for: request.second) }
            review = nil
            if !isLoading { self.request = nil }
            throw error
        }
    }

    @discardableResult
    public mutating func fail(_ failure: Error, side: PinkhaResearchSharedDocuments.Side,
                              for request: Request) -> Bool {
        guard isCurrent(request), isLoading(side) else { return false }
        if failure is CancellationError {
            discard()
        } else if failure is TorahRelatedDocumentsAccessError {
            discard(error: failure)
        } else {
            if side == .first { first.fail(failure, for: request.first) }
            else { second.fail(failure, for: request.second) }
            review = nil
            if !isLoading { self.request = nil }
        }
        return true
    }

    @discardableResult
    public mutating func cancel(_ request: Request) -> Bool {
        guard isCurrent(request) else { return false }
        discard()
        return true
    }

    public func canRetry(_ side: PinkhaResearchSharedDocuments.Side) -> Bool {
        input != nil && !isLoading && request == nil && retryRequest == nil
            && review == nil && failure(for: side) != nil && snapshot(for: side) == nil
    }

    /// The App reuses the original authorized read for this side, including
    /// validation of BOTH complete captures before and after the provider call.
    /// Only a failed terminal side can restart; a successful side is untouched.
    public mutating func beginRetry(_ side: PinkhaResearchSharedDocuments.Side,
                                    input expected: PinkhaResearchSharedDocuments.Input) -> RetryRequest? {
        guard input == expected, canRetry(side) else { return nil }
        let identity = PinkhaResearchRelatedLoadState.Identity(
            spaceID: expected.spaceID, objectID: expected.objectID,
            captureID: expected.source(for: side).id, selection: expected.selection(for: side))
        let child: PinkhaResearchRelatedLoadState.Request
        if side == .first { child = first.begin(for: identity) }
        else { child = second.begin(for: identity) }
        let value = RetryRequest(input: expected, side: side, request: child)
        retryRequest = value
        return value
    }

    public func isCurrent(_ request: RetryRequest) -> Bool {
        retryRequest == request && input == request.input
    }

    @discardableResult
    public mutating func complete(_ snapshot: TorahRelatedDocumentsSnapshot,
                                  for request: RetryRequest) throws -> Bool {
        guard isCurrent(request), isLoading(request.side) else { return false }
        do {
            try PinkhaResearchSharedDocuments.validate(snapshot, input: request.input, side: request.side)
            if request.side == .first { _ = try first.complete(snapshot, for: request.request) }
            else { _ = try second.complete(snapshot, for: request.request) }
            try finishIfTerminal()
            retryRequest = nil
            return true
        } catch {
            if request.side == .first { first.fail(error, for: request.request) }
            else { second.fail(error, for: request.request) }
            review = nil
            retryRequest = nil
            throw error
        }
    }

    @discardableResult
    public mutating func fail(_ failure: Error, for request: RetryRequest) -> Bool {
        guard isCurrent(request), isLoading(request.side) else { return false }
        if failure is CancellationError {
            discard()
        } else if failure is TorahRelatedDocumentsAccessError {
            discard(error: failure)
        } else {
            if request.side == .first { first.fail(failure, for: request.request) }
            else { second.fail(failure, for: request.request) }
            review = nil
            retryRequest = nil
        }
        return true
    }

    @discardableResult
    public mutating func cancel(_ request: RetryRequest) -> Bool {
        guard isCurrent(request) else { return false }
        discard()
        return true
    }

    public mutating func discard(error: Error? = nil) {
        request = nil
        retryRequest = nil
        input = nil
        review = nil
        self.error = error
        first.discard()
        second.discard()
    }

    private mutating func finishIfTerminal() throws {
        guard !isLoading else { return }
        if let input, let left = first.snapshot, let right = second.snapshot {
            review = try .init(input: input, first: left, second: right)
        }
        request = nil
    }
}
