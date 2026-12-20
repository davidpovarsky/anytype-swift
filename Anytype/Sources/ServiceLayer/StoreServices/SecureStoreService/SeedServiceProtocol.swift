import SecureService
import Security

protocol SeedServiceProtocol {
    func obtainSeed() throws -> String
    func insertEnrollmentSeed(_ seed: String) throws
    func saveSeed(_ seed: String) throws
    func removeSeed() throws
}

extension SeedServiceProtocol {
    func persistEnrollmentSeed(_ seed: String) throws {
        guard !seed.isEmpty else { throw KeychainError.stringItem2DataConversionError }
        do {
            try insertEnrollmentSeed(seed)
        } catch KeychainError.keychainError(status: errSecDuplicateItem) {
            // An interrupted attempt may have completed its add. Never update
            // an existing credential; only an exact match belongs to this retry.
        }
        try verifyEnrollmentSeed(seed)
    }

    func verifyEnrollmentSeed(_ seed: String) throws {
        guard !seed.isEmpty, try obtainSeed().utf8.elementsEqual(seed.utf8) else {
            throw KeychainError.keychainError(status: errSecDuplicateItem)
        }
    }
}
