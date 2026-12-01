#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import ProtobufMessages
import Services
import UnifiedDocumentsSDK
import XCTest
@testable import PinkhaAnyOriginalEditor

/// New code-row boundary tests only. The receipts below are component fixtures;
/// they do not establish native execution or original renderer interaction.
@MainActor
final class ManagedAnyCodeTextProjectionTests: XCTestCase {
    func testCodeAdmissionRequiresLiteralRouteAndPreservesNativeLanguageAndOpaqueFields() async throws {
        let fixture = try ManagedCodeProjectionFixture()
        let probe = ManagedCodeProjectionProbe(fixture: fixture)
        let denied = try fixture.document(probe: probe, permitsLiteralCodeText: false)
        try await denied.open()
        XCTAssertEqual(denied.infoContainer.get(id: "code-native")?.content, .unsupported)
        XCTAssertFalse(denied.editableBlockIDs.contains("code-native"))
        do {
            try await denied.setText(contextID: "object", blockID: "code-native", value: .init(text: "changed"))
            XCTFail("A factory without the explicit code input route admitted a write")
        } catch { XCTAssertEqual(error as? UnifiedDocumentFailure, .readOnlyBlock("code-native")) }
        try await denied.close()

        let document = try fixture.document(probe: probe, permitsLiteralCodeText: true)
        try await document.open()
        let info = try XCTUnwrap(document.infoContainer.get(id: "code-native"))
        let expected = BlockText(text: fixture.body, marks: .empty, color: nil, contentType: .code,
            checked: false, number: 1, iconEmoji: "", iconImage: "")
        XCTAssertEqual(info.content, .text(expected))
        XCTAssertEqual(info.id, "code-native")
        XCTAssertTrue(document.editableBlockIDs.contains("code-native"))
        let language = try XCTUnwrap(info.fields[CodeBlockFields.FieldName.codeLanguage])
        XCTAssertEqual(Data(language.stringValue.utf8), Data(fixture.language.utf8))
        XCTAssertEqual(document.retainedSnapshot?.responses.blockQuery, fixture.initial.responses.blockQuery)
        XCTAssertEqual(document.retainedSnapshot?.responses.object, fixture.initial.responses.object)
        XCTAssertEqual(document.infoContainer.get(id: "future")?.content, .unsupported)
        try await document.close()

        let unknownStyle = try fixture.snapshot(text: fixture.body, version: "v1", extraStyle: true)
        let opaqueProbe = ManagedCodeProjectionProbe(fixture: fixture, snapshot: unknownStyle)
        let opaque = try fixture.document(probe: opaqueProbe, permitsLiteralCodeText: true)
        try await opaque.open()
        XCTAssertEqual(opaque.infoContainer.get(id: "code-native")?.content, .unsupported,
                       "An unknown code style is preserved; it is not normalized into an editable row")
        XCTAssertEqual(opaque.retainedSnapshot?.responses.blockQuery, unknownStyle.responses.blockQuery)
        let saved = await probe.saved()
        let opaqueSaved = await opaqueProbe.saved()
        XCTAssertTrue(saved.isEmpty)
        XCTAssertTrue(opaqueSaved.isEmpty)
        try await opaque.close()
    }

    func testLiteralCodeBodyUsesExactTextCASAndRefusesRichMarksWithoutDispatch() async throws {
        let fixture = try ManagedCodeProjectionFixture()
        let probe = ManagedCodeProjectionProbe(fixture: fixture)
        let document = try fixture.document(probe: probe, permitsLiteralCodeText: true)
        try await document.open()

        let same = try ManagedAnyCodeTextProjection.capture(literalText: fixture.body)
        XCTAssertTrue(same.marks.marks.isEmpty)
        try await document.setText(contextID: "object", blockID: "code-native", value: same)
        XCTAssertNil(document.lastAcknowledgement)
        for kind in [Anytype_Model_Block.Content.Text.Mark.TypeEnum.keyboard, .bold, .textColor] {
            var mark = Anytype_Model_Block.Content.Text.Mark()
            mark.type = kind; mark.range.from = 0; mark.range.to = 1
            if kind == .textColor { mark.param = "red" }
            var marks = Anytype_Model_Block.Content.Text.Marks(); marks.marks = [mark]
            do {
                try await document.setText(contextID: "object", blockID: "code-native",
                    value: .init(text: fixture.body, marks: marks))
                XCTFail("A generic caller's code marks were silently stripped")
            } catch { XCTAssertEqual(error as? ManagedAnyEditorError, .unsupportedInline) }
        }
        let before = await probe.saved()
        XCTAssertTrue(before.isEmpty)
        XCTAssertNil(document.pendingTextEdit)
        XCTAssertThrowsError(try ManagedAnyCodeTextProjection.capture(literalText: "a\u{0000}b"))
        XCTAssertThrowsError(try ManagedAnyCodeTextProjection.capture(literalText: String(repeating: "א", count: 32_769)))

        let changed = fixture.body + "\n// **literal** `tick` [source](any://o/space/object) — e\u{301} / é 😀"
        let captured = try ManagedAnyCodeTextProjection.capture(literalText: changed)
        XCTAssertEqual(Data(captured.text.utf8), Data(changed.utf8))
        XCTAssertTrue(captured.marks.marks.isEmpty)
        try await document.setText(contextID: "object", blockID: "code-native", value: captured)
        let saves = await probe.saved()
        XCTAssertEqual(saves.count, 1)
        let edit = try XCTUnwrap(saves.first)
        XCTAssertEqual(edit.blockID, "code-native")
        XCTAssertEqual(Data(edit.inlineSource.utf8), Data(changed.utf8))
        XCTAssertEqual(edit.base.responses.blockQuery, fixture.initial.responses.blockQuery)
        XCTAssertEqual(edit.base.nativeVersion, fixture.initial.nativeVersion)
        XCTAssertEqual(document.lastAcknowledgement?.operationID, edit.operationID)
        XCTAssertEqual(document.reference, fixture.reference)
        let current = try XCTUnwrap(document.retainedSnapshot)
        let nativeCode = try XCTUnwrap(current.blocks.first(where: { $0.id == "code-native" }))
        let originalCode = try XCTUnwrap(fixture.initial.blocks.first(where: { $0.id == "code-native" }))
        XCTAssertEqual(Data(nativeCode.text.utf8), Data(changed.utf8))
        XCTAssertEqual(nativeCode.type, "code")
        XCTAssertEqual(nativeCode.native["style"], originalCode.native["style"])
        XCTAssertEqual(nativeCode.native["opaque"], originalCode.native["opaque"])
        XCTAssertEqual(current.nativeObject, fixture.initial.nativeObject)
        XCTAssertEqual(current.blocks.first(where: { $0.id == "future" })?.native,
                       fixture.initial.blocks.first(where: { $0.id == "future" })?.native)
        try await document.close()
    }
}

private struct ManagedCodeProjectionFixture: Sendable {
    let generation = UUID()
    let run = "component-code-owner"
    let reference: UnifiedDocumentReference
    let language = "future-language-e\u{301}"
    let body = "let מקור = \"בְּרֵאשִׁית e\u{301} / é\"\n// **bold-looking source**, not a mark"
    let initial: UnifiedDocumentSnapshot

    init() throws {
        let scope = try UnifiedDocumentScope(accountID: "account", workspaceID: "workspace", spaceID: "space")
        reference = try .init(scope: scope, logicalID: UUID(), nativeObjectID: "object")
        initial = try Self.makeSnapshot(reference: reference, generation: generation, run: run,
            language: language, text: body, version: "v1", extraStyle: false)
    }

    @MainActor
    func document(probe: ManagedCodeProjectionProbe, permitsLiteralCodeText: Bool) throws -> ManagedAnyDocument {
        let operations = try ManagedAnyEditorOperations(ownerGeneration: generation, engineStartedAt: run,
            permitsLiteralCodeText: permitsLiteralCodeText, read: { _ in await probe.read() },
            save: { base, block, source, operation in
                try await probe.save(.init(operationID: operation, base: base, blockID: block, inlineSource: source))
            }, validate: {})
        return try .init(reference: reference, operations: operations)
    }

    func snapshot(text: String, version: String, extraStyle: Bool = false) throws -> UnifiedDocumentSnapshot {
        try Self.makeSnapshot(reference: reference, generation: generation, run: run,
            language: language, text: text, version: version, extraStyle: extraStyle)
    }

    private static func makeSnapshot(reference: UnifiedDocumentReference, generation: UUID, run: String,
                                     language: String, text: String, version: String,
                                     extraStyle: Bool) throws -> UnifiedDocumentSnapshot {
        var style: [String: AnyJSON] = ["lang": .string(language)]
        if extraStyle { style["futureSyntax"] = .object(["preserve": .string("exact")]) }
        let row: AnyJSON = .object(["id": .string("code-native"), "type": .string("code"), "text": .string(text),
            "style": .object(style), "nav": .object(["parentId": .string(""), "pos": .string("a")]),
            "_ver": .object(["text": .string(version)]),
            "opaque": .object(["hanlin": .string("original-only"), "number": .integer(9_007_199_254_740_993)])])
        let future: AnyJSON = .object(["id": .string("future"), "type": .string("future-widget"),
            "text": .string("opaque e\u{301}"), "style": .object(["data": .string("preserve")]),
            "nav": .object(["parentId": .string(""), "pos": .string("b")]), "_ver": .object(["*": .string("unchanged")])])
        let rows: AnyJSON = .object(["records": .array([row, future]), "total": .integer(2), "hasNext": .bool(false)])
        let object: AnyJSON = .object(["id": .string("object"), "spaceId": .string("space"),
            "any": .object(["name": .string("קוד"), "type": .string("page")]),
            "_ver": .object(["*": .string("metadata-v1")]), "_applySeq": .integer(1),
            "opaque": .object(["annotation": .string("original bytes belong to their existing authority")])])
        let native = try AnyEditorSnapshot(spaceID: "space", objectID: "object", title: "קוד", response: rows)
        let encoder = JSONEncoder()
        let responses = try UnifiedNativeResponses(
            identity: encoder.encode(AnyJSON.object(["objectId": .string("object"),
                "logicalId": .string(reference.logicalID.uuidString.lowercased())])),
            object: encoder.encode(AnyJSON.object(["objectId": .string("object"), "record": object])),
            blockQuery: encoder.encode(rows),
            markdown: encoder.encode(AnyJSON.object(["version": .string(version), "content": .string(text)])))
        return .init(reference: reference, nativeVersion: version, engineStartedAt: run, ownerGeneration: generation,
            native: native, nativeObject: object, markdown: text, responses: responses)
    }
}

private actor ManagedCodeProjectionProbe {
    let fixture: ManagedCodeProjectionFixture
    var snapshot: UnifiedDocumentSnapshot
    var saves: [ManagedAnyPendingTextEdit] = []

    init(fixture: ManagedCodeProjectionFixture, snapshot: UnifiedDocumentSnapshot? = nil) {
        self.fixture = fixture
        self.snapshot = snapshot ?? fixture.initial
    }

    func read() -> UnifiedDocumentSnapshot { snapshot }
    func saved() -> [ManagedAnyPendingTextEdit] { saves }
    func save(_ edit: ManagedAnyPendingTextEdit) throws -> UnifiedEditResult {
        saves.append(edit)
        snapshot = try fixture.snapshot(text: edit.inlineSource, version: "v2")
        return .init(acknowledgement: .init(operationID: edit.operationID, document: fixture.reference,
            strength: .historicalMutation, nativeVersionID: "component-receipt-only", observedEditorVersion: nil,
            nativeResponse: Data("component fixture, not native evidence".utf8)), currentSnapshot: snapshot)
    }
}
#endif
