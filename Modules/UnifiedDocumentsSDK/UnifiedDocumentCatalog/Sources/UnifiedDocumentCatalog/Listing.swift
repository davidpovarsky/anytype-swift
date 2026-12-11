/// A selection is opaque to the list UI. The owning store revalidates it on open.
public protocol UnifiedCatalogItem: Sendable {
    associatedtype Reference: Sendable

    var nativeObjectID: String { get }
    var title: String { get }
    var reference: Reference? { get }
    var identityMigrationRequired: Bool { get }
}

public protocol UnifiedCatalogPage: Sendable {
    associatedtype Item: UnifiedCatalogItem

    var documents: [Item] { get }
    /// Pass through unchanged, including when the current page has no rows.
    var nextCursor: String? { get }
}

/// Inject the host's already scoped adapter. Listing grants no edit or migration operation.
public protocol UnifiedDocumentListing: Sendable {
    associatedtype Page: UnifiedCatalogPage

    /// Keep the original filters and owner when continuing from an opaque cursor.
    func listActiveDocuments(text: String?, tags: [String], afterCursor: String?) async throws -> Page
}
