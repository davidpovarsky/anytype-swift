import UIKit
import XCTest
@testable import Anytype

/// Guards the order that keeps a question sheet from locking or closing while
/// its keyboard is still moving. The real deadlock needs the 50-save UI test.
@MainActor
final class PinkhaKeyboardCloserTests: XCTestCase {
    private let center = NotificationCenter()

    func testWaitsForTheKeyboardToFinishHiding() async {
        let resigned = expectation(description: "resigned")
        let closer = PinkhaKeyboardCloser(center: center, limit: .seconds(60)) { resigned.fulfill() }
        center.post(name: UIResponder.keyboardWillShowNotification, object: nil)
        var result: Bool?
        let task = Task { result = await closer.close() }
        await fulfillment(of: [resigned], timeout: 5)
        center.post(name: UIResponder.keyboardWillHideNotification, object: nil)
        for _ in 0..<20 { await Task.yield() }
        XCTAssertNil(result, "Hiding has started but not finished")
        center.post(name: UIResponder.keyboardDidHideNotification, object: nil)
        await task.value
        XCTAssertEqual(result, true)
    }

    func testDoesNotWaitWithoutAnOnScreenKeyboard() async {
        let closer = PinkhaKeyboardCloser(center: center, limit: .seconds(60)) {}
        let closed = await closer.close()
        XCTAssertTrue(closed)
    }

    func testDoesNotWaitForAnotherAppsKeyboard() async {
        let closer = PinkhaKeyboardCloser(center: center, limit: .seconds(60)) {}
        center.post(name: UIResponder.keyboardWillShowNotification, object: nil,
                    userInfo: [UIResponder.keyboardIsLocalUserInfoKey: false])
        let closed = await closer.close()
        XCTAssertTrue(closed)
    }

    func testReturningToTypingStopsTheSave() async {
        let resigned = expectation(description: "resigned")
        let closer = PinkhaKeyboardCloser(center: center, limit: .seconds(60)) { resigned.fulfill() }
        center.post(name: UIResponder.keyboardWillShowNotification, object: nil)
        let task = Task { await closer.close() }
        await fulfillment(of: [resigned], timeout: 5)
        for _ in 0..<20 { await Task.yield() }
        center.post(name: UITextView.textDidBeginEditingNotification, object: nil)
        let closed = await task.value
        XCTAssertFalse(closed)
    }

    func testCancellingStopsTheSave() async {
        let resigned = expectation(description: "resigned")
        let closer = PinkhaKeyboardCloser(center: center, limit: .seconds(60)) { resigned.fulfill() }
        center.post(name: UIResponder.keyboardWillShowNotification, object: nil)
        let task = Task { await closer.close() }
        await fulfillment(of: [resigned], timeout: 5)
        task.cancel()
        let closed = await task.value
        XCTAssertFalse(closed)
    }

    func testAMissingHideEventDoesNotBlockTheSaveForever() async {
        let closer = PinkhaKeyboardCloser(center: center, limit: .milliseconds(50)) {}
        center.post(name: UIResponder.keyboardWillShowNotification, object: nil)
        let closed = await closer.close()
        XCTAssertTrue(closed)
    }
}
