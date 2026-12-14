import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

final class AnyStructuralRichReadTests: XCTestCase {
    // The unmodified file was emitted by the actual native creation-v2 Store
    // read on Google. All mutations below are labeled decoder DATA checks;
    // they do not assert a native execution, signature or runtime acceptance.
    private func nativeValue() throws -> AnyJSON {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "native-rich-read", withExtension: "json"))
        return try JSONDecoder().decode(AnyJSON.self, from: Data(contentsOf: url))
    }

    private func decode(_ value: AnyJSON) throws -> AnyStructuralRichReadObservation {
        // Bind every adversarial response to the ORIGINAL native fixture scope,
        // so a missing Window reaches the production decoder under assertion.
        let original = try nativeValue()
        let editor = try XCTUnwrap(original["Window"]?["Editor"])
        let workspace = try AnyTorahWorkspace(accountID: "rich-read-decoder-fixture-account",
            spaceID: editor.requireString("SpaceID"))
        return try .init(value, workspace: workspace, objectID: editor.requireString("ObjectID"))
    }

    private func replacing(_ value: AnyJSON, key: String, with replacement: AnyJSON?) throws -> AnyJSON {
        var fields = try XCTUnwrap(value.object)
        fields[key] = replacement
        return .object(fields)
    }

    func testActualNativeReadRetainsWholeWindowAndUnsupportedCanonicalRow() throws {
        let value = try nativeValue(), read = try decode(value)
        XCTAssertEqual(read.styles.count, 2)
        XCTAssertFalse(read.styles[0].supported)
        XCTAssertNil(read.styles[0].style)
        XCTAssertEqual(read.styles[0].original["Style"], .null)
        XCTAssertTrue(read.styles[1].supported)
        XCTAssertEqual(read.styles[1].style?["level"]?.integer, 3)
        XCTAssertEqual(read.styles[1].style?["pinkhaWritingDirection"]?.string, "rightToLeft")
        XCTAssertTrue(try AnyStructuralContract.same(read.original, value))
        XCTAssertTrue(try AnyStructuralContract.same(read.window.editor.original,
            XCTUnwrap(value["Window"]?["Editor"])))
        for (style, block) in zip(read.styles, read.window.editor.blocks) {
            XCTAssertEqual(style.blockID, block.id)
            XCTAssertEqual(style.type, block.type)
            XCTAssertEqual(style.contentSHA256, block.contentSHA256)
            XCTAssertFalse(block.canonicalContent.isEmpty)
            XCTAssertTrue(try AnyStructuralContract.same(
                XCTUnwrap(read.style(for: block.id)).original, style.original))
        }
        XCTAssertTrue(read.window.editor.blocks[1].rawText.utf8.elementsEqual("כותרת **raw** 🌱".utf8))
        XCTAssertTrue(read.window.editor.blocks[1].displayText.utf8.elementsEqual("כותרת raw 🌱".utf8))
        XCTAssertEqual(read.window.editor.blocks[1].original["Style"], .null,
            "The old complete paragraph-style observation remains unmodified.")
        XCTAssertNil(read.style(for: "foreign-native-block"))
        try read.requireSameWindow(read.window)
    }

    func testStyleRowsRequireExactCompleteBijectionAndClosedShape() throws {
        let value = try nativeValue(), styles = try XCTUnwrap(value["Styles"]?.array)
        for invalid in [AnyJSON.null, .array([]), .array([styles[0]]),
                        .array(styles + [styles[0]]), .array(Array(styles.reversed()))] {
            XCTAssertThrowsError(try decode(replacing(value, key: "Styles", with: invalid)))
        }
        for (key, replacement) in [
            ("BlockID", AnyJSON.string("foreign-block")), ("Type", .string("paragraph")),
            ("ContentSHA256", .string(String(repeating: "0", count: 64))),
            ("Supported", .integer(1)), ("Extra", .bool(true))
        ] {
            let row = try replacing(styles[1], key: key, with: replacement)
            XCTAssertThrowsError(try decode(replacing(value, key: "Styles", with: .array([styles[0], row]))))
        }
        for key in ["Contract", "StyleContract", "Window", "Styles"] {
            XCTAssertThrowsError(try decode(replacing(value, key: key, with: nil)))
        }
        XCTAssertThrowsError(try decode(replacing(value, key: "Extra", with: .bool(true))))
    }

    func testWholeStyleAbsenceUnsupportedAndTypedBoundaries() throws {
        let value = try nativeValue(), styles = try XCTUnwrap(value["Styles"]?.array)
        let empty = try replacing(styles[1], key: "Style", with: .object([:]))
        let emptyRead = try decode(replacing(value, key: "Styles", with: .array([styles[0], empty])))
        XCTAssertEqual(emptyRead.styles[1].style?.object?.count, 0)
        let supportedNull = try replacing(styles[1], key: "Style", with: .null)
        let unsupportedPartial = try replacing(styles[0], key: "Style", with: .object(["level": .integer(3)]))
        XCTAssertThrowsError(try decode(replacing(value, key: "Styles", with: .array([styles[0], supportedNull]))))
        XCTAssertThrowsError(try decode(replacing(value, key: "Styles", with: .array([unsupportedPartial, styles[1]]))))

        for type in AnyStructuralRichBlockType.allCases {
            try AnyStructuralRichBlockStyle.validateStyle([:], type: type)
            try AnyStructuralRichBlockStyle.validateStyle([
                "pinkhaWritingDirection": .string("natural"), "pinkhaTextAlignment": .string("right"),
                "pinkhaAlignmentWasExplicit": .bool(false)
            ], type: type)
        }
        try AnyStructuralRichBlockStyle.validateStyle(["level": .integer(6)], type: .heading)
        try AnyStructuralRichBlockStyle.validateStyle(["ordered": .bool(true), "number": .integer(2_147_483_647)], type: .listItem)
        try AnyStructuralRichBlockStyle.validateStyle(["checked": .bool(false)], type: .checkListItem)
        try AnyStructuralRichBlockStyle.validateStyle(["lang": .string(String(repeating: "א", count: 32))], type: .code)
        let fraction = try JSONDecoder().decode(AnyJSON.self, from: Data("1.5".utf8))
        let invalid: [(AnyStructuralRichBlockType, [String: AnyJSON])] = [
            (.paragraph, ["level": .integer(1)]), (.heading, ["level": .integer(0)]),
            (.heading, ["level": .integer(7)]), (.heading, ["level": fraction]),
            (.heading, ["level": .null]), (.heading, ["level": .bool(true)]),
            (.listItem, ["number": .integer(2_147_483_648)]), (.listItem, ["number": .integer(0)]),
            (.quote, ["ordered": .bool(true)]), (.checkListItem, ["checked": .integer(1)]),
            (.code, ["lang": .string(String(repeating: "א", count: 33))]),
            (.code, ["lang": .string("swift\u{0}")]), (.divider, ["future": .object([:])]),
            (.paragraph, ["pinkhaWritingDirection": .string("rtl")]),
            (.paragraph, ["pinkhaTextAlignment": .string("Right")]),
            (.paragraph, ["pinkhaAlignmentWasExplicit": .integer(0)])
        ]
        for (type, fields) in invalid {
            XCTAssertThrowsError(try AnyStructuralRichBlockStyle.validateStyle(fields, type: type))
        }
    }

    func testSameWindowComparesAllOriginalEditorFieldsAndOriginalDecoderStillVerifiesHash() throws {
        let value = try nativeValue(), read = try decode(value)
        let window = try XCTUnwrap(value["Window"]), editor = try XCTUnwrap(window["Editor"])
        // Keep epoch/projection/frontier unchanged: a counter/extra native field
        // difference must still prevent combining the independently read data.
        for (key, replacement) in [("LocalApplySeq", AnyJSON.integer(99)), ("futureMetadata", .string("new"))] {
            let changedEditor = try replacing(editor, key: key, with: replacement)
            let changedWindow = try replacing(window, key: "Editor", with: changedEditor)
            let changed = try decode(replacing(value, key: "Window", with: changedWindow))
            XCTAssertEqual(changed.window.editor.projectionSHA256, read.window.editor.projectionSHA256)
            XCTAssertThrowsError(try read.requireSameWindow(changed.window))
        }
        var blocks = try XCTUnwrap(editor["Blocks"]?.array)
        blocks[0] = try replacing(blocks[0], key: "CanonicalContent", with: .string(Data("changed".utf8).base64EncodedString()))
        let corrupt = try replacing(window, key: "Editor", with: replacing(editor, key: "Blocks", with: .array(blocks)))
        XCTAssertThrowsError(try decode(replacing(value, key: "Window", with: corrupt)))
        let wrongGrammar = try replacing(window, key: "Editor", with: replacing(editor, key: "Grammar", with: .string(AnyStructuralContract.grammar)))
        XCTAssertThrowsError(try decode(replacing(value, key: "Window", with: wrongGrammar)))
    }

    func testReadCapabilityRequiresOwnDeclarationsWithoutInferringWriteAuthority() throws {
        var fields: [String: AnyJSON] = [
            "contract": .string(AnyStructuralContract.transport), "serviceContract": .string(AnyStructuralContract.service),
            "torahQuoteContract": .string(AnyTorahQuoteContract.contract), "torahQuoteGrammar": .string(AnyTorahQuoteContract.contract),
            "torahQuoteServiceAvailable": .bool(true), "torahQuoteRuntimeQualified": .bool(false), "torahQuoteActivated": .bool(false),
            "completeRichReadContract": .string(AnyStructuralRichReadContract.contract),
            "completeRichStyleContract": .string(AnyStructuralRichReadContract.styleContract),
            "completeRichReadServiceAvailable": .bool(true)
        ]
        let capability = try AnyStructuralRichReadCapabilities(.object(fields))
        XCTAssertTrue(capability.serviceAvailable)
        try capability.requireService()
        XCTAssertNil(capability.original["completeRichActivated"])
        for key in ["completeRichReadContract", "completeRichStyleContract", "completeRichReadServiceAvailable"] {
            var missing = fields; missing.removeValue(forKey: key)
            XCTAssertThrowsError(try AnyStructuralRichReadCapabilities(.object(missing)))
        }
        fields["completeRichReadServiceAvailable"] = .bool(false)
        let unavailable = try AnyStructuralRichReadCapabilities(.object(fields))
        XCTAssertFalse(unavailable.serviceAvailable)
        XCTAssertThrowsError(try unavailable.requireService())
        fields["completeRichReadServiceAvailable"] = .bool(true)
        fields["torahQuoteServiceAvailable"] = .bool(false)
        XCTAssertThrowsError(try AnyStructuralRichReadCapabilities(.object(fields)).requireService())
    }

    func testTypedReadComparisonRejectsStyleOnlyDriftWithTheSameNativeWindow() throws {
        let value = try nativeValue(), initial = try decode(value)
        try initial.requireSameWindow(initial)
        let styles = try XCTUnwrap(value["Styles"]?.array)
        let style = try XCTUnwrap(styles[1]["Style"])
        let changedStyle = try replacing(style, key: "level", with: .integer(4))
        let changedRow = try replacing(styles[1], key: "Style", with: changedStyle)
        let changed = try decode(replacing(value, key: "Styles", with: .array([styles[0], changedRow])))
        // The original native-window comparison intentionally has no style input.
        // A typed-to-typed export comparison must also retain the exact styles.
        try initial.requireSameWindow(changed.window)
        XCTAssertThrowsError(try initial.requireSameWindow(changed)) {
            XCTAssertEqual($0 as? AnyStructuralEditorError, .staleInput)
        }
        XCTAssertTrue(try AnyStructuralContract.same(initial.window.editor.original, changed.window.editor.original))
        XCTAssertEqual(changed.styles[1].style?["level"], .integer(4))
    }
}
