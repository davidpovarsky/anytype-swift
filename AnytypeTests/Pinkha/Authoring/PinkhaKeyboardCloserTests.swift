import UIKit
import XCTest
@testable import Anytype

/// Guards the order that keeps a question sheet from locking or closing while
/// its keyboard is still moving. The real deadlock needs the 50-save UI test.
@MainActor
final class PinkhaKeyboardCloserTests: XCTestCase {
    private let center = NotificationCenter()
    private let show = UIResponder.keyboardWillShowNotification
    private let willHide = UIResponder.keyboardWillHideNotification
    private let didHide = UIResponder.keyboardDidHideNotification
    private let begin = UITextView.textDidBeginEditingNotification
    private let foreign = [UIResponder.keyboardIsLocalUserInfoKey: false]

    /// Reaching the limit is a failure here, so no test can pass by timing out.
    private func makeCloser(_ resign: @escaping @MainActor () -> Void = {}) -> PinkhaKeyboardCloser {
        PinkhaKeyboardCloser(center: center, limit: {
            try await Task.sleep(for: .seconds(20))
            XCTFail("No event ended the wait")
        }, resign: resign)
    }

    private func waitingTask(_ closer: PinkhaKeyboardCloser) async -> Task<Bool, Never> {
        let task = Task { await closer.close() }
        for _ in 0..<1000 where !closer.isWaiting { await Task.yield() }
        XCTAssertTrue(closer.isWaiting)
        return task
    }

    func testWaitsForTheKeyboardToFinishHiding() async {
        let closer = makeCloser()
        center.post(name: show, object: nil)
        let task = await waitingTask(closer)
        center.post(name: willHide, object: nil)
        XCTAssertTrue(closer.isWaiting, "Hiding has started but not finished")
        center.post(name: didHide, object: nil, userInfo: foreign)
        XCTAssertTrue(closer.isWaiting, "Another app's keyboard went away, not ours")
        center.post(name: didHide, object: nil)
        XCTAssertFalse(closer.isWaiting)
        let closed = await task.value
        XCTAssertTrue(closed)
    }

    func testWaitsWhenOnlyTheHideWasSeen() async {
        let center = center, willHide = willHide
        let closer = makeCloser { center.post(name: willHide, object: nil) }
        let task = await waitingTask(closer)
        center.post(name: didHide, object: nil)
        let closed = await task.value
        XCTAssertTrue(closed)
    }

    func testDoesNotWaitWhenNoKeyboardOfOursIsUp() async {
        let closer = makeCloser()
        center.post(name: show, object: nil, userInfo: foreign)
        let closed = await closer.close()
        XCTAssertTrue(closed)
    }

    func testHidingInsideResignIsEnough() async {
        let center = center, didHide = didHide
        let closer = makeCloser { center.post(name: didHide, object: nil) }
        center.post(name: show, object: nil)
        let closed = await closer.close()
        XCTAssertTrue(closed)
    }

    func testReturningToTypingStopsTheSave() async {
        let closer = makeCloser()
        center.post(name: show, object: nil)
        let task = await waitingTask(closer)
        center.post(name: begin, object: nil)
        let closed = await task.value
        XCTAssertFalse(closed)
    }

    func testTypingBeforeSaveDoesNotStopIt() async {
        let closer = makeCloser()
        center.post(name: begin, object: nil)
        center.post(name: show, object: nil)
        let task = await waitingTask(closer)
        center.post(name: didHide, object: nil)
        let closed = await task.value
        XCTAssertTrue(closed)
    }

    func testReturningToTypingInsideResignStopsTheSave() async {
        let center = center, begin = begin, didHide = didHide
        let closer = makeCloser {
            center.post(name: begin, object: nil)
            center.post(name: didHide, object: nil)
        }
        center.post(name: show, object: nil)
        let closed = await closer.close()
        XCTAssertFalse(closed)
    }

    func testReturningToTypingRightAfterHidingStopsTheSave() async {
        let closer = makeCloser()
        center.post(name: show, object: nil)
        let task = await waitingTask(closer)
        center.post(name: didHide, object: nil)
        center.post(name: begin, object: nil)
        center.post(name: show, object: nil)
        let closed = await task.value
        XCTAssertFalse(closed)
    }

    func testCancellingStopsTheSave() async {
        let closer = makeCloser()
        center.post(name: show, object: nil)
        let task = await waitingTask(closer)
        task.cancel()
        let closed = await task.value
        XCTAssertFalse(closed)
    }

    func testAMissingHideEventDoesNotBlockThisSaveOrTheNext() async {
        let expired = expectation(description: "limit used once")
        let closer = PinkhaKeyboardCloser(center: center, limit: { expired.fulfill() }, resign: {})
        center.post(name: show, object: nil)
        let first = await closer.close()
        let second = await closer.close()
        XCTAssertTrue(first)
        XCTAssertTrue(second)
        await fulfillment(of: [expired], timeout: 1)
    }
}
