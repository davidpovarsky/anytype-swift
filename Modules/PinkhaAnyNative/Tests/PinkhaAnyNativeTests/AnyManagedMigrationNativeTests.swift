#if PINKHA_MANAGED_UNIFIED_ACCEPTANCE && PINKHA_UNIFIED_SDK_HOSTED_ACCEPTANCE
import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import PinkhaAnyRuntime
import UnifiedDocumentsSDK
import UnifiedDocumentsMigration
@testable import PinkhaAnyNative

/// Real native engine, original account/Space owners, creation/structural
/// journals and managed asset bytes. The test's staging hold is deliberately
/// synthetic; this is not PRO03's three-consumer authority/rollback acceptance.
@MainActor
final class AnyManagedMigrationNativeTests: XCTestCase {
    func testOriginalEncryptedSourceManagedPreparationAndRollbackEligibility() async throws {
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaUnifiedV1)
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("managed-migration-native-" + UUID().uuidString, isDirectory: true)
        let credentialService = "io.pinkha.migration.synthetic." + UUID().uuidString
        let application = try AnyNativeApplication(dataDirectory: directory, credentialService: credentialService)
        var accountID: String?
        let title = "מקור תורה למיגרציה"
        let paragraph = "בראשית **native** — Notebook ↔ Pinkha"
        do {
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let account = try await application.createAccount()
            accountID = account.id
            XCTAssertTrue(account.needsRecoveryBackup)
            // This disposable ORIGINAL encrypted source account keeps its
            // existing phrase guard. No real account is migrated by the test.
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            let spaceID = try await application.createSpace(name: "Disposable migration Space")
            let owner = try await application.connectSpace(id: spaceID)
            let objectIntent = try AnyNativeObjectCreationIntent(workspace: owner.workspace,
                mutationID: UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                typeID: "page", initialProperties: .object(["any": .object(["name": .string(title)])]))
            let sourceID = try await owner.session.perform { lease in
                try await owner.objects.ensureObject(objectIntent, authorize: { try await lease.validate() })
            }
            let blockIntent = try AnyNativeBlockCreationIntent(workspace: owner.workspace,
                mutationID: UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                objectID: sourceID, type: "paragraph", text: paragraph, position: "a0")
            let blockID = try await owner.session.perform { lease in
                try await owner.blocks.ensureBlock(blockIntent, authorize: { try await lease.validate() })
            }
            // Assigned once by this synthetic SOURCE fixture, never by the SDK.
            let sourceReference = try UnifiedMigrationSourceReference(
                scope: .init(accountID: account.id, workspaceID: "synthetic-source-ledger", spaceID: spaceID),
                logicalID: UUID(), nativeObjectID: sourceID)
            let plan = try await prepare(application: application, owner: owner,
                                         source: sourceReference, sourceBlockID: blockID)
            await application.stop()

            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            let reopenedAccount = try await application.openSavedAccount(id: account.id)
            XCTAssertEqual(reopenedAccount.id, account.id)
            let reopened = try await application.connectSpace(id: spaceID)
            try await verifyAfterOriginalOwnerRestart(application: application, owner: reopened, plan: plan,
                                                       paragraph: paragraph, sourceBlockID: blockID)
            await application.stop()
            try AnyNativeCredentialVault(service: credentialService).remove(accountID: account.id)
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            try await AnyStructuralIntentJournal.removeAccountData(accountID: account.id)
            try FileManager.default.removeItem(at: directory)
        } catch {
            await application.stop()
            if let accountID {
                try? AnyNativeCredentialVault(service: credentialService).remove(accountID: accountID)
                try? await AnyProtectedCreationJournal.removeAccountData(accountID: accountID)
                try? await AnyStructuralIntentJournal.removeAccountData(accountID: accountID)
            }
            try? FileManager.default.removeItem(at: directory)
            throw error
        }
    }

    private func prepare(application: AnyNativeApplication, owner: AnyNativeWorkspaceOwner,
                         source: UnifiedMigrationSourceReference, sourceBlockID: String) async throws -> UnifiedManagedMigrationPlan {
        let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
        let editor = try AnyEditorDocumentStore(client: owner.client, workspace: owner.workspace,
                                                allowedTypeIDs: owner.capabilities.allowedTargetTypes)
        let reader = try OriginalNativeParagraphMigrationSource(client: owner.client, session: owner.session,
            store: editor, workspaceID: source.scope.workspaceID, networkID: networkID)
        let service = try await AnyManagedWorkspaceService.attach(client: owner.client, session: owner.session,
            journal: owner.journal, objects: owner.objects, blocks: owner.blocks, expectedNetworkID: networkID)
        let structural = try await AnyStructuralIntentJournal.open(workspace: owner.workspace, networkID: networkID)
        let view = try AnyManagedMigrationJournal(journal: structural,
            accountID: owner.workspace.accountID, spaceID: owner.workspace.spaceID)
        let migrationID = UUID()
        let coordinator = try UnifiedManagedMigrationCoordinator(source: reader, service: service,
            workspaceID: source.scope.workspaceID, journal: view,
            authority: NativeSyntheticMigrationHold(source: source, migrationID: migrationID))
        let consent = try UnifiedManagedMigrationConsent(source: source, consentID: UUID(),
            serverReadableContentAcknowledged: true, serverReadableBackupAcknowledged: true,
            sourceRetentionAcknowledged: true)
        let plan = try await coordinator.capturePlan(source: source, migrationID: migrationID, consent: consent)
        let receipt = try await coordinator.prepare(plan)
        XCTAssertEqual(receipt.target.logicalID, source.logicalID)
        XCTAssertEqual(receipt.source.nativeObjectID, source.nativeObjectID)
        XCTAssertEqual(receipt.sourceBlockID, sourceBlockID)
        XCTAssertNotEqual(receipt.target.nativeObjectID, source.nativeObjectID)
        XCTAssertFalse(receipt.permitsAuthoritySwitch)
        XCTAssertFalse(receipt.provesPeerReplication)
        let documents = try ManagedDocumentsAdapter(service: service, workspaceID: source.scope.workspaceID)
        let backup = try await documents.readAsset(receipt.backup, in: receipt.target)
        XCTAssertEqual(backup, plan.archive)
        let preserved = try await owner.session.perform { try await editor.read(objectID: source.nativeObjectID, lease: $0) }
        XCTAssertEqual(preserved.snapshot.blocks.first?.id, sourceBlockID)
        return plan
    }

    private func verifyAfterOriginalOwnerRestart(application: AnyNativeApplication,
        owner: AnyNativeWorkspaceOwner, plan: UnifiedManagedMigrationPlan,
        paragraph: String, sourceBlockID: String) async throws {
        let networkID = try await application.selectedDestinationNetworkID(expectedSession: owner.session)
        let editor = try AnyEditorDocumentStore(client: owner.client, workspace: owner.workspace,
                                                allowedTypeIDs: owner.capabilities.allowedTargetTypes)
        let reader = try OriginalNativeParagraphMigrationSource(client: owner.client, session: owner.session,
            store: editor, workspaceID: plan.source.scope.workspaceID, networkID: networkID)
        let service = try await AnyManagedWorkspaceService.attach(client: owner.client, session: owner.session,
            journal: owner.journal, objects: owner.objects, blocks: owner.blocks, expectedNetworkID: networkID)
        let structural = try await AnyStructuralIntentJournal.open(workspace: owner.workspace, networkID: networkID)
        let view = try AnyManagedMigrationJournal(journal: structural,
            accountID: owner.workspace.accountID, spaceID: owner.workspace.spaceID)
        let coordinator = try UnifiedManagedMigrationCoordinator(source: reader, service: service,
            workspaceID: plan.source.scope.workspaceID, journal: view,
            authority: NativeSyntheticMigrationHold(source: plan.source, migrationID: plan.migrationID))
        let receipt = try await coordinator.revalidatePreparation(plan)
        let candidate = try await coordinator.prepareRollback(plan)
        XCTAssertTrue(candidate.requiresOriginalAuthorityLedgerCAS)
        XCTAssertEqual(candidate.preparation.target, receipt.target)
        XCTAssertFalse(candidate.sourceWasDeleted)
        let documents = try ManagedDocumentsAdapter(service: service, workspaceID: plan.source.scope.workspaceID)
        let snapshot = try await documents.read(receipt.target)
        XCTAssertEqual(snapshot.singleParagraphSource, paragraph)
        let edit = try documents.prepareTextEdit(in: snapshot, blockID: receipt.targetBlockID,
                                                 text: paragraph + " — עריכה מאוחרת", operationID: UUID())
        let changed = try await documents.apply(edit)
        XCTAssertEqual(changed.acknowledgement.strength, .historicalMutation)
        do {
            _ = try await coordinator.prepareRollback(plan)
            XCTFail("Rollback eligibility must not discard later managed edits.")
        } catch let error as UnifiedManagedMigrationFailure {
            XCTAssertEqual(error, .targetChanged)
        }
        let preserved = try await owner.session.perform { try await editor.read(objectID: plan.source.nativeObjectID, lease: $0) }
        XCTAssertEqual(preserved.snapshot.blocks.first?.id, sourceBlockID)
        XCTAssertEqual(preserved.snapshot.blocks.first?.text, paragraph)
    }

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

/// Test-only reservation for this isolated synthetic source. There is no
/// production authority ledger implementation and no simulated cutover here.
private actor NativeSyntheticMigrationHold: UnifiedManagedMigrationAuthority {
    let source: UnifiedMigrationSourceReference
    let migrationID: UUID
    private var planSHA256: String?
    init(source: UnifiedMigrationSourceReference, migrationID: UUID) {
        self.source = source; self.migrationID = migrationID
    }
    func requireSourceAuthorityAndStagingHold(for plan: UnifiedManagedMigrationPlan) async throws {
        guard plan.source == source, plan.migrationID == migrationID,
              plan.consent.source == source else { throw UnifiedManagedMigrationFailure.wrongScope }
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let digest = AnyContentDigest.sha256(try encoder.encode(plan))
        if let planSHA256 {
            guard planSHA256 == digest else { throw UnifiedManagedMigrationFailure.invalidPlan }
        } else { planSHA256 = digest }
    }
}
#endif
