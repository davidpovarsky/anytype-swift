import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchTopicDocumentsTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicDocuments
    private typealias State = PinkhaResearchTopicDocumentsLoadState
    private let date = Date(timeIntervalSince1970: 123)
    private let group = "סוגיה"
    private let firstRef = "Genesis 1:1"
    private let secondRef = "Genesis 1:2"

    private func source(_ reference: String, id: UUID = UUID(), group: String = "סוגיה",
                        provider: String = "sefaria", edition: String? = nil,
                        label: String = "מקור מקורי") throws -> PinkhaCollectedSource {
        let association = TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: reference, canonicalKey: reference, labelHe: label,
            labelEn: "Original source", createdAt: date)
        let context = edition.map {
            TorahSourceReference(providerID: provider, stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "original-generation",
                canonicalRef: reference, sectionRef: "Genesis 1")
        }
        return try .init(id: id, association: association, group: group,
                         collectedAt: date, sourceContext: context)
    }

    private func input(_ sources: [PinkhaCollectedSource], group: String = "סוגיה",
                       space: String = "space", object: String = "document",
                       generation: UUID = UUID()) throws -> Review.Input {
        try .init(sources: sources, group: group, spaceID: space, objectID: object,
                  sourceSnapshotID: generation)
    }

    private func record(_ id: String = "record", object: String = "object", reference: String = "Genesis 1:1",
                        space: String = "space", title: String = "חידוש 1", snippet: String? = "טקסט מקורי",
                        block: String? = "block", kind: TorahRelatedDocumentKind = .document,
                        type: String? = "type", emoji: String? = "📖", icon: String? = "icon",
                        image: String? = "image", updated: Date? = Date(timeIntervalSince1970: 123),
                        canUnlink: Bool = false) -> TorahRelatedDocument {
        .init(id: id, spaceID: space, objectID: object, title: title, snippet: snippet,
              sourceReference: reference, kind: kind, blockID: block, typeID: type,
              iconEmoji: emoji, iconName: icon, iconImageID: image, updatedAt: updated,
              canUnlink: canUnlink)
    }

    private func snapshot(_ documents: [TorahRelatedDocument],
                          coverage: TorahRelatedDocumentsCoverage = .indexedTargetsOnly,
                          limitations: [TorahRelatedDocumentsLimitation] = [.indexFreshnessUnverified])
        -> TorahRelatedDocumentsSnapshot {
        .init(documents: documents, coverage: coverage, limitations: limitations)
    }

    func testExistingGroupFilterAndSourceOrderAreRetainedWithoutCanonicalTopicInference() throws {
        let one = try source(firstRef, group: "\u{00e9}")
        let other = try source("Genesis 2:1", group: "another")
        let alias = try source(secondRef, group: "e\u{0301}")
        let all = [one, other, alias]
        let accepted = try input(all, group: "\u{00e9}")
        XCTAssertEqual(accepted.sources.map(\.id),
            PinkhaResearchBoardProjection.sources(inTopic: "\u{00e9}", from: all).map(\.id))
        XCTAssertEqual(accepted.sources.map(\.id), [one.id, alias.id])
        XCTAssertEqual(try input(all, group: "").sources.map(\.id), all.map(\.id))
        XCTAssertNoThrow(try accepted.validateSources(all, spaceID: "space", objectID: "document", group: "\u{00e9}"))
        XCTAssertNoThrow(try accepted.validateSources([one, alias], spaceID: "space",
                                                      objectID: "document", group: "\u{00e9}"))
        XCTAssertThrowsError(try accepted.validateSources(all, spaceID: "space",
                                                          objectID: "document", group: "e\u{0301}"))
        XCTAssertThrowsError(try input(all, group: "missing"))
        XCTAssertThrowsError(try input([one, one], group: "\u{00e9}"))
        XCTAssertThrowsError(try input(all, group: "", space: ""))
        XCTAssertThrowsError(try input(all, group: "", object: ""))
    }

    func testExactScopeFullCaptureMembershipAndAcceptedGenerationAreBound() throws {
        let first = try source(firstRef, edition: "edition-\u{00e9}")
        let second = try source(secondRef)
        let generation = UUID()
        let accepted = try input([first, second], space: "\u{00e9}", object: "\u{00e9}", generation: generation)
        XCTAssertThrowsError(try accepted.validateScope(spaceID: "e\u{0301}", objectID: "\u{00e9}", group: group))
        XCTAssertThrowsError(try accepted.validateScope(spaceID: "\u{00e9}", objectID: "e\u{0301}", group: group))
        let changedEdition = try source(firstRef, id: first.id, edition: "edition-e\u{0301}")
        let changedLabel = try source(firstRef, id: first.id, edition: "edition-\u{00e9}", label: "changed")
        let moved = try source(firstRef, id: first.id, group: "other", edition: "edition-\u{00e9}")
        for current in [[second, first], [first], [first, second, try source("Genesis 1:3")],
                        [changedEdition, second], [changedLabel, second], [moved, second]] {
            XCTAssertThrowsError(try accepted.validateSources(current, spaceID: "\u{00e9}",
                                                              objectID: "\u{00e9}", group: group))
        }
        XCTAssertEqual(accepted, try input([first, second], space: "\u{00e9}", object: "\u{00e9}",
                                            generation: generation))
        XCTAssertNotEqual(accepted, try input([first, second], space: "\u{00e9}", object: "\u{00e9}"))
        XCTAssertNil(accepted.source(for: UUID()))
        XCTAssertThrowsError(try accepted.selection(for: UUID()))
    }

    func testRepeatedCanonicalReferencesRetainEachCaptureEditionAndQuerySelection() throws {
        let captures = [
            try source(firstRef, edition: "edition-a"),
            try source(firstRef, edition: "edition-b"),
            try source(firstRef, provider: "provider-\u{00e9}"),
            try source(firstRef, provider: "provider-e\u{0301}")
        ]
        let accepted = try input(captures)
        var state = State()
        state.begin(accepted)
        let common = record()
        var queried: [UUID] = []
        for capture in captures {
            let request = try XCTUnwrap(state.next())
            queried.append(request.sourceID)
            XCTAssertEqual(request.sourceID, capture.id)
            XCTAssertEqual(try accepted.selection(for: request.sourceID).relationshipRef, firstRef)
            XCTAssertTrue(try accepted.selection(for: request.sourceID).providerID.utf8.elementsEqual(
                capture.association.providerID.utf8))
            XCTAssertNil(state.next(), "A second original query must not be admitted concurrently")
            XCTAssertTrue(try state.complete(snapshot([common]), for: request))
        }
        XCTAssertEqual(queried, captures.map(\.id))
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.loadedSourceCount, 4)
        XCTAssertEqual(review.documents.count, 1)
        XCTAssertEqual(review.documents[0].targets.map(\.sourceID), captures.map(\.id))
        XCTAssertEqual(accepted.source(for: captures[1].id)?.sourceContext?.editionID, "edition-b")
    }

    func testUnionPreservesPerSourceCoverageNotesBlocksAndAllOriginalTargetMetadata() throws {
        let first = try source(firstRef)
        let second = try source(secondRef)
        let accepted = try input([first, second])
        let whole = record("whole", object: "shared", block: nil)
        let block = record("block", object: "shared", block: "original-block")
        let note = record("note", object: "note", title: "חידוש 2", kind: .note)
        let counterpart = record("counterpart", object: "shared", reference: secondRef,
                                 block: "other-block", canUnlink: true)
        let rightOnly = record("right-only", object: "right", reference: secondRef, title: "חידוש 3")
        let left = snapshot([whole, block, whole, note], coverage: .indexedDocumentsOnly,
                            limitations: [.blockAssociationsNotIndexed, .resultLimitReached])
        let right = snapshot([counterpart, rightOnly], coverage: .currentDocumentOnly,
                             limitations: [.staleCandidates, .sourceQuotesNotIndexed])
        let review = try Review(input: accepted, snapshots: [first.id: left, second.id: right])
        XCTAssertEqual(review.documents.map(\.objectID), ["shared", "note", "right"])
        XCTAssertEqual(review.documents[0].targets.map(\.record), [whole, block, counterpart])
        XCTAssertEqual(review.documents[0].targets.map(\.sourceID), [first.id, first.id, second.id])
        XCTAssertEqual(review.snapshots[first.id], left)
        XCTAssertEqual(review.snapshots[second.id], right)
        XCTAssertEqual(review.documents[1].targets[0].record.kind, .note)
        let opened = try review.validatedTarget(counterpart, sourceID: second.id)
        XCTAssertEqual(opened, counterpart)
        XCTAssertEqual(opened.typeID, "type")
        XCTAssertEqual(opened.iconEmoji, "📖")
        XCTAssertEqual(opened.iconName, "icon")
        XCTAssertEqual(opened.iconImageID, "image")
        XCTAssertEqual(opened.updatedAt, date)
        XCTAssertTrue(opened.canUnlink)
        XCTAssertThrowsError(try review.validatedTarget(counterpart, sourceID: first.id))
    }

    func testByteDistinctObjectsAndEveryChangedPublicRecordFieldRemainDistinct() throws {
        let capture = try source(firstRef)
        let accepted = try input([capture])
        let exact = record()
        let changed = [
            record("other-id"), record(object: "other-object"), record(reference: secondRef),
            record(space: "other-space"), record(title: "changed"), record(snippet: nil),
            record(block: nil), record(kind: .note), record(type: nil), record(emoji: nil),
            record(icon: nil), record(image: nil), record(updated: date.addingTimeInterval(0.001)),
            record(canUnlink: true)
        ]
        let fresh = snapshot([exact])
        for value in changed {
            XCTAssertThrowsError(try Review.validatedTarget(value, in: fresh, input: accepted, sourceID: capture.id))
        }
        let composed = record("id-\u{00e9}", object: "\u{00e9}", title: "\u{00e9}", block: "\u{00e9}")
        let decomposedObject = record("id-e\u{0301}", object: "e\u{0301}", title: "e\u{0301}")
        let decomposedBlock = record("id-\u{00e9}", object: "\u{00e9}", title: "\u{00e9}", block: "e\u{0301}")
        let review = try Review(input: accepted,
            snapshots: [capture.id: snapshot([composed, decomposedObject, decomposedBlock, composed])])
        XCTAssertEqual(review.documents.count, 2)
        XCTAssertEqual(Set(review.documents.map(\.id)).count, 2)
        XCTAssertEqual(review.documents.reduce(0) { $0 + $1.targets.count }, 3)
        XCTAssertThrowsError(try Review.validatedTarget(
            record("id-\u{00e9}", object: "\u{00e9}", title: "e\u{0301}", block: "\u{00e9}"),
            in: snapshot([composed]), input: accepted, sourceID: capture.id))
    }

    func testForeignScopeReferenceEmptyTargetsAndUnrequestedCaptureAreRejected() throws {
        let capture = try source(firstRef)
        let accepted = try input([capture], space: "\u{00e9}")
        let wrong = [
            record(space: "e\u{0301}"),
            record(reference: secondRef, space: "\u{00e9}"),
            record("", space: "\u{00e9}"),
            record(object: "", space: "\u{00e9}")
        ]
        for value in wrong {
            XCTAssertThrowsError(try Review(input: accepted, snapshots: [capture.id: snapshot([value])]))
        }
        XCTAssertThrowsError(try Review(input: accepted, snapshots: [UUID(): snapshot([])]))
        XCTAssertNoThrow(try Review(input: accepted, snapshots: [:]))
        XCTAssertNoThrow(try Review(input: accepted, snapshots: [capture.id: snapshot([])]))
        let exactRef = try source("Reference-\u{00e9}")
        let exactInput = try input([exactRef])
        XCTAssertThrowsError(try Review(input: exactInput,
            snapshots: [exactRef.id: snapshot([record(reference: "Reference-e\u{0301}")])]))
    }

    func testSequentialFailureAdvancesAndExplicitRetryPreservesOtherOriginalResults() throws {
        let first = try source(firstRef)
        let second = try source(secondRef)
        let third = try source("Genesis 1:3")
        let accepted = try input([first, second, third])
        var state = State()
        state.begin(accepted)
        XCTAssertTrue(state.hasPendingReads)
        XCTAssertFalse(state.isLoading)
        XCTAssertNil(state.review)
        let one = try XCTUnwrap(state.next())
        XCTAssertEqual(one.sourceID, first.id)
        XCTAssertNil(state.next())
        let firstSnapshot = snapshot([record()], coverage: .spaceWide, limitations: [.resultLimitReached])
        XCTAssertTrue(try state.complete(firstSnapshot, for: one))
        let failed = try XCTUnwrap(state.next())
        XCTAssertEqual(failed.sourceID, second.id)
        XCTAssertTrue(state.fail(URLError(.timedOut), for: failed))
        XCTAssertFalse(state.retry(second.id), "Retry must not jump ahead of an active batch")
        let three = try XCTUnwrap(state.next())
        XCTAssertEqual(three.sourceID, third.id)
        XCTAssertTrue(try state.complete(snapshot([]), for: three))
        XCTAssertEqual(state.loadedSourceCount, 2)
        XCTAssertEqual(state.failedSourceCount, 1)
        XCTAssertEqual(state.review?.loadedSourceCount, 2)
        XCTAssertEqual(state.review?.documents.count, 1)
        XCTAssertEqual(state.snapshot(for: first.id), firstSnapshot)
        XCTAssertEqual((state.failure(for: second.id) as? URLError)?.code, .timedOut)
        XCTAssertTrue(state.retry(second.id))
        XCTAssertNil(state.review)
        XCTAssertFalse(try state.complete(snapshot([]), for: failed))
        let retry = try XCTUnwrap(state.next())
        XCTAssertEqual(retry.sourceID, second.id)
        XCTAssertNotEqual(retry, failed)
        XCTAssertTrue(try state.complete(snapshot([record("second", object: "new", reference: secondRef)]), for: retry))
        XCTAssertEqual(state.review?.loadedSourceCount, 3)
        XCTAssertEqual(state.review?.documents.count, 2)
        XCTAssertEqual(state.snapshot(for: first.id), firstSnapshot)
        XCTAssertEqual(state.snapshot(for: first.id)?.limitations, [.resultLimitReached])
        XCTAssertEqual(state.failedSourceCount, 0)
        XCTAssertFalse(state.hasPendingReads)
        XCTAssertFalse(state.retry(first.id), "Successful reads are not silently repeated")
    }

    func testCancellationAccessRetirementAndReplacementRejectLatePublicationAndTargets() throws {
        let capture = try source(firstRef)
        let accepted = try input([capture])
        let original = snapshot([record()])
        var state = State()
        state.begin(accepted)
        let old = try XCTUnwrap(state.next())
        state.discard()
        XCTAssertFalse(try state.complete(original, for: old))
        XCTAssertFalse(state.fail(URLError(.timedOut), for: old))
        XCTAssertNil(state.review)
        XCTAssertNil(state.next())
        state.begin(accepted)
        let current = try XCTUnwrap(state.next())
        XCTAssertNotEqual(old, current)
        XCTAssertTrue(state.fail(TorahRelatedDocumentsAccessError.denied, for: current))
        XCTAssertNil(state.input)
        XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError, .denied)
        XCTAssertFalse(try state.complete(original, for: current))
        state.begin(accepted)
        let cancelled = try XCTUnwrap(state.next())
        XCTAssertTrue(state.fail(CancellationError(), for: cancelled))
        XCTAssertNil(state.error)
        XCTAssertNil(state.input)
        state.begin(accepted)
        let replaced = try XCTUnwrap(state.next())
        let nextInput = try input([capture])
        state.begin(nextInput)
        XCTAssertFalse(try state.complete(original, for: replaced))
        let next = try XCTUnwrap(state.next())
        XCTAssertTrue(try state.complete(original, for: next))
        let targetReview = try XCTUnwrap(state.review)
        XCTAssertEqual(targetReview.input, nextInput)
        state.discard(error: TorahRelatedDocumentsAccessError.invalidated)
        XCTAssertNil(state.review, "No current presentation remains able to admit a retained target")
        XCTAssertFalse(try state.complete(original, for: next))
    }

    func testInvalidSourceResultAndAllFailedRemainDistinctFromAnAcceptedEmptyRead() throws {
        let first = try source(firstRef)
        let second = try source(secondRef)
        let accepted = try input([first, second])
        var state = State()
        state.begin(accepted)
        let invalid = try XCTUnwrap(state.next())
        XCTAssertThrowsError(try state.complete(snapshot([record(reference: secondRef)]), for: invalid))
        XCTAssertEqual(state.status(for: first.id), .failed)
        XCTAssertNil(state.snapshot(for: first.id))
        let last = try XCTUnwrap(state.next())
        XCTAssertTrue(state.fail(URLError(.networkConnectionLost), for: last))
        XCTAssertEqual(state.failedSourceCount, 2)
        XCTAssertEqual(state.review?.loadedSourceCount, 0)
        XCTAssertEqual(state.review?.documents.count, 0)
        XCTAssertTrue(state.retry(first.id))
        let retried = try XCTUnwrap(state.next())
        let limitedEmpty = snapshot([], coverage: .currentDocumentOnly, limitations: [.staleCandidates])
        XCTAssertTrue(try state.complete(limitedEmpty, for: retried))
        XCTAssertEqual(state.review?.loadedSourceCount, 1)
        XCTAssertEqual(state.snapshot(for: first.id), limitedEmpty)
        XCTAssertEqual(state.failedSourceCount, 1)
        XCTAssertThrowsError(try XCTUnwrap(state.review).validatedTarget(record(), sourceID: first.id))
        let unlinked = snapshot([])
        XCTAssertThrowsError(try Review.validatedTarget(record(), in: unlinked, input: accepted, sourceID: first.id))
    }

    func testLargeOrderedGroupUnionHasNoMissingExtraOrSilentlyLostProvenance() throws {
        let captures = try (0..<64).map { try source("Genesis 1:\($0 + 1)", edition: "edition-\($0)") }
        let accepted = try input(captures)
        var snapshots: [UUID: TorahRelatedDocumentsSnapshot] = [:]
        for (sourceIndex, capture) in captures.enumerated() {
            let reference = try accepted.selection(for: capture.id).relationshipRef
            let records = (sourceIndex * 64..<(sourceIndex * 64 + 128)).map { index in
                record("record-\(sourceIndex)-\(index)", object: "object-\(index)", reference: reference,
                       title: "חידוש \(index)", block: "block-\(sourceIndex)-\(index)")
            }
            snapshots[capture.id] = snapshot(records + records, coverage: .indexedTargetsOnly,
                limitations: sourceIndex.isMultiple(of: 2) ? [.resultLimitReached] : [.staleCandidates])
        }
        let review = try Review(input: accepted, snapshots: snapshots)
        XCTAssertEqual(review.loadedSourceCount, 64)
        XCTAssertEqual(review.documents.count, 4160)
        XCTAssertEqual(Set(review.documents.map(\.objectID)), Set((0..<4160).map { "object-\($0)" }))
        XCTAssertEqual(Set(review.documents.map(\.id)).count, 4160)
        XCTAssertEqual(review.documents.first?.objectID, "object-0")
        XCTAssertEqual(review.documents.last?.objectID, "object-4159")
        XCTAssertEqual(review.documents.reduce(0) { $0 + $1.targets.count }, 8192)
        XCTAssertEqual(review.snapshots.values.reduce(0) { $0 + $1.documents.count }, 16384)
        let middle = try XCTUnwrap(review.documents.first { $0.objectID == "object-2048" })
        XCTAssertEqual(middle.targets.map(\.sourceID), [captures[31].id, captures[32].id])
        XCTAssertEqual(middle.targets.map(\.record.blockID), ["block-31-2048", "block-32-2048"])
        for target in middle.targets {
            XCTAssertEqual(try review.validatedTarget(target.record, sourceID: target.sourceID), target.record)
        }
        XCTAssertEqual(review.snapshots[captures[32].id]?.limitations, [.resultLimitReached])
        XCTAssertEqual(review.snapshots[captures[31].id]?.limitations, [.staleCandidates])
    }
}
