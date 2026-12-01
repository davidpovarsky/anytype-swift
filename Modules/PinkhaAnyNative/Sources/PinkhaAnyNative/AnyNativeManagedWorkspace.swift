import Foundation
import PinkhaAnyHost
import PinkhaAnyEngine
import PinkhaAnyUI

/// The custom workspace mounted by the existing Any account/Space root. It
/// retains the original native service and presentation lifetime, not an engine.
@MainActor
public final class AnyNativeManagedWorkspace {
    public let scope: AnyManagedDocumentTransport.Scope
    public let displayName: String
    public var isCurrent: Bool { active && lifetime.isActive }
    private let service: AnyManagedWorkspaceService
    private let lifetime: AnyUIPresentationLifetime
    private let closeWorkspace: @MainActor () async -> Void
    private var active = true
    private var calls: [UUID: @Sendable () -> Void] = [:]
    private var drainWaiters: [CheckedContinuation<Void, Never>] = []
    private var registration: UUID?

    init(service: AnyManagedWorkspaceService, displayName: String,
         lifetime: AnyUIPresentationLifetime,
         closeWorkspace: @escaping @MainActor () async -> Void) throws {
        self.scope = service.scope
        self.service = service
        self.displayName = displayName
        self.lifetime = lifetime
        self.closeWorkspace = closeWorkspace
        registration = try lifetime.register(revoke: { [weak self] in self?.revoke() },
                                              drain: { [weak self] in await self?.drain() })
    }

    /// Consumer revocation runs synchronously before this root starts draining.
    /// Consumers should not await these same native operations from their drain.
    @discardableResult
    public func register(revoke: @escaping @MainActor () -> Void,
                         drain: @escaping @MainActor () async -> Void) throws -> UUID {
        try requireCurrent()
        return try lifetime.register(revoke: revoke, drain: drain)
    }

    public func unregister(_ token: UUID) { lifetime.unregister(token) }

    public func validate() async throws {
        try await perform { service in try await service.validate() }
    }

    public func request(method: String, path: [String], body: Data?) async throws -> Data {
        try await perform { service in try await service.request(method: method, path: path, body: body) }
    }

    public func list(after cursor: String? = nil) async throws -> AnyManagedWorkspacePage {
        try await perform { service in try await service.list(after: cursor) }
    }

    public func create(creationID: UUID, title: String,
                       initialParagraph: String) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await perform { service in
            try await service.create(creationID: creationID, title: title, initialParagraph: initialParagraph)
        }
    }

    public func reconcile(creationID: UUID, title: String,
                          initialParagraph: String) async throws -> AnyManagedWorkspaceCreationReceipt? {
        try await perform { service in
            try await service.reconcile(creationID: creationID, title: title, initialParagraph: initialParagraph)
        }
    }

    public func creationRecovery(creationID: UUID) async throws -> AnyManagedWorkspaceCreationRecovery {
        try await perform { service in try await service.creationRecovery(creationID: creationID) }
    }

    public func resumeOriginalCreation(creationID: UUID, title: String,
                                       initialParagraph: String) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await perform { service in
            try await service.resumeOriginalCreation(creationID: creationID, title: title,
                                                     initialParagraph: initialParagraph)
        }
    }

    public func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] {
        try await perform { service in try await service.pendingCreations() }
    }

    /// Call only after the consumer has resolved ordinary dirty/pending navigation.
    /// Forced background/sign-out revocation belongs to the existing root and
    /// bypasses consumer prompts. This close is deliberately outside perform:
    /// putting a close inside its own drain would create a dependency cycle.
    public func requestClose() async { await closeWorkspace() }

    private func perform<Value: Sendable>(
        _ operation: @escaping @Sendable (AnyManagedWorkspaceService) async throws -> Value
    ) async throws -> Value {
        try requireCurrent()
        try Task.checkCancellation()
        let id = UUID(), service = service
        let work = Task<Value, Error> { try await operation(service) }
        calls[id] = { work.cancel() }
        defer { finish(id) }
        do {
            let value = try await withTaskCancellationHandler {
                try await work.value
            } onCancel: { work.cancel() }
            try Task.checkCancellation()
            // No suspension between this MainActor owner check and delivery.
            try requireCurrent()
            return value
        } catch {
            if isCurrent, Self.revokesWorkspace(error) {
                lifetime.revoke()
                // Root close drains this call after its terminal throw. It does
                // not run inside this operation's own awaited task.
                Task { @MainActor in await closeWorkspace() }
            }
            throw error
        }
    }

    private func requireCurrent() throws {
        guard isCurrent else { throw AnyHostError.sessionClosed }
    }

    private func revoke() {
        guard active else { return }
        active = false
        for cancel in calls.values { cancel() }
    }

    private func drain() async {
        revoke()
        if !calls.isEmpty {
            await withCheckedContinuation { drainWaiters.append($0) }
        }
    }

    private func finish(_ id: UUID) {
        calls.removeValue(forKey: id)
        if calls.isEmpty {
            let waiters = drainWaiters
            drainWaiters.removeAll()
            for waiter in waiters { waiter.resume() }
        }
    }

    private static func revokesWorkspace(_ error: any Error) -> Bool {
        switch error {
        case AnyHostError.sessionClosed, AnyHostError.engineRestarted, AnyHostError.wrongWorkspace,
             AnyEngineError.accountChanged:
            return true
        case AnyEngineError.http(let status, let code):
            // A reader/writer downgrade may require reopening as a reader. Never
            // keep old account content mounted after native authority is refused.
            return status == 401 || status == 403 || code.hasPrefix("auth.binding")
        default:
            return false
        }
    }
}
