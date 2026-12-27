#if canImport(UIKit)
import Foundation
import HanlinAgentCore
import PinkhaHanlinCore
import HanlinExternalBridge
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
    var permitsCreation: Bool { get }
    func validate() throws
    func prepareRead() async throws
    func observeInvalidation(_ callback: @escaping @MainActor @Sendable () -> Void)
    func revoke()
    func drainForHandoff() async throws
    func releaseAfterCheckedHandoff()
}

public extension PinkhaHanlinExternalNativeSession {
    var permitsCreation: Bool { false }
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
                try await native.prepareRead() // The real native user decision.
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
                let readAliases = Set(catalog.tools.filter {
                    Self.permits($0.route.alias, guarantee: $0.writeGuarantee, creation: native.permitsCreation)
                }.map(\.route.alias))
                guard !readAliases.isEmpty else { throw HanlinHostError.denied }
                current = original
                candidate = nil
                // Access ends with this native session. The SDK renews its separate server lease.
                return .init(session: native.session, access: .init(session: native.session,
                    allowedAliases: readAliases,
                    allowsSelection: !native.session.context.selectionReferences.isEmpty,
                    allowsWrites: native.permitsCreation && readAliases.contains(PinkhaHanlinCreatePagePlan.alias),
                    expiresAt: .distantFuture))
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

    static func permits(_ alias: String, guarantee: HanlinHostWriteGuarantee, creation: Bool) -> Bool {
        guarantee == .readOnly || (creation && guarantee == .independentObjectCreation
            && alias == PinkhaHanlinCreatePagePlan.alias)
    }

    public func runIntent(alias: String, arguments: String) async throws -> String {
        guard let original = current, let dispatcher else { throw HanlinHostError.staleContext }
        let session = original.native.session
        let tools = try await catalog(for: session.context)
        _ = try owned(session, matching: original)
        let result = try await dispatcher.dispatch(alias: alias, argumentsJSON: arguments,
            providerCallID: UUID().uuidString, runID: UUID(), step: 0, session: session, catalog: tools,
            limits: .init(timeoutMilliseconds: 25_000, maximumOutputBytes: 65_536))
        _ = try owned(session, matching: original)
        guard case .completed(let values) = result.result.outcome else { throw HanlinHostError.denied }
        return try values.map { value -> String in
            switch value {
            case .text(let text): return text
            case .structured(let data): return String(decoding: try data.canonicalJSONData(), as: UTF8.self)
            case .resourceLink(let uri, _): return uri
            case .attachment: throw HanlinHostError.invalidRecord
            }
        }.joined(separator: "\n")
    }

    public func execute(_ invocation: HanlinHostInvocation,
                        progress: @escaping HanlinHostProgressHandler) async throws -> HanlinHostExecutionResult {
        let original = try owned(invocation.session)
        guard Self.permits(invocation.request.aliasUsed, guarantee: invocation.writeGuarantee,
                           creation: original.native.permitsCreation) else { throw HanlinHostError.denied }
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
