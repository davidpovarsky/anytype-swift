import Services
import XCTest
@testable import Anytype

/// Original model/ComputedTable membership fixtures, not a substitute editor UI.
/// Execution requires the producer-qualified original App test graph.
@MainActor
final class PinkhaNativeTableCellRevealTests: XCTestCase {
    func testOriginalComputedTextCellResolvesItsTableWithoutChangingModels() throws {
        let fixture = makeTable()
        let ids = ["table", "columns", "rows", "column", "row", fixture.cellID]
        let before = ids.compactMap { fixture.container.get(id: $0) }
        let path = try PinkhaNativeBlockTraversal(rootID: "table", container: fixture.container)
            .path(to: fixture.cellID).map(\.id)
        XCTAssertEqual(path, fixture.path)
        XCTAssertEqual(try PinkhaNativeTableCellReveal.tableID(blockID: fixture.cellID,
            path: path, container: fixture.container), "table")
        let after = ids.compactMap { fixture.container.get(id: $0) }
        XCTAssertEqual(before.map(\.id), after.map(\.id))
        XCTAssertEqual(before.map(\.content), after.map(\.content))
        XCTAssertEqual(before.map(\.childrenIds), after.map(\.childrenIds))
    }

    func testCurrentColumnMembershipAndNativeCellKindControlTheRoute() throws {
        let fixture = makeTable()
        XCTAssertEqual(try PinkhaNativeTableCellReveal.tableID(blockID: fixture.cellID,
            path: fixture.path, container: fixture.container), "table")
        // The target's old row edge remains, but the original column is gone.
        fixture.container.setChildren(ids: [], parentId: "columns")
        XCTAssertThrowsError(try PinkhaNativeTableCellReveal.tableID(blockID: fixture.cellID,
            path: fixture.path, container: fixture.container))
        fixture.container.setChildren(ids: ["column"], parentId: "columns")
        fixture.container.add(block(fixture.cellID, .link(.empty(targetBlockID: "object"))))
        XCTAssertThrowsError(try PinkhaNativeTableCellReveal.tableID(blockID: fixture.cellID,
            path: fixture.path, container: fixture.container))
    }

    func testEmptyCellsAndDifferentIDBytesNeverRequestAutomaticFill() throws {
        let empty = makeTable()
        empty.container.remove(id: empty.cellID)
        XCTAssertThrowsError(try PinkhaNativeTableCellReveal.tableID(blockID: empty.cellID,
            path: empty.path, container: empty.container))
        XCTAssertNil(empty.container.get(id: empty.cellID))

        let native = makeTable(columnID: "\u{00E9}")
        let otherBytes = "row-e\u{0301}"
        XCTAssertEqual(native.cellID, otherBytes)
        XCTAssertFalse(native.cellID.utf8.elementsEqual(otherBytes.utf8))
        let changedPath = Array(native.path.dropLast()) + [otherBytes]
        XCTAssertThrowsError(try PinkhaNativeTableCellReveal.tableID(blockID: otherBytes,
            path: changedPath, container: native.container))
        XCTAssertTrue(native.container.get(id: native.cellID)?.id.utf8.elementsEqual(native.cellID.utf8) == true)
    }

    func testOrdinaryNativeBlockKeepsTheExistingMainEditorRoute() throws {
        let container = InfoContainer()
        container.add(block("ordinary", .text(.plain("טקסט mixed", contentType: .text))))
        XCTAssertNil(try PinkhaNativeTableCellReveal.tableID(blockID: "ordinary",
            path: ["ordinary"], container: container))
    }

    private func makeTable(columnID: String = "column")
        -> (container: InfoContainer, path: [String], cellID: String) {
        let container = InfoContainer()
        let cellID = "row-\(columnID)"
        [
            block("table", .table, children: ["columns", "rows"]),
            block("columns", .layout(.init(style: .tableColumns)), children: [columnID]),
            block("rows", .layout(.init(style: .tableRows)), children: ["row"]),
            block(columnID, .tableColumn),
            block("row", .tableRow(.init(isHeader: false)), children: [cellID]),
            block(cellID, .text(.plain("מָקוֹר English 123", contentType: .text)))
        ].forEach { container.add($0) }
        return (container, ["table", "rows", "row", cellID], cellID)
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = []) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(backgroundColor: nil), fields: [:])
    }
}
