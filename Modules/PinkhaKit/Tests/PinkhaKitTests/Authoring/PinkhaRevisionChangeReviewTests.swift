import XCTest
@testable import PinkhaKit

final class PinkhaRevisionChangeReviewTests: XCTestCase {
    private typealias Review = PinkhaRevisionChangeReview
    private typealias Presentation = PinkhaRevisionComparisonPresentation
    private let pair = Presentation.Pair(previous: "revision-before", current: "revision-after")

    func testEachSideUsesAcknowledgedRevisionAndOriginalBlock() throws {
        let presentation = try accepted(
            before: [.init(id: "paragraph", text: "הנוסח הקודם")],
            after: [.init(id: "paragraph", text: "הנוסח החדש")])
        let before = try XCTUnwrap(Review.target(blockID: "paragraph", side: .before,
            selected: pair, in: presentation))
        let after = try XCTUnwrap(Review.target(blockID: "paragraph", side: .after,
            selected: pair, in: presentation))
        XCTAssertEqual(before.revisionID, "revision-before")
        XCTAssertEqual(after.revisionID, "revision-after")
        XCTAssertEqual(before.blockID, "paragraph")
        XCTAssertEqual(after.blockID, "paragraph")
        XCTAssertEqual(before.side, .before)
        XCTAssertEqual(after.side, .after)
        XCTAssertNotEqual(before, after)
        XCTAssertEqual(presentation.changes(for: pair)?.first?.before, "הנוסח הקודם")
        XCTAssertEqual(presentation.changes(for: pair)?.first?.after, "הנוסח החדש")
    }

    func testAddedAndRemovedBlocksExposeOnlyExistingSide() throws {
        let presentation = try accepted(
            before: [.init(id: "removed", text: "הוסר"), .init(id: "retained", text: "ללא שינוי")],
            after: [.init(id: "added", text: "נוסף"), .init(id: "retained", text: "ללא שינוי")])
        XCTAssertNil(Review.target(blockID: "added", side: .before, selected: pair, in: presentation))
        XCTAssertEqual(Review.target(blockID: "added", side: .after, selected: pair,
            in: presentation)?.revisionID, pair.current)
        XCTAssertEqual(Review.target(blockID: "removed", side: .before, selected: pair,
            in: presentation)?.revisionID, pair.previous)
        XCTAssertNil(Review.target(blockID: "removed", side: .after, selected: pair, in: presentation))
        XCTAssertNil(Review.target(blockID: "retained", side: .before, selected: pair, in: presentation))
    }

    func testMovedAndEmptyTextBlocksRemainReviewable() throws {
        let presentation = try accepted(
            before: [.init(id: "empty", text: ""), .init(id: "text", text: "unchanged")],
            after: [.init(id: "text", text: "unchanged"), .init(id: "empty", text: "")])
        XCTAssertEqual(presentation.changes(for: pair)?.filter(\.moved).count, 2)
        for blockID in ["empty", "text"] {
            XCTAssertEqual(Review.target(blockID: blockID, side: .before, selected: pair,
                in: presentation)?.blockID, blockID)
            XCTAssertEqual(Review.target(blockID: blockID, side: .after, selected: pair,
                in: presentation)?.blockID, blockID)
        }
        XCTAssertEqual(presentation.changes(for: pair)?.first(where: { $0.id == "empty" })?.before, "")
    }

    func testUnknownOrAmbiguousBlockHasNoPreviewTarget() throws {
        let changes = try PinkhaRevisionComparison.changes(
            before: [.init(id: "block", text: "before")],
            after: [.init(id: "block", text: "after")])
        var presentation = Presentation()
        let request = try XCTUnwrap(presentation.begin(for: pair))
        XCTAssertTrue(presentation.complete(request, changes: changes, selected: pair))
        XCTAssertNil(Review.target(blockID: "missing", side: .before, selected: pair, in: presentation))
        XCTAssertNil(Review.target(blockID: "", side: .after, selected: pair, in: presentation))
        let duplicate = try XCTUnwrap(presentation.begin(for: pair))
        XCTAssertTrue(presentation.complete(duplicate, changes: changes + changes, selected: pair))
        XCTAssertNil(Review.target(blockID: "block", side: .before, selected: pair, in: presentation))
        XCTAssertNil(Review.target(blockID: "block", side: .after, selected: pair, in: presentation))
    }

    func testChangingPairCannotOpenPreviousResult() throws {
        var presentation = try accepted(before: [.init(id: "block", text: "before")],
            after: [.init(id: "block", text: "after")])
        let next = Presentation.Pair(previous: pair.previous, current: "another")
        let reversed = Presentation.Pair(previous: pair.current, current: pair.previous)
        XCTAssertNil(Review.target(blockID: "block", side: .before, selected: next, in: presentation))
        XCTAssertNil(Review.target(blockID: "block", side: .after, selected: reversed, in: presentation))
        let request = try XCTUnwrap(presentation.begin(for: next))
        XCTAssertNil(Review.target(blockID: "block", side: .before, selected: pair, in: presentation))
        XCTAssertNil(Review.target(blockID: "block", side: .after, selected: next, in: presentation))
        XCTAssertTrue(presentation.complete(request, changes: [], selected: next))
        XCTAssertNil(Review.target(blockID: "block", side: .after, selected: next, in: presentation))
    }

    func testCancelledFailedAndLateResultsCannotAuthorizePreview() throws {
        var presentation = Presentation()
        let changes = try PinkhaRevisionComparison.changes(
            before: [.init(id: "block", text: "before")],
            after: [.init(id: "block", text: "after")])
        XCTAssertNil(Review.target(blockID: "block", side: .before, selected: pair, in: presentation))
        let cancelled = try XCTUnwrap(presentation.begin(for: pair))
        XCTAssertTrue(presentation.cancel(cancelled))
        XCTAssertFalse(presentation.complete(cancelled, changes: changes, selected: pair))
        XCTAssertNil(Review.target(blockID: "block", side: .before, selected: pair, in: presentation))
        let failed = try XCTUnwrap(presentation.begin(for: pair))
        XCTAssertTrue(presentation.fail(failed, selected: pair))
        XCTAssertNil(Review.target(blockID: "block", side: .after, selected: pair, in: presentation))
        let current = try XCTUnwrap(presentation.begin(for: pair))
        XCTAssertTrue(presentation.complete(current, changes: changes, selected: pair))
        XCTAssertNotNil(Review.target(blockID: "block", side: .before, selected: pair, in: presentation))
        presentation.invalidate()
        XCTAssertNil(Review.target(blockID: "block", side: .before, selected: pair, in: presentation))
    }

    func testPreviewTargetPreservesExactRevisionAndBlockBytes() throws {
        let decomposedBlock = "block-e\u{0301}"
        let composedBlock = "block-é"
        let decomposedPair = Presentation.Pair(previous: "revision-e\u{0301}", current: "later-e\u{0301}")
        let composedPair = Presentation.Pair(previous: "revision-é", current: "later-é")
        let first = try accepted(before: [.init(id: decomposedBlock, text: "שָׁלוֹם")],
            after: [.init(id: decomposedBlock, text: "שָׁלוֹם 👨‍👩‍👧‍👦")], pair: decomposedPair)
        let target = try XCTUnwrap(Review.target(blockID: decomposedBlock, side: .before,
            selected: decomposedPair, in: first))
        XCTAssertEqual(Data(target.revisionID.utf8), Data(decomposedPair.previous.utf8))
        XCTAssertEqual(Data(target.blockID.utf8), Data(decomposedBlock.utf8))
        XCTAssertNil(Review.target(blockID: composedBlock, side: .before,
            selected: decomposedPair, in: first))
        XCTAssertNil(Review.target(blockID: decomposedBlock, side: .before,
            selected: composedPair, in: first))
        let second = try accepted(before: [.init(id: composedBlock, text: "before")],
            after: [.init(id: composedBlock, text: "after")], pair: composedPair)
        let other = try XCTUnwrap(Review.target(blockID: composedBlock, side: .before,
            selected: composedPair, in: second))
        XCTAssertEqual(target.revisionID, other.revisionID) // String equivalence is not identity.
        XCTAssertEqual(target.blockID, other.blockID)
        XCTAssertNotEqual(target, other)
    }

    private func accepted(before: [PinkhaRevisionTextBlock], after: [PinkhaRevisionTextBlock],
                          pair selected: Presentation.Pair? = nil) throws -> Presentation {
        let selected = selected ?? pair
        var presentation = Presentation()
        let request = try XCTUnwrap(presentation.begin(for: selected))
        let changes = try PinkhaRevisionComparison.changes(before: before, after: after)
        XCTAssertTrue(presentation.complete(request, changes: changes, selected: selected))
        return presentation
    }
}
