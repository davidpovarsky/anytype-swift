import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaDocumentSectionSourceReviewTests: XCTestCase {
    private typealias Review = PinkhaDocumentSectionSourceReview
    private typealias Locations = PinkhaDocumentSourceLocations
    private let scope = try! Locations.Scope(spaceID: "space", objectID: "doc")

    func testNestedChapterIncludesOriginalDescendantsUntilNextPeer() throws {
        let value = try sample()
        let review = try Review(input: value)
        let a = try XCTUnwrap(review.section(.heading("a")))
        let child = try XCTUnwrap(review.section(.heading("child")))
        let b = try XCTUnwrap(review.section(.heading("b")))
        XCTAssertEqual(a.occurrences.map(\.row.record.item.id), ["a-link", "child-link"])
        XCTAssertEqual(child.occurrences.map(\.row.record.item.id), ["child-link"])
        XCTAssertEqual(b.occurrences.map(\.row.record.item.id), ["b-link"])
        XCTAssertEqual(a.blockCount, 4)
        XCTAssertEqual(child.breadcrumbs.map(\.id), ["a", "child"])
        XCTAssertTrue(a.occurrences.allSatisfy { !$0.crossesBoundary })
        XCTAssertTrue(review.input.projection.input.matches(value.projection.input))
    }

    func testPrefaceAndNoHeadingDocumentRetainOriginalLocations() throws {
        let records = [record("prefix-link", block: "prefix")]
        let withHeading = try input(records, blocks: [block("doc"), block("prefix"), block("a")],
                                    headings: [.init(id: "a", title: "A", level: 1)])
        let review = try Review(input: withHeading)
        XCTAssertEqual(review.sections.map(\.id), [.beforeFirstHeading, .heading("a")])
        XCTAssertEqual(review.section(.beforeFirstHeading)?.occurrences.map(\.row.record.item.id), ["prefix-link"])
        XCTAssertEqual(review.section(.heading("a"))?.occurrences.count, 0)
        let without = try Review(input: input(records, blocks: [block("doc"), block("prefix")]))
        XCTAssertEqual(without.sections.count, 1)
        XCTAssertNil(without.sections[0].heading)
        XCTAssertEqual(without.sections[0].blockCount, 2)
        XCTAssertEqual(without.sections[0].occurrences[0].row.record, records[0])
    }

    func testHiddenNativeDescendantsRemainInCompleteChapter() throws {
        let value = try input([record("folded", block: "hidden")],
            blocks: [block("doc"), block("a"), block("folded-heading"), block("hidden"), block("b")],
            headings: [.init(id: "a", title: "A", level: 1),
                       .init(id: "folded-heading", title: "Folded", level: 3),
                       .init(id: "b", title: "B", level: 1)])
        let review = try Review(input: value)
        XCTAssertEqual(value.outline.visibleRows(collapsed: ["a"]).map(\.id), ["a", "b"])
        XCTAssertEqual(review.section(.heading("a"))?.occurrences.map(\.row.record.item.id), ["folded"])
        XCTAssertEqual(review.section(.heading("folded-heading"))?.occurrences.count, 1)
        XCTAssertEqual(review.section(.heading("a"))?.blockCount, 3)
        XCTAssertEqual(review.input.orderedBlockIDs, ["doc", "a", "folded-heading", "hidden", "b"])
    }

    func testSourceGroupsKeepRawKindProviderAndCanonicalIdentity() throws {
        let composed = "caf\u{E9}", decomposed = "cafe\u{301}"
        let records = [record("one", block: "a", provider: composed),
                       record("two", block: "a", provider: decomposed),
                       record("three", block: "a", kind: .topic, provider: composed),
                       record("four", block: "a", provider: composed, key: decomposed),
                       record("five", block: "a", provider: composed, key: composed)]
        let review = try Review(input: input(records, blocks: [block("a")],
            headings: [.init(id: "a", title: "A", level: 1)]))
        let groups = try XCTUnwrap(review.section(.heading("a"))).groups
        XCTAssertEqual(composed, decomposed)
        XCTAssertEqual(groups.count, 5)
        XCTAssertEqual(Set(groups.map(\.id)).count, 5)
        XCTAssertTrue(groups[1].id.providerID.utf8.elementsEqual(decomposed.utf8))
        XCTAssertNotEqual(groups[3].id, groups[4].id)
        XCTAssertEqual(groups.map(\.occurrences.count), [1, 1, 1, 1, 1])
    }

    func testSameSourcePreservesEveryEditionAndCompleteRecord() throws {
        var first = record("edition-a", block: "a")
        first.item.providerPayload = "{\"edition\":\"A\"}"
        first.item.customMetadata = ["edition": "original"]
        var second = record("edition-b", block: "a")
        second.item.providerPayload = "{\"edition\":\"B\"}"
        second.unknownFields = ["future": .string("kept")]
        let review = try Review(input: input([first, second], blocks: [block("a")],
            headings: [.init(id: "a", title: "A", level: 1)]))
        let group = try XCTUnwrap(review.section(.heading("a"))?.groups.first)
        XCTAssertEqual(group.occurrences.map(\.row.record), [first, second])
        XCTAssertEqual(group.occurrences[1].row.record.unknownFields, second.unknownFields)
        XCTAssertNotEqual(group.occurrences[0].id, group.occurrences[1].id)
        XCTAssertEqual(review.input.projection.input.records, [first, second])
    }

    func testCrossBoundaryPassageAppearsInBothChaptersWithoutChangingRevealTarget() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        var link = record("passage", block: nil)
        link.item = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: link.item, location: link.location)
        let marked = try PinkhaSemanticText(text: "אב", marks: [.init(anchor: anchor, range: NSRange(location: 0, length: 2))])
        let value = try input([link], blocks: [block("a"), .init(id: "a-body", content: marked),
            block("b"), .init(id: "b-body", content: marked)],
            headings: [.init(id: "a", title: "A", level: 1), .init(id: "b", title: "B", level: 1)])
        let review = try Review(input: value)
        let a = try XCTUnwrap(review.section(.heading("a"))?.occurrences.first)
        let b = try XCTUnwrap(review.section(.heading("b"))?.occurrences.first)
        XCTAssertTrue(a.crossesBoundary)
        XCTAssertTrue(b.crossesBoundary)
        XCTAssertEqual(a.id, b.id)
        XCTAssertEqual(a.row.fragments.map(\.blockID), ["a-body", "b-body"])
        XCTAssertEqual(try review.originalRowID(b.id, in: .heading("b"), current: value), b.id)
        XCTAssertEqual(try value.projection.selection(rowID: b.id).resolve(current: value.projection.input), "a-body")
        XCTAssertEqual(review.input.projection.rows.count, 1)
    }

    func testPassageCrossesChildButNotItsContainingParent() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        var link = record("passage", block: nil)
        link.item = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: link.item, location: link.location)
        let mark = try PinkhaSemanticText(text: "x", marks: [.init(anchor: anchor, range: NSRange(location: 0, length: 1))])
        let value = try input([link], blocks: [block("a"), .init(id: "first", content: mark),
            block("child"), .init(id: "second", content: mark), block("b")],
            headings: [.init(id: "a", title: "A", level: 1),
                       .init(id: "child", title: "Child", level: 2),
                       .init(id: "b", title: "B", level: 1)])
        let review = try Review(input: value)
        XCTAssertEqual(review.section(.heading("a"))?.crossingCount, 0)
        XCTAssertEqual(review.section(.heading("child"))?.crossingCount, 1)
        XCTAssertEqual(review.section(.heading("b"))?.occurrences.count, 0)
        XCTAssertEqual(review.section(.heading("a"))?.occurrences[0].row.fragments.count, 2)
    }

    func testUnavailableRowsAreNeverAssignedFromHistoricalBlockID() throws {
        let records = [record("missing", block: "gone"), record("root", block: "doc"),
                       record("duplicate", block: "a"), record("duplicate", block: "a")]
        let value = try input(records, blocks: [block("doc"), block("a")],
                               headings: [.init(id: "a", title: "A", level: 1)])
        let review = try Review(input: value)
        let unassigned = try XCTUnwrap(review.section(.unassigned))
        XCTAssertEqual(unassigned.occurrences.count, 4)
        XCTAssertEqual(review.unassignedCount, 4)
        XCTAssertTrue(unassigned.occurrences.allSatisfy { !$0.row.canReveal })
        XCTAssertTrue(unassigned.isUnassigned)
        XCTAssertEqual(review.section(.heading("a"))?.occurrences.count, 0)
        XCTAssertEqual(unassigned.occurrences.map(\.id), value.projection.rows.map(\.id))
        XCTAssertEqual(Set(unassigned.occurrences.map(\.id)).count, 4)
    }

    func testUnavailableInspectionReturnsOnlyOriginalRowIDAndCannotResolveNativeReveal() throws {
        let value = try input([record("missing", block: "gone")], blocks: [block("a")],
                               headings: [.init(id: "a", title: "A", level: 1)])
        let review = try Review(input: value)
        let row = try XCTUnwrap(review.section(.unassigned)?.occurrences.first)
        XCTAssertEqual(try review.originalRowID(row.id, in: .unassigned, current: value), row.id)
        XCTAssertThrowsError(try value.projection.selection(rowID: row.id))
        XCTAssertThrowsError(try review.originalRowID(row.id, in: .heading("a"), current: value))
        XCTAssertEqual(review.unassignedCount, 1)
        XCTAssertEqual(review.section(.heading("a"))?.groups.count, 0)
    }

    func testForeignTagsAndInternalNotesRemainInOriginalFullWitness() throws {
        var foreign = record("foreign", block: "a"); foreign.spaceId = "other"
        var note = record("note", block: "a"); note.item.canonicalKey = "anytype-note:original"
        let records = [record("shown", block: "a"), foreign, record("tag", block: nil), note]
        let value = try input(records, blocks: [block("a")],
                               headings: [.init(id: "a", title: "A", level: 1)])
        let review = try Review(input: value)
        XCTAssertEqual(review.section(.heading("a"))?.occurrences.map(\.row.record.item.id), ["shown"])
        XCTAssertEqual(review.input.projection.input.records.count, 4)
        XCTAssertEqual(review.input.projection.foreignRecordCount, 1)
        XCTAssertEqual(review.input.projection.documentTagCount, 1)
        XCTAssertEqual(review.input.projection.internalNoteCount, 1)
        XCTAssertTrue(review.input.matches(value))
    }

    func testFullNativeOrderMustMatchOriginalProjectionExactly() throws {
        let value = try sample()
        XCTAssertThrowsError(try Review.Input(projection: value.projection, outline: value.outline,
                                               orderedBlockIDs: Array(value.orderedBlockIDs.reversed())))
        XCTAssertThrowsError(try Review.Input(projection: value.projection, outline: value.outline,
                                               orderedBlockIDs: Array(value.orderedBlockIDs.dropLast())))
        var changed = value.orderedBlockIDs; changed[1] = "another"
        XCTAssertThrowsError(try Review.Input(projection: value.projection, outline: value.outline,
                                               orderedBlockIDs: changed))
        XCTAssertEqual(value.orderedBlockIDs.count, value.projection.input.blocks.count)
    }

    func testMissingOutOfOrderAndUnicodeAliasHeadingIDsAreRejected() throws {
        let value = try sample()
        let cases: [[PinkhaDocumentOutline.Heading]] = [
            [.init(id: "absent", title: "Missing", level: 1)],
            [.init(id: "b", title: "B", level: 1), .init(id: "a", title: "A", level: 1)]
        ]
        for headings in cases {
            XCTAssertThrowsError(try Review.Input(projection: value.projection,
                outline: PinkhaDocumentOutline(headings: headings), orderedBlockIDs: value.orderedBlockIDs))
        }
        let composed = "caf\u{E9}", decomposed = "cafe\u{301}"
        let original = try input([], blocks: [block(composed)])
        XCTAssertThrowsError(try Review.Input(projection: original.projection,
            outline: PinkhaDocumentOutline(headings: [.init(id: decomposed, title: "Alias", level: 1)]),
            orderedBlockIDs: original.orderedBlockIDs))
        XCTAssertNotEqual(Review.SectionID.heading(composed), .heading(decomposed))
    }

    func testRawTitleChangeAndHeadingDemotionRetireCompleteInput() throws {
        let value = try input([record("a-link", block: "a")], blocks: [block("a"), block("b")],
            headings: [.init(id: "a", title: "caf\u{E9}", level: 1), .init(id: "b", title: "B", level: 1)])
        let alias = try Review.Input(projection: value.projection,
            outline: .init(headings: [.init(id: "a", title: "cafe\u{301}", level: 1), .init(id: "b", title: "B", level: 1)]),
            orderedBlockIDs: value.orderedBlockIDs)
        let demoted = try Review.Input(projection: value.projection,
            outline: .init(headings: [.init(id: "a", title: "caf\u{E9}", level: 1), .init(id: "b", title: "B", level: 2)]),
            orderedBlockIDs: value.orderedBlockIDs)
        XCTAssertFalse(value.matches(alias))
        XCTAssertFalse(value.matches(demoted))
        let review = try Review(input: value)
        let id = try XCTUnwrap(review.section(.heading("a"))?.occurrences.first?.id)
        XCTAssertThrowsError(try review.originalRowID(id, in: .heading("a"), current: alias))
        XCTAssertThrowsError(try review.originalRowID(id, in: .heading("a"), current: demoted))
    }

    func testUnselectedForeignPayloadAndShadowFieldsInvalidateHandoff() throws {
        var hidden = record("foreign", block: "a"); hidden.spaceId = "other"
        hidden.unknownFields = ["item": .string("original")]
        let records = [record("a", block: "a"), hidden]
        let value = try input(records, blocks: [block("a")],
                               headings: [.init(id: "a", title: "A", level: 1)])
        let review = try Review(input: value)
        let id = try XCTUnwrap(review.section(.heading("a"))?.occurrences.first?.id)
        hidden.item.providerPayload = "{\"unknown\":2}"
        hidden.unknownFields["item"] = .string("changed")
        let changed = try input([records[0], hidden], blocks: value.projection.input.blocks,
                                  headings: value.outline.rows.map(\.heading))
        XCTAssertFalse(value.matches(changed))
        XCTAssertThrowsError(try review.originalRowID(id, in: .heading("a"), current: changed))
        XCTAssertEqual(review.input.projection.input.records[1], records[1])
    }

    func testBlockOutsideChosenChapterAndScopeChangesRejectHandoff() throws {
        let value = try sample()
        let review = try Review(input: value)
        let id = try XCTUnwrap(review.section(.heading("a"))?.occurrences.first?.id)
        var blocks = value.projection.input.blocks
        blocks[blocks.count - 1] = try block("b-body", text: "changed outside A")
        let changed = try input(value.projection.input.records, blocks: blocks,
                                  headings: value.outline.rows.map(\.heading))
        XCTAssertThrowsError(try review.originalRowID(id, in: .heading("a"), current: changed))
        let other = try Locations.Input(scope: .init(spaceID: "other", objectID: "doc"),
            records: value.projection.input.records, blocks: value.projection.input.blocks)
        let otherValue = try Review.Input(projection: .init(input: other), outline: value.outline,
                                          orderedBlockIDs: value.orderedBlockIDs)
        XCTAssertFalse(value.matches(otherValue))
        XCTAssertThrowsError(try review.originalRowID(id, in: .heading("a"), current: otherValue))
    }

    func testWrongChapterUnknownRowAndRawAliasNeverSubstituteAnOccurrence() throws {
        let value = try sample()
        let review = try Review(input: value)
        let row = try XCTUnwrap(review.section(.heading("a"))?.occurrences.first)
        XCTAssertThrowsError(try review.originalRowID(row.id, in: .heading("b"), current: value))
        XCTAssertThrowsError(try review.originalRowID(row.id + "-stale", in: .heading("a"), current: value))
        XCTAssertThrowsError(try review.originalRowID(row.id, in: .heading("A"), current: value))
        XCTAssertEqual(try review.originalRowID(row.id, in: .heading("a"), current: value), row.id)
        XCTAssertEqual(try value.projection.selection(rowID: row.id).resolve(current: value.projection.input), "a-body")
    }

    func testEmptyDocumentHasNoSyntheticOccurrenceOrReveal() throws {
        let value = try input([], blocks: [])
        let review = try Review(input: value)
        XCTAssertEqual(review.sections.map(\.id), [.beforeFirstHeading])
        XCTAssertTrue(review.sections[0].groups.isEmpty)
        XCTAssertTrue(review.sections[0].occurrences.isEmpty)
        XCTAssertEqual(review.sections[0].blockCount, 0)
        XCTAssertEqual(review.unassignedCount, 0)
        XCTAssertThrowsError(try review.originalRowID("fake", in: .beforeFirstHeading, current: value))
    }

    func testOriginalOrderAndPreviewBoundArePreserved() throws {
        let long = String(repeating: "אבג", count: 200)
        let value = try input([record("last", block: "z"), record("first", block: "a")],
            blocks: [block("a", text: long), block("z")],
            headings: [.init(id: "a", title: "A", level: 1)])
        let review = try Review(input: value)
        let rows = try XCTUnwrap(review.section(.heading("a"))).occurrences.map(\.row)
        XCTAssertEqual(rows.map(\.record.item.id), ["first", "last"])
        XCTAssertEqual(rows.map(\.id), value.projection.rows.map(\.id))
        XCTAssertEqual(rows[0].preview.count, 240)
        XCTAssertEqual(rows[0].preview, value.projection.rows[0].preview)
        XCTAssertEqual(review.input.projection.input.blocks[0].content.text, long)
    }

    func testManyOriginalOccurrencesKeepExactCountsAndLastMembership() throws {
        let ids = (0..<2_048).map { "b-\($0)" }
        let blocks = try ids.map { try block($0) }
        let records = ids.reversed().map { record("r-" + $0, block: $0) }
        let value = try input(records, blocks: blocks,
            headings: [.init(id: "b-0", title: "First", level: 1),
                       .init(id: "b-1024", title: "Second", level: 1)])
        let review = try Review(input: value)
        XCTAssertEqual(review.section(.heading("b-0"))?.occurrences.count, 1_024)
        XCTAssertEqual(review.section(.heading("b-1024"))?.occurrences.count, 1_024)
        let last = try XCTUnwrap(review.section(.heading("b-1024"))?.occurrences.last)
        XCTAssertEqual(last.row.record.item.id, "r-b-2047")
        XCTAssertEqual(try review.originalRowID(last.id, in: .heading("b-1024"), current: value), last.id)
        XCTAssertEqual(review.input.projection.rows.count, 2_048)
    }

    func testCancelledReviewDoesNotCreateAcceptedChapterIndexes() async throws {
        let value = try sample()
        let task = Task { () -> Bool in
            withUnsafeCurrentTask { $0?.cancel() }
            do { _ = try Review(input: value); return false }
            catch is CancellationError { return true }
            catch { return false }
        }
        let cancelled = await task.value
        XCTAssertTrue(cancelled)
        XCTAssertEqual(value.projection.rows.count, 3)
    }

    private func sample() throws -> Review.Input {
        try input([record("a-link", block: "a-body"), record("child-link", block: "child-body"),
                   record("b-link", block: "b-body")],
            blocks: [block("doc"), block("a"), block("a-body"), block("child"), block("child-body"),
                     block("b"), block("b-body")],
            headings: [.init(id: "a", title: "A", level: 1),
                       .init(id: "child", title: "Child", level: 3),
                       .init(id: "b", title: "B", level: 1)])
    }

    private func input(_ records: [TorahStoredAssociationRecord],
                       blocks: [PinkhaSemanticTextAnchorResolver.Block],
                       headings: [PinkhaDocumentOutline.Heading] = []) throws -> Review.Input {
        let original = try Locations.Input(scope: scope, records: records, blocks: blocks)
        return try .init(projection: .init(input: original), outline: .init(headings: headings),
                          orderedBlockIDs: blocks.map(\.id))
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
}
