import Foundation

/// A transient review of the original canonical association records in one open
/// document. It neither persists a citation style nor queries a provider/index.
public enum PinkhaResearchCitationReview {
    public enum Failure: Error, Sendable, Equatable {
        case invalidScope, foreignRecord, changed, unavailable, emptyLabel
    }

    public struct Scope: Sendable, Hashable {
        public let spaceID: String
        public let objectID: String
        public let snapshotID: UUID

        public init(spaceID: String, objectID: String, snapshotID: UUID) throws {
            guard valid(spaceID), valid(objectID) else { throw Failure.invalidScope }
            self.spaceID = spaceID; self.objectID = objectID; self.snapshotID = snapshotID
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            exact(lhs.spaceID, rhs.spaceID) && exact(lhs.objectID, rhs.objectID)
                && lhs.snapshotID == rhs.snapshotID
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(Data(spaceID.utf8)); hasher.combine(Data(objectID.utf8))
            hasher.combine(snapshotID)
        }
    }

    public struct Input: Sendable {
        public let scope: Scope
        public let records: [TorahStoredAssociationRecord]
        private let recordBytes: Data

        public init(scope: Scope, records: [TorahStoredAssociationRecord]) throws {
            guard records.allSatisfy({
                exact($0.spaceId, scope.spaceID) && exact($0.objectId, scope.objectID)
            }) else { throw Failure.foreignRecord }
            self.scope = scope; self.records = records
            recordBytes = try Self.witness(records)
        }

        /// Full payload/order validation is confined to read and Copy boundaries.
        /// In particular, record IDs alone cannot authorize a retained label.
        public func matches(_ other: Self) -> Bool {
            scope == other.scope && records == other.records && recordBytes == other.recordBytes
        }

        private static func witness(_ records: [TorahStoredAssociationRecord]) throws -> Data {
            struct Record: Encodable {
                let value: TorahStoredAssociationRecord
                // Original Codable omits shadow known keys; include all public
                // unknown fields and exact Date bits in this transient witness.
                let recordUnknown: [String: TorahJSONValue]
                let itemUnknown: [String: TorahJSONValue]
                let createdBits: UInt64?
                let updatedBits: UInt64?
            }
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
            return try encoder.encode(records.map {
                Record(value: $0, recordUnknown: $0.unknownFields, itemUnknown: $0.item.unknownFields,
                    createdBits: $0.item.createdAt?.timeIntervalSinceReferenceDate.bitPattern,
                    updatedBits: $0.item.updatedAt?.timeIntervalSinceReferenceDate.bitPattern)
            })
        }
    }

    public enum Location: Sendable, Equatable {
        case document, block, semantic, invalidSemantic
    }

    public struct Row: Sendable, Identifiable {
        /// Original array position, scoped by Review.id. Repeated identities and
        /// canonically equivalent strings remain separate displayed occurrences.
        public let id: Int
        public let record: TorahStoredAssociationRecord
        public let label: String
        public let location: Location
    }

    public struct Review: Sendable, Identifiable {
        public let id = UUID()
        public let input: Input
        public let localeIdentifier: String
        public let style: TorahReferenceFormatStyle
        public let rows: [Row]
        public let otherKindCount: Int

        public init(input: Input, locale: Locale, style: TorahReferenceFormatStyle) throws {
            self.input = input; localeIdentifier = locale.identifier; self.style = style
            var values: [Row] = []
            for (ordinal, record) in input.records.enumerated() where record.item.kind == .ref {
                try Task.checkCancellation()
                let location: Location
                if TorahSemanticAnchorAssociation.hasReservedMetadata(record.item) {
                    if (try? TorahSemanticAnchorAssociation.decoding(record.item, location: record.location)) != nil {
                        location = .semantic
                    } else {
                        location = .invalidSemantic
                    }
                } else {
                    location = record.blockId == nil ? .document : .block
                }
                values.append(Row(id: ordinal, record: record,
                    label: TorahAssociationDisplayFormatter.label(for: record.item, locale: locale, style: style),
                    location: location))
            }
            rows = values
            otherKindCount = input.records.count - values.count
        }

        fileprivate func text(for target: Target) throws -> String {
            let labels: [String]
            switch target {
            case .all: labels = rows.map(\.label)
            case .row(let id):
                guard let row = rows.first(where: { $0.id == id }) else { throw Failure.changed }
                labels = [row.label]
            case .rows(let ids):
                // Values are occurrence ordinals inside this Review, not
                // canonical source identities or the user's tap order.
                let requested = Set(ids)
                guard requested.count == ids.count else { throw Failure.changed }
                let selected = rows.filter { requested.contains($0.id) }
                guard selected.count == requested.count else { throw Failure.changed }
                labels = selected.map(\.label)
            }
            guard !labels.isEmpty, labels.allSatisfy({ $0.contains { !$0.isWhitespace } }) else {
                throw Failure.emptyLabel
            }
            // An explicit presentation choice, never rewriting stored labels.
            return labels.joined(separator: "\n")
        }
    }

    public enum Target: Sendable, Equatable {
        case all, row(Int)
        /// An explicit set of original occurrence ordinals, scoped by the
        /// CopyRequest's Review UUID. Duplicate or unknown ordinals are refused.
        case rows([Int])
    }

    public struct ReadRequest: Sendable {
        fileprivate let id = UUID()
        public let scope: Scope
        public let localeIdentifier: String
        public let style: TorahReferenceFormatStyle
    }

    public struct CopyRequest: Sendable {
        fileprivate let id = UUID()
        public let reviewID: UUID
        public let scope: Scope
        public let target: Target
        fileprivate let expected: Review
    }

    /// The actual UI owns this state; it supplies original authorized reads and
    /// performs the original synchronous clipboard call only after copyText().
    public struct Presentation {
        public private(set) var review: Review?
        public private(set) var error: (any Error)?
        public private(set) var copiedCount: Int?
        public var isLoading: Bool { readRequest != nil }
        public var isCopying: Bool { copyRequest != nil }
        private var readRequest: ReadRequest?
        private var copyRequest: CopyRequest?

        public init() {}

        public mutating func beginRead(scope: Scope, locale: Locale,
                                       style: TorahReferenceFormatStyle) -> ReadRequest {
            discard()
            let request = ReadRequest(scope: scope, localeIdentifier: locale.identifier, style: style)
            readRequest = request
            return request
        }

        @discardableResult
        public mutating func completeRead(_ records: [TorahStoredAssociationRecord],
                                          for request: ReadRequest, currentScope: Scope) throws -> Bool {
            guard readRequest?.id == request.id else { return false }
            guard request.scope == currentScope else { throw Failure.changed }
            let input = try Input(scope: request.scope, records: records)
            review = try Review(input: input, locale: Locale(identifier: request.localeIdentifier), style: request.style)
            readRequest = nil; error = nil
            return true
        }

        @discardableResult
        public mutating func failRead(_ error: any Error, for request: ReadRequest) -> Bool {
            guard readRequest?.id == request.id else { return false }
            discard(error: error)
            return true
        }

        public mutating func reformat(style: TorahReferenceFormatStyle, locale: Locale,
                                      currentScope: Scope) throws {
            guard !isLoading, !isCopying, let review else { throw Failure.unavailable }
            guard review.input.scope == currentScope else { throw Failure.changed }
            self.review = try Review(input: review.input, locale: locale, style: style)
            copiedCount = nil; error = nil
        }

        public mutating func beginCopy(_ target: Target, reviewID: UUID, currentScope: Scope,
                                      locale: Locale, style: TorahReferenceFormatStyle) throws -> CopyRequest {
            guard !isLoading, !isCopying, let review else { throw Failure.unavailable }
            guard review.id == reviewID, review.input.scope == currentScope,
                  exact(review.localeIdentifier, locale.identifier), review.style == style else { throw Failure.changed }
            _ = try review.text(for: target)
            let request = CopyRequest(reviewID: review.id, scope: review.input.scope, target: target, expected: review)
            copyRequest = request; copiedCount = nil; error = nil
            return request
        }

        /// Call immediately after a fresh, original authorized record read.
        /// This is deliberately a full witness check, not a presentation token.
        public func copyText(for request: CopyRequest, current: Input, locale: Locale,
                             style: TorahReferenceFormatStyle) throws -> String {
            guard copyRequest?.id == request.id, let review, review.id == request.reviewID,
                  request.expected.id == review.id, current.matches(request.expected.input),
                  exact(review.localeIdentifier, locale.identifier), review.style == style else { throw Failure.changed }
            return try review.text(for: request.target)
        }

        /// Only the original synchronous clipboard invocation returning permits
        /// this feedback. It is not an OS readback or a persistent-write ACK.
        @discardableResult
        public mutating func completeCopy(_ request: CopyRequest) -> Bool {
            guard copyRequest?.id == request.id, review?.id == request.reviewID else { return false }
            switch request.target {
            case .all: copiedCount = request.expected.rows.count
            case .row: copiedCount = 1
            case .rows(let ids): copiedCount = ids.count
            }
            copyRequest = nil
            return true
        }

        @discardableResult
        public mutating func failCopy(_ error: any Error, for request: CopyRequest) -> Bool {
            guard copyRequest?.id == request.id else { return false }
            discard(error: error)
            return true
        }

        public mutating func discard(error: (any Error)? = nil) {
            readRequest = nil; copyRequest = nil; review = nil; copiedCount = nil; self.error = error
        }
    }

    private static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    private static func valid(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 1_024 && !value.contains("\0")
    }
}
