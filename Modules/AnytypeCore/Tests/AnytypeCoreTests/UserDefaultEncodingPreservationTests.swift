import Foundation
import XCTest
@testable import AnytypeCore

final class UserDefaultEncodingPreservationTests: XCTestCase {
    func testFailedNumberEncodingPreservesCacheBytesAndReopenedValue() throws {
        try withStandardKey { key in
            let storage = UserDefaultStorage<Double>(key: key, defaultValue: -1)
            storage.value = 42.25
            let saved = try XCTUnwrap(UserDefaults.standard.data(forKey: key))
            for rejected in [Double.nan, .infinity, -.infinity] {
                XCTAssertThrowsError(try JSONEncoder().encode(rejected))
                storage.value = rejected

                XCTAssertEqual(storage.value, 42.25)
                XCTAssertEqual(UserDefaults.standard.data(forKey: key), saved)
                XCTAssertEqual(UserDefaultStorage<Double>(key: key, defaultValue: -1).value, 42.25)
            }
        }
    }

    func testFailedFoundationDateEncodingPreservesOriginalDate() throws {
        try withStandardKey { key in
            let original = Date(timeIntervalSinceReferenceDate: 123_456)
            let storage = UserDefaultStorage<Date>(key: key, defaultValue: .distantPast)
            storage.value = original
            let saved = try XCTUnwrap(UserDefaults.standard.data(forKey: key))
            let rejected = Date(timeIntervalSinceReferenceDate: .infinity)
            XCTAssertThrowsError(try JSONEncoder().encode(rejected))

            storage.value = rejected

            XCTAssertEqual(storage.value, original)
            XCTAssertEqual(UserDefaults.standard.data(forKey: key), saved)
            XCTAssertEqual(UserDefaultStorage<Date>(key: key, defaultValue: .distantPast).value, original)
        }
    }

    func testFailedGroupEncodingPreservesBothOriginalDomainsExactly() throws {
        try withGroupKey { key, group in
            let groupBytes = try JSONEncoder().encode(23.5)
            let standardBytes = try JSONEncoder().encode(17.5)
            group.set(groupBytes, forKey: key)
            UserDefaults.standard.set(standardBytes, forKey: key)
            let storage = UserDefaultByAppGroupStorage<Double>(key: key, defaultValue: -1)
            XCTAssertEqual(storage.value, 23.5)

            storage.value = .nan

            XCTAssertEqual(group.data(forKey: key), groupBytes)
            XCTAssertEqual(UserDefaults.standard.data(forKey: key), standardBytes)
            XCTAssertEqual(storage.value, 23.5)
            XCTAssertEqual(UserDefaultByAppGroupStorage<Double>(key: key, defaultValue: -1).value, 23.5)
        }
    }

    func testFailedGroupWriteKeepsLegacyBytesUntilOriginalReadMigration() throws {
        try withGroupKey { key, group in
            let legacy = try JSONEncoder().encode(13.5)
            UserDefaults.standard.set(legacy, forKey: key)
            XCTAssertNil(group.object(forKey: key))
            let storage = UserDefaultByAppGroupStorage<Double>(key: key, defaultValue: -1)

            storage.value = .infinity

            XCTAssertEqual(UserDefaults.standard.data(forKey: key), legacy)
            XCTAssertNil(group.object(forKey: key), "A rejected write must not perform a new migration")
            XCTAssertEqual(storage.value, 13.5)
            XCTAssertEqual(group.data(forKey: key), legacy, "The unchanged original getter performs migration")
            XCTAssertEqual(UserDefaults.standard.data(forKey: key), legacy)
        }
    }

    func testIntentionalStandardNilStillRemovesItsValue() throws {
        try withStandardKey { key in
            let storage = UserDefaultStorage<Double?>(key: key, defaultValue: nil)
            storage.value = 7.25
            XCTAssertNotNil(UserDefaults.standard.data(forKey: key))

            storage.value = nil

            XCTAssertNil(storage.value)
            XCTAssertNil(UserDefaults.standard.object(forKey: key))
            XCTAssertNil(UserDefaultStorage<Double?>(key: key, defaultValue: nil).value)
        }
    }

    func testIntentionalGroupNilStillRemovesBothDomainsWithoutResurrection() throws {
        try withGroupKey { key, group in
            let storage = UserDefaultByAppGroupStorage<Double?>(key: key, defaultValue: nil)
            storage.value = 7.25
            XCTAssertNotNil(group.data(forKey: key))
            XCTAssertNotNil(UserDefaults.standard.data(forKey: key))

            storage.value = nil

            XCTAssertNil(group.object(forKey: key))
            XCTAssertNil(UserDefaults.standard.object(forKey: key))
            XCTAssertNil(storage.value)
            XCTAssertNil(UserDefaultByAppGroupStorage<Double?>(key: key, defaultValue: nil).value)
            XCTAssertNil(group.object(forKey: key))
        }
    }

    func testConcurrentWritesKeepTheOriginalInstanceCoherentAfterRejectedEncoding() throws {
        try withStandardKey { key in
            let storage = UserDefaultStorage<Double>(key: key, defaultValue: -1)
            storage.value = 0
            DispatchQueue.concurrentPerform(iterations: 4) { worker in
                for offset in 0..<32 {
                    storage.value = .nan
                    storage.value = Double(worker * 32 + offset)
                }
            }
            let lastAccepted = storage.value
            XCTAssertTrue(lastAccepted.isFinite)
            let saved = try XCTUnwrap(UserDefaults.standard.data(forKey: key))
            XCTAssertEqual(try JSONDecoder().decode(Double.self, from: saved), lastAccepted)

            storage.value = .infinity

            XCTAssertEqual(storage.value, lastAccepted)
            XCTAssertEqual(UserDefaults.standard.data(forKey: key), saved)
            XCTAssertEqual(UserDefaultStorage<Double>(key: key, defaultValue: -1).value, lastAccepted)
        }
    }

    func testRejectedWriteDoesNotRestoreAStaleInstanceOverNewerDurableBytes() throws {
        try withStandardKey { key in
            let first = UserDefaultStorage<Double>(key: key, defaultValue: -1)
            first.value = 10
            let second = UserDefaultStorage<Double>(key: key, defaultValue: -1)
            second.value = 20
            let newest = try XCTUnwrap(UserDefaults.standard.data(forKey: key))

            first.value = .nan

            // The original per-instance cache policy remains unchanged.
            XCTAssertEqual(first.value, 10)
            XCTAssertEqual(second.value, 20)
            XCTAssertEqual(UserDefaults.standard.data(forKey: key), newest)
            XCTAssertEqual(UserDefaultStorage<Double>(key: key, defaultValue: -1).value, 20)
        }
    }

    private func withStandardKey(_ body: (String) throws -> Void) rethrows {
        let key = "Pinkha.Next.DefaultEncoding." + UUID().uuidString
        defer { UserDefaults.standard.removeObject(forKey: key) }
        try body(key)
    }

    private func withGroupKey(_ body: (String, UserDefaults) throws -> Void) throws {
        let group = try XCTUnwrap(UserDefaults(suiteName: TargetsConstants.appGroup))
        let key = "Pinkha.Next.DefaultEncoding." + UUID().uuidString
        defer {
            group.removeObject(forKey: key)
            UserDefaults.standard.removeObject(forKey: key)
        }
        try body(key, group)
    }
}
