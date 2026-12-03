import Foundation
import UnifiedDocumentsSDK

// Compile-only ordinary-import witness. A host supplies its existing borrowed
// adapter and awaited callback; this fixture creates no native owner or task.
private func externalEditorModeObservation(
    adapter: ManagedDocumentsAdapter,
    documents: [UnifiedDocumentReference],
    onChange: @escaping @Sendable (UnifiedDocumentEditorModeObservation) async throws -> Void
) async throws {
    try await adapter.observeEditorModes(
        documents: documents, pollingInterval: .seconds(2), onChange: onChange)
}
