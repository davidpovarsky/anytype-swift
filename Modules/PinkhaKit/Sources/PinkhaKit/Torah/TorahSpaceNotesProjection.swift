import Foundation
import TorahInspectorCore

/// The existing Inspector row is carried unchanged across the native domain boundary.
public typealias TorahSpaceNoteCandidate = TorahRelatedDocument

/// A view of an admitted row from the original Space-wide T5 query. It keeps the
/// original document/block target and fresh canonical source links; it is not an
/// index or a persisted note catalogue.
public struct TorahSpaceNoteReference: Sendable {
    public static let idPrefix = "torah-space-note:"
    public let document: TorahRelatedDocument
    public let sourceIdentity: TorahNoteSourceIdentity
    public let sourceAssociations: [TorahAssociationItem]
    public let isUnversioned: Bool

    public var id: String {
        Self.idPrefix + [document.spaceID, document.objectID, document.blockID ?? ""]
            .map { "\($0.utf8.count):\($0)" }.joined(separator: "|")
    }

    public var canUnlink: Bool {
        document.canUnlink && sourceAssociations.allSatisfy { $0.role == .context }
    }

    public var target: TorahAssociationTarget {
        if let blockID = document.blockID { return .block(objectId: document.objectID, blockId: blockID) }
        return .object(objectId: document.objectID)
    }

    /// Retry only the exact captured records. Later links and retargeted IDs
    /// cannot be swept into a previously admitted unlink.
    public func remainingSourceAssociations(in current: [TorahAssociationItem]) throws -> [TorahAssociationItem] {
        try sourceAssociations.compactMap { captured in
            let matches = current.filter { $0.id == captured.id }
            guard matches.count <= 1 else { throw TorahAssociationRepositoryError.malformedCanonicalData }
            guard let item = matches.first else { return nil }
            guard item == captured,
                  try TorahNoteSourceIdentity.recorded(in: item) == TorahNoteSourceIdentity.recorded(in: captured) else {
                throw TorahAssociationRepositoryError.writeConflict("The note source association changed")
            }
            return item
        }
    }
}

public enum TorahSpaceNotesProjection {
    public typealias ReadAssociations = @MainActor (TorahAssociationTarget) async throws -> [TorahAssociationItem]

    /// Candidates already come from the existing native query and its ACL and
    /// readiness checks. Read their actual associations again before delivering
    /// a Notes result, opening it, or admitting a source unlink.
    @MainActor
    public static func resolve(
        spaceID: String, identity: TorahNoteSourceIdentity, documents: [TorahRelatedDocument],
        readAssociations: ReadAssociations
    ) async throws -> [TorahSpaceNoteReference] {
        guard !spaceID.isEmpty else { throw TorahAssociationRepositoryError.targetOutsideSpace }
        var result: [TorahSpaceNoteReference] = []
        var seen = Set<String>()
        for document in documents where document.kind == .note {
            try Task.checkCancellation()
            guard document.spaceID == spaceID, !document.objectID.isEmpty,
                  document.blockID?.isEmpty != true else {
                throw TorahAssociationRepositoryError.targetOutsideSpace
            }
            let target: TorahAssociationTarget = document.blockID.map {
                .block(objectId: document.objectID, blockId: $0)
            } ?? .object(objectId: document.objectID)
            let items: [TorahAssociationItem]
            do { items = try await readAssociations(target) }
            catch TorahAssociationRepositoryError.targetNotFound { continue }
            try Task.checkCancellation()
            var sources: [TorahAssociationItem] = []
            var unversioned = false
            var associationIDs = Set<String>()
            for item in items where item.kind == .ref
                && (item.role == .context || item.role == .sourceQuote)
                && TorahDerivedQueryProjection.identity(item) == identity.originalSource.indexValue {
                guard associationIDs.insert(item.id).inserted else {
                    throw TorahAssociationRepositoryError.malformedCanonicalData
                }
                let stored = try TorahNoteSourceIdentity.recorded(in: item)
                let legacy = stored == nil || (stored?.isUnversioned == true
                    && stored?.originalSource == identity.originalSource)
                guard stored == identity || legacy else { continue }
                sources.append(item)
                unversioned = unversioned || legacy
            }
            guard !sources.isEmpty else { continue }
            let reference = TorahSpaceNoteReference(document: document, sourceIdentity: identity,
                sourceAssociations: sources, isUnversioned: unversioned)
            if seen.insert(reference.id).inserted { result.append(reference) }
        }
        try Task.checkCancellation()
        return result
    }
}
