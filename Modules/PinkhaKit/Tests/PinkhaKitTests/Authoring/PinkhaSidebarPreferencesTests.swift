import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaSidebarPreferencesTests: XCTestCase {
    func testExistingV1PreferencesSurviveNewHostFields() throws {
        let data = Data(#"{"page":"library","collapsedHeadingIDs":["a"],"lastVisitedBlockID":"b"}"#.utf8)
        let value = try JSONDecoder().decode(PinkhaSidebarState.self, from: data)
        XCTAssertEqual(value.page, .library)
        XCTAssertEqual(value.collapsedHeadingIDs, ["a"])
        XCTAssertEqual(value.lastVisitedBlockID, "b")
        XCTAssertFalse(value.isPresented)
        XCTAssertNil(value.outlineScrollAnchorID)
    }

    func testVisiblePageAndScrollPreferencesRoundTripAndReconcile() throws {
        let value = PinkhaSidebarState(page: .document, collapsedHeadingIDs: ["heading", "deleted"],
            lastVisitedBlockID: "paragraph", isPresented: true, outlineScrollAnchorID: "heading")
        var read = try JSONDecoder().decode(PinkhaSidebarState.self, from: JSONEncoder().encode(value))
        XCTAssertEqual(read, value)
        read.reconcile(liveHeadingIDs: ["heading"], liveBlockIDs: ["heading", "paragraph"])
        XCTAssertEqual(read.collapsedHeadingIDs, ["heading"])
        XCTAssertEqual(read.outlineScrollAnchorID, "heading")
        XCTAssertEqual(read.lastVisitedBlockID, "paragraph")
        XCTAssertTrue(read.isPresented)
        read.reconcile(liveHeadingIDs: [], liveBlockIDs: [])
        XCTAssertNil(read.outlineScrollAnchorID)
        XCTAssertNil(read.lastVisitedBlockID)
        XCTAssertTrue(read.isPresented)
    }

    func testPresentationKeySeparatesAccountSpaceDocumentAndActualScene() {
        let original = PinkhaSidebarState.preferenceKey(accountID: "account", spaceID: "space",
            objectID: "document", windowID: "actual-scene")
        let changed = [
            PinkhaSidebarState.preferenceKey(accountID: "other", spaceID: "space",
                objectID: "document", windowID: "actual-scene"),
            PinkhaSidebarState.preferenceKey(accountID: "account", spaceID: "other",
                objectID: "document", windowID: "actual-scene"),
            PinkhaSidebarState.preferenceKey(accountID: "account", spaceID: "space",
                objectID: "other", windowID: "actual-scene"),
            PinkhaSidebarState.preferenceKey(accountID: "account", spaceID: "space",
                objectID: "document", windowID: "other-scene")
        ]
        XCTAssertFalse(changed.contains(original))
        XCTAssertEqual(Set(changed).count, 4)
        XCTAssertNotEqual(
            PinkhaSidebarState.preferenceKey(accountID: "a:b", spaceID: "c", objectID: "d", windowID: "e"),
            PinkhaSidebarState.preferenceKey(accountID: "a", spaceID: "b:c", objectID: "d", windowID: "e"))
    }

    func testDocumentFacetDefaultsWithoutDiscardingExistingPreferences() throws {
        let old = Data(#"{"page":"document","collapsedHeadingIDs":["chapter"],"lastVisitedBlockID":"paragraph","isPresented":true,"outlineScrollAnchorID":"chapter"}"#.utf8)
        let value = try JSONDecoder().decode(PinkhaSidebarState.self, from: old)
        XCTAssertEqual(value.documentFacet, .outline)
        XCTAssertEqual(value.collapsedHeadingIDs, ["chapter"])
        XCTAssertEqual(value.lastVisitedBlockID, "paragraph")
        XCTAssertEqual(value.outlineScrollAnchorID, "chapter")
        XCTAssertTrue(value.isPresented)
    }

    func testEveryDocumentFacetRoundTripsAndKeepsOutlineState() throws {
        for facet in PinkhaSidebarDocumentFacet.allCases {
            var value = PinkhaSidebarState(page: .document, collapsedHeadingIDs: ["chapter"],
                lastVisitedBlockID: "file-block", isPresented: true,
                outlineScrollAnchorID: "chapter", documentFacet: facet)
            let read = try JSONDecoder().decode(PinkhaSidebarState.self, from: JSONEncoder().encode(value))
            XCTAssertEqual(read, value)
            value.reconcile(liveHeadingIDs: ["chapter"], liveBlockIDs: ["chapter"])
            XCTAssertEqual(value.documentFacet, facet)
            XCTAssertEqual(value.collapsedHeadingIDs, ["chapter"])
            XCTAssertNil(value.lastVisitedBlockID)
            XCTAssertEqual(value.outlineScrollAnchorID, "chapter")
        }
    }
}
