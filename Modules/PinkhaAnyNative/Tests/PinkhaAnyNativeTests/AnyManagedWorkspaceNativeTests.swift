#if PINKHA_MANAGED_UNIFIED_ACCEPTANCE
import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import PinkhaAnyUI
import PinkhaAnyRuntime
@testable import PinkhaAnyNative

/// Real existing application/Keychain/Space/journal owners and combined native
/// HTTP. This is a disposable owner acceptance, not the two-app UI acceptance.
@MainActor
final class AnyManagedWorkspaceNativeTests: XCTestCase {
    func testRealManagedCreationDiscoveryOwnerCloseAndProtectedJournalReopen() async throws {
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaUnifiedV1)
        XCTAssertTrue(AnyEmbeddedBuild.linked.supportsNativeApplication)
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("managed-product-owner-" + UUID().uuidString, isDirectory: true)
        let credentialService = "io.pinkha.managed.product.tests." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory, credentialService: credentialService)
        var accountID: String?
        var mounted: AnyNativeManagedWorkspace?
        let creationID = UUID()
        let title = "מסמך משותף דרך בעל החשבון"
        let paragraph = "פסקה ראשונה: Notebook ↔ Pinkha"
        do {
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let account = try await application.createAccount()
            accountID = account.id
            XCTAssertTrue(account.needsRecoveryBackup)
            let recoveryPhrase = try await application.recoveryPhrase(accountID: account.id)
            XCTAssertFalse(recoveryPhrase.isEmpty)
            // Only this disposable QA account acknowledges its existing recovery
            // guard. Managed no-phrase product sign-in is a separate open gate.
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            let spaceID = try await application.createSpace(name: "Disposable managed product owner")
            let owner = try await application.connectSpace(id: spaceID)
            let first = try await mount(application: application, owner: owner)
            mounted = first
            var consumerRevoked = false
            _ = try first.register(revoke: { consumerRevoked = true }, drain: {})
            let receipt = try await first.create(creationID: creationID, title: title,
                                                  initialParagraph: paragraph)
            XCTAssertEqual(receipt.creationID, creationID)
            XCTAssertFalse(receipt.objectID.isEmpty)
            XCTAssertFalse(receipt.firstParagraphID.isEmpty)
            XCTAssertEqual(receipt.state, .complete)
            let recoveredWithoutInput = try await first.creationRecovery(creationID: creationID)
            XCTAssertEqual(recoveredWithoutInput.receipt, receipt)
            XCTAssertFalse(recoveredWithoutInput.canResumeOriginal)
            let historicalResume = try await first.resumeOriginalCreation(creationID: creationID,
                title: title, initialParagraph: paragraph)
            XCTAssertEqual(historicalResume, receipt)
            let repeated = try await first.create(creationID: creationID, title: title,
                                                   initialParagraph: paragraph)
            XCTAssertEqual(repeated, receipt)
            let reconciled = try await first.reconcile(creationID: creationID, title: title,
                                                        initialParagraph: paragraph)
            XCTAssertEqual(reconciled, receipt)
            do {
                _ = try await first.create(creationID: creationID, title: title + " changed",
                                           initialParagraph: paragraph)
                XCTFail("An existing creation identity accepted different content.")
            } catch let error as AnyNativeCreationError {
                XCTAssertEqual(error, .contentConflict)
            }

            let ordinary = try AnyNativeObjectCreationIntent(workspace: owner.workspace,
                mutationID: UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                typeID: "page", initialProperties: .object([
                    "any": .object(["name": .string("Ordinary encrypted control")])]))
            let ordinaryID = try await owner.session.perform { lease in
                try await owner.objects.ensureObject(ordinary, authorize: { try await lease.validate() })
            }
            let page = try await first.list()
            XCTAssertEqual(page.documents.map(\.id), [receipt.objectID])
            XCTAssertEqual(page.documents.first?.title, title)
            XCTAssertFalse(page.documents.contains { $0.id == ordinaryID })
            XCTAssertNil(page.nextCursor)
            let pending = try await first.pendingCreations()
            XCTAssertTrue(pending.isEmpty)

            await first.requestClose()
            XCTAssertTrue(consumerRevoked)
            XCTAssertFalse(first.isCurrent)
            let closedOwner = await application.currentWorkspace()
            XCTAssertNil(closedOwner)
            do {
                _ = try await first.list()
                XCTFail("Closed facade returned old-account content.")
            } catch let error as AnyHostError {
                XCTAssertEqual(error, .sessionClosed)
            }

            await application.stop()
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let restoredAccount = try await application.openSavedAccount(id: account.id)
            XCTAssertEqual(restoredAccount.id, account.id)
            XCTAssertFalse(restoredAccount.needsRecoveryBackup)
            let reopenedOwner = try await application.connectSpace(id: spaceID)
            let reopened = try await mount(application: application, owner: reopenedOwner)
            mounted = reopened
            XCTAssertNotEqual(first.scope.generation, reopened.scope.generation)
            let restoredReceipt = try await reopened.reconcile(creationID: creationID, title: title,
                                                               initialParagraph: paragraph)
            XCTAssertEqual(restoredReceipt, receipt)
            let restoredMetadata = try await reopened.creationRecovery(creationID: creationID)
            XCTAssertEqual(restoredMetadata.receipt, receipt)
            XCTAssertEqual(restoredMetadata.state, .complete)
            let restoredPage = try await reopened.list()
            XCTAssertEqual(restoredPage.documents.map(\.id), [receipt.objectID])
            XCTAssertEqual(restoredPage.documents.first?.title, title)
            let restoredPending = try await reopened.pendingCreations()
            XCTAssertTrue(restoredPending.isEmpty)
            // The old owner's close closure must not close a newly selected owner.
            await first.requestClose()
            XCTAssertTrue(reopened.isCurrent)
            try await reopened.validate()
            let stillCurrent = await application.currentWorkspace()
            XCTAssertTrue(stillCurrent?.session === reopenedOwner.session)

            await reopened.requestClose()
            await application.stop()
            try AnyNativeCredentialVault(service: credentialService).remove(accountID: account.id)
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            try FileManager.default.removeItem(at: directory)
        } catch {
            await mounted?.requestClose()
            await application.stop()
            if let accountID {
                try? AnyNativeCredentialVault(service: credentialService).remove(accountID: accountID)
                try? await AnyProtectedCreationJournal.removeAccountData(accountID: accountID)
            }
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }

    private func mount(application: AnyNativeApplication,
                       owner: AnyNativeWorkspaceOwner) async throws -> AnyNativeManagedWorkspace {
        let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
        let service = try await AnyManagedWorkspaceService.attach(client: owner.client,
            session: owner.session, journal: owner.journal, objects: owner.objects,
            blocks: owner.blocks, expectedNetworkID: networkID)
        let lifetime = AnyUIPresentationLifetime()
        return try AnyNativeManagedWorkspace(service: service, displayName: "Disposable managed Space",
            lifetime: lifetime, closeWorkspace: {
                guard let current = await application.currentWorkspace(),
                      current.session === owner.session else { return }
                lifetime.revoke()
                await lifetime.drain()
                try? await application.closeSpace()
            })
    }

    // Existing native placeholder network; the test creates only disposable local
    // account/Space state. Recovery material is neither logged nor persisted by
    // the test outside the actual owner-controlled Keychain/native stores.
    private static let offlineNodeConfiguration = """
    networkId: N9DU6hLkTAbvcpji3TCKPPd3UQWKGyzUxGmgJEyvhByqAjfD
    nodes:
      - peerId: FAKE_PEER_ID1
        addresses: [lol1-any-sync-node1.somefakesite.com:6666]
        types: [tree]
      - peerId: FAKE_PEER_ID2
        addresses: [lol1-file13.somefakesite.com:6666]
        types: [file]
      - peerId: FAKE_PEER_ID3
        addresses: [lol1-coord1.somefakesite.com:6666]
        types: [coordinator]
      - peerId: FAKE_PEER_ID4
        addresses: [lol1-cons1.somefakesite.com:6666]
        types: [consensus]
    """
}
#endif
