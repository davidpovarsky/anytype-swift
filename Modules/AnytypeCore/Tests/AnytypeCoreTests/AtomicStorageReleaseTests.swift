import XCTest
import Foundation
import Dispatch
import Darwin
import AnytypeCore

final class AtomicStorageReleaseTests: XCTestCase {
    func testSequentialSettersReleaseEachReplacedReferenceAfterUnlock() {
        let storage = AtomicStorage<ASRProbe?>(nil)
        let witness = ASRReleaseWitness { asrOptionalIDs(storage) }
        asrInstallOptional(storage, id: 1, witness: witness)
        witness.perform("first") {
            asrInstallOptional(storage, id: 2, witness: witness)
        }
        guard drain(witness, retaining: [storage]) else { return }
        witness.perform("second") { storage.value = ASRProbe(id: 3) }
        guard finish(witness, expected: [1: [2], 2: [3]],
                     origins: [1: "first", 2: "second"], retaining: [storage]) else { return }
        XCTAssertEqual(asrOptionalIDs(storage), [3])
        let events = witness.snapshot().events
        assertBefore("operation.return.first", "operation.start.second", in: events)
    }

    func testNilSetterReleasesTheLastOptionalReferenceAfterUnlock() {
        let storage = AtomicStorage<ASRProbe?>(nil)
        let witness = ASRReleaseWitness { asrOptionalIDs(storage) }
        asrInstallOptional(storage, id: 1, witness: witness)
        witness.perform("setter") { storage.value = nil }
        guard finish(witness, expected: [1: []], origins: [1: "setter"],
                     retaining: [storage]) else { return }
        XCTAssertEqual(asrOptionalIDs(storage), [])
    }

    func testNonoptionalReferenceSetterPermitsReentryDuringDeinit() {
        let storage = AtomicStorage(ASRProbe(id: 0))
        let witness = ASRReleaseWitness { asrRequiredIDs(storage) }
        asrInstallRequired(storage, id: 1, witness: witness)
        witness.perform("setter") { storage.value = ASRProbe(id: 2) }
        guard finish(witness, expected: [1: [2]], origins: [1: "setter"],
                     retaining: [storage]) else { return }
        XCTAssertEqual(asrRequiredIDs(storage), [2])
    }

    func testReferenceInsideAValueIsReleasedAfterUnlock() {
        let storage = AtomicStorage<ASREnvelope?>(nil)
        let witness = ASRReleaseWitness { asrEnvelopeIDsUsingAccess(storage) }
        asrInstallEnvelope(storage, id: 1, witness: witness)
        witness.perform("setter") {
            storage.value = ASREnvelope(tag: 2, probe: ASRProbe(id: 2))
        }
        guard finish(witness, expected: [1: [2, 2]], origins: [1: "setter"],
                     retaining: [storage]) else { return }
        XCTAssertEqual(asrEnvelopeIDs(storage), [2, 2])
    }

    func testEveryReferenceInAReplacedArrayCanObserveTheNewOrderedValue() {
        let storage = AtomicStorage<[ASRProbe]>([])
        let witness = ASRReleaseWitness { asrArrayIDs(storage) }
        asrInstallArray(storage, ids: [1, 2, 3], witness: witness)
        witness.perform("setter") {
            storage.value = [ASRProbe(id: 5), ASRProbe(id: 4)]
        }
        guard finish(witness, expected: [1: [5, 4], 2: [5, 4], 3: [5, 4]],
                     origins: [1: "setter", 2: "setter", 3: "setter"],
                     retaining: [storage]) else { return }
        XCTAssertEqual(asrArrayIDs(storage), [5, 4])
        // Element destruction order is not part of Array's contract.
    }

    func testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt() {
        let storage = AtomicStorage<ASRProbe?>(nil)
        let witness = ASRReleaseWitness { asrOptionalIDs(storage) }
        asrInstallOptional(storage, id: 1, witness: witness)
        let snapshot = asrCaptureSnapshot(storage)
        witness.perform("setter") { storage.value = ASRProbe(id: 2) }
        guard drain(witness, retaining: [storage, snapshot]) else { return }
        XCTAssertTrue(witness.snapshot().releases.isEmpty,
                      "The original getter's external snapshot still owns the old reference.")
        XCTAssertEqual(snapshot.ids(), [1])
        XCTAssertEqual(asrOptionalIDs(storage), [2])
        witness.perform("externalRelease") { snapshot.clear() }
        guard finish(witness, expected: [1: [2]], origins: [1: "externalRelease"],
                     retaining: [storage, snapshot]) else { return }
        XCTAssertEqual(snapshot.ids(), [])
        assertBefore("operation.return.setter", "deinit.enter.1",
                     in: witness.snapshot().events)
    }

    func testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval() {
        let storage = AtomicStorage<ASRProbe?>(nil)
        let witness = ASRReleaseWitness { asrOptionalIDs(storage) }
        asrInstallOptional(storage, id: 1, witness: witness)
        witness.perform("sameInstance") { asrAssignSameInstance(storage) }
        guard drain(witness, retaining: [storage]) else { return }
        XCTAssertTrue(witness.snapshot().releases.isEmpty)
        XCTAssertEqual(asrOptionalIDs(storage), [1])
        witness.perform("remove") { storage.value = nil }
        guard finish(witness, expected: [1: []], origins: [1: "remove"],
                     retaining: [storage]) else { return }
        XCTAssertEqual(asrOptionalIDs(storage), [])
        assertBefore("operation.return.sameInstance", "deinit.enter.1",
                     in: witness.snapshot().events)
    }

    func testDeinitCanCompleteAnotherOriginalSetterBeforeTheFirstSetterReturns() {
        let storage = AtomicStorage<ASRProbe?>(nil)
        let witness = ASRReleaseWitness {
            let before = asrOptionalIDs(storage)
            storage.value = ASRProbe(id: 3)
            return before + asrOptionalIDs(storage)
        }
        asrInstallOptional(storage, id: 1, witness: witness)
        witness.perform("setter") { storage.value = ASRProbe(id: 2) }
        guard finish(witness, expected: [1: [2, 3]], origins: [1: "setter"],
                     retaining: [storage]) else { return }
        XCTAssertEqual(asrOptionalIDs(storage), [3],
                       "The real reentrant setter writes the stored value; no copied storage is used.")
    }

    func testOriginalAccessKeepsItsMutationAndReturnValueSerializedWithTheSetter() {
        let storage = AtomicStorage(7)
        let workers = ASRWorkers()
        let log = ASRControlLog()
        let accessEntered = DispatchSemaphore(value: 0)
        let allowAccessReturn = DispatchSemaphore(value: 0)
        let setterEntered = DispatchSemaphore(value: 0)
        let setterReturned = DispatchSemaphore(value: 0)
        workers.start("ASR.access") {
            let result = storage.access { value -> Int in
                let before = value
                value = 14
                log.event("access.inside")
                accessEntered.signal()
                if allowAccessReturn.wait(timeout: .now() + .seconds(3)) != .success {
                    log.fail("The test did not release the original access closure in time.")
                }
                return before
            }
            log.result(result)
            log.event("access.return")
        }
        let accessStarted = accessEntered.wait(timeout: .now() + .seconds(3)) == .success
        XCTAssertTrue(accessStarted)
        guard accessStarted else {
            allowAccessReturn.signal()
            let result = workers.drain()
            attach(["kind": "access-entry-failure", "drain": result.json, "log": log.json])
            if !result.complete { ASRRetainedIncomplete.shared.hold([storage, workers, log]) }
            return
        }
        workers.start("ASR.contendingSetter") {
            log.event("setter.aboutToCall")
            setterEntered.signal()
            storage.value = 99
            log.event("setter.return")
            setterReturned.signal()
        }
        let setterStarted = setterEntered.wait(timeout: .now() + .seconds(3)) == .success
        let returnedDuringHeldAccess = setterReturned.wait(timeout: .now() + .milliseconds(100)) == .success
        // This is a bounded nonreturn observation, not a proof about all schedules.
        allowAccessReturn.signal()
        let result = workers.drain()
        attach(["kind": "original-access-order", "accessStarted": accessStarted,
                "setterStarted": setterStarted,
                "setterReturnedDuringHeldAccess": returnedDuringHeldAccess,
                "drain": result.json, "log": log.json])
        XCTAssertTrue(setterStarted)
        XCTAssertFalse(returnedDuringHeldAccess)
        XCTAssertTrue(result.complete, "Every owned Thread must finish before the next storage read.")
        guard result.complete else {
            ASRRetainedIncomplete.shared.hold([storage, workers, log])
            return
        }
        XCTAssertEqual(log.snapshot().errors, [])
        XCTAssertEqual(log.snapshot().results, [7])
        XCTAssertEqual(storage.value, 99)
        assertBefore("access.inside", "setter.return", in: log.snapshot().events)
        XCTAssertEqual(storage.access { value in value += 1; return value }, 100)
        XCTAssertEqual(storage.value, 100)
    }

    func testConcurrentOriginalSetGetAndAccessKeepWholeValuesAndReleaseEveryReference() {
        let storage = AtomicStorage<ASREnvelope?>(nil)
        let workers = ASRWorkers()
        let log = ASRConcurrentLog()
        let ready = DispatchSemaphore(value: 0)
        let start = DispatchSemaphore(value: 0)
        for worker in 0..<4 {
            workers.start("ASR.concurrent.\(worker)") {
                log.started(worker: worker, threadID: asrThreadID())
                ready.signal()
                guard start.wait(timeout: .now() + .seconds(3)) == .success else {
                    log.fail("Concurrent worker \(worker) did not receive its start permit.")
                    return
                }
                asrConcurrentWork(worker: worker, storage: storage, log: log)
            }
        }
        var allEntered = true
        for _ in 0..<4 {
            if ready.wait(timeout: .now() + .seconds(3)) != .success { allEntered = false }
        }
        for _ in 0..<4 { start.signal() }
        let result = workers.drain()
        XCTAssertTrue(allEntered)
        XCTAssertTrue(result.complete, "Do not inspect or clear storage with unresolved workers.")
        guard result.complete else {
            attach(["kind": "concurrent-incomplete", "allEntered": allEntered,
                    "drain": result.json, "log": log.json])
            ASRRetainedIncomplete.shared.hold([storage, workers, log])
            return
        }
        // Every worker function has returned and every Thread isFinished.
        // The final stored reference is the only remaining possible owner.
        storage.value = nil
        let snapshot = log.snapshot()
        attach(["kind": "concurrent-original-API", "allEntered": allEntered,
                "drain": result.json, "log": log.json])
        XCTAssertEqual(snapshot.errors, [])
        XCTAssertEqual(snapshot.finishedWorkers.sorted(), [0, 1, 2, 3])
        XCTAssertEqual(snapshot.workerThreads.count, 4)
        XCTAssertEqual(Set(snapshot.workerThreads.values).count, 4)
        XCTAssertTrue(snapshot.workerThreads.values.allSatisfy { $0 > 0 })
        XCTAssertEqual(snapshot.reads, 96)
        XCTAssertEqual(snapshot.released.sorted(), Array(1...48),
                       "Every actually created probe must be destroyed exactly once after drain and clear.")
        XCTAssertEqual(asrEnvelopeIDs(storage), [])
    }

    private func drain(_ witness: ASRReleaseWitness, retaining objects: [AnyObject],
                       file: StaticString = #filePath, line: UInt = #line) -> Bool {
        let result = witness.drain()
        attach(["kind": "owned-thread-drain", "drain": result.json,
                "witness": witness.snapshot().json])
        XCTAssertTrue(result.complete, "A callback signal alone is not Thread completion.",
                      file: file, line: line)
        if !result.complete { ASRRetainedIncomplete.shared.hold(objects + [witness]) }
        return result.complete
    }

    private func finish(_ witness: ASRReleaseWitness, expected: [Int: [Int]],
                        origins: [Int: String], retaining objects: [AnyObject],
                        file: StaticString = #filePath, line: UInt = #line) -> Bool {
        let drained = drain(witness, retaining: objects, file: file, line: line)
        let snapshot = witness.snapshot()
        let expectedIDs = expected.keys.sorted()
        let completeMembership = snapshot.releases.map(\.id).sorted() == expectedIDs
            && snapshot.reads.map(\.id).sorted() == expectedIDs
        attach(["kind": "actual-deinit-reentry", "expected": expected.mapKeysToStrings(),
                "origins": origins.mapKeysToStrings(), "drained": drained,
                "membershipExact": completeMembership, "witness": snapshot.json])
        XCTAssertEqual(snapshot.releases.map(\.id).sorted(), expectedIDs, file: file, line: line)
        XCTAssertEqual(snapshot.reads.map(\.id).sorted(), expectedIDs, file: file, line: line)
        for release in snapshot.releases {
            XCTAssertTrue(release.readerEnteredInTime, "Reader body did not enter for \(release.id).",
                          file: file, line: line)
            XCTAssertTrue(release.readerReturnedBeforeDeinitEnd,
                          "Actual original storage reentry did not complete while deinit \(release.id) was active. A later drain does not erase this timeout.",
                          file: file, line: line)
            XCTAssertGreaterThan(release.threadID, 0, file: file, line: line)
            if let origin = origins[release.id] {
                XCTAssertEqual(Optional(release.threadID), snapshot.operationThreads[origin],
                               file: file, line: line)
                assertBefore("deinit.exit.\(release.id)", "operation.return.\(origin)",
                             in: snapshot.events, file: file, line: line)
            } else { XCTFail("Missing origin for actual deinit.", file: file, line: line) }
            assertBefore("read.return.\(release.id)", "deinit.exit.\(release.id)",
                         in: snapshot.events, file: file, line: line)
        }
        for read in snapshot.reads {
            XCTAssertEqual(Optional(read.ids), expected[read.id], file: file, line: line)
            XCTAssertGreaterThan(read.threadID, 0, file: file, line: line)
            if let release = snapshot.releases.first(where: { $0.id == read.id }) {
                XCTAssertNotEqual(read.threadID, release.threadID,
                                  "Reentry must run on a distinct real Thread.", file: file, line: line)
            }
        }
        if !drained || !completeMembership {
            ASRRetainedIncomplete.shared.hold(objects + [witness])
        }
        return drained && completeMembership
    }

    private func assertBefore(_ first: String, _ second: String, in events: [String],
                              file: StaticString = #filePath, line: UInt = #line) {
        guard let a = events.firstIndex(of: first), let b = events.firstIndex(of: second) else {
            XCTFail("Missing ordered events \(first), \(second): \(events)", file: file, line: line)
            return
        }
        XCTAssertLessThan(a, b, file: file, line: line)
    }

    private func attach(_ value: [String: Any]) {
        do {
            let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
            let attachment = XCTAttachment(string: String(decoding: data, as: UTF8.self))
            attachment.lifetime = .keepAlways
            add(attachment)
        } catch { XCTFail("Actual witness encoding failed: \(error)") }
    }
}

private final class ASRProbe: Sendable {
    let id: Int
    private let onRelease: (@Sendable (Int) -> Void)?
    init(id: Int, onRelease: (@Sendable (Int) -> Void)? = nil) {
        self.id = id
        self.onRelease = onRelease
    }
    deinit { onRelease?(id) }
}

private struct ASREnvelope: Sendable {
    let tag: Int
    let probe: ASRProbe
}

private struct ASRDrain {
    let groupCompleted: Bool
    let allThreadsFinished: Bool
    let names: [String]
    let unfinishedNames: [String]
    var complete: Bool { groupCompleted && allThreadsFinished }
    var json: [String: Any] {
        ["groupCompleted": groupCompleted, "allThreadsFinished": allThreadsFinished,
         "names": names, "unfinishedNames": unfinishedNames]
    }
}

private final class ASRWorkers: @unchecked Sendable {
    private let lock = NSLock()
    private let group = DispatchGroup()
    private var threads: [Thread] = []

    func start(_ name: String, work: @escaping @Sendable () -> Void) {
        group.enter()
        let thread = Thread { [self] in
            defer { group.leave() }
            work()
        }
        thread.name = name
        lock.lock()
        threads.append(thread)
        lock.unlock()
        thread.start()
    }

    private func snapshot() -> [Thread] {
        lock.lock()
        defer { lock.unlock() }
        return threads
    }

    func drain() -> ASRDrain {
        let deadline = DispatchTime.now() + .seconds(15)
        let completed = group.wait(timeout: deadline) == .success
        var observed = snapshot()
        while completed && !observed.allSatisfy(\.isFinished)
                && DispatchTime.now().uptimeNanoseconds < deadline.uptimeNanoseconds {
            Thread.sleep(forTimeInterval: 0.001)
            observed = snapshot()
        }
        let finished = observed.allSatisfy(\.isFinished)
        let result = ASRDrain(groupCompleted: completed, allThreadsFinished: finished,
                              names: observed.map { $0.name ?? "<unnamed>" },
                              unfinishedNames: observed.filter { !$0.isFinished }.map { $0.name ?? "<unnamed>" })
        if result.complete {
            lock.lock()
            let completedThreads = threads
            threads.removeAll()
            lock.unlock()
            withExtendedLifetime(completedThreads) {}
        }
        return result
    }
}

private final class ASRReleaseWitness: @unchecked Sendable {
    struct Release {
        let id: Int
        let readerEnteredInTime: Bool
        let readerReturnedBeforeDeinitEnd: Bool
        let threadID: UInt64
        var json: [String: Any] {
            ["id": id, "readerEnteredInTime": readerEnteredInTime,
             "readerReturnedBeforeDeinitEnd": readerReturnedBeforeDeinitEnd, "threadID": threadID]
        }
    }
    struct Read {
        let id: Int
        let ids: [Int]
        let threadID: UInt64
        var json: [String: Any] { ["id": id, "ids": ids, "threadID": threadID] }
    }
    struct Snapshot {
        let releases: [Release]
        let reads: [Read]
        let events: [String]
        let operationThreads: [String: UInt64]
        var json: [String: Any] {
            ["releases": releases.map(\.json), "reads": reads.map(\.json),
             "events": events, "operationThreads": operationThreads]
        }
    }
    private let lock = NSLock()
    private let workers = ASRWorkers()
    private let read: @Sendable () -> [Int]
    private var releases: [Release] = []
    private var reads: [Read] = []
    private var events: [String] = []
    private var operationThreads: [String: UInt64] = [:]

    init(read: @escaping @Sendable () -> [Int]) { self.read = read }

    func perform(_ label: String, operation: @escaping @Sendable () -> Void) {
        workers.start("ASR.operation.\(label)") { [self] in
            lock.lock()
            operationThreads[label] = asrThreadID()
            events.append("operation.start.\(label)")
            lock.unlock()
            operation()
            event("operation.return.\(label)")
        }
    }

    private func event(_ value: String) {
        lock.lock()
        events.append(value)
        lock.unlock()
    }

    func observe(_ id: Int) {
        let releaseThread = asrThreadID()
        let entered = DispatchSemaphore(value: 0)
        let returned = DispatchSemaphore(value: 0)
        event("deinit.enter.\(id)")
        workers.start("ASR.reader.\(id)") { [self] in
            let readerThread = asrThreadID()
            event("read.enter.\(id)")
            entered.signal()
            let ids = read()
            lock.lock()
            reads.append(.init(id: id, ids: ids, threadID: readerThread))
            events.append("read.return.\(id)")
            lock.unlock()
            returned.signal()
        }
        let started = entered.wait(timeout: .now() + .seconds(2)) == .success
        let completed = returned.wait(timeout: .now() + .seconds(2)) == .success
        // Record exactly what happened before deinit ends. A later successful
        // drain never replaces this immutable result or repairs a failing baseline.
        lock.lock()
        releases.append(.init(id: id, readerEnteredInTime: started,
                              readerReturnedBeforeDeinitEnd: completed, threadID: releaseThread))
        events.append("deinit.exit.\(id)")
        lock.unlock()
    }

    func drain() -> ASRDrain { workers.drain() }

    func snapshot() -> Snapshot {
        lock.lock()
        defer { lock.unlock() }
        return .init(releases: releases, reads: reads, events: events,
                     operationThreads: operationThreads)
    }
}

private final class ASRSnapshotOwner: @unchecked Sendable {
    // Created on the test thread; clear runs only after the setter Thread is
    // finished. The test reads this field again only after the clear Thread ends.
    private var value: ASRProbe?
    init(_ value: ASRProbe?) { self.value = value }
    func ids() -> [Int] { value.map { [$0.id] } ?? [] }
    @inline(never) func clear() { value = nil }
}

private final class ASRControlLog: @unchecked Sendable {
    private let lock = NSLock()
    private var errors: [String] = []
    private var results: [Int] = []
    private var events: [String] = []
    func fail(_ value: String) { lock.lock(); errors.append(value); lock.unlock() }
    func result(_ value: Int) { lock.lock(); results.append(value); lock.unlock() }
    func event(_ value: String) { lock.lock(); events.append(value); lock.unlock() }
    func snapshot() -> (errors: [String], results: [Int], events: [String]) {
        lock.lock()
        defer { lock.unlock() }
        return (errors, results, events)
    }
    var json: [String: Any] {
        let value = snapshot()
        return ["errors": value.errors, "results": value.results, "events": value.events]
    }
}

private final class ASRConcurrentLog: @unchecked Sendable {
    private let lock = NSLock()
    private var errors: [String] = []
    private var finishedWorkers: [Int] = []
    private var workerThreads: [Int: UInt64] = [:]
    private var released: [Int] = []
    private var reads = 0
    func fail(_ value: String) { lock.lock(); errors.append(value); lock.unlock() }
    func started(worker: Int, threadID: UInt64) {
        lock.lock(); workerThreads[worker] = threadID; lock.unlock()
    }
    func finished(_ worker: Int) { lock.lock(); finishedWorkers.append(worker); lock.unlock() }
    func release(_ id: Int) { lock.lock(); released.append(id); lock.unlock() }
    func read(_ ids: [Int]) {
        lock.lock()
        reads += 1
        if ids.count != 2 || ids[0] != ids[1] || !(1...48).contains(ids[0]) {
            errors.append("Observed an incomplete or mixed value: \(ids)")
        }
        lock.unlock()
    }
    func snapshot() -> (errors: [String], finishedWorkers: [Int], workerThreads: [Int: UInt64],
                        released: [Int], reads: Int) {
        lock.lock()
        defer { lock.unlock() }
        return (errors, finishedWorkers, workerThreads, released, reads)
    }
    var json: [String: Any] {
        let value = snapshot()
        return ["errors": value.errors, "finishedWorkers": value.finishedWorkers,
                "workerThreads": value.workerThreads.mapKeysToStrings(),
                "released": value.released, "reads": value.reads]
    }
}

private final class ASRRetainedIncomplete: @unchecked Sendable {
    static let shared = ASRRetainedIncomplete()
    private let lock = NSLock()
    private var objects: [AnyObject] = []
    func hold(_ values: [AnyObject]) {
        lock.lock()
        objects.append(contentsOf: values)
        lock.unlock()
    }
}

private extension Dictionary where Key == Int {
    func mapKeysToStrings() -> [String: Value] {
        Dictionary<String, Value>(uniqueKeysWithValues: map { (String($0.key), $0.value) })
    }
}

private func asrThreadID() -> UInt64 {
    var result: UInt64 = 0
    return pthread_threadid_np(nil, &result) == 0 ? result : 0
}

// These non-inlined scopes prevent an installation helper or a getter's local
// temporary from becoming an unintended external owner across the tested setter.
@inline(never)
private func asrInstallOptional(_ storage: AtomicStorage<ASRProbe?>, id: Int,
                                witness: ASRReleaseWitness) {
    storage.value = ASRProbe(id: id) { witness.observe($0) }
}

@inline(never)
private func asrInstallRequired(_ storage: AtomicStorage<ASRProbe>, id: Int,
                                witness: ASRReleaseWitness) {
    storage.value = ASRProbe(id: id) { witness.observe($0) }
}

@inline(never)
private func asrInstallEnvelope(_ storage: AtomicStorage<ASREnvelope?>, id: Int,
                                witness: ASRReleaseWitness) {
    storage.value = ASREnvelope(tag: id, probe: ASRProbe(id: id) { witness.observe($0) })
}

@inline(never)
private func asrInstallArray(_ storage: AtomicStorage<[ASRProbe]>, ids: [Int],
                            witness: ASRReleaseWitness) {
    storage.value = ids.map { id in ASRProbe(id: id) { witness.observe($0) } }
}

@inline(never)
private func asrOptionalIDs(_ storage: AtomicStorage<ASRProbe?>) -> [Int] {
    storage.value.map { [$0.id] } ?? []
}

@inline(never)
private func asrRequiredIDs(_ storage: AtomicStorage<ASRProbe>) -> [Int] {
    [storage.value.id]
}

@inline(never)
private func asrEnvelopeIDs(_ storage: AtomicStorage<ASREnvelope?>) -> [Int] {
    guard let value = storage.value else { return [] }
    return [value.tag, value.probe.id]
}

@inline(never)
private func asrEnvelopeIDsUsingAccess(_ storage: AtomicStorage<ASREnvelope?>) -> [Int] {
    storage.access { value in
        guard let value else { return [] }
        return [value.tag, value.probe.id]
    }
}

@inline(never)
private func asrArrayIDs(_ storage: AtomicStorage<[ASRProbe]>) -> [Int] {
    storage.value.map(\.id)
}

@inline(never)
private func asrCaptureSnapshot(_ storage: AtomicStorage<ASRProbe?>) -> ASRSnapshotOwner {
    ASRSnapshotOwner(storage.value)
}

@inline(never)
private func asrAssignSameInstance(_ storage: AtomicStorage<ASRProbe?>) {
    let same = storage.value
    storage.value = same
}

@inline(never)
private func asrConcurrentWork(worker: Int, storage: AtomicStorage<ASREnvelope?>,
                               log: ASRConcurrentLog) {
    defer { log.finished(worker) }
    for offset in 1...12 {
        let id = worker * 12 + offset
        storage.value = ASREnvelope(tag: id, probe: ASRProbe(id: id) { log.release($0) })
        log.read(asrEnvelopeIDs(storage))
        log.read(asrEnvelopeIDsUsingAccess(storage))
    }
}
