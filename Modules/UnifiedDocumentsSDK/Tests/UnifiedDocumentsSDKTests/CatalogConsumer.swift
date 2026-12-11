// This file also compiles in isolation, with only the catalog package available.
import Foundation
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

extension DocumentPicker where Source: UnifiedDocumentTextEditing {
    func restore(_ opaqueState: Data) throws -> Source.Projection {
        try source.editorProjection(opaqueState: opaqueState)
    }

    func prepare(_ projection: Source.Projection, source text: String, operationID: UUID) throws -> Source.TextEdit {
        try source.prepareTextEdit(from: projection, source: text, operationID: operationID)
    }

    func submit(_ edit: Source.TextEdit) async throws -> Source.EditResult {
        try await source.apply(edit)
    }

    func reconcile(_ edit: Source.TextEdit) async throws -> Source.EditResult {
        try await source.reconcileTextEdit(edit)
    }
}
