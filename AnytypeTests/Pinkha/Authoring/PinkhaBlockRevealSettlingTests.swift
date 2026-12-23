import XCTest
@testable import Anytype

@MainActor
final class PinkhaBlockRevealSettlingTests: XCTestCase {
    /// Rows resize after a long jump: one missing or moving frame must not end the jump as a failure.
    func testKeepsScrollingUntilTheRowStopsMoving() async throws {
        let final = CGRect(x: 0, y: 900, width: 300, height: 24)
        var frames: [CGRect?] = [nil, CGRect(x: 0, y: 1400, width: 300, height: 24), nil, final, final]
        try await PinkhaNativeBlockNavigation.waitUntilSettled(
            deadline: ContinuousClock().now.advanced(by: .seconds(3))) { frames.removeFirst() }
        XCTAssertTrue(frames.isEmpty)
    }

    func testRowThatNeverAppearsStillFails() async {
        do {
            try await PinkhaNativeBlockNavigation.waitUntilSettled(
                deadline: ContinuousClock().now.advanced(by: .milliseconds(80))) { nil }
            XCTFail("A row that is never visible must not count as reached")
        } catch {
            guard case PinkhaNativeBlockNavigationError.timedOut = error else { return XCTFail("\(error)") }
        }
    }
}
