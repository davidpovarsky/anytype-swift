import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Original retained captures and the production Study state, without an App,
/// provider or repository substitute. App mounting and native execution are
/// separate gates. Each suspended test Task is released and joined explicitly.
final class PinkhaResearchSourceStudyNavigationTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias State = PinkhaResearchSourceStudyState
    private let date = Date(timeIntervalSince1970: 123)

    private func source(_ number: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String? = "edition-A", text: String = "בְּרֵאשִׁית e\u{0301} 📖",
                        group: String = "סוגיה") throws -> PinkhaCollectedSource {
        let reference = "Genesis 1:1"
        let context = edition.map {
            TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "installation-\(number)",
                canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        }
        var association = TorahAssociationItem(id: "original-\(number)", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: reference, canonicalKey: reference,
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: date)
        association.customMetadata = ["future-metadata": "opaque-\(number)"]
        association.unknownFields = ["future-item": .object(["kept": .bool(true), "value": .number(42)])]
        let transfer = saved ? TorahSourceTransfer(providerID: "sefaria", canonicalRef: reference,
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
            versionTitle: "Recorded display title", license: "CC-BY", direction: "rtl",
            rawProviderPayload: "{\"opaque\":\"provider-\(number)\"}", retrievedAt: date,
            sourceContext: context) : nil
        return try .init(id: id, association: association, excerpt: transfer,
            permitsExcerptRetention: saved, group: group, collectedAt: date, sourceContext: context)
    }

    private func input(_ sources: [PinkhaCollectedSource], group: String = "סוגיה",
                       space: String = "space", object: String = "document",
                       generation: UUID = UUID()) throws -> Study.Input {
        try .init(sources: sources, group: group, spaceID: space, objectID: object,
                  sourceSnapshotID: generation)
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private func ready(_ study: Study) throws -> State {
        var state = State()
        let request = state.begin(study)
        XCTAssertTrue(try state.complete(request, current: study.input))
        return state
    }

    func testImmutableLookupPreservesEveryCaptureOrderEditionAndLinkOnlyRow() throws {
        let first = try source(0, edition: "edition-A", text: "\u{00e9}")
        let link = try source(1, saved: false)
        let secondEdition = try source(2, edition: "edition-B", text: "e\u{0301}")
        let repeatReference = try source(3, edition: "edition-A")
        let legacy = try source(4, edition: nil)
        let emptySaved = try source(5, text: "")
        let unrelated = try source(6, group: "other")
        let captures = [first, link, secondEdition, repeatReference, legacy, emptySaved, unrelated]
        let reopened = try JSONDecoder().decode([PinkhaCollectedSource].self, from: bytes(captures))
        let study = try Study(input: input(reopened))
        let expected = [first, secondEdition, repeatReference, legacy, emptySaved]
        XCTAssertEqual(study.input.sources.map(\.id), Array(captures.dropLast()).map(\.id))
        XCTAssertEqual(study.savedSourceIDs, expected.map(\.id))
        XCTAssertEqual(study.savedCount, 5)
        XCTAssertEqual(study.totalCount, 6)
        XCTAssertEqual(study.linkOnlyCount, 1)
        for (index, capture) in expected.enumerated() {
            XCTAssertEqual(study.savedIndex(for: capture.id), index)
            XCTAssertEqual(try bytes(study.source(at: index)), try bytes(capture))
        }
        XCTAssertNil(study.savedIndex(for: link.id))
        XCTAssertNil(study.savedIndex(for: unrelated.id))
        XCTAssertNil(study.savedIndex(for: UUID()))
        XCTAssertNotEqual(Data(try XCTUnwrap(first.excerpt).text.utf8),
                          Data(try XCTUnwrap(secondEdition.excerpt).text.utf8))
        XCTAssertThrowsError(try input([first, first]), "Original duplicate UUID rejection is retained")
    }

    func testDirectSelectionReachesDistantCaptureAndPreservesOriginalReaderRules() throws {
        let captures = try [source(0), source(1, saved: false), source(2),
                            source(3, edition: "edition-B"), source(4, edition: nil)]
        let study = try Study(input: input(captures))
        var state = try ready(study)
        let first = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: first.id))
        let distant = try XCTUnwrap(state.select(sourceID: captures[3].id, from: index.id))
        XCTAssertEqual(distant.index, 2)
        XCTAssertNil(state.presentation)
        XCTAssertNil(state.indexPresentation)
        XCTAssertTrue(state.isCurrent(distant))
        XCTAssertTrue(try state.complete(distant, current: study.input))
        let selected = try XCTUnwrap(state.presentation)
        XCTAssertEqual(selected.source.id, captures[3].id)
        XCTAssertEqual(selected.index, 2)
        XCTAssertEqual(try bytes(selected.source), try bytes(captures[3]))
        XCTAssertEqual(selected.input.sourceID, captures[3].id)
        XCTAssertTrue(try state.consumeReader(from: selected.id, current: study.input, selected: selected.input))
        XCTAssertFalse(try state.consumeReader(from: selected.id, current: study.input, selected: selected.input))
        state = try ready(study)
        let reopened = try XCTUnwrap(state.presentation)
        let legacyIndex = try XCTUnwrap(state.beginIndex(from: reopened.id))
        let legacyRead = try XCTUnwrap(state.select(sourceID: captures[4].id, from: legacyIndex.id))
        XCTAssertTrue(try state.complete(legacyRead, current: study.input))
        let legacy = try XCTUnwrap(state.presentation)
        let review = try PinkhaCollectedSourceReview(input: legacy.input, sources: study.input.sources,
                                                     spaceID: "space", objectID: "document")
        XCTAssertEqual(try bytes(review.document), try bytes(XCTUnwrap(captures[4].capturedDocument)))
        XCTAssertNil(review.document.resolvedSource)
        XCTAssertThrowsError(try review.source.selection) {
            XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
        }
    }

    func testOnlyOriginalSavedUUIDCanConsumeAnIndex() throws {
        let first = try source(0)
        let sameReference = try source(1)
        let link = try source(2, saved: false)
        let lookalike = try source(0)
        let study = try Study(input: input([first, link, sameReference]))
        var state = try ready(study)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        for foreignID in [link.id, lookalike.id, UUID()] {
            XCTAssertNil(state.select(sourceID: foreignID, from: index.id))
            XCTAssertTrue(state.isCurrent(indexID: index.id))
            XCTAssertNil(state.presentation)
        }
        XCTAssertNil(state.select(sourceID: first.id, from: UUID()))
        XCTAssertTrue(state.isCurrent(indexID: index.id))
        let request = try XCTUnwrap(state.select(sourceID: sameReference.id, from: index.id))
        XCTAssertEqual(request.index, 1)
        XCTAssertTrue(try state.complete(request, current: study.input))
        XCTAssertEqual(state.presentation?.source.id, sameReference.id)
        XCTAssertEqual(try bytes(XCTUnwrap(state.presentation).source), try bytes(sameReference))
    }

    func testOpeningAndConsumingIndexRetiresAllPriorPresentationCallbacks() throws {
        let study = try Study(input: input([source(0), source(1), source(2)]))
        var state = State()
        let originalRequest = state.begin(study)
        XCTAssertTrue(try state.complete(originalRequest, current: study.input))
        let oldCard = try XCTUnwrap(state.presentation)
        let firstIndex = try XCTUnwrap(state.beginIndex(from: oldCard.id))
        XCTAssertNil(state.presentation)
        XCTAssertFalse(state.isLoading)
        XCTAssertFalse(state.canRetry)
        XCTAssertNil(state.retry())
        XCTAssertFalse(state.isCurrent(presentationID: oldCard.id, sourceID: oldCard.source.id))
        XCTAssertNil(state.move(.next, from: oldCard.id))
        XCTAssertNil(state.refresh(from: oldCard.id))
        XCTAssertNil(state.beginIndex(from: oldCard.id))
        XCTAssertFalse(try state.consumeReader(from: oldCard.id, current: study.input, selected: oldCard.input))
        XCTAssertFalse(try state.complete(originalRequest, current: study.input))
        let selected = try XCTUnwrap(state.select(sourceID: study.savedSourceIDs[2], from: firstIndex.id))
        XCTAssertFalse(state.isCurrent(indexID: firstIndex.id))
        XCTAssertNil(state.returnFromIndex(firstIndex.id))
        XCTAssertNil(state.select(sourceID: study.savedSourceIDs[1], from: firstIndex.id))
        XCTAssertTrue(try state.complete(selected, current: study.input))
        let newCard = try XCTUnwrap(state.presentation)
        let secondIndex = try XCTUnwrap(state.beginIndex(from: newCard.id))
        XCTAssertNotEqual(secondIndex.id, firstIndex.id)
        XCTAssertNil(state.select(sourceID: oldCard.source.id, from: firstIndex.id))
        XCTAssertTrue(state.isCurrent(indexID: secondIndex.id))
        XCTAssertFalse(state.fail(URLError(.timedOut), for: selected))
        XCTAssertTrue(state.isCurrent(indexID: secondIndex.id))
    }

    func testReturnFromIndexRetainsOriginAndRequiresFreshRead() throws {
        let study = try Study(input: input([source(0), source(1, saved: false), source(2), source(3)]))
        var state = try ready(study)
        let first = try XCTUnwrap(state.presentation)
        let firstIndex = try XCTUnwrap(state.beginIndex(from: first.id))
        let direct = try XCTUnwrap(state.select(sourceID: study.savedSourceIDs[2], from: firstIndex.id))
        XCTAssertTrue(try state.complete(direct, current: study.input))
        let origin = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: origin.id))
        XCTAssertEqual(index.originSourceID, origin.source.id)
        XCTAssertEqual(index.originIndex, 2)
        let returning = try XCTUnwrap(state.returnFromIndex(index.id))
        XCTAssertEqual(returning.index, origin.index)
        XCTAssertNil(state.presentation, "Returning cannot resurrect retained text before the new read")
        XCTAssertNil(state.indexPresentation)
        XCTAssertTrue(state.isLoading)
        XCTAssertNil(state.returnFromIndex(index.id))
        XCTAssertFalse(try state.consumeReader(from: origin.id, current: study.input, selected: origin.input))
        XCTAssertTrue(try state.complete(returning, current: study.input))
        let returned = try XCTUnwrap(state.presentation)
        XCTAssertEqual(returned.source.id, origin.source.id)
        XCTAssertEqual(returned.index, origin.index)
        XCTAssertNotEqual(returned.id, origin.id)
        XCTAssertEqual(returned.input, origin.input)
    }

    func testSelectionRejectsChangedCompleteGroupPayloadScopeAndGeneration() throws {
        let first = try source(0, text: "\u{00e9}")
        let link = try source(1, saved: false)
        let target = try source(2)
        let generation = UUID()
        let accepted = try input([first, link, target], group: "", space: "\u{00e9}",
                                 object: "\u{00e9}", generation: generation)
        let study = try Study(input: accepted)
        let changedText = try source(0, id: first.id, text: "e\u{0301}")
        let changedEdition = try source(2, id: target.id, edition: "edition-B")
        let replacedLink = try source(3, saved: false)
        let alternatives = [
            try input([changedText, link, target], group: "", space: "\u{00e9}",
                      object: "\u{00e9}", generation: generation),
            try input([first, link, changedEdition], group: "", space: "\u{00e9}",
                      object: "\u{00e9}", generation: generation),
            try input([first, target], group: "", space: "\u{00e9}",
                      object: "\u{00e9}", generation: generation),
            try input([first, replacedLink, target], group: "", space: "\u{00e9}",
                      object: "\u{00e9}", generation: generation),
            try input([target, link, first], group: "", space: "\u{00e9}",
                      object: "\u{00e9}", generation: generation),
            try input([first, link, target], group: "", space: "\u{00e9}",
                      object: "\u{00e9}", generation: UUID()),
            try input([first, link, target], group: "", space: "e\u{0301}",
                      object: "\u{00e9}", generation: generation),
            try input([first, link, target], group: "", space: "\u{00e9}",
                      object: "e\u{0301}", generation: generation),
            try input([first, link, target], group: "סוגיה", space: "\u{00e9}",
                      object: "\u{00e9}", generation: generation)
        ]
        for current in alternatives {
            var state = try ready(study)
            let old = try XCTUnwrap(state.presentation)
            let index = try XCTUnwrap(state.beginIndex(from: old.id))
            let request = try XCTUnwrap(state.select(sourceID: target.id, from: index.id))
            XCTAssertThrowsError(try state.complete(request, current: current)) {
                XCTAssertEqual($0 as? Study.Failure, .changedInput)
            }
            XCTAssertNil(state.study)
            XCTAssertNil(state.presentation)
            XCTAssertNil(state.indexPresentation)
            XCTAssertFalse(state.canRetry)
            XCTAssertFalse(try state.complete(request, current: accepted))
            XCTAssertNil(state.returnFromIndex(index.id))
        }
        var returningState = try ready(study)
        let origin = try XCTUnwrap(returningState.presentation)
        let returningIndex = try XCTUnwrap(returningState.beginIndex(from: origin.id))
        let returning = try XCTUnwrap(returningState.returnFromIndex(returningIndex.id))
        XCTAssertThrowsError(try returningState.complete(returning, current: alternatives[0]))
        XCTAssertNil(returningState.presentation)
    }

    func testSelectionFailureRetryCancellationAndAccessRetirementKeepExactTarget() throws {
        let study = try Study(input: input([source(0), source(1), source(2)]))
        var state = try ready(study)
        let original = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: original.id))
        let failed = try XCTUnwrap(state.select(sourceID: study.savedSourceIDs[2], from: index.id))
        XCTAssertTrue(state.fail(URLError(.timedOut), for: failed))
        XCTAssertTrue(state.canRetry)
        XCTAssertNil(state.indexPresentation)
        XCTAssertNil(state.presentation)
        let retry = try XCTUnwrap(state.retry())
        XCTAssertEqual(retry.index, 2)
        XCTAssertNotEqual(retry.id, failed.id)
        XCTAssertFalse(try state.complete(failed, current: study.input))
        XCTAssertFalse(state.fail(URLError(.badServerResponse), for: failed))
        XCTAssertTrue(try state.complete(retry, current: study.input))
        XCTAssertEqual(state.presentation?.source.id, study.savedSourceIDs[2])
        let failures: [Error] = [CancellationError(), TorahRelatedDocumentsAccessError.denied,
                                 TorahRelatedDocumentsAccessError.invalidated]
        for failure in failures {
            state = try ready(study)
            let card = try XCTUnwrap(state.presentation)
            let selector = try XCTUnwrap(state.beginIndex(from: card.id))
            let request = try XCTUnwrap(state.returnFromIndex(selector.id))
            XCTAssertTrue(state.fail(failure, for: request))
            XCTAssertNil(state.study)
            XCTAssertNil(state.presentation)
            XCTAssertNil(state.indexPresentation)
            XCTAssertFalse(state.canRetry)
            XCTAssertFalse(try state.complete(request, current: study.input))
        }
        state = try ready(study)
        let card = try XCTUnwrap(state.presentation)
        let selector = try XCTUnwrap(state.beginIndex(from: card.id))
        state.discard(error: TorahRelatedDocumentsAccessError.invalidated)
        XCTAssertNil(state.select(sourceID: card.source.id, from: selector.id))
        XCTAssertNil(state.returnFromIndex(selector.id))
        XCTAssertNil(state.study)
    }

    @MainActor
    func testHeldOriginalReaderCannotOpenAfterIndexRetiresCard() async throws {
        let study = try Study(input: input([source(0), source(1)]))
        let holder = Holder()
        holder.state = try ready(study)
        let card = try XCTUnwrap(holder.state.presentation)
        let gate = HeldInput()
        let reader = Task { @MainActor in
            let returned = await gate.read()
            return try holder.state.consumeReader(from: card.id, current: returned, selected: card.input)
        }
        await gate.waitUntilEntered()
        let index = holder.state.beginIndex(from: card.id)
        await gate.release(study.input)
        let opened = try await reader.value
        // Every owned continuation has been released and the Task joined before assertions.
        XCTAssertFalse(opened)
        let currentIndex = try XCTUnwrap(index)
        XCTAssertTrue(holder.state.isCurrent(indexID: currentIndex.id))
        XCTAssertNil(holder.state.presentation)
        let request = try XCTUnwrap(holder.state.returnFromIndex(currentIndex.id))
        XCTAssertTrue(try holder.state.complete(request, current: study.input))
        XCTAssertEqual(holder.state.presentation?.source.id, card.source.id)
    }

    @MainActor
    func testHeldDirectSelectionCannotPublishAfterReplacementOrCancellation() async throws {
        let study = try Study(input: input([source(0), source(1), source(2)]))
        for cancel in [false, true] {
            let holder = Holder()
            holder.state = try ready(study)
            let card = try XCTUnwrap(holder.state.presentation)
            let index = try XCTUnwrap(holder.state.beginIndex(from: card.id))
            let request = try XCTUnwrap(holder.state.select(sourceID: study.savedSourceIDs[2], from: index.id))
            let gate = HeldInput()
            let read = Task { @MainActor in
                let returned = await gate.read()
                if Task.isCancelled {
                    _ = holder.state.fail(CancellationError(), for: request)
                    return false
                }
                return try holder.state.complete(request, current: returned)
            }
            await gate.waitUntilEntered()
            let replacement = cancel ? nil : holder.state.begin(study)
            if cancel { read.cancel() }
            await gate.release(study.input)
            let published = try await read.value
            // No assertions or throwing setup occurs while our Task is held.
            XCTAssertFalse(published)
            XCTAssertNil(holder.state.indexPresentation)
            XCTAssertNil(holder.state.select(sourceID: card.source.id, from: index.id))
            if let replacement {
                XCTAssertTrue(holder.state.isCurrent(replacement))
                XCTAssertTrue(try holder.state.complete(replacement, current: study.input))
                XCTAssertEqual(holder.state.presentation?.source.id, study.savedSourceIDs[0])
            } else {
                XCTAssertNil(holder.state.study)
                XCTAssertNil(holder.state.presentation)
            }
        }
    }

    func testLargeGroupIndexesEveryOriginalUUIDAndSelectsLastWithoutWalkingCards() throws {
        let captures = try (0..<4096).map {
            try source($0, saved: !$0.isMultiple(of: 4), edition: "edition-\($0 % 7)",
                       text: "שורה \($0): e\u{0301} \u{00e9} 👨‍👩‍👧‍👦\nסוף")
        }
        let study = try Study(input: input(captures))
        var expectedSavedPosition = 0
        for capture in captures {
            if capture.excerpt == nil {
                XCTAssertNil(study.savedIndex(for: capture.id))
            } else {
                XCTAssertEqual(study.savedIndex(for: capture.id), expectedSavedPosition)
                XCTAssertEqual(try study.source(at: expectedSavedPosition).id, capture.id)
                expectedSavedPosition += 1
            }
        }
        XCTAssertEqual(study.totalCount, 4096)
        XCTAssertEqual(study.savedCount, 3072)
        XCTAssertEqual(study.linkOnlyCount, 1024)
        XCTAssertEqual(expectedSavedPosition, 3072)
        var state = try ready(study)
        let first = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: first.id))
        let last = try XCTUnwrap(captures.last)
        let direct = try XCTUnwrap(state.select(sourceID: last.id, from: index.id))
        XCTAssertEqual(direct.index, 3071)
        XCTAssertTrue(try state.complete(direct, current: study.input))
        let selected = try XCTUnwrap(state.presentation)
        XCTAssertEqual(selected.source.id, last.id)
        XCTAssertEqual(try bytes(selected.source), try bytes(last))
        XCTAssertFalse(selected.canMoveNext)
        XCTAssertTrue(selected.canMovePrevious)
        let backwards = try XCTUnwrap(state.move(.previous, from: selected.id))
        XCTAssertTrue(try state.complete(backwards, current: study.input))
        XCTAssertEqual(state.presentation?.source.id, study.savedSourceIDs[3070])
    }

    func testIndexSearchMatchesOriginalLabelsEditionAndAllWordsAcrossFields() throws {
        let sky = try source(0, text: "שמים")
        let earth = try source(1, text: "ארץ")
        let link = try source(2, saved: false)
        let study = try Study(input: input([sky, link, earth]))

        XCTAssertEqual(study.indexSources(matching: "GENESIS").map(\.id), [sky.id, link.id, earth.id])
        XCTAssertEqual(study.indexSources(matching: "Recorded display").map(\.id), [sky.id, earth.id])
        XCTAssertEqual(study.indexSources(matching: "Genesis Recorded שמים").map(\.id), [sky.id])
        XCTAssertEqual(study.indexSources(matching: "CC-BY ארץ").map(\.id), [earth.id])
        XCTAssertTrue(study.indexSources(matching: "שמים ארץ").isEmpty,
                      "All terms belong to one capture, not to different members of the group")
        XCTAssertTrue(study.indexSources(matching: "edition-A").isEmpty,
                      "An opaque edition identifier is not promoted to a display/search title")
    }

    func testIndexSearchKeepsHebrewUnicodeAndDistinctCaptureBytes() throws {
        let pointed = try source(0, edition: "edition-A", text: "שָׁלוֹם café \u{00e9} 📖")
        let plain = try source(1, edition: "edition-B", text: "שלום cafe\u{0301} e\u{0301} 📖")
        let study = try Study(input: input([pointed, plain]))
        let original = try bytes(study.input.sources)

        for query in ["שלום", "שָׁלוֹם", "CAFÉ", "📖"] {
            let found = study.indexSources(matching: query)
            XCTAssertEqual(found.map(\.id), [pointed.id, plain.id])
            XCTAssertEqual(try bytes(found), original)
        }
        XCTAssertNotEqual(Data(try XCTUnwrap(pointed.excerpt).text.utf8),
                          Data(try XCTUnwrap(plain.excerpt).text.utf8))
        XCTAssertEqual(try bytes(study.input.sources), original)
        XCTAssertEqual(study.savedIndex(for: pointed.id), 0)
        XCTAssertEqual(study.savedIndex(for: plain.id), 1)
    }

    func testIndexSearchNeverSearchesOpaqueProviderPayloadOrProvenanceIDs() throws {
        let capture = try source(7, text: "טקסט שמור", group: "סוגיה")
        let study = try Study(input: input([capture]))
        for hidden in ["provider-7", "opaque-7", "installation-7", "original-profile", "future-item"] {
            XCTAssertTrue(study.indexSources(matching: hidden).isEmpty, hidden)
        }
        XCTAssertEqual(study.indexSources(matching: "sefaria טקסט").map(\.id), [capture.id])
        XCTAssertEqual(study.indexSources(matching: "סוגיה").map(\.id), [capture.id])
    }

    func testClearingOrWhitespaceSearchRestoresRowsWithoutChangingIndexAuthority() throws {
        let first = try source(0, text: "ראשון")
        let link = try source(1, saved: false)
        let last = try source(2, text: "אחרון")
        let study = try Study(input: input([first, link, last]))
        var state = try ready(study)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))

        XCTAssertEqual(study.indexSources(matching: "אחרון").map(\.id), [last.id])
        XCTAssertTrue(study.indexSources(matching: "אין־תוצאה־כזאת").isEmpty)
        for query in ["", " ", "\t\n", "\u{2003}\u{00a0}"] {
            XCTAssertEqual(study.indexSources(matching: query).map(\.id), [first.id, link.id, last.id])
            XCTAssertTrue(state.isCurrent(indexID: index.id))
            XCTAssertEqual(state.indexPresentation?.originSourceID, first.id)
            XCTAssertNil(state.presentation)
        }
        let request = try XCTUnwrap(state.returnFromIndex(index.id))
        XCTAssertTrue(try state.complete(request, current: study.input))
        XCTAssertEqual(state.presentation?.source.id, first.id)
        XCTAssertNotEqual(state.presentation?.id, card.id)
    }

    func testFilteredLinkAndOtherTopicCannotAcquireSavedReadAuthority() throws {
        let saved = try source(0, text: "נבחר")
        let link = try source(1, saved: false)
        let foreign = try source(2, text: "מחוץ", group: "other")
        let study = try Study(input: input([saved, link, foreign]))
        var state = try ready(study)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))

        XCTAssertEqual(study.indexSources(matching: "Genesis").map(\.id), [saved.id, link.id])
        XCTAssertTrue(study.indexSources(matching: "מחוץ").isEmpty)
        XCTAssertNil(state.select(sourceID: link.id, from: index.id))
        XCTAssertNil(state.select(sourceID: foreign.id, from: index.id))
        XCTAssertTrue(state.isCurrent(indexID: index.id))
        let filtered = try XCTUnwrap(study.indexSources(matching: "נבחר").first)
        let request = try XCTUnwrap(state.select(sourceID: filtered.id, from: index.id))
        XCTAssertNil(state.select(sourceID: filtered.id, from: index.id))
        XCTAssertTrue(try state.complete(request, current: study.input))
        XCTAssertEqual(try bytes(XCTUnwrap(state.presentation).source), try bytes(saved))
    }

    func testFilteredSelectionStillRejectsChangesToHiddenMembersAndGeneration() throws {
        let selected = try source(0, text: "נבחר")
        let hidden = try source(1, text: "מוסתר")
        let link = try source(2, saved: false)
        let generation = UUID()
        let accepted = try input([selected, hidden, link], generation: generation)
        let study = try Study(input: accepted)
        let changedHidden = try source(1, id: hidden.id, text: "עודכן")
        let alternatives = [
            try input([selected, changedHidden, link], generation: generation),
            try input([selected, link], generation: generation),
            try input([selected, hidden], generation: generation),
            try input([selected, hidden, link], generation: UUID())
        ]
        for current in alternatives {
            var state = try ready(study)
            let card = try XCTUnwrap(state.presentation)
            let index = try XCTUnwrap(state.beginIndex(from: card.id))
            let found = try XCTUnwrap(study.indexSources(matching: "נבחר").first)
            let request = try XCTUnwrap(state.select(sourceID: found.id, from: index.id))
            XCTAssertThrowsError(try state.complete(request, current: current)) {
                XCTAssertEqual($0 as? Study.Failure, .changedInput)
            }
            XCTAssertNil(state.study)
            XCTAssertNil(state.presentation)
            XCTAssertNil(state.indexPresentation)
            XCTAssertFalse(try state.complete(request, current: accepted))
            XCTAssertNil(state.select(sourceID: selected.id, from: index.id))
        }
    }

    func testLargeFilteredIndexKeepsOriginalPositionAndUnfilteredNextPreviousOrder() throws {
        let captures = try (0..<4096).map {
            try source($0, saved: !$0.isMultiple(of: 4), edition: "edition-\($0 % 7)",
                       text: "קטע \($0) — e\u{0301} 📖")
        }
        let study = try Study(input: input(captures))
        let last = try XCTUnwrap(captures.last)
        let found = study.indexSources(matching: "קטע 4095")
        XCTAssertEqual(found.map(\.id), [last.id])
        XCTAssertEqual(try bytes(XCTUnwrap(found.first)), try bytes(last))
        XCTAssertEqual(study.totalCount, 4096)
        XCTAssertEqual(study.savedCount, 3072)
        XCTAssertEqual(study.savedIndex(for: last.id), 3071)

        var state = try ready(study)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        let request = try XCTUnwrap(state.select(sourceID: last.id, from: index.id))
        XCTAssertTrue(try state.complete(request, current: study.input))
        let selected = try XCTUnwrap(state.presentation)
        XCTAssertEqual(selected.index, 3071)
        XCTAssertFalse(selected.canMoveNext)
        let previous = try XCTUnwrap(state.move(.previous, from: selected.id))
        XCTAssertTrue(try state.complete(previous, current: study.input))
        XCTAssertEqual(state.presentation?.source.id, study.savedSourceIDs[3070],
                       "Index filtering does not rewrite the saved-study sequence")
    }

    @MainActor
    private final class Holder {
        var state = State()
    }

    private actor HeldInput {
        private var entered = false
        private var entryWaiter: CheckedContinuation<Void, Never>?
        private var result: CheckedContinuation<Study.Input, Never>?

        func read() async -> Study.Input {
            await withCheckedContinuation { continuation in
                precondition(result == nil && !entered)
                result = continuation
                entered = true
                entryWaiter?.resume()
                entryWaiter = nil
            }
        }

        func waitUntilEntered() async {
            if entered { return }
            await withCheckedContinuation { continuation in
                precondition(entryWaiter == nil)
                entryWaiter = continuation
            }
        }

        func release(_ input: Study.Input) {
            let pending = result
            result = nil
            pending?.resume(returning: input)
        }
    }
}
