import Foundation
import XCTest
@testable import PinkhaKit

/// Core intent/retirement coverage only. Opaque native bytes are witnesses,
/// not a protobuf substitute or execution of the original captured command.
final class PinkhaHeadingParagraphInsertionTests: XCTestCase {
    private typealias Insertion = PinkhaHeadingParagraphInsertion
    private typealias Node = Insertion.Node
    private let generation = UUID(uuidString: "486E8F01-3E01-472B-8211-BC7A93D05B0C")!

    func testAllFourHeadingLevelsReturnOnlyTheExistingTargetAtEachSiblingPosition() throws {
        for level in 1...4 {
            for siblings in [["heading"], ["previous", "heading"], ["heading", "following"],
                             ["previous", "heading", "following", "next-heading"]] {
                let source = snapshot(level: level, path: [
                    node("document", children: ["parent"]),
                    node("parent", children: siblings),
                    node("heading", children: ["nested-child", "nested-heading"])
                ])
                var request = try Insertion.Request(expected: source)
                XCTAssertEqual(try request.consume(current: source), "heading")
                XCTAssertEqual(request.phase, .consumed)
                XCTAssertEqual(request.expected.path.count, 3)
                XCTAssertEqual(request.expected.path[2].children, ["nested-child", "nested-heading"])
            }
        }
    }

    func testChangedScopeOrPublicationGenerationRetiresRatherThanRetargets() throws {
        let source = snapshot(space: "spacé")
        let changed = [
            snapshot(space: "space\u{0301}"),
            snapshot(space: "another-space"),
            snapshot(space: "spacé", object: "another-document"),
            snapshot(space: "spacé", generation: UUID())
        ]
        for current in changed {
            var request = try Insertion.Request(expected: source)
            XCTAssertThrowsError(try request.consume(current: current))
            XCTAssertEqual(request.phase, .retired)
            XCTAssertThrowsError(try request.consume(current: source))
        }
    }

    func testEverySelectedPathNativePayloadAndConfigurationFieldIsBound() throws {
        let source = snapshot()
        for index in source.path.indices {
            let old = source.path[index]
            let changes = [
                Node(id: old.id, children: old.children, nativeValue: Data([0, 1, 2, 3])),
                Node(id: old.id, children: old.children, nativeValue: old.nativeValue, background: "red"),
                Node(id: old.id, children: old.children, nativeValue: old.nativeValue, configurationParentID: "new"),
                Node(id: old.id, children: old.children, nativeValue: old.nativeValue, configurationBackground: "blue")
            ]
            for change in changes {
                var path = source.path
                path[index] = change
                var request = try Insertion.Request(expected: source)
                XCTAssertThrowsError(try request.consume(current: snapshot(path: path)))
            }
        }
    }

    func testParentSiblingOrderNewSiblingAndHeadingChildOrderInvalidateReview() throws {
        let source = snapshot()
        let changedPaths = [
            [source.path[0], node("parent", children: ["heading", "previous", "following"]), source.path[2]],
            [source.path[0], node("parent", children: ["previous", "heading", "new-paragraph", "following"]), source.path[2]],
            [source.path[0], source.path[1], node("heading", children: ["child-b", "child-a"])],
            [node("document", children: ["another-parent"]),
             node("another-parent", children: ["previous", "heading", "following"]), source.path[2]]
        ]
        for path in changedPaths {
            var request = try Insertion.Request(expected: source)
            XCTAssertThrowsError(try request.consume(current: snapshot(path: path)))
            XCTAssertEqual(request.phase, .retired)
        }
    }

    func testCapturedValueDoesNotChangeWhenCallerReplacesItsSourceArray() throws {
        var path = defaultPath()
        let source = snapshot(path: path)
        var request = try Insertion.Request(expected: source)
        path[2] = node("other-heading")
        XCTAssertEqual(request.expected.path[2].id, "heading")
        XCTAssertEqual(try request.consume(current: source), "heading")
        XCTAssertNotEqual(request.expected.path, path)
    }

    func testMalformedPathCyclesMissingLinksAndAmbiguousNativeKeysAreRefused() {
        let source = snapshot()
        let invalid = [
            snapshot(space: ""), snapshot(object: ""), snapshot(level: 0), snapshot(level: 5),
            snapshot(path: []), snapshot(path: [node("document")]),
            snapshot(path: [node("foreign", children: ["heading"]), node("heading")]),
            snapshot(path: [node("document", children: ["absent"]), node("heading")]),
            snapshot(path: [node("document", children: ["heading", "heading"]), node("heading")]),
            snapshot(path: [node("document", children: ["heading"]), node("heading", children: ["document"])]),
            snapshot(path: [node("document", children: ["é", "e\u{0301}"]), node("é")]),
            snapshot(path: [node("document", children: ["é"]), node("e\u{0301}")]),
            snapshot(path: [source.path[0], source.path[1],
                Node(id: "heading", children: [], nativeValue: Data())]),
            snapshot(path: [node("document", children: ["heading", ""]), node("heading")])
        ]
        for value in invalid { XCTAssertThrowsError(try Insertion.Request(expected: value)) }
    }

    func testConsumedRequestCannotDispatchTwiceAndRetirementNeverRearmsIt() throws {
        let source = snapshot()
        var request = try Insertion.Request(expected: source)
        let id = request.id
        XCTAssertEqual(try request.consume(current: source), "heading")
        XCTAssertThrowsError(try request.consume(current: source))
        request.retire()
        XCTAssertThrowsError(try request.consume(current: source))
        XCTAssertEqual(request.id, id)
        XCTAssertEqual(request.phase, .retired)
    }

    func testCancelledAndReplacedReviewsKeepDistinctOneUseRequests() throws {
        let source = snapshot()
        var old = try Insertion.Request(expected: source)
        old.retire()
        var replacement = try Insertion.Request(expected: source)
        XCTAssertNotEqual(old.id, replacement.id)
        XCTAssertThrowsError(try old.consume(current: source))
        XCTAssertEqual(replacement.phase, .pending)
        XCTAssertEqual(try replacement.consume(current: source), "heading")
        XCTAssertThrowsError(try old.consume(current: source))
        XCTAssertThrowsError(try replacement.consume(current: source))
    }

    func testUTF8TextAndOptionalConfigurationIdentityNeverUseCanonicalStringEquality() throws {
        let source = snapshot(path: [
            node("document", children: ["parent"]),
            node("parent", children: ["heading"]),
            Node(id: "heading", children: [], nativeValue: Data("כותרת e\u{0301}".utf8),
                 background: "é", configurationParentID: "é", configurationBackground: "é")
        ])
        let original = source.path[2]
        let changes = [
            Node(id: original.id, children: [], nativeValue: Data("כותרת é".utf8),
                 background: "é", configurationParentID: "é", configurationBackground: "é"),
            Node(id: original.id, children: [], nativeValue: original.nativeValue,
                 background: "e\u{0301}", configurationParentID: "é", configurationBackground: "é"),
            Node(id: original.id, children: [], nativeValue: original.nativeValue,
                 background: "é", configurationParentID: "e\u{0301}", configurationBackground: "é"),
            Node(id: original.id, children: [], nativeValue: original.nativeValue,
                 background: "é", configurationParentID: "é", configurationBackground: "e\u{0301}"),
            Node(id: original.id, children: [], nativeValue: original.nativeValue,
                 background: nil, configurationParentID: "é", configurationBackground: "é")
        ]
        for changed in changes {
            var path = source.path; path[2] = changed
            var request = try Insertion.Request(expected: source)
            XCTAssertNotEqual(original, changed)
            XCTAssertThrowsError(try request.consume(current: snapshot(path: path)))
        }
    }

    func testOneDeep4096NodeSelectedPathPreservesAllWitnessesAndRejectsMiddleChange() throws {
        let count = 4096
        let ids = ["document"] + (1..<count).map { "native-\($0)" }
        let path = ids.enumerated().map { index, id in
            node(id, children: index + 1 < count ? [ids[index + 1], "sibling-\(index)"] : ["nested-leaf"],
                 bytes: Data("ערך-\(index)-e\u{0301}".utf8))
        }
        let source = snapshot(level: 4, path: path)
        var request = try Insertion.Request(expected: source)
        XCTAssertEqual(request.expected.path.count, count)
        XCTAssertEqual(try request.consume(current: source), "native-4095")
        var changed = path
        changed[count / 2] = node(ids[count / 2], children: path[count / 2].children,
                                  bytes: Data("changed".utf8))
        var stale = try Insertion.Request(expected: source)
        XCTAssertThrowsError(try stale.consume(current: snapshot(level: 4, path: changed)))
        XCTAssertEqual(stale.phase, .retired)
    }

    private func node(_ id: String, children: [String] = [], bytes: Data? = nil) -> Node {
        .init(id: id, children: children, nativeValue: bytes ?? Data(("native:" + id).utf8))
    }

    private func defaultPath() -> [Node] {
        [node("document", children: ["parent"]),
         node("parent", children: ["previous", "heading", "following"]),
         node("heading", children: ["child-a", "child-b"])]
    }

    private func snapshot(space: String = "space", object: String = "document",
                          generation: UUID? = nil, level: Int = 2, path: [Node]? = nil) -> Insertion.Snapshot {
        .init(spaceID: space, objectID: object, generation: generation ?? self.generation,
              headingLevel: level, path: path ?? defaultPath())
    }
}
