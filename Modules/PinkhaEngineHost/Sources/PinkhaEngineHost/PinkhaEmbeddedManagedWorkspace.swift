#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import PinkhaAnyNative
import PinkhaAnyHost

/// A presentation of the existing native owner. No endpoint, token, recovery
/// phrase, journal path or independent engine is exposed to the application.
@MainActor
public final class PinkhaEmbeddedManagedWorkspace {
    public struct Scope: Sendable, Equatable {
        public let accountID: String
        public let spaceID: String
        public let engineStartedAt: String
        public let generation: UUID
    }

    public struct Document: Sendable, Equatable, Identifiable {
        public let id: String
        public let title: String
    }

    public struct Page: Sendable {
        public let documents: [Document]
        public let nextCursor: String?
    }

    public typealias CreationRecoveryState = AnyManagedWorkspaceCreationRecoveryState

    public struct CreationReceipt: Sendable, Equatable {
        public let creationID: UUID
        public let objectID: String
        public let firstParagraphID: String
        public let state: CreationRecoveryState
    }

    public struct CreationRecovery: Sendable, Equatable {
        public let creationID: UUID
        public let state: CreationRecoveryState
        public let objectID: String?
        public let firstParagraphID: String?
        public var canResumeOriginal: Bool { state.canResumeOriginal }
        public var receipt: CreationReceipt? {
            guard state == .complete || state == .completeModified,
                  let objectID, let firstParagraphID else { return nil }
            return .init(creationID: creationID, objectID: objectID,
                         firstParagraphID: firstParagraphID, state: state)
        }
    }

    public struct PendingCreation: Sendable, Equatable, Identifiable {
        public var id: UUID { creationID }
        public let creationID: UUID
        public let fingerprint: String
        public let objectID: String?
        public let contract: String
        public var requiresOriginalInputForReconciliation: Bool { contract != "pinkha-managed-document-creation-v2" }
    }

    public let scope: Scope
    public var displayName: String { workspace.displayName }
    public var isCurrent: Bool { workspace.isCurrent }
    private let workspace: AnyNativeManagedWorkspace

    init(_ workspace: AnyNativeManagedWorkspace) {
        self.workspace = workspace
        self.scope = .init(accountID: workspace.scope.accountID, spaceID: workspace.scope.spaceID,
            engineStartedAt: workspace.scope.engineStartedAt, generation: workspace.scope.generation)
    }

    @discardableResult
    public func register(revoke: @escaping @MainActor () -> Void,
                         drain: @escaping @MainActor () async -> Void) throws -> UUID {
        try workspace.register(revoke: revoke, drain: drain)
    }

    public func unregister(_ token: UUID) { workspace.unregister(token) }

    public func validate() async throws { try await workspace.validate() }

    /// The existing paragraph document protocol is unchanged and rejects any
    /// alternate route, account/Space or ambiguous path component.
    public func request(method: String, path: [String], body: Data?) async throws -> Data {
        try await workspace.request(method: method, path: path, body: body)
    }

    /// A live keyset page, not a frozen cross-page snapshot. Empty pages can have
    /// continuations. A continuation may encode an ordinary native root ID in
    /// the authorized Space; it never carries that root's title or body.
    public func list(after cursor: String? = nil) async throws -> Page {
        let page = try await workspace.list(after: cursor)
        return .init(documents: page.documents.map { .init(id: $0.id, title: $0.title) },
                     nextCursor: page.nextCursor)
    }

    /// The caller presents explicit server-readable-storage consent and retains
    /// this exact creation ID/input until a native receipt or reconciliation.
    public func create(creationID: UUID, title: String,
                       initialParagraph: String) async throws -> CreationReceipt {
        let receipt = try await workspace.create(creationID: creationID, title: title,
                                                 initialParagraph: initialParagraph)
        return .init(creationID: receipt.creationID, objectID: receipt.objectID,
                     firstParagraphID: receipt.firstParagraphID, state: receipt.state)
    }

    /// Reuses the original journal identities. Nil means unresolved; it never
    /// means that a new ID or another native POST is safe.
    public func reconcile(creationID: UUID, title: String,
                          initialParagraph: String) async throws -> CreationReceipt? {
        guard let receipt = try await workspace.reconcile(creationID: creationID, title: title,
                                                          initialParagraph: initialParagraph) else { return nil }
        return .init(creationID: receipt.creationID, objectID: receipt.objectID,
                     firstParagraphID: receipt.firstParagraphID, state: receipt.state)
    }

    /// Read-only recovery using retained metadata, even when title/body is no
    /// longer in memory. Legacy v1 results remain explicitly unresolved.
    public func creationRecovery(creationID: UUID) async throws -> CreationRecovery {
        let result = try await workspace.creationRecovery(creationID: creationID)
        return .init(creationID: result.creationID, state: result.state,
                     objectID: result.objectID, firstParagraphID: result.firstParagraphID)
    }

    /// Separate explicit action. Requires matching original input and a fresh
    /// partial native receipt. The server refuses absent/unknown intents under
    /// its creation lock; this operation never falls back to a fresh create.
    public func resumeOriginalCreation(creationID: UUID, title: String,
                                       initialParagraph: String) async throws -> CreationReceipt {
        let receipt = try await workspace.resumeOriginalCreation(creationID: creationID,
            title: title, initialParagraph: initialParagraph)
        return .init(creationID: receipt.creationID, objectID: receipt.objectID,
                     firstParagraphID: receipt.firstParagraphID, state: receipt.state)
    }

    public func pendingCreations() async throws -> [PendingCreation] {
        try await workspace.pendingCreations().map {
            .init(creationID: $0.creationID, fingerprint: $0.fingerprint, objectID: $0.objectID, contract: $0.contract)
        }
    }

    /// Consumer resolves ordinary dirty/pending navigation before this call.
    /// Forced background/session teardown is owned by the native root.
    public func requestClose() async { await workspace.requestClose() }
}
#endif
