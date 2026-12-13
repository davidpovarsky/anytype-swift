@testable import UnifiedDocumentsSDK
import XCTest

final class EditableBlocksTests: XCTestCase {
    private final class Block {
        let id: String
        let parent: String
        let kind: String

        init(_ id: String, _ parent: String = "", _ kind: String = "paragraph") {
            self.id = id
            self.parent = parent
            self.kind = kind
        }
    }

    private func ordered(_ blocks: [Block]) -> [Block] {
        UnifiedEditableBlocks.ordered(blocks, id: \.id, parentID: \.parent, type: \.kind)
    }

    func testOriginalObjectsInDepthFirstSiblingOrder() {
        let root = Block("root", "", "heading")
        let first = Block("z", "root", "list_item")
        let second = Block("a", "root", "check_list_item")
        let nested = Block("nested", "z", "quote")
        let last = Block("last")
        let actual = ordered([nested, root, last, first, second])
        XCTAssertEqual(actual.map(ObjectIdentifier.init), [root, first, nested, second, last].map(ObjectIdentifier.init))
    }

    func testUnknownAndDetachedSubtreesStayHiddenAndCodeAndTableAreLeaves() {
        let blocks = [
            Block("future", "", "unknown"), Block("hidden", "future"),
            Block("code", "", "code"), Block("source", "code"),
            Block("table", "", "table"), Block("cell", "table"), Block("orphan", "absent")
        ]
        XCTAssertEqual(ordered(blocks).map(\.id), ["code", "table"])
        XCTAssertTrue(ordered([]).isEmpty)
    }

    func testFirstSupportedOccurrenceWinsAndCyclesTerminate() {
        let first = Block("a")
        let blocks = [
            Block("a", "", "unknown"), first, Block("b", "a"), Block("a", "b"),
            Block("a"), Block("self", "self"), Block("x", "y"), Block("y", "x")
        ]
        let actual = ordered(blocks)
        XCTAssertEqual(actual.map(\.id), ["a", "b"])
        XCTAssertTrue(actual.first === first)
    }
}
