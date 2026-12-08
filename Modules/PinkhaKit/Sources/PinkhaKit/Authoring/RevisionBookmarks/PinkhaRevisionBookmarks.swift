import Foundation

/// A name for an existing native revision, never a second copy of the document/history.
public struct PinkhaRevisionBookmark: Codable, Equatable, Identifiable, Sendable {
    public let id: String
    public let nativeRevisionID: String
    public let name: String
    public let createdAt: Date

    public init(id: String = UUID().uuidString, nativeRevisionID: String, name: String, createdAt: Date = Date()) {
        self.id = id; self.nativeRevisionID = nativeRevisionID; self.name = name; self.createdAt = createdAt
    }
}

public enum PinkhaRevisionError: Error, Equatable, Sendable {
    case invalidName, invalidRevision, unsupportedMetadata, tooManyBookmarks, currentRevisionNotDurable
    case documentChanged, permissionDenied, missingNativeRevision, restoreUnconfirmed
}

@MainActor
public final class PinkhaRevisionBookmarkStore {
    public static let metadataKey = "pinkha.authoring.revisionBookmarks.v1"
    private static let maximumMetadataBytes = 262_144
    private struct Envelope: Codable { let schema: Int; let bookmarks: [PinkhaRevisionBookmark] }
    private let metadata: any PinkhaResearchMetadataStore
    private let objectID: String

    public init(metadata: any PinkhaResearchMetadataStore, objectID: String) {
        self.metadata = metadata; self.objectID = objectID
    }

    public func list() async throws -> [PinkhaRevisionBookmark] {
        try decode(await metadata.read(blockID: objectID, key: Self.metadataKey))
    }

    @discardableResult
    public func save(nativeRevisionID: String, name: String) async throws -> PinkhaRevisionBookmark {
        let trimmedName = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmedName.isEmpty, trimmedName.count <= 120 else { throw PinkhaRevisionError.invalidName }
        guard !nativeRevisionID.isEmpty, nativeRevisionID.count <= 1_024 else { throw PinkhaRevisionError.invalidRevision }
        let bookmark = PinkhaRevisionBookmark(nativeRevisionID: nativeRevisionID, name: trimmedName)
        try await merge([bookmark])
        return bookmark
    }

    /// Used after native history restoration, preserving recovery names as well as restored names.
    public func merge(_ additions: [PinkhaRevisionBookmark]) async throws {
        guard try await metadata.liveBlockIDs().contains(objectID) else { throw PinkhaRevisionError.invalidRevision }
        let raw = try await metadata.read(blockID: objectID, key: Self.metadataKey)
        var entries = try decode(raw)
        for item in additions {
            // Preserve the original decoder's nonempty identity contract before any write.
            guard !item.id.isEmpty, !item.nativeRevisionID.isEmpty, !item.name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                  item.name.count <= 120 else { throw PinkhaRevisionError.invalidRevision }
            if let existing = entries.first(where: { $0.id == item.id }) {
                guard existing == item else { throw PinkhaRevisionError.unsupportedMetadata }
            } else { entries.append(item) }
        }
        guard entries.count <= 256 else { throw PinkhaRevisionError.tooManyBookmarks }
        let replacement = try encode(entries)
        try await metadata.compareAndSet(blockID: objectID, key: Self.metadataKey, expected: raw, replacement: replacement)
        guard try await metadata.read(blockID: objectID, key: Self.metadataKey) == replacement else {
            throw PinkhaRevisionError.restoreUnconfirmed
        }
    }

    public func remove(id: String) async throws {
        let raw = try await metadata.read(blockID: objectID, key: Self.metadataKey)
        let entries = try decode(raw)
        guard entries.contains(where: { $0.id == id }) else { return }
        let replacement = try encode(entries.filter { $0.id != id })
        try await metadata.compareAndSet(blockID: objectID, key: Self.metadataKey, expected: raw, replacement: replacement)
    }

    private func encode(_ entries: [PinkhaRevisionBookmark]) throws -> String {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let data = try encoder.encode(Envelope(schema: 1, bookmarks: entries))
        // Refuse a write that the same store could not reopen.
        guard data.count <= Self.maximumMetadataBytes else { throw PinkhaRevisionError.unsupportedMetadata }
        return String(decoding: data, as: UTF8.self)
    }

    private func decode(_ raw: String?) throws -> [PinkhaRevisionBookmark] {
        guard let raw else { return [] }
        guard let data = raw.data(using: .utf8), data.count <= Self.maximumMetadataBytes,
              let object = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              Set(object.keys) == ["schema", "bookmarks"], object["schema"] as? Int == 1,
              let values = object["bookmarks"] as? [[String: Any]],
              values.allSatisfy({ Set($0.keys) == ["id", "nativeRevisionID", "name", "createdAt"] }),
              let decoded = try? JSONDecoder().decode(Envelope.self, from: data), decoded.bookmarks.count <= 256,
              Set(decoded.bookmarks.map(\.id)).count == decoded.bookmarks.count,
              decoded.bookmarks.allSatisfy({ !$0.id.isEmpty && !$0.nativeRevisionID.isEmpty && !$0.name.isEmpty }) else {
            // Unknown metadata is preserved by refusing a destructive rewrite.
            throw PinkhaRevisionError.unsupportedMetadata
        }
        return decoded.bookmarks
    }
}

/// Display-only projection of native snapshots; never used to save or reconstruct a document.
public struct PinkhaRevisionTextBlock: Identifiable, Equatable, Sendable {
    public let id: String
    public let text: String
    public init(id: String, text: String) { self.id = id; self.text = text }
}

public struct PinkhaRevisionTextChange: Identifiable, Equatable, Sendable {
    public let id: String
    public let before: String?
    public let after: String?
    public let moved: Bool
}

public enum PinkhaRevisionComparison {
    public static func changes(before: [PinkhaRevisionTextBlock], after: [PinkhaRevisionTextBlock]) throws -> [PinkhaRevisionTextChange] {
        guard Set(before.map(\.id)).count == before.count, Set(after.map(\.id)).count == after.count else {
            throw PinkhaRevisionError.invalidRevision
        }
        let old = Dictionary(uniqueKeysWithValues: before.enumerated().map { ($0.element.id, ($0.offset, $0.element.text)) })
        let new = Dictionary(uniqueKeysWithValues: after.enumerated().map { ($0.element.id, ($0.offset, $0.element.text)) })
        let commonBefore = before.map(\.id).filter { new[$0] != nil }
        let commonAfter = after.map(\.id).filter { old[$0] != nil }
        let oldOrder = Dictionary(uniqueKeysWithValues: commonBefore.enumerated().map { ($0.element, $0.offset) })
        let newOrder = Dictionary(uniqueKeysWithValues: commonAfter.enumerated().map { ($0.element, $0.offset) })
        let ids = after.map(\.id) + before.map(\.id).filter { new[$0] == nil }
        return ids.compactMap { id in
            let lhs = old[id]; let rhs = new[id]
            let moved = lhs != nil && rhs != nil && oldOrder[id] != newOrder[id]
            // Native revision text may differ only in its Unicode encoding.
            // Preserve those changes, including Hebrew presentation forms and niqqud order.
            let sameText: Bool
            switch (lhs?.1, rhs?.1) {
            case let (.some(previous), .some(current)):
                sameText = previous.utf8.elementsEqual(current.utf8)
            case (nil, nil):
                sameText = true
            default:
                sameText = false
            }
            guard !sameText || moved else { return nil }
            return PinkhaRevisionTextChange(id: id, before: lhs?.1, after: rhs?.1, moved: moved)
        }
    }
}
