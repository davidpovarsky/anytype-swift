import Foundation

/// A read-only view of the original canonical topic records. No topic identity,
/// question metadata or source association is created or persisted here.
public struct PinkhaResearchQuestionTopics: Sendable {
    public struct TopicID: Hashable, Sendable {
        public let providerID: String
        public let canonicalKey: String

        public init(providerID: String, canonicalKey: String) {
            self.providerID = providerID
            self.canonicalKey = canonicalKey
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.providerID.utf8.elementsEqual(rhs.providerID.utf8)
                && lhs.canonicalKey.utf8.elementsEqual(rhs.canonicalKey.utf8)
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(Data(providerID.utf8))
            hasher.combine(Data(canonicalKey.utf8))
        }
    }

    /// Only the current question locations are read inputs. Editing display
    /// text, status or ordering does not invent a different canonical target.
    /// The caller's successful question-read generation requests a fresh
    /// association snapshot even when those locations have not changed.
    public struct Input: Hashable, Sendable {
        public let spaceID: String
        public let objectID: String
        public let questionSnapshotID: UUID?
        fileprivate let locations: Set<Location>

        fileprivate struct Location: Hashable, Sendable {
            let id: UUID
            let blockID: Data
            let anchor: PinkhaSemanticTextAnchor?

            init(_ question: PinkhaOpenQuestion) {
                id = question.id
                blockID = Data(question.blockID.utf8)
                anchor = question.anchor
            }
        }

        public init(spaceID: String, objectID: String,
                    questions: [PinkhaOpenQuestion], questionSnapshotID: UUID? = nil) {
            self.spaceID = spaceID
            self.objectID = objectID
            self.questionSnapshotID = questionSnapshotID
            let scoped = questions.filter {
                $0.spaceID.utf8.elementsEqual(spaceID.utf8)
                    && $0.objectID.utf8.elementsEqual(objectID.utf8)
                    && !$0.blockID.isEmpty
                    && ($0.anchor == nil || $0.anchor!.belongsTo(spaceID: spaceID, objectID: objectID))
            }
            let counts = Dictionary(grouping: scoped, by: \.id).mapValues(\.count)
            locations = Set(scoped.filter { counts[$0.id] == 1 }.map(Location.init))
        }

        public static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.questionSnapshotID == rhs.questionSnapshotID
                && lhs.locations == rhs.locations
        }

        public func hash(into hasher: inout Hasher) {
            hasher.combine(Data(spaceID.utf8))
            hasher.combine(Data(objectID.utf8))
            hasher.combine(questionSnapshotID)
            hasher.combine(locations)
        }
    }

    public struct Choice: Identifiable, Sendable {
        public let id: TopicID
        /// The actual original item supplies labels and provenance.
        public let association: TorahAssociationItem
        public let questionCount: Int

        public func label(locale: Locale) -> String {
            TorahAssociationDisplayFormatter.label(for: association, locale: locale)
        }
    }

    public let input: Input
    public let choices: [Choice]
    /// Relevant malformed/ambiguous records are not treated as "unassigned".
    public let unavailableRecordCount: Int
    private let members: [TopicID: Set<Input.Location>]

    private struct RecordID: Hashable {
        let blockID: Data?
        let itemID: Data

        init(_ record: TorahStoredAssociationRecord) {
            blockID = record.blockId.map { Data($0.utf8) }
            itemID = Data(record.item.id.utf8)
        }
    }

    public init(input: Input, records: [TorahStoredAssociationRecord]) {
        self.input = input
        guard !input.spaceID.isEmpty, !input.objectID.isEmpty else {
            choices = []
            members = [:]
            unavailableRecordCount = records.filter { $0.item.kind == .topic }.count
            return
        }
        let scoped = records.filter {
            $0.spaceId.utf8.elementsEqual(input.spaceID.utf8)
                && $0.objectId.utf8.elementsEqual(input.objectID.utf8)
        }
        // The original payload requires one item ID at each storage target.
        // Refuse every occurrence of an ambiguous record, including a collision
        // with another kind. Never pick a convenient first payload.
        let counts = Dictionary(grouping: scoped, by: RecordID.init).mapValues(\.count)
        let byBlock = Dictionary(grouping: input.locations, by: \.blockID)
        var byAnchor: [PinkhaSemanticTextAnchor: Set<Input.Location>] = [:]
        for location in input.locations {
            if let anchor = location.anchor { byAnchor[anchor, default: []].insert(location) }
        }
        var values: [TopicID: Set<Input.Location>] = [:]
        var representatives: [TopicID: TorahAssociationItem] = [:]
        var unavailable = 0
        for record in scoped where record.item.kind == .topic && record.item.role == .context {
            let item = record.item
            // This is the same existing canonical/external fallback used by
            // the original association identity and display contract.
            let canonical = item.canonicalKey.isEmpty ? item.externalID : item.canonicalKey
            guard !item.id.isEmpty, !item.providerID.isEmpty, !canonical.isEmpty,
                  counts[RecordID(record)] == 1 else {
                unavailable += 1
                continue
            }
            let matching: Set<Input.Location>
            do {
                if let semantic = try TorahSemanticAnchorAssociation.decoding(item, location: record.location) {
                    // The original decoder rejects block-owned, foreign and
                    // future reserved metadata. Its exact anchor is authoritative.
                    matching = byAnchor[semantic.anchor] ?? []
                } else if let blockID = record.blockId {
                    guard !blockID.isEmpty else {
                        unavailable += 1
                        continue
                    }
                    matching = Set(byBlock[Data(blockID.utf8)] ?? [])
                } else {
                    matching = input.locations
                }
            } catch {
                unavailable += 1
                continue
            }
            guard !matching.isEmpty else { continue }
            let id = TopicID(providerID: item.providerID, canonicalKey: canonical)
            values[id, default: []].formUnion(matching)
            if representatives[id] == nil { representatives[id] = item }
        }
        members = values
        unavailableRecordCount = unavailable
        choices = values.keys.sorted {
            if !$0.providerID.utf8.elementsEqual($1.providerID.utf8) {
                return $0.providerID.utf8.lexicographicallyPrecedes($1.providerID.utf8)
            }
            return $0.canonicalKey.utf8.lexicographicallyPrecedes($1.canonicalKey.utf8)
        }.compactMap { id in
            guard let item = representatives[id] else { return nil }
            return Choice(id: id, association: item, questionCount: values[id]?.count ?? 0)
        }
    }

    /// Applies to the caller's existing query/kind/state projection and preserves
    /// its order. All has no added filtering or label-formatting work.
    public func filtering(_ questions: [PinkhaOpenQuestion], by topic: TopicID?) -> [PinkhaOpenQuestion] {
        guard let topic else { return questions }
        guard let matching = members[topic] else { return [] }
        return questions.filter {
            $0.spaceID.utf8.elementsEqual(input.spaceID.utf8)
                && $0.objectID.utf8.elementsEqual(input.objectID.utf8)
                && matching.contains(Input.Location($0))
        }
    }
}

/// The actual consumer owns this transient request state. It has no permissions,
/// RPC implementation, persisted cache or authority to keep a failed snapshot.
public struct PinkhaResearchQuestionTopicsLoadState {
    public struct Request: Hashable, Sendable {
        fileprivate let generation: UUID
        public let input: PinkhaResearchQuestionTopics.Input
    }

    public private(set) var input: PinkhaResearchQuestionTopics.Input?
    public private(set) var projection: PinkhaResearchQuestionTopics?
    public private(set) var error: (any Error)?
    public private(set) var isLoading = false
    private var activeRequest: Request?

    public init() {}

    @discardableResult
    public mutating func begin(_ input: PinkhaResearchQuestionTopics.Input) -> Request {
        let request = Request(generation: UUID(), input: input)
        self.input = input
        activeRequest = request
        projection = nil
        error = nil
        isLoading = true
        return request
    }

    @discardableResult
    public mutating func complete(_ request: Request, records: [TorahStoredAssociationRecord]) -> Bool {
        guard activeRequest == request, input == request.input else { return false }
        projection = .init(input: request.input, records: records)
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

    public mutating func discard(for input: PinkhaResearchQuestionTopics.Input? = nil,
                                 error: (any Error)? = nil) {
        self.input = input
        activeRequest = nil
        projection = nil
        self.error = error
        isLoading = false
    }
}
