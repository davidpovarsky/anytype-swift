import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost
@testable import UnifiedDocumentsSDK

@MainActor
final class UnifiedDocumentsSDKTests: XCTestCase {
    private func fixture() throws -> (ManagedDocumentsAdapter, SDKFixtureBackend) {
        let backend = SDKFixtureBackend()
        return (try .init(backend: backend, workspaceID: "workspace"), backend)
    }
    private func read(_ adapter: ManagedDocumentsAdapter) async throws -> UnifiedDocumentSnapshot {
        try await adapter.read(adapter.resolve(nativeObjectID: "object"))
    }

    func testSignedLogicalIdentityAndOwnerScopeAreRequired() async throws {
        let (adapter, _) = try fixture()
        let original = try await read(adapter)
        let wrongID = try UnifiedDocumentReference(scope: original.reference.scope, logicalID: UUID(), nativeObjectID: "object")
        do { _ = try await adapter.read(wrongID); XCTFail("accepted a fabricated logical identity") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .invalidReference) }
        let otherScope = try UnifiedDocumentScope(accountID: "foreign", workspaceID: "workspace", spaceID: "space")
        let foreign = try UnifiedDocumentReference(scope: otherScope, logicalID: original.reference.logicalID, nativeObjectID: "object")
        do { _ = try await adapter.read(foreign); XCTFail("accepted a foreign owner") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .wrongOwner) }
    }

    func testFieldPatchPreservesUnknownBlocksMetadataAndExactHebrewText() async throws {
        let (adapter, backend) = try fixture()
        let original = try await read(adapter)
        let text = "שָׁלוֹם 🌱 e\u{0301}"
        let result = try await adapter.apply(adapter.prepareTextEdit(in: original, blockID: "p", text: text, operationID: UUID()))
        XCTAssertEqual(result.acknowledgement.strength, .nativeReadbackVerified)
        let updated = try XCTUnwrap(result.currentSnapshot)
        XCTAssertEqual(updated.reference, original.reference)
        XCTAssertEqual(updated.blocks[0].text.utf8.map { $0 }, Array(text.utf8))
        XCTAssertTrue(NativeExact.equal(updated.blocks[1].native, original.blocks[1].native))
        XCTAssertTrue(NativeExact.equal(updated.nativeObject, original.nativeObject))
        let sent = await backend.state.stats().sent
        XCTAssertEqual(sent.count, 1)
        XCTAssertEqual(Set(sent[0].object!.keys), ["set", "unset", "ifVersion", "ifStartedAt"])
        XCTAssertEqual(Set(sent[0]["set"]!.object!.keys), ["text"])
    }

    func testUnknownSubtreeCannotBeEditedAsPlainText() async throws {
        let (adapter, _) = try fixture()
        let snapshot = try await read(adapter)
        XCTAssertEqual(snapshot.editableTextBlocks.map(\.id), ["p"])
        for id in ["future", "inside"] {
            XCTAssertThrowsError(try adapter.prepareTextEdit(in: snapshot, blockID: id, text: "flatten", operationID: UUID())) {
                XCTAssertEqual($0 as? UnifiedDocumentFailure, .readOnlyBlock(id))
            }
        }
    }

    func testOpaqueHanlinAndOtzariaEnvelopeBytesRoundTripWithoutJSONCoercion() throws {
        let raw = Data(#"{"n":18446744073709551615,"bkId":"7","rangeDiacritics":[1,3],"text":"e\u0301"}"#.utf8)
        let payload = try UnifiedOpaquePayload(contractIdentifier: "hanlin-original", schemaVersion: 7, bytes: raw)
        let anchor = try UnifiedTorahSourceAnchor(namespace: "otzaria-existing",
            annotationUUID: UUID(), annotationEnvelope: payload,
            sourceLocator: .init(contractIdentifier: "otzaria-source-locator", schemaVersion: 1, bytes: raw))
        let decoded = try JSONDecoder().decode(UnifiedTorahSourceAnchor.self, from: JSONEncoder().encode(anchor))
        XCTAssertEqual(decoded.annotationEnvelope.bytes, raw)
        XCTAssertEqual(decoded.sourceLocator.bytes, raw)
        XCTAssertNil(decoded.provenCanonicalReference)
        XCTAssertFalse(NativeExact.equal(.string("é"), .string("e\u{0301}")))
    }

    func testConcurrentMetadataChangeRefusesTextWriteWithoutDispatch() async throws {
        let (adapter, backend) = try fixture()
        let edit = try adapter.prepareTextEdit(in: await read(adapter), blockID: "p", text: "new", operationID: UUID())
        await backend.state.changeUnknownMetadata()
        do { _ = try await adapter.apply(edit); XCTFail("silently ignored changed metadata") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .conflict) }
        let count = await backend.state.stats().writes
        XCTAssertEqual(count, 0)
    }

    func testRevokedOwnerAndReplacedGenerationCannotDispatch() async throws {
        let (adapter, backend) = try fixture()
        let original = try await read(adapter)
        let other = try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state), workspaceID: "workspace")
        XCTAssertThrowsError(try other.prepareTextEdit(in: original, blockID: "p", text: "new", operationID: UUID())) {
            XCTAssertEqual($0 as? UnifiedDocumentFailure, .wrongOwner)
        }
        let edit = try adapter.prepareTextEdit(in: original, blockID: "p", text: "new", operationID: UUID())
        await backend.state.configure(allow: false)
        do { _ = try await adapter.apply(edit); XCTFail("revoked owner dispatched") } catch {}
        let count = await backend.state.stats().writes
        XCTAssertEqual(count, 0)
    }

    func testLegacyIdentityRemainsVisibleAndCapabilitiesAreObserved() async throws {
        let (adapter, backend) = try fixture()
        await backend.state.configure(identityAbsent: true)
        let page = try await adapter.list()
        XCTAssertEqual(page.documents.count, 1)
        XCTAssertTrue(page.documents[0].identityMigrationRequired)
        XCTAssertNil(page.documents[0].reference)
        let old = try await adapter.capabilities()
        XCTAssertFalse(old.supports(.readAsset))
        XCTAssertFalse(old.supports(.uncertainWriteReconciliation))
        await backend.state.configure(unified: true, assets: true, identityAbsent: false)
        let new = try await adapter.capabilities()
        XCTAssertTrue(new.supports(.readAsset))
        XCTAssertTrue(new.supports(.uncertainWriteReconciliation))
        XCTAssertTrue(new.supports(.delete))
    }

    func testMetadataCASAndNativeTrashRestorePreserveLogicalID() async throws {
        let (adapter, backend) = try fixture()
        await backend.state.configure(unified: true)
        let original = try await read(adapter)
        let edit = try adapter.prepareMetadataEdit(in: original, patch: .init(name: "כותרת", tags: ["תורה", "RTL"]), operationID: UUID())
        let ack = try await adapter.apply(edit)
        XCTAssertEqual(ack.strength, .historicalMutation)
        let named = try await read(adapter)
        XCTAssertEqual(named.title, "כותרת")
        XCTAssertTrue(NativeExact.equal(named.nativeObject["unknownMetadata"], original.nativeObject["unknownMetadata"]))
        _ = try await adapter.apply(adapter.prepareDeletion(in: named, operationID: UUID()))
        let trashed = try await read(adapter)
        XCTAssertEqual(trashed.nativeObject["any"]?["collections"], .array([.string("bin")]))
        _ = try await adapter.apply(adapter.prepareRestoration(in: trashed, operationID: UUID()))
        let restored = try await read(adapter)
        XCTAssertEqual(restored.reference, original.reference)
        XCTAssertEqual(restored.nativeObject["any"]?["collections"], .array([]))
    }

    func testQueryCursorBindsExactFiltersAndOwnerGenerationIncludingEmptyPages() async throws {
        let (adapter, backend) = try fixture()
        await backend.state.configure(unified: true)
        await backend.state.setQueryResponse(.object(["documents": .array([]), "nextAfterId": .string("ordinary-root")]))
        let page = try await adapter.list(.init(text: "e\u{0301}"))
        XCTAssertTrue(page.documents.isEmpty)
        let cursor = try XCTUnwrap(page.nextCursor)
        do { _ = try await adapter.list(.init(text: "é", afterCursor: cursor)); XCTFail("normalized a changed filter") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .wrongOwner) }
        let restarted = try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state, run: "run-2"), workspaceID: "workspace")
        do { _ = try await restarted.list(.init(text: "e\u{0301}", afterCursor: cursor)); XCTFail("reused stale cursor") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .wrongOwner) }
    }

    func testSignedHistoryIsOpaqueAndDoesNotBecomeCurrentContent() async throws {
        let (adapter, backend) = try fixture()
        await backend.state.configure(unified: true)
        let document = try await adapter.resolve(nativeObjectID: "object")
        let page = try await adapter.historyPage(of: document)
        XCTAssertEqual(page.entries.first?.nativeRevisionID, "signed-change")
        let payload = try XCTUnwrap(page.entries.first?.nativePayload)
        let value = try JSONDecoder().decode(AnyJSON.self, from: payload.bytes)
        XCTAssertEqual(value["unknown"], .integer(9_007_199_254_740_993))
        let projection = try await adapter.historicalProjection(of: document, revision: "signed-change", dataset: "editor_blocks")
        XCTAssertEqual(projection.contractIdentifier, "unified-documents-history-v1")
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
    }

    func testNotebookProjectionPreservesOriginalOpaqueStateAndNativeIdentity() async throws {
        let (adapter, _) = try fixture()
        let original = try await read(adapter)
        let projection = try adapter.editorProjection(in: original, blockID: "p")
        XCTAssertEqual(projection.document, original.reference)
        XCTAssertEqual(projection.projectionID, "p")
        XCTAssertEqual(projection.revision, original.nativeVersion)
        XCTAssertEqual(projection.source, original.blocks[0].text)
        let restored = try adapter.editorProjection(opaqueState: projection.opaqueState)
        XCTAssertEqual(restored.opaqueState, projection.opaqueState)
        let result = try await adapter.apply(adapter.prepareTextEdit(from: restored, source: "source only", operationID: UUID()))
        XCTAssertTrue(NativeExact.equal(result.currentSnapshot?.blocks[1].native, original.blocks[1].native))
        XCTAssertTrue(NativeExact.equal(result.currentSnapshot?.nativeObject, original.nativeObject))
    }

    func testNativeCommitPublishesLocalRefreshWithHonestAcknowledgementStrength() async throws {
        let (adapter, backend) = try fixture()
        await backend.state.configure(unified: true)
        let stream = await adapter.localChanges()
        var iterator = stream.makeAsyncIterator()
        let original = try await read(adapter), operation = UUID()
        _ = try await adapter.apply(adapter.prepareTextEdit(in: original, blockID: "p", text: "native event", operationID: operation))
        let event = await iterator.next()
        XCTAssertEqual(event?.document, original.reference)
        XCTAssertEqual(event?.operationID, operation)
        XCTAssertEqual(event?.origin, .localNativeCommit)
        XCTAssertEqual(event?.acknowledgementStrength, .historicalMutation)
    }


    func testNativeObservationRefreshesOnMetadataChangeAndEndsWhenAccessIsRevoked() async throws {
        let (adapter, backend) = try fixture()
        let document = try await adapter.resolve(nativeObjectID: "object")
        let stream = try adapter.watch([document], pollingInterval: .milliseconds(250))
        var iterator = stream.makeAsyncIterator()
        let first = try await iterator.next()
        XCTAssertEqual(first?.document, document)
        XCTAssertNil(first?.operationID)
        await backend.state.changeUnknownMetadata()
        let second = try await iterator.next()
        XCTAssertEqual(second?.nativeVersion, first?.nativeVersion, "metadata changes need their own refresh identity")
        XCTAssertNotEqual(second?.observationRevision, first?.observationRevision)
        XCTAssertEqual(second?.origin, .nativeProvider)
        await backend.state.configure(allow: false)
        do { _ = try await iterator.next(); XCTFail("revoked native observation did not end") }
        catch AnyEngineError.http(let status, _) { XCTAssertEqual(status, 403) }
    }


    func testTypedTextReconciliationKeepsOriginalRequestAfterLostACKAndRestart() async throws {
        let (adapter, backend) = try fixture()
        await backend.state.configure(unified: true)
        let original = try await read(adapter)
        let edit = try adapter.prepareTextEdit(in: original, blockID: "p", text: "authored change", operationID: UUID())
        await backend.state.configure(loseNext: true)
        do { _ = try await adapter.apply(edit); XCTFail("lost ACK was not uncertain") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .unresolvedWrite(edit.operationID)) }
        await backend.state.remoteText("later independent edit")
        let restarted = try ManagedDocumentsAdapter(backend: SDKFixtureBackend(state: backend.state, run: "run-2"),
                                                     workspaceID: "workspace")
        let result = try await restarted.reconcileTextEdit(edit)
        XCTAssertEqual(result.acknowledgement.operationID, edit.operationID)
        XCTAssertEqual(result.acknowledgement.strength, .historicalMutation)
        XCTAssertEqual(result.currentSnapshot?.blocks[0].text, "later independent edit")
        XCTAssertNil(result.acknowledgement.observedEditorVersion)
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 1)
        XCTAssertEqual(stats.sent.last?["ifStartedAt"], .string("run-1"))
        XCTAssertEqual(stats.sent.last?["ifVersion"], .string(original.nativeVersion))
        XCTAssertEqual(stats.sent.last?["reconcileOnly"], .bool(true))
    }

    func testTypedTextReconciliationNeverAppliesMissingOperationEvenWhenCurrentTextMatches() async throws {
        let (adapter, backend) = try fixture()
        await backend.state.configure(unified: true)
        let edit = try adapter.prepareTextEdit(in: await read(adapter), blockID: "p", text: "same visible text", operationID: UUID())
        await backend.state.remoteText(edit.text)
        do { _ = try await adapter.reconcileTextEdit(edit); XCTFail("matching text manufactured authored proof") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .unresolvedWrite(edit.operationID)) }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
        XCTAssertEqual(stats.sent.count, 1)
        XCTAssertEqual(stats.sent[0]["reconcileOnly"], .bool(true))
    }

    func testTypedTextReconciliationRefusesUnsupportedRuntimeBeforeAnyMutation() async throws {
        let (adapter, backend) = try fixture()
        let edit = try adapter.prepareTextEdit(in: await read(adapter), blockID: "p", text: "unsupported", operationID: UUID())
        do { _ = try await adapter.reconcileTextEdit(edit); XCTFail("legacy runtime advertised operation status") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .unsupported(.uncertainWriteReconciliation)) }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
        XCTAssertTrue(stats.sent.isEmpty)
    }

    func testPublicTextEditConstructorCannotBypassProductionInputValidation() async throws {
        let (adapter, backend) = try fixture()
        let edit = UnifiedTextEdit(operationID: UUID(), original: try await read(adapter), blockID: "p",
                                   text: String(repeating: "x", count: 65_537))
        do { _ = try await adapter.apply(edit); XCTFail("public construction bypassed native input bound") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .invalidInput("text edit")) }
        let stats = await backend.state.stats()
        XCTAssertEqual(stats.writes, 0)
    }

}
