#if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// A separately compiled synthetic fixture phase, never native authority or a
/// capability declaration. Every borrowed store retains the original owner.
@_spi(ManagedCompleteNativeAcceptance)
public enum AnyManagedCompleteNativeAcceptancePhase: Sendable, Equatable {
    case bootstrap
    case body
}

enum AnyManagedCompleteNativeCapabilityCheck {
    static func requireFalse(_ value: AnyJSON) throws {
        let complete = try AnyStructuralCompleteWindowCapabilities(value)
        try complete.requireService()
        guard value["contract"]?.string == AnyStructuralContract.transport,
              value["serviceContract"]?.string == AnyStructuralContract.service,
              value["activationContract"]?.string == AnyStructuralContract.activation,
              value["discoveryContract"]?.string == AnyStructuralContract.discovery,
              value["keyboardContract"]?.string == AnyStructuralContract.keyboard,
              value["groupGrammar"]?.string == AnyStructuralContract.grammar,
              value["requiresExplicitEpoch"]?.bool == true, value["inverse"]?.bool == true,
              value["runtimeQualified"]?.bool == false,
              value["keyboardActivated"]?.bool == false,
              value["torahQuoteRuntimeQualified"]?.bool == false,
              value["torahQuoteActivated"]?.bool == false,
              value["completeWindowRuntimeQualified"]?.bool == false,
              value["completeWindowActivated"]?.bool == false else {
            throw AnyStructuralEditorError.invalidContract("synthetic complete native declarations")
        }
    }
}

extension AnyManagedWorkspaceService {
    /// Test SPI only. The original renderer fixture creates the fresh protected
    /// account/data owner and checks the actual linked 884 runtime on each call.
    /// A nonce only labels that fixture. It grants no account/document access.
    /// No client, Store, journal or detached task may escape this callback.
    @_spi(ManagedCompleteNativeAcceptance)
    public func withManagedCompleteNativeAcceptance<Value: Sendable>(
        objectID: String, journal: AnyStructuralIntentJournal, nonce: String,
        phase: AnyManagedCompleteNativeAcceptancePhase,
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
            let store = try await AnyStructuralDocumentStore.connectForManagedCompleteNativeAcceptance(
                client: documents.client, session: documents.owner, objectID: objectID,
                networkID: documents.binding.networkID, journal: journal,
                nonce: nonce, phase: phase, authorize: permission)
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
