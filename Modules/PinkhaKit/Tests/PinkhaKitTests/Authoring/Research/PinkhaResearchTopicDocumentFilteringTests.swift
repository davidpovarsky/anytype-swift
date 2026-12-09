import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchTopicDocumentFilteringTests: XCTestCase {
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

    private func assertOriginalDocuments(_ actual: [Review.Document], _ expected: [Review.Document],
                                         file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertEqual(actual.count, expected.count, file: file, line: line)
        for (actual, expected) in zip(actual, expected) {
            XCTAssertEqual([actual.id, actual.spaceID, actual.objectID, actual.title].map { Data($0.utf8) },
                           [expected.id, expected.spaceID, expected.objectID, expected.title].map { Data($0.utf8) },
                           file: file, line: line)
            XCTAssertEqual(actual.targets.count, expected.targets.count, file: file, line: line)
            for (actual, expected) in zip(actual.targets, expected.targets) {
                XCTAssertEqual(actual.sourceID, expected.sourceID, file: file, line: line)
                let a = actual.record
                let e = expected.record
                let actualStrings: [String?] = [a.id, a.spaceID, a.objectID, a.title, a.snippet,
                    a.sourceReference, a.blockID, a.typeID, a.iconEmoji, a.iconName, a.iconImageID]
                let expectedStrings: [String?] = [e.id, e.spaceID, e.objectID, e.title, e.snippet,
                    e.sourceReference, e.blockID, e.typeID, e.iconEmoji, e.iconName, e.iconImageID]
                XCTAssertEqual(actualStrings.map { $0.map { Data($0.utf8) } },
                               expectedStrings.map { $0.map { Data($0.utf8) } }, file: file, line: line)
                XCTAssertEqual(a.kind, e.kind, file: file, line: line)
                XCTAssertEqual(a.updatedAt?.timeIntervalSinceReferenceDate.bitPattern,
                               e.updatedAt?.timeIntervalSinceReferenceDate.bitPattern, file: file, line: line)
                XCTAssertEqual(a.canUnlink, e.canUnlink, file: file, line: line)
            }
        }
    }

    func testEmptyAndWhitespaceQueriesReturnCompleteOriginalOrderAndTargets() throws {
        let capture = try source(firstRef, edition: "original-edition")
        let accepted = try input([capture])
        let original = snapshot([
            record("ten", object: "document-10", title: "Document 10"),
            record("two", object: "document-2", title: "Document 2"),
            record("extra-block", object: "document-2", title: "Document 2", block: "second-block")
        ], coverage: .currentDocumentOnly, limitations: [.resultLimitReached, .staleCandidates])
        let review = try Review(input: accepted, snapshots: [capture.id: original])
        XCTAssertEqual(review.documents.map(\.objectID), ["document-2", "document-10"])
        for query in ["", " ", "\t\n\r", "\u{00a0}\u{2003}"] {
            assertOriginalDocuments(review.filteredDocuments(matching: query), review.documents)
        }
        XCTAssertEqual(review.input, accepted)
        XCTAssertEqual(review.snapshots[capture.id], original)
        XCTAssertEqual(review.loadedSourceCount, 1)
    }

    func testEveryTokenMustMatchOriginalTitlePassageOrReferenceWithoutSearchingIDs() throws {
        let capture = try source(firstRef)
        let alpha = record("first-record", object: "alpha-object", title: "Alpha handbook",
                           snippet: "Omega discussion [literal]")
        let beta = record("hidden-id", object: "hidden-object", title: "Alpha overview", snippet: "Beta")
        let review = try Review(input: input([capture]), snapshots: [capture.id: snapshot([alpha, beta])])
        XCTAssertEqual(review.filteredDocuments(matching: "ALPHA \n omega\t1:1",
                                                locale: Locale(identifier: "en_US")).map(\.objectID),
                       ["alpha-object"])
        XCTAssertEqual(review.filteredDocuments(matching: "[literal]").map(\.objectID), ["alpha-object"])
        XCTAssertTrue(review.filteredDocuments(matching: "alpha missing").isEmpty)
        XCTAssertTrue(review.filteredDocuments(matching: "hidden-id").isEmpty)
        XCTAssertTrue(review.filteredDocuments(matching: "hidden-object").isEmpty)
        XCTAssertEqual(review.documents.count, 2)
    }

    func testLocaleAndHebrewDiacriticSearchPreserveByteDistinctObjectIdentities() throws {
        let capture = try source(firstRef)
        let composed = record("composed", object: "\u{00e9}", title: "CAFÉ", snippet: nil)
        let decomposed = record("decomposed", object: "e\u{0301}", title: "Café", snippet: nil)
        let hebrew = record("hebrew", object: "hebrew", title: "שָׁלוֹם", snippet: "מָקוֹר")
        let review = try Review(input: input([capture]),
                               snapshots: [capture.id: snapshot([composed, decomposed, hebrew])])
        let latin = review.filteredDocuments(matching: "cafe", locale: Locale(identifier: "en_US"))
        XCTAssertEqual(Set(latin.map { Data($0.objectID.utf8) }),
                       Set([Data("\u{00e9}".utf8), Data("e\u{0301}".utf8)]))
        XCTAssertEqual(Set(latin.map(\.id)).count, 2)
        assertOriginalDocuments(latin, review.documents.filter { $0.objectID != "hebrew" })
        let hebrewMatches = review.filteredDocuments(matching: "שלום מקור", locale: Locale(identifier: "he_IL"))
        XCTAssertEqual(hebrewMatches.map(\.objectID), ["hebrew"])
        XCTAssertTrue(hebrewMatches[0].targets[0].record.title.utf8.elementsEqual("שָׁלוֹם".utf8))
    }

    func testRepeatedReferenceEditionsRemainSeparateCaptureFacets() throws {
        let first = try source(firstRef, edition: "edition-a")
        let second = try source(firstRef, edition: "edition-b")
        let third = try source(firstRef, provider: "other-provider", edition: "edition-c")
        let accepted = try input([first, second, third])
        let firstShared = record("shared-a", object: "shared", title: "Shared", block: "block-a")
        let secondShared = record("shared-b", object: "shared", title: "Shared", block: "block-b")
        let thirdShared = record("shared-c", object: "shared", title: "Shared", block: "block-c")
        let review = try Review(input: accepted, snapshots: [
            first.id: snapshot([firstShared, record("only-a", object: "a", title: "A")]),
            second.id: snapshot([secondShared, record("only-b", object: "b", title: "B")]),
            third.id: snapshot([thirdShared, record("only-c", object: "c", title: "C")])
        ])
        for (capture, object) in [(first, "a"), (second, "b"), (third, "c")] {
            let visible = review.filteredDocuments(matching: "", sourceID: capture.id)
            XCTAssertEqual(Set(visible.map(\.objectID)), Set([object, "shared"]))
            let shared = try XCTUnwrap(visible.first { $0.objectID == "shared" })
            XCTAssertEqual(shared.targets.map(\.sourceID), [first.id, second.id, third.id])
            assertOriginalDocuments([shared], review.documents.filter { $0.objectID == "shared" })
        }
        XCTAssertEqual(review.input.sources.map(\.id), [first.id, second.id, third.id])
        XCTAssertEqual(review.input.source(for: second.id)?.sourceContext?.editionID, "edition-b")
    }

    func testCaptureFacetMatchesOnlyItsOwnRecordsAndUnknownCaptureDoesNotBroadenResults() throws {
        let first = try source(firstRef)
        let second = try source(secondRef)
        let review = try Review(input: input([first, second]), snapshots: [
            first.id: snapshot([record("first", object: "shared", title: "Shared", snippet: "apple")]),
            second.id: snapshot([record("second", object: "shared", reference: secondRef,
                                        title: "Shared", snippet: "pear")])
        ])
        XCTAssertTrue(review.filteredDocuments(matching: "pear", sourceID: first.id).isEmpty)
        XCTAssertTrue(review.filteredDocuments(matching: "Genesis 1:2", sourceID: first.id).isEmpty)
        let matching = review.filteredDocuments(matching: "pear 1:2", sourceID: second.id)
        XCTAssertEqual(matching.map(\.objectID), ["shared"])
        assertOriginalDocuments(matching, review.documents)
        XCTAssertEqual(review.filteredDocuments(matching: "pear").map(\.objectID), ["shared"])
        XCTAssertTrue(review.filteredDocuments(matching: "", sourceID: UUID()).isEmpty)
        XCTAssertTrue(review.filteredDocuments(matching: "Shared", sourceID: UUID()).isEmpty)
    }

    func testPartialFailuresAndCoverageRemainCompleteWhenVisibleDocumentsAreFiltered() throws {
        let first = try source(firstRef)
        let failed = try source(secondRef)
        let empty = try source("Genesis 1:3")
        let accepted = try input([first, failed, empty])
        let original = snapshot([record("accepted", title: "Accepted")],
            coverage: .indexedDocumentsOnly, limitations: [.blockAssociationsNotIndexed, .resultLimitReached])
        let emptySnapshot = snapshot([], coverage: .currentDocumentOnly, limitations: [.staleCandidates])
        var state = State()
        state.begin(accepted)
        let firstRead = try XCTUnwrap(state.next())
        XCTAssertTrue(try state.complete(original, for: firstRead))
        let failedRead = try XCTUnwrap(state.next())
        XCTAssertTrue(state.fail(URLError(.timedOut), for: failedRead))
        let emptyRead = try XCTUnwrap(state.next())
        XCTAssertTrue(try state.complete(emptySnapshot, for: emptyRead))
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.filteredDocuments(matching: "Accepted").count, 1)
        XCTAssertTrue(review.filteredDocuments(matching: "", sourceID: failed.id).isEmpty)
        XCTAssertTrue(review.filteredDocuments(matching: "", sourceID: empty.id).isEmpty)
        XCTAssertEqual(state.loadedSourceCount, 2)
        XCTAssertEqual(state.failedSourceCount, 1)
        XCTAssertEqual(state.status(for: failed.id), .failed)
        XCTAssertEqual((state.failure(for: failed.id) as? URLError)?.code, .timedOut)
        XCTAssertEqual(review.snapshots[first.id], original)
        XCTAssertEqual(review.snapshots[empty.id], emptySnapshot)
        XCTAssertNil(review.snapshots[failed.id])
        XCTAssertEqual(review.input, accepted)
        XCTAssertFalse(state.hasPendingReads)
    }

    func testMatchingDocumentRetainsAllFourteenTargetFieldsAndNonmatchingLinks() throws {
        let first = try source(firstRef, edition: "edition-a")
        let second = try source(secondRef, edition: "edition-b")
        let matched = record("matched", object: "shared", title: "Needle", snippet: "chosen passage",
                             block: "first-block", kind: .note, type: "note-type", emoji: "📚",
                             icon: "note-icon", image: "note-image", updated: date, canUnlink: true)
        let other = record("other", object: "shared", reference: secondRef, title: "Another title",
                           snippet: nil, block: nil, type: nil, emoji: nil, icon: nil,
                           image: nil, updated: nil, canUnlink: false)
        let review = try Review(input: input([first, second]), snapshots: [
            first.id: snapshot([matched]), second.id: snapshot([other])
        ])
        let filtered = review.filteredDocuments(matching: "needle chosen", sourceID: first.id)
        XCTAssertEqual(filtered.count, 1)
        XCTAssertEqual(filtered[0].targets.count, 2)
        assertOriginalDocuments(filtered, review.documents)
        XCTAssertEqual(try review.validatedTarget(other, sourceID: second.id), other)
        XCTAssertTrue(review.snapshots[second.id]?.documents[0].sourceReference.utf8.elementsEqual(secondRef.utf8) == true)
    }

    func testHiddenCaptureChangesStillInvalidateTheWholeOriginalInput() throws {
        let visible = try source(firstRef, edition: "visible-edition")
        let hidden = try source(secondRef, edition: "hidden-edition")
        let accepted = try input([visible, hidden])
        let review = try Review(input: accepted, snapshots: [
            visible.id: snapshot([record("visible", object: "visible", title: "Visible")]),
            hidden.id: snapshot([record("hidden", object: "hidden", reference: secondRef, title: "Hidden")])
        ])
        XCTAssertEqual(review.filteredDocuments(matching: "Visible", sourceID: visible.id).map(\.objectID),
                       ["visible"])
        let changedLabel = try source(secondRef, id: hidden.id, edition: "hidden-edition", label: "changed")
        let changedEdition = try source(secondRef, id: hidden.id, edition: "new-edition")
        let extra = try source("Genesis 1:3")
        for current in [[visible], [hidden, visible], [visible, changedLabel],
                        [visible, changedEdition], [visible, hidden, extra]] {
            XCTAssertThrowsError(try review.input.validateSources(current, spaceID: "space",
                                                                  objectID: "document", group: group))
        }
        XCTAssertNoThrow(try review.input.validateSources([visible, hidden], spaceID: "space",
                                                          objectID: "document", group: group))
        XCTAssertEqual(review.input.sources.count, 2)
    }

    func testFilteredTargetStillRequiresFreshOriginalRecordAndRetiredStateRejectsLateResults() throws {
        let capture = try source(firstRef)
        let accepted = try input([capture])
        let originalRecord = record("original", title: "Selected", snippet: "Original")
        let original = snapshot([originalRecord])
        var state = State()
        state.begin(accepted)
        let oldRead = try XCTUnwrap(state.next())
        XCTAssertTrue(try state.complete(original, for: oldRead))
        let review = try XCTUnwrap(state.review)
        let target = try XCTUnwrap(review.filteredDocuments(matching: "selected").first?.targets.first)
        XCTAssertEqual(try Review.validatedTarget(target.record, in: original, input: accepted,
                                                  sourceID: target.sourceID), originalRecord)
        XCTAssertThrowsError(try Review.validatedTarget(target.record, in: snapshot([]),
                                                        input: accepted, sourceID: target.sourceID))
        XCTAssertThrowsError(try Review.validatedTarget(target.record,
            in: snapshot([record("original", title: "Selected", snippet: "Changed")]),
            input: accepted, sourceID: target.sourceID))
        state.discard()
        XCTAssertNil(state.review)
        XCTAssertNil(state.input)
        XCTAssertFalse(try state.complete(original, for: oldRead))
        state.begin(try input([capture]))
        XCTAssertFalse(try state.complete(original, for: oldRead))
        let freshRead = try XCTUnwrap(state.next())
        XCTAssertNotEqual(freshRead, oldRead)
        XCTAssertNil(state.review)
        XCTAssertTrue(try state.complete(original, for: freshRead))
        XCTAssertNotEqual(state.review?.input.sourceSnapshotID, accepted.sourceSnapshotID)
    }

    func testLargeGroupFilteringKeepsExactOrderedSubsetAndAllCrossCaptureProvenance() throws {
        let captures = try (0..<64).map { try source("Genesis 1:\($0 + 1)", edition: "edition-\($0)") }
        let accepted = try input(captures)
        var originals: [UUID: TorahRelatedDocumentsSnapshot] = [:]
        for (sourceIndex, capture) in captures.enumerated() {
            let reference = try accepted.selection(for: capture.id).relationshipRef
            let records = (sourceIndex * 64..<(sourceIndex * 64 + 128)).map { index in
                record("record-\(sourceIndex)-\(index)", object: "object-\(index)", reference: reference,
                       title: "Document \(index)", snippet: "bucket-\(index % 7)",
                       block: "block-\(sourceIndex)-\(index)")
            }
            originals[capture.id] = snapshot(records + records,
                limitations: sourceIndex.isMultiple(of: 2) ? [.resultLimitReached] : [.staleCandidates])
        }
        let review = try Review(input: accepted, snapshots: originals)
        XCTAssertEqual(review.documents.count, 4160)
        XCTAssertEqual(review.documents.reduce(0) { $0 + $1.targets.count }, 8192)
        let chosen = captures[31]
        let expectedIndices = (1984..<2112).filter { $0 % 7 == 3 }
        let expectedObjects = expectedIndices.map { "object-\($0)" }
        let filtered = review.filteredDocuments(matching: "document bucket-3", sourceID: chosen.id,
                                                 locale: Locale(identifier: "en_US"))
        XCTAssertEqual(filtered.map(\.objectID), expectedObjects)
        assertOriginalDocuments(filtered, review.documents.filter { expectedObjects.contains($0.objectID) })
        XCTAssertEqual(filtered.count, 19)
        XCTAssertTrue(filtered.allSatisfy { $0.targets.count == 2 })
        let middle = try XCTUnwrap(review.filteredDocuments(matching: "Document 2048",
                                                            sourceID: chosen.id).first)
        XCTAssertEqual(middle.objectID, "object-2048")
        XCTAssertEqual(middle.targets.map(\.sourceID), [captures[31].id, captures[32].id])
        XCTAssertEqual(middle.targets.map(\.record.blockID), ["block-31-2048", "block-32-2048"])
        XCTAssertEqual(review.input.sources.map(\.id), captures.map(\.id))
        XCTAssertEqual(review.snapshots, originals)
        XCTAssertEqual(review.documents.reduce(0) { $0 + $1.targets.count }, 8192)
    }
}
