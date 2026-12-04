import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaAuthoringTableTests: XCTestCase {
    func testSparseNativeMatrixPreservesCellTextMarksAndFootnoteIdentity() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "table-space", objectID: "table-document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000071")!)
        let source = "מָקוֹר Latin🙂"
        let semantic = try PinkhaSemanticText(text: source).capturing(anchor,
            range: NSRange(location: 0, length: source.utf16.count)).after
        let link = try XCTUnwrap(URL(string: "https://example.org/source?lang=he"))
        let spans = [PinkhaAuthoringSpan(range: (source as NSString).range(of: "Latin🙂"),
                                         styles: [.bold, .underline], link: link)]
        let table = PinkhaAuthoringTable(columnIDs: ["column-z", "column-a"], rows: [
            .init(id: "row-2", isHeader: true, cellBlockIDs: ["row-2-column-z", nil]),
            .init(id: "row-1", isHeader: false, cellBlockIDs: ["row-1-column-z", "row-1-column-a"])
        ])
        let cells = [
            PinkhaAuthoringBlock(id: "row-2-column-z", text: semantic, inlineStyles: spans,
                direction: .rightToLeft),
            try cell("row-1-column-z", "English 123"),
            try cell("row-1-column-a", "סוֹף")
        ]
        let note = try PinkhaAuthoringBlock(id: "note", text: .init(text: "הערת מקור"),
                                            footnoteAnchor: anchor)
        let value = snapshot([try root(table)] + cells + [note])
        let checked = try value.validated()
        XCTAssertEqual(checked.blocks.count, 5, "An absent cell must not create a native block")
        XCTAssertEqual(checked.blocks[0].table, table)
        XCTAssertEqual(checked.blocks[0].children,
                       ["row-2-column-z", "row-1-column-z", "row-1-column-a"])
        XCTAssertEqual(Array(checked.blocks[1].text.text.utf8), Array(source.utf8))
        XCTAssertEqual(checked.blocks[1].inlineStyles, spans)
        XCTAssertEqual(checked.blocks[1].text.marks, semantic.marks)
        XCTAssertTrue(checked.blocks[0].table!.rows[0].isHeader)
        XCTAssertNil(checked.blocks[0].table!.rows[0].cellBlockIDs[1])
        let projection = try PinkhaFootnoteProjection(snapshot: checked)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 1)
        XCTAssertEqual(projection.entries[0].referenceBlockID, "row-2-column-z")
        XCTAssertEqual(projection.entries[0].referenceUTF16Offset, source.utf16.count)
        XCTAssertEqual(projection.entries[0].anchor, anchor)
        XCTAssertEqual(projection.bodyBlockIDs, ["note"])
    }

    func testOriginalTableCanBelongToOneFootnoteBodyWithoutHidingItsCells() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "table-space", objectID: "table-document",
            id: UUID(uuidString: "00000000-0000-0000-0000-000000000072")!)
        let source = try PinkhaSemanticText(text: "מקור").capturing(anchor,
            range: NSRange(location: 0, length: 4)).after
        let table = twoCellTable()
        let blocks = [
            PinkhaAuthoringBlock(id: "source", text: source),
            try root(table, note: anchor),
            try cell("row-column-a", "הערה א"),
            try cell("row-column-b", "Note B")
        ]
        let value = try snapshot(blocks).validated()
        let projection = try PinkhaFootnoteProjection(snapshot: value)
        XCTAssertTrue(projection.issues.isEmpty)
        XCTAssertEqual(projection.entries.count, 1)
        XCTAssertEqual(projection.entries[0].bodyBlocks.map(\.id),
                       ["table", "row-column-a", "row-column-b"])
        XCTAssertEqual(projection.bodyBlockIDs, ["table", "row-column-a", "row-column-b"])
        XCTAssertEqual(projection.entries[0].bodyBlocks.first?.table, table)
        XCTAssertEqual(value.blocks[2].text.text, "הערה א")
    }

    func testMalformedOrDuplicatedMatrixMembershipIsExplicitlyRefused() throws {
        let cells = [try cell("row-column-a", "א"), try cell("row-column-b", "B")]
        let invalid: [PinkhaAuthoringTable] = [
            .init(columnIDs: [], rows: [.init(id: "row", isHeader: false, cellBlockIDs: [])]),
            .init(columnIDs: ["column-a"], rows: []),
            .init(columnIDs: ["column-a", "column-b"],
                  rows: [.init(id: "row", isHeader: false, cellBlockIDs: ["row-column-a"])]),
            .init(columnIDs: ["column-a", "column-a"],
                  rows: [.init(id: "row", isHeader: false, cellBlockIDs: ["row-column-a", nil])]),
            .init(columnIDs: ["column-a", "column-b"],
                  rows: [.init(id: "row", isHeader: false, cellBlockIDs: ["row-column-a", "row-column-a"])]),
            .init(columnIDs: ["column-a", "column-b"],
                  rows: [.init(id: "row", isHeader: false, cellBlockIDs: ["row-column-a", "missing"])]),
            .init(columnIDs: ["column-a", "column-b"],
                  rows: [.init(id: "row-column-a", isHeader: false,
                               cellBlockIDs: ["row-column-a", "row-column-b"])]),
            .init(columnIDs: ["column-a", "column-b"],
                  rows: [.init(id: "row", isHeader: false, cellBlockIDs: ["row-column-b", "row-column-a"])])
        ]
        for table in invalid {
            XCTAssertThrowsError(try snapshot([try root(table)] + cells).validated()) {
                XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
            }
        }
        let valid = twoCellTable()
        let wrongChildren = try PinkhaAuthoringBlock(id: "table", text: .init(text: ""),
            children: ["row-column-b", "row-column-a"], table: valid)
        XCTAssertThrowsError(try snapshot([wrongChildren] + cells).validated())
    }

    func testCanonicalEquivalentIDsAndCompetingParentsCannotReplaceNativeCells() throws {
        let composed = "row-\u{00E9}"
        let decomposed = "row-e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))
        let alias = PinkhaAuthoringTable(columnIDs: ["e\u{0301}"], rows: [
            .init(id: "row", isHeader: false, cellBlockIDs: [decomposed])
        ])
        XCTAssertThrowsError(try snapshot([try root(alias), try cell(composed, "מקור")]).validated()) {
            XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
        }
        let table = twoCellTable()
        let first = try cell("row-column-a", "א")
        let second = try cell("row-column-b", "B")
        let extraParent = try PinkhaAuthoringBlock(id: "other", text: .init(text: "Parent"),
                                                  children: ["row-column-a"])
        XCTAssertThrowsError(try snapshot([try root(table), first, second, extraParent]).validated())
        let hidden = try PinkhaAuthoringBlock(id: "row-column-a", text: .init(text: "א"),
                                             children: ["hidden"])
        XCTAssertThrowsError(try snapshot([try root(table), hidden, second, try cell("hidden", "child")]).validated())
        let markedRoot = try PinkhaAuthoringBlock(id: "table", text: .init(text: "unrepresented"),
            children: table.materializedCellBlockIDs, table: table)
        XCTAssertThrowsError(try snapshot([markedRoot, first, second]).validated())
    }

    func testEmptyOriginalCellSlotsRemainARealOrderedMatrix() throws {
        let table = PinkhaAuthoringTable(columnIDs: ["column-b", "column-a"], rows: [
            .init(id: "row-top", isHeader: true, cellBlockIDs: [nil, nil]),
            .init(id: "row-bottom", isHeader: false, cellBlockIDs: [nil, nil])
        ])
        let value = try snapshot([try root(table)]).validated()
        XCTAssertEqual(value.blocks.count, 1)
        XCTAssertTrue(value.blocks[0].children.isEmpty)
        XCTAssertEqual(value.blocks[0].table?.columnIDs, ["column-b", "column-a"])
        XCTAssertEqual(value.blocks[0].table?.rows.map(\.id), ["row-top", "row-bottom"])
        XCTAssertTrue(value.blocks[0].table!.materializedCellBlockIDs.isEmpty)
        XCTAssertTrue(try PinkhaFootnoteProjection(snapshot: value).issues.isEmpty)
    }

    private func twoCellTable() -> PinkhaAuthoringTable {
        .init(columnIDs: ["column-a", "column-b"], rows: [
            .init(id: "row", isHeader: false, cellBlockIDs: ["row-column-a", "row-column-b"])
        ])
    }

    private func root(_ table: PinkhaAuthoringTable, note: PinkhaSemanticTextAnchor? = nil) throws
        -> PinkhaAuthoringBlock {
        .init(id: "table", text: try .init(text: ""),
              children: table.materializedCellBlockIDs, footnoteAnchor: note, table: table)
    }

    private func cell(_ id: String, _ text: String) throws -> PinkhaAuthoringBlock {
        .init(id: id, text: try .init(text: text))
    }

    private func snapshot(_ blocks: [PinkhaAuthoringBlock]) -> PinkhaDocumentExportSnapshot {
        .init(spaceID: "table-space", objectID: "table-document", title: "",
              localeIdentifier: "he-IL", blocks: blocks)
    }
}
