import Foundation
import XCTest
import PinkhaAnyRuntime

/// New source-only acceptance selections. These use the original process owner;
/// source/typechecking alone is not a native or live-network acceptance result.
@MainActor
final class AnyEmbeddedManagedReadPolicyTests: XCTestCase {
    func testUnsupportedManagedPolicyRefusesBeforeSharedLeaseOrNativeStart() async throws {
        let runtime = AnyEmbeddedRuntime.shared
        let initial = await runtime.currentSession()
        XCTAssertNil(initial)
        let root = FileManager.default.temporaryDirectory
            .appendingPathComponent("pro02-policy-preflight-" + UUID().uuidString, isDirectory: true)
        // The original shared-store path would attempt the real App Group
        // admission if leaseIfShared ran. No entitlement or directory is faked.
        let directory = root.appendingPathComponent("ManagedInteropScopes", isDirectory: true)
            .appendingPathComponent(UUID().uuidString.lowercased(), isDirectory: true)
        do {
            _ = try await runtime.start(dataDirectory: directory,
                network: .custom(nodeconfYAML: "networkId: pro02-policy-preflight\nnodes: []\n"),
                build: .upstreamV050, managedReadPolicy: .accountACLv1)
            XCTFail("An unsupported native ABI must refuse the explicit policy.")
        } catch let error as AnyEmbeddedRuntimeError {
            XCTAssertEqual(error, .unsupportedManagedReadPolicy)
        }
        let after = await runtime.currentSession()
        XCTAssertNil(after)
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.path))
    }

    #if PINKHA_MANAGED_NETWORK_RUNTIME
    func testExplicitManagedPolicyNativeStartRestartAndLegacyDefault() async throws {
        let runtime = AnyEmbeddedRuntime.shared
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("pro02-policy-native-" + UUID().uuidString, isDirectory: true)
        let network = AnyEmbeddedNetwork.custom(nodeconfYAML: "networkId: pro02-policy-native\nnodes: []\n")
        var completed = false
        defer {
            // Keep a failed synthetic native directory for diagnosis. No wallet,
            // user data, credentials or peer/network services are introduced.
            if completed { try? FileManager.default.removeItem(at: directory) }
        }
        do {
            let legacy = try await runtime.start(dataDirectory: directory, network: network, build: .linked)
            XCTAssertEqual(legacy.managedReadPolicy, .disabled)
            await runtime.stop(expectedGeneration: legacy.generation)

            let first = try await runtime.start(dataDirectory: directory, network: network,
                build: .linked, managedReadPolicy: .accountACLv1)
            XCTAssertEqual(first.managedReadPolicy, .accountACLv1)
            XCTAssertEqual(first.expectedNetworkID, "pro02-policy-native")
            XCTAssertNotEqual(first.generation, legacy.generation)
            // A stale owner from the default-off boot cannot retire this opt-in.
            await runtime.stop(expectedGeneration: legacy.generation)
            let active = await runtime.currentSession()
            XCTAssertEqual(active?.generation, first.generation)
            await runtime.stop(expectedGeneration: first.generation)

            let second = try await runtime.start(dataDirectory: directory, network: network,
                build: .linked, managedReadPolicy: .accountACLv1)
            XCTAssertNotEqual(second.generation, first.generation)
            XCTAssertEqual(second.managedReadPolicy, .accountACLv1)
            await runtime.stop(expectedGeneration: second.generation)
            completed = testRun?.totalFailureCount == 0
        } catch {
            await runtime.stop()
            throw error
        }
    }
    #endif
}
