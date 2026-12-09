import AnytypeCore
import Foundation
import PinkhaKit
import Services
import XCTest
@testable import Anytype

/// Genuine original BlockInformation/SidebarItems/Selection values. These
/// fixtures do not mount an editor, create a Context or qualify a native route.
@MainActor
final class PinkhaNativeDocumentLinkOccurrencesTests: XCTestCase {
    private typealias Links = PinkhaDocumentLinkOccurrences

    func testOriginalLinkProjectionPreservesEveryOccurrenceAndDestinationOrder() throws {
        let first = nativeBlock("first-z", .link(.empty(targetBlockID: "target-z")))
        let nonLink = nativeBlock("paragraph", .text(.plain("Original paragraph", contentType: .text)))
        let second = nativeBlock("first-a", .link(.empty(targetBlockID: "target-a")))
        let repeated = nativeBlock("second-z", .link(.empty(targetBlockID: "target-z")))
        var lookups: [String] = []
        let original = PinkhaNativeSidebarItems(blocks: [first, nonLink, second, repeated],
            linkLabel: { link in
                lookups.append(link.targetBlockID)
                return .init(title: "מקור " + link.targetBlockID, archived: false, deleted: false)
            }, fileName: { _ in XCTFail("No file fetch belongs to link grouping"); return nil })
        let input = PinkhaNativeDocumentLinkOccurrences.input(context: context(), items: original.links)
        let projection = try Links.Projection(input: input)
        XCTAssertEqual(lookups, ["target-z", "target-a", "target-z"])
        XCTAssertEqual(original.links.map(\.id), ["first-z", "first-a", "second-z"])
        XCTAssertEqual(input.occurrences.map(\.id), original.links.map(\.id))
        XCTAssertEqual(input.occurrences.map(\.targetObjectID), original.links.map(\.targetObjectID))
        XCTAssertEqual(input.occurrences.map(\.title), original.links.map(\.title))
        XCTAssertEqual(projection.groups.map { $0.occurrences.map(\.id) },
                       [["first-z", "second-z"], ["first-a"]])
        XCTAssertEqual(input.occurrences.map(\.canOpenTarget), original.links.map(\.canOpenTarget))
    }

    func testOriginalEmptyUnavailableArchivedAndDeletedStatesStayNavigableOccurrences() throws {
        let targets = ["", "missing", "archived", "deleted", "live", ""]
        let blocks = targets.enumerated().map { nativeBlock("link-\($0.offset)", .link(.empty(targetBlockID: $0.element))) }
        let original = PinkhaNativeSidebarItems(blocks: blocks, linkLabel: { link in
            guard link.targetBlockID != "missing" else { return nil }
            return .init(title: "Actual cached label", archived: link.targetBlockID == "archived",
                         deleted: link.targetBlockID == "deleted")
        }, fileName: { _ in nil })
        let input = PinkhaNativeDocumentLinkOccurrences.input(context: context(), items: original.links)
        XCTAssertEqual(input.occurrences.map(\.targetState), [.empty, .unavailable, .archived, .deleted, .available, .empty])
        XCTAssertEqual(input.occurrences.map(\.canOpenTarget), [false, false, true, false, true, false])
        let projection = try Links.Projection(input: input)
        XCTAssertEqual(projection.groups.count, 6, "Empty original blocks have no shared destination")
        for group in projection.groups {
            var review = Links.Review(projection: projection)
            let select = try XCTUnwrap(review.action(.group(group.id)))
            _ = try review.perform(select, current: { input })
            XCTAssertNotNil(review.action(.reveal), "Unavailable targets must not remove their source occurrence")
            let occurrence = try XCTUnwrap(review.selectedOccurrence)
            XCTAssertEqual(review.action(.open) != nil, occurrence.canOpenTarget)
            let exact = try PinkhaNativeDocumentLinkOccurrences.originalItem(occurrence,
                in: original.links, context: input.context)
            XCTAssertTrue(exact.id.utf8.elementsEqual(occurrence.id.utf8))
        }
    }

    func testSelectedRepeatedOccurrenceKeepsTheOriginalNativeLayoutAndBlockIdentity() throws {
        let blocks = [nativeBlock("first", .link(.empty(targetBlockID: "target"))),
                      nativeBlock("second", .link(.empty(targetBlockID: "target")))]
        let currentDetails = details("target", layout: .collection, archived: true)
        let original = PinkhaNativeSidebarItems(blocks: blocks, linkLabel: { link in
            let state = BlockLinkState(details: currentDetails, blockLink: link)
            return .init(title: state.titleText, archived: state.archived, deleted: state.deleted)
        }, fileName: { _ in nil })
        let input = PinkhaNativeDocumentLinkOccurrences.input(context: context(), items: original.links)
        var review = Links.Review(projection: try .init(input: input))
        _ = try review.perform(XCTUnwrap(review.action(.group(0))), current: { input })
        _ = try review.perform(XCTUnwrap(review.action(.next)), current: { input })
        let effect = try review.perform(XCTUnwrap(review.action(.open)), current: { input })
        guard case .open(let occurrence) = effect else { return XCTFail("Expected an explicit open selection") }
        let item = try PinkhaNativeDocumentLinkOccurrences.originalItem(occurrence,
            in: original.links, context: input.context)
        XCTAssertEqual(item.id, "second")
        let selection = try PinkhaNativeLinkedDocument.Selection(item: item, block: blocks[1], details: currentDetails)
        XCTAssertEqual(selection.blockID, "second")
        XCTAssertEqual(selection.targetObjectID, "target")
        let state = try selection.resolve(block: blocks[1], details: currentDetails)
        XCTAssertEqual(state.screenData, currentDetails.screenData())
        guard case .editor(.list(let route)) = state.screenData else { return XCTFail("Keep original collection route") }
        XCTAssertEqual(route.objectId, "target"); XCTAssertEqual(route.spaceId, "target-space")
        XCTAssertTrue(state.archived)
        XCTAssertThrowsError(try selection.resolve(block: blocks[0], details: currentDetails))
        XCTAssertThrowsError(try selection.resolve(block: blocks[1], details: details("target", deleted: true)))
    }

    func testNativeRetargetRemovalAndOtherRowUpdatesRetireTheCompleteReview() throws {
        let initialBlocks = [nativeBlock("selected", .link(.empty(targetBlockID: "target"))),
                             nativeBlock("other", .link(.empty(targetBlockID: "other-target")))]
        func project(_ blocks: [BlockInformation], deleted: Bool = false) -> [PinkhaNativeSidebarItems.LinkItem] {
            PinkhaNativeSidebarItems(blocks: blocks, linkLabel: {
                .init(title: $0.targetBlockID, archived: false, deleted: deleted && $0.targetBlockID == "other-target")
            }, fileName: { _ in nil }).links
        }
        let original = project(initialBlocks)
        let scope = context()
        let input = PinkhaNativeDocumentLinkOccurrences.input(context: scope, items: original)
        let changed = [
            project([initialBlocks[0]]),
            project(Array(initialBlocks.reversed())),
            project([initialBlocks[0], nativeBlock("other", .link(.empty(targetBlockID: "new-target")))]),
            project(initialBlocks, deleted: true)
        ]
        for items in changed {
            var review = Links.Review(projection: try .init(input: input))
            _ = try review.perform(XCTUnwrap(review.action(.group(0))), current: { input })
            let open = try XCTUnwrap(review.action(.open))
            let current = PinkhaNativeDocumentLinkOccurrences.input(context: scope, items: items)
            XCTAssertThrowsError(try review.perform(open, current: { current }))
            XCTAssertTrue(review.isRetired)
        }
        let retargeted = project([nativeBlock("selected", .link(.empty(targetBlockID: "new-target")))])
        XCTAssertThrowsError(try PinkhaNativeDocumentLinkOccurrences.originalItem(input.occurrences[0],
            in: retargeted, context: scope))
    }

    func testOriginalUTF8TargetsAndLabelsRemainExactInTheConsumerWitness() throws {
        let composed = "é", decomposed = "e\u{0301}"
        let blocks = [nativeBlock("first", .link(.empty(targetBlockID: composed))),
                      nativeBlock("second", .link(.empty(targetBlockID: decomposed)))]
        func project(title: String) -> [PinkhaNativeSidebarItems.LinkItem] {
            PinkhaNativeSidebarItems(blocks: blocks,
                linkLabel: { _ in .init(title: title, archived: false, deleted: false) },
                fileName: { _ in nil }).links
        }
        let original = project(title: composed), renamed = project(title: decomposed)
        XCTAssertEqual(original, renamed, "Original title equality is Unicode-normalized; the complete new witness must be stricter")
        let scope = context()
        let before = PinkhaNativeDocumentLinkOccurrences.input(context: scope, items: original)
        let after = PinkhaNativeDocumentLinkOccurrences.input(context: scope, items: renamed)
        XCTAssertNotEqual(before, after)
        let projection = try Links.Projection(input: before)
        XCTAssertEqual(projection.groups.count, 2)
        XCTAssertEqual(Data(projection.groups[0].targetObjectID.utf8), Data(composed.utf8))
        XCTAssertEqual(Data(projection.groups[1].targetObjectID.utf8), Data(decomposed.utf8))
        XCTAssertThrowsError(try PinkhaNativeDocumentLinkOccurrences.originalItem(before.occurrences[0],
            in: renamed, context: scope))
        var review = Links.Review(projection: projection)
        _ = try review.perform(XCTUnwrap(review.action(.group(0))), current: { before })
        let action = try XCTUnwrap(review.action(.reveal))
        XCTAssertThrowsError(try review.perform(action, current: { after }))
        XCTAssertTrue(review.isRetired)
    }

    func testOriginalKeyboardOrderUsesEveryRetainedOccurrenceWithoutWrapping() throws {
        let blocks = [
            nativeBlock("b", .link(.empty(targetBlockID: "same"))),
            nativeBlock("between", .link(.empty(targetBlockID: "other"))),
            nativeBlock("a", .link(.empty(targetBlockID: "same"))),
            nativeBlock("c", .link(.empty(targetBlockID: "same")))
        ]
        let original = PinkhaNativeSidebarItems(blocks: blocks, linkLabel: { _ in nil }, fileName: { _ in nil })
        let input = PinkhaNativeDocumentLinkOccurrences.input(context: context(), items: original.links)
        let projection = try Links.Projection(input: input)
        let group = try XCTUnwrap(projection.groups.first)
        let rotor = group.occurrences.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.title ?? "Link") }
        XCTAssertEqual(rotor.map(\.id), ["b", "a", "c"])
        let ids = rotor.map(\.id)
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "b", direction: .next, orderedIDs: ids), "a")
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "a", direction: .next, orderedIDs: ids), "c")
        XCTAssertEqual(PinkhaSidebarItemNavigation.target(from: "c", direction: .previous, orderedIDs: ids), "a")
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "b", direction: .previous, orderedIDs: ids))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "c", direction: .next, orderedIDs: ids))
        XCTAssertNil(PinkhaSidebarItemNavigation.target(from: "between", direction: .next, orderedIDs: ids))
        XCTAssertEqual(group.occurrences.map(\.targetState), [.unavailable, .unavailable, .unavailable])
    }

    private func context() -> Links.Context {
        .init(accountID: "account", spaceID: "source-space", objectID: "source-document", windowID: "window",
              sessionID: UUID(uuidString: "30000000-0000-0000-0000-000000000001")!,
              generation: UUID(uuidString: "40000000-0000-0000-0000-000000000001")!)
    }

    private func nativeBlock(_ id: String, _ content: BlockContent) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: [], configurationData: .init(backgroundColor: nil), fields: [:])
    }

    private func details(_ id: String, layout: DetailsLayout = .basic,
                         archived: Bool = false, deleted: Bool = false) -> ObjectDetails {
        .init(id: id, values: [
            BundledPropertyKey.spaceId.rawValue: "target-space".protobufValue,
            BundledPropertyKey.name.rawValue: "מקור native".protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: layout.rawValue.protobufValue,
            BundledPropertyKey.isArchived.rawValue: archived.protobufValue,
            BundledPropertyKey.isDeleted.rawValue: deleted.protobufValue
        ])
    }
}
