import Foundation
import HanlinAgentCore
import HanlinTorahTools
import HanlinHostContracts
import HanlinPlatformContracts

/// Bounded original-scope failures. A pending read is not mislabeled as a write.
public enum PinkhaHanlinHandoffError: Error, Equatable, Sendable {
    case pendingNativeOperation
    case mismatchedOriginalReceipt
    case uncertainNativeEffect
}

/// Concrete product ownership requirements, never model/user-selectable permission switches.
public enum PinkhaHanlinWriteInstallationRequirement: String, CaseIterable, Sendable {
    case presentingAppLifetimeHook
    case accountRemovalAndMetadataRetentionHook
    case appSDKUIAndReceiptOwner

    public static var missing: [Self] { [.presentingAppLifetimeHook, .accountRemovalAndMetadataRetentionHook, .appSDKUIAndReceiptOwner] }
}

/// The native composition owner supplies confirmation and original-scope I/O.
/// Model arguments cannot construct this owner or change its readiness checks.
@MainActor
public protocol PinkhaHanlinWriteBinding: AnyObject, Sendable {
    var missingInstallation: [PinkhaHanlinWriteInstallationRequirement] { get }
    func observeInvalidation(_ callback: @escaping @MainActor () -> Void)
    func catalogTool() async throws -> HanlinHostTool?
    func execute(_ invocation: HanlinHostInvocation, cancellation: PinkhaHanlinRevocationFence,
                 progress: @escaping HanlinHostProgressHandler) async throws -> HanlinHostExecutionResult
    func cancel(_ id: HanlinToolInvocationID) async
    func drainCancelledInvocation(_ id: HanlinToolInvocationID) async -> HanlinHostExecutionResult?
    func invalidate()
    func requestContextReadConsent() async throws
    func metadataReceipt(for id: HanlinToolInvocationID) -> HanlinHostExecutionResult?
}

/// Typed composition of the real reviewed host components. No SDK dispatcher/provider/authority fork.
/// Writes require the real mounted SDK presentation and application account/metadata owner.
@MainActor
public final class PinkhaHanlinHostRouter: HanlinHostCancellationDrainSource {
    public nonisolated let apiVersion = HanlinAPIVersion(major: 1, minor: 0)
    public let session: HanlinHostSession
    private let read: PinkhaHanlinHostAdapter
    private let write: (any PinkhaHanlinWriteBinding)?
    private let saveMessage: (any PinkhaHanlinWriteBinding)?
    private let revision = HanlinCatalogRevision(1) // Both actual delegated validators consume revision1; no DTO rewriting.
    private let readLogical: HanlinLogicalToolID
    private let readDescriptor: HanlinDescriptorRevision
    private var invalidated = false
    private var calls: [HanlinToolInvocationID: Call] = [:]
    private var providerCalls: [ProviderCall: HanlinToolInvocationID] = [:]
    private var cancelled = Set<HanlinToolInvocationID>()
    private var catalogWasRequested = false
    private var torahInstallationAttempted = false
    private var torahInstallation: PinkhaHanlinTorahInstallation?
    private var torah: HanlinTorahToolContributor?
    private var torahDefinitions: [HanlinTorahOperation: TorahDefinition] = [:]
    private var torahReads: [HanlinToolInvocationID: Task<HanlinHostExecutionResult, Never>] = [:]
    private var torahReceipts: [HanlinToolInvocationID: HanlinHostExecutionResult] = [:]
    private var handoffDrain: Task<Void, any Error>?

    private enum Route: Equatable, Sendable { case read, createPage, saveMessage, torah(HanlinTorahOperation) }
    private struct TorahDefinition {
        let tool: HanlinHostTool
        let validation: HanlinHostSchemaValidation
    }
    private struct ProviderCall: Hashable {
        let run: UUID
        let step: Int
        let opaqueID: Data
    }
    private struct Call {
        let route: Route
        let provider: ProviderCall
        let fingerprint: String
        let cancellation: PinkhaHanlinRevocationFence
    }

    public init(read: PinkhaHanlinHostAdapter, session: HanlinHostSession,
                 write: (any PinkhaHanlinWriteBinding)?,
                 saveMessage: (any PinkhaHanlinWriteBinding)? = nil) throws {
        self.read = read; self.session = session; self.write = write; self.saveMessage = saveMessage
        self.readLogical = .init(providerInstanceID: try .init(validating: "anytype.host"),
                                 localToolID: try .init(validating: "read-context-text"))
        self.readDescriptor = try .init(1)
    }

    /// Bind the real shared provider registry to this original source lifetime.
    /// Installation is one-shot and precedes catalog publication. It grants no
    /// read permission; the original adapter checks consent when tools are used.
    public func installReadOnlyTorah(_ installation: PinkhaHanlinTorahInstallation) throws {
        try validateLocal(session)
        guard !torahInstallationAttempted, !catalogWasRequested, calls.isEmpty else {
            throw HanlinHostError.staleContext
        }
        torahInstallationAttempted = true
        try installation.validateSource()
        try validateLocal(session) // The original source callback may synchronously revoke this host.
        let authority = HanlinTorahHostAuthority(
            catalogAccess: { [weak self] context in
                guard let self else { throw HanlinHostError.staleContext }
                return try await self.torahAccess(context)
            },
            invocationAccess: { [weak self] invocation, operation in
                guard let self else { throw HanlinHostError.staleContext }
                return try await self.torahAccess(invocation, operation: operation)
            })
        let contributor = try HanlinTorahToolContributor(registry: installation.registry, authority: authority)
        self.torahInstallation = installation
        self.torah = contributor
    }

    public var missingWriteInstallation: [PinkhaHanlinWriteInstallationRequirement] {
        guard write != nil || saveMessage != nil else { return PinkhaHanlinWriteInstallationRequirement.missing }
        let missing = (write?.missingInstallation ?? []) + (saveMessage?.missingInstallation ?? [])
        return PinkhaHanlinWriteInstallationRequirement.allCases.filter { missing.contains($0) }
    }

    public func observeInvalidation(_ callback: @escaping @MainActor () -> Void) {
        write?.observeInvalidation(callback)
        saveMessage?.observeInvalidation(callback)
    }

    /// Synchronous revoke precedes cancellation's first await so no queued native write can start.
    public func revokePresentation() {
        invalidated = true
        write?.invalidate()
        saveMessage?.invalidate()
        for call in calls.values { call.cancellation.revoke() }
        for task in torahReads.values { task.cancel() }
    }

    public func context(for session: HanlinHostSession) async throws -> HanlinHostContext {
        try validateLocal(session)
        let result = try await read.context(for: session)
        try validateLocal(session)
        guard result == self.session.context else { throw HanlinHostError.staleContext }
        return result
    }

    public func catalog(for context: HanlinHostContext) async throws -> HanlinHostCatalog {
        guard context == session.context else { throw HanlinHostError.staleContext }
        catalogWasRequested = true
        _ = try await self.context(for: session)
        let original = try await read.catalog(for: context)
        try original.validate()
        guard original.context == context, original.revision == revision,
              original.tools.count <= 1,
              original.tools.allSatisfy({
                  $0.route.alias.utf8.elementsEqual("anytype_read_context_text".utf8)
                    && $0.route.logicalToolID == readLogical && $0.route.descriptorRevision == readDescriptor
                    && $0.writeGuarantee == .readOnly
              }) else { throw HanlinHostError.resultMismatch }
        var tools = original.tools
        if let tool = try await write?.catalogTool() {
            try validateWriteTool(tool, route: .createPage)
            tools.append(tool)
        }
        if let tool = try await saveMessage?.catalogTool() {
            try validateWriteTool(tool, route: .saveMessage)
            tools.append(tool)
        }
        if !original.tools.isEmpty, let torah {
            let contribution = try await torah.tools(for: context, alongside: tools)
            for tool in contribution {
                guard let operation = HanlinTorahOperation(rawValue: tool.route.alias),
                      operation != .insertQuote, tool.writeGuarantee == .readOnly,
                      let schema = tool.originalInputSchemaJSON else {
                    throw HanlinHostError.resultMismatch
                }
                if torahDefinitions[operation] == nil {
                    torahDefinitions[operation] = TorahDefinition(tool: tool,
                        validation: try HanlinHostSchemaValidation(schemaJSON: schema))
                }
            }
            tools.append(contentsOf: contribution)
        }
        _ = try await self.context(for: session) // All delegated readiness operations are awaits.
        if !original.tools.isEmpty, torah != nil { _ = try torahAccess(context) }
        let result = HanlinHostCatalog(revision: revision, context: context, tools: tools)
        try result.validate()
        return result
    }

    public func execute(_ invocation: HanlinHostInvocation,
                 progress: @escaping HanlinHostProgressHandler) async throws -> HanlinHostExecutionResult {
        // A known call keeps its original disposition even after consent, deadline or lifetime changes.
        try rejectClaimedIdentity(invocation)
        // This block is PRE-dispatch only. Never map a delegated write exception to notDispatched.
        let route: Route
        do {
            try validateLocal(invocation.session)
            guard !cancelled.contains(invocation.request.id) else { throw HanlinHostError.cancelled }
            try validateEnvelope(invocation)
            let current = try await catalog(for: invocation.session.context)
            try validateLocal(invocation.session)
            guard !cancelled.contains(invocation.request.id),
                  let tool = current.tools.first(where: {
                      $0.route.alias.utf8.elementsEqual(invocation.request.aliasUsed.utf8)
                        && $0.route.logicalToolID == invocation.request.logicalToolID
                        && $0.route.descriptorRevision == invocation.request.descriptorRevision
                        && $0.writeGuarantee == invocation.writeGuarantee
                  }) else { throw HanlinHostError.unknownTool }
            if torah?.recognizes(invocation) == true,
               let operation = HanlinTorahOperation(rawValue: tool.route.alias), operation != .insertQuote {
                try validateTorahArguments(invocation, operation: operation)
                route = .torah(operation)
            } else if tool.writeGuarantee == .readOnly {
                guard case .object(let members) = invocation.request.arguments, members.isEmpty else {
                    throw HanlinHostError.invalidArguments
                }
                route = .read
            } else if tool.route.alias.utf8.elementsEqual(PinkhaHanlinCreatePagePlan.alias.utf8) {
                _ = try PinkhaHanlinCreatePagePlan(invocation: invocation)
                guard write != nil else { throw HanlinHostError.denied }
                route = .createPage
            } else if tool.route.alias.utf8.elementsEqual(PinkhaHanlinSaveMessagePlan.alias.utf8) {
                _ = try PinkhaHanlinSaveMessagePlan(invocation: invocation)
                guard saveMessage != nil else { throw HanlinHostError.denied }
                route = .saveMessage
            } else {
                throw HanlinHostError.unknownTool
            }
        } catch {
            // catalog() awaited: another attempt may have claimed this identity while we suspended.
            try rejectClaimedIdentity(invocation)
            if error is CancellationError || cancelled.contains(invocation.request.id) { throw HanlinHostError.cancelled }
            return refusal(invocation)
        }
        let provider = ProviderCall(run: invocation.runID, step: invocation.step, opaqueID: Data(invocation.providerCallID.utf8))
        // Bounded validated arguments only; no raw request/result is retained or persisted here.
        // This cross-route guard rejects replay BEFORE another approval prompt or delegate dispatch.
        try rejectClaimedIdentity(invocation)
        let fingerprint = try boundedFingerprint(invocation, route: route)
        guard calls.count < 256 else { throw HanlinHostError.outputLimitExceeded }
        let call = Call(route: route, provider: provider, fingerprint: fingerprint, cancellation: PinkhaHanlinRevocationFence())
        calls[invocation.request.id] = call; providerCalls[provider] = invocation.request.id
        guard !call.cancellation.isRevoked else { throw HanlinHostError.cancelled }
        let fence = call.cancellation
        return try await withTaskCancellationHandler {
            let result: HanlinHostExecutionResult
            switch route {
            case .read:
                result = try await read.execute(invocation, progress: progress)
            case .createPage:
                guard let write else { throw HanlinHostError.denied }
                result = try await write.execute(invocation, cancellation: fence, progress: progress)
            case .saveMessage:
                guard let saveMessage else { throw HanlinHostError.denied }
                result = try await saveMessage.execute(invocation, cancellation: fence, progress: progress)
            case .torah:
                result = try await executeTorah(invocation)
            }
            // Delegates preserve ORIGINAL metadata before this stale/cancelled delivery check.
            _ = try await context(for: invocation.session)
            guard !fence.isRevoked, !cancelled.contains(invocation.request.id) else { throw HanlinHostError.cancelled }
            if case .torah(let operation) = route {
                _ = try torahAccess(invocation, operation: operation)
            }
            return result
        } onCancel: {
            fence.revoke()
            Task { @MainActor in await self.cancel(invocation.request.id) }
        }
    }

    public func cancel(_ id: HanlinToolInvocationID) async {
        if cancelled.count < 256 || cancelled.contains(id) { cancelled.insert(id) }
        else { await invalidate(); return }
        guard let call = calls[id] else { return } // Pre-dispatch cancellation is checked before a route can be claimed.
        call.cancellation.revoke()
        switch call.route {
        case .read: await read.cancel(id)
        case .createPage: await write?.cancel(id)
        case .saveMessage: await saveMessage?.cancel(id)
        case .torah: torahReads[id]?.cancel()
        }
    }

    public func drainCancelledInvocation(_ id: HanlinToolInvocationID) async -> HanlinHostExecutionResult? {
        guard let call = calls[id] else { return nil }
        // Deliberately no current-account validation: only the worker retained
        // by this original router can settle its original invocation metadata.
        switch call.route {
        case .read: return read.receipt(for: id)?.metadataReceipt()
        case .createPage: return await write?.drainCancelledInvocation(id)?.metadataReceipt()
        case .saveMessage: return await saveMessage?.drainCancelledInvocation(id)?.metadataReceipt()
        case .torah:
            if let task = torahReads[id] {
                let result = await task.value
                retainTorahMetadata(result, id: id)
            }
            return torahReceipts[id]
        }
    }

    public func open(_ destination: HanlinHostDestination) async throws -> HanlinHostNavigationResult {
        guard destination.context == session.context else { throw HanlinHostError.staleContext }
        _ = try await context(for: session)
        let result = try await read.open(destination) // Actual original-object navigation + queued/ACK semantics.
        _ = try await context(for: session)
        try result.validate(for: destination)
        return result
    }

    public func requestContextReadConsent() async throws {
        try validateLocal(session)
        guard let owner = write ?? saveMessage else { throw HanlinHostError.denied }
        try await owner.requestContextReadConsent()
    }

    public func metadataReceipt(for id: HanlinToolInvocationID) -> HanlinHostExecutionResult? {
        guard let call = calls[id] else { return nil }
        switch call.route {
        case .read: return read.receipt(for: id)?.metadataReceipt()
        case .createPage: return write?.metadataReceipt(for: id)
        case .saveMessage: return saveMessage?.metadataReceipt(for: id)
        case .torah: return torahReceipts[id]
        }
    }

    public func invalidate() async {
        revokePresentation()
        for (id, call) in calls {
            call.cancellation.revoke()
            switch call.route {
            case .read: await read.cancel(id)
            case .createPage: await write?.cancel(id)
            case .saveMessage: await saveMessage?.cancel(id)
            case .torah: torahReads[id]?.cancel()
            }
        }
        for id in calls.keys { _ = await drainCancelledInvocation(id) }
    }

    /// A checked native-effect barrier, independent of the original SDK's ordered
    /// conversation-store drain. Both must succeed before a successor is issued.
    /// Repeated calls join the same original work and preserve any failed outcome.
    public func invalidateAndDrainForHandoff() async throws {
        if let handoffDrain { return try await handoffDrain.value }
        revokePresentation()
        let task = Task<Void, any Error> { [self] in
            await invalidate()
            await read.drainNativeReadForHandoff()
            for (id, call) in calls {
                guard let receipt = await drainCancelledInvocation(id) else {
                    throw PinkhaHanlinHandoffError.pendingNativeOperation
                }
                let logical: HanlinLogicalToolID
                switch call.route {
                case .read: logical = readLogical
                case .createPage:
                    logical = .init(providerInstanceID: try .init(validating: "anytype.host"),
                                    localToolID: try .init(validating: "create-page"))
                case .saveMessage:
                    logical = .init(providerInstanceID: try .init(validating: "anytype.host"),
                                    localToolID: try .init(validating: "save-message"))
                case .torah(let operation):
                    guard let definition = torahDefinitions[operation] else {
                        throw PinkhaHanlinHandoffError.mismatchedOriginalReceipt
                    }
                    logical = definition.tool.route.logicalToolID
                }
                guard receipt.context == session.context, receipt.result.invocationID == id,
                      receipt.result.logicalToolID == logical else {
                    throw PinkhaHanlinHandoffError.mismatchedOriginalReceipt
                }
                guard receipt.effectState != .uncertain else {
                    throw PinkhaHanlinHandoffError.uncertainNativeEffect
                }
                switch call.route {
                case .read, .torah:
                    guard receipt.effectState == .confirmedNoEffect || receipt.effectState == .notDispatched else {
                        throw PinkhaHanlinHandoffError.mismatchedOriginalReceipt
                    }
                case .createPage, .saveMessage: break // Original native receipt owns the settled disposition.
                }
            }
        }
        handoffDrain = task
        try await task.value
    }

    public func validateCurrentSession(_ session: HanlinHostSession) throws { try validateLocal(session) }

    private func validateLocal(_ session: HanlinHostSession) throws {
        try Task.checkCancellation()
        guard !invalidated, session == self.session else { throw HanlinHostError.staleContext }
    }

    private func rejectClaimedIdentity(_ invocation: HanlinHostInvocation) throws {
        let boundedProvider = invocation.step >= 0 && !invocation.providerCallID.isEmpty
            && invocation.providerCallID.utf8.count <= 1_024
        if let existing = calls[invocation.request.id] {
            guard invocation.session == session else { throw HanlinHostError.staleContext }
            guard boundedProvider else { throw HanlinHostError.idempotencyConflict }
            let provider = ProviderCall(run: invocation.runID, step: invocation.step, opaqueID: Data(invocation.providerCallID.utf8))
            guard existing.provider == provider,
                  let fingerprint = try? boundedFingerprint(invocation, route: existing.route),
                  fingerprint == existing.fingerprint else { throw HanlinHostError.idempotencyConflict }
            throw HanlinHostError.duplicateInvocation
        }
        guard boundedProvider else { return } // A genuinely new malformed attempt still uses normal preflight.
        let provider = ProviderCall(run: invocation.runID, step: invocation.step, opaqueID: Data(invocation.providerCallID.utf8))
        if providerCalls[provider] != nil {
            guard invocation.session == session else { throw HanlinHostError.staleContext }
            throw HanlinHostError.idempotencyConflict // No argument encoding is needed for a reminted provider identity.
        }
    }

    /// Static bounded shape only, intentionally independent of live catalog/consent/deadline freshness.
    /// Invalid changes to a known call become conflict without encoding arbitrary business arguments.
    private func boundedFingerprint(_ invocation: HanlinHostInvocation, route: Route) throws -> String {
        let request = invocation.request
        let alias: String
        switch route {
        case .read: alias = "anytype_read_context_text"
        case .createPage: alias = PinkhaHanlinCreatePagePlan.alias
        case .saveMessage: alias = PinkhaHanlinSaveMessagePlan.alias
        case .torah(let operation): alias = operation.rawValue
        }
        let isReadOnly: Bool
        switch route { case .read, .torah: isReadOnly = true; default: isReadOnly = false }
        guard request.aliasUsed.utf8.elementsEqual(alias.utf8), invocation.expectedRevision == nil,
              invocation.writeGuarantee == (isReadOnly ? .readOnly : .independentObjectCreation),
              request.origin == .assistantModel, request.grantIDs.isEmpty,
              request.appSessionID == nil, request.runtimeSessionID == nil, PinkhaHanlinInvocationEnvelope.acceptsSDKIdentity(request),
              request.deadline.map({ $0.timeIntervalSinceReferenceDate.isFinite }) ?? true,
              case .object(let members) = request.arguments else { throw HanlinHostError.invalidArguments }
        switch route {
        case .read:
            guard members.isEmpty else { throw HanlinHostError.invalidArguments }
        case .torah(let operation):
            try validateTorahArguments(invocation, operation: operation)
        case .createPage:
            guard members.count == 1, let value = members["title"], case .string(let title) = value,
                  title.utf8.count <= 512 else { throw HanlinHostError.invalidArguments }
        case .saveMessage:
            guard members.count == 2, case .string(let title)? = members["title"],
                  case .string(let markdown)? = members["markdown"],
                  title.utf8.count <= PinkhaHanlinSaveMessagePlan.maximumTitleUTF8Bytes,
                  markdown.utf8.count <= PinkhaHanlinSaveMessagePlan.maximumMarkdownUTF8Bytes else {
                throw HanlinHostError.invalidArguments
            }
        }
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        var bytes = try encoder.encode(request)
        if case .torah = route, let original = invocation.originalArgumentsJSON {
            bytes.append(0)
            bytes.append(try HanlinHostSchemaValidation.deterministicJSONData(original))
        }
        return PinkhaHanlinCreatePagePlan.digest(bytes)
    }

    /// A binding can expose only its assigned original route. A save body must
    /// never reach the title-only writer through a mismatched descriptor.
    private func validateWriteTool(_ tool: HanlinHostTool, route: Route) throws {
        let alias: String
        let localToolID: String
        switch route {
        case .read, .torah: throw HanlinHostError.resultMismatch
        case .createPage: alias = PinkhaHanlinCreatePagePlan.alias; localToolID = "create-page"
        case .saveMessage: alias = PinkhaHanlinSaveMessagePlan.alias; localToolID = "save-message"
        }
        let logical = HanlinLogicalToolID(providerInstanceID: try .init(validating: "anytype.host"),
                                         localToolID: try .init(validating: localToolID))
        guard tool.route.alias.utf8.elementsEqual(alias.utf8), tool.route.logicalToolID == logical,
              tool.route.descriptorRevision == (try HanlinDescriptorRevision(1)),
              tool.writeGuarantee == .independentObjectCreation else { throw HanlinHostError.resultMismatch }
    }

    private func validateEnvelope(_ invocation: HanlinHostInvocation) throws {
        let request = invocation.request
        guard invocation.expectedRevision == nil,
              invocation.writeGuarantee == .readOnly || invocation.writeGuarantee == .independentObjectCreation,
              request.routingTableRevision == revision,
              request.origin == .assistantModel, request.grantIDs.isEmpty,
              request.appSessionID == nil, request.runtimeSessionID == nil, PinkhaHanlinInvocationEnvelope.acceptsSDKIdentity(request),
              invocation.step >= 0, !invocation.providerCallID.isEmpty, invocation.providerCallID.utf8.count <= 1_024,
              request.limits.timeoutMilliseconds > 0, request.limits.timeoutMilliseconds <= 30_000,
              request.limits.maximumOutputBytes > 0, request.limits.maximumOutputBytes <= 8 * 1_048_576,
              let deadline = request.deadline, deadline > .now, deadline.timeIntervalSinceNow <= 30 else {
            throw HanlinHostError.invalidArguments
        }
    }


    private func torahAccess(_ context: HanlinHostContext) throws -> HanlinTorahAccess {
        try validateLocal(session)
        guard context == session.context, let installation = torahInstallation else {
            throw HanlinHostError.staleContext
        }
        try read.validateDomainRead(for: session)
        try validateLocal(session)
        try installation.validateSource()
        try validateLocal(session)
        return HanlinTorahAccess(context: context, providerIDs: installation.providerIDs,
            operations: [.read, .search, .cite], allowNetwork: installation.allowNetwork)
    }

    private func torahAccess(_ invocation: HanlinHostInvocation,
                             operation: HanlinTorahOperation) throws -> HanlinTorahAccess {
        try validateLocal(invocation.session)
        try validateEnvelope(invocation)
        guard operation != .insertQuote, torah?.recognizes(invocation) == true,
              let call = calls[invocation.request.id], call.route == .torah(operation),
              call.provider == ProviderCall(run: invocation.runID, step: invocation.step,
                                             opaqueID: Data(invocation.providerCallID.utf8)),
              !call.cancellation.isRevoked, !cancelled.contains(invocation.request.id) else {
            throw HanlinHostError.cancelled
        }
        let access = try torahAccess(invocation.session.context)
        // Original host validators can synchronously retire the presentation.
        // Recheck the SAME reserved call after callbacks, including at final
        // publication after its provider task has already drained.
        try validateLocal(invocation.session)
        try validateEnvelope(invocation)
        guard !call.cancellation.isRevoked, !cancelled.contains(invocation.request.id) else {
            throw HanlinHostError.cancelled
        }
        return access
    }

    /// Reuses the contributor's actual schema and original exact JSON validator.
    /// The projection guard only bounds memory/work before that validator sees a
    /// caller-supplied DTO; it does not replace schema or source validation.
    private func validateTorahArguments(_ invocation: HanlinHostInvocation,
                                        operation: HanlinTorahOperation) throws {
        guard operation != .insertQuote, let definition = torahDefinitions[operation],
              torah?.recognizes(invocation) == true, let original = invocation.originalArgumentsJSON,
              original.count <= 1_048_576 else { throw HanlinHostError.invalidArguments }
        try Self.requireBoundedProjection(invocation.request.arguments)
        try definition.validation.validate(argumentsJSON: original)
        try HanlinHostSchemaValidation.requirePortableProjection(
            originalJSON: original, projected: invocation.request.arguments)
    }

    private static func requireBoundedProjection(_ value: HanlinJSONValue) throws {
        var pending: [(HanlinJSONValue, Int)] = [(value, 0)]
        var nodes = 0
        var bytes = 0
        while let (value, depth) = pending.popLast() {
            nodes += 1
            guard nodes <= 1_024, depth <= 4 else { throw HanlinHostError.invalidArguments }
            switch value {
            case .string(let text): bytes += text.utf8.count
            case .array(let values):
                guard values.count <= 256 else { throw HanlinHostError.invalidArguments }
                pending.append(contentsOf: values.map { ($0, depth + 1) })
            case .object(let members):
                guard members.count <= 32 else { throw HanlinHostError.invalidArguments }
                for (key, child) in members {
                    guard key.utf8.count <= 80 else { throw HanlinHostError.invalidArguments }
                    bytes += key.utf8.count
                    pending.append((child, depth + 1))
                }
            default: break
            }
            guard bytes <= 1_048_576 else { throw HanlinHostError.invalidArguments }
        }
    }

    private func executeTorah(_ invocation: HanlinHostInvocation) async throws -> HanlinHostExecutionResult {
        guard let torah, torahReads[invocation.request.id] == nil else { throw HanlinHostError.staleContext }
        let id = invocation.request.id
        let task = Task { await torah.execute(invocation) }
        torahReads[id] = task
        // The original dispatcher normally cancels at this same deadline. A
        // direct call still cancels the actual provider task through this router.
        let delay = min(invocation.request.deadline?.timeIntervalSinceNow ?? 0,
                        Double(invocation.request.limits.timeoutMilliseconds) / 1_000)
        let deadline = Task { [weak self] in
            do { try await Task.sleep(for: .seconds(max(0, delay))) }
            catch { return }
            await self?.cancel(id)
        }
        defer { deadline.cancel(); torahReads[id] = nil }
        let result = await task.value
        retainTorahMetadata(result, id: id)
        guard result.result.invocationID == id,
              result.result.logicalToolID == invocation.request.logicalToolID,
              result.context == invocation.session.context,
              result.effectState == .confirmedNoEffect || result.effectState == .notDispatched else {
            throw HanlinHostError.resultMismatch
        }
        return result
    }

    /// No live-context check here: completed/cancelled reads settle ONLY the
    /// original reserved identity before any payload publication check. Awaiting
    /// the same real task is a drain; cancellation alone is never called a drain.
    private func retainTorahMetadata(_ result: HanlinHostExecutionResult, id: HanlinToolInvocationID) {
        guard let call = calls[id], case .torah(let operation) = call.route,
              let definition = torahDefinitions[operation],
              result.result.invocationID == id,
              result.result.logicalToolID == definition.tool.route.logicalToolID,
              result.context == session.context,
              result.effectState == .confirmedNoEffect || result.effectState == .notDispatched,
              torahReceipts[id] == nil else { return }
        torahReceipts[id] = result.metadataReceipt()
    }

    private func refusal(_ invocation: HanlinHostInvocation) -> HanlinHostExecutionResult {
        .init(result: .init(invocationID: invocation.request.id, logicalToolID: invocation.request.logicalToolID,
            outcome: .failed(.init(code: .operationUnavailable, userMessage: "Host capability unavailable")), completedAt: .now),
            effectState: .notDispatched, context: invocation.session.context)
    }
}
