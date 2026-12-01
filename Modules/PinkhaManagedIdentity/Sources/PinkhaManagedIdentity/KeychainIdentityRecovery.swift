import Foundation
import Security

/// Opt-in Apple-managed identity recovery. Its service is independent from the
/// native device-only credential cache. Shared hosts must supply the SAME real
/// keychain access-group entitlement; no filesystem or unprotected fallback.
public struct AnyManagedKeychainIdentityRecovery: AnyManagedIdentityRecoveryProvider {
    public let service: String
    public let accessGroup: String?
    public var identifier: String { "apple.icloud-keychain.v1/" + service + "/" + (accessGroup ?? "private") }

    public init(service: String, accessGroup: String? = nil) throws {
        guard AnyManagedIdentityScope.valid(service, max: 180),
              accessGroup.map({ AnyManagedIdentityScope.valid($0, max: 180) }) ?? true else {
            throw AnyManagedIdentityError.invalidScope
        }
        self.service = service; self.accessGroup = accessGroup
    }

    public func persistIfAbsent(_ credential: AnyManagedIdentityCredential) async throws {
        try require(credential.binding); try credential.validate()
        try Task.checkCancellation()
        let record = Record(binding: credential.binding, state: .active, credential: credential)
        let bytes = try record.bytes()
        var item = query(scope: credential.binding.scope, accountID: credential.binding.accountID)
        item[kSecValueData] = bytes
        item[kSecAttrAccessible] = kSecAttrAccessibleAfterFirstUnlock
        let status = SecItemAdd(item as CFDictionary, nil)
        guard status == errSecSuccess || status == errSecDuplicateItem else {
            throw AnyManagedIdentityError.unavailable(status)
        }
        // Never overwrite an existing item: idempotency requires exact bytes.
        let existing = try read(scope: credential.binding.scope, accountID: credential.binding.accountID)
        guard existing.state == .active else { throw AnyManagedIdentityError.revoked }
        guard try existing.bytes() == bytes else { throw AnyManagedIdentityError.conflictingRecord }
    }

    public func recover(scope: AnyManagedIdentityScope, accountID: String) async throws -> AnyManagedIdentityCredential {
        try Task.checkCancellation()
        let record = try read(scope: scope, accountID: accountID)
        guard record.state == .active else { throw AnyManagedIdentityError.revoked }
        guard let credential = record.credential else { throw AnyManagedIdentityError.malformedRecord }
        return credential
    }

    public func availableAccounts(scope: AnyManagedIdentityScope) async throws -> [AnyManagedIdentityBinding] {
        try scope.validate(); try Task.checkCancellation()
        var item = base; item[kSecReturnData] = true; item[kSecMatchLimit] = kSecMatchLimitAll
        var result: CFTypeRef?
        let status = SecItemCopyMatching(item as CFDictionary, &result)
        if status == errSecItemNotFound { return [] }
        guard status == errSecSuccess else { throw AnyManagedIdentityError.unavailable(status) }
        guard let values = result as? [Data], values.count <= 128 else {
            throw AnyManagedIdentityError.malformedRecord
        }
        let records = try values.map { try Record.decode($0) }
        for record in records { try require(record.binding) }
        return records.filter { $0.state == .active && $0.binding.scope == scope }
            .map(\.binding).sorted { $0.accountID < $1.accountID }
    }

    public func revoke(_ binding: AnyManagedIdentityBinding) async throws {
        try require(binding); try Task.checkCancellation()
        let old = try read(scope: binding.scope, accountID: binding.accountID)
        guard old.binding == binding else { throw AnyManagedIdentityError.conflictingRecord }
        if old.state == .revoked { return }
        let tombstone = Record(binding: binding, state: .revoked, credential: nil)
        let updates: [CFString: Any] = [kSecValueData: try tombstone.bytes()]
        let status = SecItemUpdate(query(scope: binding.scope, accountID: binding.accountID) as CFDictionary,
                                   updates as CFDictionary)
        guard status == errSecSuccess else { throw AnyManagedIdentityError.unavailable(status) }
        let verified = try read(scope: binding.scope, accountID: binding.accountID)
        guard verified.binding == binding, verified.state == .revoked, verified.credential == nil else {
            throw AnyManagedIdentityError.verificationFailed
        }
    }

    private func require(_ binding: AnyManagedIdentityBinding) throws {
        try binding.validate()
        guard binding.providerID == identifier else { throw AnyManagedIdentityError.wrongProvider }
    }

    private func read(scope: AnyManagedIdentityScope, accountID: String) throws -> Record {
        try scope.validate()
        guard accountID.hasPrefix("A"), AnyManagedIdentityScope.valid(accountID, max: 128) else {
            throw AnyManagedIdentityError.wrongAccount
        }
        var item = query(scope: scope, accountID: accountID)
        item[kSecReturnData] = true; item[kSecMatchLimit] = kSecMatchLimitOne
        var result: CFTypeRef?
        let status = SecItemCopyMatching(item as CFDictionary, &result)
        if status == errSecItemNotFound { throw AnyManagedIdentityError.missingRecord }
        guard status == errSecSuccess else { throw AnyManagedIdentityError.unavailable(status) }
        guard let data = result as? Data else { throw AnyManagedIdentityError.malformedRecord }
        let record = try Record.decode(data)
        try require(record.binding)
        guard record.binding.scope == scope, record.binding.accountID == accountID else {
            throw AnyManagedIdentityError.wrongAccount
        }
        return record
    }

    private func query(scope: AnyManagedIdentityScope, accountID: String) -> [CFString: Any] {
        var query = base
        query[kSecAttrAccount] = scope.namespace + ":" + scope.networkID + ":" + accountID
        return query
    }

    private var base: [CFString: Any] {
        var query: [CFString: Any] = [kSecClass: kSecClassGenericPassword,
            kSecAttrService: service, kSecAttrSynchronizable: true]
        if let accessGroup { query[kSecAttrAccessGroup] = accessGroup }
        #if os(macOS)
        query[kSecUseDataProtectionKeychain] = true
        #endif
        return query
    }

    private struct Record: Codable {
        enum State: String, Codable { case active, revoked }
        let schemaVersion: Int
        let binding: AnyManagedIdentityBinding
        let state: State
        let credential: AnyManagedIdentityCredential?

        init(binding: AnyManagedIdentityBinding, state: State,
             credential: AnyManagedIdentityCredential?) {
            schemaVersion = 1; self.binding = binding; self.state = state; self.credential = credential
        }

        func validate() throws {
            try binding.validate()
            guard schemaVersion == 1 else { throw AnyManagedIdentityError.malformedRecord }
            switch state {
            case .active:
                guard let credential, credential.binding == binding else {
                    throw AnyManagedIdentityError.malformedRecord
                }
                _ = try credential.protectedStorageBytes()
            case .revoked:
                guard credential == nil else { throw AnyManagedIdentityError.malformedRecord }
            }
        }

        func bytes() throws -> Data {
            try validate()
            let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
            let bytes = try encoder.encode(self)
            guard bytes.count <= 16_384 else { throw AnyManagedIdentityError.malformedRecord }
            return bytes
        }

        static func decode(_ bytes: Data) throws -> Self {
            guard bytes.count <= 16_384 else { throw AnyManagedIdentityError.malformedRecord }
            do {
                let record = try JSONDecoder().decode(Self.self, from: bytes)
                try record.validate()
                return record
            } catch { throw AnyManagedIdentityError.malformedRecord }
        }
    }
}
