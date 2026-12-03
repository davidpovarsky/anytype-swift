#if PINKHA_DUAL_ENGINE_RUNTIME
extension PinkhaEmbeddedManagedWorkspace {
    public func hasCurrentWriteAccess() async throws -> Bool { try await workspace.hasCurrentWriteAccess() }
}
#endif
