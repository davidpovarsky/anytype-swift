import Foundation
import TorahInspectorCore

/// Current-document questions linked to the original collected group. Group
/// membership is the existing basket rule; canonical relationships are resolved
/// by SourceQuestions. This creates neither a topic record nor a global index.
public struct PinkhaResearchTopicQuestions: Sendable {
    public struct Input: Equatable, Sendable {
        public let groupInput: PinkhaResearchTopicDocuments.Input
        private let questionInput: PinkhaResearchSourceQuestions.Input
        private let captureBytes: Data
        private let questionBytes: Data

        public var spaceID: String { groupInput.spaceID }
        public var objectID: String { groupInput.objectID }
        public var group: String { groupInput.group }
        public var sourceSnapshotID: UUID { groupInput.sourceSnapshotID }
        public var questionSnapshotID: UUID { questionInput.questionSnapshotID }
        public var sources: [PinkhaCollectedSource] { groupInput.sources }
        public var questions: [PinkhaOpenQuestion] { questionInput.questions }

        public init(sources: [PinkhaCollectedSource], questions: [PinkhaOpenQuestion],
                    group: String, spaceID: String, objectID: String,
                    sourceSnapshotID: UUID, questionSnapshotID: UUID) throws {
            let groupInput = try PinkhaResearchTopicDocuments.Input(sources: sources, group: group,
                spaceID: spaceID, objectID: objectID, sourceSnapshotID: sourceSnapshotID)
            // The original group input rejects an empty or ambiguous capture set.
            let questionInput = try PinkhaResearchSourceQuestions.Input(
                source: groupInput.sources[0], questions: questions, spaceID: spaceID,
                objectID: objectID, questionSnapshotID: questionSnapshotID)
            self.groupInput = groupInput
            self.questionInput = questionInput
            captureBytes = try Self.captureWitness(groupInput.sources)
            questionBytes = try Self.questionWitness(questions)
        }

        /// Cheap presentation guard only. The original model retires these
        /// generations before changing either private accepted array.
        public func validatePresentationSnapshot(spaceID: String, objectID: String, group: String,
                                                 sourceSnapshotID: UUID?, questionSnapshotID: UUID?) throws {
            try groupInput.validateScope(spaceID: spaceID, objectID: objectID, group: group)
            guard sourceSnapshotID == self.sourceSnapshotID else { throw PinkhaResearchError.missingItem }
            try questionInput.validatePresentationSnapshot(spaceID: spaceID, objectID: objectID,
                                                           questionSnapshotID: questionSnapshotID)
        }

        /// Full original payloads and membership/order are checked around every
        /// authorized native read and again before a retained row can be used.
        public func validate(sources: [PinkhaCollectedSource], questions: [PinkhaOpenQuestion],
                             spaceID: String, objectID: String, group: String) throws {
            try groupInput.validateSources(sources, spaceID: spaceID, objectID: objectID, group: group)
            try questionInput.validate(sources: sources, questions: questions,
                                       spaceID: spaceID, objectID: objectID)
            let selected = PinkhaResearchBoardProjection.sources(inTopic: group, from: sources)
            guard try Self.captureWitness(selected) == captureBytes,
                  try Self.questionWitness(questions) == questionBytes else {
                throw PinkhaResearchError.writeConflict
            }
        }

        public func sourceInput(for sourceID: UUID) throws -> PinkhaResearchSourceQuestions.Input {
            guard let source = groupInput.source(for: sourceID) else { throw PinkhaResearchError.missingItem }
            return try questionInput.retargeted(to: source)
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.groupInput == rhs.groupInput && lhs.questionInput == rhs.questionInput
                && lhs.captureBytes == rhs.captureBytes && lhs.questionBytes == rhs.questionBytes
        }

        private static func captureWitness(_ sources: [PinkhaCollectedSource]) throws -> Data {
            struct Capture: Encodable {
                let value: PinkhaCollectedSource
                let itemUnknown: [String: TorahJSONValue]
                let createdBits: UInt64?
                let updatedBits: UInt64?
                let collectedBits: UInt64
                let retrievedBits: UInt64?
            }
            return try encode(sources.map {
                Capture(value: $0, itemUnknown: $0.association.unknownFields,
                    createdBits: $0.association.createdAt?.timeIntervalSinceReferenceDate.bitPattern,
                    updatedBits: $0.association.updatedAt?.timeIntervalSinceReferenceDate.bitPattern,
                    collectedBits: $0.collectedAt.timeIntervalSinceReferenceDate.bitPattern,
                    retrievedBits: $0.excerpt?.retrievedAt.timeIntervalSinceReferenceDate.bitPattern)
            })
        }

        private static func questionWitness(_ questions: [PinkhaOpenQuestion]) throws -> Data {
            struct Question: Encodable {
                let value: PinkhaOpenQuestion
                let createdBits: UInt64
                let updatedBits: UInt64
            }
            return try encode(questions.map {
                Question(value: $0, createdBits: $0.createdAt.timeIntervalSinceReferenceDate.bitPattern,
                    updatedBits: $0.updatedAt.timeIntervalSinceReferenceDate.bitPattern)
            })
        }

        private static func encode<Value: Encodable>(_ value: Value) throws -> Data {
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
            return try encoder.encode(value)
        }
    }

    public struct Match: Sendable, Equatable, Identifiable {
        public var id: UUID { sourceID }
        public let sourceID: UUID
        public let sourceOrdinal: Int
        public let scopes: [PinkhaResearchSourceQuestions.Scope]
    }

    public struct Coverage: Sendable, Identifiable {
        public var id: UUID { sourceID }
        public let sourceID: UUID
        public let sourceOrdinal: Int
        public let questionCount: Int
        /// Per capture, following the original resolver. The same invalid
        /// canonical record can be counted for several retained editions.
        public let unavailableRecordCount: Int
    }

    public struct Row: Sendable, Identifiable {
        public var id: UUID { question.id }
        public let question: PinkhaOpenQuestion
        public let matches: [Match]
        fileprivate let input: Input
        fileprivate let records: PinkhaResearchCitationReview.Input
    }

    /// A filtered question selection with the complete original group authority.
    /// Captures and editions remain separate witnesses even when they support
    /// the same question. This request alone does not authorize presentation.
    public struct StudyRequest: Sendable {
        public let input: Input
        public let questionIDs: [UUID]
        public let startingQuestionID: UUID
        fileprivate let allRows: [Row]
        fileprivate let coverage: [Coverage]
    }

    public let id = UUID()
    public let input: Input
    public let rows: [Row]
    public let coverage: [Coverage]
    private let records: PinkhaResearchCitationReview.Input

    public init(input: Input, records: [TorahStoredAssociationRecord]) throws {
        try Task.checkCancellation()
        self.input = input
        // Reuse the existing full ordered-record witness, including shadow
        // unknown fields and exact Date bits. Foreign-document data is refused.
        let proof = try PinkhaResearchCitationReview.Input(
            scope: .init(spaceID: input.spaceID, objectID: input.objectID,
                         snapshotID: input.questionSnapshotID), records: records)
        self.records = proof
        var matches: [UUID: [Match]] = [:]
        var coverage: [Coverage] = []
        // Prepare the accepted questions, all-kind collision counts and reference
        // buckets once. Each original capture still validates its own Input and
        // receives distinct coverage, UUID, ordinal and edition provenance.
        var batch = PinkhaResearchSourceQuestions.Batch(
            input: try input.sourceInput(for: input.sources[0].id), records: records)
        for (ordinal, source) in input.sources.enumerated() {
            try Task.checkCancellation()
            let resolved = try batch.projection(input: input.sourceInput(for: source.id))
            coverage.append(Coverage(sourceID: source.id, sourceOrdinal: ordinal, questionCount: resolved.rows.count,
                                     unavailableRecordCount: resolved.unavailableRecordCount))
            for row in resolved.rows {
                matches[row.id, default: []].append(Match(sourceID: source.id, sourceOrdinal: ordinal, scopes: row.scopes))
            }
        }
        try Task.checkCancellation()
        self.coverage = coverage
        rows = input.questions.compactMap { question in
            guard let provenance = matches[question.id], !provenance.isEmpty else { return nil }
            return Row(question: question, matches: provenance, input: input, records: proof)
        }
    }

    /// Local presentation filters reuse the original board's question matching.
    /// Each returned row is the original token with its full input and canonical
    /// witness. A capture facet never trims the row's other matching captures.
    public func filteredRows(query: String = "", questionKind: PinkhaQuestionKind? = nil,
                             includesResolved: Bool = true, sourceID: UUID? = nil) -> [Row] {
        let matching = PinkhaResearchBoardProjection(
            spaceID: input.spaceID, sources: [], questions: rows.map(\.question), related: nil,
            query: query, includesResolved: includesResolved, questionKind: questionKind)
        let questionIDs = Set(matching.questions.map(\.id))
        return rows.filter { row in
            questionIDs.contains(row.id)
                && (sourceID.map { selected in row.matches.contains { $0.sourceID == selected } } ?? true)
        }
    }

    /// Capture the current local list in its original order, including the exact
    /// capture facet. The original authorized supplier must be read again before
    /// this selection can enter the existing QuestionStudy working set.
    public func prepareStudy(query: String = "", questionKind: PinkhaQuestionKind? = nil,
                             includesResolved: Bool = true, sourceID: UUID? = nil,
                             startingAt questionID: UUID? = nil) throws -> StudyRequest {
        try Task.checkCancellation()
        let selected = filteredRows(query: query, questionKind: questionKind,
                                    includesResolved: includesResolved, sourceID: sourceID)
        guard let first = selected.first else { throw PinkhaResearchError.missingItem }
        let startingID = questionID ?? first.id
        guard selected.contains(where: { $0.id == startingID }) else {
            throw PinkhaResearchError.missingItem
        }
        return StudyRequest(input: input, questionIDs: selected.map(\.id),
                            startingQuestionID: startingID, allRows: rows, coverage: coverage)
    }

    /// Resolve on the fresh authorized projection. Compare the complete ordered
    /// canonical witness once, then every unfiltered row, match and coverage entry.
    /// A visible subset never narrows admission to only its displayed questions.
    public func study(for request: StudyRequest) throws -> PinkhaResearchQuestionStudy {
        try Task.checkCancellation()
        guard input == request.input, let expectedFirst = request.allRows.first,
              records.matches(expectedFirst.records), rows.count == request.allRows.count,
              coverage.count == request.coverage.count,
              zip(rows, request.allRows).allSatisfy({ current, expected in
                  current.id == expected.id && current.matches == expected.matches
              }),
              zip(coverage, request.coverage).allSatisfy({ current, expected in
                  current.sourceID == expected.sourceID && current.sourceOrdinal == expected.sourceOrdinal
                      && current.questionCount == expected.questionCount
                      && current.unavailableRecordCount == expected.unavailableRecordCount
              }) else { throw PinkhaResearchError.missingItem }
        let selectedIDs = Set(request.questionIDs)
        let questions = rows.filter { selectedIDs.contains($0.id) }.map(\.question)
        guard questions.map(\.id) == request.questionIDs else {
            throw PinkhaResearchError.missingItem
        }
        let study = try PinkhaResearchQuestionStudy(questions: questions, spaceID: input.spaceID,
            objectID: input.objectID, snapshotID: input.questionSnapshotID,
            startingAt: request.startingQuestionID)
        try Task.checkCancellation()
        return study
    }

    /// Called on a fresh authorized projection. Identical visible labels or
    /// question IDs cannot substitute for the complete original working set and
    /// canonical records. Supplier-order changes conservatively retire the row.
    public func question(for expected: Row) throws -> PinkhaOpenQuestion {
        guard input == expected.input, records.matches(expected.records),
              let current = rows.first(where: { $0.id == expected.id }),
              current.matches == expected.matches,
              let sourceID = current.matches.first?.sourceID else {
            throw PinkhaResearchError.missingItem
        }
        // Use the unchanged original question resolver for the final question.
        let original = PinkhaResearchSourceQuestions(input: try input.sourceInput(for: sourceID),
                                                     records: records.records)
        guard let originalRow = original.rows.first(where: { $0.id == expected.id }) else {
            throw PinkhaResearchError.missingItem
        }
        return try original.question(for: originalRow)
    }
}

/// One explicit review's lifetime. Failed/cancelled reads are not accepted empty
/// results; replacing the review retires both its pending reads and row actions.
public struct PinkhaResearchTopicQuestionsState {
    public struct ReadRequest: Equatable, Sendable {
        fileprivate let id: UUID
        public let input: PinkhaResearchTopicQuestions.Input
    }

    public struct ActionRequest: Sendable {
        fileprivate let id: UUID
        fileprivate let projectionID: UUID
        fileprivate let row: PinkhaResearchTopicQuestions.Row
        public var input: PinkhaResearchTopicQuestions.Input { row.input }
    }

    public private(set) var input: PinkhaResearchTopicQuestions.Input?
    public private(set) var projection: PinkhaResearchTopicQuestions?
    public private(set) var error: (any Error)?
    public private(set) var isLoading = false
    public var isOpening: Bool { activeAction != nil }
    private var activeRead: ReadRequest?
    private var activeAction: ActionRequest?

    public init() {}

    @discardableResult
    public mutating func begin(_ input: PinkhaResearchTopicQuestions.Input) -> ReadRequest {
        let request = ReadRequest(id: UUID(), input: input)
        self.input = input
        projection = nil
        error = nil
        activeAction = nil
        activeRead = request
        isLoading = true
        return request
    }

    @discardableResult
    public mutating func complete(_ request: ReadRequest, projection: PinkhaResearchTopicQuestions) -> Bool {
        guard activeRead == request, input == request.input, projection.input == request.input else { return false }
        self.projection = projection
        activeRead = nil
        isLoading = false
        error = nil
        return true
    }

    @discardableResult
    public mutating func fail(_ request: ReadRequest, error: (any Error)?) -> Bool {
        guard activeRead == request, input == request.input else { return false }
        activeRead = nil
        projection = nil
        isLoading = false
        self.error = error
        return true
    }

    public mutating func beginAction(_ row: PinkhaResearchTopicQuestions.Row) throws -> ActionRequest {
        guard !isLoading, activeAction == nil, let projection else { throw PinkhaResearchError.missingItem }
        _ = try projection.question(for: row)
        let request = ActionRequest(id: UUID(), projectionID: projection.id, row: row)
        activeAction = request
        error = nil
        return request
    }

    public func accepts(_ request: ActionRequest) -> Bool {
        activeAction?.id == request.id && projection?.id == request.projectionID
            && input == request.input && !isLoading
    }

    /// A stale completion cannot clear a replacement action, publish its error,
    /// or open the reader. The current action consumes its authorization once.
    public mutating func completeAction(_ request: ActionRequest,
                                        fresh: PinkhaResearchTopicQuestions) throws -> PinkhaOpenQuestion? {
        guard accepts(request) else { return nil }
        do {
            let question = try fresh.question(for: request.row)
            activeAction = nil
            return question
        } catch {
            activeAction = nil
            projection = nil
            self.error = error
            throw error
        }
    }

    @discardableResult
    public mutating func failAction(_ request: ActionRequest, error: (any Error)?) -> Bool {
        guard accepts(request) else { return false }
        activeAction = nil
        projection = nil
        self.error = error
        return true
    }

    public mutating func discard(error: (any Error)? = nil) {
        activeRead = nil
        activeAction = nil
        input = nil
        projection = nil
        isLoading = false
        self.error = error
    }
}


/// A local shared-question view over an already accepted, complete group read.
/// It never reads the provider or narrows the original authority. Canonical
/// sources count once; each captured edition and match remains a full witness.
public struct PinkhaResearchTopicQuestionOverlap: Sendable {
    public struct SourceID: Hashable, Sendable {
        public let providerBytes: Data
        public let referenceBytes: Data

        public init(providerID: String, canonicalRef: String) {
            providerBytes = Data(providerID.utf8)
            referenceBytes = Data(canonicalRef.utf8)
        }

        public var stableID: String {
            providerBytes.base64EncodedString() + ":" + referenceBytes.base64EncodedString()
        }
    }

    public struct Capture: Identifiable, Sendable {
        public var id: UUID { source.id }
        public let source: PinkhaCollectedSource
        /// The zero-based ordinal in the complete original group.
        public let ordinal: Int
        public let coverage: PinkhaResearchTopicQuestions.Coverage?
    }

    public struct Source: Identifiable, Sendable {
        public let id: SourceID
        public let captures: [Capture]
    }

    public struct Evidence: Identifiable, Sendable {
        public var id: SourceID { source.id }
        public let source: Source
        /// Original matches, including every repeated capture's exact scopes.
        public let matches: [PinkhaResearchTopicQuestions.Match]
        public var isObserved: Bool { !matches.isEmpty }
        public var hasUnavailableCoverage: Bool {
            source.captures.contains { $0.coverage == nil || ($0.coverage?.unavailableRecordCount ?? 0) > 0 }
        }
    }

    public struct Question: Identifiable, Sendable {
        public var id: UUID { original.id }
        public let original: PinkhaResearchTopicQuestions.Row
        public let evidence: [Evidence]
        public var observedSourceCount: Int { evidence.filter(\.isObserved).count }
        public var isObservedForEverySelectedSource: Bool { evidence.allSatisfy(\.isObserved) }
    }

    public let original: PinkhaResearchTopicQuestions
    public let selectedSources: [Source]
    /// Questions observed for at least one selected source, in original order.
    /// A missing observation is not proof that a relationship does not exist.
    public let questions: [Question]

    public static func sources(in original: PinkhaResearchTopicQuestions) -> [Source] {
        var order: [SourceID] = []
        var captures: [SourceID: [Capture]] = [:]
        for (ordinal, source) in original.input.sources.enumerated() {
            let key = SourceID(providerID: source.association.providerID,
                               canonicalRef: source.association.canonicalKey)
            if captures[key] == nil { order.append(key) }
            captures[key, default: []].append(Capture(source: source, ordinal: ordinal,
                coverage: original.coverage.first { $0.sourceID == source.id && $0.sourceOrdinal == ordinal }))
        }
        return order.map { Source(id: $0, captures: captures[$0] ?? []) }
    }

    public init(original: PinkhaResearchTopicQuestions, selectedSourceIDs: Set<SourceID>) throws {
        try Task.checkCancellation()
        let choices = Self.sources(in: original)
        guard selectedSourceIDs.count >= 2,
              selectedSourceIDs.isSubset(of: Set(choices.map(\.id))) else {
            throw PinkhaResearchError.invalidSource
        }
        let selected = choices.filter { selectedSourceIDs.contains($0.id) }
        self.original = original
        selectedSources = selected
        var questions: [Question] = []
        for row in original.rows {
            try Task.checkCancellation()
            let evidence = selected.map { source in
                let captureIDs = Set(source.captures.map(\.id))
                return Evidence(source: source, matches: row.matches.filter { captureIDs.contains($0.sourceID) })
            }
            if evidence.contains(where: \.isObserved) {
                questions.append(Question(original: row, evidence: evidence))
            }
        }
        self.questions = questions
    }

    public var sharedQuestions: [Question] {
        questions.filter(\.isObservedForEverySelectedSource)
    }

    /// All normal query/kind/open semantics come from the original projection.
    /// Returned rows retain unselected matches and the entire hidden witness.
    public func filteredRows(query: String = "", questionKind: PinkhaQuestionKind? = nil,
                             includesResolved: Bool = true) -> [PinkhaResearchTopicQuestions.Row] {
        let sharedIDs = Set(sharedQuestions.map(\.id))
        return original.filteredRows(query: query, questionKind: questionKind,
            includesResolved: includesResolved).filter { sharedIDs.contains($0.id) }
    }

    public func evidence(for questionID: UUID) -> [Evidence] {
        questions.first { $0.id == questionID }?.evidence ?? []
    }

    /// The original fresh authorized read, complete record comparison and
    /// once-only action still admit the existing QuestionStudy session.
    public func prepareStudy(query: String = "", questionKind: PinkhaQuestionKind? = nil,
                             includesResolved: Bool = true,
                             startingAt questionID: UUID? = nil) throws -> PinkhaResearchTopicQuestions.StudyRequest {
        try Task.checkCancellation()
        let rows = filteredRows(query: query, questionKind: questionKind, includesResolved: includesResolved)
        guard let first = rows.first else { throw PinkhaResearchError.missingItem }
        let start = questionID ?? first.id
        guard rows.contains(where: { $0.id == start }) else { throw PinkhaResearchError.missingItem }
        return .init(input: original.input, questionIDs: rows.map(\.id), startingQuestionID: start,
                     allRows: original.rows, coverage: original.coverage)
    }
}
