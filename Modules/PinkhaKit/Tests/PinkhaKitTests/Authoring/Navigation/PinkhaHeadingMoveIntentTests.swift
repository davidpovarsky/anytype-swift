import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaHeadingMoveIntentTests: XCTestCase {
    private typealias Intent = PinkhaHeadingMoveIntent
    private typealias Node = Intent.Node
    private typealias Snapshot = Intent.Snapshot
    private let generation = UUID(uuidString: "2E94D261-E67D-4C68-B2BC-E384AD4F0040")!

    func testMovesOneHeadingAgainstActualNativeSiblingOrderInBothDirections() throws {
        for level in 1...4 {
            for direction in Intent.Direction.allCases {
                let current = fixture(direction: direction, level: level)
                let command = try Intent(expected: current).command(current: current)
                XCTAssertEqual(command.blockID, "heading")
                XCTAssertEqual(command.targetID, direction == .up ? "previous" : "following-paragraph")
                XCTAssertEqual(command.placement, direction == .up ? .before : .after)
                XCTAssertEqual(current.subtree.map(\.id), ["heading", "first", "deep", "second"])
                XCTAssertFalse(current.subtree.contains { $0.id == "following-paragraph" })
                XCTAssertFalse(current.subtree.contains { $0.id == "next-heading" })
            }
        }
    }

    func testFirstAndLastNativeSiblingHaveNoInventedAdjacentTarget() throws {
        for direction in Intent.Direction.allCases {
            let original = fixture(direction: direction)
            let children = direction == .up
                ? ["heading", "previous", "following-paragraph", "next-heading"]
                : ["previous", "following-paragraph", "next-heading", "heading"]
            var path = original.path
            path[path.count - 2] = node("parent", children: children)
            XCTAssertThrowsError(try Intent(expected: replacing(original, path: path)))
        }
        let current = fixture(direction: .down)
        XCTAssertThrowsError(try Intent(expected: replacing(current, neighbor: node("next-heading"))))
    }

    func testEveryCapturedHierarchyOrderAndGenerationChangeRejectsPriorAction() throws {
        let original = fixture()
        let intent = try Intent(expected: original)
        var changedChildren = original.path
        changedChildren[1] = node("parent", children: ["previous", "heading", "next-heading", "following-paragraph"])
        var changedRoot = original.path
        changedRoot[0] = node("document", children: ["unrelated", "parent"])
        var changedHeading = original.path
        changedHeading[2] = node("heading", children: ["second", "first"])
        for current in [
            replacing(original, path: changedChildren),
            replacing(original, path: changedRoot),
            replacing(original, path: changedHeading),
            replacing(original, generation: UUID()),
            replacing(original, direction: .down),
            replacing(original, level: 4)
        ] { XCTAssertThrowsError(try intent.command(current: current)) }
        XCTAssertEqual(try intent.command(current: original).targetID, "previous")
    }

    func testExactScopeIdentityAndNativeMetadataNeverNormalizeUnicode() throws {
        let original = fixture(space: "sp-é", object: "doc-é", parent: "p-é", heading: "h-é", neighbor: "n-é")
        let intent = try Intent(expected: original)
        XCTAssertThrowsError(try intent.command(current: replacing(original, space: "sp-e\u{0301}")))
        XCTAssertThrowsError(try intent.command(current: replacing(original, object: "doc-e\u{0301}")))
        var path = original.path
        path[1] = node("p-e\u{0301}", children: path[1].children)
        XCTAssertThrowsError(try intent.command(current: replacing(original, path: path)))
        let changedNeighbor = node("n-e\u{0301}")
        XCTAssertThrowsError(try intent.command(current: replacing(original, neighbor: changedNeighbor)))
        let value = original.neighbor
        for changed in [
            Node(id: value.id, children: value.children, nativeValue: value.nativeValue, background: ""),
            Node(id: value.id, children: value.children, nativeValue: value.nativeValue, configurationParentID: ""),
            Node(id: value.id, children: value.children, nativeValue: value.nativeValue, configurationBackground: "")
        ] { XCTAssertThrowsError(try intent.command(current: replacing(original, neighbor: changed))) }
        let a = Node(id: "same", children: [], nativeValue: Data([1]), configurationParentID: "é")
        let b = Node(id: "same", children: [], nativeValue: Data([1]), configurationParentID: "e\u{0301}")
        XCTAssertNotEqual(a, b)
    }

    func testAnyDescendantOrNeighborNativePayloadChangeRejectsEvenWithSameIDs() throws {
        let original = fixture()
        let intent = try Intent(expected: original)
        for index in original.subtree.indices {
            var changed = original.subtree
            let old = changed[index]
            changed[index] = Node(id: old.id, children: old.children,
                nativeValue: old.nativeValue + Data([0xA0, 0x06, 0x02]))
            XCTAssertThrowsError(try intent.command(current: replacing(original, subtree: changed)))
        }
        let old = original.neighbor
        for changed in [
            Node(id: old.id, children: old.children, nativeValue: old.nativeValue + Data([0])),
            Node(id: old.id, children: ["new-child"], nativeValue: old.nativeValue),
            Node(id: old.id, children: old.children, nativeValue: old.nativeValue, background: "red"),
            Node(id: old.id, children: old.children, nativeValue: old.nativeValue, configurationParentID: "other"),
            Node(id: old.id, children: old.children, nativeValue: old.nativeValue, configurationBackground: "blue")
        ] { XCTAssertThrowsError(try intent.command(current: replacing(original, neighbor: changed))) }
    }

    func testMissingRepeatedReorderedCyclicAndForeignSubtreesAreRefused() throws {
        let original = fixture()
        var reordered = original.subtree
        reordered.swapAt(1, 3)
        var repeated = original.subtree
        repeated[2] = repeated[1]
        var cycle = original.subtree
        cycle[2] = node("deep", children: ["heading"])
        var parentInside = original.subtree
        parentInside[2] = node("parent")
        var emptyBytes = original.subtree
        emptyBytes[3] = Node(id: "second", children: [], nativeValue: Data())
        for subtree in [Array(original.subtree.dropLast()), original.subtree + [node("foreign")],
                        reordered, repeated, cycle, parentInside, emptyBytes] {
            XCTAssertThrowsError(try Intent(expected: replacing(original, subtree: subtree)))
        }
        XCTAssertThrowsError(try Intent(expected: replacing(original, neighbor: original.subtree[2])))
        XCTAssertThrowsError(try Intent(expected: replacing(original, space: "")))
        XCTAssertThrowsError(try Intent(expected: replacing(original, object: "foreign")))
        for level in [0, 5] { XCTAssertThrowsError(try Intent(expected: replacing(original, level: level))) }
    }

    func testAmbiguousEquivalentNativeKeysAreRefusedBeforeTargetSelection() throws {
        let original = fixture()
        var path = original.path
        path[1] = node("parent", children: ["é", "e\u{0301}", "heading"])
        XCTAssertThrowsError(try Intent(expected: replacing(original, path: path, neighbor: node("e\u{0301}"))))
        path = original.path
        path[1] = node("parent", children: ["previous", "heading", "heading"])
        XCTAssertThrowsError(try Intent(expected: replacing(original, path: path)))
        var subtree = original.subtree
        subtree[0] = node("heading", children: ["é", "e\u{0301}"])
        path = original.path
        path[2] = subtree[0]
        XCTAssertThrowsError(try Intent(expected: replacing(original, path: path,
            subtree: [subtree[0], node("é"), node("e\u{0301}")])))

        let exact = fixture(heading: "é")
        let intent = try Intent(expected: exact)
        XCTAssertThrowsError(try intent.command(current: fixture(heading: "e\u{0301}")))
    }

    func testCapturedValueRemainsImmutableAndCannotRepeatAfterActualReorder() throws {
        var path = fixture().path
        var subtree = fixture().subtree
        let original = replacing(fixture(), path: path, subtree: subtree)
        let intent = try Intent(expected: original)
        path[1] = node("parent", children: ["heading", "previous", "following-paragraph", "next-heading"])
        subtree[2] = node("deep", raw: "changed")
        XCTAssertEqual(intent.expected.path[1].children, ["previous", "heading", "following-paragraph", "next-heading"])
        XCTAssertEqual(intent.expected.subtree[2].nativeValue, node("deep").nativeValue)
        XCTAssertEqual(try intent.command(current: original).placement, .before)
        XCTAssertThrowsError(try intent.command(current: replacing(original, path: path)))
        XCTAssertThrowsError(try intent.command(current: replacing(original, subtree: subtree)))
    }

    func testReparentedHeadingAndAncestorValueChangesRejectPriorMenu() throws {
        let original = fixture()
        let intent = try Intent(expected: original)
        let moved = fixture(parent: "replacement-parent")
        XCTAssertThrowsError(try intent.command(current: moved))
        for index in 0..<original.path.count - 1 {
            var path = original.path
            let old = path[index]
            path[index] = Node(id: old.id, children: old.children,
                nativeValue: old.nativeValue + Data([9]), configurationParentID: "changed-owner")
            XCTAssertThrowsError(try intent.command(current: replacing(original, path: path)))
        }
        var invalidPath = original.path
        invalidPath[0] = node("document", children: ["foreign"])
        XCTAssertThrowsError(try Intent(expected: replacing(original, path: invalidPath)))
    }

    func test4096NestedNativeBlocksKeepExactOneMoveAndOrderedWitness() throws {
        let count = 4096
        let heading = node("heading", children: ["nested-0"])
        let nested = (0..<count).map { index in
            node("nested-\(index)", children: index + 1 < count ? ["nested-\(index + 1)"] : [],
                raw: "עיון e\u{0301} \(index)")
        }
        let original = Snapshot(spaceID: "space", objectID: "document", generation: generation, headingLevel: 2,
            direction: .down, path: [
                node("document", children: ["heading", "following-paragraph"]), heading
            ], subtree: [heading] + nested, neighbor: node("following-paragraph"))
        let intent = try Intent(expected: original)
        let command = try intent.command(current: original)
        XCTAssertEqual(command.blockID, "heading")
        XCTAssertEqual(command.targetID, "following-paragraph")
        XCTAssertEqual(command.placement, .after)
        XCTAssertEqual(original.subtree.count, 4097)
        XCTAssertEqual(original.subtree.dropFirst().map(\.id), (0..<count).map { "nested-\($0)" })
        var changed = original.subtree
        changed[4096] = node("nested-4095", raw: "late descendant change")
        XCTAssertThrowsError(try intent.command(current: replacing(original, subtree: changed)))
        XCTAssertEqual(original.subtree[4096].nativeValue, nested[4095].nativeValue)
    }

    private func node(_ id: String, children: [String] = [], raw: String? = nil) -> Node {
        Node(id: id, children: children, nativeValue: Data((raw ?? "native:\(id)").utf8))
    }

    private func fixture(direction: Intent.Direction = .up, level: Int = 2,
                         space: String = "space", object: String = "document",
                         parent: String = "parent", heading: String = "heading",
                         neighbor: String = "previous") -> Snapshot {
        let selected = node(heading, children: ["first", "second"])
        return Snapshot(spaceID: space, objectID: object, generation: generation, headingLevel: level,
            direction: direction, path: [
                node(object, children: [parent]),
                node(parent, children: [neighbor, heading, "following-paragraph", "next-heading"]), selected
            ], subtree: [selected, node("first", children: ["deep"]), node("deep"), node("second")],
            neighbor: node(direction == .up ? neighbor : "following-paragraph"))
    }

    private func replacing(_ value: Snapshot, space: String? = nil, object: String? = nil,
                           generation: UUID? = nil, level: Int? = nil, direction: Intent.Direction? = nil,
                           path: [Node]? = nil, subtree: [Node]? = nil, neighbor: Node? = nil) -> Snapshot {
        Snapshot(spaceID: space ?? value.spaceID, objectID: object ?? value.objectID,
            generation: generation ?? value.generation, headingLevel: level ?? value.headingLevel,
            direction: direction ?? value.direction, path: path ?? value.path,
            subtree: subtree ?? value.subtree, neighbor: neighbor ?? value.neighbor)
    }
}
