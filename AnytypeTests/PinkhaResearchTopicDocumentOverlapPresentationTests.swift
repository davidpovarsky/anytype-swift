import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

@MainActor
final class PinkhaResearchTopicDocumentOverlapPresentationTests: XCTestCase {
    private typealias Presentation = PinkhaResearchTopicDocumentOverlapPresentation
    private typealias Overlap = PinkhaResearchTopicDocumentOverlap
    private typealias Review = PinkhaResearchTopicDocuments

    private func source(_ ref: String, id: UUID = UUID(), provider: String = "sefaria",
                        edition: String? = nil, label: String = "מקור עברי") throws -> PinkhaCollectedSource {
        let association = TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: ref, canonicalKey: ref, labelHe: label, labelEn: "English source",
            createdAt: Date(timeIntervalSince1970: 123))
        let context = edition.map {
            TorahSourceReference(providerID: provider, stableBookID: "Genesis", editionID: $0,
                profileID: "profile", generationID: "generation", canonicalRef: ref, sectionRef: "Genesis 1")
        }
        return try .init(id: id, association: association, group: "סוגיה",
                         collectedAt: Date(timeIntervalSince1970: 123), sourceContext: context)
    }

    private func input(_ sources: [PinkhaCollectedSource]) throws -> Review.Input {
        try .init(sources: sources, group: "סוגיה", spaceID: "space", objectID: "parent",
                  sourceSnapshotID: UUID())
    }

    private func record(_ id: String, ref: String, object: String = "shared",
                        title: String = "שלום", snippet: String? = "original passage",
                        block: String? = "original-block", kind: TorahRelatedDocumentKind = .document)
        -> TorahRelatedDocument {
        .init(id: id, spaceID: "space", objectID: object, title: title, snippet: snippet,
              sourceReference: ref, kind: kind, blockID: block, typeID: "original-type",
              iconEmoji: "📖", iconName: "original-icon", iconImageID: "original-image",
              updatedAt: Date(timeIntervalSince1970: 123.125), canUnlink: true)
    }

    private func snapshot(_ records: [TorahRelatedDocument],
                          coverage: TorahRelatedDocumentsCoverage = .indexedTargetsOnly,
                          limitations: [TorahRelatedDocumentsLimitation] = [.indexFreshnessUnverified])
        -> TorahRelatedDocumentsSnapshot {
        .init(documents: records, coverage: coverage, limitations: limitations)
    }

    private func common() throws -> Review {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3")
        return try Review(input: input([a, b, c]), snapshots: [
            a.id: snapshot([record("left", ref: "Genesis 1:1", snippet: "wisdom")]),
            b.id: snapshot([record("right", ref: "Genesis 1:2", title: "English", snippet: "return")]),
            c.id: snapshot([record("hidden", ref: "Genesis 1:3", block: "unselected-block", kind: .note)])
        ])
    }

    private func present(_ review: Review, selecting indices: [Int] = [0, 1]) -> Presentation {
        var value = Presentation()
        value.accept(review)
        _ = value.setMode(.connections, reviewID: review.id)
        for index in indices {
            _ = value.setSelected(true, sourceID: value.sources[index].id, reviewID: review.id)
        }
        return value
    }

    private func rows(_ value: Presentation, review: Review, query: String = "", sourceID: UUID? = nil)
        -> [Overlap.Document] {
        value.visibleDocuments(reviewID: review.id, query: query, sourceID: sourceID,
                               locale: Locale(identifier: "he_IL"))
    }

    func testActualPresentationStartsWithOriginalUnionAndCapturedSourceChoices() throws {
        let review = try common()
        var value = Presentation()
        XCTAssertNil(value.reviewID)
        XCTAssertFalse(value.isCurrent(review.id))
        value.accept(review)
        XCTAssertTrue(value.isCurrent(review.id))
        XCTAssertEqual(value.mode, .allDocuments)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertNil(value.error)
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.id), review.input.sources.map(\.id))
        XCTAssertTrue(rows(value, review: review).isEmpty)
    }

    func testConnectionModeRequiresTwoActualDifferentSourceSelections() throws {
        let review = try common()
        var value = Presentation()
        value.accept(review)
        XCTAssertTrue(value.setMode(.connections, reviewID: review.id))
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[0].id, reviewID: review.id))
        XCTAssertNil(value.projection)
        XCTAssertTrue(rows(value, review: review).isEmpty)
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[1].id, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 2)
        XCTAssertEqual(rows(value, review: review).count, 1)
        XCTAssertEqual(rows(value, review: review)[0].observedSourceCount, 2)
        XCTAssertEqual(rows(value, review: review)[0].original.targets.count, 3)
    }

    func testRepeatedEditionsRemainSeparateLabelsWithoutInflatingSelection() throws {
        let first = try source("Genesis 1:1", edition: "edition-one")
        let again = try source("Genesis 1:1", edition: "edition-two")
        let other = try source("Genesis 1:2")
        let review = try Review(input: input([first, other, again]), snapshots: [
            first.id: snapshot([record("first", ref: "Genesis 1:1")]),
            other.id: snapshot([record("other", ref: "Genesis 1:2")]),
            again.id: snapshot([record("again", ref: "Genesis 1:1")])
        ])
        var value = present(review, selecting: [0])
        XCTAssertEqual(value.sources.count, 2)
        XCTAssertEqual(value.sources[0].captures.map(\.ordinal), [1, 3])
        XCTAssertEqual(value.sources[0].captures.map(\.source.sourceContext?.editionID),
                       ["edition-one", "edition-two"])
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[0].id, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 1)
        XCTAssertNil(value.projection)
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[1].id, reviewID: review.id))
        XCTAssertEqual(rows(value, review: review)[0].observedSourceCount, 2)
        XCTAssertEqual(rows(value, review: review)[0].evidence[0].observations.map(\.id), [first.id, again.id])
    }

    func testReplacingReviewRetiresPreviousSelectionModeAndTargets() throws {
        let old = try common(), replacement = try common()
        var value = present(old)
        let oldSource = value.sources[0].id
        let oldRow = try XCTUnwrap(rows(value, review: old).first)
        value.accept(replacement)
        XCTAssertFalse(value.isCurrent(old.id))
        XCTAssertTrue(value.isCurrent(replacement.id))
        XCTAssertEqual(value.mode, .allDocuments)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertFalse(value.setSelected(true, sourceID: oldSource, reviewID: old.id))
        XCTAssertFalse(value.setMode(.connections, reviewID: old.id))
        XCTAssertFalse(value.clear(reviewID: old.id))
        XCTAssertNil(value.target(documentID: oldRow.id, index: 0, reviewID: old.id))
        XCTAssertTrue(rows(value, review: old).isEmpty)
    }

    func testAcceptingSameImmutableReviewDoesNotLoseUserSelection() throws {
        let review = try common()
        var value = present(review)
        let selected = value.selectedSourceIDs
        let before = rows(value, review: review)
        value.accept(review)
        XCTAssertEqual(value.mode, .connections)
        XCTAssertEqual(value.selectedSourceIDs, selected)
        XCTAssertEqual(rows(value, review: review).map(\.id), before.map(\.id))
        XCTAssertEqual(value.projection?.review.id, review.id)
        XCTAssertEqual(value.projection?.review.input, review.input)
    }

    func testRetirementImmediatelyRejectsEveryPreviousPresentationAction() throws {
        let review = try common()
        var value = present(review)
        let id = value.sources[0].id
        let row = try XCTUnwrap(rows(value, review: review).first)
        value.retire()
        XCTAssertNil(value.reviewID)
        XCTAssertTrue(value.sources.isEmpty)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertNil(value.error)
        XCTAssertEqual(value.mode, .allDocuments)
        XCTAssertFalse(value.setSelected(true, sourceID: id, reviewID: review.id))
        XCTAssertFalse(value.setMode(.connections, reviewID: review.id))
        XCTAssertFalse(value.clear(reviewID: review.id))
        XCTAssertNil(value.target(documentID: row.id, index: 0, reviewID: review.id))
        XCTAssertTrue(rows(value, review: review).isEmpty)
    }

    func testUnknownSourceIdentityCannotBroadenOrReplaceCurrentSelection() throws {
        let review = try common()
        let foreignInput = try input([source("Genesis 99:1", provider: "foreign")])
        let foreign = try XCTUnwrap(try Overlap.sources(in: foreignInput).first)
        var value = present(review)
        let selected = value.selectedSourceIDs
        let originalRows = rows(value, review: review).map(\.id)
        XCTAssertFalse(value.setSelected(true, sourceID: foreign.id, reviewID: review.id))
        XCTAssertFalse(value.setSelected(false, sourceID: foreign.id, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs, selected)
        XCTAssertEqual(rows(value, review: review).map(\.id), originalRows)
        XCTAssertNil(value.error)
    }

    func testRemovingThenReselectingSourceRebuildsOnlyCurrentPresentation() throws {
        let review = try common()
        var value = present(review)
        let second = value.sources[1].id
        XCTAssertTrue(value.setSelected(false, sourceID: second, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 1)
        XCTAssertNil(value.projection)
        XCTAssertTrue(rows(value, review: review).isEmpty)
        XCTAssertTrue(value.setSelected(true, sourceID: second, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 2)
        XCTAssertEqual(rows(value, review: review)[0].original.targets.map(\.record),
                       review.documents[0].targets.map(\.record))
        XCTAssertNil(value.error)
    }

    func testClearRestoresOriginalUnionModeWithoutChangingAcceptedReview() throws {
        let review = try common()
        var value = present(review)
        XCTAssertTrue(value.clear(reviewID: review.id))
        XCTAssertTrue(value.isCurrent(review.id))
        XCTAssertEqual(value.mode, .allDocuments)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.id), review.input.sources.map(\.id))
        XCTAssertEqual(review.documents[0].targets.count, 3)
        XCTAssertEqual(review.loadedSourceCount, 3)
        XCTAssertTrue(value.setMode(.connections, reviewID: review.id))
        XCTAssertTrue(rows(value, review: review).isEmpty)
    }

    func testActualQueryAndCaptureFacetNeverNarrowOriginalTargetEvidence() throws {
        let review = try common()
        let value = present(review)
        let firstID = review.input.sources[0].id, secondID = review.input.sources[1].id
        XCTAssertEqual(rows(value, review: review, query: "שלום return").count, 1)
        XCTAssertTrue(rows(value, review: review, query: "return", sourceID: firstID).isEmpty)
        let visible = rows(value, review: review, query: "return", sourceID: secondID)
        XCTAssertEqual(visible.count, 1)
        XCTAssertEqual(visible[0].original.targets.map(\.record), review.documents[0].targets.map(\.record))
        XCTAssertEqual(visible[0].evidence.count, 2)
        XCTAssertEqual(value.projection?.review.input.sources.count, 3)
        XCTAssertTrue(rows(value, review: review, sourceID: UUID()).isEmpty)
    }

    func testUnavailableAndEmptyCaptureEvidenceAreBothExposedByActualPresentation() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3")
        let empty = snapshot([], coverage: .currentDocumentOnly, limitations: [.resultLimitReached, .staleCandidates])
        let review = try Review(input: input([a, b, c]), snapshots: [
            a.id: snapshot([record("a", ref: "Genesis 1:1")]), b.id: empty
        ])
        let value = present(review, selecting: [0, 1, 2])
        let row = try XCTUnwrap(rows(value, review: review).first)
        XCTAssertEqual(row.evidence.map { $0.observations[0].state }, [.linked, .returnedWithoutRecord, .unavailable])
        XCTAssertEqual(row.evidence[1].observations[0].snapshot, empty)
        XCTAssertNil(row.evidence[2].observations[0].snapshot)
        XCTAssertEqual(row.observedSourceCount, 1)
        XCTAssertTrue(row.hasUnavailableRead)
        XCTAssertFalse(row.isObservedForEverySelectedSource)
        XCTAssertEqual(value.sources.count, 3)
    }

    func testNoReturnedDocumentsKeepsRealSourceChoicesAndCoverageRatherThanInventingMatches() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2")
        let empty = snapshot([], coverage: .indexedDocumentsOnly, limitations: [.blockAssociationsNotIndexed])
        let review = try Review(input: input([a, b]), snapshots: [a.id: empty])
        let value = present(review)
        XCTAssertEqual(value.selectedSourceIDs.count, 2)
        XCTAssertNotNil(value.projection)
        XCTAssertTrue(rows(value, review: review).isEmpty)
        XCTAssertEqual(value.projection?.review.loadedSourceCount, 1)
        XCTAssertEqual(value.projection?.review.snapshots[a.id], empty)
        XCTAssertNil(value.projection?.review.snapshots[b.id])
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.id), [a.id, b.id])
        XCTAssertNil(value.error)
    }

    func testTargetForwardingReturnsExactOriginalRecordAndCaptureIncludingUnselectedLinks() throws {
        let review = try common()
        let value = present(review)
        let row = try XCTUnwrap(rows(value, review: review).first)
        for (index, original) in row.original.targets.enumerated() {
            let forwarded = try XCTUnwrap(value.target(documentID: row.id, index: index, reviewID: review.id))
            XCTAssertEqual(forwarded.sourceID, original.sourceID)
            XCTAssertEqual(forwarded.record, original.record)
            XCTAssertEqual(forwarded.record.updatedAt?.timeIntervalSinceReferenceDate.bitPattern,
                           original.record.updatedAt?.timeIntervalSinceReferenceDate.bitPattern)
            XCTAssertEqual(try review.validatedTarget(forwarded.record, sourceID: forwarded.sourceID), original.record)
        }
        XCTAssertEqual(row.original.targets.last?.sourceID, review.input.sources[2].id)
        XCTAssertEqual(row.original.targets.last?.record.blockID, "unselected-block")
        XCTAssertEqual(row.original.targets.last?.record.kind, .note)
    }

    func testForeignRowIndexModeAndReviewCannotForwardAnOpenTarget() throws {
        let review = try common()
        var value = present(review)
        let row = try XCTUnwrap(rows(value, review: review).first)
        XCTAssertNil(value.target(documentID: "foreign", index: 0, reviewID: review.id))
        XCTAssertNil(value.target(documentID: row.id, index: -1, reviewID: review.id))
        XCTAssertNil(value.target(documentID: row.id, index: row.original.targets.count, reviewID: review.id))
        XCTAssertNil(value.target(documentID: row.id, index: 0, reviewID: UUID()))
        XCTAssertTrue(value.setMode(.allDocuments, reviewID: review.id))
        XCTAssertNil(value.target(documentID: row.id, index: 0, reviewID: review.id))
        XCTAssertTrue(value.setMode(.connections, reviewID: review.id))
        XCTAssertNotNil(value.target(documentID: row.id, index: 0, reviewID: review.id))
        value.retire()
        XCTAssertNil(value.target(documentID: row.id, index: 0, reviewID: review.id))
    }

    func testOriginalRetryReviewReplacementClearsOldUISelectionAndOpenTarget() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2")
        var load = PinkhaResearchTopicDocumentsLoadState()
        load.begin(try input([a, b]))
        let first = try XCTUnwrap(load.next())
        XCTAssertTrue(try load.complete(snapshot([record("a", ref: "Genesis 1:1")]), for: first))
        let failed = try XCTUnwrap(load.next())
        XCTAssertTrue(load.fail(URLError(.timedOut), for: failed))
        let old = try XCTUnwrap(load.review)
        var value = present(old)
        let row = try XCTUnwrap(rows(value, review: old).first)
        XCTAssertTrue(load.retry(b.id))
        value.retire()
        XCTAssertNil(value.target(documentID: row.id, index: 0, reviewID: old.id))
        let retried = try XCTUnwrap(load.next())
        XCTAssertTrue(try load.complete(snapshot([record("b", ref: "Genesis 1:2")]), for: retried))
        let current = try XCTUnwrap(load.review)
        value.accept(current)
        XCTAssertNotEqual(current.id, old.id)
        XCTAssertEqual(value.mode, .allDocuments)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertFalse(value.setMode(.connections, reviewID: old.id))
        XCTAssertNil(value.target(documentID: row.id, index: 0, reviewID: old.id))
        XCTAssertEqual(current.documents[0].targets.count, 2)
    }

    func testHebrewEnglishEditionAndHiddenFullPayloadRemainOriginalConsumerValues() throws {
        let first = try source("Genesis 1:1", edition: "מהדורה עברית", label: "מקור א")
        let second = try source("Genesis 1:2", edition: "English edition", label: "מקור ב")
        let hidden = try source("Genesis 1:3", edition: "hidden")
        let review = try Review(input: input([first, second, hidden]), snapshots: [
            first.id: snapshot([record("a", ref: "Genesis 1:1")]),
            second.id: snapshot([record("b", ref: "Genesis 1:2")])
        ])
        let value = present(review)
        XCTAssertEqual(value.sources[0].captures[0].source.association.labelHe, "מקור א")
        XCTAssertEqual(value.sources[0].captures[0].source.association.labelEn, "English source")
        XCTAssertEqual(value.sources[0].captures[0].source.sourceContext?.editionID, "מהדורה עברית")
        XCTAssertEqual(value.sources[1].captures[0].source.sourceContext?.editionID, "English edition")
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.ordinal), [1, 2, 3])
        let changed = try source("Genesis 1:3", id: hidden.id, edition: "changed")
        let projection = try XCTUnwrap(value.projection)
        XCTAssertThrowsError(try projection.review.input.validateSources([first, second, changed],
            spaceID: "space", objectID: "parent", group: "סוגיה"))
        XCTAssertNoThrow(try projection.review.input.validateSources([first, second, hidden],
            spaceID: "space", objectID: "parent", group: "סוגיה"))
        XCTAssertEqual(rows(value, review: review)[0].observedSourceCount, 2)
    }
}
