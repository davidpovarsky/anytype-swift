import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaTableCellVisibilityTests: XCTestCase {
    func testCellMustBeVisibleThroughBothTheHorizontalTableAndVerticalEditor() {
        let cell = CGRect(x: 340, y: 720, width: 170, height: 44)
        let table = CGRect(x: 200, y: 0, width: 340, height: 1_200)
        let editor = CGRect(x: 0, y: 680, width: 600, height: 220)
        XCTAssertEqual(PinkhaTableCellVisibility.visibleIntersection(cell: cell,
            tableViewport: table, editorViewport: editor), cell)
        XCTAssertNil(PinkhaTableCellVisibility.visibleIntersection(cell: cell,
            tableViewport: CGRect(x: 0, y: 0, width: 320, height: 1_200), editorViewport: editor))
        XCTAssertNil(PinkhaTableCellVisibility.visibleIntersection(cell: cell,
            tableViewport: table, editorViewport: CGRect(x: 0, y: 200, width: 600, height: 220)))
    }

    func testSeparateIntersectionsCannotClaimACommonVisibleCell() {
        let cell = CGRect(x: 0, y: 0, width: 500, height: 40)
        let table = CGRect(x: 0, y: 0, width: 100, height: 40)
        let editor = CGRect(x: 400, y: 0, width: 100, height: 40)
        XCTAssertTrue(cell.intersects(table))
        XCTAssertTrue(cell.intersects(editor))
        XCTAssertNil(PinkhaTableCellVisibility.visibleIntersection(cell: cell,
            tableViewport: table, editorViewport: editor))
    }

    func testPartialLargeCellAndOnePointSliverHaveRealAreaButTouchingEdgesDoNot() {
        let cell = CGRect(x: 0, y: 0, width: 500, height: 900)
        let table = CGRect(x: 100, y: 0, width: 250, height: 900)
        let editor = CGRect(x: 0, y: 400, width: 600, height: 200)
        XCTAssertEqual(PinkhaTableCellVisibility.visibleIntersection(cell: cell,
            tableViewport: table, editorViewport: editor),
            CGRect(x: 100, y: 400, width: 250, height: 200))
        let edge = CGRect(x: 350, y: 450, width: 20, height: 20)
        XCTAssertNil(PinkhaTableCellVisibility.visibleIntersection(cell: edge,
            tableViewport: table, editorViewport: editor))
        let sliver = CGRect(x: 349, y: 450, width: 20, height: 20)
        XCTAssertEqual(PinkhaTableCellVisibility.visibleIntersection(cell: sliver,
            tableViewport: table, editorViewport: editor),
            CGRect(x: 349, y: 450, width: 1, height: 20))
    }

    func testPhysicalNegativeOffsetsWorkWithoutReversingRTLCoordinates() {
        let cell = CGRect(x: -170, y: 30, width: 170, height: 44)
        let table = CGRect(x: -200, y: 0, width: 340, height: 200)
        let editor = CGRect(x: -150, y: 0, width: 300, height: 150)
        XCTAssertEqual(PinkhaTableCellVisibility.visibleIntersection(cell: cell,
            tableViewport: table, editorViewport: editor),
            CGRect(x: -150, y: 30, width: 150, height: 44))
    }

    func testInvalidAndOverflowingFramesAreRejectedInEveryCoordinateRole() {
        let valid = CGRect(x: 0, y: 0, width: 100, height: 100)
        let invalid: [CGRect] = [
            .null, .infinite, .zero,
            CGRect(x: 0, y: 0, width: -1, height: 10),
            CGRect(x: 0, y: 0, width: 10, height: -1),
            CGRect(x: CGFloat.nan, y: 0, width: 10, height: 10),
            CGRect(x: 0, y: CGFloat.infinity, width: 10, height: 10),
            CGRect(x: CGFloat.greatestFiniteMagnitude, y: 0,
                   width: CGFloat.greatestFiniteMagnitude, height: 10)
        ]
        for rect in invalid {
            XCTAssertFalse(PinkhaTableCellVisibility.hasFinitePositiveArea(rect))
            XCTAssertNil(PinkhaTableCellVisibility.visibleIntersection(cell: rect,
                tableViewport: valid, editorViewport: valid))
            XCTAssertNil(PinkhaTableCellVisibility.visibleIntersection(cell: valid,
                tableViewport: rect, editorViewport: valid))
            XCTAssertNil(PinkhaTableCellVisibility.visibleIntersection(cell: valid,
                tableViewport: valid, editorViewport: rect))
        }
    }
}
