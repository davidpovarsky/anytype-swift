#if PINKHA_MANAGED_UNIFIED_ACCEPTANCE
import Foundation
import Security
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyRuntime
import PinkhaManagedIdentity
@testable import PinkhaAnyNative

/// Real Keychain + original native account/session, with synthetic data only.
/// This proves independent provider recovery after loss of the device-only
/// cache. It does not assert cross-device iCloud replication.
@MainActor
final class AnyManagedIdentityNativeTests: XCTestCase {
    func testManagedRecoveryRecreatesOriginalNativeOwnerWithoutPhraseAcknowledgement() async throws {
        let run = UUID().uuidString.lowercased()
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("managed-identity-" + run, isDirectory: true)
        let localService = "io.pinkha.managed.identity.local." + run
        let replacementService = "io.pinkha.managed.identity.replacement." + run
        let recoveryService = "io.pinkha.managed.identity.tests." + run
        let provider = try AnyManagedKeychainIdentityRecovery(service: recoveryService)
        let scope = try AnyManagedIdentityScope(namespace: "io.pinkha.managed.tests." + run,
                                               networkID: Self.networkID)
        let consent = try AnyManagedIdentityConsent(scope: scope, providerID: provider.identifier,
            serverReadableContentAcknowledged: true, protectedIdentityRecoveryAcknowledged: true)
        let first = try AnyNativeApplication(dataDirectory: directory, credentialService: localService)
        let replacement = try AnyNativeApplication(dataDirectory: directory, credentialService: replacementService)
        var accounts: [String] = []
        do {
            try await first.start(network: .custom(nodeconfYAML: Self.offlineNetwork))
            let created = try await first.createManagedAccount(scope: scope, consent: consent, recovery: provider)
            accounts.append(created.account.id)
            XCTAssertFalse(created.account.needsRecoveryBackup)
            XCTAssertEqual(created.account.managedRecovery, created.recovery.binding)
            XCTAssertFalse(created.recovery.provesCrossDeviceReplication)
            let spaceID = try await first.createSpace(name: "Synthetic managed identity")
            let owner = try await first.connectSpace(id: spaceID)
            let service = try await AnyManagedWorkspaceService.attach(client: owner.client,
                session: owner.session, journal: owner.journal, objects: owner.objects,
                blocks: owner.blocks, expectedNetworkID: Self.networkID)
            let creationID = UUID()
            let document = try await service.create(creationID: creationID,
                title: "שחזור זהות מנוהלת", initialParagraph: "אותו חשבון, אותו מסמך — בלי להציג מילים")
            let generation = owner.session.generation
            await first.stop()

            // This device-only cache is the sole deletion target. The separate
            // synchronizable provider and original native store remain intact.
            let localVault = try AnyNativeCredentialVault(service: localService)
            try localVault.remove(accountID: created.account.id)
            XCTAssertTrue(try localVault.allMetadata().isEmpty)
            let recoveredMetadata = try await provider.availableAccounts(scope: scope)
            XCTAssertEqual(recoveredMetadata.map(\.accountID), [created.account.id])

            try await replacement.start(network: .custom(nodeconfYAML: Self.offlineNetwork))
            let restored = try await replacement.restoreManagedAccount(accountID: created.account.id,
                scope: scope, consent: consent, recovery: provider)
            XCTAssertEqual(restored.account.id, created.account.id)
            XCTAssertFalse(restored.account.needsRecoveryBackup)
            let reopened = try await replacement.connectSpace(id: spaceID)
            XCTAssertNotEqual(reopened.session.generation, generation)
            XCTAssertEqual(reopened.workspace.accountID, created.account.id)
            XCTAssertEqual(reopened.workspace.spaceID, spaceID)
            let reopenedService = try await AnyManagedWorkspaceService.attach(client: reopened.client,
                session: reopened.session, journal: reopened.journal, objects: reopened.objects,
                blocks: reopened.blocks, expectedNetworkID: Self.networkID)
            let listed = try await reopenedService.list()
            XCTAssertEqual(listed.documents.map(\.id), [document.objectID])
            let receipt = try await reopenedService.creationRecovery(creationID: creationID)
            XCTAssertEqual(receipt.receipt?.objectID, document.objectID)

            try await replacement.signOut()
            let wrongScope = try AnyManagedIdentityScope(namespace: scope.namespace, networkID: "Nforeign")
            let wrongConsent = try AnyManagedIdentityConsent(scope: wrongScope, providerID: provider.identifier,
                serverReadableContentAcknowledged: true, protectedIdentityRecoveryAcknowledged: true)
            do {
                _ = try await replacement.restoreManagedAccount(accountID: created.account.id,
                    scope: wrongScope, consent: wrongConsent, recovery: provider)
                XCTFail("Recovery cannot enter a different native network.")
            } catch let error as AnyManagedIdentityError { XCTAssertEqual(error, .wrongNetwork) }

            try await provider.revoke(created.recovery.binding)
            do {
                _ = try await replacement.restoreManagedAccount(accountID: created.account.id,
                    scope: scope, consent: consent, recovery: provider)
                XCTFail("A revoked recovery record must not restore a native account.")
            } catch let error as AnyManagedIdentityError { XCTAssertEqual(error, .revoked) }
            do {
                _ = try await replacement.completeManagedRecovery(accountID: created.account.id,
                    scope: scope, consent: consent, recovery: provider)
                XCTFail("A cached credential retry must not recreate a revoked recovery record.")
            } catch let error as AnyManagedIdentityError { XCTAssertEqual(error, .revoked) }

            // Existing non-managed onboarding keeps its explicit backup guard.
            let ordinary = try await replacement.createAccount()
            accounts.append(ordinary.id)
            XCTAssertTrue(ordinary.needsRecoveryBackup)
            XCTAssertNil(ordinary.managedRecovery)
            do {
                _ = try await replacement.listSpaces()
                XCTFail("Original account creation must retain its backup requirement.")
            } catch let error as AnyNativeApplicationError { XCTAssertEqual(error, .recoveryBackupRequired) }
            await replacement.stop()
        } catch {
            await first.stop(); await replacement.stop()
            for id in accounts {
                try? AnyNativeCredentialVault(service: localService).remove(accountID: id)
                try? AnyNativeCredentialVault(service: replacementService).remove(accountID: id)
                try? await AnyProtectedCreationJournal.removeAccountData(accountID: id)
            }
            Self.removeSyntheticProvider(service: recoveryService)
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
        for id in accounts {
            try AnyNativeCredentialVault(service: localService).remove(accountID: id)
            try AnyNativeCredentialVault(service: replacementService).remove(accountID: id)
            try await AnyProtectedCreationJournal.removeAccountData(accountID: id)
        }
        Self.removeSyntheticProvider(service: recoveryService)
        try FileManager.default.removeItem(at: directory)
    }

    func testLegacyCredentialAndAccountMetadataStillDecodeWithoutManagedFields() throws {
        let bytes = Data("""
        {"version":1,"accountID":"Alegacy","derivationIndex":1,"mnemonic":"synthetic material","needsRecoveryBackup":true}
        """.utf8)
        let credential = try JSONDecoder().decode(AnyNativeCredential.self, from: bytes)
        XCTAssertTrue(credential.needsRecoveryBackup)
        XCTAssertNil(credential.managedRecovery)
        let metadata = try JSONDecoder().decode(AnyNativeAccount.self,
            from: Data(#"{"id":"Alegacy","derivationIndex":1,"needsRecoveryBackup":true}"#.utf8))
        XCTAssertNil(metadata.managedRecovery)
    }

    private static func removeSyntheticProvider(service: String) {
        precondition(service.hasPrefix("io.pinkha.managed.identity.tests."))
        let query: [CFString: Any] = [kSecClass: kSecClassGenericPassword,
            kSecAttrService: service, kSecAttrSynchronizable: true]
        SecItemDelete(query as CFDictionary)
    }

    private static let networkID = "N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD"
    private static let offlineNetwork = """
    networkId: N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD
    nodes:
      - peerId: FAKE_PEER_ID1
        addresses: [127.0.0.1:1]
        types: [tree]
      - peerId: FAKE_PEER_ID2
        addresses: [127.0.0.1:1]
        types: [file]
      - peerId: FAKE_PEER_ID3
        addresses: [127.0.0.1:1]
        types: [coordinator]
      - peerId: FAKE_PEER_ID4
        addresses: [127.0.0.1:1]
        types: [consensus]
    """
}
#endif
