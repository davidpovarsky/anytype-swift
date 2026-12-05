import Foundation
import UserNotifications

/// One original UNNotificationRequest's completion and immutable fallback.
/// Every transition is protected by the lock; the original callback is invoked
/// after unlocking so callback reentrancy cannot deadlock delivery or expiry.
public final class NotificationContentDelivery: @unchecked Sendable {
    private struct Pending {
        var content: UNNotificationContent
        let handler: (UNNotificationContent) -> Void
    }

    private let lock = NSLock()
    private var pending: Pending?

    public init(content: UNNotificationContent, handler: @escaping (UNNotificationContent) -> Void) {
        pending = Pending(content: Self.snapshot(content), handler: handler)
    }

    /// The caller owns its mutable content. Retain a copy, never that mutable
    /// object, because the system may expire the extension on another thread.
    @discardableResult
    public func updateBestAttemptContent(_ content: UNNotificationContent) -> Bool {
        let copy = Self.snapshot(content)
        lock.lock()
        defer { lock.unlock() }
        guard pending != nil else { return false }
        pending?.content = copy
        return true
    }

    /// Finish with a complete result, or the most recent immutable fallback.
    /// Clearing pending before invocation makes success, failure and expiry
    /// converge on exactly one callback and releases captured handler resources.
    @discardableResult
    public func finish(with content: UNNotificationContent? = nil) -> Bool {
        let finalContent = content.map(Self.snapshot)
        lock.lock()
        guard let delivery = pending else {
            lock.unlock()
            return false
        }
        pending = nil
        lock.unlock()
        delivery.handler(finalContent ?? delivery.content)
        return true
    }

    private static func snapshot(_ content: UNNotificationContent) -> UNNotificationContent {
        // The native UNNotificationContent NSCopying contract supplies the
        // immutable copy. Original request content remains a valid fallback.
        (content.copy() as? UNNotificationContent) ?? content
    }
}

/// Binds expiry to the active request without sharing its mutable formatter state.
/// Reuse of an extension instance retires the previous callback with its own
/// fallback; a late result can never invoke a newer request's completion handler.
public final class NotificationContentDeliveryCoordinator: @unchecked Sendable {
    private let lock = NSLock()
    private var active: NotificationContentDelivery?

    public init() {}

    public func begin(
        request: UNNotificationRequest,
        handler: @escaping (UNNotificationContent) -> Void
    ) -> NotificationContentDelivery {
        let delivery = NotificationContentDelivery(content: request.content, handler: handler)
        lock.lock()
        let previous = active
        active = delivery
        lock.unlock()
        previous?.finish()
        return delivery
    }

    public func expire() {
        lock.lock()
        let delivery = active
        active = nil
        lock.unlock()
        delivery?.finish()
    }
}
