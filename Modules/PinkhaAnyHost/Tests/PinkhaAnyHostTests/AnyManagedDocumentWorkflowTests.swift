import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

private actor ManagedWorkflowJournal: AnyNativeCreationJournaling {
    nonisolated let workspace: AnyTorahWorkspace
    private var values: [String: (AnyNativeCreationIdentity, AnyNativeCreationState)] = [:]
    init(_ workspace: AnyTorahWorkspace) { self.workspace = workspace }

    func reserve(_ identity: AnyNativeCreationIdentity) throws -> AnyNativeCreationReservation {
        guard identity.workspace == workspace else { throw AnyHostError.wrongWorkspace }
        if let value = values[identity.key] {
            guard value.0 == identity else { throw AnyNativeCreationError.contentConflict }
            return .init(state: value.1, ownsDispatch: false)
        }
        values[identity.key] = (identity, .reserved)
        return .init(state: .reserved, ownsDispatch: true)
    }

    func lookup(_ identity: AnyNativeCreationIdentity) throws -> AnyNativeCreationState? {
        guard identity.workspace == workspace else { throw AnyHostError.wrongWorkspace }
        guard let value = values[identity.key] else { return nil }
        guard value.0 == identity else { throw AnyNativeCreationError.contentConflict }
        return value.1
    }

    func record(_ state: AnyNativeCreationState, identity: AnyNativeCreationIdentity) throws {
        guard let previous = values[identity.key], previous.0 == identity else {
            throw AnyNativeCreationError.contentConflict
        }
        if previous.1 == state { return }
        if case .verified(let a) = previous.1, case .created(let b) = state, a == b { return }
        switch (previous.1, state) {
        case (.reserved, .created): break
        case (.created(let a), .verified(let b)) where a == b: break
        default: throw AnyNativeCreationError.contentConflict
        }
        values[identity.key] = (identity, state)
    }
}

private enum ManagedWorkflowFault: Error { case lostReply, unavailable, revoked }

private actor ManagedWorkflowNative {
    var loseObjectReply = false
    var loseParagraphReply = false
    var objectDispatches = 0
    var paragraphDispatches = 0
    private var objectRow: AnyJSON?
    private var paragraphRow: AnyJSON?

    func loseObjectACK() { loseObjectReply = true }
    func loseParagraphACK() { loseParagraphReply = true }

    func createObject(_ intent: AnyNativeObjectCreationIntent) throws -> String {
        objectDispatches += 1
        objectRow = .object(["id": .string("managed-object"), "spaceId": .string(intent.workspace.spaceID),
            "any": .object(["type": .string("page"), "name": intent.initialProperties["any"]?["name"] ?? .string("")])])
        if loseObjectReply { throw ManagedWorkflowFault.lostReply }
        return "managed-object"
    }

    func readObject(_ id: String) throws -> AnyJSON {
        guard id == "managed-object", let objectRow else { throw ManagedWorkflowFault.unavailable }
        return objectRow
    }

    func createParagraph(_ intent: AnyNativeBlockCreationIntent) throws -> String {
        paragraphDispatches += 1
        var fields = intent.body.object!
        fields["id"] = .string("first-paragraph")
        paragraphRow = .object(fields)
        if loseParagraphReply { throw ManagedWorkflowFault.lostReply }
        return "first-paragraph"
    }

    func readParagraph(_ id: String) throws -> AnyJSON {
        guard id == "first-paragraph", let paragraphRow else { throw ManagedWorkflowFault.unavailable }
        return paragraphRow
    }

    func counts() -> [Int] { [objectDispatches, paragraphDispatches] }
}

private actor ManagedWorkflowAuthority {
    private var current = true
    func revoke() { current = false }
    func reopen() { current = true }
    func validate() throws {
        guard current else { throw ManagedWorkflowFault.revoked }
    }
}

private func managedWorkflow(workspace: AnyTorahWorkspace,
                             journal: ManagedWorkflowJournal, native: ManagedWorkflowNative,
                             afterParagraphConfirmation: @escaping @Sendable () async -> Void = {}) -> AnyManagedDocumentWorkflow {
    let objects = AnyNativeObjectCreator(workspace: workspace, journal: journal,
        dispatch: { intent, authorize in
            try await authorize()
            return try await native.createObject(intent)
        }, inspect: { id in try await native.readObject(id) },
        validateManagedStorage: { _ in })
    let blocks = AnyNativeBlockCreator(workspace: workspace, journal: journal,
        dispatch: { intent, authorize in
            try await authorize()
            return try await native.createParagraph(intent)
        }, inspect: { _, id in try await native.readParagraph(id) })
    return .init(journal: journal, object: { intent, authorize, confirmed in
        try await objects.ensureObject(intent, authorize: authorize, onNativeConfirmed: confirmed)
    }, paragraph: { intent, authorize, confirmed in
        try await blocks.ensureBlock(intent, authorize: authorize, onNativeConfirmed: { id in
            try await confirmed(id)
            await afterParagraphConfirmation()
        })
    })
}

@MainActor
final class AnyManagedDocumentWorkflowTests: XCTestCase {
    private func plan(_ workspace: AnyTorahWorkspace, id: UUID = UUID(), title: String = "בדיקת Notebook",
                      text: String = "תוכן e\u{301} 🧪") throws -> AnyManagedWorkspaceCreationPlan {
        try .init(workspace: workspace, creationID: id, title: title, initialParagraph: text)
    }

    func testConfirmedWorkflowReconcilesWithoutAnotherNativeCreate() async throws {
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let journal = ManagedWorkflowJournal(workspace), native = ManagedWorkflowNative()
        let workflow = managedWorkflow(workspace: workspace, journal: journal, native: native)
        let original = try plan(workspace)
        let receipt = try await workflow.create(original, authorize: {})
        XCTAssertEqual(receipt.creationID, original.creationID)
        XCTAssertEqual(receipt.objectID, "managed-object")
        XCTAssertEqual(receipt.firstParagraphID, "first-paragraph")
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .verified("managed-object"))
        let reopened = managedWorkflow(workspace: workspace, journal: journal, native: native)
        let reconciled = try await reopened.reconcile(original, authorize: {})
        XCTAssertEqual(reconciled, receipt)
        let duplicate = try await reopened.create(original, authorize: {})
        XCTAssertEqual(duplicate, receipt)
        let counts = await native.counts()
        XCTAssertEqual(counts, [1, 1])
    }

    func testWhollyLostObjectACKNeverRedispatchesAfterOwnerReopen() async throws {
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let journal = ManagedWorkflowJournal(workspace), native = ManagedWorkflowNative()
        await native.loseObjectACK()
        let original = try plan(workspace)
        do {
            _ = try await managedWorkflow(workspace: workspace, journal: journal, native: native)
                .create(original, authorize: {})
            XCTFail("lost native object ACK must remain uncertain")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .writeUncertain) }
        let reopened = managedWorkflow(workspace: workspace, journal: journal, native: native)
        let reconciled = try await reopened.reconcile(original, authorize: {})
        XCTAssertNil(reconciled)
        do {
            _ = try await reopened.create(original, authorize: {})
            XCTFail("an existing unresolved workflow must not dispatch a fresh object")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .writeUncertain) }
        let counts = await native.counts()
        XCTAssertEqual(counts, [1, 0])
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .reserved)
    }

    func testWhollyLostFirstParagraphACKPreservesKnownObjectWithoutDuplicateBlock() async throws {
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let journal = ManagedWorkflowJournal(workspace), native = ManagedWorkflowNative()
        await native.loseParagraphACK()
        let original = try plan(workspace)
        let workflow = managedWorkflow(workspace: workspace, journal: journal, native: native)
        do {
            _ = try await workflow.create(original, authorize: {})
            XCTFail("lost first paragraph ACK must remain uncertain")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .writeUncertain) }
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .created("managed-object"))
        let reopened = managedWorkflow(workspace: workspace, journal: journal, native: native)
        let reconciled = try await reopened.reconcile(original, authorize: {})
        XCTAssertNil(reconciled)
        do {
            _ = try await reopened.create(original, authorize: {})
            XCTFail("the original block reservation cannot be replaced")
        } catch { XCTAssertEqual(error as? AnyNativeCreationError, .writeUncertain) }
        let counts = await native.counts()
        XCTAssertEqual(counts, [1, 1])
    }

    func testSameCreationIDWithChangedInputConflictsBeforeNativeDispatch() async throws {
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let journal = ManagedWorkflowJournal(workspace), native = ManagedWorkflowNative()
        let workflow = managedWorkflow(workspace: workspace, journal: journal, native: native)
        let id = UUID(), original = try plan(workspace, id: id)
        _ = try await workflow.create(original, authorize: {})
        for changed in [try plan(workspace, id: id, title: "different title"),
                        try plan(workspace, id: id, text: "different paragraph")] {
            do {
                _ = try await workflow.create(changed, authorize: {})
                XCTFail("changed input must not reuse an original creation identity")
            } catch { XCTAssertEqual(error as? AnyNativeCreationError, .contentConflict) }
        }
        let counts = await native.counts()
        XCTAssertEqual(counts, [1, 1])
    }

    func testLateRevocationSuppressesDeliveryButRetainsExactReceiptsForFreshAuthority() async throws {
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let journal = ManagedWorkflowJournal(workspace), native = ManagedWorkflowNative()
        let authority = ManagedWorkflowAuthority()
        let original = try plan(workspace)
        let workflow = managedWorkflow(workspace: workspace, journal: journal, native: native,
            afterParagraphConfirmation: { await authority.revoke() })
        do {
            _ = try await workflow.create(original, authorize: { try await authority.validate() })
            XCTFail("a revoked caller must not receive a successful creation")
        } catch { XCTAssertTrue(error is ManagedWorkflowFault) }
        let state = try await journal.lookup(original.identity)
        XCTAssertEqual(state, .verified("managed-object"))
        await authority.reopen()
        let reopened = managedWorkflow(workspace: workspace, journal: journal, native: native)
        let receipt = try await reopened.reconcile(original, authorize: { try await authority.validate() })
        XCTAssertEqual(receipt?.objectID, "managed-object")
        XCTAssertEqual(receipt?.firstParagraphID, "first-paragraph")
        let counts = await native.counts()
        XCTAssertEqual(counts, [1, 1])
    }

    func testChildIdentityIsStableScopedAndInputBoundWithoutPersistingContent() throws {
        let a = try AnyTorahWorkspace(accountID: "account", spaceID: "space-a")
        let b = try AnyTorahWorkspace(accountID: "account", spaceID: "space-b")
        let id = UUID()
        let first = try plan(a, id: id)
        let repeated = try plan(a, id: id)
        let otherSpace = try plan(b, id: id)
        let changedText = try plan(a, id: id, text: "new text")
        XCTAssertEqual(first.identity, repeated.identity)
        XCTAssertEqual(first.paragraphMutationID, repeated.paragraphMutationID)
        XCTAssertNotEqual(first.paragraphMutationID, otherSpace.paragraphMutationID)
        XCTAssertNotEqual(first.identity.fingerprint, changedText.identity.fingerprint)
        XCTAssertEqual(first.paragraphMutationID, changedText.paragraphMutationID)
        let bytes = try JSONEncoder().encode(first.identity)
        let metadata = String(decoding: bytes, as: UTF8.self)
        XCTAssertFalse(metadata.contains(first.initialParagraph))
        XCTAssertFalse(metadata.contains("בדיקת Notebook"))
        XCTAssertThrowsError(try plan(a, title: String(repeating: "x", count: 513)))
        XCTAssertThrowsError(try plan(a, text: String(repeating: "x", count: 65_537)))
    }

    #if canImport(Darwin)
    func testProtectedJournalReopenRetainsOnlyWorkflowMetadata() async throws {
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent("managed-journal-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: parent) }
        let original = try plan(workspace)
        let journal = try AnyProtectedCreationJournal.openForTesting(workspace: workspace, parent: parent)
        _ = try await journal.reserve(original.identity)
        try await journal.record(.created("managed-object"), identity: original.identity)
        await journal.close()
        let reopened = try AnyProtectedCreationJournal.openForTesting(workspace: workspace, parent: parent)
        let records = try await reopened.records(kind: "managedDocumentWorkflow")
        XCTAssertEqual(records.count, 1)
        XCTAssertEqual(records.first?.identity, original.identity)
        XCTAssertEqual(records.first?.state, .created("managed-object"))
        await reopened.close()
        let files = try journalJSONFiles(in: parent)
        XCTAssertFalse(files.isEmpty)
        for url in files {
            let text = String(decoding: try Data(contentsOf: url), as: UTF8.self)
            XCTAssertFalse(text.contains(original.initialParagraph))
            XCTAssertFalse(text.contains("בדיקת Notebook"))
        }
    }

    private func journalJSONFiles(in folder: URL) throws -> [URL] {
        let entries = try XCTUnwrap(FileManager.default.enumerator(at: folder, includingPropertiesForKeys: nil))
        return entries.compactMap { $0 as? URL }.filter { $0.pathExtension == "json" }
    }
    #endif
}
