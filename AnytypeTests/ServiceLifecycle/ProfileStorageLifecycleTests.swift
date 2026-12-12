import AnytypeCore
import Combine
import Foundation
import ProtobufMessages
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// Uses the original account and single-object subscription protocols. The
/// driver retains actual async callbacks so a retired subscription can deliver
/// late without reproducing the production acceptance logic in the fixture.
@MainActor
final class ProfileStorageLifecycleTests: XCTestCase {
    func testInitialProfileAndPublisherUseOriginalPlaceholder() throws {
        let context = try makeContext()
        let recorder = ProfileFixtureRecorder()
        let observation = context.storage.profilePublisher.sink { recorder.append($0) }
        defer { observation.cancel() }

        assertPlaceholder(context.storage.profile)
        XCTAssertEqual(recorder.values.count, 1)
        assertPlaceholder(try XCTUnwrap(recorder.values.last))
    }

    func testRequestCapturesOneCompleteAccountAndOriginalAdditionalKeys() async throws {
        let accountA = try account("account-a", space: "space-a", object: "profile-a")
        let accountB = try account("account-b", space: "space-b", object: "profile-b")
        let manager = ProfileFixtureAccountManager(accountA)
        manager.replaceAfterNextRead(with: accountB)
        let service = ProfileFixtureSubscription()
        let storage = ProfileStorage(subscriptionService: service, accountManager: manager)

        await storage.startSubscription()
        let request = try await service.request(at: 0)
        XCTAssertEqual(manager.readCount, 1)
        XCTAssertEqual(request.spaceId, "space-a")
        XCTAssertEqual(request.objectId, "profile-a")
        XCTAssertEqual(request.additionalKeys, [.sharedSpacesLimit])
        XCTAssertTrue(request.subId.hasPrefix("ProfileStorage-"))
        XCTAssertNotNil(UUID(uuidString: String(request.subId.dropFirst("ProfileStorage-".count))))
        await storage.stopSubscription()
        let stops = await service.stoppedIds
        XCTAssertEqual(stops, [request.subId])
    }

    func testCurrentCallbackPreservesAllOriginalProfileFieldsAndPublication() async throws {
        let context = try makeContext()
        let recorder = ProfileFixtureRecorder()
        let observation = context.storage.profilePublisher.sink { recorder.append($0) }
        defer { observation.cancel() }
        await context.storage.startSubscription()

        let value = details("profile-a", name: "פרופיל א", limit: 37)
        try await context.service.send(value, to: 0)
        assertProfile(context.storage.profile, equals: value)
        assertProfile(try XCTUnwrap(recorder.values.last), equals: value)
        await context.storage.stopSubscription()
    }

    func testStopClearsAndRejectsLateCallbackBeforeOriginalServiceReturns() async throws {
        let gate = ProfileFixtureGate()
        let entered = expectation(description: "original service stop entered")
        entered.assertForOverFulfill = true
        let context = try makeContext(stopGate: gate, stopEntered: entered)
        await context.storage.startSubscription()
        let callback = try await context.service.callback(at: 0)
        await callback(details("profile-a", name: "old account", limit: 8))
        let recorder = ProfileFixtureRecorder()
        let observation = context.storage.profilePublisher.sink { recorder.append($0) }
        defer { observation.cancel() }
        let finished = expectation(description: "original service stop drained")
        finished.assertForOverFulfill = true
        let task = Task {
            await context.storage.stopSubscription()
            finished.fulfill()
        }

        let reached = await XCTWaiter.fulfillment(of: [entered], timeout: 2)
        if reached == .completed {
            assertPlaceholder(context.storage.profile)
            if let last = recorder.values.last { assertPlaceholder(last) }
            else { XCTFail("The original publisher did not emit a placeholder") }
            await callback(details("profile-a", name: "late while stop suspended", limit: 99))
            assertPlaceholder(context.storage.profile)
            if let last = recorder.values.last { assertPlaceholder(last) }
            else { XCTFail("The original publisher did not emit a placeholder") }
        }
        await gate.release()
        try await drain(task, finished: finished)
        XCTAssertEqual(reached, .completed)
        let request = try await context.service.request(at: 0)
        let stops = await context.service.stoppedIds
        XCTAssertEqual(stops, [request.subId])
        assertPlaceholder(context.storage.profile)
    }

    func testRetainedCallbackAfterStopCannotRepopulateProfile() async throws {
        let context = try makeContext()
        await context.storage.startSubscription()
        let callback = try await context.service.callback(at: 0)
        await callback(details("profile-a", name: "before stop", limit: 5))
        await context.storage.stopSubscription()
        await callback(details("profile-a", name: "after stop", limit: 700))
        assertPlaceholder(context.storage.profile)
    }

    func testSameAccountRestartRejectsOldGenerationAndAcceptsCurrent() async throws {
        let context = try makeContext()
        await context.storage.startSubscription()
        let retired = try await context.service.callback(at: 0)
        await retired(details("profile-a", name: "first generation", limit: 4))
        await context.storage.stopSubscription()
        await context.storage.startSubscription()
        assertPlaceholder(context.storage.profile)

        await retired(details("profile-a", name: "retired generation", limit: 999))
        assertPlaceholder(context.storage.profile)
        let current = details("profile-a", name: "new generation", limit: 11)
        try await context.service.send(current, to: 1)
        assertProfile(context.storage.profile, equals: current)
        let first = try await context.service.request(at: 0)
        let second = try await context.service.request(at: 1)
        XCTAssertEqual(first.subId, second.subId)
        await context.storage.stopSubscription()
    }

    func testNextAccountWithoutSnapshotDoesNotRetainPreviousProfile() async throws {
        let context = try makeContext()
        await context.storage.startSubscription()
        try await context.service.send(details("profile-a", name: "private account A", limit: 55), to: 0)
        await context.storage.stopSubscription()
        context.manager.account = try account("account-b", space: "space-b", object: "profile-b")

        // The original service swallows a failed initial subscription and may
        // return without calling its data handler. This is that real boundary.
        await context.storage.startSubscription()
        let request = try await context.service.request(at: 1)
        XCTAssertEqual(request.spaceId, "space-b")
        XCTAssertEqual(request.objectId, "profile-b")
        assertPlaceholder(context.storage.profile)
        await context.storage.stopSubscription()
    }

    func testLateOldAccountCannotReplaceSuccessfulNextAccount() async throws {
        let context = try makeContext()
        await context.storage.startSubscription()
        let retired = try await context.service.callback(at: 0)
        await context.storage.stopSubscription()
        context.manager.account = try account("account-b", space: "space-b", object: "profile-b")
        await context.storage.startSubscription()
        let current = details("profile-b", name: "current B", limit: 22)
        try await context.service.send(current, to: 1)

        await retired(details("profile-a", name: "retired A", limit: 999))
        assertProfile(context.storage.profile, equals: current)
        await context.storage.stopSubscription()
    }

    func testWrongObjectDoesNotReplaceCurrentMatchingProfile() async throws {
        let context = try makeContext()
        await context.storage.startSubscription()
        let current = details("profile-a", name: "current", limit: 23)
        try await context.service.send(current, to: 0)
        try await context.service.send(details("another-object", name: "wrong target", limit: 900), to: 0)
        assertProfile(context.storage.profile, equals: current)
        await context.storage.stopSubscription()
    }

    func testChangedAccountRejectsCallbackAndClearsPriorSnapshot() async throws {
        let context = try makeContext()
        await context.storage.startSubscription()
        let callback = try await context.service.callback(at: 0)
        await callback(details("profile-a", name: "current before account change", limit: 25))
        context.manager.account = try account("account-b", space: "space-b", object: "profile-b")
        await callback(details("profile-a", name: "obsolete account update", limit: 901))
        assertPlaceholder(context.storage.profile)
        await context.storage.stopSubscription()
    }

    func testChangedTechnicalSpaceRejectsOldTargetEvenWithSameAccountAndObject() async throws {
        let context = try makeContext()
        await context.storage.startSubscription()
        context.manager.account = try account("account-a", space: "replacement-space", object: "profile-a")
        try await context.service.send(details("profile-a", name: "old space update", limit: 902), to: 0)
        assertPlaceholder(context.storage.profile)
        await context.storage.stopSubscription()
    }

    func testCanonicallyEquivalentAccountIdsRemainDistinctOpaqueIdentities() async throws {
        let composed = "account-\u{00E9}"
        let decomposed = "account-e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Array(composed.utf8), Array(decomposed.utf8))
        let manager = ProfileFixtureAccountManager(try account(composed, space: "space-a", object: "profile-a"))
        let service = ProfileFixtureSubscription()
        let storage = ProfileStorage(subscriptionService: service, accountManager: manager)
        await storage.startSubscription()
        manager.account = try account(decomposed, space: "space-a", object: "profile-a")
        try await service.send(details("profile-a", name: "different raw account", limit: 903), to: 0)
        assertPlaceholder(storage.profile)
        await storage.stopSubscription()
    }

    func testCanonicallyEquivalentObjectIdsDoNotSatisfyCapturedTarget() async throws {
        let composed = "profile-\u{00E9}"
        let decomposed = "profile-e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Array(composed.utf8), Array(decomposed.utf8))
        let manager = ProfileFixtureAccountManager(try account("account-a", space: "space-a", object: composed))
        let service = ProfileFixtureSubscription()
        let storage = ProfileStorage(subscriptionService: service, accountManager: manager)
        await storage.startSubscription()

        try await service.send(details(decomposed, name: "wrong raw object", limit: 904), to: 0)
        assertPlaceholder(storage.profile)
        let current = details(composed, name: "exact raw object", limit: 26)
        try await service.send(current, to: 0)
        assertProfile(storage.profile, equals: current)
        await storage.stopSubscription()
    }

    func testCancelledStartBeforeEntryDoesNotRegisterOriginalService() async throws {
        let context = try makeContext()
        let gate = ProfileFixtureGate()
        let finished = expectation(description: "cancelled startup returned")
        finished.assertForOverFulfill = true
        let task = Task {
            await gate.wait()
            await context.storage.startSubscription()
            finished.fulfill()
        }
        task.cancel()
        await gate.release()
        try await drain(task, finished: finished)
        let requestCount = await context.service.requestCount
        XCTAssertEqual(requestCount, 0)
        XCTAssertEqual(context.manager.readCount, 0)
        assertPlaceholder(context.storage.profile)
    }

    func testCancelledSuspendedStartDrainsThenStopRejectsRetainedCallback() async throws {
        let gate = ProfileFixtureGate()
        let entered = expectation(description: "original service startup entered")
        entered.assertForOverFulfill = true
        let context = try makeContext(startGate: gate, startEntered: entered)
        let finished = expectation(description: "cancelled original startup drained")
        finished.assertForOverFulfill = true
        let task = Task {
            await context.storage.startSubscription()
            finished.fulfill()
        }
        let reached = await XCTWaiter.fulfillment(of: [entered], timeout: 2)
        task.cancel()
        await gate.release()
        try await drain(task, finished: finished)
        XCTAssertEqual(reached, .completed)
        guard reached == .completed else { return }

        // Preserve the actual LoginStateService ordering: startup drains before
        // stop. This fixture does not claim unfenced provider overlap is safe.
        let callback = try await context.service.callback(at: 0)
        await callback(details("profile-a", name: "after cancelled registration", limit: 905))
        assertPlaceholder(context.storage.profile)
        await context.storage.stopSubscription()
        await callback(details("profile-a", name: "after drained stop", limit: 906))
        assertPlaceholder(context.storage.profile)
        let request = try await context.service.request(at: 0)
        let stops = await context.service.stoppedIds
        XCTAssertEqual(stops, [request.subId])
    }

    private func makeContext(
        startGate: ProfileFixtureGate? = nil,
        startEntered: XCTestExpectation? = nil,
        stopGate: ProfileFixtureGate? = nil,
        stopEntered: XCTestExpectation? = nil
    ) throws -> ProfileFixtureContext {
        let manager = ProfileFixtureAccountManager(try account("account-a", space: "space-a", object: "profile-a"))
        let service = ProfileFixtureSubscription(
            startGate: startGate, startEntered: startEntered,
            stopGate: stopGate, stopEntered: stopEntered
        )
        return ProfileFixtureContext(
            manager: manager, service: service,
            storage: ProfileStorage(subscriptionService: service, accountManager: manager)
        )
    }

    private func account(_ id: String, space: String, object: String) throws -> AccountData {
        // Use the original public wire-to-model conversion rather than an
        // alternate account model or an internal Services initializer.
        try Anytype_Model_Account.with {
            $0.id = id
            $0.status.statusType = .active
            $0.info.techSpaceID = space
            $0.info.profileObjectID = object
        }.asModel()
    }

    private func details(_ id: String, name: String, limit: Int) -> ObjectDetails {
        ObjectDetails(id: id, values: [
            BundledPropertyKey.name.rawValue: .with { $0.stringValue = name },
            BundledPropertyKey.sharedSpacesLimit.rawValue: .with { $0.numberValue = Double(limit) }
        ])
    }

    private func assertPlaceholder(
        _ actual: Profile, file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertEqual(actual.id, "", file: file, line: line)
        XCTAssertEqual(actual.name, "", file: file, line: line)
        XCTAssertEqual(actual.icon, .object(.profile(.placeholder)), file: file, line: line)
        XCTAssertNil(actual.sharedSpacesLimit, file: file, line: line)
    }

    private func assertProfile(
        _ actual: Profile, equals expected: ObjectDetails,
        file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertEqual(Array(actual.id.utf8), Array(expected.id.utf8), file: file, line: line)
        XCTAssertEqual(actual.name, expected.name, file: file, line: line)
        XCTAssertEqual(actual.icon, expected.objectIconImage, file: file, line: line)
        XCTAssertEqual(actual.sharedSpacesLimit, expected.sharedSpacesLimit, file: file, line: line)
    }

    private func drain(_ task: Task<Void, Never>, finished: XCTestExpectation) async throws {
        let result = await XCTWaiter.fulfillment(of: [finished], timeout: 2)
        guard result == .completed else {
            task.cancel()
            XCTFail("The original service boundary did not drain after its fixture gate was released")
            throw ProfileFixtureError.operationDidNotDrain
        }
        await task.value
    }
}

private struct ProfileFixtureContext {
    let manager: ProfileFixtureAccountManager
    let service: ProfileFixtureSubscription
    let storage: ProfileStorage
}

private enum ProfileFixtureError: Error {
    case missingCallback
    case missingRequest
    case operationDidNotDrain
}

private actor ProfileFixtureSubscription: SingleObjectSubscriptionServiceProtocol {
    struct Request: Sendable {
        let subId: String
        let spaceId: String
        let objectId: String
        let additionalKeys: [BundledPropertyKey]
    }

    typealias Handler = @Sendable (ObjectDetails) async -> Void
    private var requests: [Request] = []
    private var callbacks: [Handler] = []
    private(set) var stoppedIds: [String] = []
    private let startGate: ProfileFixtureGate?
    private let startEntered: XCTestExpectation?
    private let stopGate: ProfileFixtureGate?
    private let stopEntered: XCTestExpectation?

    init(
        startGate: ProfileFixtureGate? = nil, startEntered: XCTestExpectation? = nil,
        stopGate: ProfileFixtureGate? = nil, stopEntered: XCTestExpectation? = nil
    ) {
        self.startGate = startGate
        self.startEntered = startEntered
        self.stopGate = stopGate
        self.stopEntered = stopEntered
    }

    var requestCount: Int { requests.count }

    func startSubscription(
        subId: String, spaceId: String, objectId: String,
        additionalKeys: [BundledPropertyKey],
        dataHandler: @escaping Handler
    ) async {
        requests.append(Request(
            subId: subId, spaceId: spaceId, objectId: objectId,
            additionalKeys: additionalKeys
        ))
        callbacks.append(dataHandler)
        startEntered?.fulfill()
        await startGate?.wait()
    }

    func stopSubscription(subId: String) async {
        stoppedIds.append(subId)
        stopEntered?.fulfill()
        await stopGate?.wait()
    }

    func request(at index: Int) throws -> Request {
        guard requests.indices.contains(index) else { throw ProfileFixtureError.missingRequest }
        return requests[index]
    }

    func callback(at index: Int) throws -> Handler {
        guard callbacks.indices.contains(index) else { throw ProfileFixtureError.missingCallback }
        return callbacks[index]
    }

    func send(_ details: ObjectDetails, to index: Int) async throws {
        let handler = try callback(at: index)
        await handler(details)
    }
}

private actor ProfileFixtureGate {
    private var isOpen = false
    private var waiters: [CheckedContinuation<Void, Never>] = []

    func wait() async {
        guard !isOpen else { return }
        await withCheckedContinuation { waiters.append($0) }
    }

    func release() {
        isOpen = true
        let pending = waiters
        waiters.removeAll()
        for waiter in pending { waiter.resume() }
    }
}

private final class ProfileFixtureAccountManager: AccountManagerProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var current: AccountData
    private var replacementAfterRead: AccountData?
    private var reads = 0

    init(_ account: AccountData) { current = account }

    var account: AccountData {
        get {
            withLock {
                reads += 1
                let result = current
                if let replacementAfterRead {
                    current = replacementAfterRead
                    self.replacementAfterRead = nil
                }
                return result
            }
        }
        set { withLock { current = newValue } }
    }

    // ProfileStorage reads the original synchronous account snapshot; it does
    // not subscribe to this publisher. No alternate account service is built.
    var accountPublisher: AnyPublisher<AccountData, Never> {
        Just(withLock { current }).eraseToAnyPublisher()
    }

    var readCount: Int { withLock { reads } }

    func replaceAfterNextRead(with value: AccountData) {
        withLock { replacementAfterRead = value }
    }

    private func withLock<T>(_ body: () -> T) -> T {
        lock.lock()
        defer { lock.unlock() }
        return body()
    }
}

private final class ProfileFixtureRecorder: @unchecked Sendable {
    private let lock = NSLock()
    private var recorded: [Profile] = []

    var values: [Profile] {
        lock.lock()
        defer { lock.unlock() }
        return recorded
    }

    func append(_ value: Profile) {
        lock.lock()
        recorded.append(value)
        lock.unlock()
    }
}
