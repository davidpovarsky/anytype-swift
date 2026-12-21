import XCTest
@testable import iTorahBoardKit

final class BoardTests: XCTestCase {
    func fixture() throws -> BoardDocument {
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent()
        return try BoardDocument.read(Data(contentsOf: root.appendingPathComponent("Fixtures/board.json")))
    }

    func testReopenAndEdit() throws {
        let original = try fixture()
        var raw = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(original)) as? [String: Any])
        raw["vNext"] = ["raw": [true, false]]
        let board = try BoardDocument.read(JSONSerialization.data(withJSONObject: raw))
        var text = board.elements[3]
        text.properties["text"] = .string("שלום World")
        let op = BoardOperation(operationID: UUID().uuidString, boardID: board.id, expectedRevision: 0, upsert: [text])
        let edited = try board.applying(op, editableKinds: ["text"])
        let reopened = try BoardDocument.read(JSONEncoder().encode(edited))
        XCTAssertEqual(reopened.revision, 1)
        XCTAssertEqual(reopened.elements[3], text)
        XCTAssertEqual(reopened.unknown, board.unknown)
        XCTAssertNotNil(reopened.unknown["vNext"])
        XCTAssertEqual(reopened.elements[8], original.elements[8])
        XCTAssertThrowsError(try reopened.applying(op, editableKinds: ["text"]))
    }

    func testAtomicAndReadOnly() throws {
        let board = try fixture()
        var op = BoardOperation(operationID: UUID().uuidString, boardID: board.id, expectedRevision: 0,
                                remove: ["item-0", "item-8"])
        XCTAssertThrowsError(try board.applying(op, editableKinds: ["rectangle", "future"]))
        op.remove = ["item-0","item-0"]
        XCTAssertThrowsError(try board.applying(op, editableKinds: ["rectangle"]))
        XCTAssertEqual(board, try fixture())
    }

    func testDisjointAndRelatedEdits() throws {
        let board = try fixture()
        func edit(_ index: Int) -> BoardOperation {
            BoardOperation(operationID: UUID().uuidString, boardID: board.id,
                           expectedRevision: 0, upsert: [board.elements[index]])
        }
        XCTAssertThrowsError(try edit(0).rebased(over: edit(0), in: board))
        XCTAssertThrowsError(try edit(0).rebased(over: edit(1), in: board))
        XCTAssertThrowsError(try edit(0).rebased(over: edit(6), in: board))
        let local = edit(3)
        let remote = edit(4)
        let advanced = try local.rebased(over: remote, in: board)
        XCTAssertEqual(advanced.expectedRevision, 1)
        XCTAssertEqual(advanced.operationID, local.operationID)
        let updated = try board.applying(remote, editableKinds: ["stroke"])
        XCTAssertEqual(try updated.applying(advanced, editableKinds: ["text"]).revision, 2)
        XCTAssertThrowsError(try advanced.rebased(over: remote, in: updated))
    }

    func testRejectInvalidData() throws {
        var board = try fixture()
        board.elements[7].properties["assetHash"] = .string("../invalid")
        XCTAssertThrowsError(try board.validate())
        board = try fixture()
        board.elements[4].properties["points"] = .array([.array([.number(1),.number(2),.number(3)])])
        XCTAssertThrowsError(try board.validate())
        board = try fixture()
        board.elements[2].id = board.elements[0].id
        XCTAssertThrowsError(try board.validate())
        XCTAssertThrowsError(try BoardDocument.read(Data(repeating: 0, count: 8_388_609)))
    }
}
