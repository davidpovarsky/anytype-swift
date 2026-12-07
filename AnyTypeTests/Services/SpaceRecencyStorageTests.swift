import XCTest
import Foundation
import Dispatch
import AnytypeCore

#if ORIGINAL_SPACE_RECENCY_COMPONENT
@testable import OriginalSpaceRecencyComponent
#else
@testable import Anytype
#endif

final class SpaceRecencyStorageTests: XCTestCase {
    func testOriginalDefaultsEmptySnapshotDoesNotCreatePersistedValue() throws {
        try withFixture { fixture in
            XCTAssertTrue(fixture.service.lastInteractionDates().isEmpty)
            XCTAssertNil(fixture.persisted)
        }
    }

    func testEmptyIdentityDoesNotChangeOriginalStoredBytes() throws {
        let originalDate = Date(timeIntervalSinceReferenceDate: 1234.5)
        try withFixture(seed: ["existing": originalDate]) { fixture in
            let before = try XCTUnwrap(fixture.persisted)
            fixture.service.markInteraction(spaceId: "")
            XCTAssertEqual(fixture.service.lastInteractionDates(), ["existing": originalDate])
            XCTAssertEqual(fixture.persisted, before)
        }
    }

    func testOneInteractionUsesCurrentDateAndPreservesOtherSpaces() throws {
        let old = Date(timeIntervalSinceReferenceDate: 1234.5)
        let untouched = Date(timeIntervalSinceReferenceDate: 5678.25)
        try withFixture(seed: ["selected": old, "untouched": untouched]) { fixture in
            let lower = Date.now
            fixture.service.markInteraction(spaceId: "selected")
            let upper = Date.now
            let values = fixture.service.lastInteractionDates()
            let selected = try XCTUnwrap(values["selected"])
            XCTAssertGreaterThanOrEqual(selected, lower)
            XCTAssertLessThanOrEqual(selected, upper)
            XCTAssertEqual(values["untouched"], untouched)
            XCTAssertEqual(Set(values.keys), ["selected", "untouched"])
            let bytes = try XCTUnwrap(fixture.persisted)
            XCTAssertEqual(try JSONDecoder().decode([String: Date].self, from: bytes), values)
        }
    }

    func testReturnedSnapshotStaysIndependentAfterLaterInteraction() throws {
        try withFixture { fixture in
            fixture.service.markInteraction(spaceId: "first")
            let before = fixture.service.lastInteractionDates()
            fixture.service.markInteraction(spaceId: "second")
            XCTAssertEqual(Set(before.keys), ["first"])
            XCTAssertEqual(Set(fixture.service.lastInteractionDates().keys), ["first", "second"])
            XCTAssertEqual(fixture.service.lastInteractionDates()["first"], before["first"])
        }
    }

    func testConcurrentDistinctSpaceWritesPreserveEveryOriginalStorageEntry() throws {
        let seed = Date(timeIntervalSinceReferenceDate: 42)
        try withFixture(seed: ["untouched": seed]) { fixture in
            let service = fixture.service
            let lower = Date.now
            try fixture.performWorkers(count: 32) { worker in
                for offset in 0..<16 {
                    service.markInteraction(spaceId: "space-\(worker)-\(offset)")
                }
            }
            let upper = Date.now
            let expected = Set((0..<32).flatMap { worker in
                (0..<16).map { "space-\(worker)-\($0)" }
            })
            let actual = service.lastInteractionDates()
            XCTAssertEqual(Set(actual.keys), expected.union(["untouched"]))
            XCTAssertEqual(actual["untouched"], seed)
            XCTAssertTrue(expected.allSatisfy { id in
                guard let date = actual[id] else { return false }
                return lower <= date && date <= upper
            })
            XCTAssertEqual(fixture.completedWorkers, 32)
        }
    }

    func testConcurrentRepeatedAndDistinctWritesPreserveSeedAndNewSpaces() throws {
        let seed = Date(timeIntervalSinceReferenceDate: 42)
        try withFixture(seed: ["untouched": seed, "shared": seed]) { fixture in
            let service = fixture.service
            try fixture.performWorkers(count: 16) { worker in
                for offset in 0..<16 {
                    service.markInteraction(spaceId: "shared")
                    service.markInteraction(spaceId: "distinct-\(worker)-\(offset)")
                }
            }
            let expected = Set((0..<16).flatMap { worker in
                (0..<16).map { "distinct-\(worker)-\($0)" }
            })
            let actual = service.lastInteractionDates()
            XCTAssertEqual(Set(actual.keys), expected.union(["untouched", "shared"]))
            XCTAssertEqual(actual["untouched"], seed)
            XCTAssertGreaterThan(try XCTUnwrap(actual["shared"]), seed)
            XCTAssertEqual(fixture.completedWorkers, 16)
        }
    }

    func testConcurrentReadersObserveWholeOriginalDictionarySnapshots() throws {
        let seed = Date(timeIntervalSinceReferenceDate: 42)
        try withFixture(seed: ["untouched": seed]) { fixture in
            let service = fixture.service
            let expected = Set((0..<16).flatMap { worker in
                (0..<16).map { "read-write-\(worker)-\($0)" }
            })
            let invalidSnapshots = LockedCounter()
            let observedSnapshots = LockedCounter()
            try fixture.performWorkers(count: 17) { worker in
                if worker == 16 {
                    for _ in 0..<512 {
                        let snapshot = service.lastInteractionDates()
                        if snapshot["untouched"] != seed ||
                            !Set(snapshot.keys).isSubset(of: expected.union(["untouched"])) {
                            invalidSnapshots.increment()
                        }
                        observedSnapshots.increment()
                    }
                } else {
                    for offset in 0..<16 {
                        service.markInteraction(spaceId: "read-write-\(worker)-\(offset)")
                    }
                }
            }
            XCTAssertEqual(invalidSnapshots.value, 0)
            XCTAssertEqual(observedSnapshots.value, 512)
            XCTAssertEqual(Set(service.lastInteractionDates().keys), expected.union(["untouched"]))
        }
    }

    func testNewOriginalStorageReadsCompletePersistedConcurrentState() throws {
        try withFixture { fixture in
            let service = fixture.service
            try fixture.performWorkers(count: 16) { worker in
                for offset in 0..<16 {
                    service.markInteraction(spaceId: "persisted-\(worker)-\(offset)")
                }
            }
            let expected = Set((0..<16).flatMap { worker in
                (0..<16).map { "persisted-\(worker)-\($0)" }
            })
            let persisted = try XCTUnwrap(fixture.persisted)
            let decoded = try JSONDecoder().decode([String: Date].self, from: persisted)
            let reloaded = UserDefaultStorage<[String: Date]>(key: fixture.key, defaultValue: [:])
            XCTAssertEqual(Set(decoded.keys), expected)
            XCTAssertEqual(reloaded.value, decoded)
            XCTAssertEqual(service.lastInteractionDates(), decoded)
        }
    }

    func testSeparateOriginalStorageKeysRemainIsolated() throws {
        try withFixture { first in
            try withFixture { second in
                first.service.markInteraction(spaceId: "first-space")
                second.service.markInteraction(spaceId: "second-space")
                XCTAssertNotEqual(first.key, second.key)
                XCTAssertEqual(Set(first.service.lastInteractionDates().keys), ["first-space"])
                XCTAssertEqual(Set(second.service.lastInteractionDates().keys), ["second-space"])
                XCTAssertEqual(
                    Set(try JSONDecoder().decode([String: Date].self, from: XCTUnwrap(first.persisted)).keys),
                    ["first-space"]
                )
                XCTAssertEqual(
                    Set(try JSONDecoder().decode([String: Date].self, from: XCTUnwrap(second.persisted)).keys),
                    ["second-space"]
                )
            }
        }
    }

    private func withFixture(
        seed: [String: Date] = [:],
        _ body: (Fixture) throws -> Void
    ) throws {
        let fixture = try Fixture(seed: seed)
        fixture.capture(label: "before", test: self)
        do {
            try body(fixture)
            // Always capture actual bytes, independent of XCTest's failureCount.
            // Cleanup is allowed only after the real Dispatch group has drained.
            fixture.capture(label: "after", test: self)
            try fixture.removeOwnedKeysAfterDrain()
        } catch {
            fixture.capture(label: "thrown-or-undrained", test: self)
            // Keep the exact owned defaults keys on error or incomplete drain.
            throw error
        }
    }

    private final class LockedCounter: @unchecked Sendable {
        private let lock = NSLock()
        private var count = 0
        var value: Int { lock.lock(); defer { lock.unlock() }; return count }
        func increment() { lock.lock(); count += 1; lock.unlock() }
    }

    private final class Fixture {
        let id: String
        let key: String
        let markerKey: String
        let originalStorage: UserDefaultStorage<[String: Date]>
        let service: SpaceRecencyStorage
        private(set) var workersDrained = true
        private let completed = LockedCounter()
        var completedWorkers: Int { completed.value }
        var persisted: Data? { UserDefaults.standard.object(forKey: key) as? Data }

        init(seed: [String: Date]) throws {
            let ownedID = UUID().uuidString
            let identifier = "PinkhaTests.SpaceRecency.\(ownedID)"
            let marker = identifier + ".owner"
            guard UserDefaults.standard.object(forKey: identifier) == nil,
                  UserDefaults.standard.object(forKey: marker) == nil
            else { throw FixtureError.existingOwnedKey }
            UserDefaults.standard.set(ownedID, forKey: marker)
            let original = UserDefaultStorage<[String: Date]>(key: identifier, defaultValue: [:])
            if !seed.isEmpty { original.value = seed }
            id = ownedID
            key = identifier
            markerKey = marker
            originalStorage = original
            service = SpaceRecencyStorage(storage: original)
        }

        func performWorkers(
            count: Int,
            _ operation: @escaping @Sendable (Int) -> Void
        ) throws {
            guard workersDrained, count > 0 else { throw FixtureError.invalidWorkerState }
            workersDrained = false
            let group = DispatchGroup()
            let gate = DispatchSemaphore(value: 0)
            let timedOut = LockedCounter()
            let completed = self.completed
            let queue = DispatchQueue(label: "SpaceRecency.\(id)", attributes: .concurrent)
            for worker in 0..<count {
                group.enter()
                queue.async {
                    defer { group.leave() }
                    guard gate.wait(timeout: .now() + 10) == .success else {
                        timedOut.increment()
                        return
                    }
                    operation(worker)
                    completed.increment()
                }
            }
            for _ in 0..<count { gate.signal() }
            guard group.wait(timeout: .now() + 30) == .success else {
                throw FixtureError.workerDrainTimeout
            }
            workersDrained = true
            guard timedOut.value == 0 else { throw FixtureError.workerGateTimeout }
        }

        func capture(label: String, test: XCTestCase) {
            let witness = """
            key=\(key)
            owner=\(id)
            phase=\(label)
            workersDrained=\(workersDrained)
            completedWorkers=\(completedWorkers)
            originalEncodedValuePresent=\(persisted != nil)
            """
            let metadata = XCTAttachment(string: witness)
            metadata.name = "original-defaults-\(id)-\(label)-witness"
            metadata.lifetime = .keepAlways
            test.add(metadata)
            if let bytes = persisted {
                let original = XCTAttachment(data: bytes, uniformTypeIdentifier: "public.json")
                original.name = "original-defaults-\(id)-\(label).json"
                original.lifetime = .keepAlways
                test.add(original)
            }
        }

        func removeOwnedKeysAfterDrain() throws {
            guard workersDrained else { throw FixtureError.workerDrainTimeout }
            guard UserDefaults.standard.string(forKey: markerKey) == id else {
                throw FixtureError.ownerChanged
            }
            UserDefaults.standard.removeObject(forKey: key)
            UserDefaults.standard.removeObject(forKey: markerKey)
        }
    }

    private enum FixtureError: Error {
        case existingOwnedKey
        case invalidWorkerState
        case workerGateTimeout
        case workerDrainTimeout
        case ownerChanged
    }
}
