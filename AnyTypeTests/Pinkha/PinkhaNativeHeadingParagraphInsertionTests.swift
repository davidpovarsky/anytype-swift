import Foundation
import PinkhaKit
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// Actual original App model/converter/traversal fixtures. Mounted owner,
/// read-only/closed Context admission, capture, ACK, Undo and focus are separate.
final class PinkhaNativeHeadingParagraphInsertionTests: XCTestCase {
    private typealias Intent = PinkhaHeadingParagraphInsertion
    private let generation = UUID(uuidString: "519B0421-6884-4F58-B516-CAB21D6A8F31")!

    @MainActor
    func testOriginalFourHeadingStylesKeepTheirNativePathAndNestedChildren() throws {
        for (index, style) in [BlockText.Style.header, .header2, .header3, .header4].enumerated() {
            let snapshot = try project(fixture(style: style))
            XCTAssertEqual(snapshot.value.headingLevel, index + 1)
            XCTAssertEqual(snapshot.path.map(\.id), ["document", "parent", "heading"])
            XCTAssertEqual(snapshot.path[1].childrenIds, ["previous", "heading", "following"])
            XCTAssertEqual(snapshot.path[2].childrenIds, ["nested"])
            XCTAssertEqual(snapshot.value.path.count, 3)
            var request = try Intent.Request(expected: snapshot.value)
            XCTAssertEqual(try request.consume(current: snapshot.value), "heading")
            XCTAssertThrowsError(try request.consume(current: snapshot.value))
        }
    }

    @MainActor
    func testOriginalTextAndUnknownProtobufMarksRemainBound() throws {
        var text = BlockText.plain("כותרת e\u{0301}", contentType: .header2)
        text.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x01]))
        let original = try project(fixture(heading: block("heading", .text(text), children: ["nested"])))
        guard case .text(let kept) = original.path[2].content else { return XCTFail("Missing native heading") }
        XCTAssertEqual(try kept.marks.serializedData(), Data([0xA0, 0x06, 0x01]))
        var otherMarks = text
        otherMarks.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x02]))
        for changed in [otherMarks, BlockText.plain("כותרת é", contentType: .header2)] {
            let current = try project(fixture(heading: block("heading", .text(changed), children: ["nested"])))
            XCTAssertFalse(original.matchesNative(current))
            var request = try Intent.Request(expected: original.value)
            XCTAssertThrowsError(try request.consume(current: current.value))
        }
    }

    @MainActor
    func testDeterministicOriginalFieldOrderDoesNotHideUTF8FieldChanges() throws {
        let text = BlockText.plain("Heading", contentType: .header2)
        let a: Google_Protobuf_Value = .with { $0.stringValue = "é" }
        let b: Google_Protobuf_Value = .with { $0.numberValue = 7 }
        var first: [String: Google_Protobuf_Value] = [:]; first["z"] = a; first["a"] = b
        var reversed: [String: Google_Protobuf_Value] = [:]; reversed["a"] = b; reversed["z"] = a
        let original = try project(fixture(heading: block("heading", .text(text), fields: first)))
        let reordered = try project(fixture(heading: block("heading", .text(text), fields: reversed)))
        XCTAssertEqual(original.value, reordered.value)
        XCTAssertTrue(original.matchesNative(reordered))
        reversed["z"] = .with { $0.stringValue = "e\u{0301}" }
        let changed = try project(fixture(heading: block("heading", .text(text), fields: reversed)))
        var request = try Intent.Request(expected: original.value)
        XCTAssertThrowsError(try request.consume(current: changed.value))
    }

    @MainActor
    func testOriginalConfigurationAndFreshPublicationGenerationRetirePriorIntent() throws {
        let text = BlockText.plain("Heading", contentType: .header2)
        let original = try project(fixture(heading: block("heading", .text(text), parentID: "é")))
        let changed = try project(fixture(heading: block("heading", .text(text), parentID: "e\u{0301}")))
        XCTAssertEqual(original.value.path[2].nativeValue, changed.value.path[2].nativeValue)
        XCTAssertNotEqual(original.value, changed.value)
        var request = try Intent.Request(expected: original.value)
        XCTAssertThrowsError(try request.consume(current: changed.value))
        let newGeneration = try project(fixture(heading: block("heading", .text(text), parentID: "é")), generation: UUID())
        var stale = try Intent.Request(expected: original.value)
        XCTAssertThrowsError(try stale.consume(current: newGeneration.value))
    }

    @MainActor
    func testOriginalUnsupportedAncestorAndNonHeadingTargetsAreRefused() throws {
        for style in BlockText.Style.allCases where ![BlockText.Style.header, .header2, .header3, .header4].contains(style) {
            XCTAssertThrowsError(try project(fixture(style: style)))
        }
        let unsupported: [BlockContent] = [.featuredRelations, .unsupported, .widget(.init()), .chat(.init()), .embed(.init())]
        for content in unsupported {
            var blocks = fixture()
            blocks[1] = block("parent", content, children: ["previous", "heading", "following"])
            XCTAssertThrowsError(try project(blocks))
        }
    }

    @MainActor
    func testOriginalTraversalAndParentReorderRefuseOldInsertionAndUnicodeAliases() throws {
        let original = try project(fixture())
        var changed = fixture()
        changed[1] = block("parent", .text(.plain("Parent", contentType: .text)),
                           children: ["heading", "previous", "following"])
        let current = try project(changed)
        var request = try Intent.Request(expected: original.value)
        XCTAssertThrowsError(try request.consume(current: current.value))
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
    private func project(_ blocks: [BlockInformation], generation: UUID? = nil)
        throws -> PinkhaNativeHeadingParagraphInsertion.Snapshot {
        let traversal = try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in
            blocks.first { $0.id.utf8.elementsEqual(id.utf8) }
        })
        return try PinkhaNativeHeadingParagraphInsertion.snapshot(spaceID: "space", objectID: "document",
            generation: generation ?? self.generation, path: traversal.path(to: "heading"))
    }

    private func fixture(style: BlockText.Style = .header2, heading: BlockInformation? = nil) -> [BlockInformation] {
        [block("document", .text(.empty(contentType: .title)), children: ["parent"]),
         block("parent", .text(.plain("Parent", contentType: .text)), children: ["previous", "heading", "following"]),
         block("previous", .text(.plain("Previous", contentType: .text))),
         heading ?? block("heading", .text(.plain("כותרת e\u{0301}", contentType: style)), children: ["nested"]),
         block("nested", .text(.plain("Nested", contentType: .text))),
         block("following", .text(.plain("Following paragraph", contentType: .text)))]
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [],
                       parentID: String? = nil, fields: [String: Google_Protobuf_Value] = [:]) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: children, configurationData: .init(parentId: parentID, backgroundColor: nil), fields: fields)
    }
}
