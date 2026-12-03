#if PINKHA_MANAGED_COMPLETE_RUNTIME
/// Exact source identity for the original combined Heart and ANY runtime.
/// This profile does not establish Apple, UI, or paired runtime acceptance.
public enum PinkhaUnifiedManagedCompleteRuntimeProfile {
    public static let sourceManifestSHA256 = "9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f"
    public static let heartVersion = "pinkha-unified-managed-complete-v1-" + sourceManifestSHA256
    public static let anyVersion = "v0.6.0-pinkha.unified.managed.complete.1-" + sourceManifestSHA256
    public static let anyCommit = "884f17a5450f3d2a384a9572fafb6a0f2a36ad61"
    public static let anyBuildDate = "2026-12-02"
    public static let anyRuntimeVersion = "any " + anyVersion
        + " (commit " + anyCommit + ", built " + anyBuildDate + ")"
    public static let managedReadPolicy = "pinkha-managed-read-acl-v1"
    public static let nativeEntryPoint = "MobileStartBoundWithManagedReadPolicy"
}
#endif
