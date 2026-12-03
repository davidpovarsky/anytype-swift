import Foundation
import UnifiedDocumentsSDK
import PinkhaAnyHost

// External-module compile witness. It is never a fabricated native execution.
private func originalRichConsumer(
    adapter: ManagedDocumentsAdapter, document: UnifiedDocumentReference,
    journal: AnyStructuralIntentJournal, blockID: String, source: String
) async throws -> AnyStructuralRichOperationObservation {
    let capability = try await adapter.nativeRichCapabilities(document)
    guard capability.mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
    return try await adapter.withNativeRichDocument(document, journal: journal) { store in
        let read = try await store.readTorahQuoteInsertions()
        let operation = try AnyStructuralRichOperation.setInline(blockID: blockID,
            sourceInlineMarkdown: source, sourceRangeUTF16: NSRange(location: 0, length: 0),
            replacementInlineMarkdown: "**חדש** ")
        let input = try AnyStructuralRichCaptureRequest(read: read, objectID: document.nativeObjectID,
            operation: operation)
        let prepared = try await store.prepareRich(input)
        if prepared.phase == .prepared { return try await store.commitRich(operationID: input.operationID) }
        return try await store.richStatus(operationID: input.operationID)
    }
}
