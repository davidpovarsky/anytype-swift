import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchTopicDocumentOverlapTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicDocuments
    private typealias Overlap = PinkhaResearchTopicDocumentOverlap
    private let date = Date(timeIntervalSince1970: 123)
    private let group = "סוגיה"

    private func source(_ ref: String, id: UUID = UUID(), provider: String = "sefaria",
                        edition: String? = nil, label: String = "מקור") throws -> PinkhaCollectedSource {
        let association = TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: ref, canonicalKey: ref, labelHe: label, labelEn: "Source", createdAt: date)
        let context = edition.map {
            TorahSourceReference(providerID: provider, stableBookID: "Genesis", editionID: $0,
                profileID: "profile", generationID: "generation", canonicalRef: ref, sectionRef: "Genesis 1")
        }
        return try .init(id: id, association: association, group: group,
                         collectedAt: date, sourceContext: context)
    }

    private func input(_ sources: [PinkhaCollectedSource], generation: UUID = UUID()) throws -> Review.Input {
        try .init(sources: sources, group: group, spaceID: "space", objectID: "parent",
                  sourceSnapshotID: generation)
    }

    private func record(_ id: String, object: String, ref: String, title: String = "Document",
                        snippet: String? = "original passage", block: String? = "block",
                        kind: TorahRelatedDocumentKind = .document, type: String? = "type",
                        emoji: String? = "📖", icon: String? = "icon", image: String? = "image",
                        updated: Date? = Date(timeIntervalSince1970: 123),
                        canUnlink: Bool = false) -> TorahRelatedDocument {
        .init(id: id, spaceID: "space", objectID: object, title: title, snippet: snippet,
              sourceReference: ref, kind: kind, blockID: block, typeID: type, iconEmoji: emoji,
              iconName: icon, iconImageID: image, updatedAt: updated, canUnlink: canUnlink)
    }

    private func snapshot(_ records: [TorahRelatedDocument],
                          coverage: TorahRelatedDocumentsCoverage = .indexedTargetsOnly,
                          limitations: [TorahRelatedDocumentsLimitation] = [.indexFreshnessUnverified])
        -> TorahRelatedDocumentsSnapshot {
        .init(documents: records, coverage: coverage, limitations: limitations)
    }

    private func projection(_ review: Review, indices: [Int]? = nil) throws -> Overlap {
        let sources = try Overlap.sources(in: review.input)
        let selected = indices.map { $0.map { sources[$0].id } } ?? sources.map(\.id)
        return try .init(review: review, selectedSourceIDs: Set(selected))
    }

    func testThreeSourcesSeparateAllObservedMatchesFromOtherEvidenceInOriginalOrder() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3")
        let accepted = try input([a, b, c])
        let review = try Review(input: accepted, snapshots: [
            a.id: snapshot([record("a-common", object: "common", ref: "Genesis 1:1", title: "1 Common"),
                            record("a-two", object: "two", ref: "Genesis 1:1", title: "2 Two"),
                            record("a-one", object: "one", ref: "Genesis 1:1", title: "3 One")]),
            b.id: snapshot([record("b-common", object: "common", ref: "Genesis 1:2", title: "1 Common"),
                            record("b-two", object: "two", ref: "Genesis 1:2", title: "2 Two")]),
            c.id: snapshot([record("c-common", object: "common", ref: "Genesis 1:3", title: "1 Common")])
        ])
        let result = try projection(review)
        XCTAssertEqual(result.documents.map(\.original.objectID), ["common", "two", "one"])
        XCTAssertEqual(result.documents.map(\.observedSourceCount), [3, 2, 1])
        XCTAssertEqual(result.documents.map(\.isObservedForEverySelectedSource), [true, false, false])
        XCTAssertFalse(result.documents.contains(where: \.hasUnavailableRead))
        XCTAssertEqual(result.selectedSources.map(\.reference), ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"])
        XCTAssertEqual(result.review.id, review.id)
    }

    func testRepeatedCaptureEditionsCountOnceAndKeepEveryCaptureOrdinalAndPayload() throws {
        let a = try source("Genesis 1:1", edition: "edition-a")
        let b = try source("Genesis 1:2")
        let again = try source("Genesis 1:1", edition: "edition-b")
        let accepted = try input([a, b, again])
        let review = try Review(input: accepted, snapshots: [
            a.id: snapshot([record("a", object: "shared", ref: "Genesis 1:1")]),
            b.id: snapshot([record("b", object: "shared", ref: "Genesis 1:2")]),
            again.id: snapshot([record("again", object: "shared", ref: "Genesis 1:1")])
        ])
        let result = try projection(review)
        XCTAssertEqual(result.selectedSources.count, 2)
        XCTAssertEqual(result.selectedSources[0].captures.map(\.id), [a.id, again.id])
        XCTAssertEqual(result.selectedSources[0].captures.map(\.ordinal), [1, 3])
        XCTAssertEqual(result.selectedSources[0].captures.map(\.source.sourceContext?.editionID),
                       ["edition-a", "edition-b"])
        XCTAssertEqual(result.documents[0].observedSourceCount, 2)
        XCTAssertEqual(result.documents[0].original.targets.map(\.sourceID), [a.id, b.id, again.id])
        let onlySame = try Review(input: input([a, again]), snapshots: [:])
        XCTAssertThrowsError(try projection(onlySame)) {
            XCTAssertEqual($0 as? Overlap.Failure, .insufficientSources)
        }
    }

    func testCanonicalIdentityUsesRawProviderAndReferenceUTF8NotStringNormalizationOrCase() throws {
        let captures = try [
            source("Reference", provider: "provider-\u{00e9}"),
            source("Reference", provider: "provider-e\u{0301}"),
            source("Reference-\u{00e9}"), source("Reference-e\u{0301}"),
            source("Reference-Case"), source("reference-case")
        ]
        let accepted = try input(captures)
        let sources = try Overlap.sources(in: accepted)
        XCTAssertEqual(Set(sources.map(\.id)).count, 6)
        XCTAssertEqual(Set(sources.map(\.id.stableID)).count, 6)
        XCTAssertEqual(sources.flatMap(\.captures).map(\.id), captures.map(\.id))
        var snapshots: [UUID: TorahRelatedDocumentsSnapshot] = [:]
        for (index, capture) in captures.enumerated() {
            let ref = try accepted.selection(for: capture.id).relationshipRef
            snapshots[capture.id] = snapshot([record("r-\(index)", object: "common", ref: ref)])
        }
        let result = try projection(Review(input: accepted, snapshots: snapshots))
        XCTAssertEqual(result.documents[0].observedSourceCount, 6)
        XCTAssertTrue(result.documents[0].isObservedForEverySelectedSource)
    }

    func testIdentityEncodingKeepsDelimiterLikeProviderReferencePairsSeparate() throws {
        let a = try source("c", provider: "a:b"), b = try source("b:c", provider: "a")
        let accepted = try input([a, b])
        let choices = try Overlap.sources(in: accepted)
        XCTAssertNotEqual(choices[0].id, choices[1].id)
        XCTAssertNotEqual(choices[0].id.stableID, choices[1].id.stableID)
        let review = try Review(input: accepted, snapshots: [
            a.id: snapshot([record("a", object: "common", ref: "c")]),
            b.id: snapshot([record("b", object: "common", ref: "b:c")])
        ])
        XCTAssertEqual(try projection(review).documents[0].observedSourceCount, 2)
    }

    func testEveryOriginalTargetFieldAndUnselectedLinkSurvivesWithoutInflatingSourceCount() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3")
        let whole = record("whole", object: "shared", ref: "Genesis 1:1", block: nil)
        let note = record("note", object: "shared", ref: "Genesis 1:1", title: "Other title",
                          snippet: nil, block: "note-block", kind: .note, type: nil,
                          emoji: nil, icon: nil, image: nil, updated: nil, canUnlink: true)
        let right = record("right", object: "shared", ref: "Genesis 1:2",
                           updated: date.addingTimeInterval(0.0001), canUnlink: true)
        let hidden = record("unselected", object: "shared", ref: "Genesis 1:3", block: "hidden-block")
        let review = try Review(input: input([a, b, c]), snapshots: [
            a.id: snapshot([whole, note, whole]), b.id: snapshot([right]), c.id: snapshot([hidden])
        ])
        let result = try projection(review, indices: [0, 1])
        let row = try XCTUnwrap(result.documents.first)
        XCTAssertEqual(row.observedSourceCount, 2)
        XCTAssertEqual(row.original.targets.map(\.record), [whole, note, right, hidden])
        XCTAssertEqual(row.original.targets.map(\.sourceID), [a.id, a.id, b.id, c.id])
        XCTAssertEqual(row.evidence[0].observations[0].targets.map(\.record), [whole, note])
        XCTAssertEqual(row.evidence[0].observations[0].snapshot?.documents, [whole, note, whole])
        XCTAssertEqual(row.original.targets[1].record, note)
        XCTAssertEqual(row.original.targets[2].record.updatedAt?.timeIntervalSinceReferenceDate.bitPattern,
                       right.updatedAt?.timeIntervalSinceReferenceDate.bitPattern)
        XCTAssertEqual(try result.review.validatedTarget(hidden, sourceID: c.id), hidden)
    }

    func testMissingReadAndAcceptedEmptyReadHaveDifferentEvidenceStates() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3")
        let empty = snapshot([], coverage: .currentDocumentOnly, limitations: [.resultLimitReached])
        let review = try Review(input: input([a, b, c]), snapshots: [
            a.id: snapshot([record("a", object: "found", ref: "Genesis 1:1")]), b.id: empty
        ])
        let result = try projection(review)
        let evidence = result.documents[0].evidence
        XCTAssertEqual(evidence.map { $0.observations[0].state }, [.linked, .returnedWithoutRecord, .unavailable])
        XCTAssertEqual(evidence[1].observations[0].snapshot, empty)
        XCTAssertNil(evidence[2].observations[0].snapshot)
        XCTAssertEqual(result.documents[0].observedSourceCount, 1)
        XCTAssertTrue(result.documents[0].hasUnavailableRead)
        XCTAssertFalse(result.documents[0].isObservedForEverySelectedSource)
        XCTAssertEqual(result.review.loadedSourceCount, 2)
    }

    func testPositiveCanonicalEvidenceDoesNotHideUnavailableRepeatedCapture() throws {
        let first = try source("Genesis 1:1", edition: "one")
        let missing = try source("Genesis 1:1", edition: "two")
        let other = try source("Genesis 1:2")
        let review = try Review(input: input([first, missing, other]), snapshots: [
            first.id: snapshot([record("first", object: "shared", ref: "Genesis 1:1")]),
            other.id: snapshot([record("other", object: "shared", ref: "Genesis 1:2")])
        ])
        let row = try XCTUnwrap(try projection(review).documents.first)
        XCTAssertTrue(row.isObservedForEverySelectedSource)
        XCTAssertTrue(row.hasUnavailableRead)
        XCTAssertTrue(row.evidence[0].hasObservedLink)
        XCTAssertTrue(row.evidence[0].hasUnavailableRead)
        XCTAssertEqual(row.evidence[0].observations.map(\.state), [.linked, .unavailable])
        XCTAssertEqual(row.evidence[0].observations.map(\.capture.source.sourceContext?.editionID), ["one", "two"])
    }

    func testDocumentsWithoutSelectedSourceEvidenceDoNotReplaceFullOriginalUnion() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3")
        let hidden = record("hidden", object: "unselected-only", ref: "Genesis 1:3")
        let review = try Review(input: input([a, b, c]), snapshots: [
            a.id: snapshot([record("a", object: "selected", ref: "Genesis 1:1")]),
            b.id: snapshot([]), c.id: snapshot([hidden])
        ])
        let result = try projection(review, indices: [0, 1])
        XCTAssertEqual(result.documents.map(\.original.objectID), ["selected"])
        XCTAssertEqual(result.review.documents.map(\.id), review.documents.map(\.id))
        XCTAssertEqual(result.review.snapshots[c.id]?.documents, [hidden])
        XCTAssertEqual(result.review.input.sources.map(\.id), [a.id, b.id, c.id])
        XCTAssertEqual(result.selectedSources.map(\.reference), ["Genesis 1:1", "Genesis 1:2"])
    }

    func testUnknownAndInsufficientSourceSelectionsFailClosed() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2")
        let review = try Review(input: input([a, b]), snapshots: [:])
        let choices = try Overlap.sources(in: review.input)
        let foreignInput = try input([source("Genesis 1:99")])
        let foreign = try XCTUnwrap(try Overlap.sources(in: foreignInput).first)
        XCTAssertThrowsError(try Overlap(review: review, selectedSourceIDs: [])) {
            XCTAssertEqual($0 as? Overlap.Failure, .insufficientSources)
        }
        XCTAssertThrowsError(try Overlap(review: review, selectedSourceIDs: [choices[0].id])) {
            XCTAssertEqual($0 as? Overlap.Failure, .insufficientSources)
        }
        XCTAssertThrowsError(try Overlap(review: review, selectedSourceIDs: [choices[0].id, foreign.id])) {
            XCTAssertEqual($0 as? Overlap.Failure, .unknownSource)
        }
        let allMissing = try projection(review)
        XCTAssertTrue(allMissing.documents.isEmpty)
        XCTAssertTrue(allMissing.review.snapshots.isEmpty)
        XCTAssertEqual(allMissing.selectedSources.count, 2)
    }

    func testByteDistinctObjectIDsAreNotMergedByConnectionPresentation() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2")
        let objects = ["\u{00e9}", "e\u{0301}"]
        let review = try Review(input: input([a, b]), snapshots: [
            a.id: snapshot(objects.enumerated().map {
                record("a-\($0.offset)", object: $0.element, ref: "Genesis 1:1")
            }),
            b.id: snapshot(objects.enumerated().map {
                record("b-\($0.offset)", object: $0.element, ref: "Genesis 1:2")
            })
        ])
        let rows = try projection(review).documents
        XCTAssertEqual(rows.count, 2)
        XCTAssertEqual(Set(rows.map(\.id)).count, 2)
        XCTAssertEqual(Set(rows.map { Data($0.original.objectID.utf8) }), Set(objects.map { Data($0.utf8) }))
        XCTAssertEqual(rows.map(\.observedSourceCount), [2, 2])
    }

    func testExistingSearchAndExactCaptureFacetRetainFullConnectionWitness() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2")
        let left = record("left", object: "shared", ref: "Genesis 1:1", title: "שלום", snippet: "wisdom")
        let right = record("right", object: "shared", ref: "Genesis 1:2", title: "Other", snippet: "return")
        let review = try Review(input: input([a, b]), snapshots: [a.id: snapshot([left]), b.id: snapshot([right])])
        let result = try projection(review)
        let locale = Locale(identifier: "he_IL")
        XCTAssertEqual(result.filteredDocuments(matching: "שלום return", locale: locale).count, 1)
        XCTAssertTrue(result.filteredDocuments(matching: "return", sourceID: a.id, locale: locale).isEmpty)
        let visible = result.filteredDocuments(matching: "RETURN", sourceID: b.id, locale: Locale(identifier: "en_US"))
        XCTAssertEqual(visible.count, 1)
        XCTAssertEqual(visible[0].original.targets.map(\.record), [left, right])
        XCTAssertEqual(visible[0].evidence.count, 2)
        XCTAssertTrue(result.filteredDocuments(matching: "", sourceID: UUID()).isEmpty)
        XCTAssertEqual(result.filteredDocuments(matching: " \n ").map(\.id), result.documents.map(\.id))
    }

    func testAllOriginalCoverageAndLimitationsRemainPerCaptureWithoutUpgrade() throws {
        let captures = try (1...4).map { try source("Genesis 1:\($0)") }
        let coverages: [TorahRelatedDocumentsCoverage] =
            [.spaceWide, .currentDocumentOnly, .indexedDocumentsOnly, .indexedTargetsOnly]
        let limits: [TorahRelatedDocumentsLimitation] =
            [.blockAssociationsNotIndexed, .sourceQuotesNotIndexed, .indexFreshnessUnverified,
             .resultLimitReached, .staleCandidates]
        var snapshots: [UUID: TorahRelatedDocumentsSnapshot] = [:]
        for (index, capture) in captures.enumerated() {
            snapshots[capture.id] = snapshot([record("r-\(index)", object: "shared",
                ref: "Genesis 1:\(index + 1)")], coverage: coverages[index], limitations: limits)
        }
        let review = try Review(input: input(captures), snapshots: snapshots)
        let row = try XCTUnwrap(try projection(review).documents.first)
        for (index, evidence) in row.evidence.enumerated() {
            XCTAssertEqual(evidence.observations[0].snapshot, snapshots[captures[index].id])
            XCTAssertEqual(evidence.observations[0].snapshot?.coverage, coverages[index])
            XCTAssertEqual(evidence.observations[0].snapshot?.limitations, limits)
        }
        XCTAssertTrue(row.isObservedForEverySelectedSource)
        XCTAssertFalse(row.hasUnavailableRead)
    }

    func testHiddenUnselectedCaptureStillParticipatesInFullOriginalInputValidation() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3", edition: "old")
        let accepted = try input([a, b, c])
        let review = try Review(input: accepted, snapshots: [
            a.id: snapshot([record("a", object: "shared", ref: "Genesis 1:1")]), b.id: snapshot([])
        ])
        let result = try projection(review, indices: [0, 1])
        let changed = try source("Genesis 1:3", id: c.id, edition: "new")
        for sources in [[a, b, changed], [b, a, c], [a, b], [a, b, c, try source("Genesis 1:4")]] {
            XCTAssertThrowsError(try result.review.input.validateSources(sources, spaceID: "space",
                                                                         objectID: "parent", group: group))
        }
        XCTAssertThrowsError(try result.review.input.validateSources([a, b, c], spaceID: "other",
                                                                     objectID: "parent", group: group))
        XCTAssertNoThrow(try result.review.input.validateSources([a, b, c], spaceID: "space",
                                                                 objectID: "parent", group: group))
        XCTAssertEqual(result.review.input, accepted)
    }

    func testOriginalFreshTargetWitnessRejectsRemovedOrChangedRecordAfterProjection() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2")
        let original = record("a", object: "shared", ref: "Genesis 1:1")
        let accepted = try input([a, b])
        let review = try Review(input: accepted, snapshots: [a.id: snapshot([original]), b.id: snapshot([])])
        let result = try projection(review)
        let target = try XCTUnwrap(result.documents.first?.original.targets.first)
        XCTAssertEqual(try result.review.validatedTarget(target.record, sourceID: target.sourceID), original)
        XCTAssertThrowsError(try Review.validatedTarget(target.record, in: snapshot([]),
                                                         input: accepted, sourceID: target.sourceID))
        let changed = record("a", object: "shared", ref: "Genesis 1:1", block: "retargeted")
        XCTAssertThrowsError(try Review.validatedTarget(target.record, in: snapshot([changed]),
                                                         input: accepted, sourceID: target.sourceID))
        XCTAssertThrowsError(try Review.validatedTarget(target.record, in: snapshot([original]),
                                                         input: accepted, sourceID: b.id))
    }

    func testOriginalFailedReadRetryCreatesNewEvidenceWithoutReusingRetiredRequest() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), c = try source("Genesis 1:3")
        var state = PinkhaResearchTopicDocumentsLoadState()
        state.begin(try input([a, b, c]))
        let one = try XCTUnwrap(state.next())
        XCTAssertTrue(try state.complete(snapshot([record("a", object: "shared", ref: "Genesis 1:1")]), for: one))
        let failed = try XCTUnwrap(state.next())
        XCTAssertTrue(state.fail(URLError(.timedOut), for: failed))
        let three = try XCTUnwrap(state.next())
        XCTAssertTrue(try state.complete(snapshot([]), for: three))
        let first = try XCTUnwrap(state.review)
        let initial = try projection(first)
        XCTAssertEqual(initial.documents[0].evidence[1].observations[0].state, .unavailable)
        XCTAssertTrue(state.retry(b.id))
        XCTAssertNil(state.review)
        XCTAssertFalse(try state.complete(snapshot([]), for: failed))
        let retry = try XCTUnwrap(state.next())
        XCTAssertTrue(try state.complete(snapshot([]), for: retry))
        let second = try XCTUnwrap(state.review)
        XCTAssertNotEqual(first.id, second.id)
        let updated = try projection(second)
        XCTAssertEqual(updated.documents[0].evidence[1].observations[0].state, .returnedWithoutRecord)
        XCTAssertEqual(updated.review.snapshots[a.id], first.snapshots[a.id])
        XCTAssertEqual(updated.review.snapshots[c.id], first.snapshots[c.id])
        state.discard(error: TorahRelatedDocumentsAccessError.invalidated)
        XCTAssertNil(state.review)
        XCTAssertFalse(try state.complete(snapshot([]), for: retry))
    }

    func testLargerRepeatedCaptureGroupKeepsExactEvidenceWithoutPerformanceClaim() throws {
        var captures: [PinkhaCollectedSource] = []
        for index in 1...6 {
            captures.append(try source("Genesis 1:\(index)", edition: "first"))
            captures.append(try source("Genesis 1:\(index)", edition: "second"))
        }
        let accepted = try input(captures)
        var snapshots: [UUID: TorahRelatedDocumentsSnapshot] = [:]
        for (index, capture) in captures.enumerated() {
            let ref = try accepted.selection(for: capture.id).relationshipRef
            var records = [record("all-\(index)", object: "all", ref: ref, title: "1 All")]
            if index < 6 { records.append(record("half-\(index)", object: "half", ref: ref, title: "2 Half")) }
            if index < 2 { records.append(record("one-\(index)", object: "one", ref: ref, title: "3 One")) }
            snapshots[capture.id] = snapshot(records + records)
        }
        let result = try projection(Review(input: accepted, snapshots: snapshots))
        XCTAssertEqual(result.selectedSources.count, 6)
        XCTAssertEqual(result.selectedSources.flatMap(\.captures).map(\.id), captures.map(\.id))
        XCTAssertEqual(result.documents.map(\.original.objectID), ["all", "half", "one"])
        XCTAssertEqual(result.documents.map(\.observedSourceCount), [6, 3, 1])
        XCTAssertEqual(result.documents.map { $0.original.targets.count }, [12, 6, 2])
        XCTAssertEqual(result.documents.map(\.isObservedForEverySelectedSource), [true, false, false])
        XCTAssertEqual(result.review.snapshots.values.reduce(0) { $0 + $1.documents.count }, 40)
        XCTAssertEqual(result.documents.reduce(0) { $0 + $1.original.targets.count }, 20)
    }
}
