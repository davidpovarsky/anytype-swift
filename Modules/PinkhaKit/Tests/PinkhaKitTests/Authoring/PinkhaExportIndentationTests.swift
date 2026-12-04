import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaExportIndentationTests: XCTestCase {
    func testDefaultsKeepOriginalFlatSnapshotsSourceCompatible() throws {
        let block = try PinkhaAuthoringBlock(id: "body", text: .init(text: "בְּרָכָה English 😀"))
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
            title: "", localeIdentifier: "he", blocks: [block])
        XCTAssertEqual(try snapshot.validated().blocks[0].indentationLevel, 0)
        XCTAssertEqual(block.indentationPoints, 0)
        XCTAssertEqual(block.exportIndentation().level, 0)
        XCTAssertEqual(block.exportIndentation().points, 0)
        XCTAssertEqual(Data(block.text.text.utf8), Data("בְּרָכָה English 😀".utf8))
    }

    func testFootnoteRootNormalizesOnlyItsOriginalLayoutContext() throws {
        let root = try PinkhaAuthoringBlock(id: "note", text: .init(text: "הערה"),
            indentationLevel: 3, indentationPoints: 68)
        let child = try PinkhaAuthoringBlock(id: "child", text: .init(text: "בת"),
            indentationLevel: 4, indentationPoints: 88)
        let reset = try PinkhaAuthoringBlock(id: "meta-reset", text: .init(text: "בת אחרי מבנה מקורי"),
            indentationLevel: 0, indentationPoints: 0)
        let snapshot = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
            title: "", localeIdentifier: "he", blocks: [root, child, reset])
        _ = try snapshot.validated()
        XCTAssertEqual(root.exportIndentation().level, 3)
        XCTAssertEqual(root.exportIndentation().points, 68, "A quote ancestor is not a fabricated level * 20.")
        XCTAssertEqual(root.exportIndentation(relativeTo: root).level, 0)
        XCTAssertEqual(root.exportIndentation(relativeTo: root).points, 0)
        XCTAssertEqual(child.exportIndentation(relativeTo: root).level, 1)
        XCTAssertEqual(child.exportIndentation(relativeTo: root).points, 20)
        XCTAssertEqual(reset.exportIndentation(relativeTo: root).level, 0)
        XCTAssertEqual(reset.exportIndentation(relativeTo: root).points, 0)
        XCTAssertEqual(child.indentationLevel, 4)
        XCTAssertEqual(child.indentationPoints, 88, "Note normalization never mutates the original snapshot.")
    }

    func testInvalidNativeIndentationIsRejectedAtExistingSnapshotBoundary() throws {
        let values: [(Int, Double)] = [(-1, 0), (0, -1), (0, .nan), (0, .infinity), (0, -.infinity)]
        for (level, points) in values {
            let block = try PinkhaAuthoringBlock(id: "body", text: .init(text: "מקור"),
                indentationLevel: level, indentationPoints: points)
            let snapshot = PinkhaDocumentExportSnapshot(spaceID: "space", objectID: "document",
                title: "", localeIdentifier: "he", blocks: [block])
            XCTAssertThrowsError(try snapshot.validated()) {
                XCTAssertEqual($0 as? PinkhaDocumentExportError, .invalidSnapshot)
            }
        }
    }
}
