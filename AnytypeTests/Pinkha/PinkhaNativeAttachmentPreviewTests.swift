import AnytypeCore
import Services
import XCTest
@testable import Anytype

/// Production selection/projection with original Services values. These tests
/// deliberately do not construct PreviewRemoteItem or start a download.
/// Real window/owner/dismissal/router/provider acceptance requires the App.
@MainActor
final class PinkhaNativeAttachmentPreviewTests: XCTestCase {
    private typealias Selection = PinkhaNativeAttachmentPreview.Selection

    func testOriginalFileTypesKeepTheirActualTargetAndMetadata() throws {
        let cases: [(FileContentType, DetailsLayout)] = [
            (.file, .file), (.file, .pdf), (.image, .image),
            (.audio, .audio), (.video, .video), (.none, .basic)
        ]
        for (type, layout) in cases {
            let native = block(type: type)
            let current = details(layout: layout)
            let selection = try Selection(item: item(type: type), block: native, details: current)
            let resolved = try selection.resolve(block: native, details: current)
            XCTAssertEqual(selection.blockID, "file-block")
            XCTAssertEqual(selection.targetObjectID, "file-object")
            XCTAssertEqual(selection.targetSpaceID, "file-space")
            XCTAssertEqual(resolved.id, "file-object")
            XCTAssertEqual(resolved.spaceId, "file-space")
            XCTAssertEqual(resolved.fileContentType, type)
            XCTAssertEqual(resolved.fileName, FileDetails(objectDetails: current).fileName)
        }
    }

    func testOnlyCommittedTargetsOfferPreviewWithoutLookingUpUnreadyFiles() throws {
        let states: [BlockFileState] = [.empty, .uploading, .error, .done]
        var lookups: [String] = []
        let blocks = states.enumerated().map { block("state-\($0.offset)", state: $0.element) }
            + [block("empty-target", target: "")]
        let projection = PinkhaNativeSidebarItems(blocks: blocks, fileName: {
            lookups.append($0)
            return "Original name"
        })
        XCTAssertEqual(lookups, ["file-object"])
        XCTAssertEqual(projection.attachments.map(\.canPreviewTarget), [false, false, false, true, false])
        XCTAssertEqual(projection.attachments.map(\.targetObjectID),
            ["file-object", "file-object", "file-object", "file-object", ""])
        for state in states where state != .done {
            XCTAssertThrowsError(try Selection(item: item(state: state), block: block(state: state), details: details()))
            XCTAssertThrowsError(try Selection(item: item(), block: block(state: state), details: details()))
        }
        XCTAssertThrowsError(try Selection(item: item(target: ""), block: block(target: ""), details: details()))
        XCTAssertThrowsError(try Selection(item: item(""), block: block(""), details: details()))
    }

    func testRemovedRetargetedReplacedAndUnreadyBlocksRejectTheCapture() throws {
        let selection = try Selection(item: item(), block: block(), details: details())
        XCTAssertThrowsError(try selection.resolve(block: nil, details: details()))
        XCTAssertThrowsError(try selection.resolve(block: block("replacement-block"), details: details()))
        XCTAssertThrowsError(try selection.resolve(block: block(target: "replacement"),
                                                  details: details("replacement")))
        XCTAssertThrowsError(try selection.resolve(block: block(type: .image), details: details()))
        for state: BlockFileState in [.empty, .uploading, .error] {
            XCTAssertThrowsError(try selection.resolve(block: block(state: state), details: details()))
        }
        let text = nativeBlock("file-block", .text(.plain("Changed", contentType: .text)))
        XCTAssertThrowsError(try selection.resolve(block: text, details: details()))
        XCTAssertThrowsError(try Selection(item: item(target: "old-target"), block: block(), details: details()))
    }

    func testFreshOriginalMetadataIsUsedAfterDismissalWithoutRetargeting() throws {
        let selection = try Selection(item: item(), block: block(), details: details())
        let current = details(name: "שָׁלוֹם — English 👩🏽‍💻", layout: .image, archived: true)
        let resolved = try selection.resolve(block: block(), details: current)
        XCTAssertTrue(resolved.name.utf8.elementsEqual(current.name.utf8))
        XCTAssertEqual(resolved.fileContentType, .image)
        XCTAssertEqual(resolved.fileName, FileDetails(objectDetails: current).fileName)
        XCTAssertEqual(resolved.id, "file-object")
        XCTAssertEqual(resolved.spaceId, "file-space")
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details(space: "other-space")))
    }

    func testCanonicalEquivalentIdentityCannotChangeTheSelectedBlockFileOrSpace() throws {
        let composed = "é", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))
        let native = block("block-" + composed, target: "file-" + composed)
        let current = details("file-" + composed, space: "space-" + composed)
        let selection = try Selection(item: item("block-" + composed, target: "file-" + composed),
                                      block: native, details: current)
        XCTAssertNoThrow(try selection.resolve(block: native, details: current))
        XCTAssertThrowsError(try selection.resolve(
            block: block("block-" + decomposed, target: "file-" + composed), details: current))
        XCTAssertThrowsError(try selection.resolve(
            block: block("block-" + composed, target: "file-" + decomposed), details: current))
        XCTAssertThrowsError(try selection.resolve(block: native,
            details: details("file-" + decomposed, space: "space-" + composed)))
        XCTAssertThrowsError(try selection.resolve(block: native,
            details: details("file-" + composed, space: "space-" + decomposed)))
    }

    func testMissingMetadataNeverInventsAFileOrSpace() throws {
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: nil))
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: details(space: "")))
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: details("other")))
        let selection = try Selection(item: item(), block: block(), details: details())
        XCTAssertThrowsError(try selection.resolve(block: block(), details: nil))
        XCTAssertThrowsError(try selection.resolve(block: block(), details: .deleted))
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details("")))
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details(space: "")))
    }

    func testArchivedFilesRemainEligibleButDeletedTargetsAreRejected() throws {
        let archived = details(archived: true)
        let selection = try Selection(item: item(), block: block(), details: archived)
        XCTAssertNoThrow(try selection.resolve(block: block(), details: archived))
        XCTAssertNoThrow(try selection.resolve(block: block(), details: details()))
        XCTAssertThrowsError(try Selection(item: item(), block: block(), details: details(deleted: true)))
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details(deleted: true)))
        XCTAssertThrowsError(try selection.resolve(block: block(), details: details(archived: true, deleted: true)))
    }

    func testRepeatedFileTargetKeepsEachOriginalBlockIdentity() throws {
        let first = block("first"), second = block("second")
        let projection = PinkhaNativeSidebarItems(blocks: [first, second], fileName: { _ in "Same file" })
        XCTAssertEqual(projection.attachments.map(\.id), ["first", "second"])
        XCTAssertEqual(projection.attachments.map(\.targetObjectID), ["file-object", "file-object"])
        let selection = try Selection(item: XCTUnwrap(projection.attachments.first),
                                      block: first, details: details())
        XCTAssertNoThrow(try selection.resolve(block: first, details: details()))
        XCTAssertThrowsError(try selection.resolve(block: second, details: details()))
        XCTAssertEqual(selection.blockID, "first")
    }

    func testNativeByteChangesRefreshTheAttachmentProjection() {
        let composed = "é", decomposed = "e\u{0301}"
        let first = item("block-" + composed, target: "file-" + composed, name: "name-" + composed)
        XCTAssertEqual(first, item("block-" + composed, target: "file-" + composed, name: "name-" + composed))
        XCTAssertNotEqual(first, item("block-" + decomposed, target: "file-" + composed, name: "name-" + composed))
        XCTAssertNotEqual(first, item("block-" + composed, target: "file-" + decomposed, name: "name-" + composed))
        XCTAssertNotEqual(first, item("block-" + composed, target: "file-" + composed, name: "name-" + decomposed))
        XCTAssertNotEqual(item(name: nil), item(name: ""))
        XCTAssertEqual(item(name: nil), item(name: nil))
        XCTAssertNotEqual(item(), item(type: .image))
        XCTAssertNotEqual(item(), item(state: .uploading))
    }

    private func item(_ id: String = "file-block", target: String = "file-object",
                      name: String? = "Original name", type: FileContentType = .file,
                      state: BlockFileState = .done) -> PinkhaNativeSidebarItems.AttachmentItem {
        .init(id: id, targetObjectID: target, name: name, contentType: type, state: state)
    }

    private func block(_ id: String = "file-block", target: String = "file-object",
                       type: FileContentType = .file, state: BlockFileState = .done) -> BlockInformation {
        nativeBlock(id, .file(.init(metadata: .init(targetObjectId: target), contentType: type, state: state)))
    }

    private func nativeBlock(_ id: String, _ content: BlockContent) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
              childrenIds: [], configurationData: .init(backgroundColor: nil), fields: [:])
    }

    private func details(_ id: String = "file-object", space: String = "file-space",
                         name: String = "Original name", layout: DetailsLayout = .file,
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
