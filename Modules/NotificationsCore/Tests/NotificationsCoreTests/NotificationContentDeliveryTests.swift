import XCTest
import UserNotifications
@testable import NotificationsCore

final class NotificationContentDeliveryTests: XCTestCase {
    func testCompletionThenRepeatedExpiryCallsOriginalHandlerOnce() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        let request = nativeNotificationRequest("original", index: 0)
        let delivery = coordinator.begin(request: request, handler: recorder.record)
        let result = nativeNotificationContent(index: 7)
        XCTAssertTrue(delivery.finish(with: result))
        coordinator.expire()
        coordinator.expire()
        XCTAssertFalse(delivery.finish(with: nativeNotificationContent(index: 8)))
        let delivered = recorder.contents
        XCTAssertEqual(delivered.count, 1)
        XCTAssertEqual(Data(delivered[0].body.utf8), Data(result.body.utf8))
        XCTAssertEqual(delivered[0].badge, 7)
    }

    func testNoModifiedContentDeliversOriginalNativeRequestFields() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        let request = nativeNotificationRequest("original-fallback", index: 3)
        let delivery = coordinator.begin(request: request, handler: recorder.record)
        XCTAssertTrue(delivery.finish())
        coordinator.expire()
        let actual = recorder.contents
        XCTAssertEqual(actual.count, 1)
        XCTAssertEqual(actual[0].title, request.content.title)
        XCTAssertEqual(Data(actual[0].body.utf8), Data(request.content.body.utf8))
        XCTAssertEqual(actual[0].threadIdentifier, request.content.threadIdentifier)
        XCTAssertEqual(actual[0].categoryIdentifier, request.content.categoryIdentifier)
        XCTAssertEqual(actual[0].badge, request.content.badge)
        XCTAssertEqual(actual[0].userInfo["index"] as? Int, 3)
        XCTAssertEqual(actual[0].userInfo["request"] as? String, "original-fallback")
    }

    func testBestAttemptIsAnImmutableSnapshotDuringFurtherFormatting() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        let delivery = coordinator.begin(
            request: nativeNotificationRequest("copy", index: 0), handler: recorder.record
        )
        let mutable = nativeNotificationContent(index: 4)
        XCTAssertTrue(delivery.updateBestAttemptContent(mutable))
        mutable.body = "unfinished replacement"
        mutable.badge = 99
        mutable.userInfo["index"] = 99
        coordinator.expire()
        let actual = recorder.contents
        XCTAssertEqual(actual.count, 1)
        XCTAssertEqual(Data(actual[0].body.utf8), Data(nativeNotificationContent(index: 4).body.utf8))
        XCTAssertEqual(actual[0].badge, 4)
        XCTAssertEqual(actual[0].userInfo["index"] as? Int, 4)
    }

    func testFinalContentCannotChangeAfterDelivery() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        let delivery = coordinator.begin(
            request: nativeNotificationRequest("final-copy", index: 0), handler: recorder.record
        )
        let mutable = nativeNotificationContent(index: 5)
        XCTAssertTrue(delivery.finish(with: mutable))
        mutable.title = "later title"
        mutable.body = "later body"
        mutable.userInfo["index"] = 20
        let actual = recorder.contents
        XCTAssertEqual(actual.count, 1)
        XCTAssertEqual(actual[0].title, "Title 5")
        XCTAssertEqual(Data(actual[0].body.utf8), Data(nativeNotificationContent(index: 5).body.utf8))
        XCTAssertEqual(actual[0].userInfo["index"] as? Int, 5)
    }

    func testExpiryRejectsEveryLateUpdateAndCompletion() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        let request = nativeNotificationRequest("expired", index: 2)
        let delivery = coordinator.begin(request: request, handler: recorder.record)
        coordinator.expire()
        XCTAssertFalse(delivery.updateBestAttemptContent(nativeNotificationContent(index: 10)))
        XCTAssertFalse(delivery.finish(with: nativeNotificationContent(index: 11)))
        XCTAssertFalse(delivery.finish())
        XCTAssertEqual(recorder.contents.count, 1)
        XCTAssertEqual(recorder.contents[0].body, request.content.body)
    }

    func testConcurrentCompletionAndExpiryHasExactlyOneWinner() {
        for round in 0..<20 {
            let coordinator = NotificationContentDeliveryCoordinator()
            let recorder = NotificationDeliveryRecorder()
            let delivery = coordinator.begin(
                request: nativeNotificationRequest("round-\(round)", index: -1), handler: recorder.record
            )
            DispatchQueue.concurrentPerform(iterations: 128) { index in
                if index.isMultiple(of: 2) {
                    coordinator.expire()
                } else {
                    delivery.finish(with: nativeNotificationContent(index: index))
                }
            }
            let actual = recorder.contents
            XCTAssertEqual(actual.count, 1, "Round \(round)")
            if let value = actual.first {
                let index = value.userInfo["index"] as? Int
                XCTAssertNotNil(index)
                XCTAssertTrue(index == -1 || (index! > 0 && index! < 128 && !index!.isMultiple(of: 2)))
                XCTAssertEqual(value.body, nativeNotificationContent(index: index!).body)
            }
        }
    }

    func testConcurrentUpdatesAndExpiryDeliverOneCompleteSnapshot() {
        for round in 0..<10 {
            let coordinator = NotificationContentDeliveryCoordinator()
            let recorder = NotificationDeliveryRecorder()
            let delivery = coordinator.begin(
                request: nativeNotificationRequest("snapshot-\(round)", index: -1), handler: recorder.record
            )
            DispatchQueue.concurrentPerform(iterations: 96) { index in
                if index.isMultiple(of: 7) {
                    coordinator.expire()
                } else {
                    delivery.updateBestAttemptContent(nativeNotificationContent(index: index))
                }
            }
            coordinator.expire()
            let actual = recorder.contents
            XCTAssertEqual(actual.count, 1)
            if let value = actual.first, let index = value.userInfo["index"] as? Int {
                XCTAssertEqual(value.title, "Title \(index)")
                XCTAssertEqual(value.body, nativeNotificationContent(index: index).body)
                XCTAssertEqual(value.threadIdentifier, "thread-\(index)")
                XCTAssertEqual(value.badge, NSNumber(value: index))
            } else {
                XCTFail("The native snapshot lost its paired metadata")
            }
        }
    }

    func testReplacementKeepsEachCallbackBoundToItsOwnNativeRequest() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let firstRecorder = NotificationDeliveryRecorder()
        let secondRecorder = NotificationDeliveryRecorder()
        let first = coordinator.begin(
            request: nativeNotificationRequest("first", index: 1), handler: firstRecorder.record
        )
        let second = coordinator.begin(
            request: nativeNotificationRequest("second", index: 2), handler: secondRecorder.record
        )
        XCTAssertEqual(firstRecorder.contents.count, 1)
        XCTAssertEqual(firstRecorder.contents[0].userInfo["request"] as? String, "first")
        XCTAssertTrue(secondRecorder.contents.isEmpty)
        XCTAssertFalse(first.updateBestAttemptContent(nativeNotificationContent(index: 99)))
        XCTAssertFalse(first.finish(with: nativeNotificationContent(index: 99)))
        XCTAssertTrue(second.finish(with: nativeNotificationContent(index: 3)))
        coordinator.expire()
        XCTAssertEqual(firstRecorder.contents.count, 1)
        XCTAssertEqual(firstRecorder.contents[0].body, nativeNotificationContent(index: 1).body)
        XCTAssertEqual(secondRecorder.contents.count, 1)
        XCTAssertEqual(secondRecorder.contents[0].body, nativeNotificationContent(index: 3).body)
    }

    func testOriginalHandlerCanReenterExpiryAndBeginWithoutDeadlock() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        let delivery = coordinator.begin(request: nativeNotificationRequest("first", index: 1)) { content in
            recorder.record(content)
            coordinator.expire()
            let nested = coordinator.begin(
                request: nativeNotificationRequest("nested", index: 2), handler: recorder.record
            )
            nested.finish()
        }
        XCTAssertTrue(delivery.finish())
        coordinator.expire()
        XCTAssertEqual(recorder.contents.map(\.body), [
            nativeNotificationContent(index: 1).body,
            nativeNotificationContent(index: 2).body
        ])
    }

    func testCompletionReleasesCapturedHandlerEvenIfCoordinatorLives() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        var probe: NotificationDeliveryLifetimeProbe? = NotificationDeliveryLifetimeProbe()
        weak var weakProbe = probe
        let delivery = coordinator.begin(request: nativeNotificationRequest("lifetime", index: 1)) { [captured = probe!] content in
            XCTAssertEqual(captured.marker, 42)
            recorder.record(content)
        }
        probe = nil
        XCTAssertNotNil(weakProbe)
        XCTAssertTrue(delivery.finish())
        XCTAssertNil(weakProbe)
        XCTAssertEqual(recorder.contents.count, 1)
        coordinator.expire()
        XCTAssertEqual(recorder.contents.count, 1)
    }

    func testExpiryBeforeReceiveDoesNotSuppressTheNextNativeRequest() {
        let coordinator = NotificationContentDeliveryCoordinator()
        let recorder = NotificationDeliveryRecorder()
        coordinator.expire()
        let delivery = coordinator.begin(
            request: nativeNotificationRequest("after-empty-expiry", index: 8), handler: recorder.record
        )
        XCTAssertTrue(delivery.finish())
        XCTAssertEqual(recorder.contents.count, 1)
        XCTAssertEqual(recorder.contents[0].userInfo["request"] as? String, "after-empty-expiry")
    }
}

private func nativeNotificationContent(index: Int) -> UNMutableNotificationContent {
    let content = UNMutableNotificationContent()
    content.title = "Title \(index)"
    content.body = "שָׁלוֹם e\u{0301} 👩🏽‍💻 \(index)"
    content.threadIdentifier = "thread-\(index)"
    content.categoryIdentifier = "original-native-category"
    content.badge = NSNumber(value: index)
    content.userInfo = ["index": index]
    return content
}

private func nativeNotificationRequest(_ identifier: String, index: Int) -> UNNotificationRequest {
    let content = nativeNotificationContent(index: index)
    content.userInfo["request"] = identifier
    return UNNotificationRequest(identifier: identifier, content: content, trigger: nil)
}

private final class NotificationDeliveryRecorder: @unchecked Sendable {
    private let lock = NSLock()
    private var values: [UNNotificationContent] = []

    func record(_ content: UNNotificationContent) {
        lock.lock()
        values.append(content)
        lock.unlock()
    }

    var contents: [UNNotificationContent] {
        lock.lock()
        defer { lock.unlock() }
        return values
    }
}

private final class NotificationDeliveryLifetimeProbe {
    let marker = 42
}
