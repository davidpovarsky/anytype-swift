import UnifiedDocumentCatalog

extension UnifiedDocumentSummary: UnifiedCatalogItem {}
extension UnifiedDocumentPage: UnifiedCatalogPage {}

extension ManagedDocumentsAdapter: UnifiedDocumentListing {
    public func listActiveDocuments(text: String?, tags: [String], afterCursor: String?) async throws -> UnifiedDocumentPage {
        try await list(.init(text: text, tags: tags, afterCursor: afterCursor, state: .active))
    }
}

extension UnifiedDocumentSnapshot: UnifiedCatalogSnapshot {
    public var editableBlockIDs: [String] { editableTextBlocks.map(\.id) }
}

extension UnifiedEditorProjection: UnifiedCatalogProjection {}
extension ManagedDocumentsAdapter: UnifiedDocumentReading {}

extension UnifiedTextEdit: UnifiedCatalogTextEdit {}
extension UnifiedAcknowledgement: UnifiedCatalogAcknowledgement {}
extension UnifiedEditResult: UnifiedCatalogEditResult {}
extension ManagedDocumentsAdapter: UnifiedDocumentTextEditing {}
