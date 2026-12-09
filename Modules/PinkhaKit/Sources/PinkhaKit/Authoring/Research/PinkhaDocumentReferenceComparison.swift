import Foundation
import TorahInspectorCore

/// Transient selection of two original document reference occurrences. This
/// reuses the canonical review witness and original comparison input carrier;
/// it never collects a source, retains provider text or writes an association.
public enum PinkhaDocumentReferenceComparison {
    public typealias Scope = PinkhaResearchCitationReview.Scope
    public typealias Input = PinkhaResearchCitationReview.Input
    public typealias Location = PinkhaResearchCitationReview.Location
    public enum Failure: Error, Sendable, Equatable { case unavailable, changed, chooseTwo, invalidReference }
    public enum Side: Sendable, Equatable { case first, second }

    /// Local chooser filtering only; the full Review and original Input remain
    /// the authority for selection, comparison and reader handoff.
    public enum LocationFilter: String, CaseIterable, Sendable {
        case all, document, block, semantic, invalidSemantic

        fileprivate func includes(_ location: Location) -> Bool {
            switch self {
            case .all: return true
            case .document: return location == .document
            case .block: return location == .block
            case .semantic: return location == .semantic
            case .invalidSemantic: return location == .invalidSemantic
            }
        }
    }

    public struct Row: Sendable, Identifiable {
        public let id: Int
        public let record: TorahStoredAssociationRecord
        public let location: Location
        public let source: PinkhaCollectedSource?
    }

    public struct Review: Sendable, Identifiable {
        public let id = UUID()
        public let input: Input
        public let rows: [Row]
        public let otherKindCount: Int
        public let reviewedAt: Date

        public init(input: Input, reviewedAt: Date = Date()) throws {
            self.input = input; self.reviewedAt = reviewedAt
            var rows: [Row] = []
            for (index, record) in input.records.enumerated() where record.item.kind == .ref {
                try Task.checkCancellation()
                let location: Location
                if TorahSemanticAnchorAssociation.hasReservedMetadata(record.item) {
                    location = (try? TorahSemanticAnchorAssociation.decoding(record.item,
                        location: record.location)) == nil ? .invalidSemantic : .semantic
                } else { location = record.blockId == nil ? .document : .block }
                // The original model requires a UUID and date. Here those are
                // presentation identity/time only, not a canonical capture event.
                // All original association/provenance bytes stay in record/item.
                let source: PinkhaCollectedSource?
                if location == .invalidSemantic { source = nil }
                else { source = try? PinkhaCollectedSource(association: record.item, collectedAt: reviewedAt) }
                rows.append(.init(id: index, record: record, location: location, source: source))
            }
            self.rows = rows
            otherKindCount = input.records.count - rows.count
        }

        /// An ordered view of the original occurrences, never a replacement
        /// Input or a new selection identity. All query terms must match one of
        /// the displayed label/provider/reference/block/recorded-edition fields.
        /// Opaque payload and unknown fields remain in the full action witness.
        public func filteredRows(query: String = "", location: LocationFilter = .all,
                                 locale: Locale = .current) -> [Row] {
            let terms = query.split(whereSeparator: { $0.isWhitespace }).map(String.init)
            guard location != .all || !terms.isEmpty else { return rows }
            return rows.filter { row in
                guard location.includes(row.location) else { return false }
                guard !terms.isEmpty else { return true }
                let fields = [
                    TorahAssociationDisplayFormatter.label(for: row.record.item, locale: locale),
                    row.record.item.providerID, row.record.item.canonicalKey,
                    row.record.blockId ?? "", row.source?.sourceContext?.editionID ?? ""
                ]
                return terms.allSatisfy { term in
                    fields.contains {
                        $0.range(of: term, options: [.caseInsensitive, .diacriticInsensitive],
                                 locale: locale) != nil
                    }
                }
            }
        }

        fileprivate func row(_ id: Int) throws -> Row {
            guard let row = rows.first(where: { $0.id == id }), row.source != nil else {
                throw Failure.invalidReference
            }
            return row
        }
    }

    public struct Pair: Sendable, Identifiable {
        public let id = UUID()
        public let input: Input
        public let first: Row
        public let second: Row
        public let sources: [PinkhaCollectedSource]

        fileprivate init(review: Review, first: Int, second: Int) throws {
            guard first != second else { throw Failure.chooseTwo }
            let a = try review.row(first), b = try review.row(second)
            guard let left = a.source, let right = b.source else { throw Failure.invalidReference }
            input = review.input; self.first = a; self.second = b
            sources = [left, right]
        }
    }

    public struct ReadRequest: Sendable {
        fileprivate let id = UUID()
        public let scope: Scope
    }
    public struct CompareRequest: Sendable {
        fileprivate let id = UUID()
        public let scope: Scope
        fileprivate let review: Review
        fileprivate let first: Int
        fileprivate let second: Int
    }
    public struct OpenRequest: Sendable {
        fileprivate let id = UUID()
        public let presentationID: UUID
        public let pair: Pair
        public let selection: TorahInspectorSelection
        public var scope: Scope { pair.input.scope }
    }

    /// Owns presentation admission only. The App supplies the actual authorized
    /// read and actual sheet dismissal; the original reader remains the router.
    public struct Presentation {
        public let id = UUID()
        public private(set) var isVisible = true
        public private(set) var review: Review?
        public private(set) var pair: Pair?
        public private(set) var firstID: Int?
        public private(set) var secondID: Int?
        public private(set) var error: (any Error)?
        public var isReading: Bool { readRequest != nil }
        public var isChecking: Bool { compareRequest != nil }
        public var awaitsReaderDismissal: Bool { openRequest != nil && !observedDismissal }
        public var isOpeningReader: Bool { openRequest != nil && observedDismissal }
        public var isClosed: Bool { !isVisible && openRequest == nil }
        private var readRequest: ReadRequest?
        private var compareRequest: CompareRequest?
        private var openRequest: OpenRequest?
        private var observedDismissal = false

        public init() {}

        public mutating func beginRead(scope: Scope) throws -> ReadRequest {
            guard isVisible else { throw Failure.unavailable }
            clear()
            let request = ReadRequest(scope: scope)
            readRequest = request
            return request
        }

        @discardableResult
        public mutating func completeRead(_ input: Input, for request: ReadRequest,
                                          currentScope: Scope, reviewedAt: Date = Date()) throws -> Bool {
            guard readRequest?.id == request.id, isVisible else { return false }
            guard request.scope == currentScope, input.scope == currentScope else { throw Failure.changed }
            review = try Review(input: input, reviewedAt: reviewedAt)
            readRequest = nil; error = nil
            return true
        }

        @discardableResult
        public mutating func failRead(_ error: any Error, for request: ReadRequest) -> Bool {
            guard readRequest?.id == request.id else { return false }
            clear(error: error); return true
        }

        public mutating func choose(_ side: Side, rowID: Int, reviewID: UUID, currentScope: Scope) throws {
            guard isVisible, !isReading, !isChecking, pair == nil, let review else { throw Failure.unavailable }
            guard review.id == reviewID, review.input.scope == currentScope else { throw Failure.changed }
            _ = try review.row(rowID)
            switch side {
            case .first: firstID = rowID
            case .second: secondID = rowID
            }
            error = nil
        }

        public mutating func beginCompare(reviewID: UUID, currentScope: Scope) throws -> CompareRequest {
            guard isVisible, !isReading, !isChecking, pair == nil, let review else { throw Failure.unavailable }
            guard review.id == reviewID, review.input.scope == currentScope else { throw Failure.changed }
            guard let firstID, let secondID, firstID != secondID else { throw Failure.chooseTwo }
            _ = try review.row(firstID); _ = try review.row(secondID)
            let request = CompareRequest(scope: currentScope, review: review, first: firstID, second: secondID)
            compareRequest = request; error = nil
            return request
        }

        @discardableResult
        public mutating func completeCompare(_ request: CompareRequest, current: Input,
                                             currentScope: Scope) throws -> Bool {
            guard compareRequest?.id == request.id, isVisible else { return false }
            guard request.scope == currentScope, current.scope == currentScope,
                  review?.id == request.review.id, firstID == request.first, secondID == request.second,
                  request.review.input.matches(current) else { throw Failure.changed }
            pair = try Pair(review: request.review, first: request.first, second: request.second)
            compareRequest = nil; error = nil
            return true
        }

        @discardableResult
        public mutating func failCompare(_ error: any Error, for request: CompareRequest) -> Bool {
            guard compareRequest?.id == request.id else { return false }
            clear(error: error); return true
        }

        /// Called only by the original comparison's fully validated reader
        /// action. Preserve its exact returned selection through real dismissal.
        public mutating func beginReaderOpen(_ selection: TorahInspectorSelection, pairID: UUID,
                                             currentScope: Scope) throws -> OpenRequest {
            guard isVisible, !isReading, !isChecking, openRequest == nil, let pair else {
                throw Failure.unavailable
            }
            guard pair.id == pairID, pair.input.scope == currentScope else { throw Failure.changed }
            let request = OpenRequest(presentationID: id, pair: pair, selection: selection)
            openRequest = request; observedDismissal = false
            return request
        }

        /// The real SwiftUI binding closes before onDismiss. An explicit reader
        /// request survives this boundary; ordinary interactive Close does not.
        public mutating func hide(_ presentationID: UUID) {
            guard presentationID == id else { return }
            isVisible = false; readRequest = nil; compareRequest = nil
            if openRequest == nil { clear() }
        }

        /// Only the actual matching sheet onDismiss may admit the fresh read.
        public mutating func didDismiss(_ presentationID: UUID, currentScope: Scope) throws -> OpenRequest? {
            guard presentationID == id, !isVisible, !observedDismissal else { return nil }
            guard let request = openRequest else { return nil }
            guard request.scope == currentScope else { throw Failure.changed }
            observedDismissal = true
            return request
        }

        /// Once-only final full canonical-record validation, followed in the App
        /// synchronously by the original owner check and original openSource.
        public mutating func readerSelection(for request: OpenRequest, current: Input,
                                              currentScope: Scope) throws -> TorahInspectorSelection {
            guard openRequest?.id == request.id, request.presentationID == id,
                  !isVisible, observedDismissal, pair?.id == request.pair.id else { throw Failure.unavailable }
            guard request.scope == currentScope, current.scope == currentScope,
                  request.pair.input.matches(current) else { throw Failure.changed }
            let selection = request.selection
            clear()
            return selection
        }

        public mutating func invalidate(currentScope: Scope?) {
            let expected = openRequest?.scope ?? compareRequest?.scope ?? readRequest?.scope ?? pair?.input.scope ?? review?.input.scope
            if let expected, expected != currentScope { clear(error: Failure.changed) }
        }

        public mutating func cancel(error: (any Error)? = nil) { clear(error: error) }
        public mutating func retire() { isVisible = false; clear() }

        private mutating func clear(error: (any Error)? = nil) {
            readRequest = nil; compareRequest = nil; openRequest = nil
            review = nil; pair = nil; firstID = nil; secondID = nil
            observedDismissal = false; self.error = error
        }
    }
}
