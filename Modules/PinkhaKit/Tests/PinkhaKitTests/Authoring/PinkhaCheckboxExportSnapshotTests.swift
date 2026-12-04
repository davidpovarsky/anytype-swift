import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaCheckboxExportSnapshotTests: XCTestCase {
    func testCheckingAndUncheckingKeepsExactTextIdentityMarksAndChildren() throws {
        let original = "[x] עִיּוּן e\u{0301} English 😀"
        let id = "task-e\u{0301}"
        let range = (original as NSString).range(of: "English")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let text = try PinkhaSemanticText(text: original).capturing(anchor, range: range).after
        let spans = [PinkhaAuthoringSpan(range: range, styles: [.bold, .underline],
                                        link: URL(string: "https://example.com/source"))]
        var styles: [PinkhaAuthoringBlockStyle] = []
        for checked in [false, true, false] {
            let task = PinkhaAuthoringBlock(id: id, text: text, style: .checkbox(checked),
                inlineStyles: spans, children: ["child"], direction: .rightToLeft, alignment: .right)
            let value = try snapshot([
                task, .init(id: "child", text: .init(text: "המשך מקורי")),
                .init(id: "note", text: .init(text: "הערת מקור"), footnoteAnchor: anchor)
            ]).validated()
            let projected = try XCTUnwrap(value.blocks.first)
            styles.append(projected.style)
            XCTAssertEqual(Data(projected.id.utf8), Data(id.utf8))
            XCTAssertEqual(Data(projected.text.text.utf8), Data(original.utf8))
            XCTAssertEqual(projected.text.marks, text.marks)
            XCTAssertEqual(projected.inlineStyles, spans)
            XCTAssertEqual(projected.children, ["child"])
            XCTAssertEqual(projected.direction, .rightToLeft)
            XCTAssertEqual(projected.alignment, .right)
            XCTAssertTrue(value.exportRestrictions.isEmpty)
        }
        XCTAssertEqual(styles, [.checkbox(false), .checkbox(true), .checkbox(false)])
        XCTAssertNotEqual(styles[0], styles[1])
        XCTAssertEqual(styles[0], styles[2])
    }

    func testCheckboxFootnotesKeepOriginalUTF16OffsetsAndNativeSubtree() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let original = "😀 עִיּוּן English"
        let range = (original as NSString).range(of: "English")
        let text = try PinkhaSemanticText(text: original).capturing(anchor, range: range).after
        for checked in [false, true] {
            let note = PinkhaAuthoringBlock(id: "note", text: try .init(text: "הערה"),
                style: .checkbox(checked), children: ["note-child"], footnoteAnchor: anchor)
            let child = PinkhaAuthoringBlock(id: "note-child", text: try .init(text: "מקור נוסף"),
                                             style: .checkbox(!checked))
            let value = snapshot([.init(id: "task", text: text, style: .checkbox(checked)), note, child])
            let projection = try PinkhaFootnoteProjection(snapshot: value)
            XCTAssertTrue(projection.issues.isEmpty)
            let entry = try XCTUnwrap(projection.entries.first)
            XCTAssertEqual(projection.entries.count, 1)
            XCTAssertEqual(entry.anchor, anchor)
            XCTAssertEqual(entry.referenceBlockID, "task")
            XCTAssertEqual(entry.referenceUTF16Offset, NSMaxRange(range))
            XCTAssertEqual(entry.bodyBlocks.map(\.id), ["note", "note-child"])
            XCTAssertEqual(entry.bodyBlocks.map(\.style), [.checkbox(checked), .checkbox(!checked)])
            XCTAssertEqual(projection.bodyBlockIDs, Set(["note", "note-child"]))
            XCTAssertEqual(Data(value.blocks[0].text.text.utf8), Data(original.utf8))
        }
    }

    func testCheckboxSupportKeepsOtherExportRestrictionsAndForeignAnchorRejection() throws {
        let task = PinkhaAuthoringBlock(id: "task", text: try .init(text: "משימה"), style: .checkbox(true))
        let restricted = snapshot([task], restrictions: ["callout"])
        XCTAssertNoThrow(try restricted.validated(requireExportable: false))
        XCTAssertThrowsError(try restricted.validated()) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .unsupportedBlock("callout"))
        }
        let foreign = try PinkhaSemanticTextAnchor(spaceID: "another-space", objectID: "document")
        let text = try PinkhaSemanticText(text: "source").capturing(foreign, range: .init(location: 0, length: 6)).after
        let invalid = snapshot([.init(id: "task", text: text, style: .checkbox(false))])
        XCTAssertThrowsError(try invalid.validated()) {
            XCTAssertEqual($0 as? PinkhaSemanticTextAnchorError, .wrongDocument)
        }
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock],
                          restrictions: [String] = []) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "space", objectID: "document", title: "משימות ומקורות",
              localeIdentifier: "he-IL", blocks: blocks, exportRestrictions: restrictions)
    }
}
