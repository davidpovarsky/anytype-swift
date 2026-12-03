import Foundation
import Testing
@testable import PinkhaKit

struct PinkhaDocumentOutlineTests {
    @Test func headingDepthCollapseAndExactNavigation() throws {
        let outline = try PinkhaDocumentOutline(headings: [
            .init(id: "a", title: "סוגיה", level: 1),
            .init(id: "b", title: "בֵּאוּר", level: 3),
            .init(id: "c", title: "English", level: 2),
            .init(id: "d", title: "מקורות", level: 1)
        ])
        #expect(outline.rows.map(\.depth) == [0, 1, 1, 0])
        #expect(outline.rows[1].parentID == "a")
        #expect(outline.visibleRows(collapsed: ["a"]).map(\.id) == ["a", "d"])
        #expect(outline.activeHeading(firstVisibleBlockID: "p", orderedBlockIDs: ["a", "b", "p", "c", "d"]) == "b")
        #expect(outline.activeHeading(firstVisibleBlockID: "missing", orderedBlockIDs: ["a", "b"]) == nil)
    }

    @Test func invalidDuplicateAndEmptyOutline() throws {
        #expect(try PinkhaDocumentOutline(headings: []).rows.isEmpty)
        #expect(throws: PinkhaDocumentOutline.Error.duplicateBlockID) {
            try PinkhaDocumentOutline(headings: [.init(id: "a", title: "", level: 1), .init(id: "a", title: "", level: 2)])
        }
        #expect(throws: PinkhaDocumentOutline.Error.invalidHeading) {
            try PinkhaDocumentOutline(headings: [.init(id: "a", title: "", level: 5)])
        }
    }

    @Test func presentationStateIsScopedAndReconcilesDeletion() {
        var state = PinkhaSidebarState(collapsedHeadingIDs: ["a", "deleted"], lastVisitedBlockID: "deleted")
        state.reconcile(liveHeadingIDs: ["a"], liveBlockIDs: ["a", "p"])
        #expect(state.collapsedHeadingIDs == ["a"])
        #expect(state.lastVisitedBlockID == nil)
        #expect(PinkhaSidebarState.preferenceKey(accountID: "a:b", spaceID: "c", objectID: "d", windowID: "e") !=
                PinkhaSidebarState.preferenceKey(accountID: "a", spaceID: "b:c", objectID: "d", windowID: "e"))
        #expect(!PinkhaSidebarLayout.showsAlongsideEditor(width: 1_024, inspectorPresented: true))
        #expect(PinkhaSidebarLayout.showsAlongsideEditor(width: 1_024, inspectorPresented: false))
    }

    @Test func longDocumentProjectionRetainsAllOriginalIDs() throws {
        let headings = (0..<10_000).map { PinkhaDocumentOutline.Heading(id: "h\($0)", title: "סעיף \($0)", level: $0 % 4 + 1) }
        let outline = try PinkhaDocumentOutline(headings: headings)
        #expect(outline.rows.count == 10_000)
        #expect(outline.visibleRows(collapsed: ["h0"]).count == 9_997)
        #expect(outline.rows.last?.id == "h9999")
    }
}
