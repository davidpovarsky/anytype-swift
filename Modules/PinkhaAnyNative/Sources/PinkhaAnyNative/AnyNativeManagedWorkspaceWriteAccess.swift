extension AnyNativeManagedWorkspace {
    public func hasCurrentWriteAccess() async throws -> Bool {
        try await perform { try await $0.hasCurrentWriteAccess() }
    }
}
