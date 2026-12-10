import Foundation
import XCTest
@testable import PinkhaKit

/// Exercises the real CitationReview consumer extension and the unchanged
/// DocumentReferenceComparison presentation. No provider or renderer substitute.
final class PinkhaResearchCitationComparisonTests: XCTestCase {
    private typealias Citation = PinkhaResearchCitationReview
    private let epoch = UUID(uuidString: "4BB74651-3287-4B0C-834E-A3B5B9321120")!
    private let locale = Locale(identifier: "he_IL")

    private func scope(space: String = "space", object: String = "document",
                       generation: UUID? = nil) throws -> Citation.Scope {
        try .init(spaceID: space, objectID: object, snapshotID: generation ?? epoch)
    }

    private func record(_ id: String, block: String? = nil,
                        kind: TorahAssociationKind = .ref) -> TorahStoredAssociationRecord {
        let target: TorahAssociationTarget = if let block {
            .block(objectId: "document", blockId: block)
        } else { .object(objectId: "document") }
        return .init(location: .init(spaceId: "space", target: target),
            item: .init(id: id, kind: kind, role: .context, providerID: "sefaria",
                externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
                labelHe: "בראשית א׳:א׳", labelEn: "Genesis 1:1", rawInput: "בראשית א א",
                providerPayload: #"{"versionTitle":"original edition"}"#,
                createdAt: Date(timeIntervalSinceReferenceDate: 0),
                updatedAt: Date(timeIntervalSinceReferenceDate: 41),
                customMetadata: ["edition": "מהדורה א׳"]))
    }

    private func input(_ records: [TorahStoredAssociationRecord],
                       scope: Citation.Scope? = nil) throws -> Citation.Input {
        try .init(scope: scope ?? self.scope(), records: records)
    }

    private func review(_ records: [TorahStoredAssociationRecord],
                        style: TorahReferenceFormatStyle = .localized) throws -> Citation.Review {
        try .init(input: input(records), locale: locale, style: style)
    }

    private func selection(_ review: Citation.Review, ids: [Int] = [0, 1]) throws
        -> Citation.ComparisonSelection {
        try .init(review: review, selectedRowIDs: ids, reviewID: review.id,
                  currentScope: review.input.scope, locale: Locale(identifier: review.localeIdentifier),
                  style: review.style)
    }

    func testTwoOccurrencesFollowOriginalOrderRatherThanTapOrder() throws {
        let records = [record("first"), record("hidden", kind: .topic), record("last", block: "block")]
        let current = try input(records)
        let chosen = try selection(review(records), ids: [2, 0])
        XCTAssertEqual(chosen.selectedRowIDs, [0, 2])
        let state = try chosen.comparisonPresentation(current: current, currentScope: scope())
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.id, 0)
        XCTAssertEqual(pair.second.id, 2)
        XCTAssertEqual(pair.first.record, records[0])
        XCTAssertEqual(pair.second.record, records[2])
        XCTAssertTrue(pair.input.matches(current))
        XCTAssertEqual(pair.sources.count, 2)
        XCTAssertEqual(state.review?.otherKindCount, 1)
    }

    func testSameCanonicalReferenceAndRepeatedRecordIDRemainDistinctOccurrences() throws {
        let repeated = record("same")
        let current = try input([repeated, repeated])
        let chosen = try selection(review([repeated, repeated]))
        let state = try chosen.comparisonPresentation(current: current, currentScope: scope())
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.record, pair.second.record)
        XCTAssertNotEqual(pair.first.id, pair.second.id)
        XCTAssertNotEqual(pair.sources[0].id, pair.sources[1].id)
        XCTAssertEqual(pair.sources.map(\.association), [repeated.item, repeated.item])
    }

    func testEmptySingleDuplicateAndThreeWaySelectionsAreRejected() throws {
        let value = try review([record("a"), record("b"), record("c")])
        for ids in [[], [0], [0, 0], [0, 1, 2]] {
            XCTAssertThrowsError(try selection(value, ids: ids))
        }
        XCTAssertNoThrow(try selection(value, ids: [2, 0]))
    }

    func testUnknownAndNonReferenceOrdinalsCannotEnterComparison() throws {
        let value = try review([record("a"), record("topic", kind: .topic), record("b")])
        for ids in [[-1, 0], [0, 1], [0, 3], [0, Int.max]] {
            XCTAssertThrowsError(try selection(value, ids: ids))
        }
        XCTAssertEqual(value.rows.map(\.id), [0, 2])
        XCTAssertNoThrow(try selection(value, ids: [0, 2]))
    }

    func testReviewUUIDScopeLocaleAndStyleBindTheRenderedChoice() throws {
        let value = try review([record("a"), record("b")])
        XCTAssertThrowsError(try Citation.ComparisonSelection(review: value, selectedRowIDs: [0, 1],
            reviewID: UUID(), currentScope: scope(), locale: locale, style: .localized))
        XCTAssertThrowsError(try Citation.ComparisonSelection(review: value, selectedRowIDs: [0, 1],
            reviewID: value.id, currentScope: scope(generation: UUID()), locale: locale, style: .localized))
        XCTAssertThrowsError(try Citation.ComparisonSelection(review: value, selectedRowIDs: [0, 1],
            reviewID: value.id, currentScope: scope(), locale: Locale(identifier: "en_US"), style: .localized))
        XCTAssertThrowsError(try Citation.ComparisonSelection(review: value, selectedRowIDs: [0, 1],
            reviewID: value.id, currentScope: scope(), locale: locale, style: .canonical))
        XCTAssertNoThrow(try selection(value))
    }

    func testAReplacementReviewWithIdenticalRecordsDoesNotValidateAnOldAction() throws {
        let records = [record("a"), record("b")]
        let original = try review(records)
        let chosen = try selection(original)
        let replacement = try review(records)
        XCTAssertTrue(original.input.matches(replacement.input))
        XCTAssertNotEqual(original.id, replacement.id)
        XCTAssertThrowsError(try chosen.validateRenderedReview(replacement, selectedRowIDs: [0, 1],
            currentScope: scope(), locale: locale, style: .localized))
        XCTAssertNoThrow(try chosen.validateRenderedReview(original, selectedRowIDs: [1, 0],
            currentScope: scope(), locale: locale, style: .localized))
    }

    func testChangedSelectedSetCannotReuseTheCapturedPair() throws {
        let value = try review([record("a"), record("b"), record("c")])
        let chosen = try selection(value)
        for ids in [[0, 2], [1, 2], [0], [0, 0], [0, 1, 2]] {
            XCTAssertThrowsError(try chosen.validateRenderedReview(value, selectedRowIDs: ids,
                currentScope: scope(), locale: locale, style: .localized))
        }
        XCTAssertNoThrow(try chosen.validateRenderedReview(value, selectedRowIDs: [1, 0],
            currentScope: scope(), locale: locale, style: .localized))
    }

    func testEntireOrderedGroupIncludingUnselectedKindsIsAnActionWitness() throws {
        let records = [record("a"), record("b"), record("topic", kind: .topic)]
        let chosen = try selection(review(records))
        var changed = records
        changed[2].item.labelHe = "שינוי בקשר שאינו מוצג"
        for values in [Array(records.reversed()), Array(records.dropLast()), records + [record("extra")], changed] {
            XCTAssertThrowsError(try chosen.comparisonPresentation(current: input(values), currentScope: scope()))
            XCTAssertThrowsError(try chosen.restoredReview(current: input(values), currentScope: scope()))
        }
        XCTAssertNoThrow(try chosen.validateCurrent(input(records), currentScope: scope()))
    }

    func testHiddenPayloadUnknownShadowsAndExactDateBitsRemainAuthoritative() throws {
        let records = [record("a"), record("b"), record("hidden", kind: .topic)]
        let chosen = try selection(review(records))
        var variants: [[TorahStoredAssociationRecord]] = []
        func changed(_ mutate: (inout TorahStoredAssociationRecord) -> Void) {
            var values = records
            mutate(&values[2])
            variants.append(values)
        }
        changed { $0.item.providerPayload = #"{"versionTitle":"changed"}"# }
        changed { $0.item.customMetadata?["edition"] = "changed" }
        changed { $0.item.unknownFields = ["labelHe": .string("shadow"), "next": .array([.bool(true)])] }
        changed { $0.unknownFields = ["spaceId": .string("shadow")] }
        changed { $0.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0) }
        changed { $0.item.updatedAt = Date(timeIntervalSinceReferenceDate: 42) }
        for current in variants {
            XCTAssertThrowsError(try chosen.validateCurrent(input(current), currentScope: scope()))
        }
        XCTAssertNoThrow(try chosen.validateCurrent(input(records), currentScope: scope()))
    }

    func testRawUTF8DifferencesCannotUseSwiftCanonicalEquivalence() throws {
        var hidden = record("é", kind: .topic)
        hidden.item.labelHe = "é"
        let records = [record("a"), record("b"), hidden]
        let chosen = try selection(review(records))
        var changed = records
        changed[2].item.labelHe = "e\u{301}"
        XCTAssertEqual(changed[2], records[2], "Swift equality alone is insufficient")
        XCTAssertFalse(try input(records).matches(input(changed)))
        XCTAssertThrowsError(try chosen.validateCurrent(input(changed), currentScope: scope()))
    }

    func testRawScopeIdentityAndSnapshotGenerationStayBound() throws {
        var records = [record("a"), record("b")]
        for index in records.indices { records[index].spaceId = "spacé" }
        let acceptedScope = try scope(space: "spacé")
        let accepted = try input(records, scope: acceptedScope)
        let value = try Citation.Review(input: accepted, locale: locale, style: .localized)
        let chosen = try selection(value)
        XCTAssertThrowsError(try chosen.validateCurrent(accepted, currentScope: scope(space: "space\u{301}")))
        XCTAssertThrowsError(try chosen.validateCurrent(accepted,
            currentScope: scope(space: "spacé", generation: UUID())))
        XCTAssertNoThrow(try chosen.validateCurrent(accepted, currentScope: acceptedScope))
    }

    func testMalformedSemanticReferenceRemainsDisplayableButCannotBecomeAPair() throws {
        var malformed = record("bad")
        malformed.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":999}"#
        let records = [record("valid"), malformed]
        let value = try review(records)
        XCTAssertEqual(value.rows[1].location, .invalidSemantic)
        let chosen = try selection(value)
        XCTAssertThrowsError(try chosen.comparisonPresentation(current: input(records), currentScope: scope()))
        XCTAssertEqual(value.rows[1].record, malformed)
    }

    func testValidSemanticAndBlockOccurrencesUseOriginalComparisonValidation() throws {
        var semantic = record("semantic")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document", id: epoch)
        semantic.item = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: semantic.item, location: semantic.location)
        let records = [semantic, record("block", block: "block")]
        let state = try selection(review(records)).comparisonPresentation(current: input(records), currentScope: scope())
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.location, .semantic)
        XCTAssertEqual(pair.second.location, .block)
        XCTAssertEqual(pair.first.record.item, semantic.item)
        XCTAssertEqual(pair.second.record.blockId, "block")
    }

    func testComparisonSourcesAreOriginalLinkCarriersNotFabricatedSavedExcerpts() throws {
        let records = [record("a"), record("b")]
        let at = Date(timeIntervalSince1970: 123)
        let state = try selection(review(records)).comparisonPresentation(
            current: input(records), currentScope: scope(), reviewedAt: at)
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.sources.map(\.association), records.map(\.item))
        XCTAssertTrue(pair.sources.allSatisfy { $0.excerpt == nil })
        XCTAssertEqual(pair.sources.map(\.collectedAt), [at, at])
        XCTAssertTrue(pair.input.matches(try input(records)))
    }

    func testVerifiedReturnCreatesNewReviewAndPreservesStyleLocaleAndSelectedOccurrences() throws {
        let records = [record("a"), record("hidden", kind: .word), record("b")]
        let value = try review(records, style: .qualified)
        let chosen = try selection(value, ids: [2, 0])
        let restored = try chosen.restoredReview(current: input(records), currentScope: scope())
        let fresh = try XCTUnwrap(restored.presentation.review)
        XCTAssertNotEqual(fresh.id, value.id)
        XCTAssertEqual(restored.selectedRowIDs, [0, 2])
        XCTAssertEqual(fresh.style, .qualified)
        XCTAssertEqual(fresh.localeIdentifier, locale.identifier)
        XCTAssertEqual(fresh.rows.map(\.label), value.rows.map(\.label))
        XCTAssertTrue(fresh.input.matches(value.input))
        XCTAssertNil(restored.presentation.copiedCount)
        XCTAssertFalse(restored.presentation.isCopying)
    }

    func testOldCopyRequestCannotBecomeCurrentAfterVerifiedReturn() throws {
        let records = [record("a"), record("b")]
        var original = Citation.Presentation()
        let read = original.beginRead(scope: try scope(), locale: locale, style: .localized)
        XCTAssertTrue(try original.completeRead(records, for: read, currentScope: scope()))
        let value = try XCTUnwrap(original.review)
        let oldCopy = try original.beginCopy(.rows([1, 0]), reviewID: value.id,
            currentScope: scope(), locale: locale, style: .localized)
        let restored = try selection(value).restoredReview(current: input(records), currentScope: scope())
        var fresh = restored.presentation
        XCTAssertFalse(fresh.completeCopy(oldCopy))
        XCTAssertThrowsError(try fresh.copyText(for: oldCopy, current: input(records), locale: locale, style: .localized))
        let review = try XCTUnwrap(fresh.review)
        let request = try fresh.beginCopy(.rows(restored.selectedRowIDs), reviewID: review.id,
            currentScope: scope(), locale: locale, style: .localized)
        XCTAssertFalse(try fresh.copyText(for: request, current: input(records), locale: locale, style: .localized).isEmpty)
        XCTAssertTrue(fresh.completeCopy(request))
        XCTAssertEqual(fresh.copiedCount, 2)
    }

    func testOriginalComparisonReaderStillRequiresMatchingDismissalAndCompleteWitness() throws {
        let records = [record("a"), record("b"), record("hidden", kind: .word)]
        var state = try selection(review(records)).comparisonPresentation(current: input(records), currentScope: scope())
        let pair = try XCTUnwrap(state.pair)
        let target = try pair.sources[0].selection
        let request = try state.beginReaderOpen(target, pairID: pair.id, currentScope: scope())
        XCTAssertThrowsError(try state.readerSelection(for: request, current: input(records), currentScope: scope()))
        state.hide(state.id)
        XCTAssertNil(try state.didDismiss(UUID(), currentScope: scope()))
        XCTAssertNotNil(try state.didDismiss(state.id, currentScope: scope()))
        var changed = records
        changed[2].item.rawInput = "changed hidden input"
        XCTAssertThrowsError(try state.readerSelection(for: request, current: input(changed), currentScope: scope()))
        let actual = try state.readerSelection(for: request, current: input(records), currentScope: scope())
        XCTAssertTrue(actual.canonicalRef.utf8.elementsEqual(target.canonicalRef.utf8))
        XCTAssertThrowsError(try state.readerSelection(for: request, current: input(records), currentScope: scope()))
        XCTAssertNil(state.pair)
    }

    func testComparisonDoesNotMutateTheOriginalReviewOrAllAndSingleCopySemantics() throws {
        let records = [record("a"), record("b")]
        var original = Citation.Presentation()
        let read = original.beginRead(scope: try scope(), locale: locale, style: .canonical)
        XCTAssertTrue(try original.completeRead(records, for: read, currentScope: scope()))
        let value = try XCTUnwrap(original.review)
        _ = try selection(value).comparisonPresentation(current: input(records), currentScope: scope())
        XCTAssertEqual(original.review?.id, value.id)
        for target in [Citation.Target.all, .row(0), .rows([1, 0])] {
            let request = try original.beginCopy(target, reviewID: value.id, currentScope: scope(),
                locale: locale, style: .canonical)
            let text = try original.copyText(for: request, current: input(records), locale: locale, style: .canonical)
            XCTAssertFalse(text.isEmpty)
            XCTAssertTrue(original.completeCopy(request))
        }
        XCTAssertTrue(value.input.matches(try input(records)))
    }

    func testCancelledTaskCannotPublishAComparisonOrRestoredReview() async throws {
        let records = [record("a"), record("b")]
        let chosen = try selection(review(records))
        let current = try input(records)
        let scope = try scope()
        let gate = Task { () -> Bool in
            while !Task.isCancelled { await Task.yield() }
            do { _ = try chosen.comparisonPresentation(current: current, currentScope: scope); return true }
            catch { return false }
        }
        gate.cancel()
        let compared = await gate.value
        XCTAssertFalse(compared)
        let returned = Task { () -> Bool in
            while !Task.isCancelled { await Task.yield() }
            do { _ = try chosen.restoredReview(current: current, currentScope: scope); return true }
            catch { return false }
        }
        returned.cancel()
        let restored = await returned.value
        XCTAssertFalse(restored)
    }

    func testLargeGroupKeepsHiddenRecordsAndFinalOccurrenceIdentity() throws {
        let records = (0..<2_048).map { index -> TorahStoredAssociationRecord in
            var value = record("same", kind: index.isMultiple(of: 7) ? .topic : .ref)
            value.unknownFields = ["ordinal": .number(Double(index))]
            return value
        }
        let value = try review(records)
        let chosen = try selection(value, ids: [2_046, 1])
        let state = try chosen.comparisonPresentation(current: input(records), currentScope: scope())
        XCTAssertEqual(state.pair?.first.id, 1)
        XCTAssertEqual(state.pair?.second.id, 2_046)
        XCTAssertEqual(state.pair?.input.records.count, 2_048)
        var changed = records
        changed[0].item.unknownFields = ["hidden": .string("changed")]
        XCTAssertThrowsError(try chosen.validateCurrent(input(changed), currentScope: scope()))
    }
}
