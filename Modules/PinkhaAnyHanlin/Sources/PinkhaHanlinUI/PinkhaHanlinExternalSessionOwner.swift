#if canImport(UIKit)
import Foundation
import HanlinAgentCore
import HanlinExternalBridge
import HanlinExternalBridgeUI
import PinkhaAnyHanlin
import PinkhaHanlinCore
import HanlinHostContracts
import HanlinPlatformContracts

public enum PinkhaHanlinExternalSessionError: Error, Sendable {
    case originalNativeDrainFailed
}

/// Implemented by the application's ORIGINAL native host. No consent Boolean,
/// new dispatcher, schema validator or mutation implementation is accepted here.
@MainActor
public protocol PinkhaHanlinExternalNativeSession: AnyObject, Sendable {
    var session: HanlinHostSession { get }
    var integration: any HanlinHostIntegration { get }
    func validate() throws
    func prepareRead() async throws -> HanlinExternalAccess
    func observeInvalidation(_ callback: @escaping @MainActor @Sendable () -> Void)
    func revoke()
    func drainForHandoff() async throws
    func releaseAfterCheckedHandoff()
}

/// Dedicated external Any presentation. Never take over an existing chat's
/// invalidation handler. The original host owns native reads and checked drain.
@MainActor
public final class PinkhaExternalAnySession: PinkhaHanlinExternalNativeSession {
    private let host: AnyHanlinHost
    private let currentAccess: @MainActor @Sendable (HanlinHostSession) async throws -> HanlinExternalAccess
    public var session: HanlinHostSession { host.session }
    public var integration: any HanlinHostIntegration { host }

    public init(host: AnyHanlinHost,
                currentAccess: @escaping @MainActor @Sendable (HanlinHostSession) async throws -> HanlinExternalAccess) throws {
        self.host = host
        self.currentAccess = currentAccess
        try validate()
    }

    public func validate() throws {
        guard PinkhaHanlinAccountOwner.shared.owns(host),
              session.context.namespace.app.utf8.elementsEqual(PinkhaHanlinEngineNamespace.any.utf8)
        else { throw HanlinHostError.staleContext }
        try host.access.validate(session.context)
    }

    public func prepareRead() async throws -> HanlinExternalAccess {
        try validate()
        let access = try await currentAccess(session)
        try Task.checkCancellation()
        try validate()
        // Native consent is never fabricated from an Account permission.
        // Only the originating host can authorize the current document.
        try host.access.validateRead(session.context)
        return access
    }

    public func observeInvalidation(_ callback: @escaping @MainActor @Sendable () -> Void) {
        host.observeInvalidation { callback() }
    }
    public func revoke() { host.invalidate() }
    public func drainForHandoff() async throws { try await host.invalidateAndDrainForHandoff() }
    public func releaseAfterCheckedHandoff() {
        // AnyHanlinHost unregisters itself during its checked handoff.
        // Never unregister a later presentation for the same account here.
    }
}

/// Captures the original native source before awaiting a predecessor. This
/// witness owns no session/grant; its factory creates a fresh original host.
@MainActor
public struct PinkhaHanlinExternalSourcePreparation {
    public let validate: @MainActor @Sendable () throws -> Void
    public let makeSession: @MainActor @Sendable () async throws -> any PinkhaHanlinExternalNativeSession
    public let validateSession: @MainActor @Sendable (HanlinHostSession) throws -> Void
    public let retire: @MainActor @Sendable () -> Void

    public init(validate: @escaping @MainActor @Sendable () throws -> Void,
                makeSession: @escaping @MainActor @Sendable () async throws -> any PinkhaHanlinExternalNativeSession,
                validateSession: @escaping @MainActor @Sendable (HanlinHostSession) throws -> Void,
                retire: @escaping @MainActor @Sendable () -> Void) {
        self.validate = validate
        self.makeSession = makeSession
        self.validateSession = validateSession
        self.retire = retire
    }
}

/// The P3 client owns one dispatcher. This forwarding owner replaces only the
/// original native host behind it after BOTH original SDK and native drains.
/// Exact native Session equality is never rewritten or weakened.
@MainActor
public final class PinkhaHanlinExternalSessionOwner: HanlinHostCancellationDrainSource {
    public nonisolated let apiVersion = HanlinAPIVersion(major: 1, minor: 0)
    public typealias PrepareSource = @MainActor @Sendable () throws -> PinkhaHanlinExternalSourcePreparation
    private final class Original {
        let native: any PinkhaHanlinExternalNativeSession
        var runs = Set<UUID>()
        init(_ native: any PinkhaHanlinExternalNativeSession) { self.native = native }
    }
    private let prepareSource: PrepareSource
    private weak var dispatcher: HanlinHostDispatcher?
    private var current: Original?
    private var candidate: Original?
    // Routing to the exact retained native receipt owner; idempotency and
    // execution remain exclusively in the original dispatcher/router.
    private var invocationOwners: [HanlinToolInvocationID: Original] = [:]
    private var drains: [UUID: Task<Void, any Error>] = [:]
    private var issuing: (id: UUID, task: Task<HanlinExternalActivation, any Error>)?
    private var epoch = UUID()
    private var terminal = false
    private var retirement: Task<Void, any Error>?
    private var sourceDrainFailed = false

    public init(prepareSource: @escaping PrepareSource) { self.prepareSource = prepareSource }

    /// For a scene supplied by the native Account composition. Reuse the SDK
    /// transport and the same dispatcher through every fresh native session.
    public func installation(gatewayURL: URL, device: HanlinBridgeDeviceIdentity,
                             enrollment: @escaping @Sendable (HanlinBridgeHostGrant) async throws
                                -> (binding: HanlinBridgeAccountBinding, credentials: any HanlinBridgeCredentialProvider),
                             revokeCredentials: @escaping @Sendable () async throws -> Void,
                             validateAccount: @escaping @MainActor @Sendable () throws -> Void) throws
    -> HanlinBridgeHostInstallation {
        try validateAccount()
        let original = HanlinHostDispatcher(host: self)
        try bindOriginalDispatcher(original)
        let bridge = HanlinExternalHostBridge(host: self, dispatcher: original)
        let client = HanlinExternalBridgeClient(bridge: bridge, device: device, accountTransport: { [self] activation in
            try await validateAccount()
            let target = try await registrationTarget(activation.session, device: device)
            let approved = try await enrollment(target)
            try Task.checkCancellation()
            try await validateAccount()
            guard try await registrationTarget(activation.session, device: device) == target,
                  approved.binding.hostGrant == target, activation.access.expiresAt > .now else {
                throw HanlinHostError.denied
            }
            return try HanlinBridgeHTTPTransport(gatewayURL: gatewayURL, credentials: approved.credentials,
                                                 accountBinding: approved.binding)
        }, revokeCredentials: revokeCredentials)
        return HanlinBridgeHostInstallation(client: client, sessionProvider: { [self] in
            try await validateAccount()
            let activation = try await nextActivation()
            do {
                try Task.checkCancellation()
                try await validateAccount()
                return activation
            } catch {
                await invalidateIfCurrent(activation.session)
                throw error
            }
        }, validateHost: validateAccount, invalidateExternalAuthority: { [self] in invalidate() },
           drainExternalAuthority: { [self] in try await retire().value })
    }

    private func registrationTarget(_ session: HanlinHostSession,
                                    device: HanlinBridgeDeviceIdentity) throws -> HanlinBridgeHostGrant {
        _ = try owned(session)
        return try Self.target(session, bundleID: Bundle.main.bundleIdentifier, device: device)
    }

    static func target(_ session: HanlinHostSession, bundleID: String?,
                       device: HanlinBridgeDeviceIdentity) throws -> HanlinBridgeHostGrant {
        guard let bundle = bundleID, bundle.utf8.elementsEqual("io.anytype.app.NA6HPWARQ2".utf8),
              PinkhaHanlinEngineNamespace.supports(session.context.namespace.app) else {
            throw HanlinHostError.denied
        }
        return try HanlinBridgeHostGrant(service: "pinkha", appID: bundle,
            deviceID: device.deviceID, context: session.context)
    }

    private func invalidateIfCurrent(_ session: HanlinHostSession) {
        if current?.native.session == session { invalidate() }
    }

    public func bindOriginalDispatcher(_ dispatcher: HanlinHostDispatcher) throws {
        guard self.dispatcher == nil, current == nil, candidate == nil, issuing == nil, !terminal else {
            throw HanlinHostError.staleContext
        }
        self.dispatcher = dispatcher
    }

    public func nextActivation() async throws -> HanlinExternalActivation {
        guard !terminal, !sourceDrainFailed, issuing == nil, dispatcher != nil else { throw HanlinHostError.staleContext }
        let prepared = try prepareSource() // Before ANY predecessor suspension.
        do { try prepared.validate() }
        catch { prepared.retire(); throw error }
        let ticket = UUID()
        epoch = ticket
        retireCurrent()
        guard !terminal, epoch == ticket, issuing == nil else {
            prepared.retire()
            throw HanlinHostError.staleContext
        }
        let predecessors = drains
        let task = Task<HanlinExternalActivation, any Error> { @MainActor [self] in
            defer { prepared.retire() }
            var created: Original?
            do {
                try await join(predecessors)
                try require(ticket)
                try prepared.validate()
                try require(ticket)
                let native = try await prepared.makeSession()
                let original = Original(native)
                created = original
                candidate = original
                native.observeInvalidation { [weak self, weak original] in
                    guard let self, let original,
                          self.current === original || self.candidate === original else { return }
                    self.invalidate()
                }
                try require(ticket)
                try prepared.validate()
                try prepared.validateSession(native.session)
                try native.validate()
                try require(ticket)
                let access = try await native.prepareRead()
                try require(ticket)
                try prepared.validate()
                try native.validate()
                let context = try await native.integration.context(for: native.session)
                try require(ticket)
                guard context == native.session.context else { throw HanlinHostError.staleContext }
                let catalog = try await native.integration.catalog(for: context)
                try require(ticket)
                try prepared.validate()
                try native.validate()
                guard candidate === original, catalog.context == native.session.context else {
                    throw HanlinHostError.staleContext
                }
                try catalog.validate()
                let admitted = try Self.readAccess(access, session: native.session, catalog: catalog)
                current = original
                candidate = nil
                return .init(session: native.session, access: admitted)
            } catch {
                if error is PinkhaHanlinExternalSessionError { sourceDrainFailed = true }
                if let created {
                    if candidate === created { candidate = nil }
                    if current === created { current = nil }
                    let drain = retire(created)
                    // A failed original drain supersedes cancellation and is
                    // retained in drains, blocking every later activation.
                    try await drain.value
                }
                throw error
            }
        }
        issuing = (ticket, task)
        defer { if issuing?.id == ticket { issuing = nil } }
        return try await withTaskCancellationHandler {
            try await task.value
        } onCancel: { task.cancel() }
    }

    static func readAccess(_ access: HanlinExternalAccess, session: HanlinHostSession,
                           catalog: HanlinHostCatalog, now: Date = .now) throws -> HanlinExternalAccess {
        guard access.sessionID == session.id, access.context == session.context,
              catalog.context == session.context, access.expiresAt > now,
              access.expiresAt.timeIntervalSinceReferenceDate.isFinite,
              access.allowsSelection || session.context.selectionReferences.isEmpty else {
            throw HanlinHostError.denied
        }
        let aliases = Set(access.allowedAliases.map { Data($0.utf8) })
        let reads = Set(catalog.tools.filter {
            $0.writeGuarantee == .readOnly && aliases.contains(Data($0.route.alias.utf8))
        }.map(\.route.alias))
        guard !reads.isEmpty else { throw HanlinHostError.denied }
        return .init(session: session, allowedAliases: reads,
                     allowsSelection: access.allowsSelection && !session.context.selectionReferences.isEmpty,
                     allowsWrites: false, expiresAt: access.expiresAt)
    }

    /// Reversible revocation (background, scope or P3 disconnect). The next
    /// SessionProvider call must still join these exact checked predecessors.
    public func invalidate() {
        epoch = UUID()
        issuing?.task.cancel()
        retireCurrent()
    }

    public func retire() -> Task<Void, any Error> {
        if let retirement { return retirement }
        terminal = true
        invalidate()
        let pending = issuing?.task
        let task = Task<Void, any Error> { @MainActor [self] in
            if let pending { _ = await pending.result }
            // Includes a native owner returned late by the pending factory.
            try await join(drains)
            if sourceDrainFailed { throw PinkhaHanlinExternalSessionError.originalNativeDrainFailed }
        }
        retirement = task
        return task
    }

    public func context(for session: HanlinHostSession) async throws -> HanlinHostContext {
        let original = try owned(session)
        let result = try await original.native.integration.context(for: session)
        _ = try owned(session, matching: original)
        return result
    }

    public func catalog(for context: HanlinHostContext) async throws -> HanlinHostCatalog {
        guard let original = current, original.native.session.context == context else { throw HanlinHostError.staleContext }
        _ = try owned(original.native.session, matching: original)
        let result = try await original.native.integration.catalog(for: context)
        _ = try owned(original.native.session, matching: original)
        return result
    }

    public func execute(_ invocation: HanlinHostInvocation,
                        progress: @escaping HanlinHostProgressHandler) async throws -> HanlinHostExecutionResult {
        let original = try owned(invocation.session)
        guard invocation.writeGuarantee == .readOnly else { throw HanlinHostError.denied }
        original.runs.insert(invocation.runID)
        invocationOwners[invocation.request.id] = original
        // The original router preserves its own exact receipt before delivery.
        return try await original.native.integration.execute(invocation, progress: progress)
    }

    public func cancel(_ id: HanlinToolInvocationID) async {
        await invocationOwners[id]?.native.integration.cancel(id)
    }

    public func drainCancelledInvocation(_ id: HanlinToolInvocationID) async -> HanlinHostExecutionResult? {
        guard let source = invocationOwners[id]?.native.integration as? any HanlinHostCancellationDrainSource else { return nil }
        return await source.drainCancelledInvocation(id)
    }

    public func open(_ destination: HanlinHostDestination) async throws -> HanlinHostNavigationResult {
        // External read scope does not mint native navigation/Return ownership.
        throw HanlinHostError.denied
    }

    private func require(_ ticket: UUID) throws {
        try Task.checkCancellation()
        guard !terminal, epoch == ticket else { throw HanlinHostError.staleContext }
    }

    private func owned(_ session: HanlinHostSession, matching expected: Original? = nil) throws -> Original {
        guard !terminal, let current, current.native.session == session,
              expected == nil || current === expected else { throw HanlinHostError.staleContext }
        try current.native.validate()
        guard self.current === current, !terminal else { throw HanlinHostError.staleContext }
        return current
    }

    private func retireCurrent() {
        let originals = [current, candidate].compactMap { $0 }
        current = nil
        candidate = nil
        for original in originals { _ = retire(original) }
    }

    private func retire(_ original: Original) -> Task<Void, any Error> {
        let id = original.native.session.id
        if let existing = drains[id] { return existing }
        original.native.revoke()
        let sdk = dispatcher
        let task = Task<Void, any Error> { @MainActor [self] in
            guard let sdk else { throw HanlinHostError.staleContext }
            await sdk.invalidate(original.native.session)
            var failure: (any Error)?
            do { try await original.native.drainForHandoff() } catch { failure = error }
            for run in original.runs {
                let events = await sdk.cancelAndDrain(runID: run, session: original.native.session)
                for event in events {
                    guard event.result.context == original.native.session.context,
                          event.result.effectState == .confirmedNoEffect || event.result.effectState == .notDispatched else {
                        failure = failure ?? PinkhaHanlinExternalSessionError.originalNativeDrainFailed
                        continue
                    }
                }
            }
            if let failure { throw failure }
            original.native.releaseAfterCheckedHandoff()
            invocationOwners = invocationOwners.filter { $0.value !== original }
        }
        drains[id] = task
        return task
    }

    private func join(_ originals: [UUID: Task<Void, any Error>]) async throws {
        var failure: (any Error)?
        for (id, task) in originals {
            do { try await task.value; drains[id] = nil }
            catch { failure = failure ?? error }
        }
        if let failure { throw failure }
    }
}
#endif
