// This file also compiles in isolation, with only the catalog package available.
import UnifiedDocumentCatalog

struct DocumentPicker<Source: UnifiedDocumentListing> {
    typealias Reference = Source.Page.Item.Reference
    let source: Source

    func choices(text: String? = nil, tags: [String] = [], after cursor: String? = nil) async throws
        -> (rows: [(title: String, selection: Reference?)], nextCursor: String?) {
        let page = try await source.listActiveDocuments(text: text, tags: tags, afterCursor: cursor)
        return (page.documents.map { ($0.title, $0.identityMigrationRequired ? nil : $0.reference) },
                page.nextCursor)
    }
}

extension DocumentPicker where Source: UnifiedDocumentReading {
    func open(_ selection: Reference) async throws -> Source.Snapshot {
        try await source.read(selection)
    }

    func projection(in snapshot: Source.Snapshot, blockID: String) throws -> Source.Projection {
        try source.editorProjection(in: snapshot, blockID: blockID)
    }
}
