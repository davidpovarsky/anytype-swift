import UnifiedDocumentsSDK
import PinkhaAnyHost

/// Public API compile witness only. No journal or mutable Store is required.
func originalRichReadOnlyConsumer(adapter: ManagedDocumentsAdapter,
                                  document: UnifiedDocumentReference,
                                  epochCID: String?) async throws -> AnyStructuralRichReadObservation {
    let read = try await adapter.readNativeRichDocument(document, epochCID: epochCID)
    _ = read.styles
    try read.requireSameWindow(read)
    return read
}
