import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

#if DEBUG && canImport(Darwin)
/// These tests use the real protected journal, immutable file source and
/// application lease. Controlled transport replies are not native storage,
/// signed-history, HTTP or whole-application acceptance.
private actor ManagedAttachmentReply {
    let asset: AnyManagedAssetReference
    var committed = false
    var loseNextACK = false
    var failReadback = false
    var changeRunAfterReadback = false
    var run = "original-run"
    var sends = 0, statuses = 0, reads = 0
    init(asset: AnyManagedAssetReference) { self.asset = asset }
    func configure(committed: Bool? = nil, loseACK: Bool = false,
                   failReadback: Bool = false, changeRunAfterReadback: Bool = false) {
        if let committed { self.committed = committed }
        loseNextACK = loseACK; self.failReadback = failReadback
        self.changeRunAfterReadback = changeRunAfterReadback
    }
    func currentRun() -> String { run }
    func counts() -> [Int] { [sends, statuses, reads] }
    func request(_ statusOnly: Bool,
                 authorize: @escaping AnyManagedAssetAttachmentWorkflow.Authorize) async throws -> AnyManagedAssetReference {
        try await authorize()
        if statusOnly {
            statuses += 1
            guard committed else { throw AnyEngineError.http(status: 409, code: "asset.unresolved") }
        } else {
            sends += 1; committed = true
        }
        if loseNextACK { loseNextACK = false; throw AnyEngineError.writeUncertain }
        return asset
    }
    func readback(_ value: AnyManagedAssetReference,
                  authorize: @escaping AnyManagedAssetAttachmentWorkflow.Authorize) async throws {
        try await authorize()
        guard value == asset else { throw AnyEngineError.writeUncertain }
        reads += 1
        if failReadback { throw AnyEngineError.malformedResponse("managed asset readback") }
        if changeRunAfterReadback { run = "replacement-run" }
    }
}

private actor ManagedAttachmentJournalFault {
    let journal: AnyProtectedCreationJournal
    var authorizations = 0
    init(_ journal: AnyProtectedCreationJournal) { self.journal = journal }
    func authorize() async {
        authorizations += 1
        if authorizations == 2 { await journal.close() }
    }
}

@MainActor
final class AnyManagedAssetAttachmentRecoveryTests: XCTestCase {
    private struct Fixture: Sendable {
        let directory: URL
        let file: URL
        let bytes: Data
        let plan: AnyManagedAssetAttachmentPlan
        let source: AnyManagedAssetSource
        let identity: AnyNativeCreationIdentity
        let journal: AnyProtectedCreationJournal
        let owner: AnyApplicationSession
        let reply: ManagedAttachmentReply
        let workflow: AnyManagedAssetAttachmentWorkflow
        func attach() async throws -> AnyManagedAssetReference {
            try await owner.perform { lease in
                try await workflow.attach(identity, authorize: { try await lease.validate() })
            }
        }
        func reconcile(_ original: AnyNativeCreationIdentity? = nil) async throws -> AnyManagedAssetReference? {
            let original = original ?? identity
            return try await owner.perform { lease in
                try await workflow.reconcile(original, authorize: { try await lease.validate() })
            }
        }
    }

    private func withFixture(_ body: @MainActor (Fixture) async throws -> Void) async throws {
        let directory = FileManager.default.temporaryDirectory
            .appendingPathComponent("managed-attachment-recovery-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: directory) }
        let file = directory.appendingPathComponent("selected.bin")
        let bytes = Data("same selection: e\u{0301} שָׁלוֹם \u{0} 🧪".utf8)
        try bytes.write(to: file)
        let source = try await AnyManagedAssetSource.read(fileURL: file)
        let workspace = try AnyTorahWorkspace(accountID: "asset-account", spaceID: "asset-space")
        let plan = try AnyManagedAssetAttachmentPlan(workspace: workspace, objectID: "document",
            ifVersion: "original-version", mutationID: UUID(uuidString: "13f11a3b-c3b1-44cc-8811-000000000027")!,
            name: "selected.bin", mime: "application/octet-stream", consent: true)
        let identity = try plan.identity(for: source)
        let journal = try AnyProtectedCreationJournal.openForTesting(workspace: workspace, parent: directory)
        let nativeID = ["pinkha-managed-asset-v1", workspace.accountID, workspace.spaceID,
                        plan.objectID, plan.mutationID.uuidString.lowercased()].joined(separator: "\u{0}")
        let asset = try AnyManagedAssetReference(fileID: AnyContentDigest.sha256(Data(nativeID.utf8)),
            objectID: plan.objectID, name: plan.name, mime: plan.mime, size: source.size, sha256: source.sha256)
        let reply = ManagedAttachmentReply(asset: asset)
        let owner = AnyApplicationSession(workspace: workspace, engineStartedAt: "original-run",
                                         verifyRun: { await reply.currentRun() })
        let workflow = AnyManagedAssetAttachmentWorkflow(journal: journal,
            request: { statusOnly, authorize in try await reply.request(statusOnly, authorize: authorize) },
            readback: { asset, authorize in try await reply.readback(asset, authorize: authorize) })
        let fixture = Fixture(directory: directory, file: file, bytes: bytes, plan: plan, source: source,
            identity: identity, journal: journal, owner: owner, reply: reply, workflow: workflow)
        do {
            try await body(fixture)
            await owner.revokeAndDrain(); await journal.close()
        } catch {
            await owner.revokeAndDrain(); await journal.close()
            throw error
        }
    }

    func testCommittedAttachmentStatusReturnsOriginalReceiptWithoutNewDispatch() async throws {
        try await withFixture { fixture in
            // Frozen vector of c821's original private managedAssetIdentity.
            XCTAssertEqual(fixture.source.size, 41)
            XCTAssertEqual(fixture.source.sha256, "b48e61e29afd1b3815a84841ace6ddc5c484784d20651c6ffe263fb130ae9e9e")
            XCTAssertEqual(fixture.identity.mutationID, "6f30816785c6229428b46574bb24bc3c")
            XCTAssertEqual(fixture.identity.fingerprint, "2322f00c4bb7b91f231fd3a250da6c3056c5207628fe93977d61df362b63fef4")
            let committed = try await fixture.attach()
            let recovered = try await fixture.reconcile()
            XCTAssertEqual(recovered, committed)
            XCTAssertEqual(fixture.source.copyContents(), fixture.bytes)
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [1, 1, 2])
            let records = try await fixture.journal.records(kind: "fileAttachment")
            XCTAssertEqual(records.count, 1)
            XCTAssertEqual(records.first?.identity, fixture.identity)
            XCTAssertEqual(records.first?.state, .verified(committed.fileID))
        }
    }

    func testLostCommittedACKUsesExistingReservedIntentAndNeverSendsAgain() async throws {
        try await withFixture { fixture in
            await fixture.reply.configure(loseACK: true)
            do { _ = try await fixture.attach(); XCTFail("The first receipt was lost") }
            catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
            let pending = try await fixture.journal.lookup(fixture.identity)
            XCTAssertEqual(pending, .reserved)
            let recoveredStatus = try await fixture.reconcile()
            let recovered = try XCTUnwrap(recoveredStatus)
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [1, 1, 1])
            let state = try await fixture.journal.lookup(fixture.identity)
            XCTAssertEqual(state, .verified(recovered.fileID))
        }
    }

    func testMissingLocalIntentDoesNotReserveOrRequestEvenWhenServerHasAReceipt() async throws {
        try await withFixture { fixture in
            await fixture.reply.configure(committed: true)
            let result = try await fixture.reconcile()
            XCTAssertNil(result)
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [0, 0, 0])
            let records = try await fixture.journal.records(kind: "fileAttachment")
            XCTAssertTrue(records.isEmpty)
        }
    }

    func testReservedButUncommittedIntentStaysUnresolvedWithoutFreshDispatch() async throws {
        try await withFixture { fixture in
            _ = try await fixture.journal.reserve(fixture.identity)
            do { _ = try await fixture.reconcile(); XCTFail("Absent native receipt became a write") }
            catch { XCTAssertEqual(error as? AnyEngineError, .http(status: 409, code: "asset.unresolved")) }
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [0, 1, 0])
            let state = try await fixture.journal.lookup(fixture.identity)
            XCTAssertEqual(state, .reserved)
        }
    }

    func testOriginalUUIDRejectsChangedObjectVersionNameMIMEAndBytesBeforeStatus() async throws {
        try await withFixture { fixture in
            _ = try await fixture.attach()
            let original = fixture.plan
            let variants: [(String, String, String, String)] = [
                ("other-document", original.ifVersion, original.name, original.mime),
                (original.objectID, "new-current-version", original.name, original.mime),
                (original.objectID, original.ifVersion, "another-name.bin", original.mime),
                (original.objectID, original.ifVersion, original.name, "text/plain")
            ]
            for (object, version, name, mime) in variants {
                let changed = try AnyManagedAssetAttachmentPlan(workspace: original.workspace,
                    objectID: object, ifVersion: version, mutationID: original.mutationID,
                    name: name, mime: mime, consent: true)
                do { _ = try await fixture.reconcile(changed.identity(for: fixture.source)); XCTFail("Changed input accepted") }
                catch { XCTAssertEqual(error as? AnyNativeCreationError, .contentConflict) }
            }
            try Data("same path, different bytes".utf8).write(to: fixture.file)
            let changedSource = try await AnyManagedAssetSource.read(fileURL: fixture.file)
            do { _ = try await fixture.reconcile(original.identity(for: changedSource)); XCTFail("Changed bytes accepted") }
            catch { XCTAssertEqual(error as? AnyNativeCreationError, .contentConflict) }
            XCTAssertEqual(fixture.source.copyContents(), fixture.bytes)
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [1, 0, 1])
        }
    }

    func testAbsentConsentIsRejectedBeforeAnySourceOrJournalWork() async throws {
        try await withFixture { fixture in
            XCTAssertThrowsError(try AnyManagedAssetAttachmentPlan(workspace: fixture.plan.workspace,
                objectID: fixture.plan.objectID, ifVersion: fixture.plan.ifVersion,
                mutationID: fixture.plan.mutationID, name: fixture.plan.name, mime: fixture.plan.mime, consent: false)) {
                XCTAssertEqual($0 as? AnyEngineError, .invalidOperation("managed asset selection"))
            }
            let counts = await fixture.reply.counts()
            let records = try await fixture.journal.records(kind: "fileAttachment")
            XCTAssertEqual(counts, [0, 0, 0]); XCTAssertTrue(records.isEmpty)
        }
    }

    func testRevokedOriginalOwnerCannotReconcileACommittedReceipt() async throws {
        try await withFixture { fixture in
            _ = try await fixture.attach()
            await fixture.owner.revokeAndDrain()
            do { _ = try await fixture.reconcile(); XCTFail("Replaced the revoked original owner") }
            catch { XCTAssertEqual(error as? AnyHostError, .sessionClosed) }
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [1, 0, 1])
        }
    }

    func testForeignWorkspaceDoesNotUseOriginalJournalOrTransport() async throws {
        try await withFixture { fixture in
            let foreign = try AnyNativeCreationIdentity(
                workspace: AnyTorahWorkspace(accountID: "another-account", spaceID: "asset-space"),
                mutationID: fixture.identity.mutationID, kind: fixture.identity.kind,
                fingerprint: fixture.identity.fingerprint)
            do { _ = try await fixture.reconcile(foreign); XCTFail("Foreign scope reached the journal") }
            catch { XCTAssertEqual(error as? AnyHostError, .wrongWorkspace) }
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [0, 0, 0])
        }
    }

    func testJournalOwnershipLostDuringAuthorizationCannotDispatchStatus() async throws {
        try await withFixture { fixture in
            _ = try await fixture.attach()
            let fault = ManagedAttachmentJournalFault(fixture.journal)
            do {
                _ = try await fixture.workflow.reconcile(fixture.identity, authorize: { await fault.authorize() })
                XCTFail("Authorization outlived the real protected journal owner")
            } catch { XCTAssertEqual(error as? AnyNativeCreationError, .journalUnavailable) }
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [1, 0, 1])
        }
    }

    func testReadbackFailureRetainsReceiptButCannotClaimVerifiedStatus() async throws {
        try await withFixture { fixture in
            _ = try await fixture.journal.reserve(fixture.identity)
            await fixture.reply.configure(committed: true, failReadback: true)
            do { _ = try await fixture.reconcile(); XCTFail("Readback failure was suppressed") }
            catch { XCTAssertEqual(error as? AnyEngineError, .malformedResponse("managed asset readback")) }
            let state = try await fixture.journal.lookup(fixture.identity)
            let asset = await fixture.reply.asset
            XCTAssertEqual(state, .created(asset.fileID))
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [0, 1, 1])
        }
    }

    func testDifferentRecordedFileIDCannotReplaceOriginalReceipt() async throws {
        try await withFixture { fixture in
            _ = try await fixture.journal.reserve(fixture.identity)
            let recorded = String(repeating: "b", count: 64)
            try await fixture.journal.record(.created(recorded), identity: fixture.identity)
            await fixture.reply.configure(committed: true)
            do { _ = try await fixture.reconcile(); XCTFail("Replaced the original recorded file ID") }
            catch { XCTAssertEqual(error as? AnyEngineError, .writeUncertain) }
            let state = try await fixture.journal.lookup(fixture.identity)
            XCTAssertEqual(state, .created(recorded))
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [0, 1, 0])
        }
    }

    func testOwnerChangeAfterReadbackCannotDeliverHistoricalReceipt() async throws {
        try await withFixture { fixture in
            _ = try await fixture.attach()
            await fixture.reply.configure(changeRunAfterReadback: true)
            do { _ = try await fixture.reconcile(); XCTFail("Delivered a receipt after the original run changed") }
            catch { XCTAssertEqual(error as? AnyHostError, .engineRestarted) }
            let active = await fixture.owner.isActive
            XCTAssertFalse(active)
            let counts = await fixture.reply.counts()
            XCTAssertEqual(counts, [1, 1, 2])
        }
    }
}
#endif
