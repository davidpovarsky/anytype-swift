import PinkhaAnyHost

extension ManagedDocumentsAdapter {
    public func readNativeStructuralWindow(_ document: UnifiedDocumentReference, epochCID: String) async throws -> AnyTorahQuoteRead {
        let original = try await tableRelationBackend(document)
        let backend = backend
        return try await original.service.readStructuralWindow(objectID: document.nativeObjectID,
            epochCID: epochCID, authorize: { try await backend.validate() })
    }
    public func readNativeStructuralProperties(_ document: UnifiedDocumentReference, policy: AnyNativePropertyPolicy,
        catalog: AnyNativePropertyCatalog? = nil
    ) async throws -> AnyNativePropertySnapshot {
        let original = try await tableRelationBackend(document)
        let backend = backend
        return try await original.service.readStructuralProperties(objectID: document.nativeObjectID,
            policy: policy, catalog: catalog, authorize: { try await backend.validate() })
    }
    public func readNativeStructuralPropertyCatalog(_ document: UnifiedDocumentReference, policy: AnyNativePropertyPolicy
    ) async throws -> AnyNativePropertyCatalog {
        let original = try await tableRelationBackend(document)
        let backend = backend
        return try await original.service.readStructuralPropertyCatalog(objectID: document.nativeObjectID,
            policy: policy, authorize: { try await backend.validate() })
    }
    public func nativeStructuralWindowReadCapabilities(_ document: UnifiedDocumentReference) async throws -> AnyStructuralWindowReadCapabilities {
        let original = try await tableRelationBackend(document)
        let backend = backend
        return try await original.service.structuralWindowReadCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }
    public func nativeStructuralPropertyReadCapabilities(_ document: UnifiedDocumentReference) async throws -> AnyStructuralPropertyReadCapabilities {
        let original = try await tableRelationBackend(document)
        let backend = backend
        return try await original.service.structuralPropertyReadCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }
    public func nativeTableSourceCapabilities(_ document: UnifiedDocumentReference) async throws -> AnyStructuralTableSourceCapabilities {
        let original = try await tableRelationBackend(document)
        let backend = backend
        return try await original.service.structuralTableSourceCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }

    /// Borrows the existing owner/Store/journal. Read APIs above never enter
    /// this writable scope. Every native phase independently rechecks current
    /// capability, account/run and authorization; this closure grants no lease.
    public func withNativeTableSource<Value: Sendable>(_ document: UnifiedDocumentReference,
        journal: AnyStructuralIntentJournal,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        let original = try await tableRelationBackend(document)
        let backend = backend
        let mode = try await editorMode(document)
        guard mode.mode == .structuralRequired else { throw AnyStructuralEditorError.unavailable }
        let capabilities = try await original.service.structuralTableSourceCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
        guard capabilities.mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
        return try await original.service.withStructuralDocument(objectID: document.nativeObjectID, journal: journal,
            authorize: { try await backend.validate() }, body)
    }

    public func nativeRelationValueCapabilities(_ document: UnifiedDocumentReference) async throws -> AnyStructuralRelationValueCapabilities {
        let original = try await tableRelationBackend(document)
        let backend = backend
        return try await original.service.structuralRelationValueCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }

    public func withNativeRelationValues<Value: Sendable>(_ document: UnifiedDocumentReference,
        journal: AnyStructuralIntentJournal,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        let original = try await tableRelationBackend(document)
        let backend = backend
        let mode = try await editorMode(document)
        guard mode.mode == .structuralRequired else { throw AnyStructuralEditorError.unavailable }
        let capabilities = try await original.service.structuralRelationValueCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
        guard capabilities.mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
        return try await original.service.withStructuralDocument(objectID: document.nativeObjectID, journal: journal,
            authorize: { try await backend.validate() }, body)
    }

    private func tableRelationBackend(_ document: UnifiedDocumentReference) async throws -> OriginalManagedDocumentsBackend {
        try requireScope(document)
        let identity = try await resolve(nativeObjectID: document.nativeObjectID)
        guard identity == document else { throw UnifiedDocumentFailure.invalidReference }
        guard let original = backend as? OriginalManagedDocumentsBackend else { throw AnyStructuralEditorError.unavailable }
        return original
    }
}
