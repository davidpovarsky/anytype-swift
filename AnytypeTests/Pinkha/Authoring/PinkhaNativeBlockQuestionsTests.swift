import Foundation
import XCTest
import Services
import PinkhaKit
import SwiftProtobuf
@testable import Anytype

/// These fixtures use actual App BlockInformation, original traversal/converter,
/// and the production menu/presentation state. They are not a mounted editor,
/// native writer, save receipt, or iPad/iPhone acceptance substitute.
final class PinkhaNativeBlockQuestionsTests: XCTestCase {
    private let generation = UUID(uuidString: "9DF723D8-2A12-48F1-9221-F53B4DB57CAA")!

    @MainActor
    func testCapturedBlockUsesExactNativePathAndRetainsFullOriginalValue() throws {
        let native = fixture(text: "קושיה על המקור e\u{0301}")
        let value = try capture(native)
        XCTAssertEqual(value.scope.spaceID, "space")
        XCTAssertEqual(value.scope.objectID, "document")
        XCTAssertEqual(value.scope.blockID, "selected")
        XCTAssertEqual(value.path, ["document", "parent", "selected"])
        XCTAssertEqual(value.block, try XCTUnwrap(native.first { $0.id == "selected" }))
        XCTAssertTrue(value.matches(try capture(native)))
    }

    @MainActor
    func testEmptyMultipleRootAndUnreachableSelectionsAreRejected() throws {
        let native = fixture()
        XCTAssertThrowsError(try capture(native, selectedIDs: []))
        XCTAssertThrowsError(try capture(native, selectedIDs: ["selected", "other"]))
        XCTAssertThrowsError(try capture(native, selectedIDs: ["document"]))
        let withOrphan = native + [block("unreferenced", .text(.plain("Not a native child", contentType: .text)))]
        XCTAssertThrowsError(try capture(withOrphan, selectedIDs: ["unreferenced"]))
    }

    @MainActor
    func testSelectedModelWithSameIDButChangedLiveBlockCannotBeCaptured() throws {
        let old = fixture(text: "Old native paragraph")
        let current = fixture(text: "New native paragraph")
        let traversal = try tree(current)
        let selected = try XCTUnwrap(old.first { $0.id == "selected" })
        XCTAssertThrowsError(try PinkhaNativeBlockQuestions.Snapshot(spaceID: "space", objectID: "document",
            selected: [selected], traversal: traversal))
    }

    @MainActor
    func testMenuRequestConsumesOnceAndDoesNotGrantAReusableOperation() throws {
        let value = try capture(fixture())
        var request = PinkhaNativeBlockQuestions.MenuRequest(snapshot: value, generation: generation)
        try request.consume(current: value, generation: generation, selectedIDs: ["selected"])
        XCTAssertTrue(request.isRetired)
        XCTAssertThrowsError(try request.consume(current: value, generation: generation, selectedIDs: ["selected"]))
    }

    @MainActor
    func testReselectionOfTheSameBlockRetiresTheOldMenuGeneration() throws {
        let value = try capture(fixture())
        var request = PinkhaNativeBlockQuestions.MenuRequest(snapshot: value, generation: generation)
        XCTAssertThrowsError(try request.consume(current: value, generation: UUID(), selectedIDs: ["selected"]))
        XCTAssertTrue(request.isRetired)
        XCTAssertThrowsError(try request.consume(current: value, generation: generation, selectedIDs: ["selected"]))
    }

    @MainActor
    func testChangedOrMultipleCurrentSelectionCannotUseTheCapturedMenu() throws {
        let value = try capture(fixture())
        for selected in [[], ["other"], ["selected", "other"], ["selected", "selected"]] {
            var request = PinkhaNativeBlockQuestions.MenuRequest(snapshot: value, generation: generation)
            XCTAssertThrowsError(try request.consume(current: value, generation: generation, selectedIDs: selected))
            XCTAssertTrue(request.isRetired)
        }
    }

    @MainActor
    func testOriginalIdentityBytesRejectCanonicalEquivalentCurrentSelection() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        let native = fixture(selectedID: composed)
        let value = try capture(native, selectedIDs: [composed])
        var request = PinkhaNativeBlockQuestions.MenuRequest(snapshot: value, generation: generation)
        XCTAssertEqual(composed, decomposed)
        XCTAssertThrowsError(try request.consume(current: value, generation: generation, selectedIDs: [decomposed]))
        let differentSpace = try capture(native, selectedIDs: [composed], spaceID: "other-space")
        XCTAssertFalse(value.matches(differentSpace))
    }

    @MainActor
    func testNativePayloadTextAndUnknownMarksAreNotReducedToDisplayEquality() throws {
        var first = BlockText.plain("\u{00e9}", contentType: .text)
        first.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x01]))
        var second = first
        second.marks = try .init(serializedBytes: Data([0xA0, 0x06, 0x02]))
        let original = try capture(fixture(content: .text(first)))
        let changedMarks = try capture(fixture(content: .text(second)))
        let changedText = try capture(fixture(text: "e\u{0301}"))
        XCTAssertFalse(original.matches(changedMarks))
        XCTAssertFalse(original.matches(changedText))
        guard case .text(let retained) = original.block.content else {
            return XCTFail("The original text block must be retained.")
        }
        XCTAssertEqual(try retained.marks.serializedData(), Data([0xA0, 0x06, 0x01]))
    }

    @MainActor
    func testDeterministicNativeFieldsAndConfigurationArePartOfTheWitness() throws {
        let text: Google_Protobuf_Value = .with { $0.stringValue = "\u{00e9}" }
        let count: Google_Protobuf_Value = .with { $0.numberValue = 17 }
        var fields: [String: Google_Protobuf_Value] = [:]
        fields["z"] = text; fields["a"] = count
        var reordered: [String: Google_Protobuf_Value] = [:]
        reordered["a"] = count; reordered["z"] = text
        let original = try capture(fixture(parentID: "parent", fields: fields))
        XCTAssertTrue(original.matches(try capture(fixture(parentID: "parent", fields: reordered))))
        reordered["z"] = .with { $0.stringValue = "e\u{0301}" }
        XCTAssertFalse(original.matches(try capture(fixture(parentID: "parent", fields: reordered))))
        XCTAssertFalse(original.matches(try capture(fixture(parentID: nil, fields: fields))))
    }

    @MainActor
    func testSameBlockPayloadChangeInvalidatesInitialMenuButNotAcknowledgedMetadataPath() throws {
        let original = try capture(fixture())
        let fields: [String: Google_Protobuf_Value] = ["original-question-metadata": .with { $0.stringValue = "updated" }]
        let updatedBlocks = fixture(fields: fields)
        let updated = try capture(updatedBlocks)
        XCTAssertFalse(original.matches(updated), "A retained menu must compare the original complete block.")
        var request = PinkhaNativeBlockQuestions.MenuRequest(snapshot: original, generation: generation)
        XCTAssertThrowsError(try request.consume(current: updated, generation: generation, selectedIDs: ["selected"]))
        XCTAssertNoThrow(try original.validateLivePath(tree(updatedBlocks)),
            "A later acknowledged metadata change does not replace the same live original block.")
    }

    @MainActor
    func testOriginalNativeMoveChangesTheCapturedPathAndRejectsTheOldTarget() throws {
        let original = try capture(fixture())
        let moved = [
            block("document", .text(.empty(contentType: .title)), children: ["parent", "new-parent"]),
            block("parent", .text(.plain("Old parent", contentType: .text)), children: ["other"]),
            block("new-parent", .text(.plain("New parent", contentType: .text)), children: ["selected"]),
            block("selected", .text(.plain("Original paragraph", contentType: .text)), children: ["child"]),
            block("child", .text(.plain("Nested", contentType: .text))),
            block("other", .text(.plain("Other", contentType: .text)))
        ]
        XCTAssertThrowsError(try original.validateLivePath(tree(moved)))
        let current = try capture(moved)
        XCTAssertEqual(current.path, ["document", "new-parent", "selected"])
        XCTAssertFalse(original.matches(current))
    }

    @MainActor
    func testDeletedOrNativeSplitDestinationDoesNotReuseTheOldBlockIdentity() throws {
        let original = try capture(fixture())
        let split = fixture(selectedID: "new-native-block")
        XCTAssertThrowsError(try original.validateLivePath(tree(split)))
        let splitCapture = try capture(split, selectedIDs: ["new-native-block"])
        XCTAssertFalse(original.matches(splitCapture))
        var missing = fixture()
        missing.removeAll { $0.id == "selected" }
        XCTAssertThrowsError(try tree(missing))
    }

    @MainActor
    func testDuplicateEdgesCyclesAndCanonicalAliasesCannotBecomeAValidNativePath() throws {
        var duplicate = fixture()
        duplicate[1] = block("parent", .text(.plain("Parent", contentType: .text)),
            children: ["selected", "selected", "other"])
        XCTAssertThrowsError(try capture(duplicate))
        var cycle = fixture()
        let child = try XCTUnwrap(cycle.firstIndex { $0.id == "child" })
        cycle[child] = block("child", .text(.plain("Nested", contentType: .text)), children: ["parent"])
        XCTAssertThrowsError(try capture(cycle))
        let aliases = [
            block("document", .text(.empty(contentType: .title)), children: ["\u{00e9}", "e\u{0301}"]),
            block("\u{00e9}", .text(.plain("First", contentType: .text))),
            block("e\u{0301}", .text(.plain("Second", contentType: .text)))
        ]
        XCTAssertThrowsError(try capture(aliases, selectedIDs: ["\u{00e9}"]))
    }

    @MainActor
    func testExplicitMenuRetirementCannotBeReversedByTheOriginalValueReturning() throws {
        let value = try capture(fixture())
        var request = PinkhaNativeBlockQuestions.MenuRequest(snapshot: value, generation: generation)
        request.retire()
        request.retire()
        XCTAssertThrowsError(try request.consume(current: value, generation: generation, selectedIDs: ["selected"]))
    }

    @MainActor
    func testCapturedBlockCanEditGuardPreservesDefaultAuthorizationAndNeverUpgradesReadOnly() {
        var calls = 0
        func original(_ result: Bool) -> Bool { calls += 1; return result }
        XCTAssertTrue(PinkhaNativeBlockQuestions.admitsEdit(explicitCaptureIsCurrent: nil,
            originalAuthorization: original(true)))
        XCTAssertFalse(PinkhaNativeBlockQuestions.admitsEdit(explicitCaptureIsCurrent: nil,
            originalAuthorization: original(false)))
        XCTAssertTrue(PinkhaNativeBlockQuestions.admitsEdit(explicitCaptureIsCurrent: true,
            originalAuthorization: original(true)))
        XCTAssertFalse(PinkhaNativeBlockQuestions.admitsEdit(explicitCaptureIsCurrent: true,
            originalAuthorization: original(false)))
        XCTAssertEqual(calls, 4)
        XCTAssertFalse(PinkhaNativeBlockQuestions.admitsEdit(explicitCaptureIsCurrent: false,
            originalAuthorization: original(true)))
        XCTAssertEqual(calls, 4, "A retired captured context must stop before the original write gate.")
    }

    @MainActor
    func testReadTicketBlocksDuplicateReadAndPresentationUntilActualReadCompletion() throws {
        var presentation = PinkhaBlockQuestionPresentation()
        let read = try XCTUnwrap(presentation.beginRead())
        XCTAssertTrue(presentation.acceptsRead(read))
        XCTAssertNil(presentation.beginRead())
        XCTAssertFalse(presentation.present(.create))
        XCTAssertFalse(presentation.finishRead(UUID()))
        XCTAssertTrue(presentation.acceptsRead(read))
        XCTAssertTrue(presentation.finishRead(read))
        XCTAssertFalse(presentation.acceptsRead(read))
        XCTAssertTrue(presentation.present(.create))
        XCTAssertNil(presentation.beginRead(), "A child retains the original presentation slot.")
    }

    @MainActor
    func testOldReadCompletionCannotFinishANewerRead() throws {
        var presentation = PinkhaBlockQuestionPresentation()
        let first = try XCTUnwrap(presentation.beginRead())
        XCTAssertTrue(presentation.finishRead(first))
        let second = try XCTUnwrap(presentation.beginRead())
        XCTAssertNotEqual(first, second)
        XCTAssertFalse(presentation.acceptsRead(first))
        XCTAssertFalse(presentation.finishRead(first))
        XCTAssertTrue(presentation.acceptsRead(second))
        XCTAssertTrue(presentation.finishRead(second))
    }

    @MainActor
    func testHideRequestKeepsChildUntilMatchingActualDismissal() throws {
        var presentation = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(presentation.present(.create))
        let child = try XCTUnwrap(presentation.child)
        presentation.hide(child.id)
        XCTAssertNil(presentation.presentedChild)
        XCTAssertEqual(presentation.child?.id, child.id)
        XCTAssertFalse(presentation.present(.create))
        XCTAssertNil(presentation.beginRead())
        XCTAssertFalse(presentation.didDismiss(UUID()))
        XCTAssertEqual(presentation.child?.id, child.id)
        XCTAssertTrue(presentation.didDismiss(child.id))
        XCTAssertNil(presentation.child)
        XCTAssertFalse(presentation.didDismiss(child.id), "The same dismissal cannot refresh twice.")
        XCTAssertNotNil(presentation.beginRead())
    }

    @MainActor
    func testOldDismissalCannotRetireTheNextOriginalEditor() throws {
        var presentation = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(presentation.present(.create))
        let old = try XCTUnwrap(presentation.child).id
        XCTAssertTrue(presentation.didDismiss(old))
        XCTAssertTrue(presentation.present(.create))
        let current = try XCTUnwrap(presentation.child).id
        presentation.hide(old)
        XCTAssertEqual(presentation.presentedChild?.id, current)
        XCTAssertFalse(presentation.didDismiss(old))
        XCTAssertEqual(presentation.child?.id, current)
    }

    @MainActor
    func testRetiredParentRejectsLateReadsErrorsAndNewChildPresentations() throws {
        var presentation = PinkhaBlockQuestionPresentation()
        let read = try XCTUnwrap(presentation.beginRead())
        presentation.retire()
        presentation.retire()
        XCTAssertFalse(presentation.acceptsRead(read))
        XCTAssertFalse(presentation.finishRead(read))
        XCTAssertNil(presentation.beginRead())
        XCTAssertFalse(presentation.present(.create))
        XCTAssertNil(presentation.child)
        XCTAssertNil(presentation.presentedChild)
        XCTAssertTrue(presentation.isRetired)
    }

    @MainActor
    func testRetiringAVisibleChildCannotBeUndoneByItsDismissalCallback() throws {
        var presentation = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(presentation.present(.create))
        let id = try XCTUnwrap(presentation.child).id
        presentation.retire()
        presentation.hide(id)
        XCTAssertFalse(presentation.didDismiss(id))
        XCTAssertNil(presentation.beginRead())
        XCTAssertFalse(presentation.present(.create))
    }

    @MainActor
    func testReviewAndEditPresentationKeepTheEntireOriginalQuestionValue() throws {
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "document", blockID: "selected",
            text: "הקושיה המקורית", kind: .unfinishedAnswer, state: .resolved,
            resolution: "תירוץ מלא", createdAt: Date(timeIntervalSince1970: 100),
            updatedAt: Date(timeIntervalSince1970: 200))
        var presentation = PinkhaBlockQuestionPresentation()
        XCTAssertTrue(presentation.present(.review(question)))
        let review = try XCTUnwrap(presentation.child)
        guard case .review(let reviewed) = review.destination else { return XCTFail("Expected original review value.") }
        XCTAssertEqual(reviewed, question)
        presentation.hide(review.id)
        XCTAssertFalse(presentation.present(.edit(question)), "An edit must wait for the old actual dismissal.")
        XCTAssertTrue(presentation.didDismiss(review.id))
        XCTAssertTrue(presentation.present(.edit(question)))
        let edit = try XCTUnwrap(presentation.child)
        guard case .edit(let expected) = edit.destination else { return XCTFail("Expected original edit/CAS value.") }
        XCTAssertEqual(expected, question)
        XCTAssertNotEqual(review.id, edit.id)
    }

    @MainActor
    private func capture(_ blocks: [BlockInformation], selectedIDs: [String] = ["selected"],
                         spaceID: String = "space") throws -> PinkhaNativeBlockQuestions.Snapshot {
        let selected = try selectedIDs.map { id in
            try XCTUnwrap(blocks.first { $0.id.utf8.elementsEqual(id.utf8) })
        }
        return try .init(spaceID: spaceID, objectID: "document", selected: selected, traversal: tree(blocks))
    }

    private func tree(_ blocks: [BlockInformation]) throws -> PinkhaNativeBlockTraversal {
        try .init(rootID: "document", lookup: { id in
            blocks.first { $0.id.utf8.elementsEqual(id.utf8) }
        })
    }

    private func fixture(selectedID: String = "selected", text: String = "Original paragraph",
                         content: BlockContent? = nil, parentID: String? = "parent",
                         fields: [String: Google_Protobuf_Value] = [:]) -> [BlockInformation] {
        [
            block("document", .text(.empty(contentType: .title)), children: ["parent"]),
            block("parent", .text(.plain("Parent", contentType: .text)), children: [selectedID, "other"]),
            block(selectedID, content ?? .text(.plain(text, contentType: .text)), children: ["child"],
                parentID: parentID, fields: fields),
            block("child", .text(.plain("Nested", contentType: .text))),
            block("other", .text(.plain("Other", contentType: .text)))
        ]
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = [],
                       parentID: String? = nil, fields: [String: Google_Protobuf_Value] = [:]) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(parentId: parentID, backgroundColor: nil), fields: fields)
    }
}
