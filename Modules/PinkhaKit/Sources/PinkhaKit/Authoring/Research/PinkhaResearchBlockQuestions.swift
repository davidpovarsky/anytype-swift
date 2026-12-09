import Foundation

/// A transient view of questions attached to one actual native block. The
/// original repository owns storage, structural rebinding, ordering and writes.
public struct PinkhaResearchBlockQuestions: Sendable {
    public struct Scope: Hashable, Sendable {
        public let spaceID: String
        public let objectID: String
        public let blockID: String

        public init(spaceID: String, objectID: String, blockID: String) throws {
            guard !spaceID.isEmpty, !objectID.isEmpty, !blockID.isEmpty,
                  !blockID.utf8.elementsEqual(objectID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
            self.spaceID = spaceID
            self.objectID = objectID
            self.blockID = blockID
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.blockID.utf8.elementsEqual(rhs.blockID.utf8)
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(Data(spaceID.utf8))
            hasher.combine(Data(objectID.utf8))
            hasher.combine(Data(blockID.utf8))
        }

        public func contains(_ question: PinkhaOpenQuestion) -> Bool {
            question.spaceID.utf8.elementsEqual(spaceID.utf8)
                && question.objectID.utf8.elementsEqual(objectID.utf8)
                && question.blockID.utf8.elementsEqual(blockID.utf8)
        }
    }

    public struct Row: Identifiable, Sendable {
        /// Reuse the existing original full question witness, including anchor,
        /// kind, state, resolution and timestamps. No second payload codec.
        public let input: PinkhaResearchQuestionSources.Input
        public var id: UUID { input.question.id }
        public var question: PinkhaOpenQuestion { input.question }
    }

    /// Captures the complete block list as well as the displayed cohort. A
    /// filter cannot hide a changed question from fresh-entry validation.
    public struct StudyRequest: Sendable {
        public let scope: Scope
        public let snapshotID: UUID
        public let questionIDs: [UUID]
        public let startingQuestionID: UUID
        fileprivate let allRows: [Row]
    }

    public let scope: Scope
    public let snapshotID: UUID
    public let rows: [Row]
    public let openCount: Int
    public let resolvedCount: Int

    /// The caller supplies the full accepted original document read. A foreign
    /// scope or duplicate identity cannot silently become an incomplete list.
    public init(scope: Scope, questions: [PinkhaOpenQuestion], snapshotID: UUID) throws {
        try Self.validateDocumentRead(questions, scope: scope)
        var rows: [Row] = []
        var openCount = 0
        var resolvedCount = 0
        for question in questions where scope.contains(question) {
            rows.append(Row(input: try .init(question: question, questionSnapshotID: snapshotID)))
            switch question.state {
            case .open: openCount += 1
            case .resolved: resolvedCount += 1
            }
        }
        self.scope = scope
        self.snapshotID = snapshotID
        self.rows = rows
        self.openCount = openCount
        self.resolvedCount = resolvedCount
    }

    /// Use the board's original search/kind/status behavior without changing
    /// the board's own filters or the original native question order.
    public func filteredRows(query: String = "", includesResolved: Bool = true,
                             kind: PinkhaQuestionKind? = nil) -> [Row] {
        let board = PinkhaResearchBoardProjection(spaceID: scope.spaceID, sources: [],
            questions: rows.map(\.question), related: nil, query: query,
            includesResolved: includesResolved, questionKind: kind)
        let matchingIDs = Set(board.questions.map(\.id))
        return rows.filter { matchingIDs.contains($0.id) }
    }

    public func prepareStudy(query: String = "", includesResolved: Bool = true,
                             kind: PinkhaQuestionKind? = nil,
                             startingAt questionID: UUID? = nil) throws -> StudyRequest {
        let selected = filteredRows(query: query, includesResolved: includesResolved, kind: kind)
        guard let first = selected.first else { throw PinkhaResearchError.missingItem }
        let startingID = questionID ?? first.id
        guard selected.contains(where: { $0.id == startingID }) else {
            throw PinkhaResearchError.missingItem
        }
        return StudyRequest(scope: scope, snapshotID: snapshotID,
                            questionIDs: selected.map(\.id), startingQuestionID: startingID,
                            allRows: rows)
    }

    /// Call on the projection built from the NEW accepted original read. The
    /// observation UUID is not a native revision or write acknowledgement.
    /// Compare complete original witnesses in linear order, including hidden
    /// rows, before supplying the captured UUID cohort to the original Study.
    public func study(for request: StudyRequest) throws -> PinkhaResearchQuestionStudy {
        guard scope == request.scope, snapshotID != request.snapshotID,
              rows.count == request.allRows.count else {
            throw PinkhaResearchError.missingItem
        }
        for (current, expected) in zip(rows, request.allRows) {
            let originalWitness = try PinkhaResearchQuestionSources.Input(
                question: current.question, questionSnapshotID: request.snapshotID)
            guard originalWitness == expected.input else { throw PinkhaResearchError.missingItem }
        }
        let selectedIDs = Set(request.questionIDs)
        let questions = rows.filter { selectedIDs.contains($0.id) }.map(\.question)
        guard questions.map(\.id) == request.questionIDs else { throw PinkhaResearchError.missingItem }
        return try PinkhaResearchQuestionStudy(questions: questions, spaceID: scope.spaceID,
            objectID: scope.objectID, snapshotID: snapshotID,
            startingAt: request.startingQuestionID)
    }

    public func selection(for id: UUID) throws -> PinkhaResearchQuestionSources.Input {
        guard let row = rows.first(where: { $0.id == id }) else {
            throw PinkhaResearchError.missingItem
        }
        return row.input
    }

    /// Revalidate a reviewed value against a FRESH original read. Its older
    /// snapshot UUID is an observation, not a native revision or write receipt.
    public func validatedQuestion(
        for input: PinkhaResearchQuestionSources.Input,
        in questions: [PinkhaOpenQuestion]
    ) throws -> PinkhaOpenQuestion {
        guard input.questionSnapshotID == snapshotID, scope.contains(input.question),
              rows.contains(where: { $0.input == input }) else {
            throw PinkhaResearchError.missingItem
        }
        try Self.validateDocumentRead(questions, scope: scope)
        try input.validate(questions: questions, spaceID: scope.spaceID, objectID: scope.objectID)
        guard let current = questions.first(where: { $0.id == input.question.id }),
              scope.contains(current) else {
            throw PinkhaResearchError.missingItem
        }
        return current
    }

    private static func validateDocumentRead(_ questions: [PinkhaOpenQuestion], scope: Scope) throws {
        var identifiers = Set<UUID>()
        for question in questions {
            guard question.spaceID.utf8.elementsEqual(scope.spaceID.utf8),
                  question.objectID.utf8.elementsEqual(scope.objectID.utf8),
                  !question.blockID.isEmpty else {
                throw PinkhaResearchError.invalidScope
            }
            guard identifiers.insert(question.id).inserted else {
                throw PinkhaResearchError.writeConflict
            }
        }
    }
}
