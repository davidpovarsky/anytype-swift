import Foundation
@_spi(ManagedStructuralWriterRuntime) import PinkhaAnyEngine
@_spi(ManagedStructuralWriterRuntime) import PinkhaAnyHost
import PinkhaAnyIntegration
@_spi(ManagedStructuralWriterRuntime) import PinkhaAnyRuntime
import PinkhaAnyUI
import PinkhaHanlinCore
import PinkhaSharing
import PinkhaManagedIdentity

public enum AnyNativeApplicationError: Error, Equatable, Sendable {
    case busy
    case closed
    case signedOut
    case recoveryBackupRequired
    case managedRecoveryRequired
    case malformedResponse
    case wrongAccount
    case invalidConfiguration
    case secureStorageUnavailable
    case managedReadPolicyMismatch
    case managedStructuralWriterPolicyMismatch
}

/// A verified local provider readback plus a real native account. This receipt
/// is not a remote replication ACK and contains no signing material.
public struct AnyNativeManagedAccount: Sendable {
    public let account: AnyNativeAccount
    public let recovery: AnyManagedIdentityReceipt
}

public struct AnyNativeSpace: Identifiable, Sendable, Equatable {
    public let id: String
    public let name: String
    public let status: String
    public let ownRole: String
}

/// One fully scoped native workspace. UI owners must invalidate their mounted
/// state before close; the session then cancels/drains every document operation.
public struct AnyNativeWorkspaceOwner: Sendable {
    public let client: AnyHTTPClient
    public let session: AnyApplicationSession
    public let journal: AnyProtectedCreationJournal
    public let objects: AnyNativeObjectCreator
    public let blocks: AnyNativeBlockCreator
    public let capabilities: AnyUIFoundationCapabilities
    public let personalNavigation: AnyNativePersonalNavigationStore?

    init(client: AnyHTTPClient, session: AnyApplicationSession, journal: AnyProtectedCreationJournal,
         objects: AnyNativeObjectCreator, blocks: AnyNativeBlockCreator,
         capabilities: AnyUIFoundationCapabilities,
         personalNavigation: AnyNativePersonalNavigationStore? = nil) {
        self.client = client; self.session = session; self.journal = journal
        self.objects = objects; self.blocks = blocks; self.capabilities = capabilities
        self.personalNavigation = personalNavigation
    }

    public var workspace: AnyTorahWorkspace { session.workspace }

    func close() async {
        await session.revokeAndDrain()
        await journal.close()
    }
}

/// The exclusive Any application owner. It never constructs a Heart service,
/// reads a Heart wallet, or passes a Heart object identifier into the new SDK.
/// Account transitions are serialized and drained before the C runtime stops.
public actor AnyNativeApplication {
    private let runtime = AnyEmbeddedRuntime.shared
    private let dataDirectory: URL
    private let vault: any AnyNativeCredentialStoring
    #if DEBUG
    private var beforeNativeAuthentication: (@Sendable () async throws -> Void)?
    #endif
    private var embedded: AnyEmbeddedSession?
    private var account: AnyNativeAccount?
    private var pendingCredential: AnyNativeCredential?
    private var lastNetwork: AnyEmbeddedNetwork?
    private var lastManagedReadPolicy: AnyEmbeddedManagedReadPolicy = .disabled
    private var lastManagedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy = .disabled
    private var workspaceOwner: AnyNativeWorkspaceOwner?
    private var closing = false
    private var shutdown: Task<Void, Never>?
    private var generation = UUID()
    private var calls: [UUID: @Sendable () -> Void] = [:]
    private var drainWaiters: [CheckedContinuation<Void, Never>] = []

    public init(dataDirectory: URL, credentialService: String) throws {
        guard dataDirectory.isFileURL, dataDirectory.path.hasPrefix("/"),
              dataDirectory.path != "/", dataDirectory.lastPathComponent != ".." else {
            throw AnyNativeApplicationError.invalidConfiguration
        }
        self.dataDirectory = dataDirectory
        self.vault = try AnyNativeCredentialVault(service: credentialService)
    }

    #if DEBUG
    /// Fault-injection boundary for real native/Keychain acceptance tests.
    init(dataDirectory: URL, testCredentialStore: any AnyNativeCredentialStoring,
         beforeNativeAuthentication: (@Sendable () async throws -> Void)? = nil) throws {
        guard dataDirectory.isFileURL, dataDirectory.path.hasPrefix("/"),
              dataDirectory.path != "/", dataDirectory.lastPathComponent != ".." else {
            throw AnyNativeApplicationError.invalidConfiguration
        }
        self.dataDirectory = dataDirectory
        self.vault = testCredentialStore
        self.beforeNativeAuthentication = beforeNativeAuthentication
    }
    #endif

    public static func defaultDataDirectory() throws -> URL {
        let support = try FileManager.default.url(for: .applicationSupportDirectory,
            in: .userDomainMask, appropriateFor: nil, create: true)
        return support.appendingPathComponent("PinkhaAnyNativeV1", isDirectory: true)
    }

    public func savedAccounts() throws -> [AnyNativeAccount] { try vault.allMetadata() }
    public func currentAccount() -> AnyNativeAccount? { account }
    public func pendingRecoveryAccount() -> AnyNativeAccount? { pendingCredential?.metadata }
    public func isRunning() -> Bool { embedded != nil }
    public func currentWorkspace() -> AnyNativeWorkspaceOwner? { workspaceOwner }
    public func emergencyStop() -> AnyEmbeddedEmergencyStop? { embedded?.emergencyStop }

    public func start(network: AnyEmbeddedNetwork) async throws {
        try await start(network: network, managedReadPolicy: .disabled)
    }

    /// The host chooses managed network admission explicitly for this owner.
    /// Existing start(network:) callers retain the original disabled policy.
    public func start(network: AnyEmbeddedNetwork,
                      managedReadPolicy: AnyEmbeddedManagedReadPolicy) async throws {
        try await start(network: network, managedReadPolicy: managedReadPolicy,
                        managedStructuralWriterPolicy: .disabled)
    }

    /// Selection is separate from the original account/consent/ACL authority.
    /// The nil linked profile refuses before directory or runtime side effects.
    public func start(network: AnyEmbeddedNetwork,
                      managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                      managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy) async throws {
        try await transition {
            try await self.startOwned(network: network, managedReadPolicy: managedReadPolicy,
                                      managedStructuralWriterPolicy: managedStructuralWriterPolicy)
        }
    }

    /// A presentation may reuse this original owner only with its explicit
    /// policy. The comparison and any start share the original transition.
    func startPresentationIfNeeded(network: AnyEmbeddedNetwork,
                                  managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                                  managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy = .disabled) async throws {
        try await transition {
            try await self.startPresentationOwned(network: network,
                managedReadPolicy: managedReadPolicy,
                managedStructuralWriterPolicy: managedStructuralWriterPolicy)
        }
    }

    private func startPresentationOwned(network: AnyEmbeddedNetwork,
                                        managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                                        managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy) async throws {
        if let embedded {
            guard embedded.managedReadPolicy == managedReadPolicy else {
                throw AnyNativeApplicationError.managedReadPolicyMismatch
            }
            guard embedded.managedStructuralWriterPolicy == managedStructuralWriterPolicy else {
                throw AnyNativeApplicationError.managedStructuralWriterPolicyMismatch
            }
            return
        }
        try await startOwned(network: network, managedReadPolicy: managedReadPolicy,
                             managedStructuralWriterPolicy: managedStructuralWriterPolicy)
    }

    /// One actor-isolated observation; a rejected presentation never reads an
    /// incompatible owner's account state or borrows its emergency stop.
    /// A protected-credential failure may leave no installed runtime, so its
    /// original pending backup remains observable under the last successful
    /// policy. The saved-account result preserves the original vault error.
    func presentationObservation(managedReadPolicy: AnyEmbeddedManagedReadPolicy,
        managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy = .disabled) throws -> (
        generation: UUID?, networkID: String?, emergency: AnyEmbeddedEmergencyStop?,
        account: AnyNativeAccount?, pendingAccount: AnyNativeAccount?,
        savedAccounts: Result<[AnyNativeAccount], any Error>
    ) {
        try Task.checkCancellation()
        guard !closing, shutdown == nil else { throw AnyNativeApplicationError.closed }
        if let embedded {
            guard embedded.managedReadPolicy == managedReadPolicy else {
                throw AnyNativeApplicationError.managedReadPolicyMismatch
            }
            guard embedded.managedStructuralWriterPolicy == managedStructuralWriterPolicy else {
                throw AnyNativeApplicationError.managedStructuralWriterPolicyMismatch
            }
        } else {
            // Another presentation's start may still be awaiting the native
            // actor. Its future session is not this observation's authority.
            guard calls.isEmpty else { throw AnyNativeApplicationError.busy }
            if lastNetwork != nil, lastManagedReadPolicy != managedReadPolicy {
                throw AnyNativeApplicationError.managedReadPolicyMismatch
            }
            if lastNetwork != nil, lastManagedStructuralWriterPolicy != managedStructuralWriterPolicy {
                throw AnyNativeApplicationError.managedStructuralWriterPolicyMismatch
            }
        }
        try AnyEmbeddedRuntime.requireManagedStructuralWriterSelection(managedStructuralWriterPolicy, build: .linked)
        return (embedded?.generation, embedded?.expectedNetworkID, embedded?.emergencyStop, account,
                pendingCredential?.metadata, Result { try vault.allMetadata() })
    }

    private func startOwned(network: AnyEmbeddedNetwork,
                            managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                            managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy) async throws {
        guard embedded == nil else { throw AnyNativeApplicationError.busy }
        try Task.checkCancellation()
        // Pure preflight precedes this owner's original mkdir. Runtime repeats
        // the check before its lease/native call; this is not a start receipt.
        try AnyEmbeddedRuntime.requireManagedStructuralWriterSelection(managedStructuralWriterPolicy, build: .linked)
        guard managedReadPolicy == .disabled || AnyEmbeddedBuild.linked.supportsManagedReadPolicy else {
            throw AnyEmbeddedRuntimeError.unsupportedManagedReadPolicy
        }
        try FileManager.default.createDirectory(at: dataDirectory, withIntermediateDirectories: true,
            attributes: [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication])
        guard AnyEmbeddedBuild.linked.supportsNativeApplication else {
            throw AnyEmbeddedRuntimeError.unexpectedVersion
        }
        let session = try await runtime.start(dataDirectory: dataDirectory, network: network,
            build: .linked, managedReadPolicy: managedReadPolicy,
            managedStructuralWriterPolicy: managedStructuralWriterPolicy)
        embedded = session
        lastNetwork = network
        lastManagedReadPolicy = managedReadPolicy
        lastManagedStructuralWriterPolicy = managedStructuralWriterPolicy
    }

    /// A generated recovery phrase is saved before any successful account
    /// receipt. The UI must show/acknowledge backup before opening documents.
    public func createAccount() async throws -> AnyNativeAccount {
        try await transition { try await self.authenticate(mnemonic: nil, index: 1, generated: true) }
    }

    public func restoreAccount(mnemonic: String, derivationIndex: UInt32 = 1) async throws -> AnyNativeAccount {
        guard !mnemonic.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              mnemonic.utf8.count <= 4096 else { throw AnyNativeApplicationError.invalidConfiguration }
        return try await transition {
            try await self.authenticate(mnemonic: mnemonic, index: derivationIndex, generated: false)
        }
    }

    public func openSavedAccount(id: String) async throws -> AnyNativeAccount {
        try await transition {
            let credential = try await self.readCredential(id: id)
            return try await self.authenticate(mnemonic: credential.mnemonic,
                index: credential.derivationIndex, generated: false,
                preserveBackupRequirement: credential.needsRecoveryBackup, expectedAccountID: id,
                managedRecovery: credential.managedRecovery,
                pendingManagedRecovery: credential.pendingManagedRecovery)
        }
    }

    private func readCredential(id: String) throws -> AnyNativeCredential { try vault.read(accountID: id) }

    private func authenticate(mnemonic: String?, index: UInt32, generated: Bool,
                              preserveBackupRequirement: Bool = false,
                              expectedAccountID: String? = nil,
                              managedRecovery: AnyManagedIdentityBinding? = nil,
                              pendingManagedRecovery: AnyManagedIdentityBinding? = nil,
                              pendingManagedScope: AnyManagedIdentityScope? = nil,
                              pendingManagedProviderID: String? = nil) async throws -> AnyNativeAccount {
        guard let embedded else { throw AnyNativeApplicationError.closed }
        guard account == nil else { throw AnyNativeApplicationError.busy }
        guard pendingCredential == nil else { throw AnyNativeApplicationError.recoveryBackupRequired }
        var validatedAccountID: String?
        do {
            var body: [String: AnyJSON] = [:]
            if let mnemonic {
                body["mnemonic"] = .string(mnemonic)
                body["index"] = .integer(Int64(index))
            }
            let bytes = try JSONEncoder().encode(AnyJSON.object(body))
            try Task.checkCancellation()
            #if DEBUG
            // A test may inject a transient control-transport failure here. The
            // hook receives no credential, request body or response and cannot
            // fabricate native authorization or replace the real Keychain.
            try await beforeNativeAuthentication?()
            #endif
            let response = try await runtime.executeControl(.authenticate, jsonBody: bytes,
                                                            expectedGeneration: embedded.generation)
            let value = try JSONDecoder().decode(AnyJSON.self, from: response)
            guard let id = value["accountId"]?.string, id.hasPrefix("A"), id.utf8.count <= 128,
                  let secret = generated ? value["mnemonic"]?.string : mnemonic, !secret.isEmpty else {
                throw AnyNativeApplicationError.malformedResponse
            }
            validatedAccountID = id
            if let expectedAccountID, id != expectedAccountID { throw AnyNativeApplicationError.wrongAccount }
            let pendingBinding: AnyManagedIdentityBinding?
            if pendingManagedScope != nil || pendingManagedProviderID != nil {
                guard let scope = pendingManagedScope, let providerID = pendingManagedProviderID,
                      scope.networkID == embedded.expectedNetworkID else {
                    throw AnyManagedIdentityError.wrongNetwork
                }
                pendingBinding = try AnyManagedIdentityBinding(providerID: providerID,
                    scope: scope, accountID: id, derivationIndex: index)
            } else {
                pendingBinding = pendingManagedRecovery
            }
            guard managedRecovery == nil || pendingBinding == nil else {
                throw AnyManagedIdentityError.malformedRecord
            }
            for managedRecovery in [managedRecovery, pendingBinding].compactMap({ $0 }) {
                try managedRecovery.validate()
                guard managedRecovery.accountID == id, managedRecovery.derivationIndex == index,
                      managedRecovery.scope.networkID == embedded.expectedNetworkID else {
                    throw AnyManagedIdentityError.wrongAccount
                }
            }
            // Preserve a confirmed credential before any cancellation boundary.
            // A persistence failure may expose it only through explicit recovery
            // UI; it never enables document access or an automatic new account.
            let credential = AnyNativeCredential(version: 1, accountID: id, derivationIndex: index,
                mnemonic: secret, needsRecoveryBackup: generated || preserveBackupRequirement,
                managedRecovery: managedRecovery, pendingManagedRecovery: pendingBinding)
            do { try vault.save(credential) }
            catch {
                pendingCredential = credential
                throw AnyNativeApplicationError.secureStorageUnavailable
            }
            try Task.checkCancellation()
            guard !closing else { throw AnyNativeApplicationError.closed }
            try await PinkhaHanlinAccountOwner.shared.accountDidOpen(id, app: PinkhaHanlinEngineNamespace.any)
            try Task.checkCancellation()
            guard !closing else { throw AnyNativeApplicationError.closed }
            account = credential.metadata
            return credential.metadata
        } catch {
            await failClosedAuthentication(generation: embedded.generation,
                accountID: validatedAccountID ?? expectedAccountID)
            throw error
        }
    }

    private func failClosedAuthentication(generation: UUID, accountID: String? = nil) async {
        let originalAccount = accountID ?? account?.id ?? pendingCredential?.accountID
        account = nil
        await closeHanlinAccount(originalAccount)
        do {
            _ = try await runtime.executeControl(.signOut, expectedGeneration: generation)
        } catch {
            await runtime.stop(expectedGeneration: generation)
            if embedded?.generation == generation { embedded = nil }
        }
    }

    /// Call only from the explicit recovery/backup UI. No receipt includes it.
    public func recoveryPhrase(accountID: String) throws -> String {
        guard !closing else { throw AnyNativeApplicationError.closed }
        let credential: AnyNativeCredential
        if let pendingCredential, pendingCredential.accountID == accountID {
            credential = pendingCredential
        } else {
            credential = try vault.read(accountID: accountID)
        }
        guard credential.managedRecovery == nil, credential.pendingManagedRecovery == nil else {
            throw AnyNativeApplicationError.managedRecoveryRequired
        }
        return credential.mnemonic
    }

    public func acknowledgeRecoveryBackup(accountID: String) async throws {
        try await transition { try await self.acknowledgeOwnedBackup(accountID: accountID) }
    }

    private func acknowledgeOwnedBackup(accountID: String) async throws {
        // A stale backup screen cannot acknowledge or reopen a different active
        // or pending account. The saved credential must retain the exact ID.
        guard pendingCredential == nil || pendingCredential?.accountID == accountID,
              account == nil || account?.id == accountID else {
            throw AnyNativeApplicationError.wrongAccount
        }
        let recovering = pendingCredential?.accountID == accountID
        let old: AnyNativeCredential
        if let pendingCredential, recovering { old = pendingCredential }
        else { old = try vault.read(accountID: accountID) }
        guard old.accountID == accountID else { throw AnyNativeApplicationError.wrongAccount }
        guard old.managedRecovery == nil, old.pendingManagedRecovery == nil else {
            throw AnyNativeApplicationError.managedRecoveryRequired
        }
        let updated = AnyNativeCredential(version: old.version, accountID: old.accountID,
            derivationIndex: old.derivationIndex, mnemonic: old.mnemonic, needsRecoveryBackup: false,
            managedRecovery: old.managedRecovery)
        do { try vault.save(updated) }
        catch { throw AnyNativeApplicationError.secureStorageUnavailable }
        if recovering { pendingCredential = nil }
        if account?.id == accountID {
            account = updated.metadata
            return
        }
        // A prior acknowledgement may have durably saved the same credential
        // and then lost/cancelled native authentication. Retry that saved ID;
        // clearing pendingCredential must not turn a retry into false success.
        if embedded == nil {
            guard let lastNetwork else { throw AnyNativeApplicationError.closed }
            try await startOwned(network: lastNetwork, managedReadPolicy: lastManagedReadPolicy,
                                 managedStructuralWriterPolicy: lastManagedStructuralWriterPolicy)
        }
        _ = try await authenticate(mnemonic: updated.mnemonic, index: updated.derivationIndex,
                                   generated: false, expectedAccountID: updated.accountID, managedRecovery: updated.managedRecovery)
    }

    /// Explicit managed onboarding. Original encrypted-account creation still
    /// requires its existing phrase acknowledgement. A managed account opens
    /// documents only after an independent protected-provider readback.
    public func createManagedAccount(scope: AnyManagedIdentityScope,
                                     consent: AnyManagedIdentityConsent,
                                     recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyNativeManagedAccount {
        try await transition {
            try await self.createManagedAccountOwned(scope: scope, consent: consent, recovery: recovery)
        }
    }

    private func createManagedAccountOwned(scope: AnyManagedIdentityScope,
                                            consent: AnyManagedIdentityConsent,
                                            recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyNativeManagedAccount {
        let run = try requireManagedScope(scope)
        try consent.validate(scope: scope, providerID: recovery.identifier)
        let saved = try vault.allMetadata()
        let matchingPending = saved.contains { metadata in
            metadata.pendingManagedRecovery?.scope == scope
                && metadata.pendingManagedRecovery?.providerID == recovery.identifier
        }
        guard !matchingPending, pendingCredential?.pendingManagedRecovery == nil else {
            throw AnyNativeApplicationError.managedRecoveryRequired
        }
        let created = try await authenticate(mnemonic: nil, index: 1, generated: true,
            pendingManagedScope: scope, pendingManagedProviderID: recovery.identifier)
        do {
            return try await completeManagedRecoveryOwned(accountID: created.id, scope: scope,
                consent: consent, recovery: recovery, run: run)
        } catch {
            await failClosedAuthentication(generation: run, accountID: created.id)
            throw error
        }
    }

    /// Explicit retry for the SAME saved or pending native identity. A missing
    /// protected record never causes an automatic new account to be generated.
    /// Existing accounts are enrolled only after the same explicit consent.
    public func completeManagedRecovery(accountID: String, scope: AnyManagedIdentityScope,
                                        consent: AnyManagedIdentityConsent,
                                        recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyNativeManagedAccount {
        try await transition {
            try await self.completeManagedRecoveryTransition(accountID: accountID, scope: scope,
                consent: consent, recovery: recovery)
        }
    }

    private func completeManagedRecoveryTransition(accountID: String, scope: AnyManagedIdentityScope,
                                                   consent: AnyManagedIdentityConsent,
                                                   recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyNativeManagedAccount {
        let run = try requireManagedScope(scope)
        // Do not sign out an unrelated account for an invalid recovery request.
        guard account == nil || account?.id == accountID,
              pendingCredential == nil || pendingCredential?.accountID == accountID,
              workspaceOwner == nil else { throw AnyNativeApplicationError.busy }
        do {
            return try await completeManagedRecoveryOwned(accountID: accountID, scope: scope,
                consent: consent, recovery: recovery, run: run)
        } catch {
            await failClosedAuthentication(generation: run, accountID: accountID)
            throw error
        }
    }

    private func completeManagedRecoveryOwned(accountID: String, scope: AnyManagedIdentityScope,
                                               consent: AnyManagedIdentityConsent,
                                               recovery: any AnyManagedIdentityRecoveryProvider,
                                               run: UUID) async throws -> AnyNativeManagedAccount {
        try consent.validate(scope: scope, providerID: recovery.identifier)
        guard embedded?.generation == run, !closing, workspaceOwner == nil else {
            throw AnyNativeApplicationError.closed
        }
        guard account == nil || account?.id == accountID,
              pendingCredential == nil || pendingCredential?.accountID == accountID else {
            throw AnyNativeApplicationError.wrongAccount
        }
        let original = try pendingCredential ?? vault.read(accountID: accountID)
        guard original.accountID == accountID else { throw AnyNativeApplicationError.wrongAccount }
        let binding = try AnyManagedIdentityBinding(providerID: recovery.identifier, scope: scope,
            accountID: accountID, derivationIndex: original.derivationIndex)
        if let previous = original.managedRecovery ?? original.pendingManagedRecovery, previous != binding {
            throw AnyManagedIdentityError.conflictingRecord
        }
        // Durable intent is separate from a verified recovery binding. Restart
        // retains the same managed retry without displaying a phrase or opening
        // documents before protected recovery succeeds.
        let pendingEnrollment = AnyNativeCredential(version: original.version, accountID: original.accountID,
            derivationIndex: original.derivationIndex, mnemonic: original.mnemonic,
            needsRecoveryBackup: true, pendingManagedRecovery: binding)
        // A failed recheck must not downgrade an already verified local identity
        // into a new enrollment or silently discard its existing recovery mode.
        let staged = original.managedRecovery == nil ? pendingEnrollment : original
        do { try vault.save(staged) }
        catch {
            pendingCredential = pendingEnrollment
            throw AnyNativeApplicationError.secureStorageUnavailable
        }
        if account?.id == accountID { account = staged.metadata }
        let protectedCredential = try AnyManagedIdentityCredential(binding: binding,
            recoveryMaterial: original.mnemonic)
        let receipt = try await AnyManagedIdentityRecovery.enroll(protectedCredential,
            consent: consent, provider: recovery)
        try Task.checkCancellation()
        guard embedded?.generation == run, !closing else { throw AnyNativeApplicationError.closed }
        let updated = AnyNativeCredential(version: original.version, accountID: original.accountID,
            derivationIndex: original.derivationIndex, mnemonic: original.mnemonic,
            needsRecoveryBackup: false, managedRecovery: receipt.binding)
        do { try vault.save(updated) }
        catch {
            pendingCredential = pendingEnrollment
            throw AnyNativeApplicationError.secureStorageUnavailable
        }
        pendingCredential = nil
        try Task.checkCancellation()
        guard !closing else { throw AnyNativeApplicationError.closed }
        if account?.id == accountID {
            account = updated.metadata
            return AnyNativeManagedAccount(account: updated.metadata, recovery: receipt)
        }
        // Recovery re-enters the original authenticate path and recreates the
        // original account owner. No session or authorization token is invented.
        let opened = try await authenticate(mnemonic: updated.mnemonic, index: updated.derivationIndex,
            generated: false, expectedAccountID: accountID, managedRecovery: receipt.binding)
        return AnyNativeManagedAccount(account: opened, recovery: receipt)
    }

    /// Restore through the protected provider into the original native owner.
    /// Space ACL and the account/run-bound session are checked by connectSpace.
    public func restoreManagedAccount(accountID: String, scope: AnyManagedIdentityScope,
                                       consent: AnyManagedIdentityConsent,
                                       recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyNativeManagedAccount {
        try await transition {
            try await self.restoreManagedAccountOwned(accountID: accountID, scope: scope,
                consent: consent, recovery: recovery)
        }
    }

    private func restoreManagedAccountOwned(accountID: String, scope: AnyManagedIdentityScope,
                                             consent: AnyManagedIdentityConsent,
                                             recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyNativeManagedAccount {
        _ = try requireManagedScope(scope)
        guard account == nil, pendingCredential == nil, workspaceOwner == nil else {
            throw AnyNativeApplicationError.busy
        }
        let recovered = try await AnyManagedIdentityRecovery.restore(scope: scope,
            accountID: accountID, consent: consent, provider: recovery)
        let credential = recovered.credential
        let opened = try await authenticate(mnemonic: credential.recoveryMaterial,
            index: credential.binding.derivationIndex, generated: false,
            expectedAccountID: accountID, managedRecovery: credential.binding)
        return AnyNativeManagedAccount(account: opened, recovery: recovered.receipt)
    }

    /// Read-only configuration of the currently running native network.
    /// Hosts do not infer a network identifier from an app name or a URL.
    public func managedIdentityScope(namespace: String) throws -> AnyManagedIdentityScope {
        guard !closing, let embedded else { throw AnyNativeApplicationError.closed }
        return try AnyManagedIdentityScope(namespace: namespace, networkID: embedded.expectedNetworkID)
    }

    public func managedRecoveryAccounts(scope: AnyManagedIdentityScope,
                                        consent: AnyManagedIdentityConsent,
                                        recovery: any AnyManagedIdentityRecoveryProvider) async throws -> [AnyManagedIdentityBinding] {
        try await transition {
            try await self.managedRecoveryAccountsOwned(scope: scope, consent: consent, recovery: recovery)
        }
    }

    private func managedRecoveryAccountsOwned(scope: AnyManagedIdentityScope,
                                               consent: AnyManagedIdentityConsent,
                                               recovery: any AnyManagedIdentityRecoveryProvider) async throws -> [AnyManagedIdentityBinding] {
        let run = try requireManagedScope(scope)
        try consent.validate(scope: scope, providerID: recovery.identifier)
        let bindings = try await recovery.availableAccounts(scope: scope)
        guard bindings.count <= 128 else { throw AnyManagedIdentityError.malformedRecord }
        var seen = Set<String>()
        for binding in bindings {
            try binding.validate()
            guard binding.scope == scope, binding.providerID == recovery.identifier,
                  seen.insert(binding.accountID).inserted else {
                throw AnyManagedIdentityError.malformedRecord
            }
        }
        try Task.checkCancellation()
        guard !closing, embedded?.generation == run else { throw AnyNativeApplicationError.closed }
        return bindings
    }

    private func requireManagedScope(_ scope: AnyManagedIdentityScope) throws -> UUID {
        try scope.validate()
        guard !closing, let embedded else { throw AnyNativeApplicationError.closed }
        guard scope.networkID == embedded.expectedNetworkID else { throw AnyManagedIdentityError.wrongNetwork }
        return embedded.generation
    }

    public func listSpaces() async throws -> [AnyNativeSpace] {
        try await transition {
            let client = try await self.accountClient(requireBackup: true)
            let value = try await client.requestJSON(method: "GET", path: ["v1", "spaces"])
            guard let spaces = value["spaces"]?.array, spaces.count <= 10_000 else {
                throw AnyNativeApplicationError.malformedResponse
            }
            var seen = Set<String>()
            return try spaces.map { raw in
                guard let id = raw["id"]?.string, AnyEditorBlock.validID(id),
                      seen.insert(id).inserted, let status = raw["status"]?.string,
                      let role = raw["ownRole"]?.string else {
                    throw AnyNativeApplicationError.malformedResponse
                }
                return AnyNativeSpace(id: id, name: raw["name"]?.string ?? "",
                                      status: status, ownRole: role)
            }
        }
    }

    public func createSpace(name: String) async throws -> String {
        guard !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              name.utf8.count <= 512 else { throw AnyNativeApplicationError.invalidConfiguration }
        return try await transition {
            let client = try await self.accountClient(requireBackup: true)
            let value = try await client.requestJSON(method: "POST", path: ["v1", "spaces"],
                                                     body: .object(["name": .string(name)]))
            guard let id = value["id"]?.string, AnyEditorBlock.validID(id) else {
                throw AnyNativeApplicationError.malformedResponse
            }
            return id
        }
    }

    /// Joining uses the native coordinator protocol; a pending HTTP 202 never
    /// becomes an active-space receipt just because its body says "active".
    public func joinSpace(invitation: String) async throws -> PinkhaSharingJoinResult {
        let token = invitation.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !token.isEmpty, token.utf8.count <= 16_384, !token.utf8.contains(0) else {
            throw AnyNativeApplicationError.invalidConfiguration
        }
        return try await transition {
            let client = try await self.accountClient(requireBackup: true)
            let result = try await client.requestJSONResponse(method: "POST", path: ["v1", "spaces", "join"],
                body: .object(["inviteToken": .string(token)]), maximumResponseBytes: 128 * 1024)
            guard let id = result.body["id"]?.string, AnyEditorBlock.validID(id),
                  let status = result.body["status"]?.string else {
                throw AnyNativeApplicationError.malformedResponse
            }
            switch result.statusCode {
            case 201:
                guard status == "active" else { throw AnyNativeApplicationError.malformedResponse }
                return try PinkhaSharingJoinResult(spaceID: id, status: .active)
            case 202:
                return try PinkhaSharingJoinResult(spaceID: id,
                    status: status == "joining" ? .awaitingApproval : .loading)
            default:
                throw AnyNativeApplicationError.malformedResponse
            }
        }
    }

    /// Explicit user-requested deletion. Native derived spaces remain protected
    /// by the server; no other account or legacy local store is touched.
    public func deleteSpace(id: String) async throws {
        guard AnyEditorBlock.validID(id) else { throw AnyNativeApplicationError.invalidConfiguration }
        try await transition { try await self.deleteOwnedSpace(id: id) }
    }

    private func deleteOwnedSpace(id: String) async throws {
        let client = try accountClient(requireBackup: true)
        if workspaceOwner?.workspace.spaceID == id { await closeOwnedSpace() }
        _ = try await client.requestJSON(method: "DELETE", path: ["v1", "spaces", id])
    }

    /// Forget only the device cache, after a fresh exact protected-provider
    /// readback. This does not delete native documents or revoke recovery.
    public func forgetManagedAccount(id: String, consent: AnyManagedIdentityConsent,
                                     recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyManagedIdentityReceipt {
        try await transition {
            try await self.forgetManagedAccountOwned(id: id, consent: consent, recovery: recovery)
        }
    }

    private func forgetManagedAccountOwned(id: String, consent: AnyManagedIdentityConsent,
                                           recovery: any AnyManagedIdentityRecoveryProvider) async throws -> AnyManagedIdentityReceipt {
        guard !closing, account?.id != id, pendingCredential?.accountID != id else {
            throw AnyNativeApplicationError.busy
        }
        let local = try vault.read(accountID: id)
        guard !local.needsRecoveryBackup, local.pendingManagedRecovery == nil,
              let binding = local.managedRecovery else {
            throw AnyNativeApplicationError.managedRecoveryRequired
        }
        let run = try requireManagedScope(binding.scope)
        let restored = try await AnyManagedIdentityRecovery.restore(scope: binding.scope,
            accountID: id, consent: consent, provider: recovery)
        guard restored.credential.binding == binding,
              Data(restored.credential.recoveryMaterial.utf8) == Data(local.mnemonic.utf8) else {
            throw AnyManagedIdentityError.verificationFailed
        }
        try Task.checkCancellation()
        guard !closing, account?.id != id, pendingCredential?.accountID != id else {
            throw AnyNativeApplicationError.busy
        }
        guard embedded?.generation == run else { throw AnyNativeApplicationError.closed }
        // Recheck under the existing exclusive native runtime owner after
        // provider I/O. Unrelated keychain metadata never authorizes retirement.
        let current = try vault.read(accountID: id)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        guard try encoder.encode(current) == encoder.encode(local) else {
            throw AnyManagedIdentityError.conflictingRecord
        }
        try vault.remove(accountID: id)
        do {
            _ = try vault.read(accountID: id)
            throw AnyNativeApplicationError.secureStorageUnavailable
        } catch AnyNativeVaultError.missingCredential {
            return restored.receipt
        }
    }

    public func removeSavedAccount(id: String) throws {
        guard !closing, calls.isEmpty, account?.id != id else { throw AnyNativeApplicationError.busy }
        let credential = try vault.read(accountID: id)
        guard credential.managedRecovery == nil, credential.pendingManagedRecovery == nil else {
            throw AnyNativeApplicationError.managedRecoveryRequired
        }
        guard !credential.needsRecoveryBackup else { throw AnyNativeApplicationError.recoveryBackupRequired }
        try vault.remove(accountID: id)
    }

    /// Opening a Space verifies current membership and every native activation
    /// capability. It does not implicitly create or repair the Pinkha schema.
    public func connectSpace(id: String) async throws -> AnyNativeWorkspaceOwner {
        guard AnyEditorBlock.validID(id) else { throw AnyNativeApplicationError.invalidConfiguration }
        return try await transition { try await self.connectOwnedSpace(id: id) }
    }

    private func connectOwnedSpace(id: String) async throws -> AnyNativeWorkspaceOwner {
        let client = try accountClient(requireBackup: true)
        guard let embedded else { throw AnyNativeApplicationError.closed }
        let expectedNetworkID = embedded.expectedNetworkID
        if let current = workspaceOwner, current.workspace.spaceID == id { return current }
        if let previous = workspaceOwner {
            workspaceOwner = nil
            await previous.close()
        }
        let workspace = try AnyTorahWorkspace(accountID: client.expectedAccountID, spaceID: id)
        let session = try await AnyApplicationSession.connect(client: client, workspace: workspace)
        var openedJournal: AnyProtectedCreationJournal?
        do {
            let member = try await client.requestJSON(method: "GET", path: ["v1", "spaces", id, "members", "me"])
            try AnyHTTPTorahTargetAccess.validateMember(member, workspace: workspace, intent: .read)
            let capabilities = try await AnyUIFoundationCapabilities.verify(client: client, session: session)
            guard client.hasManagedAuthorization else { throw AnyNativeApplicationError.invalidConfiguration }
            let gateway = try await client.requestJSON(method: "GET", path: ["v1", "pinkha", "capabilities"])
            guard gateway["mobileManagedTokenGateway"]?.integer == 1 else {
                throw AnyUIActivationError.missingCapability("mobileManagedTokenGateway")
            }
            let personalNavigation = try await session.perform { lease in
                let binding = try await client.nativeAccountRunBinding(expectedNetworkID: expectedNetworkID)
                try await lease.validate()
                return try AnyNativePersonalNavigationStore(client: client,
                    workspace: lease.workspace, binding: binding)
            }
            let journal = try await AnyProtectedCreationJournal.open(workspace: workspace)
            openedJournal = journal
            let objects = try AnyNativeObjectCreator(client: client, workspace: workspace, journal: journal)
            let blocks = try AnyNativeBlockCreator(client: client, workspace: workspace, journal: journal,
                                                    allowedTypeIDs: capabilities.allowedTargetTypes,
                                                    documentTypePolicy: .nativeCanonicalEditorV1)
            try Task.checkCancellation()
            guard !closing else { throw AnyNativeApplicationError.closed }
            let owner = AnyNativeWorkspaceOwner(client: client, session: session, journal: journal,
                objects: objects, blocks: blocks, capabilities: capabilities,
                personalNavigation: personalNavigation)
            workspaceOwner = owner
            return owner
        } catch {
            await session.revokeAndDrain()
            await openedJournal?.close()
            throw error
        }
    }

    /// Explicit experimental owner intake. Identity and current generation are
    /// taken only from this application's existing private owner/session. The
    /// callback remains the original independent consent check; it cannot
    /// provide a runtime generation, profile or successful identity receipt.
    /// Existing starts are disabled and the linked writer profile is nil.
    public func bindManagedExperimentalStructuralOwner(
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedExperimentalStructuralOwner {
        try await transition {
            try await self.bindOwnedManagedExperimentalStructuralOwner(authorize: authorize)
        }
    }

    /// The managed workspace retains only its actual original owner. Compare
    /// that session within the same transition; never nest the public binder.
    func bindManagedExperimentalStructuralOwner(
        expectedOwner: AnyNativeWorkspaceOwner,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedExperimentalStructuralOwner {
        try await transition {
            try await self.bindExpectedManagedExperimentalStructuralOwner(
                expectedOwner: expectedOwner, authorize: authorize)
        }
    }

    private func bindExpectedManagedExperimentalStructuralOwner(
        expectedOwner: AnyNativeWorkspaceOwner,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedExperimentalStructuralOwner {
        guard !closing, shutdown == nil,
              workspaceOwner?.session === expectedOwner.session else {
            throw AnyNativeApplicationError.closed
        }
        let candidate = try await bindOwnedManagedExperimentalStructuralOwner(authorize: authorize)
        // The original bind has performed the final real Runtime/native-run
        // fence. No further suspension precedes this same-session check.
        try Task.checkCancellation()
        guard !closing, shutdown == nil,
              workspaceOwner?.session === expectedOwner.session else {
            throw AnyNativeApplicationError.closed
        }
        return candidate
    }

    private func bindOwnedManagedExperimentalStructuralOwner(
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyManagedExperimentalStructuralOwner {
        let client = try accountClient(requireBackup: true)
        guard let embedded, let account, let owner = workspaceOwner else {
            throw AnyNativeApplicationError.closed
        }
        guard owner.workspace.accountID.utf8.elementsEqual(account.id.utf8),
              owner.client.expectedAccountID.utf8.elementsEqual(account.id.utf8) else {
            throw AnyNativeApplicationError.wrongAccount
        }
        let selection = try await runtime.captureManagedStructuralSelection(for: embedded)
        let startup = try await owner.session.perform { lease in
            try await lease.validate()
            try await authorize()
            try await lease.validate()
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: embedded.expectedNetworkID)
            let observed = try await AnyManagedExperimentalStructuralStartup.captureOriginalNativeRun(
                client: client, binding: binding)
            try await lease.validate()
            return observed
        }
        let service = try await AnyManagedWorkspaceService.attach(
            client: owner.client, session: owner.session, journal: owner.journal,
            objects: owner.objects, blocks: owner.blocks,
            expectedNetworkID: embedded.expectedNetworkID)
        // The Host candidate remains private until the final original Runtime
        // comparison. Host has completed its own account/run, consent and lease
        // checks, and seals the same original native run into this candidate.
        let candidate = try await service.bindManagedExperimentalStructuralOwner(
            startup: startup, authorize: authorize)
        try await runtime.requireCurrentManagedStructuralSelection(selection, for: embedded)
        // No suspension from the final Runtime observation through these own
        // actor checks and return. transition also fences application shutdown.
        try Task.checkCancellation()
        guard !closing, shutdown == nil,
              self.embedded?.generation == embedded.generation,
              workspaceOwner?.session === owner.session,
              self.account?.id.utf8.elementsEqual(account.id.utf8) == true,
              self.account?.needsRecoveryBackup == false,
              self.account?.pendingManagedRecovery == nil else {
            throw AnyNativeApplicationError.closed
        }
        return candidate
    }

    /// Read-only routing metadata for the exact already-open presentation.
    /// The actual embedded runtime supplies its network identity. This value
    /// authorizes no native operation and does not start or reopen an account.
    func selectedDestinationNetworkID(expectedSession: AnyApplicationSession) throws -> String {
        try Task.checkCancellation()
        guard !closing, shutdown == nil, calls.isEmpty else { throw AnyNativeApplicationError.busy }
        guard let owner = workspaceOwner, owner.session === expectedSession,
              let embedded, let account else { throw AnyNativeApplicationError.closed }
        guard Data(owner.workspace.accountID.utf8) == Data(account.id.utf8),
              Data(owner.client.expectedAccountID.utf8) == Data(account.id.utf8) else {
            throw AnyNativeApplicationError.wrongAccount
        }
        return embedded.expectedNetworkID
    }

    private func accountClient(requireBackup: Bool) throws -> AnyHTTPClient {
        guard !closing, let embedded, let account else { throw AnyNativeApplicationError.signedOut }
        guard !requireBackup || (!account.needsRecoveryBackup && account.pendingManagedRecovery == nil) else {
            throw AnyNativeApplicationError.recoveryBackupRequired
        }
        return try embedded.dataClient(expectedAccountID: account.id)
    }

    public func closeSpace() async throws {
        try await transition { await self.closeOwnedSpace() }
    }

    private func closeOwnedSpace() async {
        let current = workspaceOwner
        workspaceOwner = nil
        await current?.close()
    }

    public func signOut() async throws {
        try await transition { try await self.signOutOwned() }
    }

    private func signOutOwned() async throws {
        guard let embedded else { throw AnyNativeApplicationError.closed }
        await closeHanlinAccount(account?.id ?? pendingCredential?.accountID)
        await closeOwnedSpace()
        _ = try await runtime.executeControl(.signOut, expectedGeneration: embedded.generation)
        account = nil
    }

    /// Called only after the native UI has revoked/dismissed its owners.
    /// In-flight effects settle their original-scope receipts before stop.
    public func stop() async {
        await stopOwned(expectedPresentationPolicy: nil)
    }

    /// A rejected or stale presentation cannot retire a differently configured
    /// owner, or cancel a start that has not installed a matching session.
    func stopPresentation(managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                          managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy = .disabled) async {
        await stopOwned(expectedPresentationPolicy: (managedReadPolicy, managedStructuralWriterPolicy))
    }

    private func stopOwned(expectedPresentationPolicy: (
        read: AnyEmbeddedManagedReadPolicy, writer: AnyManagedStructuralWriterPolicy
    )?) async {
        if let expectedPresentationPolicy {
            guard let embedded, embedded.managedReadPolicy == expectedPresentationPolicy.read,
                  embedded.managedStructuralWriterPolicy == expectedPresentationPolicy.writer else { return }
        }
        // The policy check and retirement prelude have no suspension between
        // them. Never enter a transition here: shutdown drains those tickets.
        if let shutdown {
            await shutdown.value
            return
        }
        closing = true
        generation = UUID()
        for cancel in calls.values { cancel() }
        let task = Task { await self.finishShutdown() }
        shutdown = task
        await task.value
        shutdown = nil
        closing = false
    }

    private func finishShutdown() async {
        await closeHanlinAccount(account?.id ?? pendingCredential?.accountID)
        if !calls.isEmpty {
            await withCheckedContinuation { drainWaiters.append($0) }
        }
        // An authentication already in flight may have finished while draining.
        await closeHanlinAccount(account?.id ?? pendingCredential?.accountID)
        await closeOwnedSpace()
        if let embedded {
            await runtime.stop(expectedGeneration: embedded.generation)
        }
        embedded = nil
        account = nil
    }

    /// Ordinary logout/background stop revokes the shared account owner before
    /// native operations drain. Its original protected receipts remain intact.
    /// Credential forgetting does not mean erasing document or journal data.
    private func closeHanlinAccount(_ accountID: String?) async {
        guard let accountID, !accountID.isEmpty else { return }
        // The retained removeData:false path first revokes synchronously on
        // MainActor and performs no fallible filesystem removal.
        try? await PinkhaHanlinAccountOwner.shared.closeAccount(accountID, removeData: false, app: PinkhaHanlinEngineNamespace.any)
    }

    private func transition<Value: Sendable>(
        _ action: @escaping @Sendable () async throws -> Value
    ) async throws -> Value {
        guard !closing else { throw AnyNativeApplicationError.closed }
        guard calls.isEmpty else { throw AnyNativeApplicationError.busy }
        let ticket = UUID(), current = generation
        let task = Task { try await action() }
        calls[ticket] = { task.cancel() }
        defer {
            calls.removeValue(forKey: ticket)
            if calls.isEmpty {
                let waiters = drainWaiters
                drainWaiters.removeAll()
                for waiter in waiters { waiter.resume() }
            }
        }
        return try await withTaskCancellationHandler {
            let result = try await task.value
            guard !closing, generation == current else { throw AnyNativeApplicationError.closed }
            try Task.checkCancellation()
            return result
        } onCancel: { task.cancel() }
    }
}
