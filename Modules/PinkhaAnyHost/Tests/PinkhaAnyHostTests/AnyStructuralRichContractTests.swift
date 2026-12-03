import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

final class AnyStructuralRichContractTests: XCTestCase {
    func testSourceUTF16RetainsDecomposedHebrewAndRejectsHalfSurrogate() throws {
        let source = "**שָׁלוֹם** e\u{301} 😀 [מקור](https://example.invalid/x)"
        let units = Array(source.utf16)
        let emoji = try XCTUnwrap(units.firstIndex(of: 0xD83D))
        let operation = try AnyStructuralRichOperation.setInline(blockID: "block-a",
            sourceInlineMarkdown: source, sourceRangeUTF16: NSRange(location: emoji, length: 2),
            replacementInlineMarkdown: "🕮")
        let payload = try XCTUnwrap(operation.original["Inline"])
        XCTAssertTrue(try payload.requireString("SourceInlineMarkdown").utf8.elementsEqual(source.utf8))
        XCTAssertEqual(payload["SourceStartUTF16"]?.integer, Int64(emoji))
        XCTAssertEqual(payload["SourceLengthUTF16"]?.integer, 2)
        XCTAssertThrowsError(try AnyStructuralRichOperation.setInline(blockID: "block-a",
            sourceInlineMarkdown: source, sourceRangeUTF16: NSRange(location: emoji + 1, length: 1),
            replacementInlineMarkdown: "x"))
        XCTAssertThrowsError(try AnyStructuralRichOperation.setInline(blockID: "block-a",
            sourceInlineMarkdown: source, sourceRangeUTF16: NSRange(location: emoji, length: 1),
            replacementInlineMarkdown: "x"))
        // A combining scalar boundary is permitted; it is not a grapheme index.
        let decomposed = try AnyStructuralRichOperation.setInline(blockID: "block-a",
            sourceInlineMarkdown: "e\u{301}", sourceRangeUTF16: NSRange(location: 1, length: 1),
            replacementInlineMarkdown: "\u{300}")
        XCTAssertTrue(try decomposed.original["Inline"]!.requireString("SourceInlineMarkdown")
            .utf8.elementsEqual("e\u{301}".utf8))
    }

    func testClosedVariantsRequireExplicitNullAndProtectReservedSource() throws {
        let operation = try AnyStructuralRichOperation.remove(blockID: "native-leaf")
        XCTAssertEqual(operation.original["Inline"], .null)
        var missing = try XCTUnwrap(operation.original.object)
        missing.removeValue(forKey: "Inline")
        XCTAssertThrowsError(try AnyStructuralRichOperation(validating: .object(missing)))
        var mixed = try XCTUnwrap(operation.original.object)
        mixed["Move"] = .object(["BlockID": .string("native-leaf"), "TargetID": .string("other"), "Placement": .string("before")])
        XCTAssertThrowsError(try AnyStructuralRichOperation(validating: .object(mixed)))
        for source in ["[x](pinkha-anchor:abc)", "PINKHA-ANCHOR:abc"] {
            XCTAssertThrowsError(try AnyStructuralRichOperation.setInline(blockID: "native-leaf",
                sourceInlineMarkdown: source, sourceRangeUTF16: NSRange(location: 0, length: 0),
                replacementInlineMarkdown: "x"))
            XCTAssertThrowsError(try AnyStructuralRichOperation.setInline(blockID: "native-leaf",
                sourceInlineMarkdown: "plain", sourceRangeUTF16: NSRange(location: 0, length: 0),
                replacementInlineMarkdown: source))
        }
        // A marker assembled across a splice boundary must also be refused.
        XCTAssertThrowsError(try AnyStructuralRichOperation.setInline(blockID: "native-leaf",
            sourceInlineMarkdown: "pinkha-:x", sourceRangeUTF16: NSRange(location: 7, length: 0),
            replacementInlineMarkdown: "anchor"))
    }

    func testExplicitStyleRemovalDoesNotCoerceOrInventNativeValues() throws {
        let operation = try AnyStructuralRichOperation.setStyle(blockID: "native-a", type: .paragraph,
            patch: ["level": .null, "pinkhaWritingDirection": .string("rightToLeft")])
        XCTAssertEqual(operation.original["Style"]?["Patch"]?["level"], .null)
        XCTAssertThrowsError(try AnyStructuralRichOperation.setStyle(blockID: "native-a",
            patch: ["opaqueFutureStyle": .null]))
        XCTAssertThrowsError(try AnyStructuralRichOperation.insert(relativeTo: "native-a", placement: .after,
            type: .heading, style: ["level": .null]))
        XCTAssertThrowsError(try AnyStructuralRichOperation.setStyle(blockID: "native-a",
            patch: ["checked": .integer(1)]))
        XCTAssertThrowsError(try AnyStructuralRichOperation.insert(relativeTo: "native-a", placement: .after,
            type: .divider, inlineMarkdown: "תוכן"))
        let list = try AnyStructuralRichOperation.insert(relativeTo: "native-a", placement: .after,
            type: .listItem, style: ["ordered": .bool(true), "number": .integer(2_147_483_647)])
        XCTAssertEqual(list.original["Insert"]?["Style"]?["number"]?.integer, 2_147_483_647)
    }

    func testNewCapabilityCannotBeInferredFromOldOrAvailabilityOnly() throws {
        var value = Self.capability
        let declared = try AnyStructuralRichCapabilities(.object(value))
        XCTAssertTrue(declared.serviceAvailable)
        XCTAssertFalse(declared.mutationQualified)
        XCTAssertThrowsError(try declared.requireMutation())
        value["completeRichRuntimeQualified"] = .bool(true)
        value["completeRichActivated"] = .bool(true)
        XCTAssertFalse(try AnyStructuralRichCapabilities(.object(value)).mutationQualified)
        value.removeValue(forKey: "completeRichContract")
        XCTAssertThrowsError(try AnyStructuralRichCapabilities(.object(value)))
    }

    #if canImport(Darwin)
    func testRichCaptureColdLoadAndSameIDCrossContractCollisionUseOriginalJournal() throws {
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false,
            attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: "rich-test-account", spaceID: "rich-test-space")
        let id = String(repeating: "a", count: 64)
        let operation = try AnyStructuralRichOperation.setInline(blockID: "native-a",
            sourceInlineMarkdown: "שָׁלוֹם", sourceRangeUTF16: NSRange(location: 0, length: 0),
            replacementInlineMarkdown: "**חדש** ")
        let request = try AnyStructuralRichCaptureRequest(validating: .object([
            "Contract": .string(AnyStructuralRichContract.contract), "ObjectID": .string("native-document"),
            "EpochCID": .string("original-epoch"), "OperationID": .string(id),
            "ExpectedProjectionSHA256": .string(String(repeating: "b", count: 64)),
            "ExpectedNativeParents": .array([.string("original-parent")]), "Operation": operation.original
        ]))
        var first: AnyStructuralIntentJournal? = try .openForTesting(workspace: workspace, networkID: "rich-test-network", parent: parent)
        try first!.reserve(objectID: "native-document", operationID: id,
            kind: AnyStructuralRichContract.contract, request: request.request)
        first = nil
        let reopened = try AnyStructuralIntentJournal.openForTesting(workspace: workspace,
            networkID: "rich-test-network", parent: parent)
        let entry = try reopened.entry(id)
        XCTAssertTrue(try AnyStructuralContract.same(entry.request, request.request))
        XCTAssertEqual(entry.kind, AnyStructuralRichContract.contract)
        XCTAssertTrue(entry.inputs.isEmpty)
        try reopened.reserve(objectID: "native-document", operationID: id,
            kind: AnyStructuralRichContract.contract, request: request.request)
        XCTAssertThrowsError(try reopened.reserve(objectID: "native-document", operationID: id,
            kind: AnyStructuralCompleteWindowContract.contract, request: request.request))
        var changed = try XCTUnwrap(request.request.object)
        changed["Operation"] = try AnyStructuralRichOperation.remove(blockID: "native-a").original
        XCTAssertThrowsError(try reopened.reserve(objectID: "native-document", operationID: id,
            kind: AnyStructuralRichContract.contract, request: .object(changed)))
        XCTAssertTrue(try AnyStructuralContract.same(reopened.entry(id).request, request.request))
    }
    #endif

    private static var capability: [String: AnyJSON] {
        ["contract": .string(AnyStructuralContract.transport),
         "serviceContract": .string(AnyStructuralContract.service),
         "groupGrammar": .string(AnyStructuralContract.grammar),
         "keyboardContract": .string(AnyStructuralContract.keyboard),
         "completeWindowContract": .string(AnyStructuralCompleteWindowContract.contract),
         "completeWindowGroupGrammar": .string(AnyStructuralContract.grammar),
         "completeWindowReadGrammar": .string(AnyTorahQuoteContract.contract),
         "torahQuoteContract": .string(AnyTorahQuoteContract.contract),
         "torahQuoteGrammar": .string(AnyTorahQuoteContract.contract),
         "torahQuoteRuntimeQualified": .bool(false), "torahQuoteActivated": .bool(false),
         "completeWindowServiceAvailable": .bool(true), "completeWindowRuntimeQualified": .bool(false),
         "completeWindowActivated": .bool(false), "runtimeQualified": .bool(false),
         "keyboardActivated": .bool(false), "torahQuoteServiceAvailable": .bool(true),
         "completeRichContract": .string(AnyStructuralRichContract.contract),
         "completeRichOperations": .array(AnyStructuralRichOperationKind.allCases.map { .string($0.rawValue) }),
         "completeRichServiceAvailable": .bool(true), "completeRichRuntimeQualified": .bool(false),
         "completeRichActivated": .bool(false), "completeRichSemanticMarkerEditing": .bool(false)]
    }
}
