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
    // Metadata only. Original synthetic credentials remain in the existing
    // service-scoped Keychain item; neither a phrase nor raw account data is
    // exported into the failure attachment.
    private var failureEvidence: [String: String] = [:]

    func testOriginalEncryptedSourceManagedPreparationAndRollbackEligibility() async throws {
        XCTAssertEqual(AnyEmbeddedBuild.linked, .pinkhaUnifiedV1)
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("managed-migration-native-" + UUID().uuidString, isDirectory: true)
        let credentialService = "io.pinkha.migration.synthetic." + UUID().uuidString
        var retainedApplication: AnyNativeApplication?
        failureEvidence = [
            "schema": "pinkha-managed-migration-native-failure-v1",
            "nativeDirectory": directory.path,
            "syntheticCredentialService": credentialService,
            "credentialProtection": "original-vault-after-first-unlock-this-device-only",
            "credentialCleanup": "not-attempted",
            "creationJournalCleanup": "not-attempted",
            "structuralJournalCleanup": "not-attempted",
            "nativeDirectoryCleanup": "not-attempted"
        ]
        let title = "מקור תורה למיגרציה"
        let paragraph = "בראשית **native** — Notebook ↔ Pinkha"
        do {
            checkpoint("initialize-original-owner")
            let application = try AnyNativeApplication(dataDirectory: directory, credentialService: credentialService)
            retainedApplication = application
            checkpoint("start-original-runtime")
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            checkpoint("create-original-encrypted-account")
            let account = try await application.createAccount()
            failureEvidence["accountIDSHA256"] = AnyContentDigest.sha256(Data(account.id.utf8))
            XCTAssertTrue(account.needsRecoveryBackup)
            // This disposable ORIGINAL encrypted source account keeps its
            // existing phrase guard. No real account is migrated by the test.
            checkpoint("acknowledge-synthetic-original-recovery")
            try await application.acknowledgeRecoveryBackup(accountID: account.id)
            checkpoint("create-original-space")
            let spaceID = try await application.createSpace(name: "Disposable migration Space")
            checkpoint("connect-original-space")
            let owner = try await application.connectSpace(id: spaceID)
            checkpoint("create-original-source-object")
            let objectIntent = try AnyNativeObjectCreationIntent(workspace: owner.workspace,
                mutationID: UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased(),
                typeID: "page", initialProperties: .object(["any": .object(["name": .string(title)])]))
            let sourceID = try await owner.session.perform { lease in
                try await owner.objects.ensureObject(objectIntent, authorize: { try await lease.validate() })
            }
            checkpoint("create-original-source-paragraph")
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
            failureEvidence["sourceReferenceSHA256"] = try evidenceDigest(sourceReference)
            failureEvidence["sourceBlockIDSHA256"] = AnyContentDigest.sha256(Data(blockID.utf8))
            let plan = try await prepare(application: application, owner: owner,
                                         source: sourceReference, sourceBlockID: blockID)
            checkpoint("stop-original-owner-before-reopen")
            await application.stop()

            checkpoint("restart-original-runtime")
            try await application.start(network: .custom(nodeconfYAML: Self.offlineNodeConfiguration))
            checkpoint("restore-original-protected-account")
            let reopenedAccount = try await application.openSavedAccount(id: account.id)
            XCTAssertEqual(reopenedAccount.id, account.id)
            checkpoint("reconnect-original-space")
            let reopened = try await application.connectSpace(id: spaceID)
            try await verifyAfterOriginalOwnerRestart(application: application, owner: reopened, plan: plan,
                                                       paragraph: paragraph, sourceBlockID: blockID)
            checkpoint("stop-original-owner-after-verification")
            await application.stop()

            // XCTest assertions do not throw. Retain native evidence for an
            // assertion failure too, before deleting any protected fixture data.
            checkpoint("verify-no-recorded-xctest-failures")
            guard let run = testRun, run.totalFailureCount == 0 else {
                throw NativeMigrationAssertionFailure()
            }

            // Keep the original success cleanup. If cleanup itself fails, the
            // metadata distinguishes completed removals from uncertain attempts.
            checkpoint("cleanup-original-synthetic-credential")
            failureEvidence["credentialCleanup"] = "started"
            try AnyNativeCredentialVault(service: credentialService).remove(accountID: account.id)
            failureEvidence["credentialCleanup"] = "completed"
            checkpoint("cleanup-original-creation-journal")
            failureEvidence["creationJournalCleanup"] = "started"
            try await AnyProtectedCreationJournal.removeAccountData(accountID: account.id)
            failureEvidence["creationJournalCleanup"] = "completed"
            checkpoint("cleanup-original-structural-journal")
            failureEvidence["structuralJournalCleanup"] = "started"
            try await AnyStructuralIntentJournal.removeAccountData(accountID: account.id)
            failureEvidence["structuralJournalCleanup"] = "completed"
            checkpoint("cleanup-original-native-directory")
            failureEvidence["nativeDirectoryCleanup"] = "started"
            try FileManager.default.removeItem(at: directory)
            failureEvidence["nativeDirectoryCleanup"] = "completed"
        } catch {
            // Await original shutdown, but keep this fixture's existing native
            // DB, protected credential and both original journals for diagnosis.
            if let application = retainedApplication {
                await application.stop()
                failureEvidence["originalStopReturned"] = "true"
            } else {
                failureEvidence["originalStopReturned"] = "owner-not-created"
            }
            let evidenceDirectory = retainFailure(error, directory: directory)
            throw NativeMigrationRetainedFailure(
                phase: failureEvidence["phase"] ?? "unknown",
                evidenceDirectory: evidenceDirectory.path)
        }
    }

    private func prepare(application: AnyNativeApplication, owner: AnyNativeWorkspaceOwner,
                         source: UnifiedMigrationSourceReference, sourceBlockID: String) async throws -> UnifiedManagedMigrationPlan {
        checkpoint("attach-original-migration-services")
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
        checkpoint("capture-original-source-plan")
        let plan = try await coordinator.capturePlan(source: source, migrationID: migrationID, consent: consent)
        failureEvidence["planSHA256"] = try evidenceDigest(plan)
        failureEvidence["sourceArchiveSHA256"] = AnyContentDigest.sha256(plan.archive)
        checkpoint("prepare-native-managed-target")
        let receipt = try await coordinator.prepare(plan)
        failureEvidence["targetReferenceSHA256"] = try evidenceDigest(receipt.target)
        failureEvidence["targetNativeIDSHA256"] = AnyContentDigest.sha256(Data(receipt.target.nativeObjectID.utf8))
        XCTAssertEqual(receipt.target.logicalID, source.logicalID)
        XCTAssertEqual(receipt.source.nativeObjectID, source.nativeObjectID)
        XCTAssertEqual(receipt.sourceBlockID, sourceBlockID)
        XCTAssertNotEqual(receipt.target.nativeObjectID, source.nativeObjectID)
        XCTAssertFalse(receipt.permitsAuthoritySwitch)
        XCTAssertFalse(receipt.provesPeerReplication)
        let documents = try ManagedDocumentsAdapter(service: service, workspaceID: source.scope.workspaceID)
        checkpoint("read-back-original-managed-backup")
        let backup = try await documents.readAsset(receipt.backup, in: receipt.target)
        XCTAssertEqual(backup, plan.archive)
        checkpoint("verify-retained-encrypted-source")
        let preserved = try await owner.session.perform { try await editor.read(objectID: source.nativeObjectID, lease: $0) }
        XCTAssertEqual(preserved.snapshot.blocks.first?.id, sourceBlockID)
        return plan
    }

    private func verifyAfterOriginalOwnerRestart(application: AnyNativeApplication,
        owner: AnyNativeWorkspaceOwner, plan: UnifiedManagedMigrationPlan,
        paragraph: String, sourceBlockID: String) async throws {
        checkpoint("reattach-original-migration-services")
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
        checkpoint("revalidate-original-preparation")
        let receipt = try await coordinator.revalidatePreparation(plan)
        failureEvidence["revalidatedTargetReferenceSHA256"] = try evidenceDigest(receipt.target)
        checkpoint("prepare-rollback-eligibility")
        let candidate = try await coordinator.prepareRollback(plan)
        XCTAssertTrue(candidate.requiresOriginalAuthorityLedgerCAS)
        XCTAssertEqual(candidate.preparation.target, receipt.target)
        XCTAssertFalse(candidate.sourceWasDeleted)
        let documents = try ManagedDocumentsAdapter(service: service, workspaceID: plan.source.scope.workspaceID)
        checkpoint("read-reopened-managed-target")
        let snapshot = try await documents.read(receipt.target)
        XCTAssertEqual(snapshot.singleParagraphSource, paragraph)
        checkpoint("apply-later-managed-edit")
        let edit = try documents.prepareTextEdit(in: snapshot, blockID: receipt.targetBlockID,
                                                 text: paragraph + " — עריכה מאוחרת", operationID: UUID())
        let changed = try await documents.apply(edit)
        XCTAssertEqual(changed.acknowledgement.strength, .historicalMutation)
        checkpoint("refuse-rollback-after-later-edit")
        do {
            _ = try await coordinator.prepareRollback(plan)
            XCTFail("Rollback eligibility must not discard later managed edits.")
        } catch let error as UnifiedManagedMigrationFailure {
            XCTAssertEqual(error, .targetChanged)
        }
        checkpoint("verify-original-source-after-reopen")
        let preserved = try await owner.session.perform { try await editor.read(objectID: plan.source.nativeObjectID, lease: $0) }
        XCTAssertEqual(preserved.snapshot.blocks.first?.id, sourceBlockID)
        XCTAssertEqual(preserved.snapshot.blocks.first?.text, paragraph)
    }

    private func checkpoint(_ phase: String) {
        failureEvidence["phase"] = phase
    }

    private func evidenceDigest<Value: Encodable>(_ value: Value) throws -> String {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return AnyContentDigest.sha256(try encoder.encode(value))
    }

    private func retainFailure(_ error: Error, directory: URL) -> URL {
        let evidenceDirectory = directory.deletingLastPathComponent()
            .appendingPathComponent(directory.lastPathComponent + ".failure-evidence", isDirectory: true)
        failureEvidence["failureType"] = String(String(reflecting: type(of: error)).prefix(256))
        failureEvidence["nativeDirectoryExistsAtFailureCapture"] =
            String(FileManager.default.fileExists(atPath: directory.path))
        failureEvidence["xctestFailureCountAtCapture"] =
            testRun.map { String($0.totalFailureCount) } ?? "unavailable"
        failureEvidence["failureEvidenceDirectory"] = evidenceDirectory.path
        failureEvidence["scope"] = "synthetic-native-preparation-only-no-authority-switch"
        // This public random service locator permits later owner cleanup through
        // the original vault. Do not read/export its credential for diagnostics.
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .prettyPrinted]
        let metadata = (try? encoder.encode(failureEvidence))
            ?? Data(#"{"schema":"pinkha-managed-migration-native-failure-v1","metadataEncodingFailed":true}"#.utf8)
        var fileVerified = false
        do {
            // A sibling avoids recreating the native directory after a partial
            // cleanup failure and misrepresenting its original existence.
            try FileManager.default.createDirectory(at: evidenceDirectory,
                withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
            let file = evidenceDirectory.appendingPathComponent("failure.json")
            try metadata.write(to: file, options: .atomic)
            try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: file.path)
            fileVerified = try Data(contentsOf: file) == metadata
        } catch {
            // The XCTest attachment remains independent of filesystem delivery.
            // Never mask retention failure by deleting any original fixture data.
        }
        let attachment = XCTAttachment(data: metadata, uniformTypeIdentifier: "public.json")
        attachment.name = "Synthetic native migration failure metadata"
        attachment.lifetime = .keepAlways
        XCTContext.runActivity(named: "Retained migration metadata; file verified: \(fileVerified)") {
            $0.add(attachment)
        }
        return evidenceDirectory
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

private struct NativeMigrationAssertionFailure: Error {}

private struct NativeMigrationRetainedFailure: Error, CustomStringConvertible {
    let phase: String
    let evidenceDirectory: String
    var description: String {
        "Synthetic migration acceptance failed during \(phase); metadata: \(evidenceDirectory)"
    }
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
