import UnifiedDocumentCatalog

extension UnifiedDocumentSummary: UnifiedCatalogItem {}
extension UnifiedDocumentPage: UnifiedCatalogPage {}

extension ManagedDocumentsAdapter: UnifiedDocumentListing {
    public func listActiveDocuments(text: String?, tags: [String], afterCursor: String?) async throws -> UnifiedDocumentPage {
        try await list(.init(text: text, tags: tags, afterCursor: afterCursor, state: .active))
    }
}
