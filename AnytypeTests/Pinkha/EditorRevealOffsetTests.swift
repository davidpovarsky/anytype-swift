import CoreGraphics
import Testing
@testable import Anytype

/// Where the page stops when it scrolls to a row under a 60-point title bar.
@MainActor
struct EditorRevealOffsetTests {
    private func offset(_ minY: CGFloat, _ maxY: CGFloat, from start: CGFloat) -> CGFloat {
        EditorPageController.revealOffset(row: CGRect(x: 0, y: minY, width: 300, height: maxY - minY),
                                          offset: start, height: 400, coveredTop: 60, coveredBottom: 150)
    }

    @Test func rowsThatFitAreShownWhole() {
        #expect(offset(600, 640, from: 900) == 540) // Up: just below the bar.
        #expect(offset(600, 640, from: 0) == 390) // Down: just above the bottom strip.
        #expect(offset(600, 640, from: 450) == 450) // Already shown: no movement.
    }

    @Test func aTallRowStartsBelowTheBarAndStaysThere() {
        #expect(offset(600, 830, from: 900) == 540)
        #expect(offset(600, 830, from: 540) == 540)
        #expect(offset(600, 830, from: 0) == 540)
    }

    @Test func aTallRowThatIsBeingReadDoesNotMove() {
        #expect(offset(600, 1_600, from: 900) == 900)
        #expect(offset(600, 1_600, from: 420) == 420) // Its first line shows near the bottom.
    }
}
