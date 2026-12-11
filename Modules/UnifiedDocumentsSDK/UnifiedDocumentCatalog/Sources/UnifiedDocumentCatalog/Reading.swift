import Foundation

/// A single validated read. Keep this snapshot while choosing a native block.
public protocol UnifiedCatalogSnapshot: Sendable {
    associatedtype Reference: Codable, Hashable, Sendable

    var reference: Reference { get }
    var title: String { get }
    var markdown: String { get }
    var nativeVersion: String { get }
    var editableBlockIDs: [String] { get }
}

/// Preserve the original projection and its opaque read state together.
public protocol UnifiedCatalogProjection: Sendable {
    associatedtype Reference: Codable, Hashable, Sendable

    var document: Reference { get }
    var projectionID: String { get }
    var revision: String { get }
    var title: String { get }
    var source: String { get }
    var syntax: String { get }
    var opaqueState: Data { get }
}

/// The owning adapter validates the selected reference and projects an explicit
/// block from that same read. A listing alone does not grant these operations.
public protocol UnifiedDocumentReading: UnifiedDocumentListing {
    associatedtype Snapshot: UnifiedCatalogSnapshot where Snapshot.Reference == Page.Item.Reference
    associatedtype Projection: UnifiedCatalogProjection where Projection.Reference == Snapshot.Reference

    func read(_ document: Snapshot.Reference) async throws -> Snapshot
    func editorProjection(in snapshot: Snapshot, blockID: String) throws -> Projection
}
