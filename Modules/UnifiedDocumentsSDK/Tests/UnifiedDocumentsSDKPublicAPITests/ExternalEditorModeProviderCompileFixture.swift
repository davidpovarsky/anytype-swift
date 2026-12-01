import Foundation
import UnifiedDocumentsSDK

// Compile-only external consumer fixture. Ordinary import must permit a host
// to implement the optional provider and construct its public DATA result.
// This is intentionally not a runtime test or native authority assertion.
private struct ExternalEditorModeProviderCompileFixture: UnifiedDocumentEditorModeProviding {
    let mode: UnifiedDocumentEditorMode
    let nativeFrontier: [String]
    let engineStartedAt: String
    let ownerGeneration: UUID

    func editorMode(
        _ document: UnifiedDocumentReference
    ) async throws -> UnifiedDocumentEditorModeObservation {
        UnifiedDocumentEditorModeObservation(
            document: document,
            mode: mode,
            nativeFrontier: nativeFrontier,
            engineStartedAt: engineStartedAt,
            ownerGeneration: ownerGeneration
        )
    }
}
