import Foundation
import PinkhaKit
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// Original App types only. These source fixtures do not establish mounted
/// Context, captured-route execution, native saved evidence or Undo acceptance.
final class PinkhaNativeHeadingStyleTests: XCTestCase {
    @MainActor
    func testFourOriginalHeadingStylesProjectAndKeepTextMarksChildrenAndPath() throws {
        let styles: [BlockText.Style] = [.header, .header2, .header3, .header4]
        for (index, style) in styles.enumerated() {
            let native = block("heading", .text(.plain("עִיּוּן e\u{0301} 👩🏽‍💻", contentType: style)),
                children: ["first", "second"])
            let path = [block("document", .text(.empty(contentType: .title)), children: ["heading"]), native]
            let snapshot = try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document", path: path)
            XCTAssertEqual(snapshot.level, index + 1)
            XCTAssertEqual(try PinkhaNativeHeadingStyle.style(for: index + 1), style)
            XCTAssertEqual(snapshot.path, ["document", "heading"])
            XCTAssertEqual(snapshot.children, ["first", "second"])
            XCTAssertEqual(Array(snapshot.text.utf8), Array("עִיּוּן e\u{0301} 👩🏽‍💻".utf8))
            guard case .text(let unchanged) = native.content else { return XCTFail("Native heading lost") }
            XCTAssertEqual(unchanged.contentType, style)
            XCTAssertEqual(snapshot.marks, try unchanged.marks.serializedData())
        }
    }

    @MainActor
    func testToggleHeadingsAndOtherNativeContentAreNotConverted() throws {
        for style in BlockText.Style.allCases where ![BlockText.Style.header, .header2, .header3, .header4].contains(style) {
            let native = block("heading", .text(.plain("Keep original", contentType: style)))
            XCTAssertNil(PinkhaNativeHeadingStyle.headingLevel(style))
            XCTAssertThrowsError(try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document",
                path: [block("document", .text(.empty(contentType: .title)), children: ["heading"]), native]))
            guard case .text(let unchanged) = native.content else { return XCTFail("Native text lost") }
            XCTAssertEqual(unchanged.contentType, style)
        }
        XCTAssertThrowsError(try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document",
            path: [block("document", .text(.empty(contentType: .title)), children: ["heading"]),
                   block("heading", .link(.empty(targetBlockID: "other")))]))
        XCTAssertThrowsError(try PinkhaNativeHeadingStyle.style(for: 0))
        XCTAssertThrowsError(try PinkhaNativeHeadingStyle.style(for: 5))
    }

    @MainActor
    func testOriginalProtobufUnknownMarkBytesAreRetainedAndChangedMarksReject() throws {
        var text = BlockText.plain("כותרת", contentType: .header2)
        // Valid unknown field 100 in the ORIGINAL protobuf Marks message.
        text.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x01]))
        let parent = block("document", .text(.empty(contentType: .title)), children: ["heading"])
        let original = try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document",
            path: [parent, block("heading", .text(text))])
        XCTAssertEqual(original.marks, try text.marks.serializedData())
        XCTAssertEqual(original.marks, Data([0xA0, 0x06, 0x01]))
        text.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x02]))
        let changed = try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document",
            path: [parent, block("heading", .text(text))])
        let intent = try PinkhaHeadingStyleIntent(expected: original, level: 1)
        XCTAssertThrowsError(try intent.decision(current: changed))
    }

    @MainActor
    func testEmptyNativeHeadingDoesNotCaptureTheUntitledDisplayFallback() throws {
        let native = block("heading", .text(.empty(contentType: .header3)))
        let snapshot = try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document",
            path: [block("document", .text(.empty(contentType: .title)), children: ["heading"]), native])
        XCTAssertTrue(snapshot.text.isEmpty)
        let intent = try PinkhaHeadingStyleIntent(expected: snapshot, level: 1)
        XCTAssertEqual(try intent.decision(current: snapshot), .submit(level: 1))
        guard case .text(let unchanged) = native.content else { return XCTFail("Native text lost") }
        XCTAssertTrue(unchanged.text.isEmpty)
        XCTAssertEqual(unchanged.contentType, .header3)
    }

    @MainActor
    func testOriginalTraversalPathRetargetingRejectsThePriorHeadingIntent() throws {
        func projection(parentID: String) throws -> PinkhaNativeHeadingStyle.Snapshot {
            let blocks = [
                block("document", .text(.empty(contentType: .title)), children: [parentID]),
                block(parentID, .text(.plain("Parent", contentType: .text)), children: ["heading"]),
                block("heading", .text(.plain("Original", contentType: .header2)))
            ]
            let tree = try PinkhaNativeBlockTraversal(rootID: "document", lookup: { id in blocks.first { $0.id == id } })
            return try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document", path: tree.path(to: "heading"))
        }
        let intent = try PinkhaHeadingStyleIntent(expected: projection(parentID: "parent-a"), level: 3)
        XCTAssertThrowsError(try intent.decision(current: projection(parentID: "parent-b")))
    }

    @MainActor
    func testOriginalNativeUnicodeIdentityAndTextAliasesRemainDistinct() throws {
        func projection(id: String, title: String) throws -> PinkhaNativeHeadingStyle.Snapshot {
            try PinkhaNativeHeadingStyle.snapshot(spaceID: "space", objectID: "document",
                path: [block("document", .text(.empty(contentType: .title)), children: [id]),
                       block(id, .text(.plain(title, contentType: .header)))])
        }
        let source = try projection(id: "é", title: "é")
        let intent = try PinkhaHeadingStyleIntent(expected: source, level: 4)
        XCTAssertThrowsError(try intent.decision(current: projection(id: "e\u{0301}", title: "é")))
        XCTAssertThrowsError(try intent.decision(current: projection(id: "é", title: "e\u{0301}")))
        XCTAssertEqual(try intent.decision(current: source), .submit(level: 4))
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = []) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: children, configurationData: .init(backgroundColor: nil), fields: [:])
    }
}
