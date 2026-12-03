#if DEBUG && PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE
import PinkhaAnyEngine
import PinkhaAnyIntegration

extension AnyManagedWorkspaceService {
    /// Test-only borrow of the original embedded managed document owner.
    /// The concrete native fixture must validate its actual retained runtime
    /// generation, endpoint, network and exact profile in authorize. A nonce
    /// labels that owned fixture; it grants no account or document authority.
    ///
    /// No client, journal, store or detached work may escape this callback.
    /// The production withStructuralDocument path still requires qualified
    /// capabilities; only this separately compiled fixture expects false.
    func withManagedStructuralNativeAcceptance<Value: Sendable>(
        objectID: String,
        journal: AnyStructuralIntentJournal,
        nonce: String,
        authorize: @escaping @Sendable () async throws -> Void,
        _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
    ) async throws -> Value {
        _ = try AnyStructuralContract.id(objectID)
        try documents.requireWorkspace(journal.workspace)
        guard AnyStructuralContract.exact(journal.networkID, documents.binding.networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        let documents = documents
        return try await documents.owner.perform { lease in
            let scopedAuthorize: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize()
                try await lease.validate()
            }
            try await scopedAuthorize()
            try await documents.requireManagedObject(id: objectID, authorize: scopedAuthorize)
            let store = try await AnyStructuralDocumentStore.connectForManagedNativeAcceptance(
                client: documents.client, session: documents.owner, objectID: objectID,
                networkID: documents.binding.networkID, journal: journal, nonce: nonce,
                authorize: scopedAuthorize)
            do {
                let value = try await body(store)
                await store.revokeAndDrain()
                try await scopedAuthorize()
                return value
            } catch {
                await store.revokeAndDrain()
                throw error
            }
        }
    }
}
#endif
