import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Actual public native DTOs through original Host consumers. This does not
/// create an HTTP envelope, qualify a capability or exercise Store delivery.
final class AnyStructuralCompleteWindowContractTests: XCTestCase {
    func testNativeCompleteProposalUsesOriginalV2RecordAndFullWindow() throws {
        let corpus = try NativeStructuralCompleteVectorCorpus()
        XCTAssertEqual(corpus.cases.map(\.rootKind), ["creation-v2", "source-v1"])
        for item in corpus.cases {
            let workspace = try AnyTorahWorkspace(accountID: item.binding.requireString("AccountID"),
                spaceID: item.binding.requireString("SpaceID"))
            let objectID = try item.binding.requireString("ObjectID")
            let request = try item.value("request")
            let inner = try XCTUnwrap(request["Request"])
            let proposal = try item.value("proposal")
            let before = try AnyTorahQuoteRead(item.value("beforeRead"), workspace: workspace,
                objectID: objectID, expectedEpoch: item.epochCID)
            let after = try AnyTorahQuoteRead(item.value("read"), workspace: workspace,
                objectID: objectID, expectedEpoch: item.epochCID)
            let reopened = try AnyTorahQuoteRead(item.value("readAfterReopen"), workspace: workspace,
                objectID: objectID, expectedEpoch: item.epochCID)
            let blockID = try inner.requireString("BlockID")
            let oldBlock = try XCTUnwrap(before.editor.block(blockID))
            let newBlock = try XCTUnwrap(after.editor.block(blockID))
            XCTAssertEqual(oldBlock.type, "quote")
            XCTAssertEqual(request["Contract"], .string(AnyStructuralCompleteWindowContract.contract))
            XCTAssertEqual(inner["Contract"], .string(AnyStructuralContract.keyboard))
            XCTAssertEqual(inner["Action"], .string("edit"))
            XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(proposal["Request"])), try completeVectorJSONBytes(request))
            let nativeInput = try XCTUnwrap(proposal["Input"]?["Input"])
            XCTAssertEqual(proposal["Input"]?["Contract"], .string(AnyStructuralCompleteWindowContract.contract))
            XCTAssertEqual(nativeInput["Contract"], .string(AnyStructuralContract.service))
            XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(nativeInput["Binding"])), try completeVectorJSONBytes(item.binding))
            XCTAssertEqual(proposal["CurrentStoreWriterCheckedAtCapture"], .bool(true))
            XCTAssertEqual(proposal["CurrentWriterLeaseGranted"], .bool(false))

            let draft = try inner.requireString("DraftText")
            let start = try XCTUnwrap(inner["SelectionUTF16"]?.integer)
            let length = try XCTUnwrap(inner["SelectionLengthUTF16"]?.integer)
            guard start >= 0, length >= 0, start <= Int64(draft.utf16.count),
                  length <= Int64(draft.utf16.count) - start else {
                throw NativeStructuralCompleteVectorFailure.invalidData
            }
            let selection = NSRange(location: Int(start), length: Int(length))
            let captured = try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                blockID: blockID, action: .edit, draft: draft, selection: selection,
                revision: 7, isComposing: false)
            XCTAssertEqual(captured.request["Contract"], .string(AnyStructuralCompleteWindowContract.contract))
            XCTAssertEqual(captured.original.draftRevision, 7)
            _ = try AnyStructuralContract.digest(captured.operationID)
            XCTAssertEqual(captured.operationID, captured.original.operationID)
            XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(captured.request["Request"])),
                try completeVectorJSONBytes(captured.original.request))
            // The original constructor creates a NEW local operation. Compare
            // every other field without replacing either native request or ID.
            var actualFields = try XCTUnwrap(captured.original.request.object)
            var nativeFields = try XCTUnwrap(inner.object)
            XCTAssertNotNil(actualFields.removeValue(forKey: "OperationID"))
            XCTAssertNotNil(nativeFields.removeValue(forKey: "OperationID"))
            XCTAssertEqual(try completeVectorJSONBytes(.object(actualFields)), try completeVectorJSONBytes(.object(nativeFields)))

            let literal = "שָׁ 🧭 e\u{0301}"
            let literalInput = try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                blockID: blockID, action: .edit, draft: literal,
                selection: .init(location: literal.utf16.count, length: 0), revision: 8, isComposing: false)
            XCTAssertEqual(Data(try literalInput.original.request.requireString("DraftText").utf8), Data(literal.utf8))
            let highSurrogate = try XCTUnwrap(Array(draft.utf16).firstIndex { (0xD800...0xDBFF).contains($0) })
            XCTAssertThrowsError(try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                blockID: blockID, action: .edit, draft: draft,
                selection: .init(location: highSurrogate + 1, length: 0), revision: 9, isComposing: false))
            XCTAssertThrowsError(try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                blockID: blockID, action: .edit, draft: draft, selection: selection, revision: 9, isComposing: true))
            for action in [AnyStructuralKeyboardAction.returnKey, .backspace] {
                XCTAssertThrowsError(try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                    blockID: blockID, action: action, draft: draft,
                    selection: .init(location: 0, length: 0), revision: 9, isComposing: false))
            }
            XCTAssertThrowsError(try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                blockID: blockID, action: .edit, draft: "**unsupported rich input**",
                selection: .init(location: 0, length: 0), revision: 9, isComposing: false))
            XCTAssertThrowsError(try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                blockID: blockID, action: .edit, draft: String(repeating: "x", count: 65_537),
                selection: .init(location: 0, length: 0), revision: 9, isComposing: false))
            XCTAssertThrowsError(try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID + "-other",
                blockID: blockID, action: .edit, draft: draft, selection: selection, revision: 9, isComposing: false))
            let paragraph = try XCTUnwrap(before.editor.blocks.first { $0.type == "paragraph" })
            for action in [AnyStructuralKeyboardAction.edit, .returnKey] {
                let ordinary = try AnyStructuralCompleteKeyboardInput(read: before, objectID: objectID,
                    blockID: paragraph.id, action: action, draft: paragraph.rawText,
                    selection: .init(location: 0, length: 0), revision: 10, isComposing: false)
                XCTAssertEqual(Data(try ordinary.original.request.requireString("BlockID").utf8), Data(paragraph.id.utf8))
                XCTAssertEqual(ordinary.original.request["ExpectedProjectionSHA256"], inner["ExpectedProjectionSHA256"])
                XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(ordinary.original.request["ExpectedNativeParents"])),
                    try completeVectorJSONBytes(XCTUnwrap(inner["ExpectedNativeParents"])))
            }
            XCTAssertThrowsError(try AnyStructuralRead(before.native.editor, workspace: workspace, objectID: objectID),
                "Original v2 must not accept a complete quote frontier")
            let badOuter = try completeVectorReplacing(item.value("beforeRead"), "Contract",
                with: .string(AnyStructuralContract.service))
            XCTAssertThrowsError(try AnyTorahQuoteRead(badOuter, workspace: workspace, objectID: objectID))

            XCTAssertEqual(before.native.effects.count, 1)
            XCTAssertEqual(after.native.effects.count, 1)
            let originalEffect = try XCTUnwrap(before.native.effects.first)
            let currentEffect = try XCTUnwrap(after.native.effects.first)
            XCTAssertEqual(try completeVectorJSONBytes(originalEffect.original), try completeVectorJSONBytes(currentEffect.original),
                "Body editing must not rewrite the captured quote/source or its historical effect")
            XCTAssertEqual(Data(oldBlock.id.utf8), Data(newBlock.id.utf8))
            XCTAssertEqual(Data(oldBlock.originID.utf8), Data(newBlock.originID.utf8))
            XCTAssertEqual(Data(oldBlock.birthCID.utf8), Data(newBlock.birthCID.utf8))
            XCTAssertEqual(Data(oldBlock.stateWriter.utf8), Data(newBlock.stateWriter.utf8))
            for key in ["Type", "ParentID", "Position"] {
                XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(oldBlock.original[key])),
                    try completeVectorJSONBytes(XCTUnwrap(newBlock.original[key])))
            }
            XCTAssertEqual(Data(newBlock.rawText.utf8), Data(draft.utf8))
            XCTAssertEqual(Data(newBlock.displayText.utf8), Data(draft.utf8))
            XCTAssertNotEqual(currentEffect.quoteUTF8, Data(newBlock.rawText.utf8),
                "The genuine corpus must distinguish historical quote text from its later body edit")
            for block in [oldBlock, newBlock] {
                XCTAssertEqual(block.canonicalContent, try completeVectorBytes(block.original["CanonicalContent"]))
                XCTAssertEqual(AnyContentDigest.sha256(block.canonicalContent), block.contentSHA256)
            }
            XCTAssertTrue(try AnyStructuralKeyboardInput.matchesReadback(after.editor, request: inner, focusID: blockID))
            XCTAssertTrue(try AnyStructuralKeyboardInput.matchesReadback(reopened.editor, request: inner, focusID: blockID))

            let firstReceipt = try XCTUnwrap(item.value("prepared")["Record"])
            for (recordKey, inputKey) in [("Binding", "Binding"), ("EpochCID", "EpochCID"),
                ("SeedActivationCID", "SeedActivationCID"), ("SeedSHA256", "ExpectedSeedSHA256"),
                ("ExpectedProjectionSHA256", "ExpectedProjectionSHA256"), ("NativeParents", "ExpectedNativeParents")] {
                XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(firstReceipt[recordKey])),
                    try completeVectorJSONBytes(XCTUnwrap(nativeInput[inputKey])))
            }
            let changeID = try firstReceipt.requireString("ChangeID")
            let currentOutcome = try XCTUnwrap(after.editor.outcome(changeID))
            XCTAssertEqual(currentOutcome["Status"], .string("applied-provisionally"))
            let immutable = ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
                "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256", "NativeParents", "NativeRecordIDs"]
            for role in ["prepared", "stored", "statusAfterReopen", "replayed"] {
                let receipt = try item.value(role)
                XCTAssertEqual(receipt["Contract"], .string(AnyStructuralCompleteWindowContract.contract))
                let record = try XCTUnwrap(receipt["Record"])
                XCTAssertEqual(record["Contract"], .string(AnyStructuralContract.service))
                XCTAssertEqual(record["Grammar"], .string(AnyStructuralContract.grammar))
                XCTAssertEqual(record["NativeRecordObserved"], .bool(role != "prepared"))
                XCTAssertEqual(record["CurrentWriterLeaseGranted"], .bool(false))
                XCTAssertEqual(record["ProjectionQualified"], .bool(false))
                XCTAssertEqual(record["GlobalConflictAcceptanceFinal"], .bool(false))
                for key in immutable {
                    XCTAssertEqual(try completeVectorJSONBytes(XCTUnwrap(record[key])),
                        try completeVectorJSONBytes(XCTUnwrap(firstReceipt[key])))
                }
            }
            XCTAssertEqual(try completeVectorJSONBytes(sharedRead(item.value("read"))),
                try completeVectorJSONBytes(sharedRead(item.value("readAfterReopen"))),
                "Only the native owner's two local sequence counters are excluded across reopen")
        }
    }

    private func sharedRead(_ value: AnyJSON) throws -> AnyJSON {
        var outer = try XCTUnwrap(value.object)
        var editor = try XCTUnwrap(value["Editor"]?.object)
        XCTAssertNotNil(editor.removeValue(forKey: "LocalAddSeq"))
        XCTAssertNotNil(editor.removeValue(forKey: "LocalApplySeq"))
        outer["Editor"] = .object(editor)
        return .object(outer)
    }
}
