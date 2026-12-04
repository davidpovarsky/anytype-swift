import XCTest
@testable import PinkhaKit

final class PinkhaSidebarFacetScrollTests: XCTestCase {
    func testExistingFacetPreferencesDecodeWithoutLosingOutlineState() throws {
        let data = Data(#"{"page":"document","documentFacet":"tasks","collapsedHeadingIDs":["chapter"],"lastVisitedBlockID":"last","isPresented":true,"outlineScrollAnchorID":"chapter"}"#.utf8)
        let state = try JSONDecoder().decode(PinkhaSidebarState.self, from: data)
        XCTAssertEqual(state.documentFacet, .tasks)
        XCTAssertEqual(state.collapsedHeadingIDs, ["chapter"])
        XCTAssertEqual(state.outlineScrollAnchorID, "chapter")
        XCTAssertEqual(state.lastVisitedBlockID, "last")
        XCTAssertTrue(state.isPresented)
        XCTAssertNil(state.taskScrollAnchorID)
        XCTAssertNil(state.attachmentScrollAnchorID)
    }

    func testIndependentAnchorsRoundTripWithoutNormalizingIdentifiers() throws {
        let task = "task:\u{05D0}\n:cafe\u{0301}"
        let file = "file:\u{00E9}:1"
        let state = PinkhaSidebarState(outlineScrollAnchorID: "heading",
            documentFacet: .attachments, taskScrollAnchorID: task, attachmentScrollAnchorID: file)
        let read = try JSONDecoder().decode(PinkhaSidebarState.self, from: JSONEncoder().encode(state))
        XCTAssertEqual(Array(try XCTUnwrap(read.taskScrollAnchorID).utf8), Array(task.utf8))
        XCTAssertEqual(Array(try XCTUnwrap(read.attachmentScrollAnchorID).utf8), Array(file.utf8))
        XCTAssertEqual(read.outlineScrollAnchorID, "heading")
        XCTAssertEqual(read.documentFacet, .attachments)
    }

    func testTransientNilAndStaleRowsDoNotEraseRememberedPosition() {
        var state = PinkhaSidebarState(taskScrollAnchorID: "task-a", attachmentScrollAnchorID: "file-a")
        state.rememberFacetScrollAnchor(nil, facet: .tasks, liveBlockIDs: ["task-a", "task-b"])
        state.rememberFacetScrollAnchor("file-a", facet: .tasks, liveBlockIDs: ["task-a", "task-b"])
        XCTAssertEqual(state.taskScrollAnchorID, "task-a")
        state.rememberFacetScrollAnchor("task-b", facet: .tasks, liveBlockIDs: ["task-a", "task-b"])
        XCTAssertEqual(state.taskScrollAnchorID, "task-b")
        XCTAssertEqual(state.attachmentScrollAnchorID, "file-a")
        state.rememberFacetScrollAnchor(nil, facet: .attachments, liveBlockIDs: ["file-a"])
        XCTAssertEqual(state.attachmentScrollAnchorID, "file-a")
    }

    func testReconciliationClearsRemovedOrRetypedFacetTargets() {
        var state = PinkhaSidebarState(collapsedHeadingIDs: ["heading"],
            outlineScrollAnchorID: "heading", taskScrollAnchorID: "former-task", attachmentScrollAnchorID: "file")
        state.reconcile(liveHeadingIDs: ["heading"], liveBlockIDs: ["heading", "former-task", "file"],
            liveTaskIDs: [], liveAttachmentIDs: ["file"])
        XCTAssertNil(state.taskScrollAnchorID, "A paragraph is no longer a task even when its block ID survives")
        XCTAssertEqual(state.attachmentScrollAnchorID, "file")
        XCTAssertEqual(state.outlineScrollAnchorID, "heading")
        state.reconcile(liveHeadingIDs: ["heading"], liveBlockIDs: ["heading"],
            liveTaskIDs: [], liveAttachmentIDs: [])
        XCTAssertNil(state.attachmentScrollAnchorID)
        XCTAssertEqual(state.collapsedHeadingIDs, ["heading"])
    }

    func testCanonicalUnicodeEqualityDoesNotAuthorizeDifferentBlockBytes() {
        let stored = "block-\u{00E9}"
        let differentBytes = "block-e\u{0301}"
        XCTAssertEqual(stored, differentBytes)
        XCTAssertNotEqual(Array(stored.utf8), Array(differentBytes.utf8))
        var state = PinkhaSidebarState(taskScrollAnchorID: stored)
        state.rememberFacetScrollAnchor(differentBytes, facet: .tasks, liveBlockIDs: [stored])
        XCTAssertEqual(Array(state.taskScrollAnchorID!.utf8), Array(stored.utf8))
        state.reconcile(liveHeadingIDs: [], liveBlockIDs: [differentBytes],
            liveTaskIDs: [differentBytes], liveAttachmentIDs: [])
        XCTAssertNil(state.taskScrollAnchorID)
    }
}
