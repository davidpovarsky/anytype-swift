import Foundation
import Lib

// Link the original producer's generated entry together with the production
// bridge. The entry is retained behind a runtime argument so Release cannot
// erase its native symbol references. Acceptance never passes that argument:
// its empty-input calls are a link witness, not a runtime fixture.
@main
enum PinkhaNative49dLinkProbe {
    static func main() throws {
        if CommandLine.arguments.contains("--execute-original-entry") {
            // These two original entry references are otherwise unused values;
            // preserve their imported function values through an opaque print.
            print(Lib.ServicePinkhaTorahAuthorizedOperationRead as Any,
                  Lib.ServicePinkhaSemanticAnchorCapture as Any)
            try checkGeneratedEntries()
            return
        }
        let version = PinkhaAnyEmbeddedBridge.version()
        guard version == PinkhaUnifiedRuntimeProfile.anyRuntimeVersion else {
            throw NativeVersionMismatch()
        }
        print("PASS_NATIVE49D_EXACT_RUNTIME_VERSION")
    }

    private struct NativeVersionMismatch: Error {}
}
