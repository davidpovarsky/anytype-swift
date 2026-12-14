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
    func testCanonicalSetKeepsOneRepresentativeAndOriginalOutlineAdmission() throws {
        for pair in identities {
            XCTAssertThrowsError(try PinkhaDocumentOutline(headings: [
                .init(id: pair.native, title: "Current", level: 1),
                .init(id: pair.alias, title: "Alias", level: 1)
            ])) { error in
                XCTAssertEqual(error as? PinkhaDocumentOutline.Error, .duplicateBlockID)
            }
            for (first, second) in [(pair.native, pair.alias), (pair.alias, pair.native)] {
                var collapsed = Set<String>()
                XCTAssertTrue(collapsed.insert(first).inserted)
                let duplicate = collapsed.insert(second)
                XCTAssertFalse(duplicate.inserted)
                XCTAssertEqual(collapsed.count, 1)
                XCTAssertEqual(Data(duplicate.memberAfterInsert.utf8), Data(first.utf8))

                // Set<String> retains one representative. These APIs can only
                // honor that representative; they cannot recover a discarded ID.
                let retainsCurrent = first.utf8.elementsEqual(pair.native.utf8)
                let expected = retainsCurrent
                    ? [pair.native, "outside"] : [pair.native, "child", "outside"]
                let value = try outline(pair.native)
                XCTAssertEqual(bytes(value.visibleRows(collapsed: collapsed).map(\.id)),
                               bytes(expected))
                var state = PinkhaSidebarState(collapsedHeadingIDs: collapsed)
                state.reconcile(liveHeadingIDs: [pair.native], liveBlockIDs: [pair.native])
                XCTAssertEqual(Set(state.collapsedHeadingIDs.map { Data($0.utf8) }),
                               retainsCurrent ? Set([Data(pair.native.utf8)]) : [])
            }
        }
    }

}
