import Foundation
import HanlinHostContracts

/// Persistence ownership uses the engine host namespace without altering a native account ID.
public enum PinkhaHanlinEngineNamespace {
    public static let heart = "anytype"
    public static var any: String {
        #if PINKHA_DUAL_ENGINE_RUNTIME
        return "anytype-any"
        #else
        // Preserve the separate NativeApp's existing private metadata namespace.
        return "anytype"
        #endif
    }
    public static func supports(_ app: String) -> Bool {
        app.utf8.elementsEqual(heart.utf8) || app.utf8.elementsEqual("anytype-any".utf8)
    }
}

/// Minimal real presentation lifetime contract shared by Heart and Any hosts.
@MainActor
public protocol PinkhaHanlinOwnedPresentation: AnyObject, Sendable {
    var session: HanlinHostSession { get }
    func invalidate()
    func revokeAndDrain() async
}

/// An authenticated window registers before its first external factory can
/// suspend. It is not a host session: pending factories must also be revoked
/// and JOINED by the original account/engine close barrier.
@MainActor
public protocol PinkhaHanlinOwnedExternalLifetime: AnyObject, Sendable {
    func revokeExternalLifetime()
    func drainExternalLifetime() async throws
}

/// One implementation owns journals and revocation for both engines. A native account may
/// exist in both engines; closing one host must not revoke or erase the other's metadata.
@MainActor
public final class PinkhaHanlinAccountOwner {
    public static let shared = PinkhaHanlinAccountOwner()

    private struct AccountKey: Hashable {
        let app: Data
        let account: Data
        init(app: String, account: String) {
            self.app = Data(app.utf8); self.account = Data(account.utf8)
        }
        init(_ namespace: HanlinConversationNamespace) {
            self.init(app: namespace.app, account: namespace.account)
        }
    }
    private struct Presentation {
        weak var value: (any PinkhaHanlinOwnedPresentation)?
        let account: AccountKey
    }
    private struct Opening {
        let account: AccountKey
        let task: Task<PinkhaHanlinWriteJournal, Error>
    }
    private struct ExternalLifetime {
        weak var value: (any PinkhaHanlinOwnedExternalLifetime)?
        let account: AccountKey
    }
    private struct ExternalConfigurationRetirement {
        let owner: ObjectIdentifier
        let task: Task<Void, any Error>
    }
    private var presentations: [UUID: Presentation] = [:]
    private var externalLifetimes: [ObjectIdentifier: ExternalLifetime] = [:]
    private var externalRetirements: [ObjectIdentifier: Task<Void, any Error>] = [:]
    private var externalConfigurationRetirements: [AccountKey: ExternalConfigurationRetirement] = [:]
    private var failedExternalDrains = Set<AccountKey>()
    private var journals: [String: Opening] = [:]
    private var closedAccounts = Set<AccountKey>()
    private var removingAccounts = Set<AccountKey>()
    private var drainingAccounts = Set<AccountKey>()
    private var inactiveEngines = Set<Data>()
    private var drainingEngines = Set<Data>()
    private var pendingActivations: [Data: EngineActivation] = [:]

    public struct EngineActivation: Sendable {
        fileprivate let engine: Data
        fileprivate let expectedAccount: Data
        fileprivate let revoke: @Sendable () -> Void
        fileprivate let id: UUID
    }

    public func isAvailable(account: String, app: String = PinkhaHanlinEngineNamespace.heart) -> Bool {
        PinkhaHanlinEngineNamespace.supports(app) && !inactiveEngines.contains(Data(app.utf8)) &&
            !closedAccounts.contains(AccountKey(app: app, account: account)) &&
            !failedExternalDrains.contains(AccountKey(app: app, account: account))
    }

    public func isAvailable(namespace: HanlinConversationNamespace) -> Bool {
        isAvailable(account: namespace.account, app: namespace.app)
    }

    public func register(_ presentation: any PinkhaHanlinOwnedPresentation) throws {
        let namespace = presentation.session.context.namespace
        guard isAvailable(namespace: namespace) else { throw HanlinHostError.staleContext }
        presentations = presentations.filter { $0.value.value != nil }
        presentations[presentation.session.id] = .init(value: presentation, account: AccountKey(namespace))
    }

    public func unregister(_ id: UUID) { presentations[id] = nil }

    public func registerExternalLifetime(_ owner: any PinkhaHanlinOwnedExternalLifetime,
                                         account: String,
                                         app: String = PinkhaHanlinEngineNamespace.heart) throws {
        guard !account.isEmpty, isAvailable(account: account, app: app) else {
            throw HanlinHostError.staleContext
        }
        externalLifetimes = externalLifetimes.filter { $0.value.value != nil }
        let id = ObjectIdentifier(owner)
        let key = AccountKey(app: app, account: account)
        guard externalRetirements[id] == nil,
              externalLifetimes[id].map({ $0.account == key }) ?? true else {
            throw HanlinHostError.staleContext
        }
        externalLifetimes[id] = .init(value: owner, account: key)
    }

    /// The caller may unregister only after its own checked window retirement.
    public func unregisterExternalLifetime(_ owner: any PinkhaHanlinOwnedExternalLifetime) {
        externalLifetimes[ObjectIdentifier(owner)] = nil
    }

    public func ownsExternalLifetime(_ owner: any PinkhaHanlinOwnedExternalLifetime) -> Bool {
        externalLifetimes[ObjectIdentifier(owner)]?.value === owner
    }

    /// Window disposal uses the SAME account owner to retain its checked task.
    /// A failed window cannot disappear with its SwiftUI State and allow a new
    /// root to evade the original account's unresolved native work.
    public func retireExternalLifetime(_ owner: any PinkhaHanlinOwnedExternalLifetime) -> Task<Void, any Error> {
        let id = ObjectIdentifier(owner)
        if let existing = externalRetirements[id] { return existing }
        guard let entry = externalLifetimes[id], entry.value === owner else {
            return Task { throw HanlinHostError.staleContext }
        }
        let task = Task<Void, any Error> { @MainActor [self, owner] in
            do { try await owner.drainExternalLifetime() }
            catch {
                failedExternalDrains.insert(entry.account)
                throw error
            }
            if externalLifetimes[id]?.value === owner { externalLifetimes[id] = nil }
            externalRetirements[id] = nil
        }
        externalRetirements[id] = task // Retain before a revocation callback can reenter.
        owner.revokeExternalLifetime()
        return task
    }

    /// The authenticated configuration owner clears its live configuration
    /// BEFORE calling this. Revoke all of its actual windows synchronously and
    /// join their original P3/native barriers, excluding the caller to avoid a
    /// configuration -> account -> configuration self-join. This admits no new
    /// session or configuration; the caller still awaits its own checked lifetime.
    public func retireExternalConfiguration(account: String,
                                            app: String = PinkhaHanlinEngineNamespace.heart,
                                            excluding owner: any PinkhaHanlinOwnedExternalLifetime)
        -> Task<Void, any Error> {
        let key = AccountKey(app: app, account: account)
        let id = ObjectIdentifier(owner)
        guard let registration = externalLifetimes[id], registration.value === owner,
              registration.account == key else { return Task { throw HanlinHostError.staleContext } }
        if let existing = externalConfigurationRetirements[key] {
            guard existing.owner == id else { return Task { throw HanlinHostError.staleContext } }
            return existing.task
        }
        let windows = retainedExternalLifetimes { $0 == key }.filter { $0.1 !== owner }
        let task = Task<Void, any Error> { @MainActor [self] in
            try await drainExternal(windows)
            externalConfigurationRetirements[key] = nil
        }
        externalConfigurationRetirements[key] = .init(owner: id, task: task)
        // Store the actual task before a native revocation callback can reenter.
        for (_, lifetime) in windows { lifetime.revokeExternalLifetime() }
        return task
    }

    public func owns(_ presentation: any PinkhaHanlinOwnedPresentation) -> Bool {
        presentations[presentation.session.id]?.value === presentation
    }

    public func journal(for namespace: HanlinConversationNamespace) async throws -> PinkhaHanlinWriteJournal {
        guard isAvailable(namespace: namespace) else { throw HanlinHostError.staleContext }
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let key = PinkhaHanlinCreatePagePlan.digest(try encoder.encode(namespace))
        let opening: Opening
        if let existing = journals[key] {
            opening = existing
        } else {
            let task = Task { try await PinkhaHanlinWriteJournal.open(namespace: namespace) }
            opening = .init(account: AccountKey(namespace), task: task)
            journals[key] = opening
        }
        let journal = try await opening.task.value
        guard isAvailable(namespace: namespace) else { throw HanlinHostError.staleContext }
        return journal
    }

    /// A hidden engine cannot admit a new AI presentation even if native
    /// authentication completes while the app is showing the other engine.
    public func deactivateEngine(_ app: String) async throws {
        guard PinkhaHanlinEngineNamespace.supports(app) else { throw HanlinHostError.staleContext }
        let key = Data(app.utf8)
        guard drainingEngines.insert(key).inserted else { throw HanlinHostError.staleContext }
        defer { drainingEngines.remove(key) }
        invalidateActivation(key)
        inactiveEngines.insert(key)
        let owned = presentations.values.filter { $0.account.app == key }.compactMap(\.value)
        let external = retainedExternalLifetimes { $0.app == key }
        for presentation in owned { presentation.invalidate() }
        for (_, lifetime) in external { lifetime.revokeExternalLifetime() }
        for presentation in owned { await presentation.revokeAndDrain() }
        try await drainExternal(external)
    }

    private func invalidateActivation(_ key: Data) {
        pendingActivations.removeValue(forKey: key)?.revoke()
    }

    private func validateActivation(_ key: Data) throws {
        guard !drainingEngines.contains(key),
              !failedExternalDrains.contains(where: { $0.app == key }) else {
            throw HanlinHostError.staleContext
        }
    }

    public func activateEngine(_ app: String) throws {
        let key = Data(app.utf8)
        guard PinkhaHanlinEngineNamespace.supports(app), pendingActivations[key] == nil else {
            throw HanlinHostError.staleContext
        }
        try validateActivation(key)
        inactiveEngines.remove(key)
    }

    /// Reserve a drained engine while its caller awaits the sharing decision.
    /// The caller must commit or abort before leaving the transition.
    public func prepareEngineActivation(_ app: String, account: String,
        revoke: @escaping @Sendable () -> Void = {}) throws -> EngineActivation {
        let key = Data(app.utf8)
        guard PinkhaHanlinEngineNamespace.supports(app), inactiveEngines.contains(key),
              pendingActivations[key] == nil, !drainingAccounts.contains(where: { $0.app == key }) else {
            throw HanlinHostError.staleContext
        }
        try validateActivation(key)
        try Task.checkCancellation()
        let activation = EngineActivation(engine: key, expectedAccount: Data(account.utf8), revoke: revoke, id: UUID())
        pendingActivations[key] = activation
        return activation
    }

    /// The transition owner rechecks the selected account and scene on the
    /// main actor before this synchronous, single-use admission point.
    public func commitEngineActivation(_ activation: EngineActivation) throws {
        try commitEngineActivation(activation, publish: {})
    }

    /// Final synchronous decision only. Do not call back into this owner.
    /// No fallible operation or suspension is allowed after publication.
    public func commitEngineActivation(_ activation: EngineActivation,
                                       publish: @MainActor () throws -> Void) throws {
        let key = activation.engine
        guard pendingActivations[key]?.id == activation.id else { throw HanlinHostError.staleContext }
        do {
            try Task.checkCancellation()
            try validateActivation(key)
            try publish()
        } catch {
            invalidateActivation(key)
            throw error
        }
        pendingActivations[key] = nil
        inactiveEngines.remove(key)
    }

    public func abortEngineActivation(_ activation: EngineActivation) {
        guard pendingActivations[activation.engine]?.id == activation.id else { return }
        invalidateActivation(activation.engine)
    }

    public func accountDidOpen(_ account: String, app: String = PinkhaHanlinEngineNamespace.heart) throws {
        let key = AccountKey(app: app, account: account)
        guard PinkhaHanlinEngineNamespace.supports(app), !removingAccounts.contains(key),
              !drainingAccounts.contains(key), !failedExternalDrains.contains(key) else {
            throw HanlinHostError.staleContext
        }
        let reopened = closedAccounts.remove(key) != nil
        // A duplicate publication for the live account preserves its reservation.
        // Reopening it or publishing another account supersedes the waiting attempt.
        if let pending = pendingActivations[key.app], reopened || pending.expectedAccount != key.account {
            invalidateActivation(key.app)
        }
    }

    /// Called before native logout/delete first suspends. Ordinary logout preserves all metadata.
    public func closeAccount(_ account: String, removeData: Bool,
                             app: String = PinkhaHanlinEngineNamespace.heart) async throws {
        guard !account.isEmpty else { return }
        guard PinkhaHanlinEngineNamespace.supports(app) else { throw HanlinHostError.staleContext }
        let key = AccountKey(app: app, account: account)
        guard drainingAccounts.insert(key).inserted else { throw HanlinHostError.staleContext }
        defer { drainingAccounts.remove(key) }
        // A close and reopen of the same ID must not revive an older transition.
        invalidateActivation(key.app)
        closedAccounts.insert(key)
        let owned = presentations.values.filter { $0.account == key }.compactMap(\.value)
        let external = retainedExternalLifetimes { $0 == key }
        // Revoke all presentations before the first suspension, then await each
        // concrete SDK/native owner before an engine or account may be replaced.
        for presentation in owned { presentation.invalidate() }
        for (_, lifetime) in external { lifetime.revokeExternalLifetime() }
        for presentation in owned { await presentation.revokeAndDrain() }
        try await drainExternal(external)
        guard removeData else { return }
        guard removingAccounts.insert(key).inserted else { throw HanlinHostError.staleContext }
        defer { removingAccounts.remove(key) }
        let openings = journals.filter { $0.value.account == key }
        // A suspended open must finish and be poisoned before the matching namespace is unlinked.
        for (_, opening) in openings {
            if let journal = try? await opening.task.value { await journal.revokeForDataRemoval() }
        }
        try await PinkhaHanlinWriteJournal.removeAccountData(account, app: app)
        for (id, _) in openings { journals[id] = nil }
    }

    private func retainedExternalLifetimes(_ includes: (AccountKey) -> Bool)
        -> [(AccountKey, any PinkhaHanlinOwnedExternalLifetime)] {
        // Capture strongly BEFORE revocation callbacks or any presentation await.
        externalLifetimes.values.filter { includes($0.account) }.compactMap { lifetime in
            lifetime.value.map { (lifetime.account, $0) }
        }
    }

    private func drainExternal(_ owned: [(AccountKey, any PinkhaHanlinOwnedExternalLifetime)]) async throws {
        var failure: (any Error)?
        for (account, lifetime) in owned {
            do { try await lifetime.drainExternalLifetime() }
            catch {
                failedExternalDrains.insert(account)
                failure = failure ?? error
            }
        }
        if let failure { throw failure }
    }
}
