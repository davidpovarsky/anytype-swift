#if PINKHA_DUAL_ENGINE_RUNTIME
import XCTest
@testable import Anytype

final class PinkhaEngineSettingsRoutingTests: XCTestCase {
    func testRequestIsBoundToItsOriginalEngineAndScene() {
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            action: .select(.any), source: nil)
        XCTAssertTrue(request.matches(engine: .heart, scene: "window-A"))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A"))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-B"))
        XCTAssertFalse(request.matches(engine: .heart, scene: ""))
    }

    func testReturningToHeartIsASeparateAnyOriginRequest() {
        let request = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            action: .select(.heart), source: nil)
        XCTAssertTrue(request.matches(engine: .any, scene: "window-A"))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A"))
    }
}
#endif
