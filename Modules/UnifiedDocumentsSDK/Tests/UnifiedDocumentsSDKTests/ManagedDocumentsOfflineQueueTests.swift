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

    func testCapturedQueueRejectsCanonicalEquivalentButByteDifferentVersionWithoutDispatch() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let (adapter, backend, queue) = try fixture(at: parent)
        let capturedVersion = "editor-e\u{0301}", currentVersion = "editor-\u{00e9}"
        XCTAssertEqual(capturedVersion, currentVersion, "the fixture must isolate canonical String equivalence")
        XCTAssertNotEqual(Data(capturedVersion.utf8), Data(currentVersion.utf8))
        await backend.state.setVersionForQueuedIntentionFixture(capturedVersion)
        let intention = try await edit(adapter, text: "שְׁמִירַת הכוונה e\u{0301}")
        _ = try await queue.enqueue(intention)

        // The object and every native block are unchanged. Only the opaque
        // version token has different bytes before the first dispatch.
        await backend.state.setVersionForQueuedIntentionFixture(currentVersion)
        let outcomes = try await queue.drain(operationID: intention.operationID, using: adapter)
        XCTAssertEqual(outcomes.count, 1)
        if case .conflict(let operation) = outcomes.first {
            XCTAssertEqual(operation, intention.operationID)
        } else {
            XCTFail("a changed native version must conflict before sending the captured intention")
        }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
        XCTAssertTrue(stats.sent.isEmpty)

        let entries = try await queue.pendingEdits(includeTerminal: true)
        let retained = try XCTUnwrap(entries.first)
        XCTAssertEqual(entries.count, 1)
        XCTAssertEqual(retained.operationID, intention.operationID)
        XCTAssertEqual(retained.state, .conflict)
        XCTAssertNil(retained.attemptedNativeRequest)
        XCTAssertNil(retained.nativeReceipt)
        XCTAssertEqual(Data(retained.originalNativeVersion.utf8), Data(capturedVersion.utf8))
        XCTAssertEqual(Data(retained.text.utf8), Data(intention.text.utf8))
        XCTAssertEqual(retained.originalResponses.identity, intention.original.responses.identity)
        XCTAssertEqual(retained.originalResponses.object, intention.original.responses.object)
        XCTAssertEqual(retained.originalResponses.blockQuery, intention.original.responses.blockQuery)
        XCTAssertEqual(retained.originalResponses.markdown, intention.original.responses.markdown)

        let current = try await adapter.read(intention.original.reference)
        XCTAssertEqual(Data(current.nativeVersion.utf8), Data(currentVersion.utf8))
        XCTAssertEqual(Data(current.blocks[0].text.utf8), Data(intention.original.blocks[0].text.utf8))
        let next = try await queue.drain(operationID: intention.operationID, using: adapter)
        XCTAssertTrue(next.isEmpty, "a terminal conflict must retain its intention without retrying it")
        let finalStats = await backend.state.stats()
        XCTAssertEqual(finalStats.writes, 0)
    }

    func testCapturedQueueExactOpaqueVersionKeepsOriginalPreconditionAndDispatchesOnce() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        let (adapter, backend, queue) = try fixture(at: parent)
        let version = "editor-e\u{0301}"
        await backend.state.setVersionForQueuedIntentionFixture(version)
        let intention = try await edit(adapter, text: "עריכה מדויקת e\u{0301}")
        _ = try await queue.enqueue(intention)

        let outcomes = try await queue.drain(operationID: intention.operationID, using: adapter)
        XCTAssertEqual(outcomes.count, 1)
        if case .acknowledged(let operation, _) = outcomes.first {
            XCTAssertEqual(operation, intention.operationID)
        } else {
            XCTFail("an unchanged opaque version must still dispatch the original intention")
        }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.sent.count, 1)
        let sentVersion = try XCTUnwrap(stats.sent.first?["ifVersion"]?.string)
        XCTAssertEqual(Data(sentVersion.utf8), Data(version.utf8))

        let entries = try await queue.pendingEdits(includeTerminal: true)
        let retained = try XCTUnwrap(entries.first)
        XCTAssertEqual(retained.state, .nativeAccepted)
        XCTAssertNotNil(retained.nativeReceipt)
        let attempted = try XCTUnwrap(retained.attemptedNativeRequest)
        let request = try JSONDecoder().decode(AnyJSON.self, from: attempted)
        let attemptedVersion = try XCTUnwrap(request["ifVersion"]?.string)
        XCTAssertEqual(Data(attemptedVersion.utf8), Data(version.utf8))
        XCTAssertEqual(Data(retained.originalNativeVersion.utf8), Data(version.utf8))
        XCTAssertEqual(Data(retained.text.utf8), Data(intention.text.utf8))
        XCTAssertEqual(retained.originalResponses.identity, intention.original.responses.identity)
        XCTAssertEqual(retained.originalResponses.object, intention.original.responses.object)
        XCTAssertEqual(retained.originalResponses.blockQuery, intention.original.responses.blockQuery)
        XCTAssertEqual(retained.originalResponses.markdown, intention.original.responses.markdown)

        let next = try await queue.drain(operationID: intention.operationID, using: adapter)
        XCTAssertTrue(next.isEmpty)
        let finalStats = await backend.state.stats()
        XCTAssertEqual(finalStats.writes, 1)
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
    func testSourceIdentityQueueUsesOriginalJournalNetworkAcrossColdOpenAndLostAcknowledgement() async throws {
        let parent = try location(); defer { try? FileManager.default.removeItem(at: parent) }
        // Canonically equivalent display strings are different native authorities.
        let network = "ne\u{0301}twork", otherNetwork = "nétwork"
        let key = try AnyManagedSourceKey(providerID: "notes", workspaceID: "workspace",
            sourceNamespace: "original-account", sourceID: "original-note")
        let identity = try AnyManagedSourceIdentity.derive(accountID: "account", networkID: network,
            spaceID: "space", source: key)
        let sourceReference: AnyJSON = .object([
            "logicalId": .string(identity.logicalID.uuidString.lowercased()), "objectId": .string("object"),
            "projectionId": .string(identity.projectionID), "revision": .string(String(repeating: "c", count: 64))
        ])
        // This is a protocol fixture for a previously native-inspected source.
        // Native signer/ACL and Go wire agreement have separate acceptance gates.
        let inspection: AnyJSON = .object([
            "contract": .string(AnyManagedSourceIdentity.contract),
            "identity": .object(["contract": .string(AnyManagedSourceIdentity.contract),
                "scope": .object(["accountId": .string("account"), "networkId": .string(network),
                    "spaceId": .string("space"), "source": key.json]),
                "digest": .string(identity.digest), "logicalId": .string(identity.logicalID.uuidString.lowercased()),
                "projectionId": .string(identity.projectionID)]),
            "reference": sourceReference, "operationId": .string(""), "payloadHash": .string(""),
            "sourceHash": .string(""), "fingerprint": .string(""), "state": .string("inspected"),
            "replayed": .bool(false), "evidenceChangeId": .string("original-bootstrap"),
            "currentState": .string("ready"), "currentReference": sourceReference
        ])
        let bytes = try JSONEncoder().encode(inspection)
        let state = SDKFixtureState(), calls = SourceQueueCalls()
        await state.configure(unified: true)
        await state.installSourceQueueProjection(identity.projectionID)
        let initial = try ManagedDocumentsAdapter(backend: SourceQueueBackend(
            state: state, calls: calls, identity: bytes, network: network, run: "source-run-1"),
            workspaceID: "workspace")
        let snapshot = try await initial.read(initial.resolve(nativeObjectID: "object"))
        let intention = try initial.prepareTextEdit(in: snapshot, blockID: identity.projectionID,
            text: "מקור אחד e\u{0301}", operationID: UUID())
        XCTAssertEqual(snapshot.reference.logicalID, identity.logicalID)

        let wrongParent = try location(); defer { try? FileManager.default.removeItem(at: wrongParent) }
        do {
            let wrongJournal = try AnyStructuralIntentJournal.openForTesting(
                workspace: .init(accountID: "account", spaceID: "space"), networkID: otherNetwork, parent: wrongParent)
            let wrongQueue = try ManagedDocumentsOfflineQueue(scope: initial.scope, journal: wrongJournal)
            do {
                _ = try await wrongQueue.enqueue(intention)
                XCTFail("Source inspection must match the original journal's exact network before capture")
            } catch { /* Expected scope proof rejection before journal mutation. */ }
            let entries = try await wrongQueue.pendingEdits(includeTerminal: true)
            XCTAssertTrue(entries.isEmpty)
        }

        do {
            let stored = try AnyStructuralIntentJournal.openForTesting(
                workspace: .init(accountID: "account", spaceID: "space"), networkID: network, parent: parent)
            let queue = try ManagedDocumentsOfflineQueue(scope: initial.scope, journal: stored)
            let captured = try await queue.enqueue(intention)
            XCTAssertEqual(captured.originalResponses.identity, bytes)
            let before = await calls.count
            for mismatched in [otherNetwork, nil] as [String?] {
                let wrong = try ManagedDocumentsAdapter(backend: SourceQueueBackend(
                    state: state, calls: calls, identity: bytes, network: mismatched, run: "source-run-2"),
                    workspaceID: "workspace")
                do {
                    _ = try await queue.drain(operationID: intention.operationID, using: wrong)
                    XCTFail("A source intention must not read or dispatch through an absent/different network authority")
                } catch UnifiedDocumentFailure.wrongOwner { }
            }
            let after = await calls.count
            XCTAssertEqual(after, before)
            let pending = try await queue.pendingEdits()
            XCTAssertEqual(pending.first?.state, .captured)
            XCTAssertNil(pending.first?.attemptedNativeRequest)
        }

        // Reopen the original file; no mirrored queue or newly minted identity.
        do {
            let stored = try AnyStructuralIntentJournal.openForTesting(
                workspace: .init(accountID: "account", spaceID: "space"), networkID: network, parent: parent)
            let queue = try ManagedDocumentsOfflineQueue(scope: initial.scope, journal: stored)
            let restarted = try ManagedDocumentsAdapter(backend: SourceQueueBackend(
                state: state, calls: calls, identity: bytes, network: network, run: "source-run-2"),
                workspaceID: "workspace")
            await state.configure(loseNext: true)
            let attempted = try await queue.drain(operationID: intention.operationID, using: restarted)
            guard case .unresolved(let operation) = attempted.first else {
                return XCTFail("Lost native acknowledgement must remain unresolved")
            }
            XCTAssertEqual(operation, intention.operationID)
            let pending = try await queue.pendingEdits()
            let request = try XCTUnwrap(pending.first?.attemptedNativeRequest)
            let nativeRequest = try JSONDecoder().decode(AnyJSON.self, from: request)
            XCTAssertEqual(nativeRequest["ifStartedAt"], .string("source-run-2"))
            XCTAssertEqual(nativeRequest["ifVersion"], .string(snapshot.nativeVersion))
            XCTAssertEqual(pending.first?.originalResponses.identity, bytes)

            let before = await calls.count
            let wrong = try ManagedDocumentsAdapter(backend: SourceQueueBackend(
                state: state, calls: calls, identity: bytes, network: otherNetwork, run: "source-run-3"),
                workspaceID: "workspace")
            do {
                _ = try await queue.drain(operationID: intention.operationID, using: wrong)
                XCTFail("Read-only reconciliation must also use the exact original native network")
            } catch UnifiedDocumentFailure.wrongOwner { }
            let after = await calls.count
            XCTAssertEqual(after, before)

            await state.remoteText("later independent edit")
            let recoveredOwner = try ManagedDocumentsAdapter(backend: SourceQueueBackend(
                state: state, calls: calls, identity: bytes, network: network, run: "source-run-3"),
                workspaceID: "workspace")
            let recovered = try await queue.drain(operationID: intention.operationID, using: recoveredOwner)
            guard case .acknowledged(let recoveredID, let acknowledgement) = recovered.first else {
                return XCTFail("The exact original operation must be reconciled without replay")
            }
            XCTAssertEqual(recoveredID, intention.operationID)
            XCTAssertEqual(acknowledgement.strength, .historicalMutation)
            let stats = await state.stats()
            XCTAssertEqual(stats.writes, 1)
            XCTAssertEqual(stats.sent.last?["ifStartedAt"], .string("source-run-2"))
            XCTAssertEqual(stats.sent.last?["ifVersion"], .string(snapshot.nativeVersion))
            XCTAssertEqual(stats.sent.last?["reconcileOnly"], .bool(true))
            let accepted = try await queue.pendingEdits(includeTerminal: true)
            XCTAssertEqual(accepted.first?.attemptedNativeRequest, request)
            XCTAssertEqual(accepted.first?.originalResponses.identity, bytes)
            XCTAssertEqual(accepted.first?.state, .nativeAccepted)
        }
    }

}


// Only the fixture's identity envelope/network and canonical projection differ.
// The existing fixture supplies original read, CAS and immutable request recovery.
private actor SourceQueueCalls {
    var count = 0
    func called() { count += 1 }
}

private extension SDKFixtureState {
    func installSourceQueueProjection(_ id: String) {
        var row = blocks[0].object!
        row["id"] = .string(id)
        blocks[0] = .object(row)
    }
}

private struct SourceQueueBackend: ManagedDocumentsBackend {
    let base: SDKFixtureBackend
    let calls: SourceQueueCalls
    let identity: Data
    let nativeNetworkID: String?
    var accountID: String { base.accountID }
    var spaceID: String { base.spaceID }
    var engineStartedAt: String { base.engineStartedAt }
    var generation: UUID { base.generation }

    init(state: SDKFixtureState, calls: SourceQueueCalls, identity: Data, network: String?, run: String) {
        base = .init(state: state, run: run)
        self.calls = calls; self.identity = identity; nativeNetworkID = network
    }
    func validate() async throws { await calls.called(); try await base.validate() }
    func request(method: String, path: [String], body: Data?) async throws -> Data {
        await calls.called()
        if path.last == "identity" { try await base.validate(); return identity }
        return try await base.request(method: method, path: path, body: body)
    }
    func list(after: String?) async throws -> ManagedBackendPage { try await base.list(after: after) }
    func create(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await base.create(intent)
    }
    func creationRecovery(_ logicalID: UUID) async throws -> UnifiedCreationStatus {
        try await base.creationRecovery(logicalID)
    }
    func resumeOriginalCreation(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await base.resumeOriginalCreation(intent)
    }
    func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] { try await base.pendingCreations() }
    func listAssets(objectID: String, after: String?) async throws -> UnifiedAssetPage {
        try await base.listAssets(objectID: objectID, after: after)
    }
    func attachAsset(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                     name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference {
        try await base.attachAsset(objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
                                   fileURL: fileURL, name: name, mime: mime, consent: consent)
    }
    func readAsset(_ asset: AnyManagedAssetReference) async throws -> Data { try await base.readAsset(asset) }
    func unifiedCapabilities() async throws -> AnyJSON { await calls.called(); return try await base.unifiedCapabilities() }
    func unifiedMutate(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        await calls.called()
        let result = try await base.unifiedMutate(objectID: objectID, body: body)
        guard result["dataset"]?.string == "editor_blocks", var fields = result.object,
              let id = result["record"]?["id"]?.string else { return result }
        fields["recordId"] = .string(id)
        return .object(fields)
    }
    func unifiedQuery(body: AnyJSON) async throws -> AnyJSON { try await base.unifiedQuery(body: body) }
    func unifiedHistory(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await base.unifiedHistory(objectID: objectID, body: body)
    }
    func unifiedHistoryView(objectID: String, body: AnyJSON) async throws -> AnyJSON {
        try await base.unifiedHistoryView(objectID: objectID, body: body)
    }
}

private extension SDKFixtureState {
    func setVersionForQueuedIntentionFixture(_ value: String) {
        version = value
    }
}

#endif
