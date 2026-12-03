import Foundation
import CryptoKit

public enum AnyManagedIdentityError: Error, Equatable, Sendable {
    case invalidScope, consentRequired, wrongProvider, wrongAccount, wrongNetwork
    case malformedRecord, missingRecord, revoked, conflictingRecord, verificationFailed
    case unavailable(Int32)
}

/// Routing metadata, never an authorization token. Actual account and Space
/// authorization remains in the original native runtime.
public struct AnyManagedIdentityScope: Codable, Equatable, Sendable {
    public let namespace: String
    public let networkID: String

    public init(namespace: String, networkID: String) throws {
        guard Self.valid(namespace, max: 180), Self.valid(networkID, max: 256) else {
            throw AnyManagedIdentityError.invalidScope
        }
        self.namespace = namespace; self.networkID = networkID
    }

    public func validate() throws {
        _ = try Self(namespace: namespace, networkID: networkID)
    }

    static func valid(_ value: String, max: Int) -> Bool {
        !value.isEmpty && value.utf8.count <= max
            && value.utf8.allSatisfy { (48...57).contains($0) || (65...90).contains($0)
                || (97...122).contains($0) || [45, 46, 95].contains($0) }
    }
}

/// Created only after the host presents the managed-content and protected-key
/// recovery disclosures. This is explicit local consent, not an OAuth identity.
public struct AnyManagedIdentityConsent: Sendable {
    public static let disclosureVersion = 1
    public let scope: AnyManagedIdentityScope
    public let providerID: String
    public let id: UUID

    public init(scope: AnyManagedIdentityScope, providerID: String,
                serverReadableContentAcknowledged: Bool,
                protectedIdentityRecoveryAcknowledged: Bool) throws {
        try scope.validate()
        guard serverReadableContentAcknowledged, protectedIdentityRecoveryAcknowledged else {
            throw AnyManagedIdentityError.consentRequired
        }
        guard !providerID.isEmpty, providerID.utf8.count <= 512 else {
            throw AnyManagedIdentityError.wrongProvider
        }
        self.scope = scope; self.providerID = providerID; self.id = UUID()
    }

    public func validate(scope: AnyManagedIdentityScope, providerID: String) throws {
        try scope.validate()
        guard self.scope == scope else { throw AnyManagedIdentityError.invalidScope }
        guard Data(self.providerID.utf8) == Data(providerID.utf8) else {
            throw AnyManagedIdentityError.wrongProvider
        }
    }
}

/// Immutable and deterministic for one provider/scope/native account. The hash
/// identifies a record; it is not a secret and grants no authority.
public struct AnyManagedIdentityBinding: Codable, Equatable, Sendable {
    public let schemaVersion: Int
    public let providerID: String
    public let scope: AnyManagedIdentityScope
    public let accountID: String
    public let derivationIndex: UInt32
    public let recordID: String

    public init(providerID: String, scope: AnyManagedIdentityScope,
                accountID: String, derivationIndex: UInt32) throws {
        try scope.validate()
        guard accountID.hasPrefix("A"), AnyManagedIdentityScope.valid(accountID, max: 128) else {
            throw AnyManagedIdentityError.wrongAccount
        }
        guard !providerID.isEmpty, providerID.utf8.count <= 512,
              providerID.utf8.allSatisfy({ $0 >= 33 && $0 <= 126 }) else {
            throw AnyManagedIdentityError.wrongProvider
        }
        self.schemaVersion = 1; self.providerID = providerID; self.scope = scope
        self.accountID = accountID; self.derivationIndex = derivationIndex
        let bytes = try JSONEncoder().encode([providerID, scope.namespace, scope.networkID,
                                              accountID, String(derivationIndex)])
        self.recordID = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
    }

    public func validate() throws {
        let expected = try Self(providerID: providerID, scope: scope,
            accountID: accountID, derivationIndex: derivationIndex)
        guard schemaVersion == 1, recordID == expected.recordID else {
            throw AnyManagedIdentityError.malformedRecord
        }
    }
}

/// Sensitive signing material. Never log, display, attach to a receipt, or
/// persist these bytes outside a protected provider and the existing vault.
public struct AnyManagedIdentityCredential: Codable, Sendable,
        CustomStringConvertible, CustomDebugStringConvertible {
    public let binding: AnyManagedIdentityBinding
    public let recoveryMaterial: String
    public var description: String { "AnyManagedIdentityCredential(redacted)" }
    public var debugDescription: String { description }

    public init(binding: AnyManagedIdentityBinding, recoveryMaterial: String) throws {
        self.binding = binding; self.recoveryMaterial = recoveryMaterial
        try validate()
    }

    public func validate() throws {
        try binding.validate()
        guard !recoveryMaterial.isEmpty, recoveryMaterial.utf8.count <= 4096,
              !recoveryMaterial.utf8.contains(0) else {
            throw AnyManagedIdentityError.malformedRecord
        }
    }

    public func protectedStorageBytes() throws -> Data {
        try validate()
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let bytes = try encoder.encode(self)
        guard bytes.count <= 12_288 else { throw AnyManagedIdentityError.malformedRecord }
        return bytes
    }

    public func isByteIdentical(to other: Self) throws -> Bool {
        try protectedStorageBytes() == other.protectedStorageBytes()
    }
}

/// Receipt is a fresh protected-provider readback. It deliberately makes no
/// claim that iCloud has copied the item to another device.
public struct AnyManagedIdentityReceipt: Sendable, Equatable {
    public enum Verification: String, Codable, Sendable { case protectedProviderReadback }
    public let binding: AnyManagedIdentityBinding
    public let verification: Verification
    public var provesCrossDeviceReplication: Bool { false }
}

public struct AnyManagedIdentityRestoration: Sendable {
    public let credential: AnyManagedIdentityCredential
    public let receipt: AnyManagedIdentityReceipt
}

public protocol AnyManagedIdentityRecoveryProvider: Sendable {
    var identifier: String { get }
    func persistIfAbsent(_ credential: AnyManagedIdentityCredential) async throws
    func recover(scope: AnyManagedIdentityScope, accountID: String) async throws -> AnyManagedIdentityCredential
    func availableAccounts(scope: AnyManagedIdentityScope) async throws -> [AnyManagedIdentityBinding]
    /// Revokes this recovery record only, not native account/Space membership.
    /// Providers must retain a tombstone so a stale enrollment cannot recreate it.
    func revoke(_ binding: AnyManagedIdentityBinding) async throws
}

public enum AnyManagedIdentityRecovery {
    public static func restore(scope: AnyManagedIdentityScope, accountID: String,
                               consent: AnyManagedIdentityConsent,
                               provider: any AnyManagedIdentityRecoveryProvider) async throws -> AnyManagedIdentityRestoration {
        let credential = try await recover(scope: scope, accountID: accountID, consent: consent, provider: provider)
        return .init(credential: credential,
            receipt: .init(binding: credential.binding, verification: .protectedProviderReadback))
    }

    public static func enroll(_ credential: AnyManagedIdentityCredential,
                              consent: AnyManagedIdentityConsent,
                              provider: any AnyManagedIdentityRecoveryProvider) async throws -> AnyManagedIdentityReceipt {
        _ = try credential.protectedStorageBytes()
        try consent.validate(scope: credential.binding.scope, providerID: provider.identifier)
        guard credential.binding.providerID == provider.identifier else {
            throw AnyManagedIdentityError.wrongProvider
        }
        try Task.checkCancellation()
        try await provider.persistIfAbsent(credential)
        try Task.checkCancellation()
        let recovered = try await recover(scope: credential.binding.scope,
            accountID: credential.binding.accountID, consent: consent, provider: provider)
        guard try recovered.isByteIdentical(to: credential) else {
            throw AnyManagedIdentityError.verificationFailed
        }
        try Task.checkCancellation()
        return .init(binding: credential.binding, verification: .protectedProviderReadback)
    }

    public static func recover(scope: AnyManagedIdentityScope, accountID: String,
                               consent: AnyManagedIdentityConsent,
                               provider: any AnyManagedIdentityRecoveryProvider) async throws -> AnyManagedIdentityCredential {
        try consent.validate(scope: scope, providerID: provider.identifier)
        try Task.checkCancellation()
        let credential = try await provider.recover(scope: scope, accountID: accountID)
        _ = try credential.protectedStorageBytes()
        guard credential.binding.providerID == provider.identifier else {
            throw AnyManagedIdentityError.wrongProvider
        }
        guard credential.binding.scope == scope else { throw AnyManagedIdentityError.invalidScope }
        guard Data(credential.binding.accountID.utf8) == Data(accountID.utf8) else {
            throw AnyManagedIdentityError.wrongAccount
        }
        try Task.checkCancellation()
        return credential
    }
}
