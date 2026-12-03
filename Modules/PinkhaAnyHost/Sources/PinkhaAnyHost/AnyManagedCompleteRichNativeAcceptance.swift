#if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
import PinkhaAnyEngine
import PinkhaAnyIntegration

enum AnyManagedCompleteRichNativeCapabilityCheck {
    static func requireFalse(_ value: AnyJSON) throws {
        try AnyManagedCompleteNativeCapabilityCheck.requireFalse(value)
        let mutation = try AnyStructuralRichCapabilities(value)
        try mutation.requireService()
        try AnyStructuralRichReadCapabilities(value).requireService()
        guard !mutation.runtimeQualified, !mutation.activated else {
            throw AnyStructuralEditorError.invalidContract("synthetic rich native declarations")
        }
    }
}
#endif

#if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
extension AnyManagedWorkspaceService {
    /// Separate synthetic rich fixture admission. The caller verifies its exact
    /// linked native profile and fresh account owner on EVERY authorization.
    /// This borrows the original session/Store/journal and grants only read and
    /// the five closed rich operations. It grants no keyboard/bootstrap route,
    /// production capability or reusable writer lease.
    @_spi(ManagedCompleteRichNativeAcceptance)
    public func withManagedCompleteRichNativeAcceptance<Value: Sendable>(
        objectID: String, journal: AnyStructuralIntentJournal, nonce: String,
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
            let permission: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await documents.client.requireNativeAccountRun(documents.binding)
                try await authorize()
                try await lease.validate()
            }
            try await permission()
            try await documents.requireManagedObject(id: objectID, authorize: permission)
            let store = try await AnyStructuralDocumentStore.connectForManagedCompleteRichNativeAcceptance(
                client: documents.client, session: documents.owner, objectID: objectID,
                networkID: documents.binding.networkID, journal: journal,
                nonce: nonce, authorize: permission)
            do {
                let value = try await body(store)
                await store.revokeAndDrain()
                try await permission()
                return value
            } catch {
                await store.revokeAndDrain()
                throw error
            }
        }
    }
}
#endif
