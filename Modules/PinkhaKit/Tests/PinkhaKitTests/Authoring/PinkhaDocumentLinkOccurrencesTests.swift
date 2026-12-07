import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentLinkOccurrencesTests: XCTestCase {
    private typealias Links = PinkhaDocumentLinkOccurrences
    private let session = UUID(uuidString: "10000000-0000-0000-0000-000000000001")!
    private let generation = UUID(uuidString: "20000000-0000-0000-0000-000000000001")!

    func testRepeatedTargetsKeepFirstDestinationOrderAndEveryOriginalOccurrence() throws {
        let input = self.input([
            row("z-first", "destination-z", title: "כותרת ראשונה"),
            row("a-first", "destination-a", title: "Same visible label"),
            row("z-second", "destination-z", title: "Different current label"),
            row("a-second", "destination-a", title: "Same visible label"),
            row("last", "destination-last", title: nil)
        ])
        let projection = try Links.Projection(input: input)
        XCTAssertEqual(projection.input, input)
        XCTAssertEqual(projection.groups.map(\.id), [0, 1, 2])
        XCTAssertEqual(projection.groups.map(\.targetObjectID), ["destination-z", "destination-a", "destination-last"])
        XCTAssertEqual(projection.groups.map { $0.occurrences.map(\.id) },
                       [["z-first", "z-second"], ["a-first", "a-second"], ["last"]])
        XCTAssertEqual(projection.groups[0].occurrences.map(\.title), ["כותרת ראשונה", "Different current label"])
        XCTAssertEqual(projection.input.occurrences.map(\.id), ["z-first", "a-first", "z-second", "a-second", "last"])
    }

    func testEmptyUnavailableArchivedDeletedAndUntitledOccurrencesRemainExplicit() throws {
        let input = self.input([
            row("empty-one", "", title: nil, state: .empty),
            row("unknown", "target", title: nil, state: .unavailable),
            row("empty-two", "", title: "", state: .empty),
            row("archived", "target", title: "Original title", state: .archived),
            row("deleted", "target", title: "Original deletion label", state: .deleted),
            row("available", "target", title: "", state: .available)
        ])
        let projection = try Links.Projection(input: input)
        XCTAssertEqual(projection.groups.map { $0.occurrences.map(\.id) },
                       [["empty-one"], ["unknown", "archived", "deleted", "available"], ["empty-two"]])
        XCTAssertEqual(projection.groups[1].occurrences.map(\.targetState),
                       [.unavailable, .archived, .deleted, .available])
        XCTAssertEqual(projection.groups[1].occurrences.map(\.canOpenTarget), [false, true, false, true])
        XCTAssertNil(projection.groups[0].occurrences[0].title)
        XCTAssertEqual(projection.groups[2].occurrences[0].title, "")
        XCTAssertFalse(projection.groups[0].occurrences[0].canOpenTarget)
        XCTAssertEqual(projection.groups.reduce(0) { $0 + $1.occurrences.count }, input.occurrences.count)
    }

    func testOpaqueTargetIdentityUsesBytesRatherThanLabelsOrUnicodeEquivalence() throws {
        let composed = "é", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Data(composed.utf8), Data(decomposed.utf8))
        let input = self.input([
            row("one", composed, title: "Shared label"),
            row("two", decomposed, title: "Shared label"),
            row("three", composed, title: "Renamed"),
            row("four", "Target", title: "Shared label"),
            row("five", "target", title: "Shared label"),
            row("six", " target ", title: "Shared label")
        ])
        let projection = try Links.Projection(input: input)
        XCTAssertEqual(projection.groups.map { $0.occurrences.map(\.id) },
                       [["one", "three"], ["two"], ["four"], ["five"], ["six"]])
        XCTAssertEqual(Data(projection.groups[0].targetObjectID.utf8), Data(composed.utf8))
        XCTAssertEqual(Data(projection.groups[1].targetObjectID.utf8), Data(decomposed.utf8))
        XCTAssertNotEqual(row("id", "target", title: composed), row("id", "target", title: decomposed))
        XCTAssertNotEqual(row("id", "target", title: nil), row("id", "target", title: ""))
    }

    func testInvalidScopeAndAmbiguousOriginalRowIdentitiesAreRefused() {
        for context in [context(account: ""), context(space: ""), context(object: ""), context(window: "")] {
            XCTAssertThrowsError(try Links.Projection(input: .init(context: context, occurrences: [row("a", "target")]))) {
                XCTAssertEqual($0 as? Links.Failure, .invalidScope)
            }
        }
        for rows in [[row("", "target")],
                     [row("same", "one"), row("same", "two")],
                     [row("é", "one"), row("e\u{0301}", "two")]] {
            XCTAssertThrowsError(try Links.Projection(input: input(rows))) {
                XCTAssertEqual($0 as? Links.Failure, .ambiguousOccurrence)
            }
        }
        XCTAssertThrowsError(try Links.Projection(input: input([row("a", "", state: .available)])))
        XCTAssertThrowsError(try Links.Projection(input: input([row("a", "target", state: .empty)])))
        XCTAssertNoThrow(try Links.Projection(input: input([])))
    }

    func testPreviousNextNeverWrapOrSkipUnavailableOccurrences() throws {
        let source = input([
            row("live", "same", state: .available),
            row("deleted", "same", state: .deleted),
            row("unavailable", "same", state: .unavailable),
            row("archived", "same", state: .archived)
        ])
        var review = try self.review(source)
        XCTAssertNil(review.action(.previous)); XCTAssertNil(review.action(.next))
        XCTAssertEqual(try perform(.group(0), on: &review, input: source), .selectionChanged)
        XCTAssertNil(review.action(.previous))
        var visited = [try XCTUnwrap(review.selectedOccurrence).id]
        for expected in ["deleted", "unavailable", "archived"] {
            XCTAssertEqual(try perform(.next, on: &review, input: source), .selectionChanged)
            let selected = try XCTUnwrap(review.selectedOccurrence)
            XCTAssertEqual(selected.id, expected)
            XCTAssertNotNil(review.action(.reveal))
            if expected != "archived" { XCTAssertNil(review.action(.open)) }
            visited.append(selected.id)
        }
        XCTAssertEqual(visited, ["live", "deleted", "unavailable", "archived"])
        XCTAssertNil(review.action(.next))
        XCTAssertEqual(try perform(.open, on: &review, input: source), .open(source.occurrences[3]))
        for expected in ["unavailable", "deleted", "live"] {
            _ = try perform(.previous, on: &review, input: source)
            XCTAssertEqual(review.selectedOccurrence?.id, expected)
        }
        XCTAssertNil(review.action(.previous))
        XCTAssertNil(review.action(.occurrence(-1)))
        XCTAssertNil(review.action(.occurrence(4)))
        XCTAssertNil(review.action(.group(-1)))
        XCTAssertNil(review.action(.group(1)))
        _ = try perform(.occurrence(2), on: &review, input: source)
        XCTAssertEqual(review.selectedOccurrence?.id, "unavailable")
    }

    func testFullCurrentSnapshotRejectsChangesOutsideSelectedOccurrence() throws {
        let rows = [row("selected", "first", title: "Selected"),
                    row("other", "second", title: "é"), row("last", "last", title: nil)]
        let source = input(rows)
        let changedRows: [[Links.Occurrence]] = [
            [rows[0], row("other", "replacement", title: "é"), rows[2]],
            [rows[0], row("other", "second", title: "e\u{0301}"), rows[2]],
            [rows[0], row("other", "second", title: "é", state: .deleted), rows[2]],
            [rows[0], rows[1], row("last", "last", title: "")],
            [rows[0], rows[2], rows[1]],
            [rows[0], rows[1]],
            rows + [row("new", "first", title: "Selected")],
            [rows[0], row("replacement-id", "second", title: "é"), rows[2]]
        ]
        for changed in changedRows {
            var review = try self.review(source)
            _ = try perform(.group(0), on: &review, input: source)
            let action = try XCTUnwrap(review.action(.reveal))
            XCTAssertThrowsError(try review.perform(action, current: { self.input(changed) })) {
                XCTAssertEqual($0 as? Links.Failure, .stale)
            }
            XCTAssertTrue(review.isRetired)
            XCTAssertNil(review.action(.reveal))
            XCTAssertFalse(review.isCurrent(action))
        }
    }

    func testEachSourceAndPresentationIdentityInvalidatesTheRetainedAction() throws {
        let source = input([row("selected", "target")])
        let replacements = [
            context(account: "different-account"), context(space: "different-space"),
            context(object: "different-document"), context(window: "different-window"),
            context(session: UUID(uuidString: "10000000-0000-0000-0000-000000000002")!),
            context(generation: UUID(uuidString: "20000000-0000-0000-0000-000000000002")!)
        ]
        for changed in replacements {
            var review = try self.review(source)
            _ = try perform(.group(0), on: &review, input: source)
            let action = try XCTUnwrap(review.action(.open))
            XCTAssertThrowsError(try review.perform(action, current: {
                .init(context: changed, occurrences: source.occurrences)
            }))
            XCTAssertTrue(review.isRetired)
        }
        let exact = Links.Input(context: context(object: "document-é"), occurrences: source.occurrences)
        let normalized = Links.Input(context: context(object: "document-e\u{0301}"), occurrences: source.occurrences)
        XCTAssertEqual(exact.context.objectID, normalized.context.objectID)
        XCTAssertNotEqual(exact, normalized)
        var review = try self.review(exact)
        _ = try perform(.group(0), on: &review, input: exact)
        let action = try XCTUnwrap(review.action(.reveal))
        XCTAssertThrowsError(try review.perform(action, current: { normalized }))
        XCTAssertTrue(review.isRetired)
    }

    func testSameOccurrenceActionsAreOnceOnlyAndSelectionRetiresOtherButtons() throws {
        let source = input([row("first", "same"), row("second", "same")])
        var review = try self.review(source)
        _ = try perform(.group(0), on: &review, input: source)
        let displayedSnapshot = review
        let reveal = try XCTUnwrap(displayedSnapshot.action(.reveal))
        let oldOpen = try XCTUnwrap(displayedSnapshot.action(.open))
        let oldNext = try XCTUnwrap(displayedSnapshot.action(.next))
        var reads = 0
        XCTAssertEqual(try review.perform(reveal, current: { reads += 1; return source }), .reveal(source.occurrences[0]))
        for old in [reveal, oldOpen, oldNext] {
            XCTAssertThrowsError(try review.perform(old, current: { reads += 1; return source }))
        }
        XCTAssertEqual(reads, 1, "A stale button must not trigger even another original-context read")
        XCTAssertFalse(review.isRetired, "An old callback must not retire the replacement presentation")
        XCTAssertEqual(review.selectedOccurrence?.id, "first")
        let beforeNext = try XCTUnwrap(review.action(.reveal))
        _ = try perform(.next, on: &review, input: source)
        XCTAssertEqual(review.selectedOccurrence?.id, "second")
        XCTAssertThrowsError(try review.perform(beforeNext, current: { source }))
        XCTAssertEqual(try perform(.reveal, on: &review, input: source), .reveal(source.occurrences[1]))
        _ = try perform(.destinations, on: &review, input: source)
        XCTAssertNil(review.selectedGroup); XCTAssertNil(review.selectedOccurrence)
        XCTAssertNil(review.action(.open))
        _ = try perform(.group(0), on: &review, input: source)
        XCTAssertEqual(review.selectedOccurrence?.id, "first")
        XCTAssertThrowsError(try review.perform(reveal, current: { source }))
    }

    func testFailedOriginalReadAndExplicitRetirementCannotReviveARequest() throws {
        enum OriginalReadFailure: Error { case replacedOwner }
        let source = input([row("first", "target")])
        var review = try self.review(source)
        _ = try perform(.group(0), on: &review, input: source)
        let action = try XCTUnwrap(review.action(.open))
        var reads = 0
        XCTAssertThrowsError(try review.perform(action, current: {
            reads += 1
            throw OriginalReadFailure.replacedOwner
        })) { XCTAssertTrue($0 is OriginalReadFailure) }
        XCTAssertTrue(review.isRetired)
        XCTAssertThrowsError(try review.perform(action, current: { reads += 1; return source }))
        XCTAssertEqual(reads, 1)

        var replacement = try self.review(source)
        let replacementAction = try XCTUnwrap(replacement.action(.group(0)))
        XCTAssertThrowsError(try replacement.perform(action, current: { reads += 1; return source }))
        XCTAssertFalse(replacement.isRetired)
        XCTAssertTrue(replacement.isCurrent(replacementAction))
        replacement.retire()
        XCTAssertThrowsError(try replacement.perform(replacementAction, current: { reads += 1; return source }))
        XCTAssertEqual(reads, 1)
        XCTAssertNil(replacement.action(.group(0)))
    }

    func testLargeLoadedSnapshotKeepsAllGroupsAndOccurrencesWithoutTruncation() throws {
        let total = 8_192
        let rows = (0..<total).map { index -> Links.Occurrence in
            if index % 17 == 0 { return row("block-\(index)", "", title: nil, state: .empty) }
            return row("block-\(index)", "target-\(index % 4)",
                       title: "מקור \(index)", state: index % 11 == 0 ? .unavailable : .available)
        }
        let source = input(rows)
        let projection = try Links.Projection(input: source)
        XCTAssertEqual(projection.input.occurrences.count, total)
        let emptyCount = (total - 1) / 17 + 1
        XCTAssertEqual(projection.groups.count, emptyCount + 4)
        XCTAssertEqual(projection.groups.reduce(0) { $0 + $1.occurrences.count }, total)
        XCTAssertEqual(Set(projection.groups.flatMap { $0.occurrences.map(\.id) }),
                       Set((0..<total).map { "block-\($0)" }))
        let group = try XCTUnwrap(projection.groups.first { $0.targetObjectID == "target-0" })
        let expected = (0..<total).filter { $0 % 4 == 0 && $0 % 17 != 0 }.map { "block-\($0)" }
        XCTAssertEqual(group.occurrences.map(\.id), expected)
        XCTAssertTrue(projection.groups.filter { $0.targetObjectID.isEmpty }.allSatisfy { $0.occurrences.count == 1 })
        var review = Links.Review(projection: projection)
        _ = try perform(.group(group.id), on: &review, input: source)
        _ = try perform(.occurrence(group.occurrences.count - 1), on: &review, input: source)
        XCTAssertEqual(review.selectedOccurrence?.id, expected.last)
        XCTAssertNil(review.action(.next))
        XCTAssertEqual(try perform(.reveal, on: &review, input: source), .reveal(group.occurrences.last!))
    }

    private func context(account: String = "account", space: String = "space",
                         object: String = "document", window: String = "window",
                         session: UUID? = nil, generation: UUID? = nil) -> Links.Context {
        .init(accountID: account, spaceID: space, objectID: object, windowID: window,
              sessionID: session ?? self.session, generation: generation ?? self.generation)
    }

    private func input(_ rows: [Links.Occurrence]) -> Links.Input {
        .init(context: context(), occurrences: rows)
    }

    private func row(_ id: String, _ target: String, title: String? = "Original title",
                     state: Links.TargetState = .available) -> Links.Occurrence {
        .init(id: id, targetObjectID: target, title: title, targetState: state)
    }

    private func review(_ input: Links.Input) throws -> Links.Review {
        .init(projection: try .init(input: input))
    }

    private func perform(_ kind: Links.ActionKind, on review: inout Links.Review,
                         input: Links.Input) throws -> Links.Effect {
        let action = try XCTUnwrap(review.action(kind))
        return try review.perform(action, current: { input })
    }
}
