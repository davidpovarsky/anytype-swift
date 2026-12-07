import Foundation
import PinkhaKit
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// Original App blocks, traversal, converter and captured command values.
/// Mounted owner, permission, capture, save/ACK, Undo and device behavior remain
/// separate gates; these fixtures do not substitute a fake editor or writer.
final class PinkhaNativeHeadingDestinationTests: XCTestCase {
    private let generation = UUID(uuidString: "C7116A79-337E-489F-B434-871198975F15")!

    @MainActor
    func testOriginalHeadingPairsUseThreeCrossBranchPlacementsAndOnlyNativeDescendants() throws {
        let styles: [BlockText.Style] = [.header, .header2, .header3, .header4]
        for (selectedIndex, selected) in styles.enumerated() {
            for (targetIndex, target) in styles.enumerated() {
                let catalog = try project(fixture(selected: selected, targetStyle: target))
                XCTAssertEqual(catalog.nestedBlockCount, 2)
                let values = try catalog.snapshots(targetID: "target")
                XCTAssertEqual(values.map(\.placement), [.before, .after, .lastChild])
                for value in values {
                    XCTAssertEqual(value.value.headingLevel, selectedIndex + 1)
                    XCTAssertEqual(value.value.targetHeadingLevel, targetIndex + 1)
                    XCTAssertEqual(value.path.map(\.id), ["document", "source-parent", "heading"])
                    XCTAssertEqual(value.targetPath.map(\.id), ["document", "target-parent", "target"])
                    XCTAssertEqual(value.subtree.map(\.id), ["heading", "child", "deep"])
                    XCTAssertFalse(value.subtree.contains { $0.id == "following-paragraph" })
                    guard case .text(let text) = value.subtree[0].content else {
                        return XCTFail("Missing original selected heading")
                    }
                    XCTAssertEqual(Array(text.text.utf8), Array("כותרת e\u{0301}".utf8))
                    var request = try PinkhaHeadingDestinationIntent.Request(expected: value.value)
                    let command = try request.consume(current: value.value)
                    guard case let .move(contextID, targetID, position) =
                        PinkhaNativeHeadingDestination.nativeCommand(command, contextID: "document") else {
                        return XCTFail("Expected original captured move")
                    }
                    XCTAssertEqual(contextID, "document")
                    XCTAssertEqual(targetID, "target")
                    XCTAssertEqual(command.blockID, "heading")
                    switch value.placement {
                    case .before:
                        guard case .top = position else { return XCTFail("Expected original before/top") }
                    case .after:
                        guard case .bottom = position else { return XCTFail("Expected original after/bottom") }
                    case .lastChild:
                        guard case .inner = position else { return XCTFail("Expected original lastChild/inner") }
                    }
                    XCTAssertThrowsError(try request.consume(current: value.value))
                }
            }
        }
    }

    @MainActor
    func testCatalogRetainsOnlyReachableEligibleHeadingsInOriginalNativeOrder() throws {
        var blocks = fixture(descendant: block("deep", .text(.plain("Nested heading", contentType: .header))))
        blocks.append(block("unreferenced", .text(.plain("Not a document child", contentType: .header))))
        let catalog = try project(blocks)
        XCTAssertEqual(catalog.choices.map(\.id),
            ["source-parent", "previous-heading", "next-heading", "target-parent", "target", "last-heading"])
        for id in ["document", "heading", "child", "deep", "following-paragraph", "unreferenced"] {
            XCTAssertFalse(catalog.choices.contains { $0.id == id })
            XCTAssertThrowsError(try catalog.snapshots(targetID: id))
        }
        for style in BlockText.Style.allCases where ![BlockText.Style.header, .header2, .header3, .header4].contains(style) {
            let current = try project(fixture(targetStyle: style))
            XCTAssertFalse(current.choices.contains { $0.id == "target" })
            XCTAssertThrowsError(try current.snapshots(targetID: "target"))
            XCTAssertThrowsError(try project(fixture(selected: style)))
        }
    }

    @MainActor
    func testAncestorAndSiblingTargetsUseActualParentsAndRefuseSatisfiedPlacements() throws {
        let original = try project(fixture())
        let ancestor = try original.snapshots(targetID: "source-parent")
        XCTAssertEqual(ancestor.map(\.placement), [.before, .after, .lastChild])
        XCTAssertEqual(ancestor.first?.targetPath.map(\.id), ["document", "source-parent"])
        XCTAssertEqual(try original.snapshots(targetID: "previous-heading").map(\.placement), [.before, .lastChild])

        var adjacent = fixture()
        let sourceIndex = try XCTUnwrap(adjacent.firstIndex { $0.id == "source-parent" })
        adjacent[sourceIndex] = block("source-parent", .text(.plain("Source parent", contentType: .header3)),
            children: ["previous-heading", "heading", "next-heading", "following-paragraph"])
        XCTAssertEqual(try project(adjacent).snapshots(targetID: "next-heading").map(\.placement), [.after, .lastChild])

        adjacent[sourceIndex] = block("source-parent", .text(.plain("Source parent", contentType: .header3)),
            children: ["previous-heading", "following-paragraph", "next-heading", "heading"])
        XCTAssertEqual(try project(adjacent).snapshots(targetID: "source-parent").map(\.placement), [.before, .after])
        XCTAssertEqual(try project(adjacent).snapshots(targetID: "target").map(\.placement), [.before, .after, .lastChild])
    }

    @MainActor
    func testOriginalMarksFieldsConfigurationAndGenerationAreNotReducedToDisplayText() throws {
        var marked = BlockText.plain("מקור", contentType: .text)
        marked.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x01]))
        let label: Google_Protobuf_Value = .with { $0.stringValue = "é" }
        let count: Google_Protobuf_Value = .with { $0.numberValue = 7 }
        var fields: [String: Google_Protobuf_Value] = [:]
        fields["z"] = label; fields["a"] = count
        var reversed: [String: Google_Protobuf_Value] = [:]
        reversed["a"] = count; reversed["z"] = label
        let original = try snapshot(fixture(descendant: block("deep", .text(marked)),
            targetFields: fields, targetParent: "target-parent"))
        let same = try snapshot(fixture(descendant: block("deep", .text(marked)),
            targetFields: reversed, targetParent: "target-parent"))
        XCTAssertEqual(original.value, same.value)
        XCTAssertTrue(original.matchesNative(same))
        guard case .text(let retained) = original.subtree[2].content else {
            return XCTFail("Missing original descendant marks")
        }
        XCTAssertEqual(try retained.marks.serializedData(), Data([0xA0, 0x06, 0x01]))

        var changedMarks = marked
        changedMarks.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x02]))
        reversed["z"] = .with { $0.stringValue = "e\u{0301}" }
        let rawFields = try snapshot(fixture(descendant: block("deep", .text(marked)),
            targetFields: reversed, targetParent: "target-parent"))
        let configuration = try snapshot(fixture(descendant: block("deep", .text(marked)),
            targetFields: fields, targetParent: nil))
        XCTAssertEqual(original.value.targetPath.last?.nativeValue, configuration.value.targetPath.last?.nativeValue)
        let changedGeneration = try snapshot(fixture(descendant: block("deep", .text(marked)),
            targetFields: fields, targetParent: "target-parent"), generation: UUID())
        let changedNative = try snapshot(fixture(descendant: block("deep", .text(changedMarks)),
            targetFields: fields, targetParent: "target-parent"))
        for current in [rawFields, configuration, changedGeneration, changedNative] {
            XCTAssertNotEqual(original.value, current.value)
            var request = try PinkhaHeadingDestinationIntent.Request(expected: original.value)
            XCTAssertThrowsError(try request.consume(current: current.value))
            XCTAssertEqual(request.phase, .retired)
            XCTAssertThrowsError(try request.consume(current: original.value))
        }
    }

    @MainActor
    func testSameIDNativeSourceTargetAndParentOrderChangesRejectRetainedSelection() throws {
        let original = try snapshot(fixture())
        var changedInputs: [[BlockInformation]] = []
        var changed = fixture()
        let sourceIndex = try XCTUnwrap(changed.firstIndex { $0.id == "source-parent" })
        changed[sourceIndex] = block("source-parent", .text(.plain("Source parent", contentType: .header3)),
            children: ["previous-heading", "following-paragraph", "heading", "next-heading"])
        changedInputs.append(changed)
        changed = fixture()
        let targetParentIndex = try XCTUnwrap(changed.firstIndex { $0.id == "target-parent" })
        changed[targetParentIndex] = block("target-parent", .text(.plain("Target parent", contentType: .header3)),
            children: ["target-after", "target", "target-before"])
        changedInputs.append(changed)
        changed = fixture()
        let targetIndex = try XCTUnwrap(changed.firstIndex { $0.id == "target" })
        changed[targetIndex] = block("target", .text(.plain("Target", contentType: .header)),
            children: ["target-child-2", "target-child-1"], parentID: "target-parent")
        changedInputs.append(changed)
        changed = fixture()
        let headingIndex = try XCTUnwrap(changed.firstIndex { $0.id == "heading" })
        changed[headingIndex] = block("heading", .text(.plain("Same ID, new native value", contentType: .header2)),
            children: ["child"])
        changedInputs.append(changed)
        changed = fixture()
        changed[targetIndex] = block("target", .text(.plain("Same target ID, new text", contentType: .header)),
            children: ["target-child-1", "target-child-2"], parentID: "target-parent")
        changedInputs.append(changed)

        for blocks in changedInputs {
            let current = try snapshot(blocks)
            XCTAssertEqual(original.blockID, current.blockID)
            XCTAssertEqual(original.targetID, current.targetID)
            XCTAssertFalse(original.matchesNative(current))
            var request = try PinkhaHeadingDestinationIntent.Request(expected: original.value)
            XCTAssertThrowsError(try request.consume(current: current.value))
            XCTAssertEqual(request.phase, .retired)
        }
    }

    @MainActor
    func testOriginalTraversalAndUnsupportedNativeValuesCannotCreateAUsableRequest() throws {
        let unsupported: [BlockContent] = [.featuredRelations, .unsupported, .widget(.init()), .chat(.init()), .embed(.init())]
        for content in unsupported {
            XCTAssertThrowsError(try project(fixture(descendant: block("deep", content))))
            var targetPath = fixture()
            let index = try XCTUnwrap(targetPath.firstIndex { $0.id == "target-parent" })
            targetPath[index] = block("target-parent", content, children: ["target-before", "target", "target-after"])
            let catalog = try project(targetPath)
            XCTAssertTrue(catalog.choices.contains { $0.id == "target" })
            XCTAssertThrowsError(try catalog.snapshots(targetID: "target"))
        }
        let aliases = [
            block("document", .text(.empty(contentType: .title)), children: ["é", "e\u{0301}"]),
            block("é", .text(.plain("A", contentType: .header))),
            block("e\u{0301}", .text(.plain("B", contentType: .header2)))
        ]
        XCTAssertThrowsError(try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in
            aliases.first { $0.id.utf8.elementsEqual(id.utf8) }
        }))
        var cyclic = fixture()
        let deepIndex = try XCTUnwrap(cyclic.firstIndex { $0.id == "deep" })
        cyclic[deepIndex] = block("deep", .text(.plain("Deep", contentType: .text)), children: ["heading"])
        XCTAssertThrowsError(try project(cyclic))
        var missing = fixture()
        missing.removeAll { $0.id == "target-child-2" }
        XCTAssertThrowsError(try project(missing))

        let original = try snapshot(fixture())
        var retired = try PinkhaHeadingDestinationIntent.Request(expected: original.value)
        retired.retire()
        XCTAssertThrowsError(try retired.consume(current: original.value))
        XCTAssertEqual(retired.phase, .retired)
    }

    @MainActor
    private func project(_ blocks: [BlockInformation], generation: UUID? = nil) throws -> PinkhaNativeHeadingDestination.Catalog {
        let traversal = try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in
            blocks.first { $0.id.utf8.elementsEqual(id.utf8) }
        })
        return try PinkhaNativeHeadingDestination.catalog(spaceID: "space", objectID: "document",
            generation: generation ?? self.generation, blockID: "heading", traversal: traversal)
    }

    @MainActor
    private func snapshot(_ blocks: [BlockInformation], generation: UUID? = nil) throws -> PinkhaNativeHeadingDestination.Snapshot {
        try XCTUnwrap(try project(blocks, generation: generation).snapshots(targetID: "target").first)
    }

    private func fixture(selected: BlockText.Style = .header2, targetStyle: BlockText.Style = .header,
                         descendant: BlockInformation? = nil,
                         targetFields: [String: Google_Protobuf_Value] = [:],
                         targetParent: String? = "target-parent") -> [BlockInformation] {
        [
            block("document", .text(.empty(contentType: .title)),
                children: ["source-parent", "target-parent", "outside-paragraph", "last-heading"]),
            block("source-parent", .text(.plain("Source parent", contentType: .header3)),
                children: ["previous-heading", "heading", "following-paragraph", "next-heading"]),
            block("previous-heading", .text(.plain("Previous", contentType: .header))),
            block("heading", .text(.plain("כותרת e\u{0301}", contentType: selected)), children: ["child"]),
            block("child", .text(.plain("Nested", contentType: .text)), children: ["deep"]),
            descendant ?? block("deep", .text(.plain("Deep", contentType: .text))),
            block("following-paragraph", .text(.plain("Following", contentType: .text))),
            block("next-heading", .text(.plain("Next", contentType: .header4))),
            block("target-parent", .text(.plain("Target parent", contentType: .header3)),
                children: ["target-before", "target", "target-after"]),
            block("target-before", .text(.plain("Before", contentType: .text))),
            block("target", .text(.plain("Target", contentType: targetStyle)),
                children: ["target-child-1", "target-child-2"], parentID: targetParent, fields: targetFields),
            block("target-child-1", .text(.plain("Existing first child", contentType: .text))),
            block("target-child-2", .text(.plain("Existing last child", contentType: .text))),
            block("target-after", .text(.plain("After", contentType: .text))),
            block("outside-paragraph", .text(.plain("Outside", contentType: .text))),
            block("last-heading", .text(.plain("Last", contentType: .header2)))
        ]
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [], parentID: String? = nil,
                       fields: [String: Google_Protobuf_Value] = [:]) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(parentId: parentID, backgroundColor: nil), fields: fields)
    }
}
