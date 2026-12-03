/// An explicit native network policy for one embedded engine generation.
/// This selection does not grant account/Space access, approve a server, migrate
/// content, or prove that any peer has negotiated the policy. Native signed ACL,
/// authenticated encrypted transport and per-delivery guards remain required.
public enum AnyEmbeddedManagedReadPolicy: String, Sendable, Codable, CaseIterable {
    /// The original seven-input native start contract. Existing hosts stay off.
    case disabled = ""

    /// The original managed raw-read guard and authenticated protocol, version 1.
    /// Requires an explicitly linked native artifact with the managed network ABI.
    case accountACLv1 = "pinkha-managed-read-acl-v1"
}

extension AnyEmbeddedBuild {
    /// Compiled ABI support only; this is not a live network acceptance claim.
    public var supportsManagedReadPolicy: Bool {
        #if PINKHA_MANAGED_COMPLETE_RICH_RUNTIME
        self == .pinkhaUnifiedManagedCompleteRichV1 || self == .pinkhaUnifiedManagedCompleteV1 ||
            self == .pinkhaUnifiedManagedNetworkV1
        #elseif PINKHA_MANAGED_COMPLETE_RUNTIME
        self == .pinkhaUnifiedManagedCompleteV1 || self == .pinkhaUnifiedManagedNetworkV1
        #elseif PINKHA_MANAGED_NETWORK_RUNTIME
        self == .pinkhaUnifiedManagedNetworkV1
        #else
        false
        #endif
    }

    func requireManagedReadPolicy(_ policy: AnyEmbeddedManagedReadPolicy) throws {
        guard policy == .disabled || supportsManagedReadPolicy else {
            throw AnyEmbeddedRuntimeError.unsupportedManagedReadPolicy
        }
    }
}
