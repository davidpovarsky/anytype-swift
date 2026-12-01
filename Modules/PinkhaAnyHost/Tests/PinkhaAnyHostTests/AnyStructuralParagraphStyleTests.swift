import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost

/// DATA decoder tests only. Native current-row/authentication evidence belongs
/// to the separate original Go read-publication and owned wire-copy methods.
final class AnyStructuralParagraphStyleTests: XCTestCase {
    private func block(style: AnyJSON? = nil,
                       contract: AnyJSON? = .string(AnyStructuralParagraphStyle.contract),
                       type: String = "paragraph", editable: Bool = true) throws -> AnyStructuralBlock {
        let content = Data("opaque native bytes retained by this DATA fixture".utf8)
        var fields: [String: AnyJSON] = [
            "ID": .string("original-row"), "OriginID": .string("original-row"),
            "BirthCID": .string("original-birth"), "StateWriter": .string("original-writer"),
            "Type": .string(type), "ParentID": .string(""), "Position": .string("m"),
            "RawText": .string("שָׁלוֹם 🌱"), "DisplayText": .string("שָׁלוֹם 🌱"),
            "Editable": .bool(editable), "Literal": .bool(false), "Marks": .null,
            "CanonicalContent": .string(content.base64EncodedString()),
            "ContentSHA256": .string(AnyContentDigest.sha256(content)),
            "UnrelatedFutureObservation": .object(["retain": .bool(true)])
        ]
        if let style { fields["Style"] = style }
        if let contract { fields["StyleProjectionContract"] = contract }
        return try .init(.object(fields))
    }

    func testCompleteNativeParagraphStylesUseOriginalEnumsAndRetainInput() throws {
        let native: AnyJSON = .object([
            "pinkhaWritingDirection": .string("rightToLeft"),
            "pinkhaTextAlignment": .string("right"),
            "pinkhaAlignmentWasExplicit": .bool(true)
        ])
        let source = try block(style: native)
        let original = source.original
        let canonical = source.canonicalContent
        let digest = source.contentSHA256
        let style = try XCTUnwrap(source.paragraphStyle)
        XCTAssertEqual(style.direction, .rightToLeft)
        XCTAssertEqual(style.alignment, .right)
        XCTAssertEqual(style.alignmentWasExplicit, true)
        XCTAssertEqual(style.original, native)
        XCTAssertEqual(source.original, original)
        XCTAssertEqual(source.canonicalContent, canonical)
        XCTAssertEqual(source.contentSHA256, digest)

        for value in ["natural", "leftToRight", "rightToLeft"] {
            let data = try block(style: .object(["pinkhaWritingDirection": .string(value)]))
            XCTAssertEqual(data.paragraphStyle?.direction?.rawValue, value)
        }
        for value in ["natural", "left", "center", "right", "justified"] {
            let data = try block(style: .object(["pinkhaTextAlignment": .string(value)]))
            XCTAssertEqual(data.paragraphStyle?.alignment?.rawValue, value)
        }
        let empty = try XCTUnwrap(block(style: .object([:])).paragraphStyle)
        XCTAssertNil(empty.direction)
        XCTAssertNil(empty.alignment)
        XCTAssertNil(empty.alignmentWasExplicit)
        XCTAssertEqual(empty.original, .object([:]))
        XCTAssertEqual(try block(style: .object(["pinkhaAlignmentWasExplicit": .bool(false)]))
            .paragraphStyle?.alignmentWasExplicit, false)

        let readonly = try block(style: native, editable: false)
        XCTAssertNotNil(readonly.paragraphStyle, "style is DATA, not native editability")
        XCTAssertFalse(readonly.supportsPlainKeyboard)
    }

    func testMissingUnsupportedAndInvalidStyleProjectionNeverDefaultsToEmpty() throws {
        let unsupported: [(String, AnyJSON?)] = [
            ("missing", nil), ("explicit unavailable", .null),
            ("array", .array([])), ("string", .string("{}")),
            ("unknown key", .object(["future": .bool(true)])),
            ("mixed unknown key", .object(["pinkhaTextAlignment": .string("right"), "future": .bool(true)])),
            ("native extended value", .object(["future": .object(["$binary": .string("AP8H")])])),
            ("unknown direction", .object(["pinkhaWritingDirection": .string("rtl")])),
            ("unknown alignment", .object(["pinkhaTextAlignment": .string("justify")])),
            ("direction type", .object(["pinkhaWritingDirection": .bool(true)])),
            ("alignment type", .object(["pinkhaTextAlignment": .integer(1)])),
            ("explicit type", .object(["pinkhaAlignmentWasExplicit": .integer(1)])),
            ("explicit null", .object(["pinkhaAlignmentWasExplicit": .null])),
            ("oversize", .object(["pinkhaWritingDirection": .string(String(repeating: "א", count: 33))]))
        ]
        for (name, style) in unsupported {
            let source = try block(style: style)
            XCTAssertNil(source.paragraphStyle, name)
            XCTAssertEqual(source.original["Style"], style, name)
            XCTAssertTrue(source.supportsPlainKeyboard, "the existing keyboard predicate is unchanged")
            XCTAssertEqual(source.original["UnrelatedFutureObservation"], .object(["retain": .bool(true)]))
            XCTAssertEqual(AnyContentDigest.sha256(source.canonicalContent), source.contentSHA256)
        }
        let contracts: [AnyJSON?] = [nil, .null, .bool(true), .string("pinkha-structural-paragraph-style-v2")]
        for contract in contracts {
            let source = try block(style: .object([:]), contract: contract)
            XCTAssertNil(source.paragraphStyle)
            XCTAssertEqual(source.original["Style"], .object([:]))
        }
        XCTAssertNil(try block(style: .object([:]), type: "heading").paragraphStyle)
    }
}
