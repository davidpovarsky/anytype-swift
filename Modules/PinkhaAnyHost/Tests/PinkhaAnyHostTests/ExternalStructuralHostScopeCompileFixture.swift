import PinkhaAnyHost

/// Ordinary-import compilation evidence only. This file never manufactures a
/// runtime, service, journal, capability response, or native authority.
enum ExternalStructuralHostScopeCompileFixture {
    static func open(
        service: AnyManagedWorkspaceService,
        objectID: String,
        journal: AnyStructuralIntentJournal,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralOperationState {
        try await service.withStructuralDocument(
            objectID: objectID, journal: journal, authorize: authorize
        ) { store in
            try await store.open()
        }
    }

    static func retire(_ store: AnyStructuralDocumentStore) async {
        await store.revokeAndDrain()
    }
}
