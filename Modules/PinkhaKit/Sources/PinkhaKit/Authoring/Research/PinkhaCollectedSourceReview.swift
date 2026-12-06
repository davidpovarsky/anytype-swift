import Foundation
import TorahInspectorCore

/// A read-only projection of one already-retained capture. The caller supplies
/// the original authorized native read; this creates no provider read,
/// text-retention permission, replacement edition or persistent store.
public struct PinkhaCollectedSourceReview: Sendable {
    public struct Input: Hashable, Sendable {
        public let sourceID: UUID
        public let spaceID: String
        public let objectID: String
        public let sourceSnapshotID: UUID
        private let payload: Data

        public init(source: PinkhaCollectedSource, spaceID: String, objectID: String,
                    sourceSnapshotID: UUID) throws {
            guard !spaceID.isEmpty, !objectID.isEmpty else { throw PinkhaResearchError.invalidScope }
            guard source.excerpt != nil else { throw PinkhaResearchError.missingItem }
            // Validate the association without asking for a new edition read.
            // A legacy saved excerpt can remain readable when selection throws.
            _ = try TorahAssociationInspectorSelection.resolve(source.association)
            sourceID = source.id
            self.spaceID = spaceID
            self.objectID = objectID
            self.sourceSnapshotID = sourceSnapshotID
            payload = try Self.witness(source)
        }

        public func validateScope(spaceID: String, objectID: String) throws {
            guard self.spaceID.utf8.elementsEqual(spaceID.utf8),
                  self.objectID.utf8.elementsEqual(objectID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
        }

        /// Both the consumer's accepted snapshot and an actual native read must
        /// still contain the same unique capture, including all original fields.
        public func source(in sources: [PinkhaCollectedSource], spaceID: String,
                           objectID: String) throws -> PinkhaCollectedSource {
            try validateScope(spaceID: spaceID, objectID: objectID)
            let matching = sources.filter { $0.id == sourceID }
            guard matching.count == 1 else { throw PinkhaResearchError.missingItem }
            guard try Self.witness(matching[0]) == payload else { throw PinkhaResearchError.writeConflict }
            return matching[0]
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.sourceID == rhs.sourceID && lhs.sourceSnapshotID == rhs.sourceSnapshotID
                && lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.payload == rhs.payload
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(sourceID)
            hasher.combine(sourceSnapshotID)
            hasher.combine(Data(spaceID.utf8))
            hasher.combine(Data(objectID.utf8))
            hasher.combine(payload)
        }

        private static func witness(_ source: PinkhaCollectedSource) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            return try encoder.encode(source)
        }
    }

    public let input: Input
    public let source: PinkhaCollectedSource
    public let document: TorahTextDocument

    public init(input: Input, sources: [PinkhaCollectedSource], spaceID: String, objectID: String) throws {
        let source = try input.source(in: sources, spaceID: spaceID, objectID: objectID)
        guard let document = source.capturedDocument else { throw PinkhaResearchError.missingItem }
        self.input = input
        self.source = source
        // Reuse the original retained-text/edition projection used by comparison.
        // There is no InspectorRepository or provider call in this presentation.
        self.document = document
    }
}

/// Per-presentation lifetime. Retirement removes the retained text, so a late
/// native read cannot bring it back after cancellation or access invalidation.
public struct PinkhaCollectedSourceReviewLoadState {
    public struct Request: Hashable, Sendable {
        fileprivate let generation: UUID
        public let input: PinkhaCollectedSourceReview.Input
    }

    public private(set) var input: PinkhaCollectedSourceReview.Input?
    public private(set) var review: PinkhaCollectedSourceReview?
    public private(set) var error: (any Error)?
    public private(set) var isLoading = false
    private var activeRequest: Request?

    public init() {}

    @discardableResult
    public mutating func begin(_ input: PinkhaCollectedSourceReview.Input) -> Request {
        let request = Request(generation: UUID(), input: input)
        self.input = input
        activeRequest = request
        review = nil
        error = nil
        isLoading = true
        return request
    }

    @discardableResult
    public mutating func complete(_ request: Request, review: PinkhaCollectedSourceReview) -> Bool {
        guard activeRequest == request, input == request.input, review.input == request.input else { return false }
        self.review = review
        activeRequest = nil
        error = nil
        isLoading = false
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Request, error: (any Error)?) -> Bool {
        guard activeRequest == request, input == request.input else { return false }
        activeRequest = nil
        review = nil
        self.error = error
        isLoading = false
        return true
    }

    public mutating func discard(for input: PinkhaCollectedSourceReview.Input? = nil,
                                 error: (any Error)? = nil) {
        self.input = input
        activeRequest = nil
        review = nil
        self.error = error
        isLoading = false
    }
}
