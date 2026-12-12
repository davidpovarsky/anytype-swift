import AnytypeCore
import Services
import XCTest
@testable import Anytype

/// Exercises the production handoff with original App/Services model values.
/// Actual owner/window/dismissal/router acceptance requires the mounted App.
@MainActor
final class PinkhaNativeLinkedDocumentTests: XCTestCase {
    private typealias Selection = PinkhaNativeLinkedDocument.Selection

    func testOriginalLayoutsKeepTheirActualNativeDestinations() throws {
        let link = block()
        for layout: DetailsLayout in [.basic, .collection, .objectType, .chatDerived, .discussion] {
            let current = details(layout: layout)
            let selection = try Selection(item: item(), block: link, details: current)
            let state = try selection.resolve(block: link, details: current)
            XCTAssertEqual(state.screenData, current.screenData())
            switch (layout, state.screenData) {
            case (.basic, .editor(.page)), (.collection, .editor(.list)),
                 (.objectType, .editor(.type)), (.chatDerived, .chat), (.discussion, .discussion):
                break
            default:
                XCTFail("The link must retain its original native layout, not synthesize a page")
            }
        }
    }

    func testArchivedTargetRemainsOpenableAndDeletionAlwaysRefuses() throws {
        let archived = details(archived: true)
        let selection = try Selection(item: item(state: .archived), block: block(), details: archived)
        XCTAssertTrue(try selection.resolve(block: block(), details: archived).archived)
        XCTAssertFalse(try selection.resolve(block: block(), details: details()).archived)
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details(archived: true, deleted: true)))
        XCTAssertThrowsError(try Selection(item: item(state: .deleted), block: block(), details: archived))
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: details(deleted: true)))
    }

    func testInitialSelectionRequiresTheDisplayedOriginalBlockAndTarget() {
        XCTAssertThrowsError(try Selection(item: item(), block: block("other-block"), details: details()))
        XCTAssertThrowsError(try Selection(item: item(), block: block(target: "other-target"),
                                          details: details("other-target")))
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: details("other-target")))
        XCTAssertThrowsError(try Selection(item: item(state: .unavailable), block: block(), details: details()))
        XCTAssertThrowsError(try Selection(item: item(target: "", state: .empty),
                                          block: block(target: ""), details: details()))
    }

    func testRemovedRetargetedOrReplacedBlockCannotOpenTheOldDestination() throws {
        let selection = try Selection(item: item(), block: block(), details: details())
        XCTAssertThrowsError(try selection.resolve(block: nil, details: details()))
        XCTAssertThrowsError(try selection.resolve(block: block(target: "replacement"),
                                                  details: details("replacement")))
        XCTAssertThrowsError(try selection.resolve(block: block(target: ""), details: details()))
        let changedType = nativeBlock("link-block", .text(.plain("Ordinary text", contentType: .text)))
        XCTAssertThrowsError(try selection.resolve(block: changedType, details: details()))
        XCTAssertThrowsError(try selection.resolve(block: block("replacement-block"), details: details()))
    }

    func testCurrentMetadataRefreshUsesOriginalLayoutWithoutChangingCapturedSpace() throws {
        let selection = try Selection(item: item(), block: block(), details: details())
        let refreshed = details(name: "שם חדש — English", layout: .collection, archived: true)
        let state = try selection.resolve(block: block(), details: refreshed)
        XCTAssertEqual(state.screenData, refreshed.screenData())
        guard case .editor(.list(let data)) = state.screenData else {
            return XCTFail("Use the current original list destination")
        }
        XCTAssertEqual(data.objectId, "target-object")
        XCTAssertEqual(data.spaceId, "target-space")
        XCTAssertTrue(state.archived)
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details(space: "other-space")))
    }

    func testCanonicalEquivalentIdentityCannotRetargetAcrossTheHandoff() throws {
        let composed = "é", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))
        let selection = try Selection(
            item: item("block-" + composed, target: "target-" + composed),
            block: block("block-" + composed, target: "target-" + composed),
            details: details("target-" + composed, space: "space-" + composed))
        let valid = block("block-" + composed, target: "target-" + composed)
        let current = details("target-" + composed, space: "space-" + composed)
        XCTAssertNoThrow(try selection.resolve(block: valid, details: current))
        XCTAssertThrowsError(try selection.resolve(
            block: block("block-" + decomposed, target: "target-" + composed), details: current))
        XCTAssertThrowsError(try selection.resolve(
            block: block("block-" + composed, target: "target-" + decomposed), details: current))
        XCTAssertThrowsError(try selection.resolve(block: valid,
            details: details("target-" + decomposed, space: "space-" + composed)))
        XCTAssertThrowsError(try selection.resolve(block: valid,
            details: details("target-" + composed, space: "space-" + decomposed)))
    }

    func testUnavailableTargetMetadataNeverInventsADataRoute() throws {
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: nil))
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: details(space: "")))
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: .deleted))
        let selection = try Selection(item: item(), block: block(), details: details())
        XCTAssertThrowsError(try selection.resolve(block: block(), details: nil))
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details("")))
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details(space: "")))
    }

    func testRepeatedTargetRetainsTheSelectedOriginalLinkBlock() throws {
        let first = block("first")
        let second = block("second")
        let projection = PinkhaNativeSidebarItems(blocks: [first, second],
            linkLabel: { _ in .init(title: "Same target", archived: false, deleted: false) },
            fileName: { _ in XCTFail("Opening a link must not fetch another target"); return nil })
        let selection = try Selection(item: XCTUnwrap(projection.links.first),
                                      block: first, details: details())
        XCTAssertEqual(selection.blockID, "first")
        XCTAssertEqual(selection.targetObjectID, "target-object")
        XCTAssertNoThrow(try selection.resolve(block: first, details: details()))
        XCTAssertThrowsError(try selection.resolve(block: second, details: details()))
        XCTAssertEqual(projection.links.map(\.id), ["first", "second"])
    }

    private func item(_ id: String = "link-block", target: String = "target-object",
                      state: PinkhaNativeSidebarItems.LinkItem.TargetState = .available)
        -> PinkhaNativeSidebarItems.LinkItem {
        .init(id: id, targetObjectID: target, title: "Original title", targetState: state)
    }

    private func block(_ id: String = "link-block", target: String = "target-object") -> BlockInformation {
        nativeBlock(id, .link(.empty(targetBlockID: target)))
    }

    private func nativeBlock(_ id: String, _ content: BlockContent) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: [], configurationData: .init(backgroundColor: nil), fields: [:])
    }

    private func details(_ id: String = "target-object", space: String = "target-space",
                         name: String = "Original title", layout: DetailsLayout = .basic,
                         archived: Bool = false, deleted: Bool = false) -> ObjectDetails {
        .init(id: id, values: [
            BundledPropertyKey.spaceId.rawValue: space.protobufValue,
            BundledPropertyKey.name.rawValue: name.protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: layout.rawValue.protobufValue,
            BundledPropertyKey.isArchived.rawValue: archived.protobufValue,
            BundledPropertyKey.isDeleted.rawValue: deleted.protobufValue
        ])
    }
}
