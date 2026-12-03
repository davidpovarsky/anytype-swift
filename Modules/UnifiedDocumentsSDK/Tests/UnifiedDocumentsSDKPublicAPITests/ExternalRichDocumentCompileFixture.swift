import Foundation
import UnifiedDocumentsSDK
import PinkhaAnyHost

// External-module compile witness. It is never a fabricated native execution.
private func originalRichConsumer(
    adapter: ManagedDocumentsAdapter, document: UnifiedDocumentReference,
    journal: AnyStructuralIntentJournal, blockID: String, source: String
) async throws -> AnyStructuralRichOperationObservation {
    let readCapability = try await adapter.nativeRichReadCapabilities(document)
    guard readCapability.serviceAvailable else { throw AnyStructuralEditorError.unavailable }
    let capability = try await adapter.nativeRichCapabilities(document)
    guard capability.mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
    return try await adapter.withNativeRichDocument(document, journal: journal) { store in
        let typed = try await store.readRich()
        let read = typed.window
        _ = typed.style(for: blockID)
        let operation = try AnyStructuralRichOperation.setInline(blockID: blockID,
            sourceInlineMarkdown: source, sourceRangeUTF16: NSRange(location: 0, length: 0),
            replacementInlineMarkdown: "**חדש** ")
        let input = try AnyStructuralRichCaptureRequest(read: read, objectID: document.nativeObjectID,
            operation: operation)
        let prepared = try await store.prepareRich(input)
        let observation: AnyStructuralRichOperationObservation
        if prepared.phase == .prepared { observation = try await store.commitRich(operationID: input.operationID) }
        else { observation = try await store.richStatus(operationID: input.operationID) }
        if let current = observation.current {
            let fresh = try await store.readRich(epochCID: current.editor.epochCID)
            try fresh.requireSameWindow(current)
        }
        return observation
    }
}
