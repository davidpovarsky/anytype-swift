import Foundation
import TorahInspectorCore

/// A transient view of original source links at the reviewed question's actual
/// document, block or semantic target. It creates no relationship or index.
public struct PinkhaResearchQuestionSources: Sendable {
    public struct Input: Hashable, Sendable {
        public let question: PinkhaOpenQuestion
        public let questionSnapshotID: UUID
        private let payload: Data

        public init(question: PinkhaOpenQuestion, questionSnapshotID: UUID) throws {
            guard !question.spaceID.isEmpty, !question.objectID.isEmpty, !question.blockID.isEmpty,
                  question.anchor == nil || question.anchor!.belongsTo(
                    spaceID: question.spaceID, objectID: question.objectID) else {
                throw PinkhaResearchError.invalidScope
            }
            self.question = question
            self.questionSnapshotID = questionSnapshotID
            payload = try PinkhaResearchQuestionSources.witness(question)
        }

        /// Both a native reread and the consumer's current accepted snapshot
        /// must still contain exactly the question the reader reviewed.
        public func validate(questions: [PinkhaOpenQuestion], spaceID: String, objectID: String) throws {
            guard question.spaceID.utf8.elementsEqual(spaceID.utf8),
                  question.objectID.utf8.elementsEqual(objectID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
            let matching = questions.filter { $0.id == question.id }
            guard matching.count == 1 else { throw PinkhaResearchError.missingItem }
            guard try PinkhaResearchQuestionSources.witness(matching[0]) == payload else {
                throw PinkhaResearchError.writeConflict
            }
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.questionSnapshotID == rhs.questionSnapshotID && lhs.payload == rhs.payload
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(questionSnapshotID)
            hasher.combine(payload)
        }
    }

    public enum Scope: Equatable, Sendable { case document, block, excerpt }

    public struct Row: Identifiable, Sendable {
        public struct ID: Hashable, Sendable {
            fileprivate let blockID: Data?
            fileprivate let itemID: Data

            fileprivate init(_ record: TorahStoredAssociationRecord) {
                blockID = record.blockId.map { Data($0.utf8) }
                itemID = Data(record.item.id.utf8)
            }
        }

        public let id: ID
        public let scope: Scope
        /// Keep the entire original record, including provenance and unknown
        /// fields. The formatter and original selection resolver own its meaning.
        public let record: TorahStoredAssociationRecord
        fileprivate let payload: Data

        fileprivate init(record: TorahStoredAssociationRecord, scope: Scope) throws {
            id = ID(record)
            self.scope = scope
            self.record = record
            payload = try PinkhaResearchQuestionSources.witness(record)
        }

        public func label(locale: Locale) -> String {
            TorahAssociationDisplayFormatter.label(for: record.item, locale: locale)
        }
    }

    /// The question generation and complete original record set remain bound to
    /// the existing citation review. The target contains original ordinals, not
    /// a deduplicated reference or the order in which the user selected rows.
    public struct CitationSelection: Sendable {
        public let questionInput: Input
        public let citationInput: PinkhaResearchCitationReview.Input
        public let target: PinkhaResearchCitationReview.Target

        fileprivate init(questionInput: Input, citationInput: PinkhaResearchCitationReview.Input,
                         ordinals: [Int]) {
            self.questionInput = questionInput
            self.citationInput = citationInput
            target = .rows(ordinals)
        }
    }

    public let input: Input
    public let rows: [Row]
    public let unavailableRecordCount: Int
    private let originalRecords: [TorahStoredAssociationRecord]

    public init(input: Input, records: [TorahStoredAssociationRecord]) {
        self.input = input
        originalRecords = records
        let question = input.question
        let scoped = records.filter {
            $0.spaceId.utf8.elementsEqual(question.spaceID.utf8)
                && $0.objectId.utf8.elementsEqual(question.objectID.utf8)
        }
        // IDs are unique at their original storage target, across all kinds.
        // Do not select the first occurrence of an ambiguous native payload.
        let counts = Dictionary(grouping: scoped, by: Row.ID.init).mapValues(\.count)
        var rows: [Row] = []
        var unavailable = 0
        for record in scoped where record.item.kind == .ref {
            do {
                let scope: Scope
                if let semantic = try TorahSemanticAnchorAssociation.decoding(record.item, location: record.location) {
                    guard semantic.anchor == question.anchor else { continue }
                    scope = .excerpt
                } else if let blockID = record.blockId {
                    guard !blockID.isEmpty else { throw PinkhaResearchError.invalidScope }
                    guard blockID.utf8.elementsEqual(question.blockID.utf8) else { continue }
                    scope = .block
                } else {
                    scope = .document
                }
                guard !record.item.id.isEmpty, !record.item.providerID.isEmpty,
                      counts[Row.ID(record)] == 1 else {
                    throw TorahAssociationRepositoryError.malformedCanonicalData
                }
                _ = try TorahAssociationInspectorSelection.resolve(record.item)
                rows.append(try Row(record: record, scope: scope))
            } catch {
                unavailable += 1
            }
        }
        self.rows = rows
        unavailableRecordCount = unavailable
    }

    /// Reuse the original full-record citation witness, including records that
    /// are unrelated to this question or unavailable in its visible projection.
    public func citationInput(scope: PinkhaResearchCitationReview.Scope) throws
        -> PinkhaResearchCitationReview.Input {
        guard scope.spaceID.utf8.elementsEqual(input.question.spaceID.utf8),
              scope.objectID.utf8.elementsEqual(input.question.objectID.utf8) else {
            throw PinkhaResearchCitationReview.Failure.invalidScope
        }
        return try .init(scope: scope, records: originalRecords)
    }

    /// Only the original eligible question-linked rows can become a Copy target.
    /// Their exact storage target and raw item ID select original occurrences.
    public func citationSelection(for selectedIDs: Set<Row.ID>,
                                  scope: PinkhaResearchCitationReview.Scope) throws -> CitationSelection {
        try Task.checkCancellation()
        guard !selectedIDs.isEmpty, selectedIDs.isSubset(of: Set(rows.map(\.id))) else {
            throw PinkhaResearchError.missingItem
        }
        let current = try citationInput(scope: scope)
        let ordinals = originalRecords.enumerated().compactMap { ordinal, record in
            selectedIDs.contains(Row.ID(record)) ? ordinal : nil
        }
        guard ordinals.count == selectedIDs.count else { throw PinkhaResearchError.missingItem }
        return CitationSelection(questionInput: input, citationInput: current, ordinals: ordinals)
    }

    /// Call after the original authorized question/source reread. Both accepted
    /// generations, the full question, hidden records and original order matter.
    public func validateCitationSelection(_ expected: CitationSelection,
                                         scope: PinkhaResearchCitationReview.Scope) throws
        -> PinkhaResearchCitationReview.Input {
        try Task.checkCancellation()
        guard input == expected.questionInput else { throw PinkhaResearchError.writeConflict }
        let current = try citationInput(scope: scope)
        guard current.matches(expected.citationInput) else { throw PinkhaResearchError.writeConflict }
        return current
    }

    /// Call on a fresh, authorized projection before navigation. A retained
    /// item ID is insufficient if its payload, target, edition or role changed.
    public func selection(for expected: Row) throws -> TorahInspectorSelection {
        guard let current = rows.first(where: { $0.id == expected.id }),
              current.payload == expected.payload else {
            throw PinkhaResearchError.missingItem
        }
        return try TorahAssociationInspectorSelection.resolve(current.record.item)
    }

    private static func witness<Value: Encodable>(_ value: Value) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }
}

/// Per-presentation lifetime, not a durable source cache. An unavailable read
/// cannot be represented as an accepted empty set or keep stale source rows.
public struct PinkhaResearchQuestionSourcesLoadState {
    public struct Request: Hashable, Sendable {
        fileprivate let generation: UUID
        public let input: PinkhaResearchQuestionSources.Input
    }

    public private(set) var input: PinkhaResearchQuestionSources.Input?
    public private(set) var projection: PinkhaResearchQuestionSources?
    public private(set) var error: (any Error)?
    public private(set) var isLoading = false
    private var activeRequest: Request?

    public init() {}

    @discardableResult
    public mutating func begin(_ input: PinkhaResearchQuestionSources.Input) -> Request {
        let request = Request(generation: UUID(), input: input)
        self.input = input
        activeRequest = request
        projection = nil
        error = nil
        isLoading = true
        return request
    }

    @discardableResult
    public mutating func complete(_ request: Request, projection: PinkhaResearchQuestionSources) -> Bool {
        guard activeRequest == request, input == request.input, projection.input == request.input else { return false }
        self.projection = projection
        activeRequest = nil
        error = nil
        isLoading = false
        return true
    }

    @discardableResult
    public mutating func fail(_ request: Request, error: (any Error)?) -> Bool {
        guard activeRequest == request, input == request.input else { return false }
        activeRequest = nil
        projection = nil
        self.error = error
        isLoading = false
        return true
    }

    public mutating func discard(for input: PinkhaResearchQuestionSources.Input? = nil,
                                 error: (any Error)? = nil) {
        self.input = input
        activeRequest = nil
        projection = nil
        self.error = error
        isLoading = false
    }
}
