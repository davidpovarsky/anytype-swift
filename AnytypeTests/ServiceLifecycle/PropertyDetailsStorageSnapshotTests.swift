import XCTest
import Foundation
import Services
import AnytypeCore
@testable import Anytype

/// Exercises the real original store and PropertyDetails values. The controlled
/// input is the same synchronous snapshot boundary used by its native subscription.
final class PropertyDetailsStorageSnapshotTests: XCTestCase {
    private func property(
        key: String, generation: String, spaceId: String = "space-a"
    ) -> PropertyDetails {
        PropertyDetails(
            id: "\(generation)-\(key)", key: key, name: "\(generation) — מקור",
            format: .shortText, isHidden: false, isReadOnly: false,
            isReadOnlyValue: false, objectTypes: ["type-original"], maxCount: 1,
            sourceObject: "source-\(key)", isDeleted: false, spaceId: spaceId
        )
    }

    private func assertMissing(
        _ store: PropertyDetailsStorage, key: String, spaceId: String = "space-a",
        file: StaticString = #filePath, line: UInt = #line
    ) {
        let values = store.relationsDetails(keys: [key], spaceId: spaceId)
        XCTAssertEqual(values.count, 1, file: file, line: line)
        guard let value = values.first else { return }
        XCTAssertEqual(value.key, key, file: file, line: line)
        XCTAssertEqual(value.id, "", file: file, line: line)
        XCTAssertTrue(value.isDeleted, file: file, line: line)
        XCTAssertTrue(value.isReadOnly, file: file, line: line)
        XCTAssertTrue(value.isReadOnlyValue, file: file, line: line)
        XCTAssertThrowsError(
            try store.relationsDetails(key: key, spaceId: spaceId), file: file, line: line
        ) { error in
            guard case PropertyDetailsStorageError.relationNotFound = error else {
                return XCTFail("Unexpected error: \(error)", file: file, line: line)
            }
        }
    }

    func testExistingPropertiesRemainReadableWhileSnapshotAcquisitionIsSuspended() throws {
        let store = PropertyDetailsStorage()
        let old = [property(key: "first", generation: "old"), property(key: "second", generation: "old")]
        let new = [property(key: "first", generation: "new"), property(key: "second", generation: "new")]
        store.updateSearchCache(readValues: { old })

        let entered = DispatchSemaphore(value: 0)
        let release = DispatchSemaphore(value: 0)
        let finished = DispatchGroup()
        let didTimeOut = AtomicStorage(false)
        finished.enter()
        DispatchQueue(label: "PropertyDetailsSnapshot.suspended-input").async {
            defer { finished.leave() }
            store.updateSearchCache(readValues: {
                entered.signal()
                if release.wait(timeout: .now() + 3) != .success {
                    didTimeOut.value = true
                }
                return new
            })
        }
        defer {
            release.signal()
            XCTAssertEqual(finished.wait(timeout: .now() + 5), .success)
            XCTAssertFalse(didTimeOut.value)
        }

        XCTAssertEqual(entered.wait(timeout: .now() + 3), .success)
        XCTAssertEqual(store.relationsDetails(keys: ["first", "second"], spaceId: "space-a"), old)
        XCTAssertEqual(try store.relationsDetails(key: "second", spaceId: "space-a"), old[1])

        release.signal()
        XCTAssertEqual(finished.wait(timeout: .now() + 5), .success)
        XCTAssertEqual(store.relationsDetails(keys: ["first", "second"], spaceId: "space-a"), new)
    }

    func testSnapshotAcquisitionCanReadTheCompletePreviousCache() throws {
        let store = PropertyDetailsStorage()
        let old = [property(key: "first", generation: "old"), property(key: "second", generation: "old")]
        let new = [property(key: "first", generation: "new")]
        store.updateSearchCache(readValues: { old })
        var acquisitions = 0
        store.updateSearchCache(readValues: {
            acquisitions += 1
            XCTAssertEqual(store.relationsDetails(keys: ["first", "second"], spaceId: "space-a"), old)
            return new
        })
        XCTAssertEqual(acquisitions, 1)
        XCTAssertEqual(try store.relationsDetails(key: "first", spaceId: "space-a"), new[0])
        assertMissing(store, key: "second")
    }

    func testKeyBatchPreservesRequestedOrderRepeatedKeysAndMissingPlaceholders() {
        let store = PropertyDetailsStorage()
        let first = property(key: "first", generation: "current")
        let second = property(key: "second", generation: "current")
        store.updateSearchCache(readValues: { [first, second] })
        let result = store.relationsDetails(keys: ["second", "first", "second", "missing"], spaceId: "space-a")
        XCTAssertEqual(Array(result.prefix(3)), [second, first, second])
        XCTAssertEqual(result.count, 4)
        XCTAssertEqual(result.last?.key, "missing")
        XCTAssertEqual(result.last?.isDeleted, true)
        assertMissing(store, key: "missing")
    }

    func testSameNativeKeyInDifferentSpacesRemainsIsolated() throws {
        let store = PropertyDetailsStorage()
        let a = property(key: "shared-key", generation: "a", spaceId: "space-a")
        let b = property(key: "shared-key", generation: "b", spaceId: "space-b")
        store.updateSearchCache(readValues: { [a, b] })
        XCTAssertEqual(try store.relationsDetails(key: "shared-key", spaceId: "space-a"), a)
        XCTAssertEqual(try store.relationsDetails(key: "shared-key", spaceId: "space-b"), b)
        XCTAssertEqual(store.relationsDetails(keys: ["shared-key"], spaceId: "space-a"), [a])
        XCTAssertEqual(store.relationsDetails(keys: ["shared-key"], spaceId: "space-b"), [b])
        assertMissing(store, key: "shared-key", spaceId: "space-c")
    }

    func testReplacementRemovesRetiredPropertiesWithoutLosingRemainingFields() throws {
        let store = PropertyDetailsStorage()
        let retired = property(key: "retired", generation: "old")
        let current = property(key: "current", generation: "new")
        store.updateSearchCache(readValues: { [retired] })
        store.updateSearchCache(readValues: { [current] })
        assertMissing(store, key: "retired")
        XCTAssertEqual(try store.relationsDetails(key: "current", spaceId: "space-a"), current)
        XCTAssertEqual(store.relationsDetails(keys: ["current"], spaceId: "space-a"), [current])
    }

    func testEmptySnapshotClearsOnlyTheLookupResultAndRetainsMissingSemantics() {
        let store = PropertyDetailsStorage()
        store.updateSearchCache(readValues: { [property(key: "key", generation: "old")] })
        store.updateSearchCache(readValues: { [] })
        assertMissing(store, key: "key")
        XCTAssertTrue(store.relationsDetails(keys: [], spaceId: "space-a").isEmpty)
    }

    func testBundledAndStringLookupsReadTheSamePublishedProperty() throws {
        let store = PropertyDetailsStorage()
        let value = property(key: BundledPropertyKey.name.rawValue, generation: "current")
        store.updateSearchCache(readValues: { [value] })
        XCTAssertEqual(try store.relationsDetails(bundledKey: .name, spaceId: "space-a"), value)
        XCTAssertEqual(try store.relationsDetails(key: value.key, spaceId: "space-a"), value)
        XCTAssertThrowsError(try store.relationsDetails(bundledKey: .name, spaceId: "space-b"))
    }

    func testCompleteTwoThousandFortyEightPropertySnapshotPreservesEveryNativeValue() {
        let store = PropertyDetailsStorage()
        let original = (0..<2_048).map { property(key: "key-\($0)", generation: "native") }
        store.updateSearchCache(readValues: { original })
        XCTAssertEqual(store.relationsDetails(keys: original.map(\.key), spaceId: "space-a"), original)
        XCTAssertEqual(
            store.relationsDetails(keys: original.reversed().map(\.key), spaceId: "space-a"),
            Array(original.reversed())
        )
    }

    func testConcurrentKeyBatchesNeverMixCompletePublishedGenerations() {
        let store = PropertyDetailsStorage()
        let old = (0..<128).map { property(key: "key-\($0)", generation: "old") }
        let new = (0..<128).map { property(key: "key-\($0)", generation: "new") }
        let keys = old.map(\.key)
        store.updateSearchCache(readValues: { old })
        let start = DispatchSemaphore(value: 0)
        let finished = DispatchGroup()
        let didTimeOut = AtomicStorage(false)
        finished.enter()
        DispatchQueue(label: "PropertyDetailsSnapshot.publisher").async {
            defer { finished.leave() }
            guard start.wait(timeout: .now() + 3) == .success else {
                didTimeOut.value = true
                return
            }
            for index in 0..<256 {
                store.updateSearchCache(readValues: { index.isMultiple(of: 2) ? new : old })
            }
        }
        defer {
            start.signal()
            XCTAssertEqual(finished.wait(timeout: .now() + 5), .success)
            XCTAssertFalse(didTimeOut.value)
        }
        start.signal()
        for _ in 0..<2_048 {
            let snapshot = store.relationsDetails(keys: keys, spaceId: "space-a")
            guard snapshot == old || snapshot == new else {
                XCTFail("A key batch observed a missing, partial, or mixed-generation snapshot")
                break
            }
        }
        XCTAssertEqual(finished.wait(timeout: .now() + 5), .success)
    }
}
