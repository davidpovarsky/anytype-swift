import Foundation
import TorahInspectorCore

@MainActor
public final class PinkhaResearchRepository {
    /// A user's relative-order intent, captured from the currently visible basket rows.
    /// UUIDs identify existing captures; labels and stale array indices are not write authority.
    public struct SourceMove: Equatable, Sendable {
        public enum Placement: Equatable, Sendable { case before, after }

        public let sourceID: UUID
        public let neighborID: UUID
        public let placement: Placement

        public init(sourceID: UUID, neighborID: UUID, placement: Placement) {
            self.sourceID = sourceID
            self.neighborID = neighborID
            self.placement = placement
        }
    }

    public static let basketKey = "pinkha.authoring.basket.v1"
    public static let questionsKey = "pinkha.authoring.questions.v1"
    public let spaceID: String
    public let objectID: String
    private let store: any PinkhaResearchMetadataStore
    private let associations: any TorahAssociationRepository

    public init(spaceID: String, objectID: String, store: any PinkhaResearchMetadataStore,
                associations: any TorahAssociationRepository) throws {
        guard !spaceID.isEmpty, !objectID.isEmpty else { throw PinkhaResearchError.invalidScope }
        self.spaceID = spaceID
        self.objectID = objectID
        self.store = store
        self.associations = associations
    }

    public func sources() async throws -> [PinkhaCollectedSource] {
        let raw = try await store.read(blockID: objectID, key: Self.basketKey)
        let stored = try decode([StoredSource].self, raw: raw, empty: [])
        let canonical = try await associations.listDocumentAssociations(objectId: objectID, spaceId: spaceID)
        return try sources(stored, canonical: canonical)
    }

    private func sources(_ stored: [StoredSource], canonical: [TorahAssociationItem]) throws -> [PinkhaCollectedSource] {
        guard !stored.isEmpty, !canonical.isEmpty else { return [] }
        // Preserve the original first(where:) String equality, including Unicode
        // equivalence. Validation still occurs only for each used first match.
        var firstByID: [String: TorahAssociationItem] = [:]
        firstByID.reserveCapacity(canonical.count)
        for item in canonical where firstByID[item.id] == nil {
            firstByID[item.id] = item
        }
        return try stored.compactMap { entry in
            guard let source = firstByID[entry.associationID] else { return nil }
            return try PinkhaCollectedSource(id: entry.id, association: source, excerpt: entry.excerpt,
                permitsExcerptRetention: entry.excerpt != nil, group: entry.group, collectedAt: entry.collectedAt,
                sourceContext: entry.sourceContext)
        }
    }

    @discardableResult
    public func collect(_ source: PinkhaCollectedSource) async throws -> PinkhaCollectedSource {
        let raw = try await store.read(blockID: objectID, key: Self.basketKey)
        var items = try decode([StoredSource].self, raw: raw, empty: [])
        let rootAssociations = try await associations.listDocumentAssociations(objectId: objectID, spaceId: spaceID)
        let existing = try sources(items, canonical: rootAssociations)
        if let match = existing.first(where: { $0.representsSameCapture(as: source) }) { return match }
        // Refuse unsupported metadata before creating a canonical relation.
        try validateWritableMetadata(raw, key: Self.basketKey)
        // A selected block quote stays on that original block. The basket has a
        // normal root context relation, never a second synthetic quote or a copy
        // of private/provider text hidden in customMetadata or providerPayload.
        let incoming = source.association
        let context = TorahAssociationItem(
            id: incoming.role == .context ? incoming.id : source.id.uuidString,
            kind: .ref, role: .context, providerID: incoming.providerID,
            externalID: incoming.externalID, canonicalKey: incoming.canonicalKey,
            labelHe: incoming.labelHe, labelEn: incoming.labelEn, createdAt: source.collectedAt)
        let location = TorahAssociationLocation(spaceId: spaceID, target: .object(objectId: objectID))
        let identity = TorahAssociationIdentity(item: context, location: location)
        let canonical: TorahAssociationItem
        if let existing = rootAssociations.first(where: {
            TorahAssociationIdentity(item: $0, location: location) == identity
        }) {
            // Merely collecting another edition must not rewrite original
            // labels, provenance, semantic anchors or unknown relation fields.
            canonical = existing
        } else {
            // Refuse cancellation before the first external collection write.
            try Task.checkCancellation()
            canonical = try await associations.upsertAssociation(context,
                target: location.target, spaceId: spaceID)
        }
        // The shared reference is identity only. Retain it when no allowed
        // excerpt already carries it; never copy provider payload or quote text.
        let storedContext = source.excerpt?.sourceContext == source.sourceContext ? nil : source.sourceContext
        items.append(StoredSource(id: source.id, associationID: canonical.id, excerpt: source.excerpt,
                                  sourceContext: storedContext, group: source.group, collectedAt: source.collectedAt))
        try await save(items, blockID: objectID, key: Self.basketKey, expected: raw)
        return try PinkhaCollectedSource(id: source.id, association: canonical, excerpt: source.excerpt,
            permitsExcerptRetention: source.excerpt != nil, group: source.group, collectedAt: source.collectedAt,
            sourceContext: source.sourceContext)
    }

    public func removeSource(id: UUID) async throws {
        let raw = try await store.read(blockID: objectID, key: Self.basketKey)
        var items = try decode([StoredSource].self, raw: raw, empty: [])
        guard let index = items.firstIndex(where: { $0.id == id }) else { throw PinkhaResearchError.missingItem }
        items.remove(at: index)
        try await save(items, blockID: objectID, key: Self.basketKey, expected: raw)
    }

    public func moveSource(id: UUID, to destination: Int) async throws {
        let raw = try await store.read(blockID: objectID, key: Self.basketKey)
        var items = try decode([StoredSource].self, raw: raw, empty: [])
        guard let index = items.firstIndex(where: { $0.id == id }),
              destination >= 0, destination < items.count else { throw PinkhaResearchError.missingItem }
        items.insert(items.remove(at: index), at: destination)
        try await save(items, blockID: objectID, key: Self.basketKey, expected: raw)
    }

    /// Resolve the captured neighbor against the current metadata inside the existing CAS flow.
    /// Other rows keep their relative order, including rows hidden by a topic or search filter.
    public func moveSource(_ move: SourceMove) async throws {
        guard move.sourceID != move.neighborID else { throw PinkhaResearchError.invalidScope }
        let raw = try await store.read(blockID: objectID, key: Self.basketKey)
        var items = try decode([StoredSource].self, raw: raw, empty: [])
        let sourceIndices = items.indices.filter { items[$0].id == move.sourceID }
        let neighborIndices = items.indices.filter { items[$0].id == move.neighborID }
        guard !sourceIndices.isEmpty, !neighborIndices.isEmpty else { throw PinkhaResearchError.missingItem }
        guard sourceIndices.count == 1, neighborIndices.count == 1 else {
            throw PinkhaResearchError.malformedMetadata
        }
        let sourceIndex = sourceIndices[0]
        let source = items.remove(at: sourceIndex)
        guard let neighborIndex = items.firstIndex(where: { $0.id == move.neighborID }) else {
            throw PinkhaResearchError.missingItem
        }
        let destination = neighborIndex + (move.placement == .after ? 1 : 0)
        // An already accepted order needs no rewrite, including unknown future metadata.
        guard destination != sourceIndex else { return }
        items.insert(source, at: destination)
        try await save(items, blockID: objectID, key: Self.basketKey, expected: raw)
    }

    public func groupSource(id: UUID, group: String) async throws {
        let raw = try await store.read(blockID: objectID, key: Self.basketKey)
        var items = try decode([StoredSource].self, raw: raw, empty: [])
        guard let index = items.firstIndex(where: { $0.id == id }) else { throw PinkhaResearchError.missingItem }
        items[index].group = group
        try await save(items, blockID: objectID, key: Self.basketKey, expected: raw)
    }

    public func questions() async throws -> [PinkhaOpenQuestion] {
        let values: [String: String]
        if let batch = store as? any PinkhaResearchBatchMetadataStore {
            values = try await batch.readMetadataForLiveBlocks(key: Self.questionsKey)
        } else {
            let liveIDs = try await store.liveBlockIDs()
            var result: [String: String] = [:]
            for id in liveIDs.sorted() {
                try Task.checkCancellation()
                if let raw = try await store.read(blockID: id, key: Self.questionsKey) { result[id] = raw }
            }
            values = result
        }
        var items: [PinkhaOpenQuestion] = []
        var seen = Set<UUID>()
        for blockID in values.keys.sorted() {
            for var item in try decode([PinkhaOpenQuestion].self, raw: values[blockID], empty: []) {
                guard item.spaceID == spaceID, item.objectID == objectID,
                      item.anchor == nil || item.anchor!.belongsTo(spaceID: spaceID, objectID: objectID) else {
                    throw PinkhaResearchError.invalidScope
                }
                // Native structural edits may carry fields to a new block. The live block is authoritative.
                item.blockID = blockID
                if seen.insert(item.id).inserted { items.append(item) }
            }
        }
        return items.sorted {
            if $0.updatedAt != $1.updatedAt { return $0.updatedAt > $1.updatedAt }
            return $0.id.uuidString < $1.id.uuidString
        }
    }

    public func addQuestion(_ question: PinkhaOpenQuestion) async throws {
        try validate(question)
        let liveIDs = try await store.liveBlockIDs()
        guard liveIDs.contains(question.blockID) else { throw PinkhaResearchError.missingBlock }
        let raw = try await store.read(blockID: question.blockID, key: Self.questionsKey)
        var items = try decode([PinkhaOpenQuestion].self, raw: raw, empty: [])
        if let existing = items.first(where: { $0.id == question.id }) {
            // A native write may have committed before its acknowledgement was
            // interrupted. Retrying the same draft acknowledges that exact value;
            // a changed payload with the same id is a conflict, never an upsert.
            guard try exactQuestion(existing, question) else { throw PinkhaResearchError.writeConflict }
            return
        }
        items.append(question)
        try await save(items, blockID: question.blockID, key: Self.questionsKey, expected: raw)
    }

    /// Revision conflict is surfaced; never overwrite another window's edit silently.
    public func updateQuestion(_ updated: PinkhaOpenQuestion, expected: PinkhaOpenQuestion) async throws {
        try validate(updated)
        guard updated.id == expected.id, updated.blockID == expected.blockID else {
            throw PinkhaResearchError.invalidScope
        }
        let raw = try await store.read(blockID: updated.blockID, key: Self.questionsKey)
        var items = try decode([PinkhaOpenQuestion].self, raw: raw, empty: [])
        guard let index = items.firstIndex(where: { $0.id == updated.id }) else { throw PinkhaResearchError.missingItem }
        var current = items[index]
        current.blockID = expected.blockID
        if try exactQuestion(current, updated) { return }
        guard try exactQuestion(current, expected) else { throw PinkhaResearchError.writeConflict }
        items[index] = updated
        try await save(items, blockID: updated.blockID, key: Self.questionsKey, expected: raw)
    }

    public func removeQuestion(_ expected: PinkhaOpenQuestion) async throws {
        try validate(expected)
        let raw = try await store.read(blockID: expected.blockID, key: Self.questionsKey)
        var items = try decode([PinkhaOpenQuestion].self, raw: raw, empty: [])
        guard let index = items.firstIndex(where: { $0.id == expected.id }) else { throw PinkhaResearchError.missingItem }
        var current = items[index]
        current.blockID = expected.blockID
        guard try exactQuestion(current, expected) else { throw PinkhaResearchError.writeConflict }
        items.remove(at: index)
        try await save(items, blockID: expected.blockID, key: Self.questionsKey, expected: raw)
    }

    private func validate(_ item: PinkhaOpenQuestion) throws {
        guard item.spaceID == spaceID, item.objectID == objectID,
              !item.blockID.isEmpty, !item.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              item.anchor == nil || item.anchor!.belongsTo(spaceID: spaceID, objectID: objectID) else {
            throw PinkhaResearchError.invalidScope
        }
    }

    private func exactQuestion(_ lhs: PinkhaOpenQuestion, _ rhs: PinkhaOpenQuestion) throws -> Bool {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(lhs) == encoder.encode(rhs)
    }

    private struct StoredSource: Codable {
        let id: UUID
        let associationID: String
        let excerpt: TorahSourceTransfer?
        // Optional preserves existing version-1 records that predate exact source context.
        let sourceContext: TorahSourceReference?
        var group: String
        let collectedAt: Date
    }

    private struct Envelope<Value: Codable>: Codable {
        let version: Int
        let value: Value
    }

    private func decode<Value: Codable>(_ type: Value.Type, raw: String?, empty: Value) throws -> Value {
        guard let raw else { return empty }
        guard let bytes = raw.data(using: .utf8) else { throw PinkhaResearchError.malformedMetadata }
        let envelope = try JSONDecoder().decode(Envelope<Value>.self, from: bytes)
        guard envelope.version == 1 else { throw PinkhaResearchError.unsupportedVersion(envelope.version) }
        return envelope.value
    }

    /// Keep compatible reads, but never rewrite fields this store does not understand.
    private func validateWritableMetadata(_ raw: String?, key: String) throws {
        guard let raw else { return }
        let rowKeys: Set<String>
        switch key {
        case Self.basketKey:
            rowKeys = ["id", "associationID", "excerpt", "sourceContext", "group", "collectedAt"]
        case Self.questionsKey:
            rowKeys = ["id", "spaceID", "objectID", "blockID", "anchor", "text", "kind",
                       "state", "resolution", "createdAt", "updatedAt"]
        default:
            throw PinkhaResearchError.malformedMetadata
        }
        guard let object = try JSONSerialization.jsonObject(with: Data(raw.utf8)) as? [String: Any],
              Set(object.keys) == ["version", "value"],
              let rows = object["value"] as? [[String: Any]],
              rows.allSatisfy({ Set($0.keys).isSubset(of: rowKeys) }) else {
            throw PinkhaResearchError.malformedMetadata
        }
    }

    private func save<Value: Codable>(_ value: Value, blockID: String, key: String, expected: String?) async throws {
        try Task.checkCancellation()
        try validateWritableMetadata(expected, key: key)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        let raw = String(decoding: try encoder.encode(Envelope(version: 1, value: value)), as: UTF8.self)
        try await store.compareAndSet(blockID: blockID, key: key, expected: expected, replacement: raw)
    }
}
