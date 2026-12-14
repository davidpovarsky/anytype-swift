import Foundation
import XCTest
@testable import PinkhaKit

/// Native heading IDs are opaque UTF-8; presentation preferences do not create
/// equivalence between a retired ID and a different current native identity.
final class PinkhaOutlineOpaqueIdentityTests: XCTestCase {
    private let identities = [
        (native: "e\u{0301}", alias: "\u{00E9}"),
        (native: "\u{00E9}", alias: "e\u{0301}")
    ]

    private func outline(_ id: String) throws -> PinkhaDocumentOutline {
        try .init(headings: [
            .init(id: id, title: "Original heading", level: 1),
            .init(id: "child", title: "Original child", level: 2),
            .init(id: "outside", title: "Next root", level: 1)
        ])
    }

    private func bytes(_ ids: [String]) -> [Data] {
        ids.map { Data($0.utf8) }
    }

    func testAliasedCollapsePreferenceDoesNotHideTheNativeChild() throws {
        for pair in identities {
            let value = try outline(pair.native)
            XCTAssertEqual(bytes(value.visibleRows(collapsed: [pair.alias]).map(\.id)),
                           bytes([pair.native, "child", "outside"]))
            XCTAssertEqual(bytes(value.visibleRows(collapsed: [pair.native]).map(\.id)),
                           bytes([pair.native, "outside"]))
        }
    }

    func testKeyboardAdmitsTheActualVisibleRowsWithoutAliasedDisclosure() throws {
        for pair in identities {
            let value = try outline(pair.native)
            let navigation = try XCTUnwrap(PinkhaDocumentOutlineKeyboardNavigation(
                outline: value, visibleRows: value.rows, collapsedHeadingIDs: [pair.alias],
                isFiltering: false, query: "", focusedHeadingID: nil))
            XCTAssertEqual(navigation.operation(from: pair.native, key: .right, direction: .leftToRight),
                           .focus("child"))
            XCTAssertEqual(navigation.operation(from: pair.native, key: .left, direction: .rightToLeft),
                           .focus("child"))
            XCTAssertEqual(navigation.operation(from: pair.native, key: .left, direction: .leftToRight),
                           .collapse(pair.native))
            XCTAssertEqual(navigation.operation(from: pair.native, key: .right, direction: .rightToLeft),
                           .collapse(pair.native))
            XCTAssertFalse(navigation.contains(pair.alias))
        }
    }

    func testActiveHeadingNeverAdoptsAnAliasedNativeBlockOrVisibleBoundary() throws {
        for pair in identities {
            let value = try outline(pair.native)
            XCTAssertNil(value.activeHeading(firstVisibleBlockID: pair.alias,
                                             orderedBlockIDs: [pair.native, "body"]))
            XCTAssertNil(value.activeHeading(firstVisibleBlockID: "body",
                                             orderedBlockIDs: [pair.alias, "body"]))
            XCTAssertEqual(value.activeHeading(firstVisibleBlockID: "body",
                                                orderedBlockIDs: [pair.native, "body"])
                .map { Data($0.utf8) }, Data(pair.native.utf8))
        }
    }

    func testReconciliationRetiresAliasedOutlinePreferences() {
        for pair in identities {
            var state = PinkhaSidebarState(collapsedHeadingIDs: [pair.alias],
                lastVisitedBlockID: pair.alias, isPresented: true,
                outlineScrollAnchorID: pair.alias)
            state.reconcile(liveHeadingIDs: [pair.native], liveBlockIDs: [pair.native])
            XCTAssertTrue(state.collapsedHeadingIDs.isEmpty)
            XCTAssertNil(state.lastVisitedBlockID)
            XCTAssertNil(state.outlineScrollAnchorID)
            XCTAssertTrue(state.isPresented)
            XCTAssertEqual(state.page, .document)
            XCTAssertEqual(state.documentFacet, .outline)
        }
    }

    func testReconciliationPreservesEveryExactOriginalPreference() {
        for pair in identities {
            var state = PinkhaSidebarState(collapsedHeadingIDs: [pair.native],
                lastVisitedBlockID: pair.native, isPresented: true,
                outlineScrollAnchorID: pair.native,
                taskScrollAnchorID: "task", attachmentScrollAnchorID: "attachment",
                linkScrollAnchorID: "link")
            state.reconcile(liveHeadingIDs: [pair.native], liveBlockIDs: [pair.native],
                            liveTaskIDs: ["task"], liveAttachmentIDs: ["attachment"],
                            liveLinkIDs: ["link"])
            XCTAssertEqual(Set(state.collapsedHeadingIDs.map { Data($0.utf8) }),
                           Set([Data(pair.native.utf8)]))
            XCTAssertEqual(state.lastVisitedBlockID.map { Data($0.utf8) }, Data(pair.native.utf8))
            XCTAssertEqual(state.outlineScrollAnchorID.map { Data($0.utf8) }, Data(pair.native.utf8))
            XCTAssertEqual(state.taskScrollAnchorID, "task")
            XCTAssertEqual(state.attachmentScrollAnchorID, "attachment")
            XCTAssertEqual(state.linkScrollAnchorID, "link")
        }
    }
}
