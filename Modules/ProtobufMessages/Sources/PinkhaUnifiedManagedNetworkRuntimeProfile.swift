#if PINKHA_MANAGED_NETWORK_RUNTIME
/// Exact source candidate for the additive managed network start ABI.
/// This identity does not claim Apple or live-network runtime acceptance.
public enum PinkhaUnifiedManagedNetworkRuntimeProfile {
    public static let sourceManifestSHA256 = "919a2f7985889ec9262f74e00d960da7c01bcc248f6effcba24a11c1816f6143"
    public static let heartVersion = "pinkha-unified-managed-network-v1-" + sourceManifestSHA256
    public static let anyVersion = "v0.5.0-pinkha.unified.managed.network.1-" + sourceManifestSHA256
    public static let anyCommit = "2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb"
    public static let anyBuildDate = "2026-12-02"
    public static let anyRuntimeVersion = "any " + anyVersion
        + " (commit " + anyCommit + ", built " + anyBuildDate + ")"
    public static let managedReadPolicy = "pinkha-managed-read-acl-v1"
    public static let nativeEntryPoint = "MobileStartBoundWithManagedReadPolicy"
}
#endif
