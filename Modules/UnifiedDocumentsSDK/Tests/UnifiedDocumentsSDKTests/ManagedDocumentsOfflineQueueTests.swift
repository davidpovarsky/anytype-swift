import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost
@testable import UnifiedDocumentsSDK

#if DEBUG && canImport(Darwin)
@MainActor
final class ManagedDocumentsOfflineQueueTests: XCTestCase {
    private func location() throws -> URL {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("pro02-sdk-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        return url
    }
    private func journal(at parent: URL) throws -> AnyStructuralIntentJournal {
        try .openForTesting(workspace: .init(accountID: "account", spaceID: "space"), networkID: "network", parent: parent)
    }
    private func fixture(at parent: URL) throws -> (ManagedDocumentsAdapter, SDKFixtureBackend, ManagedDocumentsOfflineQueue) {
        let backend = SDKFixtureBackend()
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
        let queue = try ManagedDocumentsOfflineQueue(scope: adapter.scope, journal: journal(at: parent))
        return (adapter, backend, queue)
    }
    private func edit(_ adapter: ManagedDocumentsAdapter, text: String = "עריכה לא מקוונת") async throws -> UnifiedTextEdit {
        let snapshot = try await adapter.read(adapter.resolve(nativeObjectID: "object"))
        return try adapter.prepareTextEdit(in: snapshot, blockID: "p", text: text, operationID: UUID())
    }

    func testOriginalProtectedJournalRetainsExactAttemptAndReceiptAcrossColdOpen() throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let operation = UUID(), payload = Data(#"{"opaque":18446744073709551615,"hebrew":"שָׁלוֹם"}"#.utf8)
        let nativeRequest = Data(#"{"ifStartedAt":"original-run","text":"e\u0301"}"#.utf8)
        let receipt = Data(#"{"signed":"native-history-operation"}"#.utf8)
        do {
            let stored = try journal(at: parent)
            let outbox = try AnyManagedDocumentOutbox(journal: stored, accountID: "account", spaceID: "space")
            _ = try outbox.capture(operationID: operation, objectID: "object", payload: payload)
            try outbox.beginAttempt(operation, nativeRequest: nativeRequest)
            XCTAssertThrowsError(try outbox.beginAttempt(operation, nativeRequest: nativeRequest))
            XCTAssertThrowsError(try outbox.cancelBeforeAttempt(operation))
        }
        do {
            let reopened = try journal(at: parent)
            let outbox = try AnyManagedDocumentOutbox(journal: reopened, accountID: "account", spaceID: "space")
            let entry = try outbox.entry(operation)
            XCTAssertEqual(entry.state, .attempted)
            XCTAssertEqual(entry.payload, payload)
            XCTAssertEqual(entry.attemptedNativeRequest, nativeRequest)
            XCTAssertThrowsError(try outbox.capture(operationID: operation, objectID: "object", payload: Data("different".utf8)))
            XCTAssertThrowsError(try outbox.capture(operationID: UUID(), objectID: "object", payload: payload))
            try outbox.retainNativeAcknowledgement(operation, receipt: receipt)
        }
        do {
            let reopened = try journal(at: parent)
            let outbox = try AnyManagedDocumentOutbox(journal: reopened, accountID: "account", spaceID: "space")
            let accepted = try outbox.entry(operation)
            XCTAssertEqual(accepted.state, .nativeAccepted)
            XCTAssertEqual(accepted.nativeReceipt, receipt)
            XCTAssertEqual(accepted.payload, payload)
        }
    }

    func testManagedAndStructuralEditorsShareOneUnresolvedOperationDomain() throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try journal(at: parent)
        let outbox = try AnyManagedDocumentOutbox(journal: journal, accountID: "account", spaceID: "space")
        let operation = UUID()
        _ = try outbox.capture(operationID: operation, objectID: "object", payload: Data("draft".utf8))
        XCTAssertThrowsError(try journal.reserve(objectID: "object", operationID: String(repeating: "c", count: 64),
                                               kind: "keyboard", request: .string("another editor")))
        XCTAssertThrowsError(try AnyManagedDocumentOutbox(journal: journal, accountID: "foreign", spaceID: "space"))
        try outbox.cancelBeforeAttempt(operation)
        try journal.reserve(objectID: "object", operationID: String(repeating: "c", count: 64),
                            kind: "keyboard", request: .string("explicit next edit"))
        XCTAssertEqual(try journal.unresolved(objectID: "object")?.kind, "keyboard")
    }

    func testCapturedOfflineEditReacquiresCurrentSessionOnlyBeforeItsFirstDispatch() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let (adapter, backend, queue) = try fixture(at: parent)
        let intention = try await edit(adapter)
        let capability = try await queue.capabilities(using: adapter)
        XCTAssertTrue(capability.supports(.durableOfflineQueue))
        _ = try await queue.enqueue(intention)
        await backend.state.configure(allow: false)
        let first = try await queue.drain(using: adapter)
        guard case .deferredBeforeDispatch(let id, _) = first.first else { return XCTFail("offline edit did not remain captured") }
        XCTAssertEqual(id, intention.operationID)
        let waiting = try await queue.pendingEdits()
        XCTAssertEqual(waiting.first?.state, .captured)
        await backend.state.configure(allow: true)
        let restarted = try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state, run: "run-2"),
                                                     workspaceID: "workspace")
        let next = try await queue.drain(using: restarted)
        guard case .acknowledged(let observed, _) = next.first else { return XCTFail("captured edit did not reconnect") }
        XCTAssertEqual(observed, intention.operationID)
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.sent.first?["ifStartedAt"], .string("run-2"))
    }

    func testMatchingTextNeverAcknowledgesOrReplaysAnUncertainLegacyWrite() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let (adapter, backend, queue) = try fixture(at: parent)
        let intention = try await edit(adapter)
        _ = try await queue.enqueue(intention)
        await backend.state.configure(loseNext: true)
        let first = try await queue.drain(using: adapter)
        guard case .unresolved(let firstID) = first.first else { return XCTFail("lost ACK was claimed as success") }
        XCTAssertEqual(firstID, intention.operationID)
        let second = try await queue.drain(using: adapter)
        guard case .unresolved = second.first else { return XCTFail("equal current text manufactured an ACK") }
        let state = try await queue.pendingEdits()
        XCTAssertEqual(state.first?.state, .attempted)
        let current = try await adapter.read(intention.original.reference)
        XCTAssertEqual(current.blocks[0].text, intention.text)
        let count = await backend.state.stats().writes
        XCTAssertEqual(count, 1)
    }

    func testSignedReconciliationUsesOriginalCASAfterRestartAndDoesNotOverwriteLaterText() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let (adapter, backend, queue) = try fixture(at: parent)
        await backend.state.configure(unified: true)
        let intention = try await edit(adapter)
        _ = try await queue.enqueue(intention)
        await backend.state.configure(loseNext: true)
        let first = try await queue.drain(using: adapter)
        guard case .unresolved = first.first else { return XCTFail("lost ACK was not retained") }
        await backend.state.remoteText("later independent edit")
        let restarted = try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state, run: "run-2"),
                                                     workspaceID: "workspace")
        let second = try await queue.drain(using: restarted)
        guard case .acknowledged(let operation, let ack) = second.first else { return XCTFail("signed history not reconciled") }
        XCTAssertEqual(operation, intention.operationID)
        XCTAssertEqual(ack.strength, .historicalMutation)
        XCTAssertNil(ack.observedEditorVersion)
        let current = try await restarted.read(intention.original.reference)
        XCTAssertEqual(current.blocks[0].text, "later independent edit")
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.sent.last?["ifStartedAt"], .string("run-1"))
        XCTAssertEqual(stats.sent.last?["ifVersion"], .string(intention.original.nativeVersion))
        XCTAssertEqual(stats.sent.last?["reconcileOnly"], .bool(true))
    }

    func testConflictKeepsOriginalRawSnapshotForExplicitHostRebase() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let (adapter, backend, queue) = try fixture(at: parent)
        let intention = try await edit(adapter)
        _ = try await queue.enqueue(intention)
        await backend.state.remoteText("concurrent peer edit")
        let outcomes = try await queue.drain(using: adapter)
        guard case .conflict(let operation) = outcomes.first else { return XCTFail("conflict was overwritten") }
        XCTAssertEqual(operation, intention.operationID)
        let stored = try await queue.pendingEdits(includeTerminal: true)
        XCTAssertEqual(stored.first?.state, .conflict)
        XCTAssertNil(stored.first?.nativeReceipt, "local conflict evidence must not look like a native ACK")
        XCTAssertEqual(stored.first?.originalResponses.blockQuery, intention.original.responses.blockQuery)
        XCTAssertEqual(stored.first?.text, intention.text)
        let count = await backend.state.stats().writes
        XCTAssertEqual(count, 0)
    }

    func testTargetedDrainAndReconciliationNeverDispatchAnotherDocumentsCapturedIntent() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let (adapter, backend, queue) = try fixture(at: parent)
        await backend.state.configure(unified: true)
        let selected = try await edit(adapter)
        let original = selected.original
        let otherReference = try UnifiedDocumentReference(scope: adapter.scope, logicalID: UUID(),
                                                           nativeObjectID: "another-object")
        let decoder = JSONDecoder(), encoder = JSONEncoder()
        var identity = try XCTUnwrap(decoder.decode(AnyJSON.self, from: original.responses.identity).object)
        identity["logicalId"] = .string(otherReference.logicalID.uuidString.lowercased())
        identity["objectId"] = .string(otherReference.nativeObjectID)
        var record = try XCTUnwrap(original.nativeObject.object)
        record["id"] = .string(otherReference.nativeObjectID)
        let otherRecord: AnyJSON = .object(record)
        let native = try AnyEditorSnapshot(spaceID: adapter.scope.spaceID, objectID: otherReference.nativeObjectID,
            title: original.title, response: decoder.decode(AnyJSON.self, from: original.responses.blockQuery))
        let otherSnapshot = UnifiedDocumentSnapshot(reference: otherReference,
            nativeVersion: original.nativeVersion, engineStartedAt: original.engineStartedAt,
            ownerGeneration: original.ownerGeneration, native: native, nativeObject: otherRecord,
            markdown: original.markdown, responses: .init(identity: try encoder.encode(AnyJSON.object(identity)),
                object: try encoder.encode(AnyJSON.object(["objectId": .string(otherReference.nativeObjectID), "record": otherRecord])),
                blockQuery: original.responses.blockQuery, markdown: original.responses.markdown))
        let unrelated = UnifiedTextEdit(operationID: UUID(), original: otherSnapshot,
                                       blockID: "p", text: "must remain queued")
        _ = try await queue.enqueue(unrelated)
        _ = try await queue.enqueue(selected)

        await backend.state.configure(loseNext: true)
        let attempted = try await queue.drain(operationID: selected.operationID, using: adapter)
        XCTAssertEqual(attempted.count, 1)
        guard case .unresolved(let attemptedID) = attempted.first else { return XCTFail("lost ACK not retained") }
        XCTAssertEqual(attemptedID, selected.operationID)
        let waiting = try await queue.pendingEdits()
        let unchanged = try XCTUnwrap(waiting.first(where: { $0.operationID == unrelated.operationID }))
        XCTAssertEqual(unchanged.state, .captured)
        XCTAssertNil(unchanged.attemptedNativeRequest)
        XCTAssertEqual(unchanged.originalResponses.object, otherSnapshot.responses.object)

        await backend.state.remoteText("independent later current text")
        let restarted = try ManagedDocumentsAdapter(
            backend: SDKFixtureBackend(state: backend.state, run: "run-2"), workspaceID: "workspace")
        let recovered = try await queue.drain(operationID: selected.operationID, using: restarted)
        XCTAssertEqual(recovered.count, 1)
        guard case .acknowledged(let recoveredID, let ack) = recovered.first else {
            return XCTFail("original signed operation was not recovered")
        }
        XCTAssertEqual(recoveredID, selected.operationID)
        XCTAssertEqual(ack.strength, .historicalMutation)
        let remaining = try await queue.pendingEdits()
        XCTAssertEqual(remaining.map(\.operationID), [unrelated.operationID])
        XCTAssertEqual(remaining.first?.state, .captured)
        XCTAssertNil(remaining.first?.attemptedNativeRequest)
        let terminal = try await queue.drain(operationID: selected.operationID, using: restarted)
        XCTAssertTrue(terminal.isEmpty)
        do {
            _ = try await queue.drain(operationID: UUID(), using: restarted)
            XCTFail("An absent exact UUID must not select another queued intention")
        } catch { /* Original outbox lookup failure; no fallback dispatch. */ }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.sent.last?["reconcileOnly"], .bool(true))
        XCTAssertEqual(stats.sent.last?["ifStartedAt"], .string("run-1"))
        let final = try await queue.pendingEdits()
        XCTAssertEqual(final.first?.operationID, unrelated.operationID)
        XCTAssertEqual(final.first?.state, .captured)
    }

    func testCapturedManagedStateCannotBeRestoredAfterAttempt() throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let journal = try journal(at: parent)
        let outbox = try AnyManagedDocumentOutbox(journal: journal, accountID: "account", spaceID: "space")
        let operation = UUID()
        _ = try outbox.capture(operationID: operation, objectID: "object", payload: Data("draft".utf8))
        try outbox.beginAttempt(operation, nativeRequest: Data("original native CAS".utf8))
        let again = try outbox.capture(operationID: operation, objectID: "object", payload: Data("draft".utf8))
        XCTAssertEqual(again.state, .attempted)
        let entry = try XCTUnwrap(journal.managedEntries().first)
        XCTAssertThrowsError(try journal.mark("captured", operationID: entry.operationID))
    }
}
#endif
