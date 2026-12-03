import Foundation
import ProtobufMessages

/// Executes the original generated AppGetVersion RPC through Invocation and
/// the installed native Heart library. It does not open an account or store.
@main
enum PinkhaNative49dGeneratedInvocationProbe {
    static func main() async throws {
        let response = try await ClientCommands.appGetVersion().invoke()
        let anyVersion = PinkhaAnyEmbeddedBridge.version()
        let heartMatches = response.version == PinkhaUnifiedRuntimeProfile.heartVersion
        let anyMatches = anyVersion == PinkhaUnifiedRuntimeProfile.anyRuntimeVersion
        let record: [String: Any] = [
            "case": "originalGeneratedAppGetVersionAndUnifiedIdentity",
            "status": heartMatches && anyMatches ? "PASS" : "FAIL",
            "heartVersion": response.version,
            "expectedHeartVersion": PinkhaUnifiedRuntimeProfile.heartVersion,
            "anyVersion": anyVersion,
            "expectedAnyVersion": PinkhaUnifiedRuntimeProfile.anyRuntimeVersion,
            "nativeSourceManifestSHA256": PinkhaUnifiedRuntimeProfile.sourceManifestSHA256
        ]
        let encoded = try JSONSerialization.data(withJSONObject: record, options: [.sortedKeys])
        print(String(decoding: encoded, as: UTF8.self))
        guard heartMatches && anyMatches else { throw NativeVersionMismatch() }
    }

    private struct NativeVersionMismatch: Error {}
}
