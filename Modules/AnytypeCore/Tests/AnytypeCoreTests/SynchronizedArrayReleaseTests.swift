import XCTest
import Foundation
import Dispatch
import AnytypeCore

final class SynchronizedArrayReleaseTests: XCTestCase {
    func testReplacementValueCanReadTheReplacementDuringDeinit() {
        let storage = SynchronizedArray<ReleaseProbe>()
        let witness = ReleaseWitness()
        installValue(in: storage, label: "old", witness: witness) {
            storage[0].label
        }
        storage[0] = ReleaseProbe(label: "new")
        guard finish(witness, expected: ["old": "new"], retaining: [storage]) else { return }
        XCTAssertEqual(storage.array.map(\.label), ["new"])
    }

    func testReplacementRetainsReferenceInsideOriginalValueType() {
        let storage = SynchronizedArray<ValueBox>()
        let witness = ReleaseWitness()
        installBox(in: storage, label: "old-box", witness: witness)
        storage[0] = ValueBox(probe: ReleaseProbe(label: "new-box"))
        guard finish(witness, expected: ["old-box": "new-box"], retaining: [storage]) else { return }
        XCTAssertEqual(storage[0].probe.label, "new-box")
    }

    func testRemoveAllValuesCanReadTheEmptyOriginalArrayDuringDeinit() {
        let storage = SynchronizedArray<ReleaseProbe>()
        let witness = ReleaseWitness()
        for index in 0..<3 {
            installValue(in: storage, label: "value-\(index)", witness: witness) {
                String(storage.count)
            }
        }
        storage.removeAll()
        guard finish(witness, expected: ["value-0": "0", "value-1": "0", "value-2": "0"],
                     retaining: [storage]) else { return }
        XCTAssertTrue(storage.array.isEmpty)
    }

    func testPredicateRemovalReleasesOnlySelectedValuesAfterFinalOrderedState() {
        let storage = SynchronizedArray<ReleaseProbe>()
        let witness = ReleaseWitness()
        for label in ["a", "b", "c", "d"] {
            if label == "b" || label == "d" {
                installValue(in: storage, label: label, witness: witness) {
                    storage.array.map(\.label).joined(separator: ",")
                }
            } else {
                storage.append(ReleaseProbe(label: label))
            }
        }
        var visited: [String] = []
        storage.removeAll { value in
            visited.append(value.label)
            return value.label == "b" || value.label == "d"
        }
        guard finish(witness, expected: ["b": "a,c", "d": "a,c"], retaining: [storage]) else { return }
        XCTAssertEqual(visited, ["a", "b", "c", "d"])
        XCTAssertEqual(storage.array.map(\.label), ["a", "c"])
    }

    func testEmptyAndAllMatchingPredicateRemovalPreserveNativeVisits() {
        let storage = SynchronizedArray<ReleaseProbe>()
        let witness = ReleaseWitness()
        var visits = 0
        storage.removeAll { _ in visits += 1; return true }
        storage.removeAll()
        XCTAssertEqual(visits, 0)
        XCTAssertTrue(witness.releaseRecords.isEmpty)
        for index in 0..<3 {
            installValue(in: storage, label: "all-\(index)", witness: witness) {
                String(storage.count)
            }
        }
        var visited: [String] = []
        storage.removeAll { value in visited.append(value.label); return true }
        guard finish(witness, expected: ["all-0": "0", "all-1": "0", "all-2": "0"],
                     retaining: [storage]) else { return }
        XCTAssertEqual(visited, ["all-0", "all-1", "all-2"])
        XCTAssertTrue(storage.array.isEmpty)
    }

    func testNoMatchingPredicateKeepsEveryValueUntilActualRemoval() {
        let storage = SynchronizedArray<ReleaseProbe>()
        let witness = ReleaseWitness()
        for label in ["keep-a", "keep-b"] {
            installValue(in: storage, label: label, witness: witness) {
                String(storage.count)
            }
        }
        var visited: [String] = []
        storage.removeAll { value in visited.append(value.label); return false }
        XCTAssertEqual(visited, ["keep-a", "keep-b"])
        XCTAssertEqual(storage.array.map(\.label), ["keep-a", "keep-b"])
        XCTAssertTrue(witness.releaseRecords.isEmpty, "Unselected original values remain owned by storage.")
        storage.removeAll()
        guard finish(witness, expected: ["keep-a": "0", "keep-b": "0"], retaining: [storage]) else { return }
        XCTAssertEqual(storage.count, 0)
    }

    func testAssigningTheSameReferenceDoesNotReleaseItEarly() {
        let storage = SynchronizedArray<ReleaseProbe>()
        let witness = ReleaseWitness()
        installValue(in: storage, label: "same", witness: witness) { String(storage.count) }
        let identity = ObjectIdentifier(storage[0])
        storage[0] = storage[0]
        XCTAssertEqual(ObjectIdentifier(storage[0]), identity)
        XCTAssertTrue(witness.releaseRecords.isEmpty)
        storage.removeAll()
        guard finish(witness, expected: ["same": "0"], retaining: [storage]) else { return }
        XCTAssertTrue(storage.array.isEmpty)
    }

    func testReturnedOriginalSnapshotKeepsRemovedValuesUntilExternalRelease() {
        let storage = SynchronizedArray<ReleaseProbe>()
        let witness = ReleaseWitness()
        installValue(in: storage, label: "snapshot-value", witness: witness) { String(storage.count) }
        var snapshot: [ReleaseProbe]? = storage.array
        storage.removeAll { _ in true }
        XCTAssertEqual(snapshot?.map(\.label), ["snapshot-value"])
        XCTAssertTrue(witness.releaseRecords.isEmpty, "The original returned array snapshot owns its value.")
        withExtendedLifetime(snapshot) {}
        snapshot = nil
        guard finish(witness, expected: ["snapshot-value": "0"], retaining: [storage]) else { return }
        XCTAssertEqual(storage.count, 0)
    }

    func testPredicateKeepsItsOriginalAtomicBoundaryAgainstARealReader() {
        let storage = SynchronizedArray(array: Array(0..<6))
        let queue = DispatchQueue(label: "SynchronizedArrayReleaseTests.atomic.\(UUID())", attributes: .concurrent)
        let group = DispatchGroup()
        let log = AtomicLog()
        let predicateEntered = DispatchSemaphore(value: 0)
        let releasePredicate = DispatchSemaphore(value: 0)
        let readerEntered = DispatchSemaphore(value: 0)
        let readerReturned = DispatchSemaphore(value: 0)
        group.enter()
        queue.async {
            defer { group.leave() }
            storage.removeAll { value in
                log.visit(value)
                if value == 0 {
                    predicateEntered.signal()
                    if releasePredicate.wait(timeout: .now() + .seconds(10)) != .success {
                        log.fail("held predicate gate timed out")
                    }
                }
                return value.isMultiple(of: 2)
            }
        }
        let predicateStarted = predicateEntered.wait(timeout: .now() + .seconds(3)) == .success
        group.enter()
        queue.async {
            defer { group.leave() }
            readerEntered.signal()
            log.read(storage.array)
            readerReturned.signal()
        }
        let readerStarted = readerEntered.wait(timeout: .now() + .seconds(3)) == .success
        // This is a bounded observation of an actual reader body while the
        // original predicate is held, not a claim about every scheduling interleaving.
        let returnedWhileHeld = readerReturned.wait(timeout: .now() + .milliseconds(100)) == .success
        releasePredicate.signal()
        let operationsDrained = group.wait(timeout: .now() + .seconds(10)) == .success
        let barrier = DispatchSemaphore(value: 0)
        queue.async(flags: .barrier) { barrier.signal() }
        let queueDrained = barrier.wait(timeout: .now() + .seconds(5)) == .success
        let complete = operationsDrained && queueDrained
        let state = log.snapshot()
        attach(["kind": "held-original-predicate-and-reader", "predicateEntered": predicateStarted,
                "readerEntered": readerStarted, "readerReturnedDuringHeldObservation": returnedWhileHeld,
                "operationsDrained": operationsDrained, "queueBarrierReached": queueDrained,
                "visits": state.visits, "reads": state.reads, "errors": state.errors,
                "unresolvedObjectsRetained": !complete])
        XCTAssertTrue(predicateStarted)
        XCTAssertTrue(readerStarted)
        XCTAssertFalse(returnedWhileHeld, "The real snapshot must not return while the original predicate is held.")
        XCTAssertTrue(operationsDrained)
        XCTAssertTrue(queueDrained)
        guard complete else {
            RetainedIncomplete.shared.hold([storage, queue, group, log, predicateEntered,
                                           releasePredicate, readerEntered, readerReturned, barrier])
            return
        }
        XCTAssertEqual(state.errors, [])
        XCTAssertEqual(state.visits, Array(0..<6))
        XCTAssertEqual(state.reads, [[1, 3, 5]])
        XCTAssertEqual(storage.array, [1, 3, 5])
    }

    func testConcurrentOriginalAppendsRemovalsAndSnapshotsDrainEveryOperation() {
        let storage = SynchronizedArray<Int>()
        let queue = DispatchQueue(label: "SynchronizedArrayReleaseTests.parallel.\(UUID())", attributes: .concurrent)
        let group = DispatchGroup()
        let log = ParallelLog()
        for worker in 0..<4 {
            group.enter()
            queue.async {
                defer { group.leave() }
                for index in 0..<64 { storage.append(worker * 64 + index) }
                storage.removeAll { value in value / 64 == worker && value.isMultiple(of: 2) }
                log.finishedWorker()
            }
        }
        group.enter()
        queue.async {
            defer { group.leave() }
            for _ in 0..<64 {
                if storage.array.contains(where: { !(0..<256).contains($0) }) {
                    log.fail("snapshot value outside original assigned set")
                }
            }
            log.finishedReader()
        }
        let operationsDrained = group.wait(timeout: .now() + .seconds(10)) == .success
        let barrier = DispatchSemaphore(value: 0)
        queue.async(flags: .barrier) { barrier.signal() }
        let queueDrained = barrier.wait(timeout: .now() + .seconds(5)) == .success
        let complete = operationsDrained && queueDrained
        let state = log.snapshot()
        attach(["kind": "parallel-original-array-operations", "operationsDrained": operationsDrained,
                "queueBarrierReached": queueDrained, "workers": state.workers,
                "readers": state.readers, "errors": state.errors,
                "unresolvedObjectsRetained": !complete])
        XCTAssertTrue(operationsDrained, "Every real worker and reader must leave its operation group.")
        XCTAssertTrue(queueDrained, "The barrier follows every preceding actual block return.")
        guard complete else {
            RetainedIncomplete.shared.hold([storage, queue, group, log, barrier])
            return
        }
        XCTAssertEqual(state.workers, 4)
        XCTAssertEqual(state.readers, 1)
        XCTAssertEqual(state.errors, [])
        XCTAssertEqual(storage.array.sorted(), (0..<256).filter { !$0.isMultiple(of: 2) })
        storage.removeAll()
        XCTAssertTrue(storage.array.isEmpty)
    }

    // The original array owns the probe after this helper returns; the tests
    // keep no external probe reference except the explicit native-snapshot case.
    private func installValue(in storage: SynchronizedArray<ReleaseProbe>, label: String,
                              witness: ReleaseWitness, read: @escaping @Sendable () -> String) {
        storage.append(ReleaseProbe(label: label) { witness.observeRelease(label: label, read: read) })
    }

    private func installBox(in storage: SynchronizedArray<ValueBox>, label: String, witness: ReleaseWitness) {
        storage.append(ValueBox(probe: ReleaseProbe(label: label) {
            witness.observeRelease(label: label) { storage[0].probe.label }
        }))
    }

    private func finish(_ witness: ReleaseWitness, expected: [String: String],
                        retaining objects: [AnyObject], file: StaticString = #filePath, line: UInt = #line) -> Bool {
        let drained = witness.drain()
        let records = witness.releaseRecords
        let reads = witness.readRecords
        let names = records.map(\.label).sorted()
        let completeMembership = names == expected.keys.sorted()
            && reads.map(\.label).sorted() == expected.keys.sorted()
        attach(["kind": "actual-deinit-reentrant-original-read",
                "readerOperationsAndQueueDrained": drained,
                "expected": expected, "releaseRecords": records.map(\.json),
                "readRecords": reads.map(\.json),
                "unresolvedObjectsRetained": !drained || !completeMembership])
        // These assertions report the original observation. There is no lock
        // reflection, forced unlock or cleanup that can turn a timeout into PASS.
        XCTAssertTrue(drained, "Join every actual reader and reach its queue barrier.", file: file, line: line)
        XCTAssertEqual(names, expected.keys.sorted(), file: file, line: line)
        XCTAssertEqual(reads.map(\.label).sorted(), expected.keys.sorted(), file: file, line: line)
        for record in records {
            XCTAssertTrue(record.readerStarted, "Reader did not enter for \(record.label).", file: file, line: line)
            XCTAssertTrue(record.readerReturnedBeforeDeinitFinished,
                          "Original array read could not finish during deinit of \(record.label).",
                          file: file, line: line)
        }
        for read in reads { XCTAssertEqual(Optional(read.value), expected[read.label], file: file, line: line) }
        if !drained || !completeMembership {
            RetainedIncomplete.shared.hold(objects + [witness])
        }
        return drained && completeMembership
    }

    private func attach(_ value: [String: Any]) {
        let text: String
        do {
            let bytes = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
            text = String(decoding: bytes, as: UTF8.self)
        } catch {
            text = "Witness encoding failed: \(error)"
            XCTFail(text)
        }
        let attachment = XCTAttachment(string: text)
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}

private final class ReleaseProbe: @unchecked Sendable {
    let label: String
    private let onRelease: (@Sendable () -> Void)?
    init(label: String, onRelease: (@Sendable () -> Void)? = nil) {
        self.label = label
        self.onRelease = onRelease
    }
    deinit { onRelease?() }
}

private final class ReleaseWitness: @unchecked Sendable {
    struct ReleaseRecord {
        let label: String
        let readerStarted: Bool
        let readerReturnedBeforeDeinitFinished: Bool
        var json: [String: Any] {
            ["label": label, "readerStarted": readerStarted,
             "readerReturnedBeforeDeinitFinished": readerReturnedBeforeDeinitFinished]
        }
    }
    struct ReadRecord {
        let label: String
        let value: String
        var json: [String: Any] { ["label": label, "value": value] }
    }
    private let lock = NSLock()
    private let queue = DispatchQueue(label: "SynchronizedArrayReleaseTests.reader.\(UUID())",
                                      attributes: .concurrent)
    private let readers = DispatchGroup()
    private var releases: [ReleaseRecord] = []
    private var reads: [ReadRecord] = []

    var releaseRecords: [ReleaseRecord] {
        lock.lock()
        defer { lock.unlock() }
        return releases
    }
    var readRecords: [ReadRecord] {
        lock.lock()
        defer { lock.unlock() }
        return reads
    }

    func observeRelease(label: String, read: @escaping @Sendable () -> String) {
        let entered = DispatchSemaphore(value: 0)
        let returned = DispatchSemaphore(value: 0)
        readers.enter()
        queue.async { [self] in
            defer { readers.leave() }
            entered.signal()
            let value = read()
            lock.lock()
            reads.append(.init(label: label, value: value))
            lock.unlock()
            returned.signal()
        }
        // Admission is an actual reader-body signal, not Task creation/yield.
        // A nonreturning original read cannot make deinit wait indefinitely.
        let started = entered.wait(timeout: .now() + .seconds(3)) == .success
        let completed = returned.wait(timeout: .now() + .seconds(3)) == .success
        lock.lock()
        releases.append(.init(label: label, readerStarted: started,
                              readerReturnedBeforeDeinitFinished: completed))
        lock.unlock()
    }

    func drain() -> Bool {
        let operations = readers.wait(timeout: .now() + .seconds(10)) == .success
        let barrier = DispatchSemaphore(value: 0)
        queue.async(flags: .barrier) { barrier.signal() }
        let reached = barrier.wait(timeout: .now() + .seconds(5)) == .success
        return operations && reached
    }
}

private final class ParallelLog: @unchecked Sendable {
    private let lock = NSLock()
    private var errors: [String] = []
    private var workers = 0
    private var readers = 0
    func fail(_ message: String) {
        lock.lock()
        errors.append(message)
        lock.unlock()
    }
    func finishedWorker() {
        lock.lock()
        workers += 1
        lock.unlock()
    }
    func finishedReader() {
        lock.lock()
        readers += 1
        lock.unlock()
    }
    func snapshot() -> (errors: [String], workers: Int, readers: Int) {
        lock.lock()
        defer { lock.unlock() }
        return (errors, workers, readers)
    }
}

private final class RetainedIncomplete: @unchecked Sendable {
    static let shared = RetainedIncomplete()
    private let lock = NSLock()
    private var objects: [AnyObject] = []
    func hold(_ values: [AnyObject]) {
        lock.lock()
        objects.append(contentsOf: values)
        lock.unlock()
    }
}

private struct ValueBox: Sendable {
    let probe: ReleaseProbe
}

private final class AtomicLog: @unchecked Sendable {
    private let lock = NSLock()
    private var visits: [Int] = []
    private var reads: [[Int]] = []
    private var errors: [String] = []
    func visit(_ value: Int) {
        lock.lock()
        visits.append(value)
        lock.unlock()
    }
    func read(_ values: [Int]) {
        lock.lock()
        reads.append(values)
        lock.unlock()
    }
    func fail(_ message: String) {
        lock.lock()
        errors.append(message)
        lock.unlock()
    }
    func snapshot() -> (visits: [Int], reads: [[Int]], errors: [String]) {
        lock.lock()
        defer { lock.unlock() }
        return (visits, reads, errors)
    }
}
