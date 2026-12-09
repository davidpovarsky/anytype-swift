import XCTest
import Foundation
import Dispatch
import AnytypeCore

final class SynchronizedDictionaryReleaseTests: XCTestCase {
    func testReplacementValueCanReadTheReplacementDuringDeinit() {
        let storage = SynchronizedDictionary<String, ReleaseProbe>()
        let witness = ReleaseWitness()
        installValue(in: storage, key: "slot", label: "old", witness: witness) {
            storage["slot"]?.label ?? "missing"
        }
        storage["slot"] = ReleaseProbe(label: "new")
        guard finish(witness, expected: ["old": "new"], retaining: [storage]) else { return }
        XCTAssertEqual(storage["slot"]?.label, "new")
    }

    func testNilSetterValueCanReadTheMissingEntryDuringDeinit() {
        let storage = SynchronizedDictionary<String, ReleaseProbe>()
        let witness = ReleaseWitness()
        installValue(in: storage, key: "slot", label: "removed", witness: witness) {
            storage["slot"]?.label ?? "missing"
        }
        storage["slot"] = nil
        guard finish(witness, expected: ["removed": "missing"], retaining: [storage]) else { return }
        XCTAssertNil(storage["slot"])
    }

    func testRemoveValueCanReadTheMissingEntryDuringDeinit() {
        let storage = SynchronizedDictionary<String, ReleaseProbe>()
        let witness = ReleaseWitness()
        installValue(in: storage, key: "slot", label: "removed", witness: witness) {
            storage["slot"]?.label ?? "missing"
        }
        storage.removeValue(forKey: "slot")
        guard finish(witness, expected: ["removed": "missing"], retaining: [storage]) else { return }
        XCTAssertNil(storage["slot"])
    }

    func testRemoveAllValuesCanReadTheEmptyOriginalDictionaryDuringDeinit() {
        let storage = SynchronizedDictionary<String, ReleaseProbe>()
        let witness = ReleaseWitness()
        for index in 0..<3 {
            installValue(in: storage, key: "slot-\(index)", label: "value-\(index)", witness: witness) {
                String(storage.dictionary { $0.count })
            }
        }
        storage.removeAll()
        guard finish(witness, expected: ["value-0": "0", "value-1": "0", "value-2": "0"],
                     retaining: [storage]) else { return }
        XCTAssertTrue(storage.keys.isEmpty)
    }

    func testNilSetterRetainsTheStoredKeyRatherThanOnlyTheEqualLookupKey() {
        let storage = SynchronizedDictionary<ReferenceKey, Int>()
        let witness = ReleaseWitness()
        installKey(in: storage, identity: 7, label: "stored-key", witness: witness)
        let equalLookupKey = ReferenceKey(identity: 7)
        storage[equalLookupKey] = nil
        guard finish(witness, expected: ["stored-key": "missing"], retaining: [storage, equalLookupKey]) else { return }
        XCTAssertNil(storage[equalLookupKey])
    }

    func testRemoveValueRetainsTheStoredKeyRatherThanOnlyTheEqualLookupKey() {
        let storage = SynchronizedDictionary<ReferenceKey, Int>()
        let witness = ReleaseWitness()
        installKey(in: storage, identity: 9, label: "stored-key", witness: witness)
        let equalLookupKey = ReferenceKey(identity: 9)
        storage.removeValue(forKey: equalLookupKey)
        guard finish(witness, expected: ["stored-key": "missing"], retaining: [storage, equalLookupKey]) else { return }
        XCTAssertNil(storage[equalLookupKey])
    }

    func testRemoveAllRetainsBothStoredKeysAndValuesThroughUnlock() {
        let storage = SynchronizedDictionary<ReferenceKey, ReleaseProbe>()
        let witness = ReleaseWitness()
        installPair(in: storage, identity: 1, witness: witness)
        installPair(in: storage, identity: 2, witness: witness)
        storage.removeAll()
        guard finish(witness, expected: ["key-1": "0", "value-1": "0", "key-2": "0", "value-2": "0"],
                     retaining: [storage]) else { return }
        XCTAssertTrue(storage.keys.isEmpty)
        XCTAssertTrue(storage.values.isEmpty)
    }

    func testEqualKeyOverwritePreservesTheNativeStoredKeyIdentity() {
        let storage = SynchronizedDictionary<ReferenceKey, ReleaseProbe>()
        let witness = ReleaseWitness()
        let first = ReferenceKey(identity: 13)
        let equalSecond = ReferenceKey(identity: 13)
        var originalDictionary = [first: 1]
        originalDictionary[equalSecond] = 2
        installValue(in: storage, key: first, label: "old", witness: witness) {
            storage[equalSecond]?.label ?? "missing"
        }
        storage[equalSecond] = ReleaseProbe(label: "new")
        guard finish(witness, expected: ["old": "new"], retaining: [storage, first, equalSecond]) else { return }
        XCTAssertTrue(originalDictionary.keys.first === first)
        XCTAssertTrue(storage.keys.first === originalDictionary.keys.first)
        XCTAssertEqual(storage[equalSecond]?.label, "new")
    }

    func testReturnedOriginalSnapshotKeepsRemovedValueUntilExternalRelease() {
        let storage = SynchronizedDictionary<String, ReleaseProbe>()
        let witness = ReleaseWitness()
        installValue(in: storage, key: "slot", label: "snapshot-value", witness: witness) {
            storage["slot"]?.label ?? "missing"
        }
        var snapshot: [String: ReleaseProbe]? = storage.dictionary { $0 }
        storage.removeValue(forKey: "slot")
        XCTAssertEqual(snapshot?["slot"]?.label, "snapshot-value")
        XCTAssertTrue(witness.releaseRecords.isEmpty, "The original returned value snapshot owns its value.")
        withExtendedLifetime(snapshot) {}
        snapshot = nil
        guard finish(witness, expected: ["snapshot-value": "missing"], retaining: [storage]) else { return }
        XCTAssertNil(storage["slot"])
    }

    func testConcurrentOriginalMutationsAndSnapshotsDrainEveryIntroducedOperation() {
        let storage = SynchronizedDictionary<String, Int>()
        let queue = DispatchQueue(label: "SynchronizedDictionaryReleaseTests.parallel.\(UUID())",
                                  attributes: .concurrent)
        let group = DispatchGroup()
        let log = ParallelLog()
        for worker in 0..<4 {
            group.enter()
            queue.async {
                defer { group.leave() }
                for index in 0..<64 {
                    let key = "\(worker):\(index)"
                    storage[key] = index
                    if storage[key] != index { log.fail("assigned \(key)") }
                    storage.removeValue(forKey: key)
                    if storage[key] != nil { log.fail("removed \(key)") }
                    storage[key] = index
                }
                log.finishedWorker()
            }
        }
        group.enter()
        queue.async {
            defer { group.leave() }
            for _ in 0..<64 {
                let snapshot = storage.dictionary { $0 }
                if snapshot.contains(where: { !(0..<64).contains($0.value) }) {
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
        attach(["kind": "parallel-original-operations", "operationsDrained": operationsDrained,
                "queueBarrierReached": queueDrained, "workers": state.workers,
                "readers": state.readers, "errors": state.errors,
                "unresolvedObjectsRetained": !complete])
        XCTAssertTrue(operationsDrained, "Every real worker and reader must leave its operation group.")
        XCTAssertTrue(queueDrained, "The barrier must execute after every preceding actual block returned.")
        guard complete else {
            RetainedIncomplete.shared.hold([storage, queue, group, log, barrier])
            return
        }
        XCTAssertEqual(state.workers, 4)
        XCTAssertEqual(state.readers, 1)
        XCTAssertEqual(state.errors, [])
        let final = storage.dictionary { $0 }
        XCTAssertEqual(final.count, 256)
        for worker in 0..<4 {
            for index in 0..<64 { XCTAssertEqual(final["\(worker):\(index)"], index) }
        }
        storage.removeAll()
        XCTAssertTrue(storage.keys.isEmpty)
    }

    // The only strong reference after this helper returns is the original
    // dictionary entry (and later an explicitly tested native value snapshot).
    private func installValue<Key: Hashable>(
        in storage: SynchronizedDictionary<Key, ReleaseProbe>, key: Key,
        label: String, witness: ReleaseWitness, read: @escaping @Sendable () -> String
    ) {
        storage[key] = ReleaseProbe(label: label) {
            witness.observeRelease(label: label, read: read)
        }
    }

    private func installKey(in storage: SynchronizedDictionary<ReferenceKey, Int>,
                            identity: Int, label: String, witness: ReleaseWitness) {
        let key = ReferenceKey(identity: identity) {
            witness.observeRelease(label: label) {
                storage[ReferenceKey(identity: identity)].map { String($0) } ?? "missing"
            }
        }
        storage[key] = 42
    }

    private func installPair(in storage: SynchronizedDictionary<ReferenceKey, ReleaseProbe>,
                             identity: Int, witness: ReleaseWitness) {
        let key = ReferenceKey(identity: identity) {
            witness.observeRelease(label: "key-\(identity)") {
                String(storage.dictionary { $0.count })
            }
        }
        storage[key] = ReleaseProbe(label: "value-\(identity)") {
            witness.observeRelease(label: "value-\(identity)") {
                String(storage.dictionary { $0.count })
            }
        }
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
                          "Original dictionary read could not finish during deinit of \(record.label).",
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

private final class ReferenceKey: Hashable, @unchecked Sendable {
    let identity: Int
    private let onRelease: (@Sendable () -> Void)?
    init(identity: Int, onRelease: (@Sendable () -> Void)? = nil) {
        self.identity = identity
        self.onRelease = onRelease
    }
    static func == (lhs: ReferenceKey, rhs: ReferenceKey) -> Bool { lhs.identity == rhs.identity }
    func hash(into hasher: inout Hasher) { hasher.combine(identity) }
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
    private let queue = DispatchQueue(label: "SynchronizedDictionaryReleaseTests.reader.\(UUID())",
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
