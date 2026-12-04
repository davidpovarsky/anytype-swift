#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import Lib

/// One source-qualified library owns both engines and the shared Go runtime.
/// Native account/Space authorization remains in each engine's existing API.
#if PINKHA_MANAGED_COMPLETE_RICH_RUNTIME
public typealias PinkhaUnifiedRuntimeProfile = PinkhaUnifiedManagedCompleteRichRuntimeProfile
#elseif PINKHA_MANAGED_COMPLETE_RUNTIME
public typealias PinkhaUnifiedRuntimeProfile = PinkhaUnifiedManagedCompleteRuntimeProfile
#elseif PINKHA_MANAGED_NETWORK_RUNTIME
public typealias PinkhaUnifiedRuntimeProfile = PinkhaUnifiedManagedNetworkRuntimeProfile
#elseif PINKHA_MANAGED_STRUCTURAL_RUNTIME
public typealias PinkhaUnifiedRuntimeProfile = PinkhaUnifiedManagedStructuralRuntimeProfile
#elseif PINKHA_MANAGED_SOURCE_RUNTIME
public typealias PinkhaUnifiedRuntimeProfile = PinkhaUnifiedManagedSourceRuntimeProfile
#elseif PINKHA_MANAGED_UNIFIED_RUNTIME
public typealias PinkhaUnifiedRuntimeProfile = PinkhaUnifiedManagedRuntimeProfile
#else
public enum PinkhaUnifiedRuntimeProfile {
    public static let sourceManifestSHA256 = "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"
    public static let heartVersion = "pinkha-dual-runtime-v1-" + sourceManifestSHA256
    public static let anyVersion = "v0.5.0-pinkha.dual.1-" + sourceManifestSHA256
    public static let anyCommit = "8fbd1e819fb132ac0e0a848d2ddf5c5714189b81"
    public static let anyBuildDate = "2026-11-28"
    public static let anyRuntimeVersion = "any " + anyVersion
        + " (commit " + anyCommit + ", built " + anyBuildDate + ")"
}

#endif

public enum PinkhaAnyEmbeddedBridge {
    public struct StartResult: Sendable {
        public let code: Int32
        public let address: String
        public let message: String
    }

    public static func version() -> String { Lib.MobileVersion() }

    public static func start(dataDirectory: String, listenAddress: String, nodeConfiguration: String,
                             pushPeerID: String, pushAddresses: String, mode: String,
                             controlToken: String) -> StartResult? {
        guard let result = Lib.MobileStartWithResult(dataDirectory, listenAddress, nodeConfiguration,
            pushPeerID, pushAddresses, mode, controlToken) else { return nil }
        return StartResult(code: result.code, address: result.address, message: result.message)
    }

    /// Requires the matching native framework with MobileStartBoundWithResult.
    /// The original StartResult and start entry point remain ABI-compatible.
    public struct BoundStartResult: Sendable {
        public let code: Int32
        public let address: String
        public let message: String
        public let networkID: String
    }

    public static func startBound(dataDirectory: String, listenAddress: String, nodeConfiguration: String,
                                  pushPeerID: String, pushAddresses: String, mode: String,
                                  controlToken: String) -> BoundStartResult? {
        guard let result = Lib.MobileStartBoundWithResult(dataDirectory, listenAddress, nodeConfiguration,
            pushPeerID, pushAddresses, mode, controlToken) else { return nil }
        return BoundStartResult(code: result.code, address: result.address,
            message: result.message, networkID: result.networkID)
    }

    #if PINKHA_MANAGED_NETWORK_RUNTIME
    /// Compiled only with the new generated eight-input native symbol. A wrong
    /// framework is a link/typecheck failure, never a policy-downgrading fallback.
    public static func startBoundWithManagedReadPolicy(
        dataDirectory: String, listenAddress: String, nodeConfiguration: String,
        pushPeerID: String, pushAddresses: String, mode: String, controlToken: String,
        managedReadPolicy: String
    ) -> BoundStartResult? {
        guard let result = Lib.MobileStartBoundWithManagedReadPolicy(dataDirectory, listenAddress,
            nodeConfiguration, pushPeerID, pushAddresses, mode, controlToken, managedReadPolicy) else { return nil }
        return BoundStartResult(code: result.code, address: result.address,
            message: result.message, networkID: result.networkID)
    }
    #endif

    #if PINKHA_MANAGED_STRUCTURAL_WRITER_START_ABI
    /// Dormant until a separately qualified generated nine-input framework and
    /// complete source/profile tuple define this ABI condition. Today's rich
    /// selector does not define it. There is no seven/eight-input fallback.
    public static func startBoundWithManagedPolicies(
        dataDirectory: String, listenAddress: String, nodeConfiguration: String,
        pushPeerID: String, pushAddresses: String, mode: String, controlToken: String,
        managedReadPolicy: String, managedStructuralWriterPolicy: String
    ) -> BoundStartResult? {
        guard let result = Lib.MobileStartBoundWithManagedPolicies(dataDirectory, listenAddress,
            nodeConfiguration, pushPeerID, pushAddresses, mode, controlToken,
            managedReadPolicy, managedStructuralWriterPolicy) else { return nil }
        return BoundStartResult(code: result.code, address: result.address,
            message: result.message, networkID: result.networkID)
    }
    #endif

    /// The original mobile bridge calls embedded.Stop(true), waits for the drain,
    /// and returns nil. This has the same contract as the prior void C shim.
    public static func stop() { _ = Lib.MobileStop(nil) }
    public static func stopNow() { Lib.MobileStopNow() }
}
#endif
