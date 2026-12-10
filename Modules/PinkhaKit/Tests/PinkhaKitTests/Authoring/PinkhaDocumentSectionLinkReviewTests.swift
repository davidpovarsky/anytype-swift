import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentSectionLinkReviewTests: XCTestCase {
    private typealias Review = PinkhaDocumentSectionLinkReview
    private typealias Links = PinkhaDocumentLinkOccurrences

    func testChapterProjectionRetainsTheCompleteOriginalReviewAndFirstVisibleDestinationOrder() throws {
        let value = try input()
        let review = try Review(input: value)
        XCTAssertEqual(review.original.projection.input, value.links)
        XCTAssertEqual(review.original.projection.input.occurrences.map(\.id), ["pre", "x1", "x2", "x3", "outside"])
        XCTAssertEqual(review.groups.map(\.originalGroupIndex), [1, 0])
        XCTAssertEqual(review.groups.map { $0.occurrences.map(\.id) }, [["x1"], ["x2", "x3"]])
        XCTAssertEqual(review.input.section.orderedBlockIDs, ["h", "x1", "nested", "x2", "x3"])
        XCTAssertNil(review.selectedGroup)
        XCTAssertNil(review.selectedOccurrence)
    }

    func testGroupSelectionMapsItsFirstVisibleOccurrencePastAnOutsideDocumentOccurrence() throws {
        let value = try input()
        var review = try Review(input: value)
        XCTAssertEqual(review.groups[1].originalOccurrenceIndexes, [1, 2])
        XCTAssertEqual(try apply(.group(1), to: &review, current: value), .selectionChanged)
        XCTAssertEqual(review.original.selectedGroupIndex, 0)
        XCTAssertEqual(review.original.selectedOccurrenceIndex, 1)
        XCTAssertEqual(review.selectedGroupIndex, 1)
        XCTAssertEqual(review.selectedOccurrenceIndex, 0)
        XCTAssertEqual(review.selectedOccurrence?.id, "x2")
        XCTAssertNil(review.action(.previous))
    }

    func testInternalOriginalGroupAndOccurrenceSelectionReadsTheCompleteInputOnce() throws {
        let value = try input()
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(1)))
        var reads = 0
        let effect = try review.perform(action) {
            reads += 1
            XCTAssertEqual(value.links.occurrences.count, 5)
            return value
        }
        XCTAssertEqual(reads, 1)
        XCTAssertEqual(effect, .selectionChanged)
        XCTAssertEqual(review.selectedOccurrence?.id, "x2")
        XCTAssertEqual(review.original.selectedOccurrence?.id, "x2")
    }

    func testDirectSelectionUsesTheOriginalOccurrenceIndexAndNeverChangesTheFullProjection() throws {
        let value = try input()
        var review = try Review(input: value)
        _ = try apply(.group(1), to: &review, current: value)
        _ = try apply(.occurrence(1), to: &review, current: value)
        XCTAssertEqual(review.selectedOccurrence?.id, "x3")
        XCTAssertEqual(review.original.selectedOccurrenceIndex, 2)
        XCTAssertEqual(review.original.projection.input, value.links)
        XCTAssertNil(review.action(.occurrence(-1)))
        XCTAssertNil(review.action(.occurrence(2)))
        XCTAssertNil(review.action(.group(2)))
    }

    func testPreviousNextDoNotWrapOrSkipAnUnavailableOriginalOccurrence() throws {
        let value = try input()
        var review = try Review(input: value)
        _ = try apply(.group(1), to: &review, current: value)
        XCTAssertNil(review.action(.previous))
        _ = try apply(.next, to: &review, current: value)
        XCTAssertEqual(review.selectedOccurrence?.id, "x3")
        XCTAssertEqual(review.selectedOccurrence?.targetState, .unavailable)
        XCTAssertNil(review.action(.open))
        XCTAssertNotNil(review.action(.reveal))
        XCTAssertNil(review.action(.next))
        _ = try apply(.previous, to: &review, current: value)
        XCTAssertEqual(review.selectedOccurrence?.id, "x2")
        XCTAssertEqual(review.original.selectedOccurrenceIndex, 1)
    }

    func testDestinationsReturnsToChapterGroupsWithoutEmittingANativeEffect() throws {
        let value = try input()
        var review = try Review(input: value)
        _ = try apply(.group(1), to: &review, current: value)
        XCTAssertEqual(try apply(.destinations, to: &review, current: value), .selectionChanged)
        XCTAssertNil(review.selectedGroup)
        XCTAssertNil(review.original.selectedGroup)
        XCTAssertEqual(review.groups.count, 2)
        XCTAssertEqual(review.input.section.root.id, "h")
        XCTAssertNil(review.action(.destinations))
    }

    func testRevealAndOpenReturnTheExactOriginalSelectedOccurrence() throws {
        let value = try input()
        var review = try Review(input: value)
        _ = try apply(.group(1), to: &review, current: value)
        let selected = try XCTUnwrap(value.links.occurrences.first { $0.id == "x2" })
        XCTAssertEqual(try apply(.reveal, to: &review, current: value), .reveal(selected))
        XCTAssertEqual(try apply(.open, to: &review, current: value), .open(selected))
        XCTAssertEqual(review.selectedOccurrence, selected)
        XCTAssertEqual(review.original.projection.input.occurrences.count, 5)
    }

    func testEmptyTargetsStaySeparateAndArchivedDeletedStatesKeepOriginalOpenRules() throws {
        let rows = [row("pre", "shared"), row("x1", "", state: .empty),
                    row("x2", "", state: .empty), row("x3", "archived", state: .archived),
                    row("outside", "deleted", state: .deleted)]
        let value = try input(occurrences: rows, heading: "a")
        var review = try Review(input: value)
        XCTAssertEqual(review.groups.count, 4)
        XCTAssertEqual(review.groups[0].occurrences.map(\.id), ["x1"])
        XCTAssertEqual(review.groups[1].occurrences.map(\.id), ["x2"])
        _ = try apply(.group(0), to: &review, current: value)
        XCTAssertNil(review.action(.open))
        XCTAssertNotNil(review.action(.reveal))
        _ = try apply(.group(2), to: &review, current: value)
        XCTAssertEqual(review.selectedOccurrence?.targetState, .archived)
        XCTAssertNotNil(review.action(.open))
        _ = try apply(.group(3), to: &review, current: value)
        XCTAssertEqual(review.selectedOccurrence?.targetState, .deleted)
        XCTAssertNil(review.action(.open))
        XCTAssertNotNil(review.action(.reveal))
    }

    func testCanonicallyEquivalentTargetIDsRemainDistinctOriginalGroups() throws {
        let rows = [row("pre", "outside"), row("x1", "e\u{0301}"),
                    row("x2", "é"), row("x3", "e\u{0301}"), row("outside", "outside")]
        let value = try input(occurrences: rows)
        let review = try Review(input: value)
        XCTAssertEqual("e\u{0301}", "é")
        XCTAssertNotEqual(Data("e\u{0301}".utf8), Data("é".utf8))
        XCTAssertEqual(review.groups.count, 2)
        XCTAssertEqual(review.groups[0].occurrences.map(\.id), ["x1", "x3"])
        XCTAssertEqual(review.groups[1].occurrences.map(\.id), ["x2"])
        XCTAssertEqual(review.original.projection.groups.count, 3)
    }

    func testChapterIdentityUsesRawUTF8AndCannotAdmitAnotherSpelling() throws {
        let headings = [heading("a", 1), heading("e\u{0301}", 2), heading("z", 2)]
        let order = ["pre", "a", "e\u{0301}", "x1", "x2", "x3", "z", "outside"]
        let exact = try input(order: order, headings: headings, heading: "e\u{0301}")
        XCTAssertEqual(Data(exact.section.root.id.utf8), Data("e\u{0301}".utf8))
        XCTAssertThrowsError(try input(order: order, headings: headings, heading: "é"))
    }

    func testOriginalInvalidOccurrenceStateOutsideTheChapterIsStillRejected() throws {
        var rows = standardRows()
        rows[0] = row("pre", "", state: .available)
        let value = try input(occurrences: rows)
        XCTAssertThrowsError(try Review(input: value)) { error in
            XCTAssertEqual(error as? Links.Failure, .invalidOccurrence)
        }
    }

    func testFullOccurrenceOrderMustMatchTheOriginalContentsLinkProjection() throws {
        let original = try input()
        let swapped = Links.Input(context: original.links.context,
            occurrences: [original.links.occurrences[1], original.links.occurrences[0]]
                + Array(original.links.occurrences.dropFirst(2)))
        XCTAssertThrowsError(try Review.Input(links: swapped, contents: original.contents, headingID: "h")) {
            XCTAssertEqual($0 as? Review.Failure, .inconsistentLinks)
        }
    }

    func testChangedOutsideOccurrenceRetiresBothChapterAndOriginalReview() throws {
        let value = try input()
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(0)))
        var rows = standardRows()
        rows[4] = row("outside", "new-target")
        let changed = try input(occurrences: rows)
        XCTAssertThrowsError(try review.perform(action) { changed })
        XCTAssertTrue(review.isRetired)
        XCTAssertTrue(review.original.isRetired)
        XCTAssertNil(review.action(.group(0)))
    }

    func testChangedHiddenGroupStillFailsTheOriginalCompleteInputRead() throws {
        let value = try input()
        var review = try Review(input: value)
        _ = try apply(.group(0), to: &review, current: value)
        let action = try XCTUnwrap(review.action(.reveal))
        var rows = standardRows()
        rows[0] = row("pre", "entirely-hidden", title: "hidden update")
        let changed = try input(occurrences: rows)
        XCTAssertThrowsError(try review.perform(action) { changed })
        XCTAssertTrue(review.isRetired)
        XCTAssertEqual(review.original.projection.input, value.links)
    }

    func testCanonicalEquivalentOutsideTitleChangeIsNotHiddenByStringEquality() throws {
        var rows = standardRows()
        rows[4] = row("outside", "shared", title: "e\u{0301}")
        let value = try input(occurrences: rows)
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(1)))
        rows[4] = row("outside", "shared", title: "é")
        let changed = try input(occurrences: rows)
        XCTAssertNotEqual(value, changed)
        XCTAssertThrowsError(try review.perform(action) { changed })
        XCTAssertTrue(review.original.isRetired)
    }

    func testEveryOriginalSourceScopeAndGenerationChangeRejectsTheRetainedAction() throws {
        let value = try input()
        let old = value.links.context
        let variants: [Links.Context] = [
            context(account: "other"), context(space: "other"), context(object: "other"),
            context(window: "other"), context(session: UUID()), context(generation: UUID())
        ]
        for scope in variants {
            XCTAssertNotEqual(scope, old)
            var review = try Review(input: value)
            let action = try XCTUnwrap(review.action(.group(0)))
            let changed = try input(context: scope)
            XCTAssertThrowsError(try review.perform(action) { changed })
            XCTAssertTrue(review.isRetired)
            XCTAssertTrue(review.original.isRetired)
        }
    }

    func testChangedLogicalBoundaryRejectsEvenWhenAllLinkRowsAreIdentical() throws {
        let value = try input()
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(1)))
        let changed = try input(headings: [heading("a", 1), heading("h", 2),
                                          heading("nested", 2), heading("z", 2)])
        XCTAssertEqual(changed.links, value.links)
        XCTAssertEqual(changed.section.linkIDs, ["x1"])
        XCTAssertThrowsError(try review.perform(action) { changed })
        XCTAssertTrue(review.isRetired)
    }

    func testChangedHeadingTitleBytesArePartOfTheFullChapterWitness() throws {
        let first = [heading("a", 1), heading("h", 2, title: "e\u{0301}"),
                     heading("nested", 4), heading("z", 2)]
        let second = [heading("a", 1), heading("h", 2, title: "é"),
                      heading("nested", 4), heading("z", 2)]
        let value = try input(headings: first)
        let changed = try input(headings: second)
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(0)))
        XCTAssertNotEqual(value, changed)
        XCTAssertThrowsError(try review.perform(action) { changed })
    }

    func testOutsideNonLinkTraversalChangesInvalidateTheCompleteSectionInput() throws {
        let value = try input()
        let changed = try input(order: ["outside-body", "pre", "a", "h", "x1", "nested", "x2", "x3", "z", "outside"])
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(0)))
        XCTAssertEqual(value.links, changed.links)
        XCTAssertEqual(value.section.linkIDs, changed.section.linkIDs)
        XCTAssertThrowsError(try review.perform(action) { changed })
        XCTAssertTrue(review.original.isRetired)
    }

    func testSelectedChapterReplacementRejectsAnOtherwiseIdenticalDocument() throws {
        let value = try input()
        let changed = try input(heading: "z")
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(0)))
        XCTAssertEqual(value.links, changed.links)
        XCTAssertThrowsError(try review.perform(action) { changed })
        XCTAssertTrue(review.isRetired)
    }

    func testReplayAndSiblingRenderedActionsCannotSampleCurrentInputAgain() throws {
        let value = try input()
        var review = try Review(input: value)
        let first = try XCTUnwrap(review.action(.group(0)))
        let sibling = try XCTUnwrap(review.action(.group(1)))
        var reads = 0
        _ = try review.perform(first) { reads += 1; return value }
        XCTAssertThrowsError(try review.perform(first) { reads += 1; return value })
        XCTAssertThrowsError(try review.perform(sibling) { reads += 1; return value })
        XCTAssertEqual(reads, 1)
        XCTAssertFalse(review.isRetired)
        XCTAssertEqual(review.selectedOccurrence?.id, "x1")
    }

    func testAStaleActionCannotRetireItsReplacementReview() throws {
        let value = try input()
        let old = try Review(input: value)
        let action = try XCTUnwrap(old.action(.group(0)))
        var replacement = try Review(input: value)
        var reads = 0
        XCTAssertThrowsError(try replacement.perform(action) { reads += 1; return value })
        XCTAssertEqual(reads, 0)
        XCTAssertFalse(replacement.isRetired)
        XCTAssertFalse(replacement.original.isRetired)
        XCTAssertNotNil(replacement.action(.group(1)))
    }

    func testFailedCurrentReadRetiresBothAuthoritiesWithoutAnEffect() throws {
        enum ReadFailure: Error { case closed }
        let value = try input()
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(0)))
        XCTAssertThrowsError(try review.perform(action) { throw ReadFailure.closed })
        XCTAssertTrue(review.isRetired)
        XCTAssertTrue(review.original.isRetired)
        XCTAssertFalse(review.isCurrent(action))
        XCTAssertNil(review.selectedOccurrence)
    }

    func testExplicitRetirementRejectsBeforeReadingAnyCurrentInput() throws {
        let value = try input()
        var review = try Review(input: value)
        let action = try XCTUnwrap(review.action(.group(0)))
        review.retire()
        var reads = 0
        XCTAssertThrowsError(try review.perform(action) { reads += 1; return value })
        XCTAssertEqual(reads, 0)
        XCTAssertNil(review.action(.group(0)))
        XCTAssertTrue(review.original.isRetired)
    }

    func testEmptyChapterStillRetainsEveryOriginalDocumentOccurrence() throws {
        let headings = [heading("a", 1), heading("h", 2), heading("empty", 3),
                        heading("nested", 3), heading("z", 2)]
        let order = ["pre", "a", "h", "x1", "empty", "nested", "x2", "x3", "z", "outside"]
        let value = try input(order: order, headings: headings, heading: "empty")
        let review = try Review(input: value)
        XCTAssertTrue(review.groups.isEmpty)
        XCTAssertTrue(review.input.section.linkIDs.isEmpty)
        XCTAssertEqual(review.original.projection.input.occurrences.count, 5)
        XCTAssertNil(review.action(.group(0)))
        XCTAssertNil(review.action(.reveal))
        XCTAssertNil(review.action(.open))
    }

    func testNestedAndLastLogicalChaptersUseOriginalIntervals() throws {
        let nested = try input(heading: "nested")
        let last = try input(heading: "z")
        XCTAssertEqual(nested.section.orderedBlockIDs, ["nested", "x2", "x3"])
        XCTAssertEqual(nested.section.breadcrumbs.map(\.id), ["a", "h", "nested"])
        XCTAssertEqual(last.section.orderedBlockIDs, ["z", "outside"])
        XCTAssertEqual(last.section.breadcrumbs.map(\.id), ["a", "z"])
        let lastReview = try Review(input: last)
        XCTAssertEqual(lastReview.groups.first?.occurrences.map(\.id), ["outside"])
        XCTAssertEqual(lastReview.original.projection.input.occurrences.count, 5)
    }

    func testLargeCompleteOriginalProjectionDoesNotTruncateOrRegroupDestinations() throws {
        let before = row("pre", "shared")
        let chapter = (0..<4097).map { row("link-\($0)", "target-\($0 % 7)") }
        let rows = [before] + chapter + [row("outside", "shared")]
        let order = ["pre", "a", "h"] + chapter.map(\.id) + ["z", "outside"]
        let value = try input(occurrences: rows, order: order,
                              headings: [heading("a", 1), heading("h", 2), heading("z", 2)])
        var review = try Review(input: value)
        XCTAssertEqual(review.groups.count, 7)
        XCTAssertEqual(review.groups.reduce(0) { $0 + $1.occurrences.count }, 4097)
        XCTAssertEqual(review.original.projection.input.occurrences.count, 4099)
        XCTAssertEqual(review.groups[0].occurrences.first?.id, "link-0")
        _ = try apply(.group(0), to: &review, current: value)
        let count = try XCTUnwrap(review.selectedGroup).occurrences.count
        _ = try apply(.occurrence(count - 1), to: &review, current: value)
        XCTAssertNil(review.action(.next))
        XCTAssertEqual(review.original.projection.input, value.links)
    }

    private func apply(_ kind: Links.ActionKind, to review: inout Review,
                       current: Review.Input) throws -> Links.Effect {
        let action = try XCTUnwrap(review.action(kind))
        return try review.perform(action) { current }
    }

    private func context(account: String = "account", space: String = "space",
                         object: String = "document", window: String = "window",
                         session: UUID = UUID(uuidString: "00000000-0000-0000-0000-000000000001")!,
                         generation: UUID = UUID(uuidString: "00000000-0000-0000-0000-000000000002")!) -> Links.Context {
        .init(accountID: account, spaceID: space, objectID: object, windowID: window,
              sessionID: session, generation: generation)
    }

    private func row(_ id: String, _ target: String, title: String? = "Original title",
                     state: Links.TargetState = .available) -> Links.Occurrence {
        .init(id: id, targetObjectID: target, title: title, targetState: state)
    }

    private func standardRows() -> [Links.Occurrence] {
        [row("pre", "shared"), row("x1", "other"), row("x2", "shared"),
         row("x3", "shared", state: .unavailable), row("outside", "shared")]
    }

    private func heading(_ id: String, _ level: Int, title: String? = nil) -> PinkhaDocumentOutline.Heading {
        .init(id: id, title: title ?? id, level: level)
    }

    private func input(occurrences: [Links.Occurrence]? = nil, order: [String]? = nil,
                       headings: [PinkhaDocumentOutline.Heading]? = nil, heading selected: String = "h",
                       context suppliedContext: Links.Context? = nil) throws -> Review.Input {
        let rows = occurrences ?? standardRows()
        let outline = try PinkhaDocumentOutline(headings: headings
            ?? [heading("a", 1), heading("h", 2), heading("nested", 4), heading("z", 2)])
        let contents = try PinkhaDocumentSectionContents.Input(outline: outline,
            orderedBlockIDs: order ?? ["pre", "a", "h", "x1", "nested", "x2", "x3", "z", "outside"],
            taskIDs: [], attachmentIDs: [], linkIDs: rows.map(\.id))
        return try .init(links: .init(context: suppliedContext ?? context(), occurrences: rows),
                         contents: contents, headingID: selected)
    }
}
