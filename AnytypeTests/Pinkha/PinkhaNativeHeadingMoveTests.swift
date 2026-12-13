import Foundation
import PinkhaKit
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// Genuine original App model/converter/traversal source fixtures. These do not
/// establish mounted Context, captured dispatch, native save, device or Undo.
final class PinkhaNativeHeadingMoveTests: XCTestCase {
    private let generation = UUID(uuidString: "13EA9B20-78C7-4E1A-9306-3F6F27716CB2")!

    @MainActor
    func testOriginalHeadingStylesMoveAgainstNativeParagraphSiblingsAndKeepSubtree() throws {
        for (index, style) in [BlockText.Style.header, .header2, .header3, .header4].enumerated() {
            let blocks = fixture(style: style)
            let values = try project(blocks)
            XCTAssertEqual(values.map(\.direction), [.up, .down])
            for value in values {
                let command = try PinkhaHeadingMoveIntent(expected: value.value).command(current: value.value)
                XCTAssertEqual(value.value.headingLevel, index + 1)
                XCTAssertEqual(value.path.map(\.id), ["document", "parent", "heading"])
                XCTAssertEqual(value.subtree.map(\.id), ["heading", "child", "grandchild"])
                XCTAssertEqual(value.nestedBlockCount, 2)
                XCTAssertEqual(command.blockID, "heading")
                XCTAssertEqual(command.targetID, value.direction == .up ? "previous" : "following-paragraph")
                XCTAssertEqual(command.placement, value.direction == .up ? .before : .after)
                XCTAssertFalse(value.subtree.contains { $0.id == "next-heading" })
                guard case .text(let text) = value.subtree[0].content else { return XCTFail("Original heading missing") }
                XCTAssertEqual(Array(text.text.utf8), Array("כותרת e\u{0301}".utf8))
            }
        }
    }

    @MainActor
    func testOriginalUnknownProtobufMarksAndLateDescendantTextChangesRejectPriorAction() throws {
        var text = BlockText.plain("מקור", contentType: .text)
        text.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x01]))
        let originalBlocks = fixture(descendant: block("grandchild", .text(text)))
        let original = try XCTUnwrap(project(originalBlocks).first)
        guard case .text(let kept) = original.subtree[2].content else { return XCTFail("Original native value missing") }
        XCTAssertEqual(try kept.marks.serializedData(), Data([0xA0, 0x06, 0x01]))
        for next in [BlockText.plain("מקור חדש", contentType: .text), try changedMarks(text)] {
            let current = try XCTUnwrap(project(fixture(descendant: block("grandchild", .text(next)))).first)
            XCTAssertFalse(original.matchesNative(current))
            XCTAssertThrowsError(try PinkhaHeadingMoveIntent(expected: original.value).command(current: current.value))
        }
    }

    @MainActor
    func testOriginalFieldMapOrderIsStableButRawStringAndUnknownValuesAreNotLost() throws {
        let a: Google_Protobuf_Value = .with { $0.stringValue = "é" }
        let b: Google_Protobuf_Value = .with { $0.numberValue = 7 }
        var first: [String: Google_Protobuf_Value] = [:]
        first["z"] = a; first["a"] = b
        var reversed: [String: Google_Protobuf_Value] = [:]
        reversed["a"] = b; reversed["z"] = a
        let left = try XCTUnwrap(project(fixture(descendant:
            block("grandchild", .text(.plain("Keep", contentType: .text)), fields: first))).first)
        let right = try XCTUnwrap(project(fixture(descendant:
            block("grandchild", .text(.plain("Keep", contentType: .text)), fields: reversed))).first)
        XCTAssertEqual(left.value, right.value)
        XCTAssertTrue(left.matchesNative(right))
        reversed["z"] = .with { $0.stringValue = "e\u{0301}" }
        let changed = try XCTUnwrap(project(fixture(descendant:
            block("grandchild", .text(.plain("Keep", contentType: .text)), fields: reversed))).first)
        XCTAssertNotEqual(left.value, changed.value)
        XCTAssertThrowsError(try PinkhaHeadingMoveIntent(expected: left.value).command(current: changed.value))
    }

    @MainActor
    func testOriginalConfigurationParentAndGenerationAreIndependentWitnesses() throws {
        let text = BlockText.plain("Native", contentType: .text)
        let original = try XCTUnwrap(project(fixture(descendant:
            block("grandchild", .text(text), parentID: "é"))).first)
        let changed = try XCTUnwrap(project(fixture(descendant:
            block("grandchild", .text(text), parentID: "e\u{0301}"))).first)
        // The original converter omits configurationData. The separate exact
        // witness must reject even though its wire conversion is unchanged.
        XCTAssertEqual(original.value.subtree[2].nativeValue, changed.value.subtree[2].nativeValue)
        XCTAssertNotEqual(original.value, changed.value)
        XCTAssertThrowsError(try PinkhaHeadingMoveIntent(expected: original.value).command(current: changed.value))
        let freshGeneration = try XCTUnwrap(project(fixture(descendant:
            block("grandchild", .text(text), parentID: "é")), generation: UUID()).first)
        XCTAssertThrowsError(try PinkhaHeadingMoveIntent(expected: original.value).command(current: freshGeneration.value))
    }

    @MainActor
    func testUnsupportedOriginalConverterCasesRefuseBeforeAssertionAndToggleHeadingsStayOriginal() throws {
        let unsupported: [BlockContent] = [.featuredRelations, .unsupported, .widget(.init()), .chat(.init()), .embed(.init())]
        for content in unsupported {
            XCTAssertThrowsError(try project(fixture(descendant: block("grandchild", content))))
        }
        for style in BlockText.Style.allCases where ![BlockText.Style.header, .header2, .header3, .header4].contains(style) {
            XCTAssertThrowsError(try project(fixture(style: style)))
        }
        var onlyNextAvailable = fixture()
        let old = try XCTUnwrap(onlyNextAvailable.firstIndex { $0.id == "previous" })
        onlyNextAvailable[old] = block("previous", .featuredRelations)
        let values = try project(onlyNextAvailable)
        XCTAssertEqual(values.map(\.direction), [.down])
        XCTAssertEqual(values.first?.value.neighbor.id, "following-paragraph")
    }

    @MainActor
    func testOriginalTraversalRejectsAliasHierarchyAndFreshSiblingReorderRetiresMenu() throws {
        let original = try XCTUnwrap(project(fixture()).first)
        var moved = fixture()
        let parent = try XCTUnwrap(moved.firstIndex { $0.id == "parent" })
        moved[parent] = block("parent", .text(.plain("Parent", contentType: .text)),
            children: ["heading", "previous", "following-paragraph", "next-heading"])
        let current = try project(moved)
        XCTAssertEqual(current.map(\.direction), [.down])
        XCTAssertFalse(current.contains { $0.direction == original.direction })
        let down = try XCTUnwrap(current.first)
        XCTAssertThrowsError(try PinkhaHeadingMoveIntent(expected: original.value).command(current: down.value))

        let aliases = [
            block("document", .text(.empty(contentType: .title)), children: ["é", "e\u{0301}"]),
            block("é", .text(.plain("A", contentType: .header))),
            block("e\u{0301}", .text(.plain("B", contentType: .header)))
        ]
        XCTAssertThrowsError(try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in
            aliases.first { $0.id.utf8.elementsEqual(id.utf8) }
        }))
    }

    @MainActor
    private func project(_ blocks: [BlockInformation], generation: UUID? = nil) throws -> [PinkhaNativeHeadingMove.Snapshot] {
        let traversal = try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in
            blocks.first { $0.id.utf8.elementsEqual(id.utf8) }
        })
        return try PinkhaNativeHeadingMove.snapshots(spaceID: "space", objectID: "document",
            generation: generation ?? self.generation, blockID: "heading", traversal: traversal)
    }

    private func changedMarks(_ source: BlockText) throws -> BlockText {
        var result = source
        result.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x02]))
        return result
    }

    private func fixture(style: BlockText.Style = .header2, descendant: BlockInformation? = nil) -> [BlockInformation] {
        [
            block("document", .text(.empty(contentType: .title)), children: ["parent"]),
            block("parent", .text(.plain("Parent", contentType: .text)),
                children: ["previous", "heading", "following-paragraph", "next-heading"]),
            block("previous", .text(.plain("Previous paragraph", contentType: .text))),
            block("heading", .text(.plain("כותרת e\u{0301}", contentType: style)), children: ["child"]),
            block("child", .text(.plain("Nested", contentType: .text)), children: ["grandchild"]),
            descendant ?? block("grandchild", .text(.plain("Deep", contentType: .text))),
            block("following-paragraph", .text(.plain("Following paragraph", contentType: .text))),
            block("next-heading", .text(.plain("Next heading", contentType: .header2)))
        ]
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [],
                       parentID: String? = nil, fields: [String: Google_Protobuf_Value] = [:]) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: children, configurationData: .init(parentId: parentID, backgroundColor: nil), fields: fields)
    }
}
