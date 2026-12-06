import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchSharedDocumentsTests: XCTestCase {
    private typealias Review = PinkhaResearchSharedDocuments
    private let date = Date(timeIntervalSince1970: 123)
    private let a = "Genesis 1:1"
    private let b = "Genesis 1:2"

    private func source(_ reference: String, id: UUID = UUID(), provider: String = "sefaria",
                        group: String = "") throws -> PinkhaCollectedSource {
        let item = TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: reference, canonicalKey: reference, labelHe: "אותה תווית",
            labelEn: "Same visible label", createdAt: date)
        return try .init(id: id, association: item, group: group, collectedAt: date)
    }

    private func input(first: PinkhaCollectedSource? = nil, second: PinkhaCollectedSource? = nil,
                       space: String = "space", object: String = "document",
                       generation: UUID = UUID()) throws -> Review.Input {
        try .init(first: first ?? source(a), second: second ?? source(b),
                  spaceID: space, objectID: object, sourceSnapshotID: generation)
    }

    private func record(_ id: String, object: String, reference: String,
                        space: String = "space", block: String? = nil,
                        kind: TorahRelatedDocumentKind = .document, title: String = "חידוש 1",
                        canUnlink: Bool = false) -> TorahRelatedDocument {
        .init(id: id, spaceID: space, objectID: object, title: title, snippet: "טקסט מקורי",
              sourceReference: reference, kind: kind, blockID: block, typeID: "original-type",
              iconEmoji: "📖", iconName: "original-icon", iconImageID: "original-image",
              updatedAt: date, canUnlink: canUnlink)
    }

    private func snapshot(_ records: [TorahRelatedDocument],
                          coverage: TorahRelatedDocumentsCoverage = .indexedTargetsOnly,
                          limitations: [TorahRelatedDocumentsLimitation] = [.indexFreshnessUnverified])
        -> TorahRelatedDocumentsSnapshot {
        .init(documents: records, coverage: coverage, limitations: limitations)
    }

    func testCanonicalIntersectionPreservesBothOriginalTargetsAndAllFields() throws {
        let pair = try input()
        let whole = record("left-doc", object: "shared", reference: a)
        let block = record("left-block", object: "shared", reference: a, block: "left-target")
        let note = record("left-note", object: "note", reference: a, kind: .note, title: "חידוש 2")
        let otherBlock = record("right-block", object: "shared", reference: b, block: "right-target")
        let rightNote = record("right-note", object: "note", reference: b, kind: .note, title: "חידוש 2")
        let left = snapshot([whole, block, whole, note, record("left-only", object: "left", reference: a)],
                            coverage: .indexedDocumentsOnly,
                            limitations: [.blockAssociationsNotIndexed, .resultLimitReached])
        let right = snapshot([otherBlock, rightNote, record("right-only", object: "right", reference: b)],
                             coverage: .currentDocumentOnly, limitations: [.staleCandidates])
        let review = try Review(input: pair, first: left, second: right)
        XCTAssertEqual(review.matches.map(\.objectID), ["shared", "note"])
        XCTAssertEqual(review.matches[0].first, [whole, block])
        XCTAssertEqual(review.matches[0].second, [otherBlock])
        XCTAssertEqual(review.matches[1].first.first?.kind, .note)
        XCTAssertEqual(review.firstSnapshot, left)
        XCTAssertEqual(review.secondSnapshot, right)
        XCTAssertEqual(review.firstSnapshot.limitations, [.blockAssociationsNotIndexed, .resultLimitReached])
        XCTAssertEqual(review.secondSnapshot.coverage, .currentDocumentOnly)
        let target = try review.validatedTarget(block, side: .first)
        XCTAssertEqual(target.blockID, "left-target")
        XCTAssertEqual(target.typeID, "original-type")
        XCTAssertEqual(target.iconEmoji, "📖")
        XCTAssertEqual(target.iconName, "original-icon")
        XCTAssertEqual(target.iconImageID, "original-image")
        XCTAssertEqual(target.snippet, "טקסט מקורי")
        XCTAssertEqual(target.updatedAt, date)
        XCTAssertFalse(target.canUnlink)
        XCTAssertEqual(Set(review.matches.map(\.id)).count, 2)
    }

    func testCapturePairRequiresDistinctCanonicalSourcesAndExactScope() throws {
        let first = try source(a)
        XCTAssertThrowsError(try input(first: first, second: source(a)))
        let edition = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "another-edition", profileID: "original-profile", generationID: "original-installation",
            canonicalRef: a, sectionRef: "Genesis 1")
        let sameCanonicalEdition = try PinkhaCollectedSource(association: first.association,
                                                             collectedAt: date, sourceContext: edition)
        XCTAssertThrowsError(try input(first: first, second: sameCanonicalEdition))
        XCTAssertThrowsError(try input(first: first, second: source(b, id: first.id)))
        XCTAssertThrowsError(try input(space: ""))
        XCTAssertThrowsError(try input(object: ""))
        let second = try source(b)
        let pair = try input(first: first, second: second, space: "\u{00e9}", object: "\u{00e9}")
        XCTAssertThrowsError(try pair.validateScope(spaceID: "e\u{0301}", objectID: "\u{00e9}"))
        XCTAssertThrowsError(try pair.validateScope(spaceID: "\u{00e9}", objectID: "e\u{0301}"))
        XCTAssertNoThrow(try pair.validateSources([second, first], spaceID: "\u{00e9}", objectID: "\u{00e9}"))
        let providerA = try source(a, provider: "provider-\u{00e9}")
        let providerB = try source(a, provider: "provider-e\u{0301}")
        let distinct = try input(first: providerA, second: providerB)
        XCTAssertFalse(distinct.selection(for: .first).providerID.utf8.elementsEqual(
            distinct.selection(for: .second).providerID.utf8))
        XCTAssertEqual(distinct.first.association.labelHe, distinct.second.association.labelHe)
    }

    func testReloadedCapturesMustMatchTheirCompleteRecordedPayload() throws {
        let first = try source(a)
        let second = try source(b)
        let generation = UUID()
        let pair = try input(first: first, second: second, generation: generation)
        XCTAssertNoThrow(try pair.validateSources([second, first], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try pair.validateSources([first], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try pair.validateSources([first, first, second], spaceID: "space", objectID: "document"))
        var changed = first
        changed.group = "different group"
        XCTAssertThrowsError(try pair.validateSources([changed, second], spaceID: "space", objectID: "document"))
        var association = first.association
        association.customMetadata = ["future-field": "preserved"]
        association.unknownFields = ["future-item": .array([.number(42), .bool(true)])]
        let updated = try PinkhaCollectedSource(id: first.id, association: association, collectedAt: date)
        XCTAssertThrowsError(try pair.validateSources([updated, second], spaceID: "space", objectID: "document"))
        XCTAssertEqual(pair, try input(first: first, second: second, generation: generation))
        XCTAssertNotEqual(pair, try input(first: first, second: second))
        XCTAssertNotEqual(pair, try input(first: second, second: first, generation: generation))
    }

    func testForeignSpaceWrongSourceAndMissingNativeTargetsAreRejected() throws {
        let pair = try input()
        let good = snapshot([record("right", object: "shared", reference: b)])
        for invalid in [
            record("left", object: "shared", reference: a, space: "other"),
            record("left", object: "shared", reference: b),
            record("", object: "shared", reference: a),
            record("left", object: "", reference: a)
        ] {
            XCTAssertThrowsError(try Review(input: pair, first: snapshot([invalid]), second: good))
        }
        let composed = try input(space: "\u{00e9}")
        XCTAssertThrowsError(try Review(input: composed,
            first: snapshot([record("left", object: "shared", reference: a, space: "e\u{0301}")]),
            second: snapshot([])))
        let empty = try Review(input: pair, first: snapshot([], coverage: .spaceWide),
                               second: snapshot([], coverage: .currentDocumentOnly,
                                                limitations: [.sourceQuotesNotIndexed]))
        XCTAssertTrue(empty.matches.isEmpty)
        XCTAssertEqual(empty.firstSnapshot.coverage, .spaceWide)
        XCTAssertEqual(empty.secondSnapshot.limitations, [.sourceQuotesNotIndexed])
    }

    func testExactObjectAndRecordBytesDoNotMergeDifferentTargets() throws {
        let pair = try input()
        let composed = record("id-\u{00e9}", object: "\u{00e9}", reference: a, block: "\u{00e9}", title: "\u{00e9}")
        let otherBlock = record("id-e\u{0301}", object: "\u{00e9}", reference: a, block: "e\u{0301}", title: "e\u{0301}")
        let otherObject = record("different-object", object: "e\u{0301}", reference: a)
        let right = record("right", object: "\u{00e9}", reference: b)
        let review = try Review(input: pair, first: snapshot([composed, otherBlock, otherObject, composed]),
                                second: snapshot([right]))
        XCTAssertEqual(review.matches.count, 1)
        XCTAssertTrue(review.matches[0].objectID.utf8.elementsEqual("\u{00e9}".utf8))
        XCTAssertEqual(review.matches[0].first.count, 2)
        XCTAssertTrue(try review.validatedTarget(otherBlock, side: .first).blockID?.utf8.elementsEqual(
            "e\u{0301}".utf8) == true)
        let changedTitle = record("id-\u{00e9}", object: "\u{00e9}", reference: a, block: "\u{00e9}", title: "e\u{0301}")
        XCTAssertThrowsError(try review.validatedTarget(changedTitle, side: .first))
        XCTAssertThrowsError(try review.validatedTarget(otherObject, side: .first))
        XCTAssertThrowsError(try review.validatedTarget(right, side: .first))
    }

    func testPartialFailureCancellationRetirementAndLateResultsStaySeparate() throws {
        let pair = try input()
        let left = snapshot([record("left", object: "shared", reference: a)], coverage: .spaceWide)
        let right = snapshot([record("right", object: "shared", reference: b)])
        var state = PinkhaResearchSharedDocumentsLoadState()
        let obsolete = state.begin(pair)
        let current = state.begin(pair)
        XCTAssertFalse(try state.complete(left, side: .first, for: obsolete))
        XCTAssertFalse(state.fail(URLError(.timedOut), side: .second, for: obsolete))
        XCTAssertTrue(try state.complete(left, side: .first, for: current))
        XCTAssertNil(state.review)
        XCTAssertTrue(state.fail(URLError(.timedOut), side: .second, for: current))
        XCTAssertEqual(state.snapshot(for: .first), left)
        XCTAssertNotNil(state.failure(for: .second))
        XCTAssertNil(state.review)
        XCTAssertFalse(try state.complete(right, side: .second, for: current))
        let retry = state.begin(pair)
        XCTAssertNil(state.snapshot(for: .first))
        XCTAssertTrue(try state.complete(right, side: .second, for: retry))
        XCTAssertTrue(try state.complete(left, side: .first, for: retry))
        XCTAssertEqual(state.review?.matches.count, 1)
        let denied = state.begin(pair)
        XCTAssertTrue(try state.complete(left, side: .first, for: denied))
        XCTAssertTrue(state.fail(TorahRelatedDocumentsAccessError.denied, side: .second, for: denied))
        XCTAssertNil(state.input)
        XCTAssertNil(state.snapshot(for: .first))
        XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError, .denied)
        XCTAssertFalse(try state.complete(right, side: .second, for: denied))
        let cancelled = state.begin(pair)
        XCTAssertTrue(state.cancel(cancelled))
        XCTAssertNil(state.error)
        XCTAssertFalse(try state.complete(left, side: .first, for: cancelled))
        let retired = state.begin(pair)
        state.discard(error: TorahRelatedDocumentsAccessError.invalidated)
        XCTAssertFalse(state.fail(URLError(.timedOut), side: .first, for: retired))
        XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError, .invalidated)
        XCTAssertFalse(state.isLoading)
    }

    func testOpeningRequiresTheOriginalRecordInFreshSharedEvidence() throws {
        let pair = try input()
        let target = record("left", object: "shared", reference: a, block: "original-block")
        let counterpart = record("right", object: "shared", reference: b)
        let accepted = try Review(input: pair, first: snapshot([target]), second: snapshot([counterpart]))
        XCTAssertEqual(try accepted.validatedTarget(target, side: .first), target)
        let unlinked = try Review(input: pair, first: snapshot([target]), second: snapshot([]))
        XCTAssertThrowsError(try unlinked.validatedTarget(target, side: .first))
        let moved = record("left", object: "shared", reference: a, block: "new-block")
        let retargeted = try Review(input: pair, first: snapshot([moved]), second: snapshot([counterpart]))
        XCTAssertThrowsError(try retargeted.validatedTarget(target, side: .first))
        let authorityChanged = record("left", object: "shared", reference: a, block: "original-block", canUnlink: true)
        let changed = try Review(input: pair, first: snapshot([authorityChanged]), second: snapshot([counterpart]))
        XCTAssertThrowsError(try changed.validatedTarget(target, side: .first))
        XCTAssertTrue(try changed.validatedTarget(authorityChanged, side: .first).canUnlink)
    }

    func testThousandsOfReturnedTargetsHaveNoMissingExtraOrDuplicateSharedObjects() throws {
        let pair = try input()
        let left = (0..<2048).flatMap { index -> [TorahRelatedDocument] in
            let whole = record("left-\(index)", object: "object-\(index)", reference: a, title: "חידוש \(index)")
            let block = record("left-block-\(index)", object: "object-\(index)", reference: a,
                               block: "block-\(index)", title: "חידוש \(index)")
            return [whole, block, whole]
        }
        let right = (1024..<3072).map { record("right-\($0)", object: "object-\($0)",
                                              reference: b, title: "חידוש \($0)") }
        let review = try Review(input: pair, first: snapshot(left), second: snapshot(right))
        XCTAssertEqual(review.matches.count, 1024)
        XCTAssertEqual(Set(review.matches.map(\.objectID)), Set((1024..<2048).map { "object-\($0)" }))
        XCTAssertEqual(Set(review.matches.map(\.id)).count, 1024)
        XCTAssertTrue(review.matches.allSatisfy { $0.first.count == 2 && $0.second.count == 1 })
        XCTAssertEqual(review.matches.first?.objectID, "object-1024")
        XCTAssertEqual(review.matches.last?.objectID, "object-2047")
        XCTAssertEqual(review.firstSnapshot.documents.count, 6144)
        XCTAssertEqual(review.secondSnapshot.documents.count, 2048)
    }
}
