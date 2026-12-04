import XCTest
@testable import PinkhaKit

final class PinkhaSidebarItemNavigationTests: XCTestCase {
    func testNavigationUsesDocumentOrderWithoutWrapping() {
        let ids = ["block-20", "בלוק-עברית", "block-3"]
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: ids[0], direction: .next, orderedIDs: ids), ids[1])
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: ids[2], direction: .previous, orderedIDs: ids), ids[1])
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: ids[0], direction: .previous, orderedIDs: ids))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: ids[2], direction: .next, orderedIDs: ids))
    }

    func testReorderUsesIdentityAndRemovedFocusDoesNotFallBackToAnotherRow() {
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(
            from: "b", direction: .next, orderedIDs: ["a", "b", "c"]), "c")
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(
            from: "b", direction: .next, orderedIDs: ["c", "b", "a"]), "a")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: "b", direction: .next, orderedIDs: ["c", "a"]))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: "old-document-block", direction: .previous, orderedIDs: ["new-document-block"]))
    }

    func testCollapsedRowsAndEmptyFacetsDoNotBecomeNavigationTargets() {
        let visible = ["chapter-a", "chapter-b"]
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(
            from: "chapter-a", direction: .next, orderedIDs: visible), "chapter-b")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: "hidden-child", direction: .next, orderedIDs: visible))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: "chapter-a", direction: .next, orderedIDs: []))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: "only", direction: .next, orderedIDs: ["only"]))
    }

    func testLongDocumentKeepsAdjacentNativeIdentity() {
        let ids = (0..<10_000).map { "native-block-\($0)" }
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(
            from: ids[4_999], direction: .next, orderedIDs: ids), ids[5_000])
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(
            from: ids[9_999], direction: .previous, orderedIDs: ids), ids[9_998])
        XCTAssertNil(PinkhaSidebarItemNavigation.target(
            from: ids[9_999], direction: .next, orderedIDs: ids))
    }
}
