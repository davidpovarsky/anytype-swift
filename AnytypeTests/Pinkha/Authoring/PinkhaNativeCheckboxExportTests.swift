import Foundation
import XCTest
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
@testable import Anytype

/// Exercises the original native converter and export style projection.
/// These fixtures do not claim a mounted document capture or native write.
@MainActor
final class PinkhaNativeCheckboxExportTests: XCTestCase {
    func testOriginalCheckboxFlagIsIndependentOfTextAndPreservesMarks() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        for checked in [false, true, false] {
            let info = try fixture(checked: checked, anchor: anchor)
            let raw = try XCTUnwrap(BlockInformationConverter.convert(information: info))
            guard case .some(.text(let text)) = raw.content else {
                return XCTFail("The original converter must retain native text content.")
            }
            let original = try raw.serializedData()
            var restrictions: [String] = []
            let style = try PinkhaNativeExportSnapshot.style(text, info: info) { restrictions.append($0) }
            XCTAssertEqual(style, .checkbox(checked))
            XCTAssertTrue(restrictions.isEmpty)
            XCTAssertEqual(try raw.serializedData(), original)
            XCTAssertEqual(Data(raw.id.utf8), Data("task-e\u{0301}".utf8))
            XCTAssertEqual(raw.childrenIds, ["child"])
            XCTAssertEqual(Data(text.text.utf8), Data("[x] עִיּוּן English 😀".utf8))
            XCTAssertEqual(text.marks.marks.count, 2)
            let semantic = try XCTUnwrap(PinkhaNativeExportSnapshot.semanticText(
                in: info, spaceID: "space", objectID: "document"))
            XCTAssertEqual(Data(semantic.text.utf8), Data(text.text.utf8))
            XCTAssertEqual(semantic.marks.map(\.anchor), [anchor])
            XCTAssertEqual(semantic.marks.map(\.range), [NSRange(location: 0, length: 3)])
        }
    }

    func testOriginalRevisionFenceChangesWhenOnlyCheckboxChanges() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        let states = try [false, true, false].map { checked in
            let info = try fixture(checked: checked, anchor: anchor)
            let raw = try XCTUnwrap(BlockInformationConverter.convert(information: info))
            return try raw.serializedData(options: options)
        }
        XCTAssertNotEqual(states[0], states[1], "The existing native export revision fence must observe a checkbox-only edit.")
        XCTAssertEqual(states[0], states[2], "Unchecking must restore the same original protobuf content.")
    }

    func testUnsupportedNativeStylesStillRejectExportAndRestrictNavigation() throws {
        let info = try fixture(checked: false,
            anchor: .init(spaceID: "space", objectID: "document"))
        let raw = try XCTUnwrap(BlockInformationConverter.convert(information: info))
        guard case .some(.text(var text)) = raw.content else { return XCTFail("Missing native text") }
        let unsupportedStyles: [Anytype_Model_Block.Content.Text.Style] = [.callout, .UNRECOGNIZED(999)]
        for unsupported in unsupportedStyles {
            text.style = unsupported
            XCTAssertThrowsError(try PinkhaNativeExportSnapshot.style(text, info: info) { _ in
                throw Rejected.unsupported
            }) {
                XCTAssertEqual($0 as? Rejected, .unsupported)
            }
            var restrictions: [String] = []
            XCTAssertEqual(try PinkhaNativeExportSnapshot.style(text, info: info) { restrictions.append($0) }, .paragraph)
            XCTAssertEqual(restrictions.count, 1)
        }
    }

    private enum Rejected: Error, Equatable { case unsupported }

    private func fixture(checked: Bool, anchor: PinkhaSemanticTextAnchor) throws -> BlockInformation {
        let marks = Anytype_Model_Block.Content.Text.Marks.with {
            $0.marks = [
                .with { $0.type = .bold; $0.range.from = 0; $0.range.to = 3 },
                .with { $0.type = .link; $0.param = anchor.markerString; $0.range.from = 0; $0.range.to = 3 }
            ]
        }
        let text = BlockText(text: "[x] עִיּוּן English 😀", marks: marks, color: nil,
                             contentType: .checkbox, checked: checked, iconEmoji: "", iconImage: "")
        return BlockInformation(id: "task-e\u{0301}", content: .text(text), backgroundColor: nil,
            horizontalAlignment: .left, childrenIds: ["child"], configurationData: .init(backgroundColor: nil), fields: [:])
    }
}
