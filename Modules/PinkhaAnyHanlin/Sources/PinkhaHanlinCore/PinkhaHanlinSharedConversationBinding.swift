#if canImport(HanlinPersistenceAdapters)
import Foundation
import HanlinHostContracts
import HanlinPersistenceAdapters

/// A consumer lifetime for the ORIGINAL shared SQLite execution adapter.
/// The authenticated composition supplies an already admitted store and its
/// exact lease. This type never selects a directory, maps an account/Space,
/// creates a conversation, migrates history or grants a native tool.
@MainActor
public final class PinkhaHanlinSharedConversationBinding: HanlinConversationStore {
    public let session: HanlinHostSession
    private let execution: HanlinSharedExecutionConversationStore
    private let access: HanlinSharedConversationAccess
    private let validateSource: @MainActor @Sendable () throws -> Void
    private var revoked = false
    private weak var selectionOwner: PinkhaHanlinSharedConversationSelection?
    private var hasSelectionOwner = false

    public init(session: HanlinHostSession, store: HanlinSQLiteConversationStore,
                access: HanlinSharedConversationAccess,
                validateSource: @escaping @MainActor @Sendable () throws -> Void) throws {
        // Equal contexts are insufficient: revoking another equal lease would
        // leave the actual database writer live after the presentation retires.
        guard store.isBound(to: access), store.context == session.context,
              access.context == session.context else { throw HanlinHostError.staleContext }
        try validateSource()
        self.session = session
        self.execution = HanlinSharedExecutionConversationStore(store: store)
        self.access = access
        self.validateSource = validateSource
    }

    public func validate(for original: HanlinHostSession) throws {
        guard !revoked, session == original else { throw HanlinHostError.staleContext }
        try validateSelectionAuthority()
        try validateSource()
        // Native validation can retire this binding synchronously.
        guard !revoked, session == original else { throw HanlinHostError.staleContext }
        try validateSelectionAuthority()
    }

    /// Only the selecting original host can attach this live authority. A store
    /// already issued through another selection cannot be silently rebound.
    func bindSelection(_ selection: PinkhaHanlinSharedConversationSelection) throws {
        guard !revoked, !hasSelectionOwner || selectionOwner === selection else {
            throw HanlinHostError.staleContext
        }
        try selection.validateAuthority()
        selectionOwner = selection
        hasSelectionOwner = true
        try validate(for: session)
    }

    private func validateSelectionAuthority() throws {
        guard hasSelectionOwner else { return }
        guard let selectionOwner else {
            revoke()
            throw HanlinHostError.staleContext
        }
        do { try selectionOwner.validateAuthority() }
        catch is CancellationError { throw CancellationError() }
        catch {
            revoke()
            throw error
        }
        guard !revoked else { throw HanlinHostError.staleContext }
    }

    public func revoke() {
        guard !revoked else { return }
        revoked = true
        access.revoke()
    }

    public func load(_ id: UUID, namespace: HanlinConversationNamespace) async throws -> HanlinConversationRecord? {
        try validate(namespace, conversationID: id)
        let record = try await execution.load(id, namespace: namespace)
        try validate(namespace, conversationID: id)
        return record
    }

    public func save(_ record: HanlinConversationRecord, replacing revision: UInt64?) async throws {
        try validate(record.namespace, conversationID: record.conversationID)
        try await execution.save(record, replacing: revision)
        // A write can have committed before retirement. Do not publish a stale
        // success; the original store/CAS and AgentSession retain reconciliation.
        try validate(record.namespace, conversationID: record.conversationID)
    }

    public func delete(_ id: UUID, namespace: HanlinConversationNamespace, replacing revision: UInt64) async throws {
        try validate(namespace, conversationID: id)
        try await execution.delete(id, namespace: namespace, replacing: revision)
        try validate(namespace, conversationID: id)
    }

    private func validate(_ namespace: HanlinConversationNamespace, conversationID: UUID) throws {
        guard namespace == session.context.namespace, conversationID == session.conversationID else {
            throw HanlinHostError.staleContext
        }
        try validate(for: session)
        try Task.checkCancellation()
    }
}
#endif
