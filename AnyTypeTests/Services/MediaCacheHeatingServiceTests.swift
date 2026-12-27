import Foundation
import XCTest
import Services
import SwiftProtobuf

#if ORIGINAL_MEDIA_CACHE_HEATING_COMPONENT
@testable import OriginalMediaCacheHeatingComponent
#else
@testable import Anytype
#endif

@MainActor
final class MediaCacheHeatingServiceTests: XCTestCase {
    func testOriginalImageFilteringDeduplicatesAndRepeatedUpdateDoesNotScheduleAgain() async throws {
        try await withFixture { f in
            let a = f.id("image")
            let video = f.id("video")
            let unknown = f.id("unknown")
            let image = try f.details(a, layout: .image)
            let other = try f.details(video, layout: .video)
            let call = f.updateDetails([image, image, other, ObjectDetails(id: unknown)])
            try await f.join(call)
            try await f.join(try f.update([a]))
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [a])
            XCTAssertEqual(snapshot.entries(.schedule).map(\.id), [a])
            XCTAssertTrue(snapshot.entries(.cancel).isEmpty)
            XCTAssertTrue(snapshot.unexpectedCalls.isEmpty)
        }
    }

    func testLateOldScheduleSuccessIsCancelledWithoutCancellingNewDesiredImage() async throws {
        try await withFixture { f in
            let a = f.id("old"), b = f.id("new")
            await f.gate.hold(.schedule, a)
            let old = try f.update([a])
            try await f.entered(.schedule, a)
            let replacement = try f.update([b])
            try await f.admitted(replacement, desired: [b], baselineEntry: .init(.schedule, b))
            await f.gate.release(.schedule, a)
            try await f.join(old)
            try await f.join(replacement)
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [b])
            XCTAssertEqual(snapshot.entries(.cancel).map(\.id), [a])
            XCTAssertEqual(snapshot.completed(.schedule, a).count, 1)
            XCTAssertLessThanOrEqual(snapshot.maximumInFlight, 1)
        }
    }

    func testLateOldScheduleFailureCannotCancelNewDesiredImage() async throws {
        try await withFixture { f in
            let a = f.id("old-error"), b = f.id("new")
            await f.gate.hold(.schedule, a)
            await f.gate.fail(.schedule, a, occurrence: 1)
            let old = try f.update([a])
            try await f.entered(.schedule, a)
            let replacement = try f.update([b])
            try await f.admitted(replacement, desired: [b], baselineEntry: .init(.schedule, b))
            await f.gate.release(.schedule, a)
            try await f.join(old)
            try await f.join(replacement)
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [b])
            XCTAssertTrue(snapshot.entries(.cancel).isEmpty)
            XCTAssertEqual(snapshot.completed(.schedule, a).map(\.succeeded), [false])
            XCTAssertLessThanOrEqual(snapshot.maximumInFlight, 1)
        }
    }

    func testCancelAllAccountsForARealScheduleThatCompletesAfterItsAdmission() async throws {
        try await withFixture { f in
            let a = f.id("late-schedule")
            await f.gate.hold(.schedule, a)
            let old = try f.update([a])
            try await f.entered(.schedule, a)
            let clear = f.cancelAll()
            try await f.admitted(clear, desired: [], baselineEntry: nil)
            await f.gate.release(.schedule, a)
            try await f.join(old)
            try await f.join(clear)
            let snapshot = await f.gate.snapshot()
            XCTAssertTrue(snapshot.activeIDs.isEmpty)
            XCTAssertEqual(snapshot.entries(.cancel).map(\.id), [a])
            XCTAssertEqual(snapshot.completed(.schedule, a).map(\.succeeded), [true])
        }
    }

    func testSameIDBecomingDesiredDuringCancelAllIsRescheduledAfterOriginalCancel() async throws {
        try await withFixture { f in
            let x = f.id("same-id")
            try await f.join(try f.update([x]))
            await f.gate.hold(.cancel, x)
            let clear = f.cancelAll()
            try await f.entered(.cancel, x)
            let replacement = try f.update([x])
            try await f.admitted(replacement, desired: [x], baselineEntry: nil)
            await f.gate.release(.cancel, x)
            try await f.join(clear)
            try await f.join(replacement)
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [x])
            XCTAssertEqual(snapshot.entries(.schedule, x).count, 2)
            let cancelExit = try XCTUnwrap(snapshot.completed(.cancel, x).first)
            let replacementEntry = try XCTUnwrap(snapshot.entries(.schedule, x).last)
            XCTAssertGreaterThan(replacementEntry.sequence, cancelExit.sequence)
            XCTAssertLessThanOrEqual(snapshot.maximumInFlight, 1)
        }
    }

    func testSameIDReplacementDuringUpdateCancellationKeepsLatestDesiredSet() async throws {
        try await withFixture { f in
            let x = f.id("same-id"), b = f.id("intermediate")
            try await f.join(try f.update([x]))
            await f.gate.hold(.cancel, x)
            let intermediate = try f.update([b])
            try await f.entered(.cancel, x)
            let replacement = try f.update([x])
            try await f.admitted(replacement, desired: [x], baselineEntry: .init(.cancel, b))
            await f.gate.release(.cancel, x)
            try await f.join(intermediate)
            try await f.join(replacement)
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [x])
            XCTAssertEqual(snapshot.entries(.schedule, x).count, 2)
            XCTAssertEqual(snapshot.entries(.cancel, b).count, 1)
            let cancelExit = try XCTUnwrap(snapshot.completed(.cancel, x).first)
            let replacementEntry = try XCTUnwrap(snapshot.entries(.schedule, x).last)
            XCTAssertGreaterThan(replacementEntry.sequence, cancelExit.sequence)
            XCTAssertLessThanOrEqual(snapshot.maximumInFlight, 1)
        }
    }

    func testSupersededQueuedUpdateDoesNotDispatchItsStaleDesiredImage() async throws {
        try await withFixture { f in
            let a = f.id("held"), b = f.id("superseded"), c = f.id("latest")
            await f.gate.hold(.schedule, a)
            let first = try f.update([a])
            try await f.entered(.schedule, a)
            let middle = try f.update([b])
            try await f.admitted(middle, desired: [b], baselineEntry: .init(.schedule, b))
            let latest = try f.update([c])
            try await f.admitted(latest, desired: [c], baselineEntry: .init(.schedule, c))
            await f.gate.release(.schedule, a)
            try await f.join(first)
            try await f.join(middle)
            try await f.join(latest)
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [c])
            XCTAssertTrue(snapshot.entries(.schedule, b).isEmpty)
            XCTAssertEqual(snapshot.entries(.schedule, c).count, 1)
            XCTAssertEqual(snapshot.entries(.cancel).map(\.id), [a])
        }
    }

    func testPersistentScheduleErrorIsFiniteAndLaterExplicitUpdateCanRetry() async throws {
        try await withFixture { f in
            let a = f.id("persistent-error")
            await f.gate.fail(.schedule, a)
            try await f.join(try f.update([a]))
            var snapshot = await f.gate.snapshot()
            XCTAssertEqual(snapshot.entries(.schedule, a).count, 1)
            XCTAssertEqual(snapshot.inFlight, 0)
            XCTAssertTrue(snapshot.activeIDs.isEmpty)
            try await f.join(try f.update([a]))
            snapshot = await f.gate.snapshot()
            XCTAssertEqual(snapshot.entries(.schedule, a).count, 2)
            XCTAssertEqual(snapshot.completed(.schedule, a).map(\.succeeded), [false, false])
            XCTAssertEqual(snapshot.inFlight, 0)
            await f.gate.clearPersistentFailure(.schedule, a)
            try await f.join(try f.update([a]))
            snapshot = await f.gate.snapshot()
            XCTAssertEqual(snapshot.entries(.schedule, a).count, 3)
            XCTAssertEqual(Set(snapshot.activeIDs), [a])
        }
    }

    func testOriginalCancellationErrorBookkeepingAllowsSubsequentExplicitSchedule() async throws {
        try await withFixture { f in
            let a = f.id("cancel-error")
            try await f.join(try f.update([a]))
            await f.gate.fail(.cancel, a, occurrence: 1)
            try await f.join(f.cancelAll())
            try await f.join(try f.update([a]))
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(snapshot.completed(.cancel, a).map(\.succeeded), [false])
            XCTAssertEqual(snapshot.entries(.schedule, a).count, 2)
            XCTAssertEqual(Set(snapshot.activeIDs), [a])
            XCTAssertEqual(snapshot.inFlight, 0)
        }
    }

    func testIndependentOriginalServiceInstancesDoNotShareAnOperationPermit() async throws {
        try await withFixture { f in
            let a = f.id("first-instance"), b = f.id("second-instance")
            let second = MediaCacheHeatingService(fileService: f.gate)
            await f.gate.hold(.schedule, a)
            let firstCall = try f.update([a])
            try await f.entered(.schedule, a)
            let secondCall = try f.update([b], service: second)
            try await f.join(secondCall)
            var snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [b])
            XCTAssertEqual(snapshot.inFlight, 1)
            XCTAssertEqual(snapshot.maximumInFlight, 2)
            await f.gate.release(.schedule, a)
            try await f.join(firstCall)
            try await f.join(f.cancelAll())
            snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [b])
            XCTAssertEqual(snapshot.entries(.cancel).map(\.id), [a])
        }
    }

    func testAlreadyCancelledCurrentCallerReachesOriginalProtocolInItsOwnTaskContext() async throws {
        try await withFixture { f in
            let a = f.id("already-cancelled"), b = f.id("later")
            let start = f.startGate()
            let cancelled = try f.update([a], start: start)
            cancelled.task.cancel()
            await start.open()
            try await f.join(cancelled)
            let first = await f.gate.snapshot()
            XCTAssertEqual(first.entries(.schedule, a).map(\.taskCancelled), [true])
            XCTAssertEqual(first.completed(.schedule, a).map(\.taskCancelled), [true])
            try await f.join(try f.update([b]))
            let final = await f.gate.snapshot()
            XCTAssertEqual(Set(final.activeIDs), [b])
            XCTAssertEqual(final.entries(.schedule, b).map(\.taskCancelled), [false])
            XCTAssertEqual(final.inFlight, 0)
        }
    }

    func testCancelledQueuedCurrentCallerDoesNotLeakPermitOrLoseCancellationContext() async throws {
        try await withFixture { f in
            let a = f.id("held"), b = f.id("cancelled-current"), c = f.id("after")
            await f.gate.hold(.schedule, a)
            await f.gate.hold(.schedule, b)
            let first = try f.update([a])
            try await f.entered(.schedule, a)
            let queued = try f.update([b])
            try await f.admitted(queued, desired: [b], baselineEntry: .init(.schedule, b))
            queued.task.cancel()
            await f.gate.release(.schedule, a)
            await f.gate.release(.schedule, b)
            try await f.join(first)
            try await f.join(queued)
            let middle = await f.gate.snapshot()
            XCTAssertEqual(middle.completed(.schedule, b).map(\.taskCancelled), [true])
            try await f.join(try f.update([c]))
            let final = await f.gate.snapshot()
            XCTAssertEqual(Set(final.activeIDs), [c])
            XCTAssertEqual(final.entries(.schedule, c).map(\.taskCancelled), [false])
            XCTAssertEqual(final.inFlight, 0)
        }
    }

    func testCancelledStaleQueuedCallerRetiresWithoutBlockingLatestUpdate() async throws {
        try await withFixture { f in
            let a = f.id("held"), b = f.id("cancelled-stale"), c = f.id("latest")
            await f.gate.hold(.schedule, a)
            let first = try f.update([a])
            try await f.entered(.schedule, a)
            let stale = try f.update([b])
            try await f.admitted(stale, desired: [b], baselineEntry: .init(.schedule, b))
            stale.task.cancel()
            let latest = try f.update([c])
            try await f.admitted(latest, desired: [c], baselineEntry: .init(.schedule, c))
            await f.gate.release(.schedule, a)
            try await f.join(first)
            try await f.join(stale)
            try await f.join(latest)
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [c])
            XCTAssertTrue(snapshot.entries(.schedule, b).isEmpty)
            XCTAssertEqual(snapshot.entries(.schedule, c).map(\.taskCancelled), [false])
            XCTAssertEqual(snapshot.inFlight, 0)
        }
    }

    func testManyExplicitUpdatesDrainAndPreserveLastActualDesiredImage() async throws {
        try await withFixture { f in
            let initial = f.id("initial")
            await f.gate.hold(.schedule, initial)
            let first = try f.update([initial])
            try await f.entered(.schedule, initial)
            var updates: [MediaHeatingCall] = []
            for index in 0..<32 {
                let id = f.id("update-\(index)")
                let call = try f.update([id])
                updates.append(call)
                try await f.admitted(call, desired: [id], baselineEntry: .init(.schedule, id))
            }
            await f.gate.release(.schedule, initial)
            try await f.join(first)
            for call in updates { try await f.join(call) }
            let snapshot = await f.gate.snapshot()
            XCTAssertEqual(Set(snapshot.activeIDs), [f.id("update-31")])
            XCTAssertEqual(snapshot.entries(.schedule).count, 2)
            XCTAssertEqual(snapshot.entries(.cancel).map(\.id), [initial])
            XCTAssertEqual(snapshot.inFlight, 0)
            XCTAssertEqual(snapshot.waitingOperations, 0)
        }
    }

    private func withFixture(_ body: (MediaHeatingFixture) async throws -> Void) async throws {
        let fixture = MediaHeatingFixture(test: self)
        MediaHeatingFixture.retained[fixture.owner] = fixture
        do {
            try await body(fixture)
            await fixture.finish()
        } catch {
            await fixture.finish()
            throw error
        }
    }
}

private enum MediaHeatingFixtureError: Error {
    case originalModelContract
    case unexpectedActorShape
    case timeout(String)
    case plannedFailure
    case unexpectedProtocolCall(String)
}

private enum MediaHeatingOperation: String, Codable, Sendable {
    case schedule, cancel
}

private struct MediaHeatingPair: Hashable, Sendable {
    let operation: MediaHeatingOperation
    let id: String
}

private struct MediaHeatingKey: Hashable, Sendable {
    let operation: MediaHeatingOperation
    let id: String
    let occurrence: Int

    init(_ operation: MediaHeatingOperation, _ id: String, occurrence: Int = 1) {
        self.operation = operation
        self.id = id
        self.occurrence = occurrence
    }
}

private struct MediaHeatingEvent: Codable, Sendable {
    let sequence: Int
    let operation: MediaHeatingOperation
    let id: String
    let occurrence: Int
    let phase: String
    let taskCancelled: Bool
    let succeeded: Bool?
    let inFlight: Int
}

private struct MediaHeatingSnapshot: Codable, Sendable {
    let events: [MediaHeatingEvent]
    let activeIDs: [String]
    let inFlight: Int
    let waitingOperations: Int
    let maximumInFlight: Int
    let unexpectedCalls: [String]

    func entries(_ operation: MediaHeatingOperation, _ id: String? = nil) -> [MediaHeatingEvent] {
        events.filter { $0.phase == "entry" && $0.operation == operation && (id == nil || $0.id == id) }
    }

    func completed(_ operation: MediaHeatingOperation, _ id: String) -> [MediaHeatingEvent] {
        events.filter { $0.phase == "return" && $0.operation == operation && $0.id == id }
    }
}

// This is the unchanged original protocol boundary. Its deterministic effects
// are unit-test observations, never an assertion that middleware accepted RPCs.
private actor MediaHeatingFileService: FileServiceProtocol {
    private var counts: [MediaHeatingPair: Int] = [:]
    private var held = Set<MediaHeatingKey>()
    private var released = Set<MediaHeatingKey>()
    private var failures = Set<MediaHeatingKey>()
    private var persistentFailures = Set<MediaHeatingPair>()
    private var continuations: [MediaHeatingKey: CheckedContinuation<Void, Never>] = [:]
    private var allOpen = false
    private var events: [MediaHeatingEvent] = []
    private var activeIDs = Set<String>()
    private var inFlight = 0
    private var maximumInFlight = 0
    private var unexpectedCalls: [String] = []

    func hold(_ operation: MediaHeatingOperation, _ id: String, occurrence: Int = 1) {
        held.insert(.init(operation, id, occurrence: occurrence))
    }

    func fail(_ operation: MediaHeatingOperation, _ id: String, occurrence: Int? = nil) {
        if let occurrence {
            failures.insert(.init(operation, id, occurrence: occurrence))
        } else {
            persistentFailures.insert(.init(operation: operation, id: id))
        }
    }

    func clearPersistentFailure(_ operation: MediaHeatingOperation, _ id: String) {
        persistentFailures.remove(.init(operation: operation, id: id))
    }

    func release(_ operation: MediaHeatingOperation, _ id: String, occurrence: Int = 1) {
        let key = MediaHeatingKey(operation, id, occurrence: occurrence)
        released.insert(key)
        continuations.removeValue(forKey: key)?.resume()
    }

    func openAll() {
        allOpen = true
        let current = Array(continuations.values)
        continuations.removeAll()
        for continuation in current { continuation.resume() }
    }

    func snapshot() -> MediaHeatingSnapshot {
        .init(events: events, activeIDs: activeIDs.sorted(), inFlight: inFlight,
              waitingOperations: continuations.count, maximumInFlight: maximumInFlight,
              unexpectedCalls: unexpectedCalls)
    }

    private func perform(_ operation: MediaHeatingOperation, _ id: String) async throws {
        let pair = MediaHeatingPair(operation: operation, id: id)
        let occurrence = counts[pair, default: 0] + 1
        counts[pair] = occurrence
        let key = MediaHeatingKey(operation, id, occurrence: occurrence)
        let shouldFail = failures.contains(key) || persistentFailures.contains(pair)
        inFlight += 1
        maximumInFlight = max(maximumInFlight, inFlight)
        events.append(.init(sequence: events.count, operation: operation, id: id,
                            occurrence: occurrence, phase: "entry",
                            taskCancelled: Task.isCancelled, succeeded: nil, inFlight: inFlight))
        if held.contains(key) && !released.contains(key) && !allOpen {
            await withCheckedContinuation { continuation in
                precondition(continuations[key] == nil)
                continuations[key] = continuation
            }
        }
        if !shouldFail {
            switch operation {
            case .schedule: activeIDs.insert(id)
            case .cancel: activeIDs.remove(id)
            }
        }
        inFlight -= 1
        events.append(.init(sequence: events.count, operation: operation, id: id,
                            occurrence: occurrence, phase: "return",
                            taskCancelled: Task.isCancelled, succeeded: !shouldFail, inFlight: inFlight))
        if shouldFail { throw MediaHeatingFixtureError.plannedFailure }
    }

    func scheduleCacheDownload(fileObjectId: String) async throws {
        try await perform(.schedule, fileObjectId)
    }

    func cancelCacheDownload(fileObjectId: String) async throws {
        try await perform(.cancel, fileObjectId)
    }

    private func unsupported(_ name: String) -> MediaHeatingFixtureError {
        unexpectedCalls.append(name)
        return .unexpectedProtocolCall(name)
    }

    func uploadFileBlock(path: String, contextID: String, blockID: String) async throws {
        throw unsupported("uploadFileBlock")
    }
    func uploadFileObject(path: String, spaceId: String, origin: ObjectOrigin,
                          createdInContext: String, createdInContextRef: String) async throws -> FileDetails {
        throw unsupported("uploadFileObject")
    }
    func preloadFileObject(path: String, spaceId: String, origin: ObjectOrigin,
                           createdInContext: String, createdInContextRef: String) async throws -> String {
        throw unsupported("preloadFileObject")
    }
    func uploadPreloadedFileObject(fileId: String, spaceId: String, origin: ObjectOrigin,
                                  createdInContext: String, createdInContextRef: String) async throws -> FileDetails {
        throw unsupported("uploadPreloadedFileObject")
    }
    func discardPreloadFile(fileId: String, spaceId: String) async throws {
        throw unsupported("discardPreloadFile")
    }
    func clearCache() async throws { throw unsupported("clearCache") }
    func nodeUsage() async throws -> NodeUsageInfo { throw unsupported("nodeUsage") }
    func setAutoDownload(enabled: Bool, wifiOnly: Bool) async throws {
        throw unsupported("setAutoDownload")
    }
    func setAutoDownloadSizeLimit(mebibytes: Int64) async throws {
        throw unsupported("setAutoDownloadSizeLimit")
    }
}

private actor MediaHeatingStartGate {
    private var opened = false
    private var waiter: CheckedContinuation<Void, Never>?

    func wait() async {
        if opened { return }
        await withCheckedContinuation { continuation in
            precondition(waiter == nil)
            waiter = continuation
        }
    }

    func open() {
        opened = true
        let current = waiter
        waiter = nil
        current?.resume()
    }
}

@MainActor
private final class MediaHeatingCall {
    var task: Task<Void, Never>!
    var completed = false
}

@MainActor
private final class MediaHeatingJoin {
    var task: Task<Void, Never>!
    var completed = false
}

private struct MediaHeatingAdmission: Sendable {
    let originalBaseline: Bool
    let desired: Set<String>
    let revision: UInt64
    let inProgress: Bool
    let waiters: Int
}

// Actor isolation makes this read-only snapshot safe. It observes admission
// only, never decides which operations should succeed or supplies expected data.
// Both exact known source layouts fail closed if their stored shape changes.
private extension MediaCacheHeatingService {
    func mediaFixtureAdmission() throws -> MediaHeatingAdmission {
        var fields: [String: Any] = [:]
        for child in Mirror(reflecting: self).children {
            guard let label = child.label, fields[label] == nil else {
                throw MediaHeatingFixtureError.unexpectedActorShape
            }
            // Swift can reflect the actor runtime's storage alongside the service fields.
            if label == "$defaultActor" { continue }
            fields[label] = child.value
        }
        guard fields["scheduledDownloads"] is Set<String> else {
            throw MediaHeatingFixtureError.unexpectedActorShape
        }
        if Set(fields.keys) == ["fileService", "scheduledDownloads"] {
            return .init(originalBaseline: true, desired: [], revision: 0, inProgress: false, waiters: 0)
        }
        guard Set(fields.keys) == ["fileService", "scheduledDownloads", "desiredDownloads",
                                  "updateRevision", "reconciliationInProgress", "reconciliationWaiters"],
              let desired = fields["desiredDownloads"] as? Set<String>,
              let revision = fields["updateRevision"] as? UInt64,
              let inProgress = fields["reconciliationInProgress"] as? Bool,
              let waiters = fields["reconciliationWaiters"] as? [CheckedContinuation<Void, Never>] else {
            throw MediaHeatingFixtureError.unexpectedActorShape
        }
        return .init(originalBaseline: false, desired: desired, revision: revision,
                     inProgress: inProgress, waiters: waiters.count)
    }
}

@MainActor
private final class MediaHeatingFixture {
    static var retained: [UUID: MediaHeatingFixture] = [:]
    let owner = UUID()
    let test: XCTestCase
    let gate: MediaHeatingFileService
    let service: MediaCacheHeatingService
    private var calls: [MediaHeatingCall] = []
    private var joins: [MediaHeatingJoin] = []
    private var starts: [MediaHeatingStartGate] = []
    private var admissionRecords: [[String: String]] = []

    init(test: XCTestCase) {
        let gate = MediaHeatingFileService()
        self.test = test
        self.gate = gate
        self.service = MediaCacheHeatingService(fileService: gate)
    }

    func id(_ suffix: String) -> String { "media-fixture-\(owner.uuidString)-\(suffix)" }

    func details(_ id: String, layout: DetailsLayout) throws -> ObjectDetails {
        var value = Google_Protobuf_Value()
        value.numberValue = Double(layout.rawValue)
        let result = ObjectDetails(id: id, values: [BundledPropertyKey.resolvedLayout.rawValue: value])
        guard result.id == id, result.resolvedLayoutValue == layout else {
            throw MediaHeatingFixtureError.originalModelContract
        }
        return result
    }

    func startGate() -> MediaHeatingStartGate {
        let gate = MediaHeatingStartGate()
        starts.append(gate)
        return gate
    }

    func update(_ ids: [String], service: MediaCacheHeatingService? = nil,
                start: MediaHeatingStartGate? = nil) throws -> MediaHeatingCall {
        updateDetails(try ids.map { try details($0, layout: .image) }, service: service, start: start)
    }

    func updateDetails(_ details: [ObjectDetails], service: MediaCacheHeatingService? = nil,
                       start: MediaHeatingStartGate? = nil) -> MediaHeatingCall {
        let target = service ?? self.service
        return launch {
            if let start { await start.wait() }
            await target.updateVisibleMedia(attachmentDetails: details)
        }
    }

    func cancelAll() -> MediaHeatingCall {
        let target = service
        return launch { await target.cancelAll() }
    }

    private func launch(_ operation: @escaping @Sendable () async -> Void) -> MediaHeatingCall {
        let call = MediaHeatingCall()
        call.task = Task {
            await operation()
            call.completed = true
        }
        calls.append(call)
        return call
    }

    func join(_ call: MediaHeatingCall) async throws {
        let observed = MediaHeatingJoin()
        let expectation = XCTestExpectation(description: "actual original caller Task.value returned")
        observed.task = Task {
            await call.task.value
            observed.completed = true
            expectation.fulfill()
        }
        joins.append(observed)
        await test.fulfillment(of: [expectation], timeout: 4)
        guard observed.completed else {
            throw MediaHeatingFixtureError.timeout("actual caller Task.value")
        }
        await observed.task.value
    }

    private func eventually(_ label: String, _ predicate: () async throws -> Bool) async throws {
        let deadline = ContinuousClock.now.advanced(by: .seconds(4))
        while ContinuousClock.now < deadline {
            if try await predicate() { return }
            try await Task.sleep(nanoseconds: 1_000_000)
        }
        XCTFail("Timed out observing \(label)")
        throw MediaHeatingFixtureError.timeout(label)
    }

    func entered(_ operation: MediaHeatingOperation, _ id: String, occurrence: Int = 1) async throws {
        try await eventually("actual protocol entry") {
            let snapshot = await self.gate.snapshot()
            return snapshot.entries(operation, id).contains { $0.occurrence == occurrence }
        }
    }

    func admitted(_ call: MediaHeatingCall, desired: Set<String>,
                  baselineEntry: MediaHeatingKey?) async throws {
        try await eventually("actual replacement admission") {
            let witness = try await self.service.mediaFixtureAdmission()
            let observed: Bool
            if witness.originalBaseline {
                let snapshot = await self.gate.snapshot()
                observed = call.completed || baselineEntry.map { key in
                    snapshot.entries(key.operation, key.id).contains { $0.occurrence == key.occurrence }
                } == true
            } else {
                observed = call.completed || (witness.desired == desired && witness.inProgress && witness.waiters > 0)
            }
            if observed {
                self.admissionRecords.append([
                    "sourceShape": witness.originalBaseline ? "original-seam-only" : "candidate-permit",
                    "revision": String(witness.revision),
                    "waitingCallers": String(witness.waiters),
                    "desired": witness.desired.sorted().joined(separator: "\n"),
                    "purpose": "release external gate only; expected protocol results are independent"
                ])
            }
            return observed
        }
    }

    func finish() async {
        await gate.openAll()
        for start in starts { await start.open() }
        let drain = MediaHeatingJoin()
        let expectation = XCTestExpectation(description: "all actual callers and Task.value observers returned")
        let capturedCalls = calls
        let capturedJoins = joins
        drain.task = Task {
            for call in capturedCalls { await call.task.value }
            for observer in capturedJoins { await observer.task.value }
            drain.completed = true
            expectation.fulfill()
        }
        joins.append(drain)
        await test.fulfillment(of: [expectation], timeout: 5)
        if drain.completed { await drain.task.value }
        let snapshot = await gate.snapshot()
        let complete = drain.completed && snapshot.inFlight == 0 && snapshot.waitingOperations == 0
        var evidenceCaptured = false
        do {
            let eventData = try JSONEncoder().encode(snapshot)
            let eventObject = try JSONSerialization.jsonObject(with: eventData)
            let value: [String: Any] = [
                "owner": owner.uuidString,
                "scope": "actual original service/protocol unit boundary; not middleware RPC or App acceptance",
                "allActualTasksAndObserversReturned": drain.completed,
                "allActualOperationsDrained": complete,
                "callerCount": calls.count,
                "admissionObservations": admissionRecords,
                "protocolObservations": eventObject
            ]
            let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys, .prettyPrinted])
            let attachment = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
            attachment.name = "original-media-cache-heating-\(owner.uuidString)-events.json"
            attachment.lifetime = .keepAlways
            test.add(attachment)
            evidenceCaptured = true
        } catch {
            XCTFail("Could not retain actual protocol observations: \(error)")
        }
        XCTAssertTrue(snapshot.unexpectedCalls.isEmpty, "Unexpected original protocol entry")
        XCTAssertTrue(complete, "Incomplete original task/operation drain; fixture retained")
        if complete && evidenceCaptured { Self.retained.removeValue(forKey: owner) }
    }
}
