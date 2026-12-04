import Foundation

/// A transient selection of an existing canonical association. This is a UI
/// witness only: it neither persists content nor authorizes a provider read.
public struct PinkhaSidebarAssociationSelection: Sendable {
    public enum Failure: Error, Sendable, Equatable {
        case invalidSelection, changedSelection, ambiguousSelection
    }

    private let spaceBytes: [UInt8]
    private let objectBytes: [UInt8]
    private let item: TorahAssociationItem
    private let payload: Data

    public init(spaceID: String, objectID: String, item: TorahAssociationItem) throws {
        guard !spaceID.isEmpty, !objectID.isEmpty, !item.id.isEmpty,
              item.role == .context, !item.canonicalKey.hasPrefix("anytype-note:") else {
            throw Failure.invalidSelection
        }
        spaceBytes = Array(spaceID.utf8)
        objectBytes = Array(objectID.utf8)
        self.item = item
        payload = try Self.bytes(of: item)
    }

    /// The caller supplies the current original document-property projection.
    /// Do not silently open an updated source under the same retained row ID.
    public func resolve(spaceID: String, objectID: String,
                        items: [TorahAssociationItem]) throws -> TorahAssociationItem {
        guard spaceID.utf8.elementsEqual(spaceBytes), objectID.utf8.elementsEqual(objectBytes) else {
            throw Failure.changedSelection
        }
        // The original session looks up IDs using String equality. Refuse an
        // ambiguous or canonically equivalent alias before invoking that route.
        let matches = items.filter { $0.id == item.id }
        guard matches.count <= 1 else { throw Failure.ambiguousSelection }
        guard let current = matches.first, current.id.utf8.elementsEqual(item.id.utf8),
              current == item, try Self.bytes(of: current) == payload else {
            throw Failure.changedSelection
        }
        return current
    }

    private static func bytes(of item: TorahAssociationItem) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        // Retain the complete original value as well as these bytes: original
        // Equatable preserves dates; bytes distinguish normalized String aliases.
        // This encoding is never written as a new canonical wire representation.
        return try encoder.encode(item)
    }
}
