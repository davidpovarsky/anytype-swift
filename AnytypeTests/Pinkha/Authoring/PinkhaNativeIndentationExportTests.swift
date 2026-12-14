import Foundation
import XCTest
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
@testable import Anytype

/// The real converter, numbering and layout projection are used. These tests
/// remain separate from mounted-document capture and original App acceptance.
@MainActor
final class PinkhaNativeIndentationExportTests: XCTestCase {
    func testOriginalNestedNumberingAndNativePaddingAreReadOnly() throws {
        let container = InfoContainer()
        let blocks = [
            meta("root", children: ["outer-first", "outer-next", "quote", "layout"]),
            text("outer-first", style: .numbered, children: ["inner-first"]),
            text("inner-first", style: .numbered, children: ["inner-deep"]),
            text("inner-deep", style: .numbered),
            text("outer-next", style: .numbered),
            text("quote", style: .quote, children: ["quote-child"]),
            text("quote-child", style: .text),
            meta("layout", children: ["meta-child"]),
            text("meta-child", style: .text)
        ]
        for block in blocks { container.add(block) }
        _ = IndentationBuilder.build(container: container, id: "root")
        let infos = try blocks.map { try XCTUnwrap(container.get(id: $0.id)) }
        var options = BinaryEncodingOptions()
        options.useDeterministicOrdering = true
        let before = try infos.map {
            try XCTUnwrap(BlockInformationConverter.convert(information: $0)).serializedData(options: options)
        }
        let values = PinkhaNativeExportSnapshot.exportIndentations(in: infos)
        XCTAssertNil(values["root"])
        XCTAssertNil(values["layout"])
        XCTAssertEqual(values["outer-first"]?.level, 0)
        XCTAssertEqual(values["outer-first"]?.points, 0)
        XCTAssertEqual(values["inner-first"]?.level, 1)
        XCTAssertEqual(values["inner-first"]?.points, 20)
        XCTAssertEqual(values["inner-deep"]?.level, 2)
        XCTAssertEqual(values["inner-deep"]?.points, 40)
        XCTAssertEqual(values["outer-next"]?.level, 0)
        XCTAssertEqual(values["quote-child"]?.level, 1)
        XCTAssertEqual(values["quote-child"]?.points, 48)
        XCTAssertEqual(values["meta-child"]?.level, 0)
        XCTAssertEqual(values["meta-child"]?.points, 0, "The original layout stops at an absent meta parent.")
        for (id, expected) in [("outer-first", 1), ("inner-first", 1), ("inner-deep", 1), ("outer-next", 2)] {
            let info = try XCTUnwrap(container.get(id: id))
            guard case .text(let value) = info.content else { return XCTFail("Missing original numbered text") }
            XCTAssertEqual(value.number, expected)
        }
        let after = try infos.map {
            try XCTUnwrap(BlockInformationConverter.convert(information: $0)).serializedData(options: options)
        }
        XCTAssertEqual(after, before)
    }

    func testWholeDocumentProjectionKeepsClosedToggleDescendants() throws {
        let container = InfoContainer()
        let toggleID = "export-indent-toggle-" + UUID().uuidString
        let blocks = [
            meta("root", children: [toggleID]),
            text(toggleID, style: .toggle, children: ["hidden-child"]),
            text("hidden-child", style: .checkbox)
        ]
        for block in blocks { container.add(block) }
        _ = IndentationBuilder.build(container: container, id: "root")
        let toggle = try XCTUnwrap(container.get(id: toggleID))
        XCTAssertFalse(toggle.isToggled)
        let root = try XCTUnwrap(container.get(id: "root"))
        XCTAssertFalse(root.flatChildrenTree(container: container).contains { $0.id == "hidden-child" },
                       "The native visible tree intentionally omits collapsed content.")
        let infos = try blocks.map { try XCTUnwrap(container.get(id: $0.id)) }
        let values = PinkhaNativeExportSnapshot.exportIndentations(in: infos)
        XCTAssertEqual(values["hidden-child"]?.level, 1)
        XCTAssertEqual(values["hidden-child"]?.points, 20,
                       "A whole-document export retains the authorized content behind a closed toggle.")
        XCTAssertFalse(toggle.isToggled, "The read-only projection never changes the original toggle state.")
    }

    private func text(_ id: String, style: BlockText.Style, children: [String] = []) -> BlockInformation {
        let text = BlockText(text: "מקור " + id, marks: .init(), color: nil,
                             contentType: style, checked: false, iconEmoji: "", iconImage: "")
        return BlockInformation(id: id, content: .text(text), backgroundColor: nil,
            horizontalAlignment: .left, childrenIds: children, configurationData: .init(backgroundColor: nil), fields: [:])
    }

    private func meta(_ id: String, children: [String]) -> BlockInformation {
        BlockInformation(id: id, content: .layout(.init(style: .div)), backgroundColor: nil,
            horizontalAlignment: .left, childrenIds: children, configurationData: .init(backgroundColor: nil), fields: [:])
    }
}
