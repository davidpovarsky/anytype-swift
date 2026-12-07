import Foundation
import PinkhaKit
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// Original App models, converter, traversal and captured-command value only.
/// These fixtures do not establish mounted owner/capture/save/Undo acceptance.
final class PinkhaNativeHeadingHierarchyTests: XCTestCase {
    private let generation = UUID(uuidString: "C584BCA4-9819-407C-B7BB-1AFDC89AD388")!

    @MainActor
    func testOriginalHeadingPairsKeepActualSubtreeAndUseOriginalPlacements() throws {
        let styles: [BlockText.Style] = [.header, .header2, .header3, .header4]
        for (selectedIndex, selected) in styles.enumerated() {
            for (targetIndex, target) in styles.enumerated() {
                let values = try project(fixture(selected: selected, parent: target, previous: target))
                XCTAssertEqual(values.map(\.operation), [.nestUnderPreviousHeading, .moveOutAfterParent])
                for value in values {
                    var request = try PinkhaHeadingHierarchyIntent.Request(expected: value.value)
                    let command = try request.consume(current: value.value)
                    XCTAssertEqual(value.value.headingLevel, selectedIndex + 1)
                    XCTAssertEqual(value.value.targetHeadingLevel, targetIndex + 1)
                    XCTAssertEqual(value.path.map(\.id), ["document", "parent", "heading"])
                    XCTAssertEqual(value.subtree.map(\.id), ["heading", "child", "grandchild"])
                    XCTAssertEqual(value.nestedBlockCount, 2)
                    XCTAssertFalse(value.subtree.contains { $0.id == "following-paragraph" })
                    guard case .text(let text) = value.subtree[0].content else {
                        return XCTFail("Original selected heading missing")
                    }
                    XCTAssertEqual(Array(text.text.utf8), Array("כותרת e\u{0301}".utf8))
                    guard case let .move(contextID, targetID, position) =
                        PinkhaNativeHeadingHierarchy.nativeCommand(command, contextID: "document") else {
                        return XCTFail("Expected original captured move")
                    }
                    XCTAssertEqual(contextID, "document")
                    XCTAssertEqual(targetID, value.target.id)
                    if value.operation == .nestUnderPreviousHeading {
                        guard case .inner = position else { return XCTFail("Expected original inner/lastChild") }
                    } else {
                        guard case .bottom = position else { return XCTFail("Expected original bottom/after") }
                    }
                }
            }
        }
    }

    @MainActor
    func testOriginalTargetStyleAndImmediateNativeSiblingDetermineAvailability() throws {
        XCTAssertEqual(try project(fixture(previous: .text)).map(\.operation), [.moveOutAfterParent])
        XCTAssertEqual(try project(fixture(parent: .text)).map(\.operation), [.nestUnderPreviousHeading])
        XCTAssertTrue(try project(fixture(parent: .text, previous: .text)).isEmpty)
        var first = fixture()
        let parentIndex = try XCTUnwrap(first.firstIndex { $0.id == "parent" })
        first[parentIndex] = block("parent", .text(.plain("Parent", contentType: .header3)),
            children: ["heading", "previous", "following-paragraph", "next-heading"])
        XCTAssertEqual(try project(first).map(\.operation), [.moveOutAfterParent])

        let rootLevel = [
            block("document", .text(.empty(contentType: .title)), children: ["previous", "heading", "following-paragraph"]),
            block("previous", .text(.plain("Previous", contentType: .header))),
            block("heading", .text(.plain("Selected", contentType: .header2))),
            block("following-paragraph", .text(.plain("Following", contentType: .text)))
        ]
        XCTAssertEqual(try project(rootLevel).map(\.operation), [.nestUnderPreviousHeading])
    }

    @MainActor
    func testOriginalMarksAndDescendantNativeValueChangesRetirePriorIntent() throws {
        var marked = BlockText.plain("מקור", contentType: .text)
        marked.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x01]))
        let originalBlocks = fixture(descendant: block("grandchild", .text(marked)))
        let original = try XCTUnwrap(project(originalBlocks).first)
        guard case .text(let retained) = original.subtree[2].content else {
            return XCTFail("Missing native descendant")
        }
        XCTAssertEqual(try retained.marks.serializedData(), Data([0xA0, 0x06, 0x01]))
        var changedMarks = marked
        changedMarks.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x02]))
        for text in [changedMarks, BlockText.plain("מקור אחר", contentType: .text)] {
            let current = try XCTUnwrap(project(fixture(descendant: block("grandchild", .text(text)))).first)
            XCTAssertFalse(original.matchesNative(current))
            var request = try PinkhaHeadingHierarchyIntent.Request(expected: original.value)
            XCTAssertThrowsError(try request.consume(current: current.value))
            XCTAssertEqual(request.phase, .retired)
        }
    }

    @MainActor
    func testOriginalTargetFieldsConfigurationAndGenerationRemainExact() throws {
        let nfc: Google_Protobuf_Value = .with { $0.stringValue = "é" }
        let number: Google_Protobuf_Value = .with { $0.numberValue = 7 }
        var first: [String: Google_Protobuf_Value] = [:]
        first["z"] = nfc; first["a"] = number
        var reversed: [String: Google_Protobuf_Value] = [:]
        reversed["a"] = number; reversed["z"] = nfc
        let original = try XCTUnwrap(project(fixture(previousFields: first, previousParent: "parent")).first)
        let equivalentOrder = try XCTUnwrap(project(fixture(previousFields: reversed, previousParent: "parent")).first)
        XCTAssertEqual(original.value, equivalentOrder.value)
        XCTAssertTrue(original.matchesNative(equivalentOrder))
        reversed["z"] = .with { $0.stringValue = "e\u{0301}" }
        let rawChange = try XCTUnwrap(project(fixture(previousFields: reversed, previousParent: "parent")).first)
        let configurationChange = try XCTUnwrap(project(fixture(previousFields: first, previousParent: nil)).first)
        XCTAssertEqual(original.value.target.nativeValue, configurationChange.value.target.nativeValue)
        let generationChange = try XCTUnwrap(project(fixture(previousFields: first, previousParent: "parent"),
            generation: UUID()).first)
        for current in [rawChange, configurationChange, generationChange] {
            XCTAssertNotEqual(current.value, original.value)
            var request = try PinkhaHeadingHierarchyIntent.Request(expected: original.value)
            XCTAssertThrowsError(try request.consume(current: current.value))
        }
    }

    @MainActor
    func testUnsupportedOriginalValuesRefuseAndToggleHeadingsAreNotRetargeted() throws {
        let unsupported: [BlockContent] = [.featuredRelations, .unsupported, .widget(.init()), .chat(.init()), .embed(.init())]
        for content in unsupported {
            XCTAssertThrowsError(try project(fixture(descendant: block("grandchild", content))))
            var values = fixture()
            let index = try XCTUnwrap(values.firstIndex { $0.id == "previous" })
            values[index] = block("previous", content, children: ["previous-child"])
            XCTAssertEqual(try project(values).map(\.operation), [.moveOutAfterParent])
        }
        for style in BlockText.Style.allCases where ![BlockText.Style.header, .header2, .header3, .header4].contains(style) {
            XCTAssertThrowsError(try project(fixture(selected: style)))
            XCTAssertEqual(try project(fixture(previous: style)).map(\.operation), [.moveOutAfterParent])
        }
    }

    @MainActor
    func testOriginalTraversalAndChangedNativeParentOrderRejectStaleReview() throws {
        let original = try XCTUnwrap(project(fixture()).first)
        var reordered = fixture()
        let parentIndex = try XCTUnwrap(reordered.firstIndex { $0.id == "parent" })
        reordered[parentIndex] = block("parent", .text(.plain("Parent", contentType: .header3)),
            children: ["previous", "following-paragraph", "heading", "next-heading"])
        let current = try project(reordered)
        XCTAssertEqual(current.map(\.operation), [.moveOutAfterParent])
        var request = try PinkhaHeadingHierarchyIntent.Request(expected: original.value)
        XCTAssertThrowsError(try request.consume(current: try XCTUnwrap(current.first).value))
        let aliases = [
            block("document", .text(.empty(contentType: .title)), children: ["é", "e\u{0301}"]),
            block("é", .text(.plain("A", contentType: .header))),
            block("e\u{0301}", .text(.plain("B", contentType: .header2)))
        ]
        XCTAssertThrowsError(try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in
            aliases.first { $0.id.utf8.elementsEqual(id.utf8) }
        }))
        var cyclic = fixture()
        let descendantIndex = try XCTUnwrap(cyclic.firstIndex { $0.id == "grandchild" })
        cyclic[descendantIndex] = block("grandchild", .text(.plain("Deep", contentType: .text)), children: ["heading"])
        XCTAssertThrowsError(try project(cyclic))
    }

    @MainActor
    private func project(_ blocks: [BlockInformation], generation: UUID? = nil) throws -> [PinkhaNativeHeadingHierarchy.Snapshot] {
        let traversal = try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in
            blocks.first { $0.id.utf8.elementsEqual(id.utf8) }
        })
        return try PinkhaNativeHeadingHierarchy.snapshots(spaceID: "space", objectID: "document",
            generation: generation ?? self.generation, blockID: "heading", traversal: traversal)
    }

    private func fixture(selected: BlockText.Style = .header2, parent: BlockText.Style = .header3,
                         previous: BlockText.Style = .header, descendant: BlockInformation? = nil,
                         previousFields: [String: Google_Protobuf_Value] = [:],
                         previousParent: String? = "parent") -> [BlockInformation] {
        [
            block("document", .text(.empty(contentType: .title)), children: ["parent", "outside-paragraph"]),
            block("parent", .text(.plain("Parent", contentType: parent)),
                children: ["previous", "heading", "following-paragraph", "next-heading"]),
            block("previous", .text(.plain("Previous", contentType: previous)), children: ["previous-child"],
                parentID: previousParent, fields: previousFields),
            block("previous-child", .text(.plain("Existing child", contentType: .text))),
            block("heading", .text(.plain("כותרת e\u{0301}", contentType: selected)), children: ["child"]),
            block("child", .text(.plain("Nested", contentType: .text)), children: ["grandchild"]),
            descendant ?? block("grandchild", .text(.plain("Deep", contentType: .text))),
            block("following-paragraph", .text(.plain("Following", contentType: .text))),
            block("next-heading", .text(.plain("Next", contentType: .header2))),
            block("outside-paragraph", .text(.plain("Outside", contentType: .text)))
        ]
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [], parentID: String? = nil,
                       fields: [String: Google_Protobuf_Value] = [:]) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(parentId: parentID, backgroundColor: nil), fields: fields)
    }
}
