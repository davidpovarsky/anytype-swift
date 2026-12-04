import Foundation
import XCTest
@_spi(ManagedStructuralWriterRuntime) import PinkhaAnyEngine

final class ManagedStructuralWriterSelectionTests: XCTestCase {
    func testUnboundProfileCannotProduceSelectedStartup() throws {
        XCTAssertEqual(AnyManagedStructuralWriterPolicy.disabled.rawValue, "")
        XCTAssertNil(AnyManagedStructuralWriterPolicy(rawValue: "pinkha-managed-experimental-structural-writer-v2"))
        XCTAssertThrowsError(try AnyManagedStructuralWriterPolicy.disabled.requireLinkedRuntimeVersion()) {
            XCTAssertEqual($0 as? AnyManagedStructuralWriterSelectionError, .disabledSelection)
        }
        XCTAssertThrowsError(try AnyManagedStructuralWriterPolicy.experimentalV1.requireLinkedRuntimeVersion()) {
            XCTAssertEqual($0 as? AnyManagedStructuralWriterSelectionError, .unboundProfile)
        }
        // Deliberate invalid comparison data, not a fabricated native version
        // or profile. No startup/owner value is returned by this source state.
        XCTAssertThrowsError(try AnyManagedExperimentalStructuralStartup.captureSelectedStart(
            policy: .experimentalV1, engineVersion: "NOT_A_NATIVE_RUNTIME_VERSION",
            runtimeGeneration: UUID(), expectedNetworkID: "source-test-network")) {
            XCTAssertEqual($0 as? AnyManagedStructuralWriterSelectionError, .unboundProfile)
        }
    }
}
