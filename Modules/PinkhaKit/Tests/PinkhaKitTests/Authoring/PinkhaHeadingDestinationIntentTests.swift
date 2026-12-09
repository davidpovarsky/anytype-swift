import Foundation
import XCTest
@testable import PinkhaKit

/// Temporary original Node witnesses only. App fixtures separately exercise the
/// real native converter; these tests confer no editor/owner/save/Undo authority.
final class PinkhaHeadingDestinationIntentTests: XCTestCase {
    private typealias Intent = PinkhaHeadingDestinationIntent
    private typealias Node = PinkhaHeadingMoveIntent.Node
    private let generation = UUID(uuidString: "B92AB863-0842-4679-A8B6-319CEB8B4285")!

    func testAllThreePlacementsUseAnExplicitNonAdjacentNativeHeading() throws {
        for placement in Intent.Placement.allCases {
            let value = fixture(placement: placement)
            var request = try Intent.Request(expected: value)
            let command = try request.consume(current: value)
            XCTAssertEqual(command.blockID, "heading")
            XCTAssertEqual(command.targetID, "target")
            XCTAssertEqual(command.placement, placement)
            XCTAssertEqual(value.path.map(\.id), ["document", "source-parent", "heading"])
            XCTAssertEqual(value.subtree.map(\.id), ["heading", "child", "deep"])
            XCTAssertEqual(value.targetPath.map(\.id), ["document", "target-parent", "target"])
            XCTAssertFalse(value.subtree.contains { $0.id == "following-paragraph" })
            XCTAssertEqual(request.phase, .consumed)
        }
    }

    func testSiblingAndAncestorDestinationsUseTheirActualParentsAndOrder() throws {
        let sibling = fixture(targetID: "later-heading", placement: .before)
        var siblingRequest = try Intent.Request(expected: sibling)
        XCTAssertEqual(try siblingRequest.consume(current: sibling).targetID, "later-heading")
        XCTAssertEqual(sibling.path[1].children,
                       ["before", "heading", "following-paragraph", "later-heading"])

        // Moving before/after an ancestor is a valid move outside that parent.
        // Moving to its end is valid when the selected heading is not last.
        for placement in Intent.Placement.allCases {
            let ancestor = fixture(targetID: "source-parent", placement: placement)
            var request = try Intent.Request(expected: ancestor)
            let command = try request.consume(current: ancestor)
            XCTAssertEqual(command.targetID, "source-parent")
            XCTAssertEqual(command.placement, placement)
            XCTAssertEqual(ancestor.targetPath.map(\.id), ["document", "source-parent"])
        }
    }

    func testActualAlreadySatisfiedPlacementsRefuseAsNoChange() throws {
        let noChanges = [
            fixture(targetID: "later-heading", placement: .before,
                    sourceOrder: ["before", "heading", "later-heading", "following-paragraph"]),
            fixture(targetID: "before", placement: .after),
            fixture(targetID: "source-parent", placement: .lastChild,
                    sourceOrder: ["before", "following-paragraph", "later-heading", "heading"])
        ]
        for value in noChanges {
            XCTAssertThrowsError(try Intent.Request(expected: value)) { error in
                XCTAssertEqual(error as? Intent.Failure, .noChange)
            }
        }
        // The same target with a genuinely different order remains available.
        _ = try Intent.Request(expected: fixture(targetID: "before", placement: .before))
        _ = try Intent.Request(expected: fixture(targetID: "later-heading", placement: .after,
            sourceOrder: ["before", "heading", "later-heading", "following-paragraph"]))
    }

    func testSelfDescendantsDocumentRootAndMissingEdgesAreRejected() throws {
        for target in ["heading", "child", "deep"] {
            XCTAssertThrowsError(try Intent.Request(expected: fixture(targetID: target)))
        }
        let original = fixture()
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            targetPath: [original.path[0]])))
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            targetPath: [original.path[0], try XCTUnwrap(original.targetPath.last)])))
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            path: [original.path[0], try XCTUnwrap(original.path.last)])))
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            subtree: Array(original.subtree.dropLast()))))
    }

    func testCyclesAmbiguousKeysAndConflictingNativeParentsAreRejected() throws {
        let original = fixture()
        let cyclicRoot = node("document", children: ["source-parent", "target-parent", "document"])
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            path: [cyclicRoot] + Array(original.path.dropFirst()),
            targetPath: [cyclicRoot] + Array(original.targetPath.dropFirst()))))

        let ambiguousRoot = node("document",
            children: ["source-parent", "target-parent", "é", "e\u{0301}"])
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            path: [ambiguousRoot] + Array(original.path.dropFirst()),
            targetPath: [ambiguousRoot] + Array(original.targetPath.dropFirst()))))

        let secondParent = node("target", children: ["heading"])
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            targetPath: Array(original.targetPath.dropLast()) + [secondParent])))

        let repeatedPath = original.path + [original.path[1], original.path[2]]
        XCTAssertThrowsError(try Intent.Request(expected: copy(original, path: repeatedPath)))
        let badSubtree = [original.subtree[0], original.subtree[2], original.subtree[1]]
        XCTAssertThrowsError(try Intent.Request(expected: copy(original, subtree: badSubtree)))

        let empty = node("heading", children: ["child"], nativeValue: Data())
        XCTAssertThrowsError(try Intent.Request(expected: copy(original,
            path: Array(original.path.dropLast()) + [empty],
            subtree: [empty] + Array(original.subtree.dropFirst()))))
    }

    func testCompleteNativeAndOptionalConfigurationValuesInvalidateTheRequest() throws {
        let original = fixture()
        let all = originalNodes()
        for id in ["document", "source-parent", "heading", "child", "deep", "target-parent", "target"] {
            let old = try XCTUnwrap(all[id])
            let changes = [
                Node(id: old.id, children: old.children, nativeValue: old.nativeValue + Data([0xff]),
                     background: old.background, configurationParentID: old.configurationParentID,
                     configurationBackground: old.configurationBackground),
                Node(id: old.id, children: old.children, nativeValue: old.nativeValue,
                     background: "", configurationParentID: old.configurationParentID,
                     configurationBackground: old.configurationBackground),
                Node(id: old.id, children: old.children, nativeValue: old.nativeValue,
                     background: old.background, configurationParentID: "",
                     configurationBackground: old.configurationBackground),
                Node(id: old.id, children: old.children, nativeValue: old.nativeValue,
                     background: old.background, configurationParentID: old.configurationParentID,
                     configurationBackground: "gray")
            ]
            for changed in changes {
                let current = fixture(overrides: [id: changed])
                XCTAssertNotEqual(original, current)
                var request = try Intent.Request(expected: original)
                XCTAssertThrowsError(try request.consume(current: current))
                XCTAssertEqual(request.phase, .retired)
                XCTAssertThrowsError(try request.consume(current: original))
            }
        }
    }

    func testNativeSiblingAndTargetChildOrderChangesInvalidateTheRequest() throws {
        let original = fixture()
        let changes = [
            fixture(sourceOrder: ["heading", "before", "following-paragraph", "later-heading"]),
            fixture(targetOrder: ["target-after", "target", "target-before"]),
            fixture(overrides: ["target": node("target", children: ["target-child-2", "target-child-1"])])
        ]
        for current in changes {
            // These are independently valid current native shapes.
            _ = try Intent.Request(expected: current)
            var request = try Intent.Request(expected: original)
            XCTAssertThrowsError(try request.consume(current: current))
            XCTAssertEqual(request.phase, .retired)
        }
        let targetChildren = try XCTUnwrap(original.targetPath.last).children
        XCTAssertEqual(targetChildren, ["target-child-1", "target-child-2"])
    }

    func testScopeGenerationLevelsPlacementAndRawIdentifierSpellingRemainExact() throws {
        let original = copy(fixture(), spaceID: "é")
        let changes = [
            copy(original, spaceID: "e\u{0301}"),
            copy(original, objectID: "different-document"),
            copy(original, generation: UUID()),
            copy(original, headingLevel: 4),
            copy(original, targetHeadingLevel: 4),
            copy(original, placement: .after)
        ]
        XCTAssertEqual(original.spaceID, changes[0].spaceID)
        XCTAssertFalse(original.spaceID.utf8.elementsEqual(changes[0].spaceID.utf8))
        for current in changes {
            var request = try Intent.Request(expected: original)
            XCTAssertThrowsError(try request.consume(current: current))
            XCTAssertEqual(request.phase, .retired)
        }
        for invalid in [
            copy(original, spaceID: ""),
            copy(original, headingLevel: 0),
            copy(original, targetHeadingLevel: 5)
        ] {
            XCTAssertThrowsError(try Intent.Request(expected: invalid))
        }
    }

    func testSuccessRefusalAndExplicitRetirementNeverRearmTheSameRequest() throws {
        let original = fixture()
        var success = try Intent.Request(expected: original)
        _ = try success.consume(current: original)
        XCTAssertThrowsError(try success.consume(current: original))
        XCTAssertEqual(success.phase, .consumed)

        var refused = try Intent.Request(expected: original)
        XCTAssertThrowsError(try refused.consume(current: copy(original, generation: UUID())))
        XCTAssertEqual(refused.phase, .retired)
        XCTAssertThrowsError(try refused.consume(current: original))

        var cancelled = try Intent.Request(expected: original)
        cancelled.retire()
        XCTAssertThrowsError(try cancelled.consume(current: original))
        let replacement = try Intent.Request(expected: original)
        XCTAssertNotEqual(replacement.id, cancelled.id)
        XCTAssertEqual(replacement.phase, .pending)
    }

    func testLargeOriginalShapedPathsAndSubtreesAreIterativeAndFullyWitnessed() throws {
        let count = 4_096
        let root = node("document", children: ["p0", "target-parent"])
        var path = [root]
        for index in 0..<count {
            path.append(node("p\(index)", children: [index + 1 < count ? "p\(index + 1)" : "heading"]))
        }
        let selected = node("heading", children: ["d0"])
        path.append(selected)
        var subtree = [selected]
        for index in 0..<count {
            subtree.append(node("d\(index)", children: index + 1 < count ? ["d\(index + 1)"] : []))
        }
        let targetPath = [root, node("target-parent", children: ["target"]), node("target")]
        let value = Intent.Snapshot(spaceID: "space", objectID: "document", generation: generation,
            headingLevel: 2, targetHeadingLevel: 3, placement: .lastChild,
            path: path, subtree: subtree, targetPath: targetPath)
        var request = try Intent.Request(expected: value)
        XCTAssertEqual(try request.consume(current: value).targetID, "target")
        XCTAssertEqual(path.count, count + 2)
        XCTAssertEqual(subtree.count, count + 1)
        var changed = subtree
        changed[count] = node("d\(count - 1)", nativeValue: Data("changed deepest payload".utf8))
        var stale = try Intent.Request(expected: value)
        XCTAssertThrowsError(try stale.consume(current: copy(value, subtree: changed)))
        XCTAssertEqual(stale.phase, .retired)
    }

    private func fixture(targetID: String = "target", placement: Intent.Placement = .before,
                         sourceOrder: [String] = ["before", "heading", "following-paragraph", "later-heading"],
                         targetOrder: [String] = ["target-before", "target", "target-after"],
                         overrides: [String: Node] = [:]) -> Intent.Snapshot {
        var nodes = originalNodes(sourceOrder: sourceOrder, targetOrder: targetOrder)
        for (id, value) in overrides { nodes[id] = value }
        let selectedPath = ["document", "source-parent", "heading"].map { nodes[$0]! }
        let targetIDs: [String]
        switch targetID {
        case "source-parent": targetIDs = ["document", "source-parent"]
        case "before", "following-paragraph", "later-heading":
            targetIDs = ["document", "source-parent", targetID]
        case "heading": targetIDs = ["document", "source-parent", "heading"]
        case "child": targetIDs = ["document", "source-parent", "heading", "child"]
        case "deep": targetIDs = ["document", "source-parent", "heading", "child", "deep"]
        default: targetIDs = ["document", "target-parent", targetID]
        }
        return Intent.Snapshot(spaceID: "space", objectID: "document", generation: generation,
            headingLevel: 2, targetHeadingLevel: 3, placement: placement, path: selectedPath,
            subtree: ["heading", "child", "deep"].map { nodes[$0]! },
            targetPath: targetIDs.map { nodes[$0]! })
    }

    private func originalNodes(
        sourceOrder: [String] = ["before", "heading", "following-paragraph", "later-heading"],
        targetOrder: [String] = ["target-before", "target", "target-after"]
    ) -> [String: Node] {
        let values = [
            node("document", children: ["source-parent", "target-parent", "tail"]),
            node("source-parent", children: sourceOrder),
            node("before"), node("following-paragraph"), node("later-heading"),
            node("heading", children: ["child"]), node("child", children: ["deep"]), node("deep"),
            node("target-parent", children: targetOrder), node("target-before"), node("target-after"),
            node("target", children: ["target-child-1", "target-child-2"]),
            node("target-child-1"), node("target-child-2"), node("tail")
        ]
        return Dictionary(uniqueKeysWithValues: values.map { ($0.id, $0) })
    }

    private func node(_ id: String, children: [String] = [], nativeValue: Data? = nil) -> Node {
        .init(id: id, children: children, nativeValue: nativeValue ?? Data("native:\(id)".utf8))
    }

    private func copy(_ value: Intent.Snapshot, spaceID: String? = nil, objectID: String? = nil,
                      generation: UUID? = nil, headingLevel: Int? = nil, targetHeadingLevel: Int? = nil,
                      placement: Intent.Placement? = nil, path: [Node]? = nil,
                      subtree: [Node]? = nil, targetPath: [Node]? = nil) -> Intent.Snapshot {
        .init(spaceID: spaceID ?? value.spaceID, objectID: objectID ?? value.objectID,
              generation: generation ?? value.generation, headingLevel: headingLevel ?? value.headingLevel,
              targetHeadingLevel: targetHeadingLevel ?? value.targetHeadingLevel,
              placement: placement ?? value.placement, path: path ?? value.path,
              subtree: subtree ?? value.subtree, targetPath: targetPath ?? value.targetPath)
    }
}
