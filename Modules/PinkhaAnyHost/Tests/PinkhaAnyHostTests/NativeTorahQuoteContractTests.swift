import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// The valid baseline and complete reads are native-marshalled public DTOs.
/// These methods exercise the original Host consumers, not a linked runtime,
/// account permission, HTTP response delivery or structural UI activation.
final class NativeTorahQuoteContractTests: XCTestCase {
    func testCaptureUsesOriginalLiteralDirectionAndUTF16Selection() throws {
        let corpus = try NativeTorahVectorCorpus()
        let captured = try corpus.value("capture")
        let binding = try XCTUnwrap(captured["Binding"])
        let workspace = try AnyTorahWorkspace(accountID: binding.requireString("AccountID"),
            spaceID: binding.requireString("SpaceID"))
        let objectID = try binding.requireString("ObjectID")
        let current = try AnyStructuralRead(corpus.value("beforeRead"), workspace: workspace, objectID: objectID)
        let nativeRequest = try corpus.value("captureRequest")
        let selectionValue = try XCTUnwrap(nativeRequest["Selection"])
        let selectedID = try selectionValue.requireString("BlockID")
        let selected = try XCTUnwrap(current.block(selectedID))
        let selection = NSRange(location: Int(try XCTUnwrap(selectionValue["StartUTF16"]?.integer)),
            length: Int(try XCTUnwrap(selectionValue["LengthUTF16"]?.integer)))
        let source = try AnyTorahQuoteSourceCapture(native: XCTUnwrap(nativeRequest["Source"]))
        let quote = try torahVectorBytes(nativeRequest["QuoteUTF8"])
        let direction = try XCTUnwrap(AnyWritingDirection(rawValue: nativeRequest.requireString("QuoteDirection")))
        let operationID = try nativeRequest.requireString("OperationID")
        let placement: AnyTorahQuotePlacement
        switch try nativeRequest.requireString("Placement") {
        case "before-target": placement = .beforeTarget(try nativeRequest.requireString("TargetBlockID"))
        case "after-last-visible": placement = .afterLastVisible
        default: throw NativeTorahVectorFailure.invalidTestData
        }
        let exact = try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
            selectedBlockID: selectedID, selection: selection, placement: placement,
            quoteUTF8: quote, direction: direction, source: source, operationID: operationID)
        XCTAssertEqual(try torahVectorJSONBytes(exact.request), try torahVectorJSONBytes(nativeRequest),
            "The original public capture must reproduce the complete actual native request without new IDs or a re-encoded provider")
        XCTAssertEqual(exact.operationID, operationID)
        XCTAssertEqual(exact.request["ExpectedNativeParents"], current.original["NativeFrontier"])
        XCTAssertEqual(exact.request["ExpectedProjectionSHA256"], current.original["ProjectionSHA256"])
        XCTAssertEqual(exact.request["Source"], source.nativeJSON)
        XCTAssertEqual(try torahVectorBytes(exact.request["QuoteInlineUTF8"]),
            Data(AnyInlineMarkdown.escapeLiteral(String(decoding: quote, as: UTF8.self)).utf8))

        // Explicit synthetic captured-input DATA. Only the ORIGINAL Host
        // escape implementation is used; there is no new Markdown formatter.
        let literal = "literal **[שָׁ 🧭 e\u{0301}]** \\ <tag>&"
        for variant in [AnyWritingDirection.natural, .leftToRight, .rightToLeft] {
            let input = try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
                selectedBlockID: selectedID, selection: selection, placement: placement,
                quoteUTF8: Data(literal.utf8), direction: variant, source: source, operationID: operationID)
            XCTAssertEqual(input.request["QuoteDirection"]?.string, variant.rawValue)
            XCTAssertEqual(try torahVectorBytes(input.request["QuoteUTF8"]), Data(literal.utf8))
            XCTAssertEqual(try torahVectorBytes(input.request["QuoteInlineUTF8"]),
                Data(AnyInlineMarkdown.escapeLiteral(literal).utf8))
        }
        let before = try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
            selectedBlockID: selectedID, selection: selection, placement: .beforeTarget(selectedID),
            quoteUTF8: quote, direction: direction, source: source, operationID: operationID)
        XCTAssertEqual(before.request["Placement"], .string("before-target"))
        XCTAssertEqual(before.request["TargetBlockID"], .string(selectedID))

        let highSurrogate = try XCTUnwrap(Array(selected.displayText.utf16).firstIndex { (0xD800...0xDBFF).contains($0) },
            "The actual native fixture must retain its non-BMP selection case")
        XCTAssertThrowsError(try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
            selectedBlockID: selectedID, selection: .init(location: highSurrogate + 1, length: 0),
            placement: placement, quoteUTF8: quote, direction: direction, source: source, operationID: operationID))
        XCTAssertThrowsError(try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
            selectedBlockID: selectedID, selection: selection, placement: .beforeTarget("synthetic-missing-target"),
            quoteUTF8: quote, direction: direction, source: source, operationID: operationID))
        XCTAssertThrowsError(try AnyTorahQuoteInsertionCapture(read: current, objectID: "synthetic-wrong-object",
            selectedBlockID: selectedID, selection: selection, placement: placement,
            quoteUTF8: quote, direction: direction, source: source, operationID: operationID))
        XCTAssertThrowsError(try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
            selectedBlockID: selectedID, selection: selection, placement: placement,
            quoteUTF8: Data(String(repeating: "*", count: 65_536).utf8), direction: direction,
            source: source, operationID: operationID)) {
            XCTAssertEqual($0 as? AnyTorahQuoteError, .sourceLimit,
                "Escaped inline bytes have their own finite bound before capture or journal reservation")
        }
        let unsupported = try AnyTorahQuoteSourceCapture(native: torahVectorReplacing(source.nativeJSON,
            "Encoding", with: .string("future.source.v9")))
        XCTAssertThrowsError(try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
            selectedBlockID: selectedID, selection: selection, placement: placement,
            quoteUTF8: quote, direction: direction, source: unsupported, operationID: operationID))
        XCTAssertThrowsError(try AnyTorahQuoteInsertionCapture(read: current, objectID: objectID,
            selectedBlockID: selectedID, selection: selection, placement: placement,
            quoteUTF8: quote, direction: direction, source: source, operationID: String(repeating: "a", count: 32)))
    }

    func testCompleteReadJoinsNativeOutcomesAndFinalBirths() throws {
        let corpus = try NativeTorahVectorCorpus()
        let binding = try XCTUnwrap(corpus.value("capture")["Binding"])
        let workspace = try AnyTorahWorkspace(accountID: binding.requireString("AccountID"),
            spaceID: binding.requireString("SpaceID"))
        let objectID = try binding.requireString("ObjectID")
        let value = try corpus.value("read")
        let single = try AnyTorahQuoteRead(value, workspace: workspace, objectID: objectID)
        let effect = try XCTUnwrap(single.native.effects.first)
        let block = try XCTUnwrap(single.editor.block(effect.finalBlockID))
        XCTAssertEqual(effect.currentOutcome.status, .appliedProvisionally)
        XCTAssertEqual(effect.currentTargetState, .active)
        XCTAssertEqual(Data(block.birthCID.utf8), Data(effect.changeID.utf8))
        XCTAssertEqual(Data(block.originID.utf8), Data(effect.finalBlockID.utf8))
        XCTAssertEqual(block.type, "quote")
        XCTAssertEqual(AnyContentDigest.sha256(block.canonicalContent), block.contentSHA256)
        XCTAssertEqual(block.canonicalContent, try torahVectorBytes(block.original["CanonicalContent"]))
        XCTAssertEqual(Data(block.displayText.utf8), effect.quoteUTF8,
            "This export is the immediate first read, before any subsequent edit")
        XCTAssertThrowsError(try AnyStructuralRead(single.native.editor, workspace: workspace, objectID: objectID),
            "The old v2 facade must not silently accept the new complete grammar")

        let collision = try AnyTorahQuoteRead(corpus.value("collisionRead"), workspace: workspace, objectID: objectID)
        XCTAssertEqual(collision.native.effects.count, 3)
        for candidate in collision.native.effects {
            XCTAssertEqual(candidate.currentOutcome.status, .conflict)
            XCTAssertEqual(candidate.currentTargetState, .notApplied)
            XCTAssertNil(collision.editor.block(candidate.finalBlockID))
            XCTAssertEqual(try torahVectorJSONBytes(XCTUnwrap(collision.editor.outcome(candidate.changeID))),
                try torahVectorJSONBytes(candidate.currentOutcome.original))
        }

        // Deliberately corrupt copies of the actual exported DATA. Canonical
        // content is never decoded/rebuilt here and no valid native receipt is
        // manufactured to exercise an imaginary post-edit state.
        let editor = single.native.editor
        let outcomes = try XCTUnwrap(editor["Outcomes"]?.array)
        let withoutOutcome = outcomes.filter { $0["ChangeID"]?.string != effect.changeID }
        let blocks = try XCTUnwrap(editor["Blocks"]?.array)
        let withoutBirth = blocks.filter { $0["ID"]?.string != effect.finalBlockID }
        let wrongBirth = try blocks.map { row in
            if row["ID"]?.string == effect.finalBlockID {
                return try torahVectorReplacing(row, "BirthCID", with: .string("synthetic-wrong-birth"))
            }
            return row
        }
        let invalidEditors: [AnyJSON] = [
            try torahVectorReplacing(editor, "Outcomes", with: .array(withoutOutcome)),
            try torahVectorReplacing(editor, "Blocks", with: .array(withoutBirth)),
            try torahVectorReplacing(editor, "Blocks", with: .array(wrongBirth)),
            try torahVectorReplacing(editor, "CurrentSignedFrontierVerified", with: .bool(false)),
            try torahVectorReplacing(editor, "CurrentWriterLeaseGranted", with: .bool(true)),
            try torahVectorReplacing(editor, "Grammar", with: .string("synthetic-unknown-grammar"))
        ]
        for invalid in invalidEditors {
            XCTAssertThrowsError(try AnyTorahQuoteRead(torahVectorReplacing(value, "Editor", with: invalid),
                workspace: workspace, objectID: objectID))
        }
        let changedOutcome = try torahVectorReplacing(effect.currentOutcome.original, "Code", with: .string("synthetic-mismatch"))
        let changedEffect = try torahVectorReplacing(effect.original, "CurrentOutcome", with: changedOutcome)
        XCTAssertThrowsError(try AnyTorahQuoteRead(torahVectorReplacing(value, "Effects", with: .array([changedEffect])),
            workspace: workspace, objectID: objectID))
    }
}
