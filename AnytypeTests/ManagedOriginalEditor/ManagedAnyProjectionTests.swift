#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaKit
import ProtobufMessages
import Services
import XCTest
@testable import PinkhaAnyOriginalEditor
import UnifiedDocumentsSDK

/// Component fixtures for the NEW projection boundary. These do not qualify
/// the native engine, the full renderer mount, or an authenticated native ACK.
/// The experimental real Anytype target must explicitly define the flag above.
@MainActor
final class ManagedAnyProjectionTests: XCTestCase {
    func testExactSourceNoOpPreservesOriginalDelimitersUnicodeAndScopedAnchor() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "object",
            id: UUID(uuidString: "604e67b2-b093-498f-b456-a4fc3f9c5792")!)
        let source = "**שָׁלוֹם 😀** [e\u{0301}](https://example.org/a) [מקור](" + anchor.markerString + ")"
        let model = try ManagedAnyInlineCodec.read(source: source, literal: false,
                                                   spaceID: "space", objectID: "object")
        let roundtrip = try ManagedAnyInlineCodec.replacing(source: source, literal: false,
            with: model, spaceID: "space", objectID: "object")
        XCTAssertEqual(Data(roundtrip.utf8), Data(source.utf8))
        XCTAssertEqual(try AnyInlineMarkdown(roundtrip).semanticText().marks.first?.anchor, anchor)
        XCTAssertThrowsError(try ManagedAnyInlineCodec.read(source: source, literal: false,
            spaceID: "foreign", objectID: "object"))
    }

    func testSupportedMarkUsesWholeUTF16ScalarAndUnknownMarksFailClosed() throws {
        // The complete emoji scalar is representable between spaces. The
        // original formatter also enforces delimiter flanking, independently
        // of UTF-16 range validity; the intraword case below must stay refused.
        let text = "א 😀 ב"
        var marks = Anytype_Model_Block.Content.Text.Marks()
        marks.marks = [Self.mark(.bold, from: 2, to: 4)]
        let value = MiddlewareString(text: text, marks: marks)
        let source = try ManagedAnyInlineCodec.replacing(source: text, literal: false,
            with: value, spaceID: "space", objectID: "object")
        let parsed = try ManagedAnyInlineCodec.read(source: source, literal: false,
            spaceID: "space", objectID: "object")
        XCTAssertEqual(Data(parsed.text.utf8), Data(value.text.utf8))
        XCTAssertEqual(parsed.marks, marks)

        marks.marks = [Self.mark(.bold, from: 2, to: 3)]
        XCTAssertThrowsError(try ManagedAnyInlineCodec.replacing(source: text, literal: false,
            with: .init(text: text, marks: marks), spaceID: "space", objectID: "object")) { error in
            XCTAssertEqual(error as? ManagedAnyEditorError, .invalidMarks)
        }
        marks.marks = [Self.mark(.underscored, from: 0, to: 1)]
        XCTAssertThrowsError(try ManagedAnyInlineCodec.replacing(source: text, literal: false,
            with: .init(text: text, marks: marks), spaceID: "space", objectID: "object")) { error in
            XCTAssertEqual(error as? ManagedAnyEditorError, .unsupportedInline)
        }
        XCTAssertThrowsError(try ManagedAnyInlineCodec.replacing(source: text, literal: true,
            with: value, spaceID: "space", objectID: "object"))

        marks.marks = [Self.mark(.bold, from: 1, to: 3)]
        XCTAssertThrowsError(try ManagedAnyInlineCodec.replacing(source: "א😀ב", literal: false,
            with: .init(text: "א😀ב", marks: marks), spaceID: "space", objectID: "object")) { error in
            XCTAssertEqual(error as? AnyInlineTextError, .unsupportedFormattingChange)
        }
    }

    func testProjectionRetainsNativeIdentityOpaqueFieldsAndUnknownAncestor() async throws {
        let fixture = try ManagedProjectionFixture()
        let probe = ManagedProjectionProbe(fixture: fixture)
        let document = try fixture.document(probe: probe)
        try await document.open()
        XCTAssertEqual(document.objectId, fixture.reference.nativeObjectID)
        XCTAssertEqual(document.reference.logicalID, fixture.reference.logicalID)
        XCTAssertEqual(document.editableBlockIDs, ["p"])
        XCTAssertEqual(document.children.map(\.id), ["p", "future", "inside"])
        XCTAssertEqual(document.infoContainer.get(id: "future")?.content, .unsupported)
        XCTAssertEqual(document.infoContainer.get(id: "inside")?.content, .unsupported)
        let retained = try XCTUnwrap(document.retainedSnapshot)
        XCTAssertEqual(retained.responses.blockQuery, fixture.initial.responses.blockQuery)
        XCTAssertEqual(retained.responses.object, fixture.initial.responses.object)
        XCTAssertEqual(retained.nativeObject["unrecognized"], fixture.initial.nativeObject["unrecognized"])
        XCTAssertTrue(document.permissions.canEditBlocks)
        try await document.setText(contextID: "object", blockID: "p", value: .init(text: "old"))
        let stats = await probe.stats()
        XCTAssertEqual(stats.saves, 0, "An exact source no-op must not dispatch")
        try await document.close()
    }

    func testWrongOwnerSnapshotCannotOpenAndDoesNotDispatch() async throws {
        let fixture = try ManagedProjectionFixture()
        let probe = ManagedProjectionProbe(fixture: fixture)
        let wrong = try ManagedAnyEditorOperations(ownerGeneration: UUID(), engineStartedAt: fixture.run,
            read: { _ in await probe.read() },
            save: { base, block, source, operation in
                try await probe.save(base: base, blockID: block, source: source, operationID: operation)
            }, validate: {})
        let document = try ManagedAnyDocument(reference: fixture.reference, operations: wrong)
        do { try await document.open(); XCTFail("Foreign owner snapshot was accepted") }
        catch { XCTAssertEqual(error as? ManagedAnyEditorError, .wrongDocument) }
        XCTAssertFalse(document.isOpened)
        XCTAssertFalse(document.permissions.canEditBlocks)
        let stats = await probe.stats()
        XCTAssertEqual(stats.saves, 0)
    }

    func testUnqualifiedIntrinsicFontBlocksStayOpaqueWithoutTextMutation() async throws {
        let fixture = try ManagedProjectionFixture()
        for (kind, style) in [("heading", AnyJSON.object(["level": .integer(1)])),
                              ("code", AnyJSON.object(["lang": .string("swift")]))] {
            let snapshot = try fixture.withFirstBlock(type: kind, style: style)
            let probe = ManagedProjectionProbe(fixture: fixture, initialSnapshot: snapshot)
            let document = try fixture.document(probe: probe)
            try await document.open()
            XCTAssertEqual(document.infoContainer.get(id: "p")?.content, .unsupported)
            XCTAssertFalse(document.editableBlockIDs.contains("p"))
            XCTAssertEqual(document.retainedSnapshot?.responses.blockQuery, snapshot.responses.blockQuery)
            do {
                try await document.setText(contextID: "object", blockID: "p", value: .init(text: "changed"))
                XCTFail("Unqualified intrinsic-font block was edited")
            } catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .readOnlyBlock("p")) }
            let stats = await probe.stats()
            XCTAssertEqual(stats.saves, 0)
            try await document.close()
        }
    }

    func testForcedWritingDirectionStaysOpaqueWithoutCaptureOrSave() async throws {
        let fixture = try ManagedProjectionFixture()
        let examples: [(direction: String?, editable: Bool)] = [
            (nil, true), ("natural", true), ("leftToRight", false), ("rightToLeft", false)
        ]
        for example in examples {
            var style: [String: AnyJSON] = [:]
            if let direction = example.direction {
                style["pinkhaWritingDirection"] = .string(direction)
            }
            let snapshot = try fixture.withFirstBlock(type: "paragraph", style: .object(style))
            let probe = ManagedProjectionProbe(fixture: fixture, initialSnapshot: snapshot)
            let document = try fixture.document(probe: probe)
            try await document.open()
            XCTAssertEqual(document.editableBlockIDs.contains("p"), example.editable)
            XCTAssertEqual(document.permissions.canEditBlocks, example.editable)
            let retained = try XCTUnwrap(document.retainedSnapshot)
            XCTAssertEqual(retained.reference, snapshot.reference)
            XCTAssertEqual(retained.responses.identity, snapshot.responses.identity)
            XCTAssertEqual(retained.responses.object, snapshot.responses.object)
            XCTAssertEqual(retained.responses.blockQuery, snapshot.responses.blockQuery)
            XCTAssertEqual(retained.responses.markdown, snapshot.responses.markdown)
            XCTAssertEqual(retained.nativeObject, snapshot.nativeObject)
            XCTAssertEqual(retained.blocks.first?.native, snapshot.blocks.first?.native,
                           "The exact native direction and all opaque block fields are retained")
            if example.editable {
                let paragraph = try XCTUnwrap(document.infoContainer.get(id: "p"))
                guard case let .text(text) = paragraph.content else {
                    return XCTFail("Unforced/natural original paragraph was unnecessarily refused")
                }
                XCTAssertEqual(text.text, "old")
                try await document.setText(contextID: "object", blockID: "p", value: .init(text: "old"))
            } else {
                XCTAssertEqual(document.infoContainer.get(id: "p")?.content, .unsupported)
                XCTAssertThrowsError(try document.textWillEnqueue(
                    contextID: "object", blockID: "p", value: .init(text: "visible change"))) {
                    XCTAssertEqual($0 as? UnifiedDocumentFailure, .readOnlyBlock("p"))
                }
                for value in ["old", "changed"] {
                    do {
                        try await document.setText(contextID: "object", blockID: "p", value: .init(text: value))
                        XCTFail("Forced native direction was discarded to admit text editing")
                    } catch {
                        XCTAssertEqual(error as? UnifiedDocumentFailure, .readOnlyBlock("p"))
                    }
                }
            }
            XCTAssertNil(document.pendingTextEdit)
            XCTAssertNil(document.lastAcknowledgement)
            XCTAssertTrue(document.undispatchedTextDrafts.isEmpty)
            XCTAssertEqual(document.retainedSnapshot?.responses.blockQuery, snapshot.responses.blockQuery)
            let stats = await probe.stats()
            XCTAssertEqual(stats.reads, 1)
            XCTAssertEqual(stats.saves, 0, "Neither refusal nor an exact natural-direction no-op dispatches")
            XCTAssertTrue(stats.reconciliations.isEmpty)
            try await document.close()
        }
    }

    func testCapturedNoOpClearsOnlyProvenMatchingDraftAndPreservesPendingIntent() async throws {
        let fixture = try ManagedProjectionFixture()
        let probe = ManagedProjectionProbe(fixture: fixture)
        let document = try fixture.document(probe: probe)
        let events = ManagedAnyLocalEvents(document: document)
        try await document.open()
        try events.textWillEnqueue(contextId: "object", blockId: "p", text: .init(text: "old"))
        try events.textDidCompleteWithoutDispatch(contextId: "object", blockId: "p", text: .init(text: "old"))
        XCTAssertTrue(document.undispatchedTextDrafts.isEmpty)
        XCTAssertNil(document.lastAcknowledgement)

        try events.textWillEnqueue(contextId: "object", blockId: "p", text: .init(text: "newer"))
        try events.textDidCompleteWithoutDispatch(contextId: "object", blockId: "p", text: .init(text: "old"))
        XCTAssertEqual(document.undispatchedTextDrafts.first?.value.text, "newer")
        XCTAssertEqual(document.undispatchedTextDrafts.first?.base.responses.blockQuery, fixture.initial.responses.blockQuery)
        XCTAssertThrowsError(try events.textDidCompleteWithoutDispatch(
            contextId: "object", blockId: "p", text: .init(text: "newer"))) {
            XCTAssertEqual($0 as? ManagedAnyEditorError, .undispatchedDraft)
        }
        // An explicit later UI reversion is a new capture; an older completion
        // above was not allowed to remove the newer intention on its behalf.
        try events.textWillEnqueue(contextId: "object", blockId: "p", text: .init(text: "old"))
        try events.textDidCompleteWithoutDispatch(contextId: "object", blockId: "p", text: .init(text: "old"))
        try await document.close()
        let noOpStats = await probe.stats()
        XCTAssertEqual(noOpStats.saves, 0)
        XCTAssertEqual(noOpStats.reads, 1)

        let pendingProbe = ManagedProjectionProbe(fixture: fixture, holdSave: true)
        let pendingDocument = try fixture.document(probe: pendingProbe)
        let pendingEvents = ManagedAnyLocalEvents(document: pendingDocument)
        try await pendingDocument.open()
        try pendingEvents.textWillEnqueue(contextId: "object", blockId: "p", text: .init(text: "first"))
        let write = Task { @MainActor in
            try await pendingDocument.setText(contextID: "object", blockID: "p", value: .init(text: "first"))
        }
        await pendingProbe.waitUntilSaveEntered()
        let operationID = try XCTUnwrap(pendingDocument.pendingTextEdit?.operationID)
        try pendingEvents.textWillEnqueue(contextId: "object", blockId: "p", text: .init(text: "first"))
        XCTAssertThrowsError(try pendingEvents.textDidCompleteWithoutDispatch(
            contextId: "object", blockId: "p", text: .init(text: "old"))) {
            XCTAssertEqual($0 as? ManagedAnyEditorError, .pendingWrite(operationID))
        }
        XCTAssertEqual(pendingDocument.pendingTextEdit?.operationID, operationID)
        XCTAssertEqual(pendingDocument.undispatchedTextDrafts.first?.value.text, "first")
        await pendingProbe.releaseSave()
        try await write.value
        XCTAssertNil(pendingDocument.pendingTextEdit)
        XCTAssertEqual(pendingDocument.infoContainer.get(id: "p")?.textContent?.text, "old")
        try pendingEvents.textDidCompleteWithoutDispatch(contextId: "object", blockId: "p", text: .init(text: "first"))
        XCTAssertTrue(pendingDocument.undispatchedTextDrafts.isEmpty)
        XCTAssertEqual(pendingDocument.infoContainer.get(id: "p")?.textContent?.text, "first")
        XCTAssertEqual(pendingDocument.lastAcknowledgement?.operationID, operationID)
        XCTAssertTrue(pendingDocument.permissions.canEditBlocks)
        let pendingStats = await pendingProbe.stats()
        XCTAssertEqual(pendingStats.saves, 1)
        try await pendingDocument.close()
    }

    func testOptimisticEventsNeverRefreshAndEarlyDraftSurvivesPredecessorACK() async throws {
        let fixture = try ManagedProjectionFixture()
        let probe = ManagedProjectionProbe(fixture: fixture, holdSave: true)
        let document = try fixture.document(probe: probe)
        let events = ManagedAnyLocalEvents(document: document)
        try await document.open()
        try events.textWillEnqueue(contextId: "object", blockId: "p", text: .init(text: "first"))
        let write = Task { @MainActor in
            try await document.setText(contextID: "object", blockID: "p", value: .init(text: "first"))
        }
        await probe.waitUntilSaveEntered()
        // Exact original handler ordering: the second display edit is captured
        // BEFORE its task awaits the first operation. It has not called save.
        try events.textWillEnqueue(contextId: "object", blockId: "p", text: .init(text: "later visible draft"))
        await events.send(contextId: "object", localEvents: [.setText(blockId: "p", text: .init(text: "first"))])
        let beforeACK = await probe.stats()
        XCTAssertEqual(beforeACK.reads, 1)
        XCTAssertEqual(document.pendingTextEdit?.inlineSource, "first")
        XCTAssertEqual(document.undispatchedTextDrafts.first?.value.text, "later visible draft")
        await probe.releaseSave()
        try await write.value
        XCTAssertNil(document.pendingTextEdit)
        XCTAssertEqual(document.retainedSnapshot?.blocks.first?.text, "first")
        XCTAssertEqual(document.infoContainer.get(id: "p")?.textContent?.text, "old",
                       "ACK must not publish a model replacement over the later display draft")
        XCTAssertEqual(document.undispatchedTextDrafts.first?.base.nativeVersion, fixture.initial.nativeVersion)
        XCTAssertFalse(document.permissions.canEditBlocks)
        do { try await document.close(); XCTFail("Close silently discarded the later draft") }
        catch { XCTAssertEqual(error as? ManagedAnyEditorError, .undispatchedDraft) }
    }

    func testUncertainWriteRetainsExactIntentAndOnlyExplicitHistoricalReconciliationClearsIt() async throws {
        let fixture = try ManagedProjectionFixture()
        let probe = ManagedProjectionProbe(fixture: fixture, loseAcknowledgement: true)
        let document = try fixture.document(probe: probe)
        try await document.open()
        do {
            try await document.setText(contextID: "object", blockID: "p", value: .init(text: "committed but lost"))
            XCTFail("Uncertain save was reported as success")
        } catch { XCTAssertNotNil(error as? UnifiedDocumentFailure) }
        let original = try XCTUnwrap(document.pendingTextEdit)
        do {
            try await document.setText(contextID: "object", blockID: "p", value: .init(text: "newer unsent"))
            XCTFail("Pending native intention was silently replaced")
        } catch { XCTAssertEqual(error as? ManagedAnyEditorError, .pendingWrite(original.operationID)) }
        XCTAssertEqual(document.pendingTextEdit?.operationID, original.operationID)
        XCTAssertEqual(document.pendingTextEdit?.base.responses.blockQuery, original.base.responses.blockQuery)
        try await document.reconcilePendingTextEdit(operationID: original.operationID)
        let stats = await probe.stats()
        XCTAssertEqual(stats.saves, 1)
        XCTAssertEqual(stats.reconciliations.count, 1)
        XCTAssertEqual(stats.reconciliations.first?.operationID, original.operationID)
        XCTAssertEqual(stats.reconciliations.first?.base.nativeVersion, original.base.nativeVersion)
        XCTAssertEqual(stats.reconciliations.first?.base.engineStartedAt, original.base.engineStartedAt)
        XCTAssertEqual(stats.reconciliations.first?.inlineSource, original.inlineSource)
        XCTAssertNil(document.pendingTextEdit)
        XCTAssertEqual(document.lastAcknowledgement?.strength, .historicalMutation)
        XCTAssertNil(document.lastAcknowledgement?.observedEditorVersion)
        XCTAssertEqual(document.retainedSnapshot?.blocks.first?.text, "committed but lost")
        XCTAssertEqual(document.undispatchedTextDrafts.first?.value.text, "newer unsent")
    }

    func testMissingHistoricalProofDoesNotRetryOrClearPendingFromMatchingText() async throws {
        let fixture = try ManagedProjectionFixture()
        let probe = ManagedProjectionProbe(fixture: fixture, loseAcknowledgement: true, proofAvailable: false)
        let document = try fixture.document(probe: probe)
        try await document.open()
        do { try await document.setText(contextID: "object", blockID: "p", value: .init(text: "same current text")) }
        catch { /* Intended uncertain fixture. */ }
        let original = try XCTUnwrap(document.pendingTextEdit)
        do { try await document.reconcilePendingTextEdit(operationID: original.operationID); XCTFail("Absent proof cleared pending") }
        catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .unresolvedWrite(original.operationID)) }
        XCTAssertEqual(document.pendingTextEdit?.operationID, original.operationID)
        XCTAssertNil(document.lastAcknowledgement)
        let stats = await probe.stats()
        XCTAssertEqual(stats.saves, 1)
        XCTAssertEqual(stats.reads, 1, "Matching current text is not consulted as a write receipt")
    }

    func testRetirementStopsNewAdmissionsAndDrainKeepsAdmittedWrite() async throws {
        let fixture = try ManagedProjectionFixture()
        let probe = ManagedProjectionProbe(fixture: fixture, holdSave: true)
        let document = try fixture.document(probe: probe)
        try await document.open()
        let write = Task { @MainActor in
            try await document.setText(contextID: "object", blockID: "p", value: .init(text: "admitted"))
        }
        await probe.waitUntilSaveEntered()
        document.retire()
        let draining = Task { await document.drain(); return await probe.completedSave() }
        do { try await document.setText(contextID: "object", blockID: "p", value: .init(text: "late")); XCTFail("Retired model admitted a write") }
        catch { XCTAssertEqual(error as? ManagedAnyEditorError, .retired) }
        await Task.yield()
        await probe.releaseSave()
        do { try await write.value; XCTFail("Retired document published new state") }
        catch { XCTAssertEqual(error as? ManagedAnyEditorError, .retired) }
        let completedBeforeDrain = await draining.value
        XCTAssertTrue(completedBeforeDrain)
        XCTAssertNotNil(document.lastAcknowledgement, "A known receipt survives failed current-owner delivery")
        XCTAssertNotNil(document.pendingTextEdit, "Retirement cannot silently delete the original intention")
        XCTAssertFalse(document.isOpened)
        let stats = await probe.stats()
        XCTAssertEqual(stats.saves, 1)
    }

    private static func mark(_ type: Anytype_Model_Block.Content.Text.Mark.TypeEnum,
                             from: Int32, to: Int32) -> Anytype_Model_Block.Content.Text.Mark {
        var value = Anytype_Model_Block.Content.Text.Mark()
        value.type = type; value.range.from = from; value.range.to = to
        return value
    }
}

private struct ManagedProjectionFixture: Sendable {
    let generation: UUID
    let run: String
    let reference: UnifiedDocumentReference
    let initial: UnifiedDocumentSnapshot

    init() throws {
        let generation = UUID(), run = "fixture-native-run"
        self.generation = generation; self.run = run
        let scope = try UnifiedDocumentScope(accountID: "account", workspaceID: "workspace", spaceID: "space")
        let reference = try UnifiedDocumentReference(scope: scope, logicalID: UUID(), nativeObjectID: "object")
        self.reference = reference
        initial = try Self.snapshot(reference: reference, generation: generation, run: run, text: "old", version: "v1")
    }

    @MainActor
    func document(probe: ManagedProjectionProbe) throws -> ManagedAnyDocument {
        let operations = try ManagedAnyEditorOperations(ownerGeneration: generation, engineStartedAt: run,
            read: { _ in await probe.read() },
            save: { base, block, source, operation in
                try await probe.save(base: base, blockID: block, source: source, operationID: operation)
            },
            reconcile: { base, block, source, operation in
                try await probe.reconcile(base: base, blockID: block, source: source, operationID: operation)
            }, validate: {})
        return try ManagedAnyDocument(reference: reference, operations: operations)
    }

    func current(text: String) throws -> UnifiedDocumentSnapshot {
        try Self.snapshot(reference: reference, generation: generation, run: run, text: text, version: "v2")
    }

    func withFirstBlock(type: String, style: AnyJSON) throws -> UnifiedDocumentSnapshot {
        let decoder = JSONDecoder(), encoder = JSONEncoder()
        var response = try XCTUnwrap(decoder.decode(AnyJSON.self, from: initial.responses.blockQuery).object)
        var rows = try XCTUnwrap(response["records"]?.array)
        var first = try XCTUnwrap(rows.first?.object)
        first["type"] = .string(type); first["style"] = style; rows[0] = .object(first)
        response["records"] = .array(rows)
        let native = try AnyEditorSnapshot(spaceID: reference.scope.spaceID, objectID: reference.nativeObjectID,
            title: initial.title, response: .object(response))
        return .init(reference: reference, nativeVersion: initial.nativeVersion,
            engineStartedAt: run, ownerGeneration: generation, native: native,
            nativeObject: initial.nativeObject, markdown: initial.markdown,
            responses: .init(identity: initial.responses.identity, object: initial.responses.object,
                blockQuery: try encoder.encode(AnyJSON.object(response)), markdown: initial.responses.markdown))
    }

    func receipt(operationID: UUID, current: UnifiedDocumentSnapshot?) -> UnifiedEditResult {
        .init(acknowledgement: .init(operationID: operationID, document: reference,
            strength: .historicalMutation, nativeVersionID: "fixture-history-proof", observedEditorVersion: nil,
            nativeResponse: Data("component fixture only".utf8)), currentSnapshot: current)
    }

    private static func snapshot(reference: UnifiedDocumentReference, generation: UUID, run: String,
                                 text: String, version: String) throws -> UnifiedDocumentSnapshot {
        func block(_ id: String, _ type: String, _ text: String, _ parent: String, _ position: String) -> AnyJSON {
            .object(["id": .string(id), "type": .string(type), "text": .string(text),
                     "nav": .object(["parentId": .string(parent), "pos": .string(position)]),
                     "_ver": .object(["*": .string(version)]), "style": .object([:]),
                     "opaque": .object(["integer": .integer(9_007_199_254_740_993), "text": .string("e\u{0301}")])])
        }
        let rows: AnyJSON = .object(["records": .array([
            block("p", "paragraph", text, "", "a"),
            block("future", "future-native-widget", "", "", "b"),
            block("inside", "paragraph", "preserve", "future", "a")
        ]), "total": .integer(3), "hasNext": .bool(false)])
        let object: AnyJSON = .object(["id": .string(reference.nativeObjectID), "spaceId": .string(reference.scope.spaceID),
            "any": .object(["name": .string("עברית"), "type": .string("page")]),
            "_ver": .object(["*": .string(version)]), "_applySeq": .integer(1),
            "unrecognized": .object(["hanlin": .string("retain exact original native object"),
                                       "n": .integer(9_007_199_254_740_993)])])
        let native = try AnyEditorSnapshot(spaceID: reference.scope.spaceID, objectID: reference.nativeObjectID,
                                          title: "עברית", response: rows)
        let encode = JSONEncoder()
        let responses = try UnifiedNativeResponses(
            identity: encode.encode(AnyJSON.object(["logicalId": .string(reference.logicalID.uuidString.lowercased()),
                                                   "objectId": .string(reference.nativeObjectID)])),
            object: encode.encode(AnyJSON.object(["objectId": .string(reference.nativeObjectID), "record": object])),
            blockQuery: encode.encode(rows),
            markdown: encode.encode(AnyJSON.object(["version": .string(version), "content": .string(text)])))
        return .init(reference: reference, nativeVersion: version, engineStartedAt: run, ownerGeneration: generation,
                     native: native, nativeObject: object, markdown: text, responses: responses)
    }
}

private actor ManagedProjectionProbe {
    let fixture: ManagedProjectionFixture
    var snapshot: UnifiedDocumentSnapshot
    var readCount = 0
    var saveCalls: [ManagedAnyPendingTextEdit] = []
    var reconciliationCalls: [ManagedAnyPendingTextEdit] = []
    var holdSave: Bool
    var loseAcknowledgement: Bool
    let proofAvailable: Bool
    var saveFinished = false
    var release: CheckedContinuation<Void, Never>?
    var entered: [CheckedContinuation<Void, Never>] = []

    init(fixture: ManagedProjectionFixture, initialSnapshot: UnifiedDocumentSnapshot? = nil, holdSave: Bool = false,
         loseAcknowledgement: Bool = false, proofAvailable: Bool = true) {
        self.fixture = fixture; snapshot = initialSnapshot ?? fixture.initial; self.holdSave = holdSave
        self.loseAcknowledgement = loseAcknowledgement; self.proofAvailable = proofAvailable
    }

    func read() -> UnifiedDocumentSnapshot { readCount += 1; return snapshot }

    func save(base: UnifiedDocumentSnapshot, blockID: String, source: String,
              operationID: UUID) async throws -> UnifiedEditResult {
        saveCalls.append(.init(operationID: operationID, base: base, blockID: blockID, inlineSource: source))
        let waiters = entered; entered.removeAll(); waiters.forEach { $0.resume() }
        if holdSave { await withCheckedContinuation { release = $0 } }
        snapshot = try fixture.current(text: source)
        saveFinished = true
        if loseAcknowledgement { loseAcknowledgement = false; throw UnifiedDocumentFailure.unresolvedWrite(operationID) }
        return fixture.receipt(operationID: operationID, current: snapshot)
    }

    func reconcile(base: UnifiedDocumentSnapshot, blockID: String, source: String,
                   operationID: UUID) throws -> UnifiedEditResult {
        reconciliationCalls.append(.init(operationID: operationID, base: base, blockID: blockID, inlineSource: source))
        guard proofAvailable else { throw UnifiedDocumentFailure.unresolvedWrite(operationID) }
        return fixture.receipt(operationID: operationID, current: nil)
    }

    func waitUntilSaveEntered() async {
        if !saveCalls.isEmpty { return }
        await withCheckedContinuation { entered.append($0) }
    }
    func releaseSave() { holdSave = false; release?.resume(); release = nil }
    func completedSave() -> Bool { saveFinished }
    func stats() -> (reads: Int, saves: Int, reconciliations: [ManagedAnyPendingTextEdit]) {
        (readCount, saveCalls.count, reconciliationCalls)
    }
}
#endif
