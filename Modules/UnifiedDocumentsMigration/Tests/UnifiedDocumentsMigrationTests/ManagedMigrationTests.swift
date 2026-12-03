import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
import UnifiedDocumentsSDK
@testable import PinkhaAnyHost
@testable import UnifiedDocumentsMigration

@MainActor
final class ManagedMigrationTests: XCTestCase {
    func testUnsupportedGraphsAndMissingConsentCauseNoManagedWrites() async throws {
        let fixture = try SourceFixture()
        XCTAssertThrowsError(try UnifiedManagedMigrationConsent(source: fixture.reference, consentID: UUID(),
            serverReadableContentAcknowledged: true, serverReadableBackupAcknowledged: false,
            sourceRetentionAcknowledged: true))
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        var cases: [MigrationSourceArchive] = []
        var blank = fixture.object.object!
        blank["any"] = .object(["type": .string("page"), "name": .string("   " )])
        cases.append(fixture.archive(object: .object(blank)))
        var styled = fixture.block.object!
        styled["style"] = .object(["pinkhaWritingDirection": .string("rightToLeft")])
        cases.append(fixture.archive(block: .object(styled)))
        var unknown = fixture.object.object!
        unknown["custom"] = .object(["keep": .string("opaque")])
        cases.append(fixture.archive(object: .object(unknown)))
        cases.append(fixture.archive(history: .object(["changes": .array([
            .object(["dataset": .string("old_chat_messages"), "groupSize": .integer(1),
                     "version": .string("history-other")])])])))
        cases.append(fixture.archive(history: .object([
            "changes": fixture.history["changes"]!, "cursor": .string("more-history")])))
        cases.append(fixture.archive(files: .object(["files": .array([.object(["fileId": .string("attached")])])])))
        for source in cases {
            let backend = TestMigrationBackend(source: source)
            let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                     authority: TestAuthority())
            do {
                _ = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                       consent: fixture.consent())
                XCTFail("Unsupported source was accepted.")
            } catch is UnifiedManagedMigrationFailure {}
            let counts = await backend.counts()
            XCTAssertEqual(counts.created, 0)
            XCTAssertEqual(counts.attached, 0)
        }
    }

    func testOriginalDynamicEditorSchemaPreservesClosedParagraphAdmission() async throws {
        let fixture = try SourceFixture()
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let canonical: AnyJSON = .object(["datasets": .array([
            .object(["collection": .string("editor_blocks"), "module": .string("editor"),
                     "dynamic": .bool(true)])])])
        let backend = TestMigrationBackend(source: fixture.archive(typeDatasets: canonical))
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority())
        let plan = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                     consent: fixture.consent())
        let receipt = try await coordinator.prepare(plan)
        XCTAssertEqual(receipt.sourceArchiveSHA256, AnyContentDigest.sha256(plan.archive))
        XCTAssertEqual(try plan.validatedArchive().typeDatasets, canonical)
        let counts = await backend.counts()
        XCTAssertEqual(counts.created, 1)
        XCTAssertEqual(counts.attached, 1)

        // The native schema permits future keys. Their presence in this source
        // remains a rejection before reservation or any managed content write.
        var extendedBlock = fixture.block.object!
        extendedBlock["futureNativeComponent"] = .object(["keep": .string("opaque")])
        let foreign: AnyJSON = .object(["datasets": .array([
            .object(["collection": .string("editor_blocks"), "module": .string("editor"),
                     "dynamic": .bool(true)]),
            .object(["collection": .string("custom_rows"), "module": .string("records"),
                     "dynamic": .bool(true)])])])
        for source in [
            fixture.archive(block: .object(extendedBlock), typeDatasets: canonical),
            fixture.archive(typeDatasets: foreign)
        ] {
            let refusedBackend = TestMigrationBackend(source: source)
            let refused = try UnifiedManagedMigrationCoordinator(backend: refusedBackend, journal: view,
                                                                 authority: TestAuthority())
            do {
                _ = try await refused.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                  consent: fixture.consent())
                XCTFail("Dynamic schema admitted unsupported source content.")
            } catch is UnifiedManagedMigrationFailure {}
            let rejectedCounts = await refusedBackend.counts()
            XCTAssertEqual(rejectedCounts.created, 0)
            XCTAssertEqual(rejectedCounts.attached, 0)
        }
    }

    func testPreparationAndRollbackAssessmentRetainSourceAndLogicalIdentity() async throws {
        let fixture = try SourceFixture()
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let backend = TestMigrationBackend(source: fixture.archive())
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority())
        let plan = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                     consent: fixture.consent())
        let restored = try JSONDecoder().decode(UnifiedManagedMigrationPlan.self, from: MigrationCodec.encode(plan))
        let receipt = try await coordinator.prepare(restored)
        XCTAssertEqual(receipt.source, fixture.reference)
        XCTAssertEqual(receipt.target.logicalID, fixture.reference.logicalID)
        XCTAssertNotEqual(receipt.target.nativeObjectID, fixture.reference.nativeObjectID)
        XCTAssertEqual(receipt.sourceBlockID, "source-block")
        XCTAssertEqual(receipt.targetBlockID, "target-block")
        XCTAssertEqual(receipt.sourceArchiveSHA256, AnyContentDigest.sha256(plan.archive))
        XCTAssertFalse(receipt.permitsAuthoritySwitch)
        XCTAssertFalse(receipt.provesPeerReplication)
        XCTAssertFalse(receipt.sourceWasDeleted)
        let rollback = try await coordinator.prepareRollback(plan)
        XCTAssertTrue(rollback.requiresOriginalAuthorityLedgerCAS)
        XCTAssertEqual(rollback.preparation.target, receipt.target)
        XCTAssertEqual(try view.entry(plan.migrationID).state, .prepared)
        let replay = try await coordinator.prepare(plan)
        XCTAssertEqual(try MigrationCodec.encode(replay), try MigrationCodec.encode(receipt))
        let counts = await backend.counts()
        XCTAssertEqual(counts.created, 1)
        XCTAssertEqual(counts.attached, 1)
        let backup = try await backend.readBackup(receipt.backup, target: receipt.target)
        XCTAssertEqual(backup, plan.archive)
    }

    func testLostAssetReplyKeepsOriginalCASAcrossProtectedJournalReopen() async throws {
        let fixture = try SourceFixture()
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let backend = TestMigrationBackend(source: fixture.archive(), loseAssetReply: true)
        let plan = try await interruptedPreparation(fixture: fixture, parent: parent, backend: backend)
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let pending = try view.entry(plan.migrationID)
        XCTAssertEqual(pending.state, .preparing)
        XCTAssertNotNil(pending.target)
        XCTAssertNotNil(pending.assetRequest)
        XCTAssertNil(pending.assetReceipt)
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority())
        let receipt = try await coordinator.prepare(plan)
        let counts = await backend.counts()
        XCTAssertEqual(counts.created, 1)
        XCTAssertEqual(counts.attached, 1)
        XCTAssertEqual(counts.assetVersions, ["target-v0", "target-v0"])
        XCTAssertEqual(receipt.targetNativeVersion, "target-v1")
        XCTAssertEqual(try view.entry(plan.migrationID).state, .prepared)
    }

    func testChangedSourceAndUnicodeBytesRefuseBeforeManagedCreation() async throws {
        let fixture = try SourceFixture(text: "caf\u{00e9} — תורה")
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let backend = TestMigrationBackend(source: fixture.archive())
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority())
        let plan = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                     consent: fixture.consent())
        var changed = fixture.block.object!
        // Swift String equality considers these canonically equivalent; the
        // immutable original native bytes must still distinguish them.
        changed["text"] = .string("cafe\u{0301} — תורה")
        await backend.replaceSource(fixture.archive(block: .object(changed)))
        do { _ = try await coordinator.prepare(plan); XCTFail("Changed source bytes were accepted.") }
        catch let error as UnifiedManagedMigrationFailure { XCTAssertEqual(error, .sourceChanged) }
        let counts = await backend.counts()
        XCTAssertEqual(counts.created, 0)
        XCTAssertEqual(counts.attached, 0)
    }

    func testEditedTargetAndCorruptBackupRefuseRollback() async throws {
        let fixture = try SourceFixture()
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let backend = TestMigrationBackend(source: fixture.archive())
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority())
        let plan = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                     consent: fixture.consent())
        _ = try await coordinator.prepare(plan)
        await backend.changeTargetText("עריכה מאוחרת")
        do { _ = try await coordinator.prepareRollback(plan); XCTFail("Later target edits would be lost.") }
        catch let error as UnifiedManagedMigrationFailure { XCTAssertEqual(error, .targetChanged) }
        await backend.changeTargetText(fixture.text)
        await backend.corruptBackup()
        do { _ = try await coordinator.prepareRollback(plan); XCTFail("Corrupt preservation bytes were accepted.") }
        catch let error as UnifiedManagedMigrationFailure { XCTAssertEqual(error, .incompleteReadback) }
    }

    func testAuthorityHoldDenialPrecedesAllManagedWrites() async throws {
        let fixture = try SourceFixture()
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let backend = TestMigrationBackend(source: fixture.archive())
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority(allowed: false))
        let plan = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                     consent: fixture.consent())
        do { _ = try await coordinator.prepare(plan); XCTFail("Missing authority hold was accepted.") }
        catch let error as TestMigrationError { XCTAssertEqual(error, .authorityDenied) }
        let counts = await backend.counts()
        XCTAssertEqual(counts.created, 0)
        XCTAssertEqual(counts.attached, 0)
        XCTAssertThrowsError(try view.entry(plan.migrationID))
    }

    func testOriginalJournalKeepsScopeAndImmutableInputs() throws {
        let fixture = try SourceFixture()
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let id = UUID()
        do {
            let journal = try protectedJournal(fixture, parent: parent)
            XCTAssertThrowsError(try AnyManagedMigrationJournal(journal: journal,
                accountID: "foreign", spaceID: fixture.scope.spaceID))
            let view = try AnyManagedMigrationJournal(journal: journal,
                accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
            _ = try view.capture(migrationID: id, sourceObjectID: "source-native", payload: Data("immutable-plan".utf8))
            XCTAssertThrowsError(try view.bindTarget(id, bytes: Data("premature".utf8)))
            try view.beginPreparation(id)
            try view.bindTarget(id, bytes: Data("original-target".utf8))
            try view.bindAssetRequest(id, bytes: Data("original-cas".utf8))
            XCTAssertThrowsError(try view.bindAssetRequest(id, bytes: Data("fresh-cas".utf8)))
            XCTAssertEqual(try view.entry(id).assetRequest, Data("original-cas".utf8))
            // An overlapping original structural operation uses the same object
            // lock domain. The migration view has no second storage system.
            XCTAssertThrowsError(try journal.reserve(objectID: "source-native",
                operationID: String(repeating: "a", count: 64), kind: "keyboard", request: .object([:])))
            try view.retainAssetReceipt(id, bytes: Data("native-asset".utf8))
            try view.retainVerification(id, bytes: Data("exact-readback".utf8))
        }
        let reopened = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: reopened,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        XCTAssertEqual(try view.entry(id).state, .prepared)
        XCTAssertEqual(try view.entry(id).assetRequest, Data("original-cas".utf8))
        XCTAssertThrowsError(try view.retainVerification(id, bytes: Data("replacement".utf8)))
    }

    func testTamperedPlanIsRejectedBeforeAuthorityOrCreation() async throws {
        let fixture = try SourceFixture()
        let parent = try temporaryParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let backend = TestMigrationBackend(source: fixture.archive())
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority())
        let plan = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                     consent: fixture.consent())
        var fields = try JSONDecoder().decode(AnyJSON.self, from: MigrationCodec.encode(plan)).object!
        fields["archiveSHA256"] = .string(String(repeating: "0", count: 64))
        let tampered = try JSONDecoder().decode(UnifiedManagedMigrationPlan.self,
                                                from: MigrationCodec.encode(AnyJSON.object(fields)))
        do { _ = try await coordinator.prepare(tampered); XCTFail("Tampered plan was accepted.") }
        catch let error as UnifiedManagedMigrationFailure { XCTAssertEqual(error, .invalidPlan) }
        let counts = await backend.counts()
        XCTAssertEqual(counts.created, 0)
    }

    private func interruptedPreparation(fixture: SourceFixture, parent: URL,
                                        backend: TestMigrationBackend) async throws -> UnifiedManagedMigrationPlan {
        let journal = try protectedJournal(fixture, parent: parent)
        let view = try AnyManagedMigrationJournal(journal: journal,
            accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID)
        let coordinator = try UnifiedManagedMigrationCoordinator(backend: backend, journal: view,
                                                                 authority: TestAuthority())
        let plan = try await coordinator.capturePlan(source: fixture.reference, migrationID: UUID(),
                                                     consent: fixture.consent())
        do { _ = try await coordinator.prepare(plan); XCTFail("The injected post-commit loss was not observed.") }
        catch let error as UnifiedManagedMigrationFailure { XCTAssertEqual(error, .unresolvedPreparation) }
        return plan
    }

    private func protectedJournal(_ fixture: SourceFixture, parent: URL) throws -> AnyStructuralIntentJournal {
        try .openForTesting(workspace: .init(accountID: fixture.scope.accountID, spaceID: fixture.scope.spaceID),
                            networkID: "test-network", parent: parent)
    }
    private func temporaryParent() throws -> URL {
        let path = FileManager.default.temporaryDirectory.appendingPathComponent("migration-tests-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: path, withIntermediateDirectories: false,
                                               attributes: [.posixPermissions: 0o700])
        return path
    }
}

private struct SourceFixture: Sendable {
    let scope: UnifiedDocumentScope
    let reference: UnifiedMigrationSourceReference
    let text: String
    init(text: String = "בראשית — מקור עברי מדויק") throws {
        scope = try .init(accountID: "A-synthetic-" + UUID().uuidString,
                          workspaceID: "workspace", spaceID: "space")
        reference = try .init(scope: scope, logicalID: UUID(), nativeObjectID: "source-native")
        self.text = text
    }
    var object: AnyJSON { .object(["id": .string(reference.nativeObjectID), "spaceId": .string(scope.spaceID),
        "any": .object(["type": .string("page"), "name": .string("מקור תורה")]), "_ver": .object([:])]) }
    var block: AnyJSON { .object(["id": .string("source-block"), "type": .string("paragraph"),
        "text": .string(text), "nav": .object(["parentId": .string(""), "pos": .string("a0")]),
        "_ver": .object([:])]) }
    var history: AnyJSON { .object(["changes": .array([
        .object(["version": .string("source-history"), "dataset": .string("editor_blocks"), "groupSize": .integer(1)])
    ])]) }
    func archive(object: AnyJSON? = nil, block: AnyJSON? = nil,
                 history: AnyJSON? = nil, files: AnyJSON? = nil,
                 typeDatasets: AnyJSON? = nil) -> MigrationSourceArchive {
        .init(contract: "original-native-page-source/v1", source: reference, networkID: "test-network",
            nativeVersion: "source-v1", object: object ?? self.object,
            blockQuery: .object(["records": .array([block ?? self.block]), "total": .integer(1), "hasNext": .bool(false)]),
            markdown: (block ?? self.block)["text"]?.string ?? text,
            typeInfo: .object(["id": .string("page"), "builtIn": .bool(true)]),
            typeDatasets: typeDatasets ?? .object(["datasets": .array([
                .object(["collection": .string("editor_blocks"), "module": .string("editor")])])]),
            history: history ?? self.history, files: files ?? .object(["files": .array([])]))
    }
    func consent() throws -> UnifiedManagedMigrationConsent {
        try .init(source: reference, consentID: UUID(), serverReadableContentAcknowledged: true,
                  serverReadableBackupAcknowledged: true, sourceRetentionAcknowledged: true)
    }
}

private enum TestMigrationError: Error, Equatable { case authorityDenied, wrongCAS }

private actor TestAuthority: UnifiedManagedMigrationAuthority {
    let allowed: Bool
    init(allowed: Bool = true) { self.allowed = allowed }
    func requireSourceAuthorityAndStagingHold(for plan: UnifiedManagedMigrationPlan) async throws {
        guard allowed else { throw TestMigrationError.authorityDenied }
    }
}

/// A protocol fault fixture only; it is never used or described as a native
/// runtime, a real ledger or cross-device acceptance.
private actor TestMigrationBackend: MigrationBackend {
    nonisolated let scope: UnifiedDocumentScope
    nonisolated let networkID = "test-network"
    var source: MigrationSourceArchive
    var target: MigrationTargetRead?
    var backupBytes: Data?
    var firstAssetRequest: Data?
    var loseAssetReply: Bool
    var creations = 0
    var attachments = 0
    var versions: [String] = []
    init(source: MigrationSourceArchive, loseAssetReply: Bool = false) {
        self.scope = source.source.scope; self.source = source; self.loseAssetReply = loseAssetReply
    }
    struct Counts: Sendable { let created: Int; let attached: Int; let assetVersions: [String] }
    func counts() -> Counts { .init(created: creations, attached: attachments, assetVersions: versions) }
    func capture(_ source: UnifiedMigrationSourceReference) async throws -> MigrationSourceArchive { self.source }
    func replaceSource(_ source: MigrationSourceArchive) { self.source = source }
    func create(_ source: MigrationSourceArchive, resumeOriginal: Bool) async throws -> UnifiedDocumentReference {
        if let target { return target.reference }
        let reference = try UnifiedDocumentReference(scope: scope, logicalID: source.source.logicalID,
                                                     nativeObjectID: "target-native")
        var object = source.object.object!
        object["id"] = .string(reference.nativeObjectID)
        var block = source.firstBlock.object!
        block["id"] = .string("target-block")
        target = .init(reference: reference, nativeVersion: "target-v0", object: .object(object),
                       blocks: [.object(block)], assets: [])
        creations += 1
        return reference
    }
    func read(_ target: UnifiedDocumentReference) async throws -> MigrationTargetRead {
        guard let current = self.target, current.reference == target else {
            throw UnifiedManagedMigrationFailure.incompleteReadback
        }
        return current
    }
    func attach(_ request: MigrationAssetRequest, bytes: Data) async throws -> AnyManagedAssetReference {
        versions.append(request.originalNativeVersion)
        let encoded = try MigrationCodec.encode(request)
        if let firstAssetRequest {
            guard firstAssetRequest == encoded, let asset = target?.assets.first else { throw TestMigrationError.wrongCAS }
            return asset
        }
        guard let current = target, current.nativeVersion == request.originalNativeVersion else {
            throw TestMigrationError.wrongCAS
        }
        let identity = ["pinkha-managed-asset-v1", scope.accountID, scope.spaceID,
            request.target.nativeObjectID, request.operationID.uuidString.lowercased()].joined(separator: "\u{0}")
        let asset = try AnyManagedAssetReference(fileID: AnyContentDigest.sha256(Data(identity.utf8)),
            objectID: request.target.nativeObjectID, name: request.name, mime: request.mime,
            size: request.size, sha256: request.sha256)
        firstAssetRequest = encoded; backupBytes = bytes; attachments += 1
        target = .init(reference: current.reference, nativeVersion: "target-v1", object: current.object,
                       blocks: current.blocks, assets: [asset])
        if loseAssetReply { loseAssetReply = false; throw UnifiedManagedMigrationFailure.unresolvedPreparation }
        return asset
    }
    func readBackup(_ backup: AnyManagedAssetReference, target: UnifiedDocumentReference) async throws -> Data {
        guard let backupBytes else { throw UnifiedManagedMigrationFailure.incompleteReadback }
        return backupBytes
    }
    func corruptBackup() { backupBytes = Data("corrupt".utf8) }
    func changeTargetText(_ text: String) {
        guard let current = target else { return }
        var block = current.blocks[0].object!
        block["text"] = .string(text)
        target = .init(reference: current.reference, nativeVersion: current.nativeVersion, object: current.object,
                       blocks: [.object(block)], assets: current.assets)
    }
}
