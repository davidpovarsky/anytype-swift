import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaHeadingStyleIntentTests: XCTestCase {
    typealias Snapshot = PinkhaHeadingStyleIntent.Snapshot

    func testExplicitOriginalLevelsNeverRewriteHeadingSourceOrChildren() throws {
        for original in 1...4 {
            for desired in 1...4 {
                let source = snapshot(level: original)
                let intent = try PinkhaHeadingStyleIntent(expected: source, level: desired)
                XCTAssertEqual(try intent.decision(current: source),
                    original == desired ? .alreadyMatches : .submit(level: desired))
                XCTAssertEqual(intent.expected, source)
                XCTAssertEqual(intent.expected.marks, Data([0, 127, 128, 255]))
                XCTAssertEqual(intent.expected.children, ["child-a", "child-b"])
            }
        }
    }

    func testComposedAliasesCannotRetargetScopePathOrNativeHeadingText() throws {
        let composed = "é", decomposed = "e\u{0301}"
        let source = snapshot(spaceID: composed, objectID: "doc-" + composed,
            blockID: "heading-" + composed, path: ["doc-" + composed, "parent-" + composed, "heading-" + composed],
            text: composed + " שָׁלוֹם 👩🏽‍💻", children: ["child-" + composed])
        let intent = try PinkhaHeadingStyleIntent(expected: source, level: 1)
        let variants = [
            snapshot(spaceID: decomposed, objectID: source.objectID, blockID: source.blockID,
                path: source.path, text: source.text, children: source.children),
            snapshot(spaceID: source.spaceID, objectID: "doc-" + decomposed, blockID: source.blockID,
                path: ["doc-" + decomposed, source.path[1], source.blockID], text: source.text, children: source.children),
            snapshot(spaceID: source.spaceID, objectID: source.objectID, blockID: "heading-" + decomposed,
                path: [source.objectID, source.path[1], "heading-" + decomposed], text: source.text, children: source.children),
            snapshot(spaceID: source.spaceID, objectID: source.objectID, blockID: source.blockID,
                path: [source.objectID, "parent-" + decomposed, source.blockID], text: source.text, children: source.children),
            snapshot(spaceID: source.spaceID, objectID: source.objectID, blockID: source.blockID,
                path: source.path, text: decomposed + " שָׁלוֹם 👩🏽‍💻", children: source.children),
            snapshot(spaceID: source.spaceID, objectID: source.objectID, blockID: source.blockID,
                path: source.path, text: source.text, children: ["child-" + decomposed])
        ]
        for changed in variants {
            XCTAssertNotEqual(source, changed)
            XCTAssertThrowsError(try intent.decision(current: changed)) {
                XCTAssertEqual($0 as? PinkhaHeadingStyleIntent.Failure, .changedSource)
            }
        }
        XCTAssertEqual(try intent.decision(current: source), .submit(level: 1))
    }

    func testChangedMarksTextAndChildOrderRejectEvenTheDesiredNativeLevel() throws {
        let source = snapshot()
        let intent = try PinkhaHeadingStyleIntent(expected: source, level: 1)
        for changed in [
            snapshot(text: source.text + "\u{200F}", level: 1),
            snapshot(marks: Data([0, 127, 128, 254]), level: 1),
            snapshot(marks: Data([0, 127, 128, 255, 0]), level: 1),
            snapshot(children: Array(source.children.reversed()), level: 1),
            snapshot(children: ["child-a"], level: 1),
            snapshot(children: ["child-a", "child-b", "new-child"], level: 1)
        ] {
            XCTAssertThrowsError(try intent.decision(current: changed)) {
                XCTAssertEqual($0 as? PinkhaHeadingStyleIntent.Failure, .changedSource)
            }
        }
    }

    func testMovedHeadingAndChangedNativeParentDoNotReuseDisplayedIntent() throws {
        let source = snapshot(path: ["document", "first-section", "heading"])
        let intent = try PinkhaHeadingStyleIntent(expected: source, level: 4)
        for path in [
            ["document", "second-section", "heading"],
            ["document", "first-section", "new-parent", "heading"],
            ["document", "heading"]
        ] {
            XCTAssertThrowsError(try intent.decision(current: snapshot(path: path))) {
                XCTAssertEqual($0 as? PinkhaHeadingStyleIntent.Failure, .changedSource)
            }
        }
    }

    func testNewerDesiredLevelIsNoOpAndAnotherLevelIsNeverImplicitlyPromoted() throws {
        let intent = try PinkhaHeadingStyleIntent(expected: snapshot(level: 3), level: 2)
        XCTAssertEqual(try intent.decision(current: snapshot(level: 2)), .alreadyMatches)
        XCTAssertEqual(try intent.decision(current: snapshot(level: 3)), .submit(level: 2))
        for level in [1, 4] {
            XCTAssertThrowsError(try intent.decision(current: snapshot(level: level))) {
                XCTAssertEqual($0 as? PinkhaHeadingStyleIntent.Failure, .changedLevel)
            }
        }
    }

    func testPreviouslySatisfiedLevelCannotBecomeAFreshReversal() throws {
        for desired in 1...4 {
            let intent = try PinkhaHeadingStyleIntent(expected: snapshot(level: desired), level: desired)
            for changed in (1...4).filter({ $0 != desired }) {
                XCTAssertThrowsError(try intent.decision(current: snapshot(level: changed))) {
                    XCTAssertEqual($0 as? PinkhaHeadingStyleIntent.Failure, .changedLevel)
                }
            }
        }
    }

    func testInvalidIdentityAmbiguousPathsAndUnsupportedLevelsFailClosed() throws {
        let invalid = [
            snapshot(spaceID: ""), snapshot(objectID: ""), snapshot(blockID: ""),
            snapshot(path: []), snapshot(path: ["other-document", "heading"]),
            snapshot(path: ["document", "other-heading"]),
            snapshot(path: ["document", "", "heading"]),
            snapshot(path: ["document", "é", "e\u{0301}", "heading"]),
            snapshot(children: ["é", "e\u{0301}"]), snapshot(children: [""]),
            snapshot(level: 0), snapshot(level: 5)
        ]
        for source in invalid {
            XCTAssertThrowsError(try PinkhaHeadingStyleIntent(expected: source, level: 2))
        }
        for level in [Int.min, -1, 0, 5, Int.max] {
            XCTAssertThrowsError(try PinkhaHeadingStyleIntent(expected: snapshot(), level: level)) {
                XCTAssertEqual($0 as? PinkhaHeadingStyleIntent.Failure, .invalidLevel)
            }
        }
        let intent = try PinkhaHeadingStyleIntent(expected: snapshot(), level: 1)
        XCTAssertThrowsError(try intent.decision(current: snapshot(level: 0)))
    }

    func testEmptyPointedHebrewRTLAndNonBMPTextRemainOriginalBytes() throws {
        for text in ["", "עִיּוּן בְּסוּגְיָא", "\u{2067}אבג ABC 123\u{2069}", "👩🏽‍💻 𐐀 e\u{0301}"] {
            let source = snapshot(text: text, marks: Data())
            let intent = try PinkhaHeadingStyleIntent(expected: source, level: 4)
            XCTAssertEqual(try intent.decision(current: source), .submit(level: 4))
            XCTAssertEqual(Array(intent.expected.text.utf8), Array(text.utf8))
            XCTAssertTrue(intent.expected.marks.isEmpty)
        }
    }

    func testCapturedMarksAndChildrenAreImmutableValues() throws {
        var marks = Data([0, 127, 128, 255])
        var children = ["child-a", "child-b"]
        let intent = try PinkhaHeadingStyleIntent(expected: snapshot(marks: marks, children: children), level: 1)
        marks[0] = 9; children.reverse()
        XCTAssertEqual(intent.expected.marks, Data([0, 127, 128, 255]))
        XCTAssertEqual(intent.expected.children, ["child-a", "child-b"])
        XCTAssertThrowsError(try intent.decision(current: snapshot(marks: marks, children: children)))
        XCTAssertEqual(try intent.decision(current: snapshot()), .submit(level: 1))
    }

    func testLongOutlineTargetsRemainExactAndOrderedWithoutCrossHeadingReuse() throws {
        let sources = (0..<4_096).map { index in
            snapshot(blockID: "heading-\(index)", path: ["document", "heading-\(index)"],
                text: "סוגיה \(index) — " + String(repeating: "עִיּוּן 👩🏽‍💻 ", count: 32),
                children: ["child-\(index)"], level: index % 4 + 1)
        }
        var admitted: [String] = []
        for (index, source) in sources.enumerated() {
            let desired = source.level == 4 ? 1 : source.level + 1
            let intent = try PinkhaHeadingStyleIntent(expected: source, level: desired)
            XCTAssertEqual(try intent.decision(current: source), .submit(level: desired))
            XCTAssertThrowsError(try intent.decision(current: sources[(index + 1) % sources.count]))
            admitted.append(intent.expected.blockID)
        }
        XCTAssertEqual(admitted, sources.map(\.blockID))
        XCTAssertEqual(Set(admitted).count, 4_096)
    }

    private func snapshot(spaceID: String = "space", objectID: String = "document",
                          blockID: String = "heading", path: [String] = ["document", "heading"],
                          text: String = "עִיּוּן mixed 123", marks: Data = Data([0, 127, 128, 255]),
                          children: [String] = ["child-a", "child-b"], level: Int = 3) -> Snapshot {
        .init(spaceID: spaceID, objectID: objectID, blockID: blockID, path: path,
              text: text, marks: marks, children: children, level: level)
    }
}
