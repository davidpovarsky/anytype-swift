import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Exercises the actual View-owned presentation and original model reader
/// boundary with original typed DTO controls. These are not mounted-UI,
/// provider, permission, persistence, or Native acceptance claims.
@MainActor
final class PinkhaSourceComparisonDifferenceReviewPresentationTests: XCTestCase {
    private typealias Consumer = PinkhaSourceComparisonDifferenceReviewPresentation
    private typealias Differences = PinkhaSourceComparisonDifferences
    private typealias Review = Differences.Review

    private struct Sample {
        let leftSource: PinkhaCollectedSource
        let rightSource: PinkhaCollectedSource
        let left: TorahTextDocument
        let right: TorahTextDocument
        let pair: Differences.Pair
        let review: Review

        var context: Consumer.Context { .init(pair: pair, left: left, right: right) }
    }

    private func source(_ reference: TorahSourceReference, id: UUID) throws -> PinkhaCollectedSource {
        let association = TorahAssociationItem(id: reference.canonicalRef, kind: .ref, role: .context,
            providerID: reference.providerID, externalID: reference.canonicalRef,
            canonicalKey: reference.canonicalRef, labelHe: "בראשית א׳", labelEn: reference.canonicalRef)
        return try .init(id: id, association: association, collectedAt: Date(timeIntervalSince1970: 0),
                         sourceContext: reference)
    }

    private func sample(leftID: UUID = UUID(), rightID: UUID = UUID(),
                        leftEdition: String = "controlled-first-edition",
                        leftTexts: [String] = ["alpha שלום", "beta", "unchanged hidden", "beta final"],
                        rightTexts: [String] = ["alpha שָׁלוֹם אחר", "beta changed", "unchanged hidden", "beta last"]) throws -> Sample {
        XCTAssertEqual(leftTexts.count, rightTexts.count)
        let a = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis", editionID: leftEdition,
                                     canonicalRef: "Genesis 1:26", sectionRef: "Genesis 1")
        let b = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
                                     editionID: "controlled-second-edition",
                                     canonicalRef: "Genesis 1:26", sectionRef: "Genesis 1")
        let leftSource = try source(a, id: leftID), rightSource = try source(b, id: rightID)
        let left = TorahTextDocument(providerID: "sefaria", requestedRef: a.canonicalRef,
            canonicalRef: a.canonicalRef, hebrewRef: "בראשית א׳:כ״ו", sectionRef: "Genesis 1",
            segments: leftTexts.enumerated().map {
                .init(canonicalRef: "Genesis 1:\($0.offset + 26)", hebrewRef: "קטע \($0.offset)",
                      text: $0.element, ordinal: $0.offset + 26)
            },
            version: .init(language: "he", actualLanguage: "he", versionTitle: "First controlled edition",
                           license: "test license A", direction: "rtl"),
            rawProviderPayload: "complete controlled first receipt", resolvedSource: a)
        let right = TorahTextDocument(providerID: "sefaria", requestedRef: b.canonicalRef,
            canonicalRef: b.canonicalRef, hebrewRef: "בראשית א׳:כ״ו", sectionRef: "Genesis 1",
            segments: rightTexts.enumerated().map {
                .init(canonicalRef: "Genesis 1:\($0.offset + 26)", hebrewRef: "קטע \($0.offset)",
                      text: $0.element, ordinal: $0.offset + 26)
            },
            version: .init(language: "he", actualLanguage: "he", versionTitle: "Second controlled edition",
                           license: "test license B", direction: "rtl"),
            rawProviderPayload: "complete controlled second receipt", resolvedSource: b)
        let pair = Differences.Pair(left: .init(leftSource), right: .init(rightSource), leftRetry: 0, rightRetry: 0)
        var state = Differences.Presentation()
        let request = try XCTUnwrap(state.begin(pair))
        XCTAssertTrue(state.complete(request, left: left, right: right))
        return Sample(leftSource: leftSource, rightSource: rightSource, left: left, right: right, pair: pair,
                      review: try XCTUnwrap(state.review(for: pair)))
    }

    private func installed(_ sample: Sample) throws -> (Consumer, UUID, UUID) {
        let consumer = Consumer()
        consumer.install(sample.review, context: sample.context, localeIdentifier: "he")
        return (consumer, try XCTUnwrap(consumer.id), try XCTUnwrap(consumer.navigation?.id))
    }

    private func patch(_ document: TorahTextDocument,
                       _ change: (inout [String: Any]) -> Void) throws -> TorahTextDocument {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(
            with: JSONEncoder().encode(document)) as? [String: Any])
        change(&object)
        return try JSONDecoder().decode(TorahTextDocument.self,
            from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
    }

    func testActualPresentationInstallsAcceptedPairAndOriginalCounts() throws {
        let sample = try sample()
        let (consumer, id, navigationID) = try installed(sample)
        XCTAssertEqual(consumer.review?.id, sample.review.id)
        XCTAssertEqual(consumer.review?.comparison.loadedSegmentCount, 4)
        XCTAssertEqual(consumer.review?.comparison.changedSegmentCount, 3)
        XCTAssertEqual(consumer.navigation?.rows.count, 3)
        XCTAssertEqual(consumer.navigation?.position, 1)
        XCTAssertEqual(consumer.navigation?.selected?.first.canonicalRef, "Genesis 1:26")
        XCTAssertEqual(consumer.query, "")
        XCTAssertNil(consumer.error)
        consumer.install(sample.review, context: sample.context, localeIdentifier: "he")
        XCTAssertEqual(consumer.id, id)
        XCTAssertEqual(consumer.navigation?.id, navigationID)
        XCTAssertEqual(consumer.review?.document(for: .first).version.license, "test license A")
        XCTAssertEqual(consumer.review?.document(for: .second).version.license, "test license B")
    }

    func testDirectChoiceReturnsBothOriginalScrollTargetsOnlyAfterValidation() throws {
        let sample = try sample()
        let (consumer, id, navigationID) = try installed(sample)
        let row = try XCTUnwrap(sample.review.rows.last)
        let selected = try consumer.select(row.id, presentationID: id, navigationID: navigationID, context: sample.context)
        XCTAssertEqual(selected.first.id, "Genesis 1:29")
        XCTAssertEqual(selected.second.id, "Genesis 1:29")
        XCTAssertEqual(selected.loadedIndex, 3)
        XCTAssertEqual(consumer.navigation?.selectedID, row.id)
        XCTAssertEqual(consumer.navigation?.position, 3)
        XCTAssertEqual(Data(selected.first.text.utf8), Data(sample.left.segments[3].text.utf8))
        XCTAssertEqual(Data(selected.second.text.utf8), Data(sample.right.segments[3].text.utf8))
        XCTAssertEqual(consumer.id, id)
        XCTAssertNil(consumer.error)
    }

    func testPreviousNextWrapWithinFilteredChangedRows() throws {
        let sample = try sample()
        let (consumer, id, _) = try installed(sample)
        consumer.setQuery("beta", presentationID: id, localeIdentifier: "en")
        let navigationID = try XCTUnwrap(consumer.navigation?.id)
        XCTAssertEqual(consumer.navigation?.rows.count, 2)
        XCTAssertEqual(consumer.navigation?.position, 1)
        let previous = try consumer.move(.previous, presentationID: id, navigationID: navigationID, context: sample.context)
        XCTAssertEqual(previous?.loadedIndex, 3)
        XCTAssertEqual(consumer.navigation?.position, 2)
        let next = try consumer.move(.next, presentationID: id, navigationID: navigationID, context: sample.context)
        XCTAssertEqual(next?.loadedIndex, 1)
        XCTAssertEqual(consumer.navigation?.position, 1)
        XCTAssertEqual(consumer.navigation?.rows.map(\.loadedIndex), [1, 3])
        XCTAssertNil(consumer.error)
    }

    func testQueryRetainsEligibleChoiceAndLocaleChangesOnlyDisplayMembership() throws {
        let sample = try sample()
        let (consumer, id, initialNavigationID) = try installed(sample)
        let last = try XCTUnwrap(sample.review.rows.last)
        _ = try consumer.select(last.id, presentationID: id, navigationID: initialNavigationID, context: sample.context)
        consumer.setQuery("beta", presentationID: id, localeIdentifier: "en")
        XCTAssertEqual(consumer.navigation?.selectedID, last.id)
        XCTAssertEqual(consumer.navigation?.position, 2)
        let filteredID = try XCTUnwrap(consumer.navigation?.id)
        consumer.setLocale("he", presentationID: id)
        XCTAssertNotEqual(consumer.navigation?.id, filteredID)
        XCTAssertEqual(consumer.navigation?.selectedID, last.id)
        XCTAssertEqual(consumer.navigation?.localeIdentifier, "he")
        XCTAssertEqual(consumer.review?.id, sample.review.id)
        XCTAssertEqual(consumer.id, id)
        XCTAssertEqual(consumer.review?.rows.count, 3)
    }

    func testFilteredEmptyResetAndAcceptedZeroRemainHonest() throws {
        let sample = try sample()
        let (consumer, id, _) = try installed(sample)
        consumer.setQuery("unchanged hidden", presentationID: id, localeIdentifier: "en")
        XCTAssertEqual(consumer.navigation?.rows.count, 0)
        XCTAssertNil(consumer.navigation?.selectedID)
        XCTAssertNil(consumer.navigation?.position)
        XCTAssertEqual(consumer.review?.rows.count, 3)
        XCTAssertNil(try consumer.move(.next, presentationID: id,
            navigationID: XCTUnwrap(consumer.navigation?.id), context: sample.context))
        consumer.setQuery("", presentationID: id, localeIdentifier: "en")
        XCTAssertEqual(consumer.navigation?.rows.count, 3)
        XCTAssertEqual(consumer.navigation?.position, 1)
        let equal = try self.sample(leftTexts: ["identical"], rightTexts: ["identical"])
        consumer.install(equal.review, context: equal.context, localeIdentifier: "he")
        XCTAssertNotNil(consumer.id)
        XCTAssertTrue(try XCTUnwrap(consumer.review).comparison.isAvailable)
        XCTAssertEqual(consumer.review?.comparison.loadedSegmentCount, 1)
        XCTAssertEqual(consumer.navigation?.rows.count, 0)
        XCTAssertNil(consumer.error)
    }

    func testSameCaptureUUIDWithChangedOriginalInputCannotUseOldAction() throws {
        let sample = try sample()
        let changed = try self.sample(leftID: sample.leftSource.id, rightID: sample.rightSource.id,
                                      leftEdition: "replacement-edition")
        XCTAssertEqual(changed.leftSource.id, sample.leftSource.id)
        XCTAssertNotEqual(changed.pair, sample.pair)
        let (consumer, id, navigationID) = try installed(sample)
        let row = try XCTUnwrap(sample.review.rows.first)
        XCTAssertThrowsError(try consumer.select(row.id, presentationID: id, navigationID: navigationID,
                                                context: changed.context)) {
            XCTAssertEqual($0 as? Review.Failure, .changedPair)
        }
        XCTAssertNil(consumer.id)
        XCTAssertNil(consumer.review)
        XCTAssertNil(consumer.navigation)
        XCTAssertEqual(consumer.error, .changedPair)
        consumer.install(changed.review, context: changed.context, localeIdentifier: "he")
        XCTAssertNotEqual(consumer.id, id)
        XCTAssertEqual(consumer.review?.id, changed.review.id)
        XCTAssertNil(consumer.error)
    }

    func testExplicitRetryRetiresAuthorityEvenWhenLoadedPayloadIsEqual() throws {
        let sample = try sample()
        let (consumer, id, navigationID) = try installed(sample)
        let retry = Differences.Pair(left: sample.pair.left, right: sample.pair.right, leftRetry: 0, rightRetry: 1)
        let context = Consumer.Context(pair: retry, left: sample.left, right: sample.right)
        let row = try XCTUnwrap(sample.review.rows.first)
        XCTAssertThrowsError(try consumer.select(row.id, presentationID: id, navigationID: navigationID, context: context))
        XCTAssertNil(consumer.id)
        XCTAssertEqual(consumer.error, .changedPair)
        var original = Differences.Presentation()
        let request = try XCTUnwrap(original.begin(retry))
        XCTAssertTrue(original.complete(request, left: sample.left, right: sample.right))
        consumer.install(try XCTUnwrap(original.review(for: retry)), context: context, localeIdentifier: "he")
        XCTAssertNotNil(consumer.id)
        XCTAssertNotEqual(consumer.id, id)
        XCTAssertEqual(consumer.review?.pair, retry)
    }

    func testChangedHiddenDTORefusesOldRenderedNavigationAndReader() throws {
        let sample = try sample()
        let row = try XCTUnwrap(sample.review.rows.first)
        let hiddenText = try patch(sample.left) { object in
            var segments = object["segments"] as! [[String: Any]]
            segments[2]["text"] = "hidden replacement"
            object["segments"] = segments
        }
        let hiddenMetadata = try patch(sample.left) { $0["rawProviderPayload"] = "changed original receipt" }
        for changed in [hiddenText, hiddenMetadata] {
            let (consumer, id, navigationID) = try installed(sample)
            let context = Consumer.Context(pair: sample.pair, left: changed, right: sample.right)
            XCTAssertThrowsError(try consumer.consumeReader(row.id, presentationID: id,
                navigationID: navigationID, context: context)) {
                XCTAssertEqual($0 as? Review.Failure, .changedDocument)
            }
            XCTAssertNil(consumer.id)
            XCTAssertNil(consumer.navigation)
            XCTAssertEqual(consumer.error, .changedDocument)
            XCTAssertEqual(Data(row.first.text.utf8), Data(changed.segments[0].text.utf8))
        }
    }

    func testMissingLoadingAndErrorPaneContextCannotInstallOldSuccess() throws {
        let sample = try sample()
        var loading = sample.context
        loading.isLoading = true
        var failed = sample.context
        failed.hasError = true
        let missing = Consumer.Context(pair: sample.pair, left: nil, right: sample.right)
        let noPair = Consumer.Context(pair: nil, left: sample.left, right: sample.right)
        for context in [loading, failed, missing, noPair] {
            let (consumer, id, navigationID) = try installed(sample)
            consumer.install(sample.review, context: context, localeIdentifier: "he")
            XCTAssertNil(consumer.id)
            XCTAssertNil(consumer.review)
            XCTAssertNil(consumer.navigation)
            XCTAssertThrowsError(try consumer.select(sample.review.rows[0].id, presentationID: id,
                navigationID: navigationID, context: context))
        }
        let noProvenance = try patch(sample.right) { $0.removeValue(forKey: "resolvedSource") }
        var original = Differences.Presentation()
        let request = try XCTUnwrap(original.begin(sample.pair))
        XCTAssertTrue(original.complete(request, left: sample.left, right: noProvenance))
        let consumer = Consumer()
        consumer.install(original.review(for: sample.pair),
                         context: .init(pair: sample.pair, left: sample.left, right: noProvenance),
                         localeIdentifier: "he")
        XCTAssertNil(consumer.id, "Unavailable is not a successful empty review")
    }

    func testDisablingAndReopeningSameCachedReviewCreatesFreshPresentation() throws {
        let sample = try sample()
        let (consumer, id, navigationID) = try installed(sample)
        var disabled = sample.context
        disabled.isEnabled = false
        consumer.install(sample.review, context: disabled, localeIdentifier: "he")
        XCTAssertNil(consumer.id)
        consumer.install(sample.review, context: sample.context, localeIdentifier: "he")
        let replacementID = try XCTUnwrap(consumer.id)
        XCTAssertNotEqual(replacementID, id)
        XCTAssertEqual(consumer.review?.id, sample.review.id)
        XCTAssertThrowsError(try consumer.select(sample.review.rows[0].id, presentationID: id,
            navigationID: navigationID, context: sample.context))
        XCTAssertEqual(consumer.id, replacementID)
        XCTAssertNil(consumer.error)
    }

    func testOriginalInsertionAdmissionRetiresReviewWithoutCancellingOperation() throws {
        let sample = try sample(
            leftEdition: #"{"family":"hebrew","language":"he","title":"First controlled edition"}"#
        )
        let sourceContext = try XCTUnwrap(sample.leftSource.sourceContext)
        let transfer = TorahSourceTransfer(providerID: sourceContext.providerID,
            canonicalRef: sourceContext.canonicalRef, hebrewRef: "בראשית א׳:כ״ו",
            sectionRef: sourceContext.sectionRef, text: sample.left.segments[0].text,
            versionTitle: sample.left.version.versionTitle, license: sample.left.version.license,
            direction: sample.left.version.direction, rawProviderPayload: sample.left.rawProviderPayload,
            retrievedAt: Date(timeIntervalSince1970: 0), sourceContext: sourceContext)
        let captured = try PinkhaCollectedSource(id: sample.leftSource.id, association: sample.leftSource.association,
            excerpt: transfer, permitsExcerptRetention: true, sourceContext: sourceContext)
        let insertion = PinkhaSourceComparisonInsertion()
        defer { insertion.retire() } // queued-only test cleanup; no native operation is dispatched
        let request = try PinkhaSourceComparisonInsertion.Request(source: captured)
        XCTAssertTrue(insertion.begin(request))
        let (consumer, id, navigationID) = try installed(sample)
        var busy = sample.context
        busy.insertionInFlight = insertion.isInFlight
        consumer.install(sample.review, context: busy, localeIdentifier: "he")
        XCTAssertNil(consumer.id)
        XCTAssertThrowsError(try consumer.select(sample.review.rows[0].id, presentationID: id,
            navigationID: navigationID, context: busy))
        XCTAssertEqual(insertion.phase, .queued)
        XCTAssertEqual(insertion.request?.id, request.id)
        XCTAssertTrue(insertion.isInFlight)
        XCTAssertFalse(insertion.canBegin)
        XCTAssertTrue(request.matches(captured))
        XCTAssertNil(insertion.error)
    }

    func testCloseRetiresSynchronouslyAndRepeatedCleanupIsIdempotent() throws {
        let sample = try sample()
        let (consumer, id, navigationID) = try installed(sample)
        consumer.retire(presentationID: id)
        XCTAssertNil(consumer.id)
        XCTAssertNil(consumer.review)
        XCTAssertNil(consumer.navigation)
        XCTAssertEqual(consumer.query, "")
        XCTAssertThrowsError(try consumer.consumeReader(sample.review.rows[0].id, presentationID: id,
            navigationID: navigationID, context: sample.context))
        consumer.retire(presentationID: id)
        consumer.retire()
        XCTAssertNil(consumer.id)
        XCTAssertNil(consumer.error)
    }

    func testOldPresentationCleanupCannotRetireReplacement() throws {
        let sample = try sample()
        let (consumer, oldID, oldNavigationID) = try installed(sample)
        consumer.retire(presentationID: oldID)
        let next = try self.sample()
        consumer.install(next.review, context: next.context, localeIdentifier: "he")
        let currentID = try XCTUnwrap(consumer.id)
        let currentNavigationID = try XCTUnwrap(consumer.navigation?.id)
        consumer.retire(presentationID: oldID, error: .changedDocument)
        consumer.setQuery("stale query", presentationID: oldID, localeIdentifier: "en")
        XCTAssertThrowsError(try consumer.move(.next, presentationID: oldID,
            navigationID: oldNavigationID, context: sample.context))
        XCTAssertEqual(consumer.id, currentID)
        XCTAssertEqual(consumer.navigation?.id, currentNavigationID)
        XCTAssertEqual(consumer.review?.id, next.review.id)
        XCTAssertEqual(consumer.query, "")
        XCTAssertNil(consumer.error)
    }

    func testFirstReaderUsesOriginalModelSourceContextAndExactSelectedSegment() throws {
        let sample = try sample()
        let (consumer, id, navigationID) = try installed(sample)
        let selected = try XCTUnwrap(sample.review.rows.last)
        let row = try consumer.consumeReader(selected.id, presentationID: id,
                                             navigationID: navigationID, context: sample.context)
        let selection = try sample.leftSource.readingSelection(document: sample.left,
                                                              preferredSegmentRef: row.first.canonicalRef)
        XCTAssertNil(consumer.id)
        XCTAssertEqual(selection.providerID, sample.leftSource.association.providerID)
        XCTAssertEqual(selection.canonicalRef, sample.left.canonicalRef)
        XCTAssertEqual(selection.preferredSegmentRef, "Genesis 1:29")
        XCTAssertEqual(selection.sourceContext, sample.left.resolvedSource)
        XCTAssertEqual(selection.expectedSource, sample.left.resolvedSource)
        XCTAssertNotEqual(selection.sourceContext?.editionID, sample.right.resolvedSource?.editionID)
        XCTAssertEqual(Data(row.first.text.utf8), Data(sample.left.segments[3].text.utf8))
    }

    func testSecondReaderKeepsOriginalEditionAndConsumesCurrentPresentationOnce() throws {
        let sample = try sample()
        let (consumer, id, navigationID) = try installed(sample)
        let selected = try XCTUnwrap(sample.review.rows.first)
        let row = try consumer.consumeReader(selected.id, presentationID: id,
                                             navigationID: navigationID, context: sample.context)
        let selection = try sample.rightSource.readingSelection(document: sample.right,
                                                               preferredSegmentRef: row.second.canonicalRef)
        XCTAssertEqual(selection.sourceContext, sample.right.resolvedSource)
        XCTAssertEqual(selection.expectedSource, sample.right.resolvedSource)
        XCTAssertEqual(selection.preferredSegmentRef, selected.second.canonicalRef)
        XCTAssertEqual(selection.sourceContext?.editionID, "controlled-second-edition")
        XCTAssertNil(consumer.id)
        XCTAssertNil(consumer.navigation)
        XCTAssertThrowsError(try consumer.consumeReader(selected.id, presentationID: id,
            navigationID: navigationID, context: sample.context)) {
            XCTAssertEqual($0 as? Review.Failure, .changedPresentation)
        }
        XCTAssertNil(consumer.error)
    }

    func testStaleFilteredDirectAndReaderCallbacksCannotChangeCurrentSelection() throws {
        let sample = try sample()
        let (consumer, id, oldNavigationID) = try installed(sample)
        let oldRow = try XCTUnwrap(sample.review.rows.first)
        consumer.setQuery("beta", presentationID: id, localeIdentifier: "en")
        let currentNavigationID = try XCTUnwrap(consumer.navigation?.id)
        let currentSelection = consumer.navigation?.selectedID
        XCTAssertNotEqual(oldNavigationID, currentNavigationID)
        XCTAssertThrowsError(try consumer.select(oldRow.id, presentationID: id,
            navigationID: oldNavigationID, context: sample.context))
        XCTAssertThrowsError(try consumer.consumeReader(oldRow.id, presentationID: id,
            navigationID: oldNavigationID, context: sample.context))
        XCTAssertEqual(consumer.id, id)
        XCTAssertEqual(consumer.navigation?.id, currentNavigationID)
        XCTAssertEqual(consumer.navigation?.selectedID, currentSelection)
        XCTAssertEqual(consumer.query, "beta")
        XCTAssertNil(consumer.error)
        let valid = try XCTUnwrap(consumer.navigation?.selected)
        XCTAssertNoThrow(try consumer.select(valid.id, presentationID: id,
            navigationID: currentNavigationID, context: sample.context))
    }
}
