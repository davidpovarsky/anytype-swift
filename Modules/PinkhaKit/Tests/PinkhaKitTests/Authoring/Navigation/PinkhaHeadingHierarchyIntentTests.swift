import Foundation
import XCTest
@testable import PinkhaKit

/// These are temporary intent/state tests. Opaque native-value bytes below are
/// witnesses, not protobuf decoding, editor dispatch, saved ACK or Undo proof.
final class PinkhaHeadingHierarchyIntentTests: XCTestCase {
    private typealias Intent = PinkhaHeadingHierarchyIntent
    private typealias Node = Intent.Node
    private let generation = UUID(uuidString: "5BB02A21-50FC-4091-BAE6-340BF3E84166")!

    func testEveryHeadingLevelPairUsesOneOriginalSubtreePlacement() throws {
        for selectedLevel in 1...4 {
            for targetLevel in 1...4 {
                for operation in Intent.Operation.allCases {
                    let value = snapshot(operation: operation, level: selectedLevel, targetLevel: targetLevel)
                    var request = try Intent.Request(expected: value)
                    let command = try request.consume(current: value)
                    XCTAssertEqual(command.blockID, "heading")
                    XCTAssertEqual(command.targetID, operation == .nestUnderPreviousHeading ? "previous" : "parent")
                    XCTAssertEqual(command.placement, operation == .nestUnderPreviousHeading ? .lastChild : .after)
                    XCTAssertEqual(request.phase, .consumed)
                    XCTAssertEqual(request.expected.headingLevel, selectedLevel)
                    XCTAssertEqual(request.expected.targetHeadingLevel, targetLevel)
                    XCTAssertEqual(request.expected.subtree.map(\.id), ["heading", "child", "grandchild"])
                    XCTAssertFalse(request.expected.subtree.contains { $0.id == "following-paragraph" })
                }
            }
        }
    }

    func testOnlyImmediatePreviousHeadingOrActualNonRootParentCanBeTargeted() throws {
        let value = snapshot()
        var firstPath = value.path
        firstPath[1] = node("parent", children: ["heading", "previous", "following-paragraph"])
        XCTAssertThrowsError(try Intent.Request(expected: replacing(value, path: firstPath)))
        XCTAssertThrowsError(try Intent.Request(expected: replacing(value, target: node("following-paragraph"))))
        XCTAssertThrowsError(try Intent.Request(expected: replacing(value, targetLevel: 0)))
        XCTAssertThrowsError(try Intent.Request(expected: replacing(value, level: 5)))
        let root = node("document", children: ["heading"])
        let heading = node("heading", children: ["child"])
        let topLevel = replacing(snapshot(operation: .moveOutAfterParent),
            path: [root, heading], target: root)
        XCTAssertThrowsError(try Intent.Request(expected: topLevel))
        let out = snapshot(operation: .moveOutAfterParent)
        XCTAssertThrowsError(try Intent.Request(expected: replacing(out, target: value.target)))
        XCTAssertEqual(try Intent.Request(expected: out).proposedCommand.targetID, "parent")
    }

    func testAdmissionIsOneUseAndEveryStaleRefusalBurnsTheRetainedRequest() throws {
        let value = snapshot()
        var accepted = try Intent.Request(expected: value)
        _ = try accepted.consume(current: value)
        XCTAssertThrowsError(try accepted.consume(current: value))
        XCTAssertEqual(accepted.phase, .consumed)

        var stale = try Intent.Request(expected: value)
        XCTAssertThrowsError(try stale.consume(current: replacing(value, generation: UUID())))
        XCTAssertEqual(stale.phase, .retired)
        XCTAssertThrowsError(try stale.consume(current: value))

        var cancelled = try Intent.Request(expected: value)
        cancelled.retire()
        XCTAssertThrowsError(try cancelled.consume(current: value))
        XCTAssertEqual(cancelled.phase, .retired)
        let replacement = try Intent.Request(expected: value)
        XCTAssertNotEqual(replacement.id, cancelled.id)
        XCTAssertEqual(replacement.phase, .pending)
    }

    func testExactScopeBytesGenerationOperationAndLevelsFenceCurrentAdmission() throws {
        let value = snapshot(spaceID: "é")
        let changes = [
            replacing(value, spaceID: "e\u{0301}"),
            replacing(value, objectID: "Document"),
            replacing(value, generation: UUID()),
            replacing(value, level: 3),
            replacing(value, operation: .moveOutAfterParent),
            replacing(value, targetLevel: 1)
        ]
        for current in changes {
            XCTAssertNotEqual(current, value)
            var request = try Intent.Request(expected: value)
            XCTAssertThrowsError(try request.consume(current: current))
            XCTAssertEqual(request.phase, .retired)
        }
        let nfd = snapshot(spaceID: "e\u{0301}")
        XCTAssertEqual(value.spaceID, nfd.spaceID) // Swift canonical equality.
        XCTAssertNotEqual(value, nfd) // Actual ownership bytes stay distinct.
    }

    func testEveryNativePayloadAndSeparateConfigurationFieldRemainsBound() throws {
        let value = snapshot()
        let original = value.subtree[2]
        let mutations = [
            node(original.id, native: Data([0xA0, 0x06, 0x02])),
            node(original.id, background: "different"),
            node(original.id, parentID: "é"),
            node(original.id, configurationBackground: "different"),
            node(original.id, children: ["new-child"])
        ]
        for changed in mutations {
            var subtree = value.subtree
            subtree[2] = changed
            var request = try Intent.Request(expected: value)
            XCTAssertThrowsError(try request.consume(current: replacing(value, subtree: subtree)))
        }
        for index in value.path.indices {
            var path = value.path
            let old = path[index]
            path[index] = node(old.id, children: old.children, native: old.nativeValue + Data([0]))
            var request = try Intent.Request(expected: value)
            XCTAssertThrowsError(try request.consume(current: replacing(value, path: path)))
        }
        let targetChanges = [
            node("previous", children: ["previous-child"], native: Data([0xA0, 0x06, 0x03])),
            node("previous", children: ["previous-child"], background: "changed"),
            node("previous", children: ["previous-child"], parentID: "e\u{0301}"),
            node("previous", children: ["previous-child"], configurationBackground: "changed")
        ]
        for target in targetChanges {
            var request = try Intent.Request(expected: value)
            XCTAssertThrowsError(try request.consume(current: replacing(value, target: target)))
        }
    }

    func testSiblingTargetChildrenAndSubtreeOrderCannotBeReusedAfterChange() throws {
        let value = snapshot()
        var reorderedPath = value.path
        reorderedPath[1] = node("parent", children: ["previous", "following-paragraph", "heading"])
        let changedTarget = node("previous", children: ["new-child", "previous-child"])
        let reorderedSubtree = [value.subtree[0], value.subtree[2], value.subtree[1]]
        let currents = [
            replacing(value, path: reorderedPath),
            replacing(value, target: changedTarget),
            replacing(value, subtree: reorderedSubtree),
            replacing(value, target: node("previous", children: ["previous-child"], parentID: "new-parent"))
        ]
        for current in currents {
            var request = try Intent.Request(expected: value)
            XCTAssertThrowsError(try request.consume(current: current))
        }
        let out = snapshot(operation: .moveOutAfterParent)
        var otherGrandparent = out.path
        otherGrandparent[0] = node("document", children: ["other-parent", "parent"])
        var request = try Intent.Request(expected: out)
        XCTAssertThrowsError(try request.consume(current: replacing(out, path: otherGrandparent)))
    }

    func testMalformedTreesCyclesMissingLinksAndEquivalentKeyAliasesRefuse() throws {
        let value = snapshot()
        var missingPath = value.path
        missingPath[0] = node("document", children: [])
        var ancestorCycle = value.path
        ancestorCycle[1] = node("parent", children: ["previous", "heading", "document"])
        var aliasSiblings = value.path
        aliasSiblings[1] = node("parent", children: ["previous", "heading", "é", "e\u{0301}"])
        let invalid = [
            replacing(value, path: missingPath),
            replacing(value, path: ancestorCycle),
            replacing(value, path: aliasSiblings),
            replacing(value, subtree: Array(value.subtree.dropLast())),
            replacing(value, subtree: value.subtree + [node("extra")]),
            replacing(value, subtree: [value.subtree[0], node("child", children: ["heading"]), value.subtree[2]]),
            replacing(value, target: node("previous", children: ["grandchild"])),
            replacing(value, target: node("previous", children: ["document"])),
            replacing(value, target: node("previous", children: ["é", "e\u{0301}"])),
            replacing(value, target: node("previous", native: Data())),
            replacing(value, spaceID: "")
        ]
        for invalidSnapshot in invalid {
            XCTAssertThrowsError(try Intent.Request(expected: invalidSnapshot))
        }
        let duplicate = node("heading", children: ["child", "child"])
        var path = value.path; path[2] = duplicate
        XCTAssertThrowsError(try Intent.Request(expected: replacing(value, path: path,
            subtree: [duplicate, value.subtree[1], value.subtree[2]])))
    }

    func testActualParentPayloadMustEqualItsPathWitnessWhenMovingOut() throws {
        let value = snapshot(operation: .moveOutAfterParent)
        XCTAssertEqual(value.target, value.path[1])
        let impostor = node("parent", children: value.target.children,
            native: value.target.nativeValue + Data([0xA0, 0x06, 0x01]))
        XCTAssertThrowsError(try Intent.Request(expected: replacing(value, target: impostor)))
        let differentOrder = node("parent", children: ["heading", "previous", "following-paragraph"])
        XCTAssertThrowsError(try Intent.Request(expected: replacing(value, target: differentOrder)))
        var request = try Intent.Request(expected: value)
        let command = try request.consume(current: value)
        XCTAssertEqual(command.targetID, value.path[value.path.count - 2].id)
        XCTAssertEqual(command.placement, .after)
        XCTAssertEqual(value.path[0].children, ["parent", "outside-paragraph"])
    }

    func testRetainedSnapshotIsImmutableAndReplacementCannotRearmOldIntent() throws {
        var path = snapshot().path
        var subtree = snapshot().subtree
        let oldValue = snapshot(path: path, subtree: subtree)
        var old = try Intent.Request(expected: oldValue)
        path[1] = node("parent", children: ["heading", "previous"])
        subtree[2] = node("grandchild", native: Data([9]))
        XCTAssertEqual(old.expected, oldValue)
        XCTAssertNotEqual(old.expected.path, path)
        XCTAssertNotEqual(old.expected.subtree, subtree)
        old.retire()
        let replacementValue = replacing(oldValue, generation: UUID())
        var replacement = try Intent.Request(expected: replacementValue)
        XCTAssertThrowsError(try old.consume(current: oldValue))
        XCTAssertEqual(replacement.phase, .pending)
        _ = try replacement.consume(current: replacementValue)
        XCTAssertEqual(replacement.phase, .consumed)
        XCTAssertThrowsError(try replacement.consume(current: oldValue))
    }

    func test4096NativeDescendantsAndDeepParentPathRemainIterativeAndExact() throws {
        let value = snapshot()
        let ids = (0..<4096).map { $0 == 0 ? "heading" : "nested-\($0)" }
        let subtree = ids.enumerated().map { index, id in
            node(id, children: index + 1 < ids.count ? [ids[index + 1]] : [])
        }
        var path = value.path; path[2] = subtree[0]
        let large = replacing(value, path: path, subtree: subtree)
        var request = try Intent.Request(expected: large)
        XCTAssertEqual(try request.consume(current: large).placement, .lastChild)
        XCTAssertEqual(request.expected.subtree.count, 4096)
        var changed = subtree
        changed[4095] = node(ids[4095], native: Data([0xA0, 0x06, 0x01]))
        var fresh = try Intent.Request(expected: large)
        XCTAssertThrowsError(try fresh.consume(current: replacing(large, subtree: changed)))

        let deepIDs = ["document"] + (1..<4095).map { "ancestor-\($0)" } + ["heading"]
        let deep = deepIDs.enumerated().map { index, id in
            node(id, children: index + 1 < deepIDs.count ? [deepIDs[index + 1]] : [])
        }
        let out = replacing(snapshot(operation: .moveOutAfterParent),
            path: deep, subtree: [try XCTUnwrap(deep.last)], target: deep[deep.count - 2])
        var deepRequest = try Intent.Request(expected: out)
        let command = try deepRequest.consume(current: out)
        XCTAssertEqual(command.targetID, "ancestor-4094")
        XCTAssertEqual(command.placement, .after)
    }

    private func node(_ id: String, children: [String] = [], native: Data? = nil,
                      background: String? = nil, parentID: String? = nil,
                      configurationBackground: String? = nil) -> Node {
        Node(id: id, children: children, nativeValue: native ?? Data(("native:" + id).utf8),
            background: background, configurationParentID: parentID,
            configurationBackground: configurationBackground)
    }

    private func snapshot(operation: Intent.Operation = .nestUnderPreviousHeading,
                          spaceID: String = "space", level: Int = 2, targetLevel: Int = 3,
                          path: [Node]? = nil, subtree: [Node]? = nil) -> Intent.Snapshot {
        let root = node("document", children: ["parent", "outside-paragraph"])
        let parent = node("parent", children: ["previous", "heading", "following-paragraph"])
        let heading = node("heading", children: ["child"])
        return Intent.Snapshot(spaceID: spaceID, objectID: "document", generation: generation,
            headingLevel: level, operation: operation, path: path ?? [root, parent, heading],
            subtree: subtree ?? [heading, node("child", children: ["grandchild"]), node("grandchild")],
            target: operation == .nestUnderPreviousHeading
                ? node("previous", children: ["previous-child"]) : parent,
            targetHeadingLevel: targetLevel)
    }

    private func replacing(_ source: Intent.Snapshot, spaceID: String? = nil, objectID: String? = nil,
                           generation: UUID? = nil, level: Int? = nil, operation: Intent.Operation? = nil,
                           path: [Node]? = nil, subtree: [Node]? = nil, target: Node? = nil,
                           targetLevel: Int? = nil) -> Intent.Snapshot {
        .init(spaceID: spaceID ?? source.spaceID, objectID: objectID ?? source.objectID,
            generation: generation ?? source.generation, headingLevel: level ?? source.headingLevel,
            operation: operation ?? source.operation, path: path ?? source.path,
            subtree: subtree ?? source.subtree, target: target ?? source.target,
            targetHeadingLevel: targetLevel ?? source.targetHeadingLevel)
    }
}
