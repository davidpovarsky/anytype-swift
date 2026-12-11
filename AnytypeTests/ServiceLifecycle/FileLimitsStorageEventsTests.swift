import Combine
import Foundation
import ProtobufMessages
import Services
import XCTest
@testable import Anytype

/// Exercises the original storage through its real EventsBunch and Combine
/// boundaries. The injected initial snapshot avoids an RPC or global DI change.
@MainActor
final class FileLimitsStorageEventsTests: XCTestCase {
    func testUnknownFirstSpaceDoesNotDropLaterNodeAndKnownSpaceUpdates() async throws {
        let initial = makeUsage()
        let actual = try await apply([
            spaceUsage("not-in-snapshot", 999),
            localUsage(71),
            spaceUsage("space-b", 241),
            limit(9_001)
        ], to: initial, terminalLimit: 9_001)

        var expected = initial
        expected.node.localBytesUsage = 71
        expected.node.bytesLimit = 9_001
        expected.spaces[1].bytesUsage = 241
        assertUsage(actual, equals: expected)
    }

    func testUnknownMiddleSpacePreservesUpdatesOnBothSides() async throws {
        let initial = makeUsage()
        let actual = try await apply([
            spaceUsage("space-a", 151),
            localUsage(81),
            spaceUsage("removed-space", 888),
            spaceUsage("space-b", 252),
            localUsage(82),
            limit(9_002)
        ], to: initial, terminalLimit: 9_002)

        var expected = initial
        expected.spaces[0].bytesUsage = 151
        expected.spaces[1].bytesUsage = 252
        expected.node.localBytesUsage = 82
        expected.node.bytesLimit = 9_002
        assertUsage(actual, equals: expected)
    }

    func testRepeatedUnknownSpacesDoNotDropLastValidSpaceValue() async throws {
        let initial = makeUsage()
        let actual = try await apply([
            spaceUsage("new-space-a", 901),
            spaceUsage("space-a", 161),
            spaceUsage("new-space-b", 902),
            spaceUsage("space-b", 261),
            spaceUsage("space-a", 162),
            spaceUsage("new-space-a", 903),
            spaceUsage("space-a", 163),
            limit(9_003)
        ], to: initial, terminalLimit: 9_003)

        var expected = initial
        expected.spaces[0].bytesUsage = 163
        expected.spaces[1].bytesUsage = 261
        expected.node.bytesLimit = 9_003
        assertUsage(actual, equals: expected)
    }

    func testUnknownLastSpaceStillAllowsFollowingLimitEvent() async throws {
        let initial = makeUsage()
        let actual = try await apply([
            localUsage(91),
            spaceUsage("space-b", 271),
            spaceUsage("last-unknown-space", 904),
            limit(9_004)
        ], to: initial, terminalLimit: 9_004)

        var expected = initial
        expected.node.localBytesUsage = 91
        expected.spaces[1].bytesUsage = 271
        expected.node.bytesLimit = 9_004
        assertUsage(actual, equals: expected)
    }

    func testEmptySpaceSnapshotStillAppliesLaterNodeEvents() async throws {
        var initial = makeUsage()
        initial.spaces = []
        let actual = try await apply([
            spaceUsage("newly-joined-space", 905),
            localUsage(101),
            limit(9_005)
        ], to: initial, terminalLimit: 9_005)

        var expected = initial
        expected.node.localBytesUsage = 101
        expected.node.bytesLimit = 9_005
        assertUsage(actual, equals: expected)
    }

    func testValuesAfterUnknownSpaceRetainOriginalInt64Clamping() async throws {
        let initial = makeUsage()
        let actual = try await apply([
            spaceUsage("unknown-overflow", UInt64.max),
            localUsage(UInt64.max),
            spaceUsage("space-a", UInt64.max),
            limit(UInt64.max)
        ], to: initial, terminalLimit: Int64.max)

        var expected = initial
        expected.node.localBytesUsage = Int64.max
        expected.node.bytesLimit = Int64.max
        expected.spaces[0].bytesUsage = Int64.max
        assertUsage(actual, equals: expected)
    }

    func testKnownBatchPreservesFirstMatchingSpaceOrderAndAllMetadata() async throws {
        var initial = makeUsage()
        initial.spaces.insert(
            SpaceUsage(spaceID: "space-a", filesCount: 31, cidsCount: 32, bytesUsage: 333),
            at: 1
        )
        let actual = try await apply([
            MiddlewareEventMessage(),
            spaceUsage("space-a", 171),
            spaceUsage("space-b", 281),
            spaceUsage("space-a", 172),
            localUsage(111),
            limit(9_007)
        ], to: initial, terminalLimit: 9_007)

        var expected = initial
        expected.spaces[0].bytesUsage = 172
        expected.spaces[2].bytesUsage = 281
        expected.node.localBytesUsage = 111
        expected.node.bytesLimit = 9_007
        assertUsage(actual, equals: expected)
    }

    private func apply(
        _ events: [MiddlewareEventMessage],
        to initial: NodeUsageInfo,
        terminalLimit: Int64
    ) async throws -> NodeUsageInfo {
        let driver = FileLimitsEventDriver(initial: initial)
        let storage = FileLimitsStorage(
            loadNodeUsage: { driver.load() },
            registerHandler: { driver.register($0) }
        )
        let ready = await XCTWaiter.fulfillment(of: [driver.registered], timeout: 2)
        guard ready == .completed else {
            XCTFail("The original initial snapshot and event registration did not complete")
            throw FileLimitsEventFixtureError.registrationDidNotComplete
        }

        let terminal = XCTestExpectation(description: "original final limit event was published")
        terminal.assertForOverFulfill = true
        let values = FileLimitsUsageRecorder()
        let observation = storage.nodeUsage.sink { value in
            values.record(value)
            if value.node.bytesLimit == terminalLimit {
                terminal.fulfill()
            }
        }
        defer { observation.cancel() }
        assertUsage(try XCTUnwrap(values.latest), equals: initial)
        XCTAssertNotEqual(initial.node.bytesLimit, terminalLimit)

        try await driver.send(events)
        // The production callback intentionally enqueues a MainActor Task.
        // Wait for its actual publisher boundary, not a scheduler yield or sleep.
        let result = await XCTWaiter.fulfillment(of: [terminal], timeout: 2)
        guard result == .completed else {
            XCTFail("A valid final event was lost from the original middleware batch")
            throw FileLimitsEventFixtureError.finalEventDidNotPublish
        }
        XCTAssertEqual(driver.loadCount, 1)
        XCTAssertEqual(driver.registrationCount, 1)
        let final = try XCTUnwrap(values.latest)
        withExtendedLifetime(storage) {}
        return final
    }

    private func makeUsage() -> NodeUsageInfo {
        NodeUsageInfo(
            node: NodeUsage(
                filesCount: 11, cidsCount: 12, bytesUsage: 13,
                bytesLeft: 14, bytesLimit: 500, localBytesUsage: 16
            ),
            spaces: [
                SpaceUsage(spaceID: "space-a", filesCount: 21, cidsCount: 22, bytesUsage: 123),
                SpaceUsage(spaceID: "space-b", filesCount: 23, cidsCount: 24, bytesUsage: 234)
            ]
        )
    }

    private func assertUsage(
        _ actual: NodeUsageInfo,
        equals expected: NodeUsageInfo,
        file: StaticString = #filePath,
        line: UInt = #line
    ) {
        XCTAssertEqual(actual.node.filesCount, expected.node.filesCount, file: file, line: line)
        XCTAssertEqual(actual.node.cidsCount, expected.node.cidsCount, file: file, line: line)
        XCTAssertEqual(actual.node.bytesUsage, expected.node.bytesUsage, file: file, line: line)
        XCTAssertEqual(actual.node.bytesLeft, expected.node.bytesLeft, file: file, line: line)
        XCTAssertEqual(actual.node.bytesLimit, expected.node.bytesLimit, file: file, line: line)
        XCTAssertEqual(actual.node.localBytesUsage, expected.node.localBytesUsage, file: file, line: line)
        XCTAssertEqual(actual.spaces.count, expected.spaces.count, file: file, line: line)
        for (actualSpace, expectedSpace) in zip(actual.spaces, expected.spaces) {
            XCTAssertEqual(actualSpace.spaceID, expectedSpace.spaceID, file: file, line: line)
            XCTAssertEqual(actualSpace.filesCount, expectedSpace.filesCount, file: file, line: line)
            XCTAssertEqual(actualSpace.cidsCount, expectedSpace.cidsCount, file: file, line: line)
            XCTAssertEqual(actualSpace.bytesUsage, expectedSpace.bytesUsage, file: file, line: line)
        }
    }

    private func spaceUsage(_ spaceID: String, _ bytes: UInt64) -> MiddlewareEventMessage {
        var message = MiddlewareEventMessage()
        message.value = .fileSpaceUsage(.with {
            $0.spaceID = spaceID
            $0.bytesUsage = bytes
        })
        return message
    }

    private func localUsage(_ bytes: UInt64) -> MiddlewareEventMessage {
        var message = MiddlewareEventMessage()
        message.value = .fileLocalUsage(.with { $0.localBytesUsage = bytes })
        return message
    }

    private func limit(_ bytes: UInt64) -> MiddlewareEventMessage {
        var message = MiddlewareEventMessage()
        message.value = .fileLimitUpdated(.with { $0.bytesLimit = bytes })
        return message
    }
}

private enum FileLimitsEventFixtureError: Error {
    case registrationDidNotComplete
    case missingHandler
    case finalEventDidNotPublish
}

/// This records the original asynchronous callback, not a reimplementation of
/// the reducer. All model changes happen inside FileLimitsStorage itself.
private final class FileLimitsEventDriver: @unchecked Sendable {
    let registered = XCTestExpectation(description: "original event callback registered")
    private let initial: NodeUsageInfo
    private let lock = NSLock()
    private var handler: (@Sendable (EventsBunch) async -> Void)?
    private var loads = 0
    private var registrations = 0

    init(initial: NodeUsageInfo) {
        self.initial = initial
        registered.assertForOverFulfill = true
    }

    var loadCount: Int { withLock { loads } }
    var registrationCount: Int { withLock { registrations } }

    func load() -> NodeUsageInfo {
        withLock {
            loads += 1
            return initial
        }
    }

    func register(_ callback: @escaping @Sendable (EventsBunch) async -> Void) -> AnyCancellable {
        withLock {
            registrations += 1
            handler = callback
        }
        registered.fulfill()
        return AnyCancellable { [weak self] in
            self?.clearHandler()
        }
    }

    func send(_ messages: [MiddlewareEventMessage]) async throws {
        guard let callback = withLock({ handler }) else {
            throw FileLimitsEventFixtureError.missingHandler
        }
        await callback(EventsBunch(contextId: "file-limits-original-batch", middlewareEvents: messages))
    }

    private func clearHandler() {
        withLock { handler = nil }
    }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private final class FileLimitsUsageRecorder: @unchecked Sendable {
    private let lock = NSLock()
    private var value: NodeUsageInfo?

    var latest: NodeUsageInfo? {
        lock.lock()
        defer { lock.unlock() }
        return value
    }

    func record(_ newValue: NodeUsageInfo) {
        lock.lock()
        value = newValue
        lock.unlock()
    }
}
