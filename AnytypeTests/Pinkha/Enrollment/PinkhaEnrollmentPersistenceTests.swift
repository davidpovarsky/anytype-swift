import XCTest
import Security
import SecureService
@testable import Anytype

final class PinkhaEnrollmentPersistenceTests: XCTestCase {
    private final class ScratchStore: SeedServiceProtocol {
        var value: String?
        var writeError: OSStatus?
        var readError: OSStatus?
        var inserts = 0

        func insertEnrollmentSeed(_ seed: String) throws {
            inserts += 1
            if let writeError { throw KeychainError.keychainError(status: writeError) }
            if value != nil { throw KeychainError.keychainError(status: errSecDuplicateItem) }
            value = seed
        }

        func obtainSeed() throws -> String {
            if let readError { throw KeychainError.keychainError(status: readError) }
            guard let value else { throw KeychainError.keychainError(status: errSecItemNotFound) }
            return value
        }

        func removeSeed() throws { XCTFail("Enrollment must not remove credentials") }
        func saveSeed(_ seed: String) throws { XCTFail("Enrollment must not replace credentials") }
    }

    func testDeniedInsertCannotStartAccountCreation() {
        let store = ScratchStore()
        store.writeError = errSecMissingEntitlement
        XCTAssertThrowsError(try store.persistEnrollmentSeed("scratch"))
        XCTAssertNil(store.value)
    }

    func testMissingReadbackAfterAddFailsUntilSameWalletIsConfirmed() throws {
        let store = ScratchStore()
        store.readError = errSecItemNotFound
        XCTAssertThrowsError(try store.persistEnrollmentSeed("scratch"))
        store.readError = nil
        XCTAssertThrowsError(try store.persistEnrollmentSeed("other"))
        try store.persistEnrollmentSeed("scratch")
        XCTAssertEqual(store.value, "scratch")
    }

    func testExistingCredentialAndEmptyInputCannotAdvance() {
        let store = ScratchStore()
        store.value = "original"
        XCTAssertThrowsError(try store.persistEnrollmentSeed(""))
        XCTAssertEqual(store.inserts, 0)
        XCTAssertThrowsError(try store.persistEnrollmentSeed("other"))
        XCTAssertEqual(store.value, "original")
    }

    func testReturnFromOnboardingRequiresSameDurableValue() throws {
        let store = ScratchStore()
        try store.persistEnrollmentSeed("scratch")
        store.value = nil
        XCTAssertThrowsError(try store.verifyEnrollmentSeed("scratch"))
        XCTAssertEqual(store.inserts, 1)
    }

    func testOriginalKeychainInsertDoesNotUpdateAnExistingScratchItem() throws {
        let keychain = KeychainStore()
        let query = GenericPasswordQueryable(account: UUID().uuidString,
                                             service: "io.anytype.tests.enrollment",
                                             attrAccessible: .afterFirstUnlockThisDeviceOnly)
        try keychain.insertItem(item: "scratch", queryable: query)
        defer { XCTAssertNoThrow(try keychain.removeItem(queryable: query)) }
        XCTAssertThrowsError(try keychain.insertItem(item: "other", queryable: query)) { error in
            guard case KeychainError.keychainError(status: errSecDuplicateItem) = error else {
                return XCTFail("Expected duplicate rejection")
            }
        }
        XCTAssertEqual(try keychain.retreiveItem(queryable: query), "scratch")
    }
}
