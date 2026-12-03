import PinkhaAnyHost

extension ManagedDocumentsAdapter {
    /// Uses the original read-only service on the already selected owner. It
    /// does not enter the writable Store scope or require mutation activation.
    public func readNativeStructuralAssetReferences(_ document: UnifiedDocumentReference,
        epochCID: String
    ) async throws -> AnyStructuralManagedAssetReferenceRead {
        let original = try await structuralAssetBackend(document)
        let backend = backend
        return try await original.service.readStructuralAssetReferences(objectID: document.nativeObjectID,
            epochCID: epochCID, authorize: { try await backend.validate() })
    }

    public func nativeStructuralAssetReadCapabilities(_ document: UnifiedDocumentReference) async throws
        -> AnyStructuralManagedAssetReadCapabilities {
        let original = try await structuralAssetBackend(document)
        let backend = backend
        return try await original.service.structuralAssetReadCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }
    public func nativeStructuralAssetAppendCapabilities(_ document: UnifiedDocumentReference) async throws
        -> AnyStructuralManagedAssetAppendCapabilities {
        let original = try await structuralAssetBackend(document)
        let backend = backend
        return try await original.service.structuralAssetAppendCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }
    public func nativeStructuralAssetReferenceCapabilities(_ document: UnifiedDocumentReference) async throws
        -> AnyStructuralManagedAssetReferenceCapabilities {
        let original = try await structuralAssetBackend(document)
        let backend = backend
        return try await original.service.structuralAssetReferenceCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }

    private func structuralAssetBackend(_ document: UnifiedDocumentReference) async throws -> OriginalManagedDocumentsBackend {
        try requireScope(document)
        let identity = try await resolve(nativeObjectID: document.nativeObjectID)
        guard identity == document else { throw UnifiedDocumentFailure.invalidReference }
        guard let original = backend as? OriginalManagedDocumentsBackend else { throw AnyStructuralEditorError.unavailable }
        return original
    }

    /// Borrows the existing scoped Store/journal/owner. This scope grants no
    /// append/reference permission: each actual phase discovers its independent
    /// capability and rechecks native run, current authority and session. Local
    /// retainAssetAppend is explicitly not a native preparation or acceptance.
    /// Append and reference are separate operations/ACKs; there is no cross-
    /// dataset transaction. Return/error retires and drains this original owner.
    public func withNativeStructuralAssets<Value: Sendable>(
        _ document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        let original = try await structuralAssetBackend(document)
        let mode = try await editorMode(document)
        guard mode.mode == .structuralRequired else { throw AnyStructuralEditorError.unavailable }
        let backend = backend
        return try await original.service.withStructuralDocument(objectID: document.nativeObjectID,
            journal: journal, authorize: { try await backend.validate() }, body)
    }
}
