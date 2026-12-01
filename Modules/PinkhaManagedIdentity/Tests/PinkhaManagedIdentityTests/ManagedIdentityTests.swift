import Foundation
import XCTest
@testable import PinkhaManagedIdentity

final class ManagedIdentityTests: XCTestCase {
    private func scope(_ name: String = "synthetic") throws -> AnyManagedIdentityScope {
        try .init(namespace: "io.pinkha.tests." + name, networkID: "Nsynthetic")
    }
    private func consent(_ scope: AnyManagedIdentityScope, _ id: String = "test-provider") throws -> AnyManagedIdentityConsent {
        try .init(scope: scope, providerID: id, serverReadableContentAcknowledged: true,
                  protectedIdentityRecoveryAcknowledged: true)
    }
    private func credential(_ scope: AnyManagedIdentityScope, account: String = "Asynthetic",
                            material: String = "synthetic recovery material") throws -> AnyManagedIdentityCredential {
        try .init(binding: .init(providerID: "test-provider", scope: scope, accountID: account, derivationIndex: 1),
                  recoveryMaterial: material)
    }

    func testExplicitConsentIsRequiredForBothDisclosures() throws {
        let scope = try scope()
        for flags in [(false, false), (true, false), (false, true)] {
            XCTAssertThrowsError(try AnyManagedIdentityConsent(scope: scope, providerID: "test-provider",
                serverReadableContentAcknowledged: flags.0, protectedIdentityRecoveryAcknowledged: flags.1)) {
                XCTAssertEqual($0 as? AnyManagedIdentityError, .consentRequired)
            }
        }
    }

    func testRoundTripIsExactAndReceiptDoesNotClaimRemoteReplication() async throws {
        let scope = try scope(), record = try credential(scope), provider = Provider()
        let consent = try consent(scope)
        let receipt = try await AnyManagedIdentityRecovery.enroll(record, consent: consent, provider: provider)
        XCTAssertEqual(receipt.binding, record.binding)
        XCTAssertFalse(receipt.provesCrossDeviceReplication)
        XCTAssertEqual(receipt.verification, .protectedProviderReadback)
        let recovered = try await AnyManagedIdentityRecovery.restore(scope: scope,
            accountID: record.binding.accountID, consent: consent, provider: provider)
        XCTAssertTrue(try recovered.credential.isByteIdentical(to: record))
        XCTAssertFalse(recovered.receipt.provesCrossDeviceReplication)
        _ = try await AnyManagedIdentityRecovery.enroll(record, consent: consent, provider: provider)
        let count = await provider.count
        XCTAssertEqual(count, 1)
        XCTAssertEqual(String(describing: recovered.credential), "AnyManagedIdentityCredential(redacted)")
    }

    func testChangedSecretIsRejectedDespiteSameIdentityAndCanonicalStringEquality() async throws {
        let scope = try scope(), provider = Provider()
        let composed = try credential(scope, material: "synthetic \u{00E9}")
        let decomposed = try credential(scope, material: "synthetic e\u{0301}")
        XCTAssertEqual(composed.recoveryMaterial, decomposed.recoveryMaterial)
        XCTAssertFalse(try composed.isByteIdentical(to: decomposed))
        _ = try await AnyManagedIdentityRecovery.enroll(composed, consent: consent(scope), provider: provider)
        await expect(.conflictingRecord) {
            _ = try await AnyManagedIdentityRecovery.enroll(decomposed, consent: self.consent(scope), provider: provider)
        }
    }

    func testWriteWithoutMatchingReadbackCannotCompleteEnrollment() async throws {
        let scope = try scope(), provider = Provider()
        await provider.override(try credential(scope, material: "other material"))
        await expect(.verificationFailed) {
            _ = try await AnyManagedIdentityRecovery.enroll(self.credential(scope),
                consent: self.consent(scope), provider: provider)
        }
    }

    func testWrongProviderIsRejectedBeforeDispatch() async throws {
        let scope = try scope(), provider = Provider()
        await expect(.wrongProvider) {
            _ = try await AnyManagedIdentityRecovery.enroll(self.credential(scope),
                consent: self.consent(scope, "foreign-provider"), provider: provider)
        }
        let count = await provider.count
        XCTAssertEqual(count, 0)
    }

    func testRecoveredForeignAccountAndScopeAreRejected() async throws {
        let scope = try scope(), provider = Provider()
        await provider.override(try credential(scope, account: "Aforeign"))
        await expect(.wrongAccount) {
            _ = try await AnyManagedIdentityRecovery.recover(scope: scope, accountID: "Asynthetic",
                consent: self.consent(scope), provider: provider)
        }
        await provider.override(try credential(self.scope("foreign")))
        await expect(.invalidScope) {
            _ = try await AnyManagedIdentityRecovery.recover(scope: scope, accountID: "Asynthetic",
                consent: self.consent(scope), provider: provider)
        }
    }

    func testRevokedRecoveryCannotBeResurrectedByRetry() async throws {
        let scope = try scope(), record = try credential(scope), provider = Provider()
        _ = try await AnyManagedIdentityRecovery.enroll(record, consent: consent(scope), provider: provider)
        try await provider.revoke(record.binding)
        await expect(.revoked) {
            _ = try await AnyManagedIdentityRecovery.enroll(record, consent: self.consent(scope), provider: provider)
        }
        await expect(.revoked) {
            _ = try await AnyManagedIdentityRecovery.recover(scope: scope, accountID: record.binding.accountID,
                consent: self.consent(scope), provider: provider)
        }
    }

    func testJSONEscapeExpansionIsRejectedBeforeProviderDispatch() async throws {
        let scope = try scope(), provider = Provider()
        let expanded = try credential(scope, material: String(repeating: "\u{0001}", count: 4096))
        await expect(.malformedRecord) {
            _ = try await AnyManagedIdentityRecovery.enroll(expanded,
                consent: self.consent(scope), provider: provider)
        }
        let count = await provider.count
        XCTAssertEqual(count, 0, "An unreadable oversized frame must never poison protected recovery.")
    }

    func testUnknownSchemaAndForgedBindingDoNotValidate() throws {
        let record = try credential(scope())
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: record.protectedStorageBytes()) as? [String: Any])
        var binding = try XCTUnwrap(object["binding"] as? [String: Any])
        binding["schemaVersion"] = 2; object["binding"] = binding
        let altered = try JSONDecoder().decode(AnyManagedIdentityCredential.self, from: JSONSerialization.data(withJSONObject: object))
        XCTAssertThrowsError(try altered.validate())
        binding["schemaVersion"] = 1; binding["recordID"] = "forged"; object["binding"] = binding
        let forged = try JSONDecoder().decode(AnyManagedIdentityCredential.self, from: JSONSerialization.data(withJSONObject: object))
        XCTAssertThrowsError(try forged.validate())
    }

    private func expect(_ expected: AnyManagedIdentityError, _ work: () async throws -> Void,
                        file: StaticString = #filePath, line: UInt = #line) async {
        do { try await work(); XCTFail("Expected bounded managed identity error", file: file, line: line) }
        catch { XCTAssertEqual(error as? AnyManagedIdentityError, expected, file: file, line: line) }
    }

    private actor Provider: AnyManagedIdentityRecoveryProvider {
        nonisolated let identifier = "test-provider"
        var records: [String: AnyManagedIdentityCredential] = [:]
        var revoked: Set<String> = []
        var overrideRecord: AnyManagedIdentityCredential?
        var count: Int { records.count }
        func override(_ record: AnyManagedIdentityCredential) { overrideRecord = record }
        func persistIfAbsent(_ credential: AnyManagedIdentityCredential) throws {
            let id = credential.binding.recordID
            guard !revoked.contains(id) else { throw AnyManagedIdentityError.revoked }
            if let existing = records[id], try !existing.isByteIdentical(to: credential) {
                throw AnyManagedIdentityError.conflictingRecord
            }
            records[id] = credential
        }
        func recover(scope: AnyManagedIdentityScope, accountID: String) throws -> AnyManagedIdentityCredential {
            if let overrideRecord { return overrideRecord }
            guard let record = records.values.first(where: { $0.binding.scope == scope && $0.binding.accountID == accountID }) else {
                throw AnyManagedIdentityError.missingRecord
            }
            guard !revoked.contains(record.binding.recordID) else { throw AnyManagedIdentityError.revoked }
            return record
        }
        func availableAccounts(scope: AnyManagedIdentityScope) -> [AnyManagedIdentityBinding] {
            records.values.filter { $0.binding.scope == scope && !revoked.contains($0.binding.recordID) }.map(\.binding)
        }
        func revoke(_ binding: AnyManagedIdentityBinding) { revoked.insert(binding.recordID) }
    }
}
