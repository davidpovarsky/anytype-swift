#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import XCTest
@testable import Anytype

@MainActor
final class PinkhaEngineSettingsRoutingTests: XCTestCase {
    func testRequestIsBoundToItsOriginalEngineSceneAndGeneration() {
        let generation = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            generation: generation, action: .select(.any), source: nil)
        XCTAssertTrue(request.matches(engine: .heart, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-B", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: UUID()))
    }

    func testReturningToHeartIsASeparateAnyOriginRequest() {
        let generation = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            generation: generation, action: .select(.heart), source: nil)
        XCTAssertTrue(request.matches(engine: .any, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: UUID()))
    }
}
#endif
