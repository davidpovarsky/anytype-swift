import Foundation
import PinkhaAnyRuntime

/// Both executable compositions use the same private storage and credential
/// namespace. Only DEBUG UI acceptance can opt into an explicitly owned UUID.
public struct AnyNativeLaunchConfiguration: Sendable {
    public let dataDirectory: URL
    public let credentialService: String
    public var usesSharedStore: Bool { credentialService.hasPrefix(AnyManagedInteropDirectory.credentialPrefix) }

    public static func network(for credentialService: String) -> AnyEmbeddedNetwork {
        #if DEBUG
        if credentialService.hasPrefix(AnyManagedInteropDirectory.credentialPrefix) {
            return .custom(nodeconfYAML: """
            networkId: N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD
            nodes:
              - peerId: FAKE_PEER_ID1
                addresses: [127.0.0.1:1]
                types: [tree]
              - peerId: FAKE_PEER_ID2
                addresses: [127.0.0.1:1]
                types: [file]
              - peerId: FAKE_PEER_ID3
                addresses: [127.0.0.1:1]
                types: [coordinator]
              - peerId: FAKE_PEER_ID4
                addresses: [127.0.0.1:1]
                types: [consensus]
            """)
        }
        #endif
        return .official
    }

    public static func current(arguments: [String] = ProcessInfo.processInfo.arguments) throws -> Self {
        #if DEBUG
        let shared = "--native-managed-shared-store"
        if arguments.contains(shared) {
            guard arguments.filter({ $0 == shared }).count == 1, arguments.contains("--native-ui-tests") else {
                throw AnyNativeApplicationError.invalidConfiguration
            }
        }
        if arguments.contains("--native-ui-tests") {
            guard arguments.filter({ $0 == "--native-ui-tests" }).count == 1,
                  arguments.filter({ $0 == "--native-ui-test-scope" }).count == 1,
                  let position = arguments.firstIndex(of: "--native-ui-test-scope"),
                  position + 1 < arguments.count,
                  let scope = UUID(uuidString: arguments[position + 1]) else {
                throw AnyNativeApplicationError.invalidConfiguration
            }
            if arguments.contains(shared) {
                return Self(dataDirectory: try AnyManagedInteropDirectory.directory(for: scope),
                    credentialService: AnyManagedInteropDirectory.credentialPrefix + scope.uuidString.lowercased())
            }
            return Self(
                dataDirectory: FileManager.default.temporaryDirectory
                    .appendingPathComponent("native-ui-" + scope.uuidString, isDirectory: true),
                credentialService: "io.pinkha.anynative.uitests." + scope.uuidString)
        }
        #else
        if arguments.contains("--native-managed-shared-store") { throw AnyNativeApplicationError.invalidConfiguration }
        #endif
        return Self(dataDirectory: try AnyNativeApplication.defaultDataDirectory(),
                    credentialService: "io.pinkha.anynative.accounts.v1")
    }
}
