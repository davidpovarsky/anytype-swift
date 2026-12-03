import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

private actor ManagedV2Journal: AnyNativeCreationJournaling {
    nonisolated let workspace: AnyTorahWorkspace
    private var entries: [String: (AnyNativeCreationIdentity, AnyNativeCreationState)] = [:]
    init(_ workspace: AnyTorahWorkspace) { self.workspace = workspace }
    func reserve(_ identity: AnyNativeCreationIdentity) throws -> AnyNativeCreationReservation {
        guard identity.workspace == workspace else { throw AnyHostError.wrongWorkspace }
        if let entry = entries[identity.key] {
            guard entry.0 == identity else { throw AnyNativeCreationError.contentConflict }
            return .init(state: entry.1, ownsDispatch: false)
        }
        entries[identity.key] = (identity, .reserved)
        return .init(state: .reserved, ownsDispatch: true)
    }
    func lookup(_ identity: AnyNativeCreationIdentity) throws -> AnyNativeCreationState? {
        guard identity.workspace == workspace else { throw AnyHostError.wrongWorkspace }
        guard let entry = entries[identity.key] else { return nil }
        guard entry.0 == identity else { throw AnyNativeCreationError.contentConflict }
        return entry.1
    }
    func record(_ state: AnyNativeCreationState, identity: AnyNativeCreationIdentity) throws {
        guard let old = entries[identity.key], old.0 == identity else { throw AnyNativeCreationError.contentConflict }
        if old.1 == state { return }
        if case .verified(let a) = old.1, case .created(let b) = state, a == b { return }
        switch (old.1, state) {
        case (.reserved, .created): break
        case (.created(let a), .verified(let b)) where a == b: break
        default: throw AnyNativeCreationError.contentConflict
        }
        entries[identity.key] = (identity, state)
    }
}

private enum ManagedV2Fault: Error { case lostACK, revoked }

private actor ManagedV2Authority {
    private var valid = true
    func revoke() { valid = false }
    func renew() { valid = true }
    func validate() throws { if !valid { throw ManagedV2Fault.revoked } }
}

/// Controlled response owner for Swift state-machine tests only. Real signed
/// storage, lost native append ACKs, restart and final ACL tests run separately.
private actor ManagedV2Native {
    let plan: AnyManagedNativeCreationPlan
    var state: AnyManagedWorkspaceCreationRecoveryState = .absent
    var loseACK = false
    var disappearBeforeResume = false
    var wrongFingerprint = false
    var wrongUUID = false
    var creates = 0, resumes = 0, gets = 0
    init(_ plan: AnyManagedNativeCreationPlan) { self.plan = plan }
    func configure(state: AnyManagedWorkspaceCreationRecoveryState? = nil,
                   loseACK: Bool = false, disappear: Bool = false,
                   wrongFingerprint: Bool = false, wrongUUID: Bool = false) {
        if let state { self.state = state }
        self.loseACK = loseACK; self.disappearBeforeResume = disappear
        self.wrongFingerprint = wrongFingerprint; self.wrongUUID = wrongUUID
    }
    func counts() -> [Int] { [creates, resumes, gets] }
    func request(_ method: String, _ suffix: [String], _ body: AnyJSON?,
                 authorize: @escaping AnyManagedNativeCreationWorkflow.Authorize) async throws -> AnyJSON {
        try await authorize()
        if method == "GET", suffix == ["creations", plan.logicalID] {
            gets += 1
            return response()
        }
        guard method == "POST", body == plan.body else { throw AnyNativeCreationError.invalidIntent }
        if suffix == ["creations"] { creates += 1; state = .complete }
        else if suffix == ["creations", plan.logicalID, "resume"] {
            resumes += 1
            if disappearBeforeResume {
                state = .absent
                throw AnyEngineError.http(status: 409, code: "managed_creation.intent_absent")
            }
            guard state.canResumeOriginal else { throw AnyNativeCreationError.invalidIntent }
            state = .complete
        } else { throw AnyNativeCreationError.invalidIntent }
        if loseACK { loseACK = false; throw ManagedV2Fault.lostACK }
        return response()
    }
    private func response() -> AnyJSON {
        var fields: [String: AnyJSON] = [
            "contract": .string(AnyManagedNativeCreationPlan.contract),
            "logicalId": .string(wrongUUID ? "78b321d1-95f0-43ae-86e1-4ebd9d01df99" : plan.logicalID),
            "state": .string(state.rawValue)]
        if state != .absent {
            fields["fingerprint"] = .string(wrongFingerprint ? String(repeating: "0", count: 64) : plan.identity.fingerprint)
            fields["objectId"] = .string("native-managed-root")
            if [.complete, .completeModified, .completeDeleted].contains(state) {
                fields["firstParagraphId"] = .string("native-first-paragraph")
            }
        }
        return .object(fields)
    }
}

private func managedV2Workflow(_ journal: any AnyNativeCreationJournaling,
                               _ native: ManagedV2Native,
                               afterACK: @escaping @Sendable () async -> Void = {}) -> AnyManagedNativeCreationWorkflow {
    .init(journal: journal, request: { method, path, body, authorize in
        let value = try await native.request(method, path, body, authorize: authorize)
        if method == "POST" { await afterACK() }
        return value
    })
}

@MainActor
final class AnyManagedNativeCreationWorkflowTests: XCTestCase {
    private func plan(id: UUID = UUID(uuidString: "78b321d1-95f0-43ae-86e1-4ebd9d01df06")!,
                      title: String = "Title", text: String = "e\u{301} שלום 🧪") throws -> AnyManagedNativeCreationPlan {
        try .init(workspace: AnyTorahWorkspace(accountID: "account", spaceID: "space"),
                  creationID: id, title: title, initialParagraph: text)
    }

    func testFingerprintMatchesNativeUTF8VectorsAndDoesNotNormalizeUnicode() throws {
        let decomposed = try plan()
        let composed = try plan(text: "é שלום 🧪")
        XCTAssertEqual(decomposed.identity.fingerprint, "99e3c0bc27649ccd890d2bf1c287bb22270f88368bde3b7b152cf97df639a13c")
        XCTAssertEqual(composed.identity.fingerprint, "636e7e90c7897a5ce2f2f518821e2a4444863e839382d926a294f886b31e2874")
        XCTAssertNotEqual(decomposed.identity.fingerprint, composed.identity.fingerprint)
        XCTAssertEqual(decomposed.logicalID, decomposed.creationID.uuidString.lowercased())
        XCTAssertNoThrow(try plan(title: String(repeating: "א", count: 256)))
        XCTAssertThrowsError(try plan(title: String(repeating: "א", count: 257)))
        XCTAssertThrowsError(try plan(text: String(repeating: "x", count: 65_537)))
        XCTAssertThrowsError(try plan(text: "contains\0nul"))
        XCTAssertThrowsError(try plan(id: UUID(uuidString: "00000000-0000-0000-0000-000000000000")!))
        let metadata = String(decoding: try JSONEncoder().encode(decomposed.identity), as: UTF8.self)
        XCTAssertFalse(metadata.contains(decomposed.initialParagraph))
        XCTAssertFalse(metadata.contains(decomposed.title))
    }

    func testLostSuccessfulACKRecoversWithOnlyMetadataAndNeverRedispatches() async throws {
        let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
        let native = ManagedV2Native(original)
        await native.configure(loseACK: true)
        let workflow = managedV2Workflow(journal, native)
        do { _ = try await workflow.create(original, authorize: {}); XCTFail("ACK was lost") } catch {}
        let saved = try await journal.lookup(original.identity)
        XCTAssertEqual(saved, .reserved)
        let recovered = try await managedV2Workflow(journal, native).recover(original.identity, authorize: {})
        XCTAssertEqual(recovered.state, .complete)
        XCTAssertEqual(recovered.objectID, "native-managed-root")
        XCTAssertEqual(recovered.firstParagraphID, "native-first-paragraph")
        let repeated = try await workflow.create(original, authorize: {})
        XCTAssertEqual(repeated, recovered.receipt)
        let counts = await native.counts()
        XCTAssertEqual(counts, [1, 0, 2])
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .verified("native-managed-root"))
    }

    func testReadOnlyPartialRecoveryAndSeparateExplicitOriginalResume() async throws {
        let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
        let native = ManagedV2Native(original)
        _ = try await journal.reserve(original.identity)
        await native.configure(state: .bootstrapStored)
        let owner = managedV2Workflow(journal, native)
        let partial = try await owner.recover(original.identity, authorize: {})
        XCTAssertTrue(partial.canResumeOriginal)
        XCTAssertNil(partial.receipt)
        let checked = try await owner.reconcile(original, authorize: {})
        XCTAssertNil(checked)
        var counts = await native.counts()
        XCTAssertEqual(counts, [0, 0, 2], "check/reconcile must not POST")
        let resumed = try await owner.resumeOriginal(original, authorize: {})
        XCTAssertEqual(resumed.objectID, partial.objectID)
        XCTAssertEqual(resumed.state, .complete)
        counts = await native.counts()
        XCTAssertEqual(counts, [0, 1, 3], "only explicit existing-intent resume may POST")
    }

    func testAbsentDeletedObsoleteAndLegacyNeverAdmitFreshResume() async throws {
        for state in [AnyManagedWorkspaceCreationRecoveryState.absent, .completeDeleted, .deleted, .obsolete] {
            let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
            let native = ManagedV2Native(original), owner = managedV2Workflow(journal, native)
            _ = try await journal.reserve(original.identity)
            await native.configure(state: state)
            let result = try await owner.recover(original.identity, authorize: {})
            XCTAssertFalse(result.canResumeOriginal)
            XCTAssertNil(result.receipt)
            do { _ = try await owner.resumeOriginal(original, authorize: {}); XCTFail("terminal/absent cannot resume") } catch {}
            let counts = await native.counts()
            XCTAssertEqual(Array(counts.prefix(2)), [0, 0])
        }
        let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
        let native = ManagedV2Native(original), owner = managedV2Workflow(journal, native)
        do { _ = try await owner.resumeOriginal(original, authorize: {}); XCTFail("missing protected reservation") } catch {}
        let legacy = try AnyNativeCreationIdentity(workspace: original.identity.workspace,
            mutationID: original.identity.mutationID, kind: "managedDocumentWorkflow",
            fingerprint: original.identity.fingerprint)
        _ = try await journal.reserve(legacy)
        do { _ = try await owner.recover(legacy, authorize: {}); XCTFail("legacy metadata cannot adopt v2") } catch {}
        let counts = await native.counts()
        XCTAssertEqual(counts, [0, 0, 0])
    }

    func testGETToResumeAbsenceRaceNeverFallsBackToCreate() async throws {
        let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
        let native = ManagedV2Native(original), owner = managedV2Workflow(journal, native)
        _ = try await journal.reserve(original.identity)
        await native.configure(state: .paragraphPrepared, disappear: true)
        do { _ = try await owner.resumeOriginal(original, authorize: {}); XCTFail("native intent disappeared") }
        catch { XCTAssertEqual(error as? AnyEngineError, .http(status: 409, code: "managed_creation.intent_absent")) }
        let counts = await native.counts()
        XCTAssertEqual(counts, [0, 1, 1], "no fresh create fallback")
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .created("native-managed-root"))
    }

    func testChangedInputOrWrongNativeIdentityCannotExposeResumableState() async throws {
        let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
        let native = ManagedV2Native(original), owner = managedV2Workflow(journal, native)
        _ = try await journal.reserve(original.identity)
        await native.configure(state: .bootstrapPrepared)
        let changed = try plan(text: "different exact input")
        do { _ = try await owner.resumeOriginal(changed, authorize: {}); XCTFail("input collision") }
        catch { XCTAssertEqual(error as? AnyNativeCreationError, .contentConflict) }
        for wrongUUID in [false, true] {
            await native.configure(state: .bootstrapPrepared,
                                   wrongFingerprint: !wrongUUID, wrongUUID: wrongUUID)
            do { _ = try await owner.recover(original.identity, authorize: {}); XCTFail("native identity differs") } catch {}
        }
        let counts = await native.counts()
        XCTAssertEqual(Array(counts.prefix(2)), [0, 0])
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .reserved, "mismatching GET must not refine protected metadata")
    }

    func testModifiedReceiptIsHistoricalAndVerifiedIntentCannotReplayPartialStore() async throws {
        let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
        let native = ManagedV2Native(original), owner = managedV2Workflow(journal, native)
        _ = try await journal.reserve(original.identity)
        await native.configure(state: .completeModified)
        let result = try await owner.reconcile(original, authorize: {})
        XCTAssertEqual(result?.state, .completeModified)
        let repeated = try await owner.resumeOriginal(original, authorize: {})
        XCTAssertEqual(repeated.state, .completeModified)
        var counts = await native.counts()
        XCTAssertEqual(Array(counts.prefix(2)), [0, 0], "modified creation never replays original input")
        await native.configure(state: .rootPrepared)
        do { _ = try await owner.recover(original.identity, authorize: {}); XCTFail("verified history became partial") } catch {}
        do { _ = try await owner.resumeOriginal(original, authorize: {}); XCTFail("verified history cannot be recreated") } catch {}
        counts = await native.counts()
        XCTAssertEqual(Array(counts.prefix(2)), [0, 0])
    }

    func testLateRevocationRetainsACKBeforeSuppressingDelivery() async throws {
        let original = try plan(), journal = ManagedV2Journal(try plan().identity.workspace)
        let native = ManagedV2Native(original), authority = ManagedV2Authority()
        let owner = managedV2Workflow(journal, native, afterACK: { await authority.revoke() })
        do {
            _ = try await owner.create(original, authorize: { try await authority.validate() })
            XCTFail("revoked caller must not receive success")
        } catch { XCTAssertTrue(error is ManagedV2Fault) }
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .verified("native-managed-root"))
        await authority.renew()
        let recovered = try await managedV2Workflow(journal, native)
            .recover(original.identity, authorize: { try await authority.validate() })
        XCTAssertEqual(recovered.state, .complete)
        let counts = await native.counts()
        XCTAssertEqual(counts, [1, 0, 1])
    }

    #if canImport(Darwin)
    func testProtectedJournalReopenKeepsV2AndLegacyDistinctWithoutInput() async throws {
        let original = try plan()
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent("managed-v2-journal-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
                                               attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try AnyProtectedCreationJournal.openForTesting(workspace: original.identity.workspace, parent: parent)
        _ = try await journal.reserve(original.identity)
        let legacy = try AnyNativeCreationIdentity(workspace: original.identity.workspace,
            mutationID: String(repeating: "1", count: 32), kind: "managedDocumentWorkflow",
            fingerprint: String(repeating: "2", count: 64))
        _ = try await journal.reserve(legacy)
        await journal.close()
        let reopened = try AnyProtectedCreationJournal.openForTesting(workspace: original.identity.workspace, parent: parent)
        let native = ManagedV2Native(original)
        await native.configure(state: .complete)
        let recovered = try await managedV2Workflow(reopened, native).recover(original.identity, authorize: {})
        XCTAssertEqual(recovered.state, .complete)
        let records = try await reopened.records(kind: AnyManagedNativeCreationPlan.journalKind)
        let old = try await reopened.records(kind: "managedDocumentWorkflow")
        XCTAssertEqual(records.count, 1); XCTAssertEqual(old.count, 1)
        XCTAssertEqual(records[0].identity, original.identity)
        XCTAssertEqual(old[0].state, .reserved)
        let encoded = try JSONEncoder().encode(records[0].identity)
        XCTAssertFalse(String(decoding: encoded, as: UTF8.self).contains(original.initialParagraph))
        await reopened.close()
    }
    #endif
}
