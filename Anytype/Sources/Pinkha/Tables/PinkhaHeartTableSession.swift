#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1
import Foundation
import Services
@_spi(HeartTableOriginalEditor) import ProtobufMessages

/// This session is minted by the original wallet for an actual opened Heart
/// document. No ANY selected-owner, read capability marker or caller Boolean
/// creates a token. A read lease supplies retirement only.
@MainActor
final class PinkhaHeartTableSession: PinkhaNativeReadLeaseObserver {
    enum State: Sendable, Equatable { case preparing, open, retiring, closeFailed, closed }
    let lifetime = EditorDocumentWriteLifetime()
    let accountCapture: EditorDocumentWriteCapture
    let documentCapture: EditorDocumentWriteCapture
    let nativeSpaceLease: PinkhaNativeReadLease
    let accountID: String
    let spaceID: String
    let networkID: String
    private(set) var state: State = .preparing
    private let manager: any AccountManagerProtocol
    private let userInfo: any BasicUserInfoStorageProtocol
    private weak var document: BaseDocument?
    private var grant: Anytype_Rpc.Wallet.CreateSession.Response?
    private var createTask: Task<Void, Error>?
    private var closeTask: Task<Void, Error>?
    private var observations: [EditorDocumentWriteLifetime.Observation] = []
    private weak var owner: EditorDocumentWriteOwner?
    private let drain: EditorHeartOriginalOwnerDrain

    private init(document: BaseDocument, manager: any AccountManagerProtocol,
                 userInfo: any BasicUserInfoStorageProtocol,
                 nativeSpaceLease: PinkhaNativeReadLease,
                 drain: EditorHeartOriginalOwnerDrain) throws {
        guard let accountLifetime = manager.editorWriteLifetime else {
            throw EditorHeartTableError.originalOwnerUnavailable
        }
        accountCapture = try EditorDocumentWriteCapture(accountLifetime)
        documentCapture = try EditorDocumentWriteCapture(document.editorWriteLifetime)
        self.document = document; self.manager = manager; self.userInfo = userInfo
        self.nativeSpaceLease = nativeSpaceLease; self.drain = drain
        accountID = manager.account.id; spaceID = document.spaceId
        networkID = manager.account.info.networkId
        try validateOriginalSelection()
        for capture in [accountCapture, documentCapture] {
            observations.append(capture.source.observe(capture.token) { [weak self, lifetime = self.lifetime] in
                // Close queued native admission synchronously. The actor hop
                // only schedules eventual owned-token cleanup after real drain.
                lifetime.markUnavailable()
                Task { @MainActor [weak self] in self?.retireAndRequestCleanup() }
            })
        }
        try nativeSpaceLease.observeRetirement(self)
    }

    static func prepare(document: BaseDocument, data: EditorPageObject) throws
        -> (PinkhaHeartTableSession, EditorDocumentWriteOwner) {
        // Current source is explicitly unavailable before seed access, token
        // creation, journal opening or a new native command.
        try PinkhaHeartTableNative.requireAvailable()
        try PreparedEditorPageDocument.validate(data: data, document: document)
        guard document.mode.isHandling, document.isOpened else { throw EditorHeartTableError.originalOwnerUnavailable }
        let manager = Container.shared.accountManager()
        let userInfo = Container.shared.basicUserInfoStorage()
        let nativeLease = try PinkhaNativeReadLifetime.shared.lease(forOpenedSpaceID: document.spaceId)
        let drain = EditorHeartOriginalOwnerDrain()
        let session = try Self(document: document, manager: manager, userInfo: userInfo,
                               nativeSpaceLease: nativeLease, drain: drain)
        let source = try EditorDocumentWriteSourceBinding(
            lifetime: session.lifetime, accountLifetime: session.accountCapture.source,
            additionalLifetimes: [document.editorWriteLifetime]
        ) { [weak session, weak document] in
            guard let session, let document, document.isOpened else { return false }
            return (try? session.validateOriginalSelection()) != nil
        }
        let owner = try EditorDocumentWriteOwner(data: data, lifetimeDocument: document,
            sessionLifetime: session.lifetime, sourceBinding: source,
            onDrained: { drain.originalOwnerDidDrain() })
        session.owner = owner
        return (session, owner)
    }

    /// The caller owns/attaches this session and the original owner BEFORE this
    /// first suspension. The creation child is never cancelled after dispatch.
    func open() async throws {
        guard state == .preparing, createTask == nil, let owner else {
            throw EditorHeartTableError.originalOwnerUnavailable
        }
        try PinkhaHeartTableNative.requireAvailable()
        try validateOriginalSelection()
        try Task.checkCancellation()
        let task = Task { @MainActor [self, owner] in
            try await owner.performRead(contextId: document?.objectId, spaceId: spaceID,
                                         rpcNames: ["WalletCreateSession"]) { [self] in
                try await self.createAndRetainOriginalGrant()
            }
        }
        createTask = task
        do {
            // Task.value does not cancel the owned child when its caller exits.
            try await withTaskCancellationHandler { try await task.value } onCancel: {
                Task { @MainActor [weak self] in self?.retireAndRequestCleanup() }
            }
            try Task.checkCancellation()
            try validateOriginalSelection()
            guard state == .preparing, let grant,
                  grant.accountScope == .full,
                  grant.accountID.utf8.elementsEqual(accountID.utf8),
                  !grant.token.isEmpty, grant.token.utf8.count <= 4_096,
                  !grant.token.utf8.contains(0), grant.appHash.isEmpty, grant.appName.isEmpty,
                  !grant.hasGrant, grant.appExpireAt == 0, grant.appCreatedAt == 0 else {
                throw EditorHeartTableError.invalidFullSession
            }
            state = .open
        } catch {
            let original = error
            try await retireAndDrainThenClose()
            throw original
        }
    }

    private func createAndRetainOriginalGrant() async throws {
        try validateOriginalSelection()
        var request = Anytype_Rpc.Wallet.CreateSession.Request()
        request.mnemonic = try SeedService().obtainSeed()
        let response = try await ClientCommands.walletCreateSession(request).invoke(
            requestMask: { $0 = .init() }, responseMask: { $0.token = ""; $0.appToken = "" })
        // The owned createTask is never cancelled. Original CreateSession
        // returns nil result on every error and Full result only with nil error;
        // its generated Invocation therefore cannot throw a token-plus-error
        // response on this source-bound mnemonic route. Retain the successful
        // grant before our account/scope validation and the outer owner check.
        // An unexpected grant field on that success path still requires close.
        grant = response
    }

    func validateOriginalSelection() throws {
        try accountCapture.validate(); try documentCapture.validate()
        try nativeSpaceLease.validate()
        guard state == .preparing || state == .open,
              manager.editorWriteLifetime === accountCapture.source,
              manager.account.id.utf8.elementsEqual(accountID.utf8),
              manager.account.info.networkId.utf8.elementsEqual(networkID.utf8),
              userInfo.usersId.utf8.elementsEqual(accountID.utf8),
              nativeSpaceLease.accountID.utf8.elementsEqual(accountID.utf8),
              nativeSpaceLease.spaceID.utf8.elementsEqual(spaceID.utf8),
              let document, document.isOpened, document.mode.isHandling,
              document.spaceId.utf8.elementsEqual(spaceID.utf8),
              !networkID.isEmpty, networkID.utf8.count <= 4_096 else {
            throw EditorHeartTableError.originalOwnerUnavailable
        }
    }

    func dispatch(action: PinkhaHeartTableNativeAction, input: Data,
                  beforeNative: @escaping @Sendable () throws -> Void,
                  retainResponse: @escaping @Sendable (Data) throws -> Void,
                  retainNoResponse: @escaping @Sendable (PinkhaHeartNoResponseReason) throws -> Void)
        async throws -> PinkhaHeartQueuedReply {
        do {
            try validateOriginalSelection()
            guard state == .open, grant != nil else { throw EditorHeartTableError.invalidFullSession }
        } catch {
            do { try retainNoResponse(.notDispatched) }
            catch let retention { throw PinkhaHeartTableRetentionFailure(originalBytes: nil,
                originalError: error, retentionError: retention) }
            throw error
        }
        guard let grant else { throw EditorHeartTableError.invalidFullSession }
        return try await PinkhaHeartTableNative.invoke(action: action, fullSessionToken: grant.token,
            exactInput: input, beforeNative: beforeNative, retainResponse: retainResponse,
            retainNoResponse: retainNoResponse)
    }

    func publicationCaptures() throws -> [EditorDocumentWriteCapture] {
        try validateOriginalSelection()
        guard state == .open else { throw EditorHeartTableError.invalidFullSession }
        return [accountCapture, documentCapture, try EditorDocumentWriteCapture(lifetime)]
    }

    /// The same retained original Full token and queued permit interval. This
    /// never opens a replacement session or converts recovered DATA into Apply.
    func dispatchCaptureRecovery(input: Data,
                                 beforeNative: @escaping @Sendable () throws -> Void,
                                 retainResponse: @escaping @Sendable (Data) throws -> Void,
                                 retainNoResponse: @escaping @Sendable (PinkhaHeartNoResponseReason) throws -> Void)
        async throws -> PinkhaHeartQueuedReply {
        do {
            try validateOriginalSelection()
            guard state == .open, grant != nil else { throw EditorHeartTableError.invalidFullSession }
        } catch {
            do { try retainNoResponse(.notDispatched) }
            catch let retention { throw PinkhaHeartTableRetentionFailure(originalBytes: nil,
                originalError: error, retentionError: retention) }
            throw error
        }
        guard let grant else { throw EditorHeartTableError.invalidFullSession }
        return try await PinkhaHeartTableNative.invokeCaptureRecovery(fullSessionToken: grant.token,
            exactCaptureInput: input, beforeNative: beforeNative, retainResponse: retainResponse,
            retainNoResponse: retainNoResponse)
    }

    func nativeReadLeaseDidRetire() { retireAndRequestCleanup() }

    func retire() {
        guard state != .closed else { return }
        lifetime.markUnavailable()
        owner?.retire()
        if state != .closeFailed { state = .retiring }
    }

    private func retireAndRequestCleanup() {
        retire()
        Task { @MainActor [self] in
            do { try await retireAndDrainThenClose() }
            catch { /* Same attached session retains its owned token/closeFailed state. */ }
        }
    }

    func retireAndDrainThenClose() async throws {
        if state == .closed { return }
        retire()
        if let closeTask { try await closeTask.value; return }
        let task = Task { @MainActor [self] in
            if let createTask { _ = await createTask.result }
            if let owner { await drain.waitForOriginalOwner(owner) }
            await lifetime.waitForOperationsToDrain()
            if let token = grant?.token, !token.isEmpty {
                // Cleanup of this exact owned token is the existing original
                // WalletCloseSession route, not a writer dispatch or new grant.
                // No expiring writer TaskLocal/cancellation hides its result.
                try await Task.detached(priority: .userInitiated) {
                    var request = Anytype_Rpc.Wallet.CloseSession.Request(); request.token = token
                    _ = try await ClientCommands.walletCloseSession(request).invoke(requestMask: { $0 = .init() })
                }.value
            }
            grant = nil; createTask = nil
            for observation in observations { observation.cancel() }
            observations.removeAll(); state = .closed
        }
        closeTask = task
        do { try await task.value }
        catch { state = .closeFailed; closeTask = nil; throw EditorHeartTableError.sessionCloseFailed }
        closeTask = nil
    }
}

/// Receives only the actual original owner's terminal drain callback. It owns
/// no child, native permission, queue or replacement dispatch ledger.
@MainActor
final class EditorHeartOriginalOwnerDrain {
    private var completed = false
    private var waiters: [CheckedContinuation<Void, Never>] = []
    func originalOwnerDidDrain() {
        completed = true
        let old = waiters; waiters.removeAll()
        for waiter in old { waiter.resume() }
    }
    func waitForOriginalOwner(_ owner: EditorDocumentWriteOwner) async {
        owner.retire()
        if owner.isDrained { return }
        await withCheckedContinuation { continuation in
            if completed && owner.isDrained { continuation.resume() }
            else { waiters.append(continuation) }
        }
    }
}
#endif
