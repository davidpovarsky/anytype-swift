import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaSidebarLinkStateTests: XCTestCase {
    func testOlderPreferencesKeepTheirFacetAndAnchorsWithoutInventingLinkState() throws {
        let outline = try JSONDecoder().decode(PinkhaSidebarState.self, from: Data("""
        {"page":"document","collapsedHeadingIDs":["heading"],"lastVisitedBlockID":"body",
         "isPresented":true,"outlineScrollAnchorID":"heading"}
        """.utf8))
        XCTAssertEqual(outline.documentFacet, .outline)
        XCTAssertNil(outline.linkScrollAnchorID)
        XCTAssertEqual(outline.collapsedHeadingIDs, ["heading"])
        XCTAssertEqual(outline.outlineScrollAnchorID, "heading")

        let files = try JSONDecoder().decode(PinkhaSidebarState.self, from: Data("""
        {"documentFacet":"attachments","taskScrollAnchorID":"task","attachmentScrollAnchorID":"file"}
        """.utf8))
        XCTAssertEqual(files.documentFacet, .attachments)
        XCTAssertEqual(files.taskScrollAnchorID, "task")
        XCTAssertEqual(files.attachmentScrollAnchorID, "file")
        XCTAssertNil(files.linkScrollAnchorID)
        XCTAssertEqual(PinkhaSidebarState().documentFacet, .outline)
    }

    func testLinksRoundTripSeparatelyFromOtherFacetsAndWindowPreferences() throws {
        var first = PinkhaSidebarState(documentFacet: .links, taskScrollAnchorID: "task",
            attachmentScrollAnchorID: "file")
        first.rememberFacetScrollAnchor("link-a", facet: .links, liveBlockIDs: ["link-a", "link-b"])
        var second = first
        second.rememberFacetScrollAnchor("link-b", facet: .links, liveBlockIDs: ["link-a", "link-b"])
        let key = { (window: String) in
            PinkhaSidebarState.preferenceKey(accountID: "account", spaceID: "space",
                objectID: "document", windowID: window)
        }
        let preferences = [key("first"): try JSONEncoder().encode(first),
                           key("second"): try JSONEncoder().encode(second)]
        let restored = try JSONDecoder().decode(PinkhaSidebarState.self,
            from: XCTUnwrap(preferences[key("first")]))
        let other = try JSONDecoder().decode(PinkhaSidebarState.self,
            from: XCTUnwrap(preferences[key("second")]))
        XCTAssertEqual(restored.documentFacet, .links)
        XCTAssertEqual(restored.linkScrollAnchorID, "link-a")
        XCTAssertEqual(other.linkScrollAnchorID, "link-b")
        XCTAssertEqual(restored.taskScrollAnchorID, "task")
        XCTAssertEqual(restored.attachmentScrollAnchorID, "file")
        XCTAssertEqual(restored, first)
    }

    func testDisappearingLinkListAndStaleScrollReportsKeepTheLastLiveAnchor() {
        var state = PinkhaSidebarState(documentFacet: .links, linkScrollAnchorID: "first")
        state.rememberFacetScrollAnchor(nil, facet: .links, liveBlockIDs: ["first", "second"])
        state.rememberFacetScrollAnchor("retired", facet: .links, liveBlockIDs: ["first", "second"])
        XCTAssertEqual(state.linkScrollAnchorID, "first")
        state.rememberFacetScrollAnchor("second", facet: .links, liveBlockIDs: ["first", "second"])
        XCTAssertEqual(state.linkScrollAnchorID, "second")
        XCTAssertNil(state.taskScrollAnchorID)
        XCTAssertNil(state.attachmentScrollAnchorID)
    }

    func testLinkDeletionOrKindChangeRetiresOnlyItsOwnAnchor() {
        var state = PinkhaSidebarState(documentFacet: .links, taskScrollAnchorID: "task",
            attachmentScrollAnchorID: "file", linkScrollAnchorID: "link")
        state.reconcile(liveHeadingIDs: [], liveBlockIDs: ["task", "file", "link"],
            liveTaskIDs: ["task"], liveAttachmentIDs: ["file"], liveLinkIDs: ["link"])
        XCTAssertEqual(state.linkScrollAnchorID, "link")

        // The block still exists, but its original kind has changed to a task.
        state.reconcile(liveHeadingIDs: [], liveBlockIDs: ["task", "file", "link"],
            liveTaskIDs: ["task", "link"], liveAttachmentIDs: ["file"], liveLinkIDs: [])
        XCTAssertNil(state.linkScrollAnchorID)
        XCTAssertEqual(state.taskScrollAnchorID, "task")
        XCTAssertEqual(state.attachmentScrollAnchorID, "file")
        XCTAssertEqual(state.documentFacet, .links)

        state.rememberFacetScrollAnchor("replacement", facet: .links, liveBlockIDs: ["replacement"])
        state.reconcile(liveHeadingIDs: [], liveBlockIDs: ["task", "file"],
            liveTaskIDs: ["task"], liveAttachmentIDs: ["file"], liveLinkIDs: [])
        XCTAssertNil(state.linkScrollAnchorID)
    }

    func testLinkAnchorUsesExactNativeIDBytesForAdmissionAndReconciliation() {
        let composed = "\u{00E9}"
        let decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))
        var state = PinkhaSidebarState(linkScrollAnchorID: "unchanged")
        state.rememberFacetScrollAnchor(decomposed, facet: .links, liveBlockIDs: [composed])
        XCTAssertEqual(state.linkScrollAnchorID, "unchanged")
        state.rememberFacetScrollAnchor(composed, facet: .links, liveBlockIDs: [composed])
        XCTAssertTrue(state.linkScrollAnchorID?.utf8.elementsEqual(composed.utf8) == true)
        state.reconcile(liveHeadingIDs: [], liveBlockIDs: [decomposed], liveLinkIDs: [decomposed])
        XCTAssertNil(state.linkScrollAnchorID)
    }
}
