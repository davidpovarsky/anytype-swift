#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import XCTest
@testable import Anytype

@MainActor
final class PinkhaEngineSettingsRoutingTests: XCTestCase {
    func testRequestIsBoundToItsOriginalEngineSceneAndGeneration() {
        let generation = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nil,
            action: .select(.any), source: nil)
        XCTAssertTrue(request.matches(engine: .heart, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-B", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "", generation: generation))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: UUID()))
    }

    func testReturningToHeartIsASeparateAnyOriginRequest() {
        let generation = UUID()
        let nativeGeneration = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nativeGeneration,
            action: .select(.heart), source: nil)
        XCTAssertTrue(request.matches(engine: .any, scene: "window-A", generation: generation,
                                      nativeGeneration: nativeGeneration))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                       nativeGeneration: nativeGeneration))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: UUID(),
                                       nativeGeneration: nativeGeneration))
    }

    func testDeferredHeartRequestRejectsAChangedOrClosedNativeAccount() {
        let generation = UUID()
        let account = Data("account-A".utf8)
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            generation: generation, heartAccount: account, nativeGeneration: nil,
            action: .select(.any), source: nil)
        XCTAssertTrue(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                      heartAccount: account))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                       heartAccount: Data("account-B".utf8)))
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation))
        // Returning to the same account cannot revive a pre-transition request.
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: UUID(),
                                       heartAccount: account))
    }

    func testHeartAccountIdentityIsByteExact() {
        let generation = UUID()
        let account = Data("caf\u{00e9}".utf8)
        let request = PinkhaEngineSettingsRequest(origin: .heart, scene: "window-A",
            generation: generation, heartAccount: account, nativeGeneration: nil,
            action: .select(.any), source: nil)
        XCTAssertFalse(request.matches(engine: .heart, scene: "window-A", generation: generation,
                                       heartAccount: Data("cafe\u{0301}".utf8)))
    }

    func testDeferredAnyRequestRejectsMissingOrReplacedNativeLifetime() {
        let generation = UUID()
        let nativeGeneration = UUID()
        let request = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nativeGeneration,
            action: .importedDocuments, source: nil)
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: generation))
        XCTAssertFalse(request.matches(engine: .any, scene: "window-A", generation: generation,
                                       nativeGeneration: UUID()))
        let unbound = PinkhaEngineSettingsRequest(origin: .any, scene: "window-A",
            generation: generation, heartAccount: nil, nativeGeneration: nil,
            action: .select(.heart), source: nil)
        XCTAssertFalse(unbound.matches(engine: .any, scene: "window-A", generation: generation))
    }
}
#endif
