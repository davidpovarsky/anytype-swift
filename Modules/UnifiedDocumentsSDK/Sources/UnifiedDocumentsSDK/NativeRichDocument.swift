import PinkhaAnyHost

extension ManagedDocumentsAdapter {
    /// Additive discovery. Absence of the new explicit native declaration is
    /// unavailable, never permission to send a rich operation to an old route.
    public func nativeRichCapabilities(_ document: UnifiedDocumentReference) async throws
        -> AnyStructuralRichCapabilities {
        try requireScope(document)
        let identity = try await resolve(nativeObjectID: document.nativeObjectID)
        guard identity == document else { throw UnifiedDocumentFailure.invalidReference }
        guard let original = backend as? OriginalManagedDocumentsBackend else {
            throw AnyStructuralEditorError.unavailable
        }
        let backend = backend
        return try await original.service.structuralRichCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }

    /// Explicit typed-read discovery. It cannot be inferred from rich-write
    /// availability, runtime qualification or editor controls.
    public func nativeRichReadCapabilities(_ document: UnifiedDocumentReference) async throws
        -> AnyStructuralRichReadCapabilities {
        try requireScope(document)
        let identity = try await resolve(nativeObjectID: document.nativeObjectID)
        guard identity == document else { throw UnifiedDocumentFailure.invalidReference }
        guard let original = backend as? OriginalManagedDocumentsBackend else {
            throw AnyStructuralEditorError.unavailable
        }
        let backend = backend
        return try await original.service.structuralRichReadCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }


    /// Reads a typed rich window through the original selected native owner.
    /// Read capability and current authority are checked independently of
    /// mutation qualification. No writable Store, journal or epoch is created.
    public func readNativeRichDocument(_ document: UnifiedDocumentReference,
        epochCID: String? = nil
    ) async throws -> AnyStructuralRichReadObservation {
        try requireScope(document)
        let identity = try await resolve(nativeObjectID: document.nativeObjectID)
        guard identity == document else { throw UnifiedDocumentFailure.invalidReference }
        guard let original = backend as? OriginalManagedDocumentsBackend else {
            throw AnyStructuralEditorError.unavailable
        }
        let backend = backend
        return try await original.service.readStructuralRichDocument(objectID: document.nativeObjectID,
            epochCID: epochCID, authorize: { try await backend.validate() })
    }

    /// Borrow the original scoped structural Store and the caller's already-open
    /// journal. This adds no engine, account, session, store or outbox. Native
    /// mutation methods still recheck their own capability, account/run and ACL.
    ///
    /// The body owns the editor lifetime and remains suspended until it closes.
    /// Return/error retires and drains the original owner. A Store escaped from
    /// the body is revoked; it cannot keep writing after this scope ends.
    /// Use its readRich(), prepareRich(), commitRich() and
    /// richStatus() methods. Observe the returned native current window/receipt;
    /// neither this scope nor a callback is a remote/global acknowledgement.
    public func withNativeRichDocument<Value: Sendable>(
        _ document: UnifiedDocumentReference,
        journal: AnyStructuralIntentJournal,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        try requireScope(document)
        guard let original = backend as? OriginalManagedDocumentsBackend else {
            throw AnyStructuralEditorError.unavailable
        }
        let mode = try await editorMode(document)
        guard mode.mode == .structuralRequired else {
            throw AnyStructuralEditorError.unavailable
        }
        let read = try await nativeRichReadCapabilities(document)
        guard read.serviceAvailable else { throw AnyStructuralEditorError.unavailable }
        let capabilities = try await nativeRichCapabilities(document)
        guard capabilities.mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
        let backend = backend
        return try await original.service.withStructuralDocument(objectID: document.nativeObjectID,
            journal: journal, authorize: { try await backend.validate() }, body)
    }
}
