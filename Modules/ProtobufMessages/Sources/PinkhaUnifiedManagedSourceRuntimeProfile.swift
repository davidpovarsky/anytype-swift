#if PINKHA_MANAGED_SOURCE_RUNTIME
/// Explicit source-v1 successor. This profile cannot select the retained d527
/// artifact: its complete source manifest and runtime version differ.
public enum PinkhaUnifiedManagedSourceRuntimeProfile {
    public static let sourceManifestSHA256 = "bb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a"
    public static let heartVersion = "pinkha-unified-managed-source-v1-" + sourceManifestSHA256
    public static let anyVersion = "v0.5.0-pinkha.unified.managed.source.1-" + sourceManifestSHA256
    public static let anyCommit = "061dde6aa875bd275e1f45ce0763bee6de0d59b1"
    public static let anyBuildDate = "2026-12-01"
    public static let anyRuntimeVersion = "any " + anyVersion
        + " (commit " + anyCommit + ", built " + anyBuildDate + ")"
}
#endif
