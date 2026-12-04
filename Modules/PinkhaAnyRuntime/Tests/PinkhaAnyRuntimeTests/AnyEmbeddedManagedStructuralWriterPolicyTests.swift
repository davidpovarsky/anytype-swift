import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyRuntime

/// Changed startup-risk controls. No native fixture, profile, consent or
/// current generation is synthesized. The real linked profile remains nil.
@MainActor
final class AnyEmbeddedManagedStructuralWriterPolicyTests: XCTestCase {
    func testDisabledSelectionDoesNotRequireExperimentalProfile() throws {
        // Preserve the default path even for an existing build that has no
        // experimental ABI. This is preflight only, not a native start.
        XCTAssertNoThrow(try AnyEmbeddedRuntime.requireManagedStructuralWriterSelection(
            .disabled, build: .upstreamV050))
        XCTAssertThrowsError(try AnyEmbeddedRuntime.requireManagedStructuralWriterSelection(
            .experimentalV1, build: .linked)) { error in
            XCTAssertEqual(error as? AnyManagedStructuralWriterSelectionError, .unboundProfile)
        }
        XCTAssertNil(AnyManagedStructuralWriterPolicy(rawValue: "enabled"))
    }

    func testUnboundSelectedStartRefusesBeforeSharedLeaseOrNativeStart() async throws {
        let runtime = AnyEmbeddedRuntime.shared
        let initial = await runtime.currentSession()
        XCTAssertNil(initial)
        let root = FileManager.default.temporaryDirectory
            .appendingPathComponent("pro02-writer-preflight-" + UUID().uuidString, isDirectory: true)
        // This original shared-store shape would require its real App Group
        // admission if the directory lease were reached. No entitlement is faked.
        let directory = root.appendingPathComponent("ManagedInteropScopes", isDirectory: true)
            .appendingPathComponent(UUID().uuidString.lowercased(), isDirectory: true)
        do {
            _ = try await runtime.start(dataDirectory: directory,
                network: .custom(nodeconfYAML: "networkId: pro02-writer-preflight\nnodes: []\n"),
                build: .linked, managedReadPolicy: .disabled,
                managedStructuralWriterPolicy: .experimentalV1)
            XCTFail("The genuine nil profile must refuse before any native entry or lease.")
        } catch let error as AnyManagedStructuralWriterSelectionError {
            XCTAssertEqual(error, .unboundProfile)
        }
        let after = await runtime.currentSession()
        XCTAssertNil(after)
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.path))
    }
}
