import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentSourceOccurrenceReviewTests: XCTestCase {
    private typealias Locations = PinkhaDocumentSourceLocations
    private typealias Review = PinkhaDocumentSourceOccurrenceReview
    private let scope = try! Locations.Scope(spaceID: "space", objectID: "doc")

    func testGroupsUseKindProviderAndCanonicalKeyTogether() throws {
        let input = try make([
            record("a", block: "a"), record("b", block: "b", kind: .topic),
            record("c", block: "c", kind: .word), record("d", block: "d", provider: "other"),
            record("e", block: "e", key: "other"), record("f", block: "f")
        ], blocks: ["a", "b", "c", "d", "e", "f"].map { try block($0) })
        let review = try Review(projection: .init(input: input))
        XCTAssertEqual(review.groups.count, 5)
        XCTAssertEqual(review.groups[0].rows.map(\.record.item.id), ["a", "f"])
        XCTAssertEqual(review.groups.map(\.id.kind), [.ref, .topic, .word, .ref, .ref])
        XCTAssertEqual(review.groups[3].id.providerID, "other")
        XCTAssertEqual(review.groups[4].id.canonicalKey, "other")
        XCTAssertEqual(review.rows.map(\.id), review.projection.rows.map(\.id))
    }

    func testCanonicalUnicodeAliasesRemainSeparateProviderAndKeyGroups() throws {
        let composed = "caf\u{E9}", decomposed = "cafe\u{301}"
        XCTAssertEqual(composed, decomposed)
        let review = try makeReview([
            record("a", block: "a", provider: composed, key: composed),
            record("b", block: "b", provider: decomposed, key: composed),
            record("c", block: "c", provider: composed, key: decomposed)
        ], blocks: [block("a"), block("b"), block("c")])
        XCTAssertEqual(review.groups.count, 3)
        XCTAssertEqual(Set(review.groups.map(\.id)).count, 3)
        XCTAssertTrue(review.groups[1].id.providerID.utf8.elementsEqual(decomposed.utf8))
        XCTAssertTrue(review.groups[2].id.canonicalKey.utf8.elementsEqual(decomposed.utf8))
        XCTAssertNotEqual(review.groups[0].id, review.groups[1].id)
        XCTAssertNotEqual(review.groups[0].id, review.groups[2].id)
    }

    func testGroupsAndTheirRowsFollowOriginalNativeOrderAndRecordOrdinals() throws {
        let review = try makeReview([
            record("last", block: "c", key: "second"),
            record("first", block: "a", key: "first"),
            record("middle", block: "b", key: "second")
        ], blocks: [block("a"), block("b"), block("c")])
        XCTAssertEqual(review.groups.map(\.id.canonicalKey), ["first", "second"])
        XCTAssertEqual(review.groups[1].rows.map(\.record.item.id), ["middle", "last"])
        XCTAssertEqual(review.rows.map(\.nativePosition), [0, 1, 2])
        XCTAssertTrue(review.rows[0].id.hasSuffix(":1"))
        XCTAssertTrue(review.rows[1].id.hasSuffix(":2"))
        XCTAssertTrue(review.rows[2].id.hasSuffix(":0"))
    }

    func testSameSourceAcrossDistinctEditionsRetainsEveryOriginalRecord() throws {
        var first = record("edition-a", block: "a")
        first.item.providerPayload = "{\"edition\":\"A\",\"hidden\":[1,2]}"
        first.item.customMetadata = ["edition": "A"]
        var second = record("edition-b", block: "b")
        second.item.providerPayload = "{\"edition\":\"B\",\"hidden\":[3,4]}"
        second.unknownFields = ["future": .string("original")]
        let input = try make([first, second], blocks: [block("a"), block("b")])
        let review = try Review(projection: .init(input: input))
        XCTAssertEqual(review.groups.count, 1)
        XCTAssertEqual(review.groups[0].rows.map(\.record), [first, second])
        XCTAssertTrue(review.projection.input.matches(input))
        XCTAssertEqual(review.groups[0].rows[1].record.unknownFields, second.unknownFields)
        XCTAssertNotEqual(review.groups[0].rows[0].id, review.groups[0].rows[1].id)
    }

    func testUnavailableRowsRemainSelectableAndCountedWithoutReveal() throws {
        var review = try makeReview([
            record("available", block: "a"), record("missing", block: "gone"),
            record("root", block: "doc")
        ], blocks: [block("doc"), block("a")])
        XCTAssertEqual(review.groups[0].rows.count, 3)
        XCTAssertEqual(review.groups[0].revealableCount, 1)
        XCTAssertEqual(review.groups[0].unavailableCount, 2)
        let missing = try XCTUnwrap(review.rows.first { $0.record.item.id == "missing" })
        try review.select(rowID: missing.id)
        XCTAssertEqual(review.selectedRow?.unavailable, .missingBlock)
        XCTAssertEqual(review.position?.count, 3)
        XCTAssertThrowsError(try review.takeRevealRowID(revision: review.revision, current: review.projection.input))
        XCTAssertEqual(review.selectedRow?.id, missing.id)
    }

    func testPreviousNextIncludesUnavailableRowsAndNeverWraps() throws {
        var review = try makeReview([
            record("a", block: "a"), record("missing", block: "gone"), record("b", block: "b")
        ], blocks: [block("a"), block("b")])
        XCTAssertTrue(try review.move(.next))
        XCTAssertEqual(review.selectedRow?.record.item.id, "a")
        XCTAssertFalse(review.canMove(.previous))
        XCTAssertFalse(try review.move(.previous))
        XCTAssertTrue(try review.move(.next))
        XCTAssertEqual(review.selectedRow?.record.item.id, "b")
        XCTAssertTrue(try review.move(.next))
        XCTAssertEqual(review.selectedRow?.unavailable, .missingBlock)
        XCTAssertEqual(review.position, .init(ordinal: 3, count: 3))
        XCTAssertFalse(try review.move(.next))
        XCTAssertTrue(try review.move(.previous))
        XCTAssertEqual(review.selectedRow?.record.item.id, "b")
    }

    func testPreviousFromNoSelectionStartsAtLastOriginalOccurrence() throws {
        var review = try makeReview([record("a", block: "a"), record("b", block: "b")],
                                    blocks: [block("a"), block("b")])
        XCTAssertNil(review.selectedRowID)
        XCTAssertTrue(try review.move(.previous))
        XCTAssertEqual(review.selectedRow?.record.item.id, "b")
        XCTAssertEqual(review.position?.ordinal, 2)
    }

    func testDirectSelectionNeverSubstitutesHiddenOrUnknownOccurrence() throws {
        var review = try makeReview([record("a", block: "a"), record("b", block: "b", key: "other")],
                                    blocks: [block("a"), block("b")])
        let hidden = review.rows[1].id
        try review.focus(review.groups[0].id)
        XCTAssertThrowsError(try review.select(rowID: hidden))
        XCTAssertThrowsError(try review.select(rowID: "not-an-original-row"))
        XCTAssertNil(review.selectedRowID)
        try review.select(rowID: review.rows[0].id)
        XCTAssertEqual(review.selectedRow?.record.item.id, "a")
        XCTAssertEqual(review.position?.count, 1)
    }

    func testGroupChangeClearsSelectionAndAllModeRestoresWholeOriginalRows() throws {
        var review = try makeReview([record("a", block: "a"), record("b", block: "b", key: "other")],
                                    blocks: [block("a"), block("b")])
        let originalIDs = review.rows.map(\.id)
        try review.select(rowID: originalIDs[1])
        let oldRevision = review.revision
        try review.focus(review.groups[0].id)
        XCTAssertNil(review.selectedRow)
        XCTAssertNotEqual(review.revision, oldRevision)
        XCTAssertEqual(review.rows.count, 1)
        try review.focus(nil)
        XCTAssertEqual(review.rows.map(\.id), originalIDs)
        XCTAssertNil(review.selectedRow)
        let unknown = Review.SourceID(item: record("unknown", block: "a", provider: "absent").item)
        XCTAssertThrowsError(try review.focus(unknown))
        XCTAssertNil(review.focusedSource)
    }

    func testDuplicateAddressesAndUnicodeItemAliasesRetainOriginalUnavailableRows() throws {
        let composed = "caf\u{E9}", decomposed = "cafe\u{301}"
        var review = try makeReview([record(composed, block: "a"), record(decomposed, block: "a")],
                                    blocks: [block("a")])
        XCTAssertEqual(review.rows.count, 2)
        XCTAssertEqual(Set(review.rows.map(\.id)).count, 2)
        XCTAssertEqual(review.groups.count, 1)
        XCTAssertEqual(review.groups[0].unavailableCount, 2)
        for id in review.rows.map(\.id) {
            try review.select(rowID: id)
            XCTAssertEqual(review.selectedRow?.id, id)
            XCTAssertEqual(review.selectedRow?.unavailable, .duplicateIdentity)
            XCTAssertThrowsError(try review.takeRevealRowID(revision: review.revision, current: review.projection.input))
        }
    }

    func testWholeWitnessRejectsHiddenForeignAndDocumentTagChanges() throws {
        var foreign = record("foreign", block: "b")
        foreign.spaceId = "another"
        let tag = record("tag", block: nil)
        let input = try make([record("a", block: "a"), foreign, tag], blocks: [block("a")])
        var review = try Review(projection: .init(input: input))
        try review.select(rowID: review.rows[0].id)
        XCTAssertEqual(review.rows.count, 1)
        var changed = input.records
        changed[1].item.providerPayload = "{\"unseen\":\"changed\"}"
        XCTAssertThrowsError(try review.takeRevealRowID(revision: review.revision,
            current: make(changed, blocks: input.blocks)))
        changed = input.records; changed[2].item.labelHe = "תג חדש"
        XCTAssertThrowsError(try review.takeRevealRowID(revision: review.revision,
            current: make(changed, blocks: input.blocks)))
        XCTAssertEqual(review.projection.foreignRecordCount, 1)
        XCTAssertEqual(review.projection.documentTagCount, 1)
    }

    func testWholeWitnessRejectsUnknownShadowPayloadAndDateBits() throws {
        var original = record("a", block: "a")
        original.item.createdAt = Date(timeIntervalSinceReferenceDate: 123.25)
        original.item.providerPayload = "{\"edition\":\"original\"}"
        original.unknownFields = ["item": .string("shadow"), "future": .string("caf\u{E9}")]
        original.item.unknownFields = ["providerID": .string("shadow")]
        let input = try make([original], blocks: [block("a")])
        var review = try Review(projection: .init(input: input))
        try review.select(rowID: review.rows[0].id)
        var changed: [TorahStoredAssociationRecord] = []
        var row = original; row.unknownFields["future"] = .string("cafe\u{301}"); changed.append(row)
        row = original; row.unknownFields["item"] = .string("other"); changed.append(row)
        row = original; row.item.unknownFields["providerID"] = .string("other"); changed.append(row)
        row = original; row.item.createdAt = Date(timeIntervalSinceReferenceDate: 123.2501); changed.append(row)
        row = original; row.item.providerPayload = "{\"edition\":\"different\"}"; changed.append(row)
        for row in changed {
            XCTAssertThrowsError(try review.takeRevealRowID(revision: review.revision,
                current: make([row], blocks: input.blocks)))
        }
        XCTAssertEqual(try review.takeRevealRowID(revision: review.revision, current: input),
                       review.rows[0].id)
    }

    func testWholeWitnessRejectsOtherScopeUnselectedTextAndNativeReordering() throws {
        let input = try make([record("a", block: "a")], blocks: [block("a"), block("hidden")])
        var review = try Review(projection: .init(input: input))
        try review.select(rowID: review.rows[0].id)
        let changedText = try make(input.records, blocks: [block("a"), block("hidden", text: "different")])
        let changedOrder = try make(input.records, blocks: Array(input.blocks.reversed()))
        let changedScope = try Locations.Input(scope: .init(spaceID: "other", objectID: "doc"),
                                               records: input.records, blocks: input.blocks)
        for current in [changedText, changedOrder, changedScope] {
            XCTAssertThrowsError(try review.takeRevealRowID(revision: review.revision, current: current))
        }
    }

    func testRevealConsumesOnlyLocalTicketAndReturnsExactOriginalRowID() throws {
        var review = try makeReview([record("a", block: "a")], blocks: [block("a")])
        let id = review.rows[0].id
        try review.select(rowID: id)
        let revision = review.revision
        XCTAssertEqual(try review.takeRevealRowID(revision: revision, current: review.projection.input), id)
        XCTAssertNotEqual(review.revision, revision)
        XCTAssertThrowsError(try review.takeRevealRowID(revision: revision, current: review.projection.input))
        XCTAssertEqual(review.selectedRow?.id, id)
        // No "visited" or successful-native-navigation state is manufactured.
        XCTAssertTrue(review.selectedRow?.canReveal == true)
    }

    func testASelectionChangeRetiresAnEarlierRevealIntent() throws {
        var review = try makeReview([record("a", block: "a"), record("b", block: "b")],
                                    blocks: [block("a"), block("b")])
        try review.select(rowID: review.rows[0].id)
        let old = review.revision
        try review.select(rowID: review.rows[1].id)
        XCTAssertThrowsError(try review.takeRevealRowID(revision: old, current: review.projection.input))
        XCTAssertEqual(try review.takeRevealRowID(revision: review.revision, current: review.projection.input),
                       review.rows[1].id)
    }

    func testSemanticRowsPreserveOriginalFragmentsPreviewAndRevealBoundary() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        let first = try PinkhaSemanticText(text: "אב", marks: [.init(anchor: anchor, range: NSRange(location: 0, length: 2))])
        let second = try PinkhaSemanticText(text: "גד", marks: [.init(anchor: anchor, range: NSRange(location: 0, length: 2))])
        var record = record("semantic", block: nil)
        record.item = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: record.item, location: record.location)
        let input = try make([record], blocks: [.init(id: "a", content: first), .init(id: "b", content: second)])
        let original = try Locations.Projection(input: input)
        var review = try Review(projection: original)
        let row = try XCTUnwrap(review.rows.first)
        XCTAssertEqual(row.fragments.count, original.rows[0].fragments.count)
        XCTAssertEqual(row.fragments.map(\.blockID), original.rows[0].fragments.map(\.blockID))
        XCTAssertEqual(row.fragments.map(\.range), original.rows[0].fragments.map(\.range))
        XCTAssertEqual(row.fragments.map(\.text), original.rows[0].fragments.map(\.text))
        XCTAssertEqual(row.anchor, original.rows[0].anchor)
        XCTAssertEqual(row.preview, "אב\nגד")
        XCTAssertEqual(row.blockID, "a")
        try review.select(rowID: row.id)
        let id = try review.takeRevealRowID(revision: review.revision, current: input)
        XCTAssertEqual(id, original.rows[0].id)
        XCTAssertEqual(try original.selection(rowID: id).resolve(current: input), "a")
    }

    func testOriginalPreviewBoundAndCoverageAreNotReplacedByFullSourceText() throws {
        var note = record("note", block: "a"); note.item.canonicalKey = "anytype-note:held"
        let text = String(repeating: "אבג", count: 200)
        let input = try make([record("a", block: "a"), note, record("tag", block: nil)],
                             blocks: [block("a", text: text)])
        let review = try Review(projection: .init(input: input))
        XCTAssertEqual(review.rows.count, 1)
        XCTAssertEqual(review.rows[0].preview, String(text.prefix(240)))
        XCTAssertEqual(review.rows[0].preview.count, 240)
        XCTAssertEqual(review.projection.input.blocks[0].content.text, text)
        XCTAssertEqual(review.projection.internalNoteCount, 1)
        XCTAssertEqual(review.projection.documentTagCount, 1)
        XCTAssertTrue(review.projection.input.matches(input))
    }

    func test4096OccurrencesRetainAllGroupsIDsAndExactLastPosition() throws {
        let count = 4_096
        let blocks = try (0..<count).map { try block("b-\($0)") }
        let records = (0..<count).reversed().map {
            record("r-\($0)", block: "b-\($0)", provider: $0.isMultiple(of: 2) ? "even" : "odd")
        }
        var review = try makeReview(records, blocks: blocks)
        XCTAssertEqual(review.rows.count, count)
        XCTAssertEqual(Set(review.rows.map(\.id)).count, count)
        XCTAssertEqual(review.groups.count, 2)
        XCTAssertEqual(review.groups.map(\.rows.count), [2_048, 2_048])
        let lastID = review.rows[count - 1].id
        try review.select(rowID: lastID)
        XCTAssertEqual(review.position?.ordinal, count)
        try review.focus(review.groups[1].id)
        try review.select(rowID: lastID)
        XCTAssertEqual(review.position, .init(ordinal: 2_048, count: 2_048))
        XCTAssertEqual(review.selectedRow?.record.item.id, "r-4095")
    }

    func testEmptyProjectionHasNoSyntheticSelectionOrNavigation() throws {
        var review = try makeReview([], blocks: [])
        XCTAssertTrue(review.groups.isEmpty)
        XCTAssertTrue(review.rows.isEmpty)
        XCTAssertNil(review.selectedRow)
        XCTAssertNil(review.position)
        XCTAssertFalse(try review.move(.next))
        XCTAssertFalse(try review.move(.previous))
        XCTAssertThrowsError(try review.select(rowID: "0"))
        XCTAssertThrowsError(try review.takeRevealRowID(revision: review.revision, current: review.projection.input))
    }

    func testCancelledConstructionDoesNotCreateAnAcceptedReview() async throws {
        let projection = try Locations.Projection(input: make([record("a", block: "a")], blocks: [block("a")]))
        let task = Task { () -> Bool in
            withUnsafeCurrentTask { $0?.cancel() }
            do { _ = try Review(projection: projection); return false }
            catch is CancellationError { return true }
            catch { return false }
        }
        let cancelled = await task.value
        XCTAssertTrue(cancelled)
    }

    private func record(_ id: String, block: String?, kind: TorahAssociationKind = .ref,
                        provider: String = "original", key: String = "canonical") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: scope.spaceID,
            target: block.map { .block(objectId: scope.objectID, blockId: $0) } ?? .object(objectId: scope.objectID)),
            item: .init(id: id, kind: kind, role: .context, providerID: provider,
                        externalID: "reference", canonicalKey: key, labelHe: "מקור"))
    }

    private func block(_ id: String, text: String = "קטע") throws -> PinkhaSemanticTextAnchorResolver.Block {
        .init(id: id, content: try .init(text: text))
    }

    private func make(_ records: [TorahStoredAssociationRecord],
                      blocks: [PinkhaSemanticTextAnchorResolver.Block]) throws -> Locations.Input {
        try .init(scope: scope, records: records, blocks: blocks)
    }

    private func makeReview(_ records: [TorahStoredAssociationRecord],
                            blocks: [PinkhaSemanticTextAnchorResolver.Block]) throws -> Review {
        try .init(projection: .init(input: make(records, blocks: blocks)))
    }
}
