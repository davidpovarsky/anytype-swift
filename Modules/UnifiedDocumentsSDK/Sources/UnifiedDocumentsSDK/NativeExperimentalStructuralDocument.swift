import PinkhaAnyEngine
import PinkhaAnyHost

extension ManagedDocumentsAdapter {
    /// Observes native configuration and its current service subset. It does
    /// not manufacture a startup/owner selection or change old qualification.
    public func nativeManagedExperimentalStructuralCapabilities(_ document: UnifiedDocumentReference) async throws
        -> AnyManagedExperimentalStructuralCapabilities {
        let original = try await experimentalStructuralBackend(document, requiresStructuralMode: false)
        let backend = backend
        return try await original.service.managedExperimentalStructuralCapabilities(objectID: document.nativeObjectID,
            authorize: { try await backend.validate() })
    }

    /// Explicit original keyboard/complete Store borrow for a selected native
    /// owner. Opening grants no activation/inverse/quote mutation and creates
    /// no epoch. Every operation uses its original native capture and journal.
    public func withNativeExperimentalStructuralDocument<Value: Sendable>(
        _ document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        try await withExperimentalStructuralFamily(document, journal: journal,
            experimentalOwner: experimentalOwner, family: .keyboard, body)
    }

    /// Same ordinary rich scope with explicit selected-owner admission. The
    /// existing overload and mutationQualified properties remain unchanged.
    public func withNativeRichDocument<Value: Sendable>(
        _ document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        try await withExperimentalStructuralFamily(document, journal: journal,
            experimentalOwner: experimentalOwner, family: .rich, body)
    }

    /// Append and reference retain distinct native operations and ACKs. This
    /// scope requires append admission; reference additionally checks its own
    /// captured and current family before every native reference mutation.
    public func withNativeStructuralAssets<Value: Sendable>(
        _ document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        try await withExperimentalStructuralFamily(document, journal: journal,
            experimentalOwner: experimentalOwner, family: .assetAppend, body)
    }

    /// Only the original ANY Markdown replace-source family; this is not
    /// Heart table topology, cell editing or a conversion between table forms.
    public func withNativeTableSource<Value: Sendable>(
        _ document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        try await withExperimentalStructuralFamily(document, journal: journal,
            experimentalOwner: experimentalOwner, family: .tableSource, body)
    }

    /// The native original descriptor/definition/owner fences remain intact.
    /// A relation ACK is not target-liveness or graph-wide atomicity evidence.
    public func withNativeRelationValues<Value: Sendable>(
        _ document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        try await withExperimentalStructuralFamily(document, journal: journal,
            experimentalOwner: experimentalOwner, family: .relationValue, body)
    }

    private func experimentalStructuralBackend(_ document: UnifiedDocumentReference,
        requiresStructuralMode: Bool
    ) async throws -> OriginalManagedDocumentsBackend {
        try requireScope(document)
        let identity = try await resolve(nativeObjectID: document.nativeObjectID)
        guard identity == document else { throw UnifiedDocumentFailure.invalidReference }
        guard let original = backend as? OriginalManagedDocumentsBackend else {
            throw AnyStructuralEditorError.unavailable
        }
        if requiresStructuralMode {
            let mode = try await editorMode(document)
            guard mode.mode == .structuralRequired else { throw AnyStructuralEditorError.unavailable }
        }
        return original
    }

    private func withExperimentalStructuralFamily<Value: Sendable>(
        _ document: UnifiedDocumentReference, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        family: AnyManagedStructuralWriterContract,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        let original = try await experimentalStructuralBackend(document, requiresStructuralMode: true)
        let backend = backend
        return try await original.service.withStructuralDocument(objectID: document.nativeObjectID,
            journal: journal, experimentalOwner: experimentalOwner, requiredContract: family,
            authorize: { try await backend.validate() }, body)
    }
}
