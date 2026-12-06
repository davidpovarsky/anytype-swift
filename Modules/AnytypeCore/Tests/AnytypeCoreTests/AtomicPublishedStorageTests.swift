import XCTest
import Foundation
import Combine
import AnytypeCore

final class AtomicPublishedStorageTests: XCTestCase {
    func testInitialValueAndDuplicateWritesAreDelivered() {
        let storage = AtomicPublishedStorage(8)
        let values = StorageRecorder<Int>()
        let token = storage.publisher.sink { values.append($0) }
        defer { token.cancel() }

        storage.value = 8
        storage.value = 9

        XCTAssertEqual(values.snapshot, [8, 8, 9])
        XCTAssertEqual(storage.value, 9)
    }

    func testSynchronousSubscriberCanReadValue() {
        let storage = AtomicPublishedStorage(0)
        let values = StorageRecorder<Int>()
        let token = storage.publisher.sink { emitted in
            if emitted == 1 {
                values.append(storage.value)
            }
        }
        defer { token.cancel() }

        storage.value = 1

        XCTAssertEqual(values.snapshot, [1])
        XCTAssertEqual(storage.value, 1)
    }

    func testSynchronousSubscriberCanWriteTheNextValue() {
        let storage = AtomicPublishedStorage(0)
        let values = StorageRecorder<Int>()
        let token = storage.publisher.sink { emitted in
            values.append(emitted)
            if emitted == 1 {
                storage.value = 2
                XCTAssertEqual(storage.value, 2)
            }
        }
        defer { token.cancel() }

        storage.value = 1

        XCTAssertEqual(values.snapshot, [0, 1, 2])
        XCTAssertEqual(storage.value, 2)
    }

    func testSubscriberCanSubscribeDuringDeliveryAndReceiveCurrentValue() {
        let storage = AtomicPublishedStorage(0)
        let nestedValues = StorageRecorder<Int>()
        var nested: AnyCancellable?
        let token = storage.publisher.sink { emitted in
            if emitted == 1 {
                nested = storage.publisher.sink { nestedValues.append($0) }
            }
        }
        defer {
            nested?.cancel()
            token.cancel()
        }

        storage.value = 1
        storage.value = 2

        XCTAssertNotNil(nested)
        XCTAssertEqual(nestedValues.snapshot, [1, 2])
        XCTAssertEqual(storage.value, 2)
    }

    func testSubscriberCanReadAndCancelItselfDuringDelivery() {
        let storage = AtomicPublishedStorage(0)
        let values = StorageRecorder<Int>()
        var token: AnyCancellable?
        token = storage.publisher.sink { emitted in
            values.append(emitted)
            if emitted == 1 {
                XCTAssertEqual(storage.value, 1)
                token?.cancel()
            }
        }
        defer { token?.cancel() }

        storage.value = 1
        storage.value = 2

        XCTAssertEqual(values.snapshot, [0, 1])
        XCTAssertEqual(storage.value, 2)
    }

    func testConcurrentWritersRetainPublicationOrderAndFinalStateAcrossSubscribers() {
        let storage = AtomicPublishedStorage(-1)
        let first = StorageRecorder<ObservedValue>()
        let second = StorageRecorder<ObservedValue>()
        let firstToken = storage.publisher.sink { emitted in
            if emitted >= 0 {
                first.append(ObservedValue(emitted: emitted, current: storage.value))
            }
        }
        let secondToken = storage.publisher.sink { emitted in
            if emitted >= 0 {
                second.append(ObservedValue(emitted: emitted, current: storage.value))
            }
        }
        defer {
            firstToken.cancel()
            secondToken.cancel()
        }

        DispatchQueue.concurrentPerform(iterations: 8) { writer in
            for offset in 0..<64 {
                storage.value = writer * 64 + offset
            }
        }

        let observations = first.snapshot
        XCTAssertEqual(observations.count, 512)
        XCTAssertEqual(observations, second.snapshot)
        XCTAssertEqual(Set(observations.map(\.emitted)), Set(0..<512))
        XCTAssertTrue(observations.allSatisfy { $0.emitted == $0.current })
        XCTAssertEqual(observations.last?.emitted, storage.value)
        for writer in 0..<8 {
            let range = (writer * 64)..<((writer + 1) * 64)
            XCTAssertEqual(observations.map(\.emitted).filter { range.contains($0) }, Array(range))
        }
    }

    func testConcurrentReadersObserveCompleteValueSnapshots() {
        let storage = AtomicPublishedStorage(ValueSnapshot(identity: 0, values: Array(repeating: 0, count: 64)))
        let inconsistent = StorageRecorder<Int>()

        DispatchQueue.concurrentPerform(iterations: 4) { worker in
            for offset in 0..<200 {
                if worker.isMultiple(of: 2) {
                    let identity = worker * 200 + offset
                    storage.value = ValueSnapshot(identity: identity, values: Array(repeating: identity, count: 64))
                } else {
                    let current = storage.value
                    if current.values.count != 64 || !current.values.allSatisfy({ $0 == current.identity }) {
                        inconsistent.append(current.identity)
                    }
                }
            }
        }

        XCTAssertTrue(inconsistent.snapshot.isEmpty)
        let final = storage.value
        XCTAssertEqual(final.values, Array(repeating: final.identity, count: 64))
    }
}

private struct ObservedValue: Equatable, Sendable {
    let emitted: Int
    let current: Int
}

private struct ValueSnapshot: Sendable {
    let identity: Int
    let values: [Int]
}

private final class StorageRecorder<Value: Sendable>: @unchecked Sendable {
    private let lock = NSLock()
    private var values = [Value]()

    func append(_ value: Value) {
        lock.lock()
        defer { lock.unlock() }
        values.append(value)
    }

    var snapshot: [Value] {
        lock.lock()
        defer { lock.unlock() }
        return values
    }
}
