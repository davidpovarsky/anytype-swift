import Foundation
import UnifiedDocumentsSDK
import PinkhaAnyEngine

/// External consumers can explicitly choose status after an uncertain attach.
/// Compilation of this function is API coverage, not a native runtime result.
func originalAttachmentStatus(adapter: ManagedDocumentsAdapter, snapshot: UnifiedDocumentSnapshot,
                              operationID: UUID, fileURL: URL, name: String, mime: String,
                              consent: Bool) async throws -> AnyManagedAssetReference? {
    try await adapter.reconcileAssetAttachment(to: snapshot, operationID: operationID,
        fileURL: fileURL, name: name, mime: mime, serverReadableConsent: consent)
}
