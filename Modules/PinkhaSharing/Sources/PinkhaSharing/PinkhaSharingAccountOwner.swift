import Foundation

/// A common account-change fence for sharing work. Native ACL checks remain mandatory.
public actor PinkhaSharingAccountOwner {
    public static let shared = PinkhaSharingAccountOwner()

    public struct TemporaryOpening: Sendable {
        fileprivate let engine: PinkhaSharingEngine
        fileprivate let accountID: String
        fileprivate let generation: UUID
    }

    /// The application owns the decision. Only this actor can revoke the
    /// generation while it is being closed. These callbacks must never suspend.
    public struct EngineReservation: Sendable {
        fileprivate let engine: PinkhaSharingEngine
        fileprivate let generation: UUID
        fileprivate let id: UUID
    }

    private struct Decision: Sendable {
        let id = UUID()
        let published: @Sendable () -> Bool
        let revoke: @Sendable () -> Void
    }

    private struct Account {
        var decision: Decision? = nil
        let id: String
        let generation: UUID
        var temporary = false
        var closing = false
        var calls: [UUID: @Sendable () -> Void] = [:]
        var waiters: [CheckedContinuation<Void, Never>] = []
    }
    private var accounts: [PinkhaSharingEngine: Account] = [:]

    public init() {}

    public func didOpen(engine: PinkhaSharingEngine, accountID: String) throws {
        guard PinkhaSharingScope.validID(accountID) else { throw PinkhaSharingError.invalidInput }
        if let old = accounts[engine] {
            guard !old.closing, old.id == accountID else { throw PinkhaSharingError.staleContext }
            accounts[engine]?.temporary = false
            return
        }
        accounts[engine] = Account(id: accountID, generation: UUID())
    }

    /// An already established account needs no rollback. Another pending opening owns its own decision.
    public func openTemporarily(engine: PinkhaSharingEngine, accountID: String) throws -> TemporaryOpening? {
        guard PinkhaSharingScope.validID(accountID) else { throw PinkhaSharingError.invalidInput }
        if let current = accounts[engine] {
            guard !current.closing, current.id == accountID else { throw PinkhaSharingError.staleContext }
            guard !current.temporary else { throw PinkhaSharingError.busy }
            return nil
        }
        let generation = UUID()
        accounts[engine] = Account(id: accountID, generation: generation, temporary: true)
        return TemporaryOpening(engine: engine, accountID: accountID, generation: generation)
    }

    /// Bind an existing generation as well as one created by the transition.
    /// Authentication may independently adopt a temporary account via didOpen.
    public func reserveForEngineChange(engine: PinkhaSharingEngine, accountID: String,
        published: @escaping @Sendable () -> Bool,
        revoke: @escaping @Sendable () -> Void) throws -> EngineReservation {
        guard accounts[engine]?.decision == nil else { throw PinkhaSharingError.busy }
        if let old = accounts[engine], !old.id.utf8.elementsEqual(accountID.utf8) {
            throw PinkhaSharingError.staleContext
        }
        _ = try openTemporarily(engine: engine, accountID: accountID)
        guard let current = accounts[engine] else { throw PinkhaSharingError.staleContext }
        let decision = Decision(published: published, revoke: revoke)
        accounts[engine]?.decision = decision
        return EngineReservation(engine: engine, generation: current.generation, id: decision.id)
    }

    public func finishEngineChange(_ reservation: EngineReservation) {
        let engine = reservation.engine
        guard let current = accounts[engine], !current.closing,
              current.generation == reservation.generation,
              let decision = current.decision, decision.id == reservation.id else { return }
        decision.revoke() // Resolves an abandoned reservation. Publication is terminal.
        if current.temporary && !decision.published() {
            // No work can have entered an unpublished temporary account.
            accounts[engine] = nil
        } else {
            accounts[engine]?.temporary = false
            accounts[engine]?.decision = nil
        }
    }

    public enum CommitResult: Sendable, Equatable {
        case committed
        /// An authoritative didOpen or a prior commit already published this exact generation.
        case alreadyPublished
        case closedOrReplaced
    }

    public func commit(_ opening: TemporaryOpening) -> CommitResult {
        guard let current = matchingAccount(opening) else { return .closedOrReplaced }
        guard current.temporary else { return .alreadyPublished }
        accounts[opening.engine]?.temporary = false
        return .committed
    }

    public func rollback(_ opening: TemporaryOpening) async -> Bool {
        await closeAndDrain(engine: opening.engine, ifOwnedBy: opening)
    }

    private func matchingAccount(_ opening: TemporaryOpening) -> Account? {
        guard let current = accounts[opening.engine], !current.closing,
              current.id == opening.accountID, current.generation == opening.generation else { return nil }
        return current
    }

    public func perform<Value: Sendable>(scope: PinkhaSharingScope,
        _ operation: @escaping @Sendable () async throws -> Value) async throws -> Value {
        guard let account = accounts[scope.engine], !account.closing, account.id == scope.accountID else {
            throw PinkhaSharingError.staleContext
        }
        guard !account.temporary || account.decision?.published() == true else { throw PinkhaSharingError.busy }
        let id = UUID(), generation = account.generation
        let task = Task<Value, Error> {
            try Task.checkCancellation()
            let value = try await operation()
            try Task.checkCancellation()
            return value
        }
        accounts[scope.engine]?.calls[id] = { task.cancel() }
        defer { finish(engine: scope.engine, id: id, generation: generation) }
        return try await withTaskCancellationHandler {
            let value = try await task.value
            guard let current = accounts[scope.engine], !current.closing,
                  current.id == scope.accountID, current.generation == generation else {
                throw PinkhaSharingError.staleContext
            }
            return value
        } onCancel: { task.cancel() }
    }

    /// Call before account selection, sign-out, engine stop or data removal.
    public func closeAndDrain(engine: PinkhaSharingEngine) async {
        _ = await closeAndDrain(engine: engine, ifOwnedBy: nil)
    }

    private func closeAndDrain(engine: PinkhaSharingEngine, ifOwnedBy opening: TemporaryOpening?) async -> Bool {
        if let opening {
            guard opening.engine == engine, matchingAccount(opening)?.temporary == true else { return false }
        }
        guard var account = accounts[engine] else { return false }
        account.decision?.revoke()
        account.closing = true
        accounts[engine] = account
        for cancel in account.calls.values { cancel() }
        if !account.calls.isEmpty {
            await withCheckedContinuation { continuation in
                accounts[engine]?.waiters.append(continuation)
            }
        }
        if accounts[engine]?.generation == account.generation { accounts.removeValue(forKey: engine) }
        return true
    }

    private func finish(engine: PinkhaSharingEngine, id: UUID, generation: UUID) {
        guard var account = accounts[engine], account.generation == generation else { return }
        account.calls.removeValue(forKey: id)
        let waiting = account.calls.isEmpty ? account.waiters : []
        if account.calls.isEmpty { account.waiters.removeAll() }
        accounts[engine] = account
        for waiter in waiting { waiter.resume() }
    }
}
