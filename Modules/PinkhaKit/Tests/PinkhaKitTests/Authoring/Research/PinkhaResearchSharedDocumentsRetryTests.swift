import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchSharedDocumentsRetryTests: XCTestCase {
    private typealias Review = PinkhaResearchSharedDocuments
    private typealias Load = PinkhaResearchSharedDocumentsLoadState
    private let date = Date(timeIntervalSince1970: 123)
    private let a = "Genesis 1:1"
    private let b = "Genesis 1:2"

    private func source(_ reference: String, id: UUID = UUID(), group: String = "") throws
        -> PinkhaCollectedSource {
        let item = TorahAssociationItem(kind: .ref, role: .context, providerID: "sefaria",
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

    private func partial(_ pair: Review.Input, retained side: Review.Side,
                         snapshot: TorahRelatedDocumentsSnapshot) throws -> Load {
        var state = Load()
        let request = state.begin(pair)
        XCTAssertTrue(try state.complete(snapshot, side: side, for: request))
        XCTAssertTrue(state.fail(URLError(.timedOut), side: side == .first ? .second : .first,
                                 for: request))
        return state
    }

    func testRetrySecondRetainsCompleteFirstSnapshotAndBuildsOriginalIntersection() throws {
        let first = try source(a, group: "קבוצה מלאה")
        let second = try source(b, group: "קבוצה אחרת")
        let pair = try input(first: first, second: second)
        let target = record("left-\u{00e9}", object: "shared", reference: a,
                            block: "e\u{0301}", title: "כותרת \u{00e9}", canUnlink: true)
        let note = record("note", object: "note-object", reference: a, kind: .note)
        let left = snapshot([target, target, note], coverage: .indexedDocumentsOnly,
                            limitations: [.blockAssociationsNotIndexed, .resultLimitReached])
        var state = try partial(pair, retained: .first, snapshot: left)
        let retry = try XCTUnwrap(state.beginRetry(.second, input: pair))
        XCTAssertEqual(retry.side, .second)
        XCTAssertEqual(state.input, pair)
        XCTAssertEqual(state.input?.first.id, first.id)
        XCTAssertEqual(state.input?.second.id, second.id)
        XCTAssertEqual(state.input?.first.group, first.group)
        XCTAssertEqual(state.snapshot(for: .first), left)
        XCTAssertEqual(state.snapshot(for: .first)?.documents.count, 3)
        let retained = try XCTUnwrap(state.snapshot(for: .first)?.documents.first)
        XCTAssertEqual(retained.blockID.map { Data($0.utf8) }, Data("e\u{0301}".utf8))
        XCTAssertEqual(retained.updatedAt?.timeIntervalSinceReferenceDate.bitPattern,
                       date.timeIntervalSinceReferenceDate.bitPattern)
        XCTAssertFalse(state.isLoading(.first))
        XCTAssertTrue(state.isLoading(.second))
        XCTAssertNil(state.failure(for: .second))
        XCTAssertNil(state.review)
        let right = snapshot([record("right", object: "shared", reference: b, block: "other-block")],
                             coverage: .currentDocumentOnly, limitations: [.staleCandidates])
        XCTAssertTrue(try state.complete(right, for: retry))
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.firstSnapshot, left)
        XCTAssertEqual(review.secondSnapshot, right)
        XCTAssertEqual(review.matches.map(\.objectID), ["shared"])
        XCTAssertEqual(review.matches[0].first, [target])
        XCTAssertEqual(try review.validatedTarget(target, side: .first), target)
        XCTAssertEqual(review.firstSnapshot.limitations, left.limitations)
        XCTAssertEqual(review.secondSnapshot.coverage, .currentDocumentOnly)
        XCTAssertFalse(state.isCurrent(retry))
    }

    func testRetryFirstRetainsSecondSnapshotAndItsCoverageIndependently() throws {
        let pair = try input()
        let right = snapshot([record("right", object: "shared", reference: b, kind: .note)],
                             coverage: .indexedTargetsOnly,
                             limitations: [.sourceQuotesNotIndexed, .indexFreshnessUnverified])
        var state = try partial(pair, retained: .second, snapshot: right)
        XCTAssertTrue(state.canRetry(.first))
        XCTAssertFalse(state.canRetry(.second))
        let retry = try XCTUnwrap(state.beginRetry(.first, input: pair))
        XCTAssertEqual(retry.side, .first)
        XCTAssertTrue(state.isLoading(.first))
        XCTAssertFalse(state.isLoading(.second))
        XCTAssertEqual(state.snapshot(for: .second), right)
        let left = snapshot([record("left", object: "shared", reference: a)],
                            coverage: .spaceWide, limitations: [])
        XCTAssertTrue(try state.complete(left, for: retry))
        XCTAssertEqual(state.review?.secondSnapshot, right)
        XCTAssertEqual(state.review?.firstSnapshot, left)
        XCTAssertEqual(state.review?.matches.first?.second.first?.kind, .note)
        XCTAssertFalse(state.canRetry(.first))
        XCTAssertFalse(state.canRetry(.second))
    }

    func testEmptySuccessfulSnapshotIsRetainedAndNeverTreatedAsFailure() throws {
        let pair = try input()
        let empty = snapshot([], coverage: .currentDocumentOnly,
                             limitations: [.sourceQuotesNotIndexed, .resultLimitReached])
        var state = try partial(pair, retained: .first, snapshot: empty)
        XCTAssertFalse(state.canRetry(.first))
        XCTAssertNil(state.beginRetry(.first, input: pair))
        let retry = try XCTUnwrap(state.beginRetry(.second, input: pair))
        XCTAssertEqual(state.snapshot(for: .first), empty)
        XCTAssertTrue(try state.complete(snapshot([record("right", object: "shared", reference: b)]),
                                         for: retry))
        XCTAssertEqual(state.review?.firstSnapshot, empty)
        XCTAssertEqual(state.review?.matches.count, 0)
        XCTAssertNil(state.failure(for: .first))
        XCTAssertNil(state.failure(for: .second))
        XCTAssertNil(state.beginRetry(.first, input: pair))
        XCTAssertNil(state.beginRetry(.second, input: pair))
    }

    func testTwoFailedSidesRetrySequentiallyWithoutPublishingPartialIntersection() throws {
        let pair = try input()
        var state = Load()
        let original = state.begin(pair)
        XCTAssertTrue(state.fail(URLError(.timedOut), side: .first, for: original))
        XCTAssertTrue(state.fail(URLError(.cannotConnectToHost), side: .second, for: original))
        XCTAssertTrue(state.canRetry(.first))
        XCTAssertTrue(state.canRetry(.second))
        let firstRetry = try XCTUnwrap(state.beginRetry(.first, input: pair))
        XCTAssertNil(state.beginRetry(.second, input: pair))
        XCTAssertNotNil(state.failure(for: .second))
        let left = snapshot([record("left", object: "shared", reference: a)])
        XCTAssertTrue(try state.complete(left, for: firstRetry))
        XCTAssertNil(state.review)
        XCTAssertEqual(state.snapshot(for: .first), left)
        XCTAssertFalse(state.canRetry(.first))
        XCTAssertTrue(state.canRetry(.second))
        let secondRetry = try XCTUnwrap(state.beginRetry(.second, input: pair))
        XCTAssertEqual(state.snapshot(for: .first), left)
        XCTAssertTrue(try state.complete(snapshot([record("right", object: "shared", reference: b)]),
                                         for: secondRetry))
        XCTAssertEqual(state.review?.matches.count, 1)
        XCTAssertFalse(state.isLoading)
    }

    func testRetryRequiresExactPairScopeGenerationAndCompleteCapturePayloads() throws {
        let first = try source(a)
        let second = try source(b)
        let generation = UUID()
        let pair = try input(first: first, second: second, generation: generation)
        let left = snapshot([record("left", object: "shared", reference: a)])
        var state = try partial(pair, retained: .first, snapshot: left)
        var regrouped = first
        regrouped.group = "changed group"
        var association = first.association
        association.customMetadata = ["future-field": "still-original-input"]
        association.unknownFields = ["future-item": .array([.number(42), .bool(true)])]
        let hiddenChange = try PinkhaCollectedSource(id: first.id, association: association, collectedAt: date)
        let context = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "different-edition", profileID: "original-profile", generationID: "installation",
            canonicalRef: a, sectionRef: "Genesis 1")
        let editionChange = try PinkhaCollectedSource(id: first.id, association: first.association,
                                                       collectedAt: date, sourceContext: context)
        let changedInputs = try [
            input(first: first, second: second),
            input(first: second, second: first, generation: generation),
            input(first: source(a), second: second, generation: generation),
            input(first: first, second: second, space: "other", generation: generation),
            input(first: first, second: second, object: "other", generation: generation),
            input(first: regrouped, second: second, generation: generation),
            input(first: hiddenChange, second: second, generation: generation),
            input(first: editionChange, second: second, generation: generation)
        ]
        for changed in changedInputs {
            XCTAssertNil(state.beginRetry(.second, input: changed))
            XCTAssertEqual(state.input, pair)
            XCTAssertEqual(state.snapshot(for: .first), left)
            XCTAssertNotNil(state.failure(for: .second))
            XCTAssertFalse(state.isLoading)
        }
        XCTAssertNotNil(state.beginRetry(.second,
            input: try input(first: first, second: second, generation: generation)))

        let exact = try input(first: first, second: second, space: "\u{00e9}", generation: generation)
        var unicodeState = try partial(exact, retained: .first, snapshot: snapshot([]))
        XCTAssertNil(unicodeState.beginRetry(.second,
            input: try input(first: first, second: second, space: "e\u{0301}", generation: generation)))
        XCTAssertEqual(unicodeState.input, exact)
        XCTAssertTrue(unicodeState.canRetry(.second))
    }

    func testOnlyFailedTerminalSideCanRetryAndOldFullReadCannotCompleteIt() throws {
        let pair = try input()
        let left = snapshot([record("left", object: "shared", reference: a)])
        let right = snapshot([record("right", object: "shared", reference: b)])
        var state = Load()
        XCTAssertFalse(state.canRetry(.first))
        XCTAssertNil(state.beginRetry(.first, input: pair))
        let original = state.begin(pair)
        XCTAssertNil(state.beginRetry(.second, input: pair))
        XCTAssertTrue(try state.complete(left, side: .first, for: original))
        XCTAssertNil(state.beginRetry(.second, input: pair))
        XCTAssertTrue(state.fail(URLError(.timedOut), side: .second, for: original))
        let retry = try XCTUnwrap(state.beginRetry(.second, input: pair))
        XCTAssertNil(state.beginRetry(.second, input: pair))
        XCTAssertNil(state.beginRetry(.first, input: pair))
        XCTAssertFalse(try state.complete(right, side: .second, for: original))
        XCTAssertFalse(state.fail(URLError(.notConnectedToInternet), side: .second, for: original))
        XCTAssertFalse(state.cancel(original))
        XCTAssertTrue(state.isCurrent(retry))
        XCTAssertEqual(state.snapshot(for: .first), left)
        XCTAssertTrue(try state.complete(right, for: retry))
        XCTAssertFalse(try state.complete(right, for: retry))
        XCTAssertFalse(state.fail(URLError(.timedOut), for: retry))
        XCTAssertFalse(state.cancel(retry))
        XCTAssertEqual(state.review?.matches.count, 1)
    }

    func testOrdinaryFailureAllowsNewRetryButOldRetryCannotReplaceOrCancelIt() throws {
        let pair = try input()
        let left = snapshot([record("left", object: "shared", reference: a)], coverage: .spaceWide)
        let right = snapshot([record("right", object: "shared", reference: b)])
        var state = try partial(pair, retained: .first, snapshot: left)
        let old = try XCTUnwrap(state.beginRetry(.second, input: pair))
        XCTAssertTrue(state.fail(URLError(.cannotConnectToHost), for: old))
        XCTAssertEqual(state.snapshot(for: .first), left)
        XCTAssertEqual((state.failure(for: .second) as? URLError)?.code, .cannotConnectToHost)
        XCTAssertTrue(state.canRetry(.second))
        let current = try XCTUnwrap(state.beginRetry(.second, input: pair))
        XCTAssertNotEqual(old, current)
        XCTAssertFalse(try state.complete(right, for: old))
        XCTAssertFalse(state.fail(URLError(.timedOut), for: old))
        XCTAssertFalse(state.cancel(old))
        XCTAssertTrue(state.isCurrent(current))
        XCTAssertNil(state.failure(for: .second))
        XCTAssertEqual(state.snapshot(for: .first), left)
        XCTAssertTrue(try state.complete(right, for: current))
        XCTAssertEqual(state.review?.firstSnapshot, left)
    }

    func testCancellationAccessLossAndNewFullReadRetireEveryRetryToken() throws {
        let pair = try input()
        let left = snapshot([record("left", object: "shared", reference: a)])
        let right = snapshot([record("right", object: "shared", reference: b)])
        let failures: [Error] = [CancellationError(), TorahRelatedDocumentsAccessError.denied,
                                 TorahRelatedDocumentsAccessError.invalidated]
        for failure in failures {
            var state = try partial(pair, retained: .first, snapshot: left)
            let retry = try XCTUnwrap(state.beginRetry(.second, input: pair))
            XCTAssertTrue(state.fail(failure, for: retry))
            XCTAssertNil(state.input)
            XCTAssertNil(state.review)
            XCTAssertNil(state.snapshot(for: .first))
            XCTAssertNil(state.snapshot(for: .second))
            XCTAssertFalse(state.isLoading)
            XCTAssertFalse(try state.complete(right, for: retry))
            XCTAssertFalse(state.fail(URLError(.timedOut), for: retry))
            if failure is CancellationError { XCTAssertNil(state.error) }
            else { XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError,
                                   failure as? TorahRelatedDocumentsAccessError) }
        }
        var cancelled = try partial(pair, retained: .first, snapshot: left)
        let cancelledRetry = try XCTUnwrap(cancelled.beginRetry(.second, input: pair))
        XCTAssertTrue(cancelled.cancel(cancelledRetry))
        XCTAssertNil(cancelled.input)
        XCTAssertNil(cancelled.snapshot(for: .first))
        XCTAssertFalse(try cancelled.complete(right, for: cancelledRetry))

        var retired = try partial(pair, retained: .first, snapshot: left)
        let retiredRetry = try XCTUnwrap(retired.beginRetry(.second, input: pair))
        retired.discard(error: TorahRelatedDocumentsAccessError.invalidated)
        XCTAssertFalse(try retired.complete(right, for: retiredRetry))
        XCTAssertFalse(retired.cancel(retiredRetry))
        XCTAssertNil(retired.input)
        XCTAssertNil(retired.snapshot(for: .first))
        XCTAssertEqual(retired.error as? TorahRelatedDocumentsAccessError, .invalidated)

        var restarted = try partial(pair, retained: .first, snapshot: left)
        let oldRetry = try XCTUnwrap(restarted.beginRetry(.second, input: pair))
        let fresh = restarted.begin(pair)
        XCTAssertNil(restarted.snapshot(for: .first))
        XCTAssertFalse(try restarted.complete(right, for: oldRetry))
        XCTAssertFalse(restarted.cancel(oldRetry))
        XCTAssertTrue(restarted.isCurrent(fresh))
        XCTAssertTrue(try restarted.complete(left, side: .first, for: fresh))
        XCTAssertTrue(try restarted.complete(right, side: .second, for: fresh))
        XCTAssertEqual(restarted.review?.matches.count, 1)
    }

    func testMalformedRetryResultsCannotPublishOrReplaceTheOtherSide() throws {
        let pair = try input()
        let left = snapshot([record("left", object: "shared", reference: a)],
                            coverage: .spaceWide, limitations: [.resultLimitReached])
        for invalid in [
            record("right", object: "shared", reference: b, space: "other"),
            record("right", object: "shared", reference: a),
            record("", object: "shared", reference: b),
            record("right", object: "", reference: b)
        ] {
            var state = try partial(pair, retained: .first, snapshot: left)
            let retry = try XCTUnwrap(state.beginRetry(.second, input: pair))
            XCTAssertThrowsError(try state.complete(snapshot([invalid]), for: retry))
            XCTAssertEqual(state.snapshot(for: .first), left)
            XCTAssertNil(state.snapshot(for: .second))
            XCTAssertNotNil(state.failure(for: .second))
            XCTAssertNil(state.review)
            XCTAssertFalse(state.isLoading)
            XCTAssertFalse(state.isCurrent(retry))
            XCTAssertTrue(state.canRetry(.second))
            let fresh = try XCTUnwrap(state.beginRetry(.second, input: pair))
            XCTAssertTrue(try state.complete(snapshot([record("right", object: "shared", reference: b)]),
                                             for: fresh))
            XCTAssertEqual(state.review?.matches.count, 1)
        }
    }

    func testRetrySuccessStillRequiresBothFreshLinksAndFullCaptureWitnessForOpening() throws {
        let first = try source(a)
        let second = try source(b)
        let pair = try input(first: first, second: second)
        let target = record("left", object: "shared", reference: a, block: "original-block")
        let counterpart = record("right", object: "shared", reference: b)
        let left = snapshot([target])
        let right = snapshot([counterpart])
        var state = try partial(pair, retained: .first, snapshot: left)
        let retry = try XCTUnwrap(state.beginRetry(.second, input: pair))
        XCTAssertTrue(try state.complete(right, for: retry))
        let shown = try XCTUnwrap(state.review)
        XCTAssertEqual(try shown.validatedTarget(target, side: .first), target)

        // These are the same original value checks used after both App reads;
        // this component fixture does not stand in for the native owner/provider.
        let unlinked = try Review(input: pair, first: left, second: snapshot([]))
        XCTAssertThrowsError(try unlinked.validatedTarget(target, side: .first))
        let changed = record("left", object: "shared", reference: a, block: "new-block")
        let moved = try Review(input: pair, first: snapshot([changed]), second: right)
        XCTAssertThrowsError(try moved.validatedTarget(target, side: .first))
        let changedPermission = record("left", object: "shared", reference: a,
                                       block: "original-block", canUnlink: true)
        let permissionChanged = try Review(input: pair, first: snapshot([changedPermission]), second: right)
        XCTAssertThrowsError(try permissionChanged.validatedTarget(target, side: .first))
        var removedOrChangedCapture = first
        removedOrChangedCapture.group = "changed after retry"
        XCTAssertThrowsError(try pair.validateSources([second], spaceID: "space", objectID: "document"))
        XCTAssertThrowsError(try pair.validateSources([removedOrChangedCapture, second],
                                                       spaceID: "space", objectID: "document"))
        XCTAssertNoThrow(try pair.validateSources([second, first], spaceID: "space", objectID: "document"))
    }
}
