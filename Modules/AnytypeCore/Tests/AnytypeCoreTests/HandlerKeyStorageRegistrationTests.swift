import Foundation
@preconcurrency import Combine
import XCTest
@testable import AnytypeCore

/// Exercise the original keyed actor and its original HandlerStorage with native
/// Combine tokens. No copied store, production seam, or replacement token is used.
@MainActor
final class HandlerKeyStorageRegistrationTests: XCTestCase {
    func testUnknownKeysHaveNoHandlers() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        let first = await storage.handlers(key: "missing")
        let second = await storage.handlers(key: "")
        XCTAssertTrue(first.isEmpty)
        XCTAssertTrue(second.isEmpty)
    }

    func testRetainedNativeTokenMakesTheRegisteredHandlerRetrievable() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        let token = await storage.addHandler(key: "document", handler: { 41 })
        defer { token.cancel() }
        let handlers = await storage.handlers(key: "document")
        XCTAssertEqual(handlers.map { $0() }, [41])
        let other = await storage.handlers(key: "other")
        XCTAssertTrue(other.isEmpty)
        retainEvidence("Retained native token; registered snapshot values: \(handlers.map { $0() })")
        withExtendedLifetime(token) {}
    }

    func testSequentialRegistrationsPreserveOrderAndDuplicateOccurrences() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        let repeated: KeyedRegistrationHandler = { 7 }
        let first = await storage.addHandler(key: "same", handler: repeated)
        let second = await storage.addHandler(key: "same", handler: { 11 })
        let third = await storage.addHandler(key: "same", handler: repeated)
        let tokens = [first, second, third]
        defer { tokens.forEach { $0.cancel() } }
        let handlers = await storage.handlers(key: "same")
        XCTAssertEqual(handlers.map { $0() }, [7, 11, 7],
                       "Equal returned values do not merge distinct native registrations")
        second.cancel()
        let remaining = await storage.handlers(key: "same")
        XCTAssertEqual(remaining.map { $0() }, [7, 7])
        withExtendedLifetime(tokens) {}
    }

    func testInterleavedKeysKeepTheirOwnRegistrationOrder() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        var tokens: [AnyCancellable] = []
        tokens.append(await storage.addHandler(key: "alpha", handler: { 1 }))
        tokens.append(await storage.addHandler(key: "beta", handler: { 20 }))
        tokens.append(await storage.addHandler(key: "alpha", handler: { 3 }))
        tokens.append(await storage.addHandler(key: "beta", handler: { 40 }))
        defer { tokens.forEach { $0.cancel() } }
        let alpha = await storage.handlers(key: "alpha")
        let beta = await storage.handlers(key: "beta")
        let absent = await storage.handlers(key: "gamma")
        XCTAssertEqual(alpha.map { $0() }, [1, 3])
        XCTAssertEqual(beta.map { $0() }, [20, 40])
        XCTAssertTrue(absent.isEmpty)
        withExtendedLifetime(tokens) {}
    }

    func testExplicitCancellationRemovesOnlyItsNativeRegistration() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        let first = await storage.addHandler(key: "a", handler: { 1 })
        let second = await storage.addHandler(key: "a", handler: { 2 })
        let other = await storage.addHandler(key: "b", handler: { 3 })
        defer { first.cancel(); second.cancel(); other.cancel() }
        let initial = await storage.handlers(key: "a")
        XCTAssertEqual(initial.map { $0() }, [1, 2])
        first.cancel()
        first.cancel()
        let remaining = await storage.handlers(key: "a")
        let unrelated = await storage.handlers(key: "b")
        XCTAssertEqual(remaining.map { $0() }, [2])
        XCTAssertEqual(unrelated.map { $0() }, [3])
        second.cancel()
        let empty = await storage.handlers(key: "a")
        XCTAssertTrue(empty.isEmpty)
        withExtendedLifetime([first, second, other]) {}
    }

    func testTokenDeinitializationCancelsOnlyItsOwnKeyedRegistration() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        var first: AnyCancellable? = await storage.addHandler(key: "same", handler: { 1 })
        let second = await storage.addHandler(key: "same", handler: { 2 })
        let other = await storage.addHandler(key: "other", handler: { 3 })
        defer { second.cancel(); other.cancel() }
        XCTAssertNotNil(first)
        let before = await storage.handlers(key: "same")
        XCTAssertEqual(before.map { $0() }, [1, 2])
        first = nil
        let after = await storage.handlers(key: "same")
        let unrelated = await storage.handlers(key: "other")
        XCTAssertEqual(after.map { $0() }, [2])
        XCTAssertEqual(unrelated.map { $0() }, [3])
        withExtendedLifetime([second, other]) {}
    }

    func testNewRegistrationAfterCancellationUsesTheOriginalPerKeyStore() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        let first = await storage.addHandler(key: "key", handler: { 1 })
        let second = await storage.addHandler(key: "key", handler: { 2 })
        let initial = await storage.handlers(key: "key")
        XCTAssertEqual(initial.map { $0() }, [1, 2])
        first.cancel()
        let third = await storage.addHandler(key: "key", handler: { 3 })
        let pruned = await storage.handlers(key: "key")
        XCTAssertEqual(pruned.map { $0() }, [2, 3])
        second.cancel()
        third.cancel()
        let empty = await storage.handlers(key: "key")
        XCTAssertTrue(empty.isEmpty)
        let replacement = await storage.addHandler(key: "key", handler: { 4 })
        defer { replacement.cancel() }
        let renewed = await storage.handlers(key: "key")
        XCTAssertEqual(renewed.map { $0() }, [4])
        withExtendedLifetime([first, second, third, replacement]) {}
    }

    func testEqualKeysShareRegistrationsWhileHashCollisionsStaySeparate() async {
        let storage = HandlerKeyStorage<CollidingRegistrationKey, KeyedRegistrationHandler>()
        let first = await storage.addHandler(key: CollidingRegistrationKey(value: 1), handler: { 10 })
        let equal = await storage.addHandler(key: CollidingRegistrationKey(value: 1), handler: { 20 })
        let collision = await storage.addHandler(key: CollidingRegistrationKey(value: 2), handler: { 30 })
        defer { first.cancel(); equal.cancel(); collision.cancel() }
        let shared = await storage.handlers(key: CollidingRegistrationKey(value: 1))
        let separate = await storage.handlers(key: CollidingRegistrationKey(value: 2))
        let absent = await storage.handlers(key: CollidingRegistrationKey(value: 3))
        XCTAssertEqual(shared.map { $0() }, [10, 20])
        XCTAssertEqual(separate.map { $0() }, [30])
        XCTAssertTrue(absent.isEmpty)
        first.cancel()
        let after = await storage.handlers(key: CollidingRegistrationKey(value: 1))
        let stillSeparate = await storage.handlers(key: CollidingRegistrationKey(value: 2))
        XCTAssertEqual(after.map { $0() }, [20])
        XCTAssertEqual(stillSeparate.map { $0() }, [30])
        withExtendedLifetime([first, equal, collision]) {}
    }

    func testReturnedKeyedSnapshotRetainsTheOriginalHandlerAfterCancellation() async {
        let storage = HandlerKeyStorage<String, KeyedRegistrationHandler>()
        let releases = KeyedRegistrationCounter()
        let token = await registerTrackedKeyedHandler(storage, key: "snapshot", id: 73) {
            releases.increment()
        }
        var captured = await storage.handlers(key: "snapshot")
        XCTAssertEqual(captured.map { $0() }, [73])
        token.cancel()
        let future = await storage.handlers(key: "snapshot")
        XCTAssertTrue(future.isEmpty)
        XCTAssertEqual(releases.value, 0,
                       "The returned original closure remains owned by its captured snapshot")
        XCTAssertEqual(captured.map { $0() }, [73])
        captured.removeAll()
        XCTAssertEqual(releases.value, 1)
        token.cancel()
        XCTAssertEqual(releases.value, 1)
        withExtendedLifetime(token) {}
    }

    func testConcurrentFirstRegistrationsRetainEverySharedAndDistinctKeyHandler() async {
        // Each round starts with a new original keyed actor. Actual TaskGroup
        // children race first registration; no sequential warm-up creates keys.
        for round in 0..<4 {
            let storage = HandlerKeyStorage<Int, KeyedRegistrationHandler>()
            guard let registrations = await registerConcurrentRound(storage, round: round) else {
                return
            }
            XCTAssertEqual(registrations.count, 64)
            XCTAssertEqual(Set(registrations.map(\.id)).count, 64)
            let expected = Array((round * 64)..<(round * 64 + 64))
            let shared = await storage.handlers(key: 0)
            XCTAssertEqual(shared.map { $0() }.sorted(), expected)
            XCTAssertEqual(Set(shared.map { $0() }).count, 64)
            for bucket in 1...8 {
                let handlers = await storage.handlers(key: bucket)
                let bucketExpected = registrations.filter { $0.bucket == bucket }.map(\.id).sorted()
                XCTAssertEqual(handlers.map { $0() }.sorted(), bucketExpected)
                XCTAssertEqual(handlers.count, 8)
            }
            let unknown = await storage.handlers(key: 9)
            XCTAssertTrue(unknown.isEmpty)
            retainEvidence("Round \(round): joined 64 real registration children; shared snapshot count \(shared.count); retained 128 native tokens")
            registrations.forEach { $0.cancel() }
            for key in 0...8 {
                let empty = await storage.handlers(key: key)
                XCTAssertTrue(empty.isEmpty)
            }
            withExtendedLifetime(registrations) {}
        }
    }

    private func registerConcurrentRound(
        _ storage: HandlerKeyStorage<Int, KeyedRegistrationHandler>,
        round: Int
    ) async -> [KeyedConcurrentRegistration]? {
        let start = KeyedRegistrationStartGate()
        let operationFinished = XCTestExpectation(description: "Keyed registrations \(round)")
        let drainFinished = XCTestExpectation(description: "Keyed registration drain \(round)")
        let worker = Task.detached {
            let registrations = await withTaskGroup(
                of: KeyedConcurrentRegistration.self,
                returning: [KeyedConcurrentRegistration].self
            ) { group in
                for index in 0..<64 {
                    group.addTask {
                        await start.wait()
                        let id = round * 64 + index
                        let bucket = 1 + index % 8
                        let shared = KeyedNativeRegistrationToken(
                            await storage.addHandler(key: 0, handler: { id })
                        )
                        let partitioned = KeyedNativeRegistrationToken(
                            await storage.addHandler(key: bucket, handler: { id })
                        )
                        return KeyedConcurrentRegistration(
                            id: id, bucket: bucket, shared: shared, partitioned: partitioned
                        )
                    }
                }
                var completed: [KeyedConcurrentRegistration] = []
                for await registration in group {
                    completed.append(registration)
                }
                return completed
            }
            // Both expectations follow actual structured-child completion.
            // The caller separately awaits this actual worker's value.
            operationFinished.fulfill()
            drainFinished.fulfill()
            return registrations
        }
        // This gate aligns work; opening it is not evidence of child admission.
        await start.open()
        let completion = await XCTWaiter.fulfillment(of: [operationFinished], timeout: 10)
        guard completion == .completed else {
            retainEvidence("Round \(round): registration deadline failed (\(completion)); no successful-drain claim")
            XCTFail("Original keyed registration work exceeded its bounded deadline")
            worker.cancel()
            await start.open()
            let drain = await XCTWaiter.fulfillment(of: [drainFinished], timeout: 5)
            if drain == .completed {
                let registrations = await worker.value
                registrations.forEach { $0.cancel() }
                let pending = await start.pendingCount()
                XCTAssertEqual(pending, 0)
                retainEvidence("Round \(round): deadline remained a failure; actual worker and structured children joined during cleanup")
            } else {
                // Keep actual unresolved work and its owned objects alive.
                // A timeout is not a hidden Task join or successful cleanup.
                KeyedRegistrationIncompleteWork.retained.append(worker)
                KeyedRegistrationIncompleteWork.retained.append(storage)
                KeyedRegistrationIncompleteWork.retained.append(start)
                retainEvidence("Round \(round): incomplete actual worker retained; no closure or deallocation claim")
                XCTFail("Registration work did not drain within its cleanup deadline")
            }
            return nil
        }
        let registrations = await worker.value
        let pending = await start.pendingCount()
        XCTAssertEqual(pending, 0)
        return registrations
    }

    private func retainEvidence(_ text: String) {
        let attachment = XCTAttachment(string: text)
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}

private typealias KeyedRegistrationHandler = @Sendable () -> Int

/// Only transports an immutable native Combine token. Cancellation reaches the
/// original cell, and occurs after this fixture joins the registration children.
private final class KeyedNativeRegistrationToken: @unchecked Sendable {
    private let token: AnyCancellable
    init(_ token: AnyCancellable) { self.token = token }
    func cancel() { token.cancel() }
}

private struct KeyedConcurrentRegistration: Sendable {
    let id: Int
    let bucket: Int
    let shared: KeyedNativeRegistrationToken
    let partitioned: KeyedNativeRegistrationToken

    func cancel() {
        shared.cancel()
        partitioned.cancel()
    }
}

private struct CollidingRegistrationKey: Hashable, Sendable {
    let value: Int
    func hash(into hasher: inout Hasher) { hasher.combine(0) }
}

private final class KeyedRegistrationCapture: Sendable {
    let id: Int
    private let onRelease: @Sendable () -> Void

    init(id: Int, onRelease: @escaping @Sendable () -> Void) {
        self.id = id
        self.onRelease = onRelease
    }

    deinit { onRelease() }
}

private func registerTrackedKeyedHandler(
    _ storage: HandlerKeyStorage<String, KeyedRegistrationHandler>,
    key: String,
    id: Int,
    onRelease: @escaping @Sendable () -> Void
) async -> AnyCancellable {
    let capture = KeyedRegistrationCapture(id: id, onRelease: onRelease)
    return await storage.addHandler(key: key, handler: { capture.id })
}

private final class KeyedRegistrationCounter: @unchecked Sendable {
    private let lock = NSLock()
    private var count = 0

    func increment() {
        lock.lock()
        defer { lock.unlock() }
        count += 1
    }

    var value: Int {
        lock.lock()
        defer { lock.unlock() }
        return count
    }
}

private actor KeyedRegistrationStartGate {
    private var isOpen = false
    private var waiters: [CheckedContinuation<Void, Never>] = []

    func wait() async {
        guard !isOpen else { return }
        await withCheckedContinuation { continuation in
            waiters.append(continuation)
        }
    }

    func open() {
        guard !isOpen else { return }
        isOpen = true
        let pending = waiters
        waiters.removeAll()
        for waiter in pending { waiter.resume() }
    }

    func pendingCount() -> Int { waiters.count }
}

@MainActor
private enum KeyedRegistrationIncompleteWork {
    static var retained: [Any] = []
}
