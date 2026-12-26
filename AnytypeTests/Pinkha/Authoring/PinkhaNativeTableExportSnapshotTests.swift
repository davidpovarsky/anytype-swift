import Foundation
import PinkhaKit
import ProtobufMessages
import Services
import SwiftProtobuf
import XCTest
@testable import Anytype

/// ORIGINAL protobuf/InfoContainer/ComputedTable fixtures, never a mock editor.
/// Requires the producer-qualified original App graph for execution.
@MainActor
final class PinkhaNativeTableExportSnapshotTests: XCTestCase {
    func testOriginalColumnOrderHeaderAndCellBytesSurviveReadOnlyProjection() throws {
        let raw = fixture()
        let container = try container(raw)
        let before = try raw.map { try $0.serializedData() }
        let nativeBefore = raw.compactMap { container.get(id: $0.id) }
        let result = try PinkhaNativeTableExportProjection.build(blocks: raw, container: container)
        let table = try XCTUnwrap(result.tables["table"])
        XCTAssertEqual(table.columnIDs, ["column-b", "column-a"])
        XCTAssertTrue(table.isRightToLeft, "Two of its three cells are Hebrew")
        XCTAssertEqual(table.rows.map(\.id), ["row-1", "row-2"])
        XCTAssertTrue(table.rows[0].isHeader)
        XCTAssertEqual(table.rows[0].cellBlockIDs, ["row-1-column-b", "row-1-column-a"])
        XCTAssertEqual(table.rows[1].cellBlockIDs, ["row-2-column-b", nil])
        let ordered = try result.ordered(raw)
        XCTAssertEqual(Array(ordered.prefix(4).map(\.id)),
                       ["table", "row-1-column-b", "row-1-column-a", "row-2-column-b"])
        XCTAssertEqual(Set(ordered.map(\.id)), Set(raw.map(\.id)))
        XCTAssertEqual(try raw.map { try $0.serializedData() }, before)
        for block in ordered {
            let original = try XCTUnwrap(raw.first { $0.id == block.id })
            XCTAssertEqual(try block.serializedData(), try original.serializedData())
        }
        let nativeAfter = raw.compactMap { container.get(id: $0.id) }
        XCTAssertEqual(nativeBefore, nativeAfter)
    }

    func testMissingCellsStayAbsentAndUnsupportedCellKindsNeverBecomeEmptyText() throws {
        let raw = fixture()
        let native = try container(raw)
        XCTAssertNil(native.get(id: "row-2-column-a"))
        _ = try PinkhaNativeTableExportProjection.build(blocks: raw, container: native)
        XCTAssertNil(native.get(id: "row-2-column-a"))

        var changed = raw
        let index = try XCTUnwrap(changed.firstIndex { $0.id == "row-1-column-b" })
        changed[index].content = .link(.with { $0.targetBlockID = "other-object" })
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: changed, container: container(changed)))
        changed = raw
        changed[index].childrenIds = ["nested"]
        changed.append(block("nested", .text(.with { $0.text = "must not disappear" })))
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: changed, container: container(changed)))
    }

    func testUnrepresentedStructureFieldsAndUnknownProtocolDataRemainRefused() throws {
        let raw = fixture()
        var changed = raw
        let column = try XCTUnwrap(changed.firstIndex { $0.id == "column-a" })
        changed[column].fields.fields["unrepresented-width"] = .with { $0.numberValue = 210 }
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: changed, container: container(changed)))
        changed = raw
        let row = try XCTUnwrap(changed.firstIndex { $0.id == "row-1" })
        changed[row].backgroundColor = "red"
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: changed, container: container(changed)))
        changed = raw
        changed[0].content = .table(try .init(serializedData: Data([0x08, 0x01])))
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: changed, container: container(changed)))
        changed = raw
        changed[row].childrenIds.append("foreign")
        changed.append(block("foreign", .text(.with { $0.text = "not in the column matrix" })))
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: changed, container: container(changed)))
    }

    func testMalformedLayoutsAndCanonicalEquivalentCellIDsDoNotAlias() throws {
        var raw = fixture()
        raw[0].childrenIds = ["columns", "columns"]
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: raw, container: container(raw)))
        let composed = "row-\u{00E9}"
        let decomposed = "row-e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))
        raw = [
            block("table", .table(.init()), children: ["columns", "rows"]),
            block("columns", .layout(.with { $0.style = .tableColumns }), children: ["\u{00E9}"]),
            block("\u{00E9}", .tableColumn(.init())),
            block("rows", .layout(.with { $0.style = .tableRows }), children: ["row"]),
            block("row", .tableRow(.init()), children: [composed]),
            block(decomposed, .text(.with { $0.text = "original bytes" }))
        ]
        XCTAssertThrowsError(try PinkhaNativeTableExportProjection.build(
            blocks: raw, container: container(raw)))
    }

    private func fixture() -> [Anytype_Model_Block] {
        [
            block("table", .table(.init()), children: ["columns", "rows"]),
            block("columns", .layout(.with { $0.style = .tableColumns }),
                  children: ["column-b", "column-a"]),
            block("column-b", .tableColumn(.init())),
            block("column-a", .tableColumn(.init())),
            block("rows", .layout(.with { $0.style = .tableRows }), children: ["row-1", "row-2"]),
            block("row-1", .tableRow(.with { $0.isHeader = true }),
                  children: ["row-1-column-a", "row-1-column-b"]),
            block("row-1-column-a", .text(.with { $0.text = "English 123" })),
            block("row-1-column-b", .text(.with { $0.text = "מָקוֹר Latin🙂" })),
            block("row-2", .tableRow(.init()), children: ["row-2-column-b"]),
            block("row-2-column-b", .text(.with { $0.text = "שורה שנייה" }))
        ]
    }

    private func block(_ id: String, _ content: Anytype_Model_Block.OneOf_Content,
                       children: [String] = []) -> Anytype_Model_Block {
        .with { $0.id = id; $0.content = content; $0.childrenIds = children }
    }

    private func container(_ raw: [Anytype_Model_Block]) throws -> InfoContainer {
        let result = InfoContainer()
        for value in raw {
            result.add(try XCTUnwrap(BlockInformationConverter.convert(block: value)))
        }
        // The same original preparation used by the production export capture.
        _ = IndentationBuilder.build(container: result, id: "table")
        return result
    }
}
