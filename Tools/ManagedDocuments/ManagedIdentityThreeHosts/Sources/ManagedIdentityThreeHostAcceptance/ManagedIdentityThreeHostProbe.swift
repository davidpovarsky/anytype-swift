import CryptoKit
import Foundation
import PinkhaManagedIdentity
import Security

/// Acceptance-only hooks executed INSIDE each actual signed application.
/// This package never creates a native runtime or accepts a replacement provider.
/// The consumer-owned callback must call its existing native account owner.
public enum ManagedIdentityThreeHostProbe {
    public enum Role: String, Codable, Sendable {
        case pinkha, notebook, otzaria, excludedReader
    }

    public enum ProbeError: Error, Equatable, Sendable {
        case wrongHost, wrongExecutable, invalidConfiguration, unsupportedPlatform
        case alreadyEnrolled, wrongNativeObservation, expectedRevocation, unexpectedRead
    }

    public struct Configuration: Sendable {
        public let runID: UUID
        public let role: Role
        public let expectedBundleID: String
        public let expectedExecutableSHA256: String
        public let signedPreflightSHA256: String
        public let scope: AnyManagedIdentityScope
        public let recovery: AnyManagedKeychainIdentityRecovery

        /// The access group and executable hash come from the exact signed-app
        /// preflight. There is no default group or private-provider fallback.
        public init(runID: UUID, role: Role, expectedBundleID: String,
                    expectedExecutableSHA256: String, signedPreflightSHA256: String,
                    actualNativeNetworkID: String, accessGroup: String) throws {
            guard !expectedBundleID.isEmpty, expectedBundleID.utf8.count <= 256,
                  expectedBundleID.utf8.allSatisfy({ $0 >= 33 && $0 <= 126 }),
                  ManagedIdentityThreeHostProbe.isSHA256(expectedExecutableSHA256),
                  ManagedIdentityThreeHostProbe.isSHA256(signedPreflightSHA256) else {
                throw ProbeError.invalidConfiguration
            }
            let suffix = runID.uuidString.lowercased()
            // Same explicit service/namespace convention as managedInterop.
            let recovery = try AnyManagedKeychainIdentityRecovery(
                service: "io.itorah.managed.recovery." + suffix, accessGroup: accessGroup)
            self.runID = runID; self.role = role
            self.expectedBundleID = expectedBundleID
            self.expectedExecutableSHA256 = expectedExecutableSHA256
            self.signedPreflightSHA256 = signedPreflightSHA256
            self.scope = try AnyManagedIdentityScope(
                namespace: "io.itorah.managed." + suffix, networkID: actualNativeNetworkID)
            self.recovery = recovery
        }

        /// The original disclosure UI or authorized synthetic runner supplies
        /// both explicit choices; neither acknowledgement defaults to true.
        public func consent(serverReadableContentAcknowledged: Bool,
                            protectedIdentityRecoveryAcknowledged: Bool) throws -> AnyManagedIdentityConsent {
            try AnyManagedIdentityConsent(scope: scope, providerID: recovery.identifier,
                serverReadableContentAcknowledged: serverReadableContentAcknowledged,
                protectedIdentityRecoveryAcknowledged: protectedIdentityRecoveryAcknowledged)
        }
    }

    /// Copy only these public values from the ORIGINAL native account result.
    /// The source of this callback must be reviewed with the host integration;
    /// a provider read alone is not evidence of native authentication.
    public struct NativeObservation: Sendable {
        public let accountID: String
        public let actualNetworkID: String
        public let recoveryReceipt: AnyManagedIdentityReceipt

        public init(accountID: String, actualNetworkID: String,
                    recoveryReceipt: AnyManagedIdentityReceipt) {
            self.accountID = accountID; self.actualNetworkID = actualNetworkID
            self.recoveryReceipt = recoveryReceipt
        }
    }

    public typealias EnrollOriginalOwner = @Sendable (
        AnyManagedIdentityScope, AnyManagedIdentityConsent, AnyManagedKeychainIdentityRecovery
    ) async throws -> NativeObservation

    public typealias RestoreOriginalOwner = @Sendable (
        AnyManagedIdentityBinding, AnyManagedIdentityConsent, AnyManagedKeychainIdentityRecovery
    ) async throws -> NativeObservation

    public enum Outcome: String, Encodable, Sendable {
        case originalOwnerEnrolledAndProviderReadBack
        case originalOwnerRestoredAndProviderReadBack
        case localProviderTombstoneWritten
        case localProviderTombstoneObserved
        case excludedProviderReadRefused
    }

    /// Public evidence only. It never encodes signing material, a mnemonic,
    /// bearer token, Keychain value bytes, or an active session.
    public struct Receipt: Encodable, Sendable {
        public let schema: String
        public let runID: UUID
        public let role: Role
        public let bundleID: String
        public let executableSHA256: String
        public let signedPreflightSHA256: String
        public let accessGroup: String
        public let binding: AnyManagedIdentityBinding
        public let outcome: Outcome
        public let originalOwnerReportedAccountID: String?
        public let providerReadRefusal: String?
        public let recordedAtUTC: String
        public let provesCrossDeviceReplication: Bool
        public let provesNativeSpaceACLRevocation: Bool
    }

    /// One sequential synthetic enrollment, deliberately restricted to the
    /// Pinkha leader. Notebook and Otzaria restore the SAME returned binding.
    /// An ambiguous failure must be resumed through the owner's pending account;
    /// this helper never generates a replacement identity or deletes state.
    public static func enroll(_ configuration: Configuration,
                              consent: AnyManagedIdentityConsent,
                              using originalOwner: EnrollOriginalOwner) async throws -> Receipt {
        try validateHost(configuration)
        guard configuration.role == .pinkha else { throw ProbeError.wrongHost }
        try consent.validate(scope: configuration.scope, providerID: configuration.recovery.identifier)
        guard try await configuration.recovery.availableAccounts(scope: configuration.scope).isEmpty else {
            throw ProbeError.alreadyEnrolled
        }
        let observation = try await originalOwner(configuration.scope, consent, configuration.recovery)
        try validate(observation, configuration: configuration)
        let binding = observation.recoveryReceipt.binding
        let readback = try await AnyManagedIdentityRecovery.restore(scope: configuration.scope,
            accountID: binding.accountID, consent: consent, provider: configuration.recovery)
        guard readback.receipt == observation.recoveryReceipt else {
            throw ProbeError.wrongNativeObservation
        }
        try Task.checkCancellation()
        return try receipt(configuration, binding: binding,
            outcome: .originalOwnerEnrolledAndProviderReadBack, accountID: observation.accountID)
    }

    /// Run inside a newly launched consumer app with its own original owner and
    /// device-only cache. The callback uses restoreManagedAccount, never an
    /// already-open cached account or a second engine.
    public static func restore(_ configuration: Configuration,
                               binding: AnyManagedIdentityBinding,
                               consent: AnyManagedIdentityConsent,
                               using originalOwner: RestoreOriginalOwner) async throws -> Receipt {
        try validateHost(configuration)
        guard configuration.role != .excludedReader else { throw ProbeError.wrongHost }
        try validate(binding, configuration: configuration)
        try consent.validate(scope: configuration.scope, providerID: configuration.recovery.identifier)
        let observation = try await originalOwner(binding, consent, configuration.recovery)
        try validate(observation, configuration: configuration)
        guard observation.recoveryReceipt.binding == binding else {
            throw ProbeError.wrongNativeObservation
        }
        let readback = try await AnyManagedIdentityRecovery.restore(scope: configuration.scope,
            accountID: binding.accountID, consent: consent, provider: configuration.recovery)
        guard readback.receipt == observation.recoveryReceipt else {
            throw ProbeError.wrongNativeObservation
        }
        try Task.checkCancellation()
        return try receipt(configuration, binding: binding,
            outcome: .originalOwnerRestoredAndProviderReadBack, accountID: observation.accountID)
    }

    /// Only the exact UUID-scoped synthetic record is retired. The tombstone is
    /// retained. Active native sessions and Space ACLs are a separate authority.
    public static func revokeRecovery(_ configuration: Configuration,
                                      binding: AnyManagedIdentityBinding,
                                      consent: AnyManagedIdentityConsent) async throws -> Receipt {
        try validateHost(configuration)
        guard configuration.role == .pinkha else { throw ProbeError.wrongHost }
        try validate(binding, configuration: configuration)
        try consent.validate(scope: configuration.scope, providerID: configuration.recovery.identifier)
        try await configuration.recovery.revoke(binding)
        try await requireRevoked(configuration, binding: binding)
        return try receipt(configuration, binding: binding, outcome: .localProviderTombstoneWritten)
    }

    /// Missing, locked or unavailable Keychain is NOT a successful revocation.
    /// Every participating host must observe the exact provider tombstone.
    public static func observeRevoked(_ configuration: Configuration,
                                      binding: AnyManagedIdentityBinding,
                                      consent: AnyManagedIdentityConsent) async throws -> Receipt {
        try validateHost(configuration)
        guard configuration.role != .excludedReader else { throw ProbeError.wrongHost }
        try validate(binding, configuration: configuration)
        try consent.validate(scope: configuration.scope, providerID: configuration.recovery.identifier)
        try await requireRevoked(configuration, binding: binding)
        return try receipt(configuration, binding: binding, outcome: .localProviderTombstoneObserved)
    }

    /// Optional fourth signed bundle, independently proven to lack the group.
    /// A refusal is useful only alongside a fresh positive read of this same
    /// record in an entitled host. It is not itself an ACL/availability diagnosis.
    public static func observeExcludedReader(_ configuration: Configuration,
                                             binding: AnyManagedIdentityBinding,
                                             consent: AnyManagedIdentityConsent) async throws -> Receipt {
        try validateHost(configuration)
        guard configuration.role == .excludedReader else { throw ProbeError.wrongHost }
        try validate(binding, configuration: configuration)
        try consent.validate(scope: configuration.scope, providerID: configuration.recovery.identifier)
        let refusal: String
        do {
            _ = try await configuration.recovery.recover(
                scope: configuration.scope, accountID: binding.accountID)
            throw ProbeError.unexpectedRead
        } catch AnyManagedIdentityError.missingRecord {
            refusal = "errSecItemNotFound"
        } catch AnyManagedIdentityError.unavailable(let status) where status == errSecMissingEntitlement {
            refusal = "errSecMissingEntitlement"
        }
        return try receipt(configuration, binding: binding, outcome: .excludedProviderReadRefused,
            refusal: refusal)
    }

    private static func requireRevoked(_ configuration: Configuration,
                                       binding: AnyManagedIdentityBinding) async throws {
        do {
            _ = try await configuration.recovery.recover(
                scope: configuration.scope, accountID: binding.accountID)
        } catch AnyManagedIdentityError.revoked {
            try Task.checkCancellation()
            return
        }
        throw ProbeError.expectedRevocation
    }

    private static func validate(_ binding: AnyManagedIdentityBinding,
                                 configuration: Configuration) throws {
        try binding.validate()
        guard binding.providerID == configuration.recovery.identifier,
              binding.scope == configuration.scope, binding.derivationIndex == 1 else {
            throw ProbeError.wrongNativeObservation
        }
    }

    private static func validate(_ observation: NativeObservation,
                                 configuration: Configuration) throws {
        try validate(observation.recoveryReceipt.binding, configuration: configuration)
        guard observation.accountID == observation.recoveryReceipt.binding.accountID,
              observation.actualNetworkID == configuration.scope.networkID,
              observation.recoveryReceipt.verification == .protectedProviderReadback,
              !observation.recoveryReceipt.provesCrossDeviceReplication else {
            throw ProbeError.wrongNativeObservation
        }
    }

    private static func validateHost(_ configuration: Configuration) throws {
        #if targetEnvironment(simulator)
        throw ProbeError.unsupportedPlatform
        #else
        guard Bundle.main.bundleIdentifier == configuration.expectedBundleID,
              let executable = Bundle.main.executableURL, executable.isFileURL else {
            throw ProbeError.wrongHost
        }
        let file = try FileHandle(forReadingFrom: executable)
        defer { try? file.close() }
        var digest = SHA256()
        while let bytes = try file.read(upToCount: 1_048_576), !bytes.isEmpty {
            digest.update(data: bytes)
        }
        let actual = digest.finalize().map { String(format: "%02x", $0) }.joined()
        guard actual == configuration.expectedExecutableSHA256 else {
            throw ProbeError.wrongExecutable
        }
        #endif
    }

    private static func receipt(_ configuration: Configuration,
                                binding: AnyManagedIdentityBinding,
                                outcome: Outcome, accountID: String? = nil,
                                refusal: String? = nil) throws -> Receipt {
        try validateHost(configuration)
        guard let group = configuration.recovery.accessGroup else {
            throw ProbeError.invalidConfiguration
        }
        return Receipt(schema: "pinkha-managed-identity-three-host-observation/1",
            runID: configuration.runID, role: configuration.role,
            bundleID: configuration.expectedBundleID,
            executableSHA256: configuration.expectedExecutableSHA256,
            signedPreflightSHA256: configuration.signedPreflightSHA256,
            accessGroup: group, binding: binding, outcome: outcome,
            originalOwnerReportedAccountID: accountID, providerReadRefusal: refusal,
            recordedAtUTC: ISO8601DateFormatter().string(from: Date()),
            provesCrossDeviceReplication: false, provesNativeSpaceACLRevocation: false)
    }

    private static func isSHA256(_ value: String) -> Bool {
        value.utf8.count == 64 && value.utf8.allSatisfy {
            (48...57).contains($0) || (97...102).contains($0)
        }
    }
}
