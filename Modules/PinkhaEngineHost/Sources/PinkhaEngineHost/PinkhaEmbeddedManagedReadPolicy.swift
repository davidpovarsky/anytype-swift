#if PINKHA_DUAL_ENGINE_RUNTIME
/// An explicit presentation configuration, never a peer capability, ACL proof,
/// content consent or replication acknowledgement. The original Native owner
/// validates the linked artifact and retains this selection for its runtime.
public enum PinkhaEmbeddedManagedReadPolicy: String, Sendable, Codable, CaseIterable {
    case disabled = ""
    case accountACLv1 = "pinkha-managed-read-acl-v1"
}
#endif
