import Foundation
import TorahInspectorCore

/// Current-document questions linked to a collected canonical source. This is a
/// read-only projection of original records, not a cross-document question index.
public struct PinkhaResearchSourceQuestions: Sendable {
    public struct Input: Hashable, Sendable {
        public let source: PinkhaCollectedSource
        public let questions: [PinkhaOpenQuestion]
        public let spaceID: String
        public let objectID: String
        public let questionSnapshotID: UUID
        private let sourcePayload: Data
        private let questionsPayload: Data

        public init(source: PinkhaCollectedSource, questions: [PinkhaOpenQuestion],
                    spaceID: String, objectID: String, questionSnapshotID: UUID) throws {
            guard !spaceID.isEmpty, !objectID.isEmpty,
                  !source.association.providerID.isEmpty,
                  !source.association.canonicalKey.isEmpty,
                  Set(questions.map(\.id)).count == questions.count,
                  questions.allSatisfy({
                      $0.spaceID.utf8.elementsEqual(spaceID.utf8)
                          && $0.objectID.utf8.elementsEqual(objectID.utf8)
                          && !$0.blockID.isEmpty
                          && ($0.anchor == nil || $0.anchor!.belongsTo(spaceID: spaceID, objectID: objectID))
                  }) else { throw PinkhaResearchError.invalidScope }
            // Membership does not fetch source text or invent an edition for a
            // legacy retained excerpt. The original association still validates.
            _ = try TorahAssociationInspectorSelection.resolve(source.association)
            self.source = source
            self.questions = questions
            self.spaceID = spaceID
            self.objectID = objectID
            self.questionSnapshotID = questionSnapshotID
            sourcePayload = try PinkhaResearchSourceQuestions.witness(source)
            questionsPayload = try PinkhaResearchSourceQuestions.witness(questions)
        }

        /// Reuse this immutable accepted question snapshot for another original
        /// capture. Each capture still validates and witnesses its own source.
        func retargeted(to source: PinkhaCollectedSource) throws -> Self {
            try Self(source: source, replacing: self)
        }

        private init(source: PinkhaCollectedSource, replacing accepted: Self) throws {
            guard !source.association.providerID.isEmpty,
                  !source.association.canonicalKey.isEmpty else {
                throw PinkhaResearchError.invalidScope
            }
            _ = try TorahAssociationInspectorSelection.resolve(source.association)
            self.source = source
            questions = accepted.questions
            spaceID = accepted.spaceID
            objectID = accepted.objectID
            questionSnapshotID = accepted.questionSnapshotID
            sourcePayload = try PinkhaResearchSourceQuestions.witness(source)
            questionsPayload = accepted.questionsPayload
        }

        fileprivate func sharesQuestionSnapshot(with other: Self) -> Bool {
            questionSnapshotID == other.questionSnapshotID
                && spaceID.utf8.elementsEqual(other.spaceID.utf8)
                && objectID.utf8.elementsEqual(other.objectID.utf8)
                && questionsPayload == other.questionsPayload
        }

        /// Presentation only: the model owns an immutable accepted snapshot and
        /// retires its generation before any reload or mutation. This check must
        /// not replace full payload validation around native reads or row actions.
        public func validatePresentationSnapshot(spaceID: String, objectID: String,
                                                 questionSnapshotID: UUID?) throws {
            guard self.spaceID.utf8.elementsEqual(spaceID.utf8),
                  self.objectID.utf8.elementsEqual(objectID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
            guard questionSnapshotID == self.questionSnapshotID else {
                throw PinkhaResearchError.missingItem
            }
        }

        /// Validate both the accepted UI snapshot and the native reads bracketing
        /// the original association supplier. An equal-looking recapture is not
        /// the selected basket item, and Swift String equality is not byte identity.
        public func validate(sources: [PinkhaCollectedSource], questions: [PinkhaOpenQuestion],
                             spaceID: String, objectID: String) throws {
            guard self.spaceID.utf8.elementsEqual(spaceID.utf8),
                  self.objectID.utf8.elementsEqual(objectID.utf8) else {
                throw PinkhaResearchError.invalidScope
            }
            let matching = sources.filter { $0.id == source.id }
            guard matching.count == 1 else { throw PinkhaResearchError.missingItem }
            guard try PinkhaResearchSourceQuestions.witness(matching[0]) == sourcePayload,
                  try PinkhaResearchSourceQuestions.witness(questions) == questionsPayload else {
                throw PinkhaResearchError.writeConflict
            }
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.questionSnapshotID == rhs.questionSnapshotID
                && lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.sourcePayload == rhs.sourcePayload
                && lhs.questionsPayload == rhs.questionsPayload
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(questionSnapshotID)
            hasher.combine(Data(spaceID.utf8))
            hasher.combine(Data(objectID.utf8))
            hasher.combine(sourcePayload)
            hasher.combine(questionsPayload)
        }
    }

    public enum Scope: Equatable, Sendable { case document, block, excerpt }

    public struct Row: Identifiable, Sendable {
        public var id: UUID { question.id }
        public let question: PinkhaOpenQuestion
        public let scopes: [Scope]
        fileprivate let input: Input
        // Shared copy-on-write storage, created once per projection. Full
        // canonical payloads retain target, role, provenance and unknown fields.
        fileprivate let records: [Data]
    }

    /// A displayed filtered selection plus the complete source-question authority
    /// that admitted it. Its original UUIDs and order are not a new question index.
    public struct StudyRequest: Sendable {
        public let input: Input
        public let questionIDs: [UUID]
        public let startingQuestionID: UUID
        fileprivate let allRows: [Row]
        fileprivate let unavailableRecordCount: Int
    }

    private struct StorageKey: Hashable {
        let blockID: Data?
        let itemID: Data

        init(_ record: TorahStoredAssociationRecord) {
            blockID = record.blockId.map { Data($0.utf8) }
            itemID = Data(record.item.id.utf8)
        }
    }

    public let input: Input
    public let rows: [Row]
    public let unavailableRecordCount: Int

    public init(input: Input, records: [TorahStoredAssociationRecord]) {
        var batch = Batch(input: input, records: records)
        self = batch.acceptedProjection(input: input)
    }

    /// Preparation belongs only to one projection's immutable question snapshot.
    /// All association kinds contribute collision counts; only canonical reference
    /// membership is shared between distinct captures of that same reference.
    struct Batch {
        private struct ReferenceKey: Hashable {
            let providerID: Data
            let canonicalKey: Data

            init(providerID: String, canonicalKey: String) {
                self.providerID = Data(providerID.utf8)
                self.canonicalKey = Data(canonicalKey.utf8)
            }
        }

        private let acceptedInput: Input
        private let counts: [StorageKey: Int]
        private let recordsByReference: [ReferenceKey: [TorahStoredAssociationRecord]]
        private let questionBlocks: Set<Data>
        private let questionAnchors: Set<PinkhaSemanticTextAnchor>
        private var memberships: [ReferenceKey: Membership] = [:]

        init(input: Input, records: [TorahStoredAssociationRecord]) {
            acceptedInput = input
            let scoped = records.filter {
                $0.spaceId.utf8.elementsEqual(input.spaceID.utf8)
                    && $0.objectId.utf8.elementsEqual(input.objectID.utf8)
            }
            counts = Dictionary(grouping: scoped, by: StorageKey.init).mapValues(\.count)
            questionBlocks = Set(input.questions.map { Data($0.blockID.utf8) })
            questionAnchors = Set(input.questions.compactMap(\.anchor))
            recordsByReference = Dictionary(grouping: scoped.filter { $0.item.kind == .ref }) {
                ReferenceKey(providerID: $0.item.providerID, canonicalKey: $0.item.canonicalKey)
            }
        }

        mutating func projection(input: Input) throws -> PinkhaResearchSourceQuestions {
            guard acceptedInput.sharesQuestionSnapshot(with: input) else {
                throw PinkhaResearchError.invalidScope
            }
            return acceptedProjection(input: input)
        }

        fileprivate mutating func acceptedProjection(input: Input) -> PinkhaResearchSourceQuestions {
            let source = input.source.association
            let key = ReferenceKey(providerID: source.providerID, canonicalKey: source.canonicalKey)
            let membership: Membership
            if let existing = memberships[key] {
                membership = existing
            } else {
                let resolved = resolveMembership(for: key)
                memberships[key] = resolved
                membership = resolved
            }
            return PinkhaResearchSourceQuestions(input: input, membership: membership)
        }

        private func resolveMembership(for key: ReferenceKey) -> Membership {
            var documentLinked = false
            var linkedBlocks = Set<Data>()
            var linkedAnchors = Set<PinkhaSemanticTextAnchor>()
            var membership: [Data] = []
            var unavailable = 0

            for record in recordsByReference[key, default: []] {
                do {
                    let scope: Scope
                    let anchor = try TorahSemanticAnchorAssociation.decoding(record.item, location: record.location)?.anchor
                    if let anchor {
                        guard questionAnchors.contains(anchor) else { continue }
                        scope = .excerpt
                    } else if let blockID = record.blockId {
                        guard !blockID.isEmpty else { throw PinkhaResearchError.invalidScope }
                        guard questionBlocks.contains(Data(blockID.utf8)) else { continue }
                        scope = .block
                    } else {
                        scope = .document
                    }
                    guard !record.item.id.isEmpty, counts[StorageKey(record)] == 1 else {
                        throw TorahAssociationRepositoryError.malformedCanonicalData
                    }
                    _ = try TorahAssociationInspectorSelection.resolve(record.item)
                    let payload = try PinkhaResearchSourceQuestions.witness(record)
                    membership.append(payload)
                    switch scope {
                    case .document: documentLinked = true
                    case .block:
                        if let blockID = record.blockId { linkedBlocks.insert(Data(blockID.utf8)) }
                    case .excerpt:
                        if let anchor { linkedAnchors.insert(anchor) }
                    }
                } catch {
                    unavailable += 1
                }
            }
            // Keep the original complete canonical payloads and supplier-order
            // independence. Every capture receives its own Input and Row values.
            membership.sort { $0.lexicographicallyPrecedes($1) }
            return Membership(documentLinked: documentLinked, linkedBlocks: linkedBlocks,
                              linkedAnchors: linkedAnchors, records: membership,
                              unavailableRecordCount: unavailable)
        }
    }

    private struct Membership {
        let documentLinked: Bool
        let linkedBlocks: Set<Data>
        let linkedAnchors: Set<PinkhaSemanticTextAnchor>
        let records: [Data]
        let unavailableRecordCount: Int
    }

    private init(input: Input, membership: Membership) {
        self.input = input
        rows = input.questions.compactMap { question in
            var scopes: [Scope] = []
            if membership.documentLinked { scopes.append(.document) }
            if membership.linkedBlocks.contains(Data(question.blockID.utf8)) { scopes.append(.block) }
            if let anchor = question.anchor, membership.linkedAnchors.contains(anchor) { scopes.append(.excerpt) }
            guard !scopes.isEmpty else { return nil }
            return Row(question: question, scopes: scopes, input: input, records: membership.records)
        }
        unavailableRecordCount = membership.unavailableRecordCount
    }

    /// Local presentation over the original linked rows. Matching follows the
    /// board's text/resolution, kind and open/resolved rules; every returned Row
    /// retains the complete input and canonical record witnesses for fresh actions.
    public func filteredRows(query: String = "", includesResolved: Bool = true,
                             kind: PinkhaQuestionKind? = nil) -> [Row] {
        let board = PinkhaResearchBoardProjection(spaceID: input.spaceID, sources: [],
            questions: rows.map(\.question), related: nil, query: query,
            includesResolved: includesResolved, questionKind: kind)
        let matchingIDs = Set(board.questions.map(\.id))
        return rows.filter { matchingIDs.contains($0.id) }
    }

    /// Capture what this source's local filters display. This request alone does
    /// not authorize opening a study; the caller must reread through the original
    /// sourceQuestions supplier and resolve it against that fresh projection.
    public func prepareStudy(query: String = "", includesResolved: Bool = true,
                             kind: PinkhaQuestionKind? = nil,
                             startingAt questionID: UUID? = nil) throws -> StudyRequest {
        let selected = filteredRows(query: query, includesResolved: includesResolved, kind: kind)
        guard let first = selected.first else { throw PinkhaResearchError.missingItem }
        let startingID = questionID ?? first.id
        guard selected.contains(where: { $0.id == startingID }) else {
            throw PinkhaResearchError.missingItem
        }
        return StudyRequest(input: input, questionIDs: selected.map(\.id),
                            startingQuestionID: startingID, allRows: rows,
                            unavailableRecordCount: unavailableRecordCount)
    }

    /// Resolve only after a fresh authorized read. Hidden questions, links and
    /// unavailable counts remain part of entry authority even when just one row
    /// is displayed. All rows share the same complete canonical membership, so
    /// compare it once and compare the full ordered row sequence linearly.
    public func study(for request: StudyRequest) throws -> PinkhaResearchQuestionStudy {
        guard input == request.input, unavailableRecordCount == request.unavailableRecordCount,
              rows.count == request.allRows.count,
              let currentFirst = rows.first, let expectedFirst = request.allRows.first,
              currentFirst.records == expectedFirst.records,
              zip(rows, request.allRows).allSatisfy({ current, expected in
                  current.id == expected.id && current.scopes == expected.scopes
              }) else { throw PinkhaResearchError.missingItem }
        let selectedIDs = Set(request.questionIDs)
        let questions = rows.filter { selectedIDs.contains($0.id) }.map(\.question)
        guard questions.map(\.id) == request.questionIDs else {
            throw PinkhaResearchError.missingItem
        }
        return try PinkhaResearchQuestionStudy(questions: questions, spaceID: input.spaceID,
            objectID: input.objectID, snapshotID: input.questionSnapshotID,
            startingAt: request.startingQuestionID)
    }

    /// Resolve a reviewed row only from a fresh authorized projection. A retained
    /// question ID cannot survive an unlink, retarget, recapture, payload change,
    /// accepted-snapshot replacement or a change to the original link set.
    public func question(for expected: Row) throws -> PinkhaOpenQuestion {
        guard input == expected.input,
              let current = rows.first(where: { $0.id == expected.id }),
              current.scopes == expected.scopes, current.records == expected.records else {
            throw PinkhaResearchError.missingItem
        }
        return current.question
    }

    private static func witness<Value: Encodable>(_ value: Value) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }
}

/// Per-presentation read lifetime. A failed, cancelled or retired read is never
/// an accepted empty result, and an earlier completion cannot repopulate rows.
public struct PinkhaResearchSourceQuestionsLoadState {
    public struct Request: Hashable, Sendable {
        fileprivate let generation: UUID
        public let input: PinkhaResearchSourceQuestions.Input
    }

    public private(set) var input: PinkhaResearchSourceQuestions.Input?
    public private(set) var projection: PinkhaResearchSourceQuestions?
    public private(set) var error: (any Error)?
    public private(set) var isLoading = false
    private var activeRequest: Request?

    public init() {}

    @discardableResult
    public mutating func begin(_ input: PinkhaResearchSourceQuestions.Input) -> Request {
        let request = Request(generation: UUID(), input: input)
        self.input = input
        activeRequest = request
        projection = nil
        error = nil
        isLoading = true
        return request
    }

    @discardableResult
    public mutating func complete(_ request: Request, projection: PinkhaResearchSourceQuestions) -> Bool {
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

    public mutating func discard(for input: PinkhaResearchSourceQuestions.Input? = nil,
                                 error: (any Error)? = nil) {
        self.input = input
        activeRequest = nil
        projection = nil
        self.error = error
        isLoading = false
    }
}
