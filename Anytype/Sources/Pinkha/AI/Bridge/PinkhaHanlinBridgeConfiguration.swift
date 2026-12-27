import Foundation
import iTorahAccountKit
import HanlinHostContracts
import HanlinExternalBridge
import Observation
import PinkhaHanlinCore
import PinkhaKit
import UIKit


extension ITorahEnrolledHost: @retroactive HanlinBridgeCredentialProvider {
    func bind(_ context: HanlinHostContext) {
        let ns = context.namespace
        bind(app: ns.app, account: ns.account, workspace: ns.workspace, space: ns.space,
             scene: context.sceneID, generation: context.generation)
    }
}

/// Deployment/authentication supplies the exact issuer, gateway resource and
/// verified account mapping. A native account ID is never treated as an OAuth
/// subject, and constructing configuration never starts login or a connection.
@MainActor
final class PinkhaHanlinBridgeConfiguration {
    let generation: UUID
    let nativeAccountID: String
    let device: HanlinBridgeDeviceIdentity
    private let enrollmentProfile: String?
    let credentials: HanlinBridgeOAuthClient?
    let transport: HanlinBridgeHTTPTransport?
    let selection: String?
    let torahProviderIDs: Set<String>
    let allowTorahNetwork: Bool
    let authorizationSession: @MainActor @Sendable (UIWindow, URL, URL) async throws -> URL
    let validateAuthenticatedAccount: @MainActor @Sendable () throws -> Void

    init(nativeAccountID: String, selection: String) throws {
        guard !nativeAccountID.isEmpty, Bundle.main.bundleIdentifier == "io.anytype.app.NA6HPWARQ2",
              UIDevice.current.identifierForVendor != nil else {
            throw HanlinBridgeOAuthError.invalidConfiguration
        }
        self.generation = UUID()
        self.nativeAccountID = nativeAccountID
        self.selection = selection
        let profile = selection + "/" + nativeAccountID
        enrollmentProfile = profile
        let identity = try Self.enrollment(profile, selection: selection)
        self.device = try .init(deviceID: identity.deviceID,
                                 deviceName: UIDevice.current.name, appName: PinkhaName.app.text)
        credentials = nil
        transport = nil
        torahProviderIDs = ["otzaria", "zayit"]
        allowTorahNetwork = false
        authorizationSession = { _, _, _ in throw HanlinBridgeOAuthError.invalidConfiguration }
        validateAuthenticatedAccount = { _ = try ITorahHostBinding.activeToken(matching: selection) }
        try validateAuthenticatedAccount()
    }

    private static func enrollment(_ profile: String, selection: String) throws -> ITorahEnrolledHost {
        guard let bundle = Bundle.main.bundleIdentifier else { throw HanlinBridgeOAuthError.invalidConfiguration }
        return try ITorahEnrolledHost(service: "pinkha", appID: bundle, profile: profile) {
            try ITorahHostBinding.activeToken(matching: selection)
        }
    }

    // The context binding belongs to a single window. A second editor must not replace it.
    func connection() throws -> (HanlinBridgeHTTPTransport, ITorahEnrolledHost?) {
        if let transport { return (transport, nil) }
        guard let selection, let enrollmentProfile,
              let url = URL(string: "https://mcp.itorah.pp.ua") else {
            throw HanlinBridgeOAuthError.invalidConfiguration
        }
        let provider = try Self.enrollment(enrollmentProfile, selection: selection)
        guard provider.deviceID == device.deviceID else { throw HanlinBridgeOAuthError.invalidConfiguration }
        return (try HanlinBridgeHTTPTransport(gatewayURL: url, credentials: provider), provider)
    }

    init(generation: UUID, nativeAccountID: String, gatewayURL: URL,
         credentials: HanlinBridgeOAuthClient,
         authorizationSession: @escaping @MainActor @Sendable (UIWindow, URL, URL) async throws -> URL,
         device: HanlinBridgeDeviceIdentity,
         torahProviderIDs: Set<String> = ["otzaria", "zayit"],
         allowTorahNetwork: Bool = false,
         validateAuthenticatedAccount: @escaping @MainActor @Sendable () throws -> Void) throws {
        guard !nativeAccountID.isEmpty,
              credentials.configuration.resource.absoluteString == gatewayURL.appendingPathComponent("mcp").absoluteString else {
            throw HanlinBridgeOAuthError.invalidConfiguration
        }
        // The authentication owner supplies its ONE original OAuth actor for
        // this issuer/client/resource/subject slot, shared by all native windows.
        self.generation = generation
        self.nativeAccountID = nativeAccountID
        self.device = device
        enrollmentProfile = nil
        self.torahProviderIDs = torahProviderIDs
        self.allowTorahNetwork = allowTorahNetwork
        selection = nil
        self.credentials = credentials
        transport = try HanlinBridgeHTTPTransport(gatewayURL: gatewayURL, credentials: credentials)
        self.authorizationSession = authorizationSession
        self.validateAuthenticatedAccount = validateAuthenticatedAccount
    }
}

/// Authenticated application configuration, observed by every actual window.
/// The original account owner retains this lifetime even with no visible Home.
/// No consent, token or fallback principal is stored here: the original P3
/// OAuth/Keychain actor and each original native window retain their authority.
@MainActor @Observable
final class PinkhaHanlinBridgeConfigurationOwner: PinkhaHanlinOwnedExternalLifetime {
    static let shared = PinkhaHanlinBridgeConfigurationOwner()
    private(set) var configuration: PinkhaHanlinBridgeConfiguration?

    @ObservationIgnored private let accounts = PinkhaHanlinAccountOwner.shared
    @ObservationIgnored private var epoch = UUID()
    @ObservationIgnored private var acceptedGenerations = Set<UUID>()
    @ObservationIgnored private var pendingConfiguration: PinkhaHanlinBridgeConfiguration?
    @ObservationIgnored private var publication: Task<Void, any Error>?
    @ObservationIgnored private var retirement: Task<Void, any Error>?

    private init() { }

    func synchronizeLinkedAccount(_ account: String) {
        let selected = ITorahHostBinding.selectedFingerprint
        let existing = pendingConfiguration ?? configuration
        if let existing {
            guard let selection = existing.selection else { return } // Existing OAuth installation.
            if selection == selected, existing.nativeAccountID == account,
               (try? existing.validateAuthenticatedAccount()) != nil { return }
        }
        guard !selected.isEmpty,
              let next = try? PinkhaHanlinBridgeConfiguration(nativeAccountID: account, selection: selected) else {
            if existing != nil { removeAuthenticatedConfiguration() }
            return
        }
        _ = try? installAuthenticated(next)
    }

    /// Call from the authenticated configuration producer, then await the
    /// returned task before treating this generation as installed. Revocation
    /// is synchronous; a cancelled publication never cancels the retained drain.
    @discardableResult
    func installAuthenticated(_ next: PinkhaHanlinBridgeConfiguration) throws -> Task<Void, any Error> {
        let observed = epoch
        try next.validateAuthenticatedAccount()
        guard epoch == observed else { throw HanlinBridgeOAuthError.superseded }
        if configuration === next { return Task { @MainActor in try self.validate(next) } }
        if pendingConfiguration === next, let publication, !publication.isCancelled { return publication }
        guard !acceptedGenerations.contains(next.generation) else {
            throw HanlinBridgeOAuthError.invalidConfiguration
        }
        let (ticket, predecessor) = beginRemoval()
        guard epoch == ticket else { throw HanlinBridgeOAuthError.superseded }
        pendingConfiguration = next
        let task = Task<Void, any Error> { @MainActor [self] in
            defer {
                if epoch == ticket { pendingConfiguration = nil; publication = nil }
            }
            try await predecessor.value
            try Task.checkCancellation()
            guard epoch == ticket, pendingConfiguration === next else { throw HanlinBridgeOAuthError.superseded }
            // The SAME account owner has now unregistered the preceding checked
            // configuration lifetime. An obsolete completion cannot register
            // or remove a newer generation.
            try next.validateAuthenticatedAccount()
            guard epoch == ticket, pendingConfiguration === next else { throw HanlinBridgeOAuthError.superseded }
            try accounts.registerExternalLifetime(self, account: next.nativeAccountID)
            acceptedGenerations.insert(next.generation)
            configuration = next
            guard epoch == ticket, configuration === next else { throw HanlinBridgeOAuthError.superseded }
        }
        publication = task
        return task
    }

    /// Actual configuration removal uses the original account-owned barrier,
    /// including pending Connect/factory/native work in every receiving window.
    @discardableResult
    func removeAuthenticatedConfiguration() -> Task<Void, any Error> { beginRemoval().1 }

    func validate(_ configuration: PinkhaHanlinBridgeConfiguration) throws {
        guard self.configuration === configuration else { throw HanlinBridgeOAuthError.superseded }
        let observed = epoch
        try configuration.validateAuthenticatedAccount()
        guard self.configuration === configuration, epoch == observed else { throw HanlinBridgeOAuthError.superseded }
    }

    /// Invoked by ORIGINAL native logout/engine close before its first await.
    /// Repeating revocation of an already-retiring generation is idempotent.
    func revokeExternalLifetime() {
        guard configuration != nil || pendingConfiguration != nil else { return }
        invalidatePublication()
        _ = retireCurrentConfiguration()
    }

    func drainExternalLifetime() async throws {
        if let retirement { try await retirement.value }
    }

    private func invalidatePublication() {
        epoch = UUID()
        publication?.cancel()
        publication = nil
        pendingConfiguration = nil
    }

    private func beginRemoval() -> (UUID, Task<Void, any Error>) {
        invalidatePublication()
        let ticket = epoch
        let native = retireCurrentConfiguration()
        // This retains failures on the ORIGINAL account owner, independently of
        // SwiftUI observation or whether any Home/window still exists.
        let joined = accounts.ownsExternalLifetime(self) ? accounts.retireExternalLifetime(self) : native
        return (ticket, joined)
    }

    private func retireCurrentConfiguration() -> Task<Void, any Error> {
        guard let original = configuration else { return retirement ?? Task { } }
        let previous = retirement
        let windowDrain = ConfigurationWindowDrain()
        let task = Task<Void, any Error> { @MainActor in
            var failure: (any Error)?
            if let previous {
                do { try await previous.value } catch { failure = error }
            }
            // Filled synchronously below, before this MainActor task can run.
            if let windows = windowDrain.task {
                do { try await windows.value } catch { failure = failure ?? error }
            } else { failure = failure ?? HanlinBridgeOAuthError.superseded }
            // Use the original OAuth revocation and Keychain CAS semantics.
            // revoke() does not promise a joined refresh worker; this completion
            // is not labelled an additional OAuth-worker handoff proof.
            do { try await original.credentials?.revoke() } catch { failure = failure ?? error }
            if let failure { throw failure }
        }
        retirement = task // Retain before observation or native callbacks reenter.
        configuration = nil // Reject stale native validation BEFORE any await.
        windowDrain.task = accounts.retireExternalConfiguration(
            account: original.nativeAccountID, excluding: self)
        return task
    }
}

@MainActor
private final class ConfigurationWindowDrain {
    var task: Task<Void, any Error>?
}
