import HanlinHostContracts
import TorahInspectorCore

/// A composition of the actual shared registry and original Inspector lifetime.
/// This is not permission: the router still checks the native read consent,
/// session, selection/revision, cancellation and deadline on every invocation.
public struct PinkhaHanlinTorahInstallation: Sendable {
    let registry: TorahInspectorCore.TorahProviderRegistry
    let providerIDs: Set<String>
    let allowNetwork: Bool
    let validateSource: @MainActor @Sendable () throws -> Void

    public init(registry: TorahInspectorCore.TorahProviderRegistry,
                providerIDs: Set<String>, allowNetwork: Bool = false,
                validateSource: @escaping @MainActor @Sendable () throws -> Void) throws {
        guard !providerIDs.isEmpty, providerIDs.count <= 16,
              providerIDs.allSatisfy({ id in
                  !id.isEmpty && id.utf8.count <= 80 && id.unicodeScalars.allSatisfy {
                      (48...57).contains($0.value) || (65...90).contains($0.value)
                          || (97...122).contains($0.value) || [45, 46, 95].contains($0.value)
                  }
              }) else { throw HanlinHostError.invalidArguments }
        self.registry = registry
        self.providerIDs = providerIDs
        self.allowNetwork = allowNetwork
        self.validateSource = validateSource
    }
}
