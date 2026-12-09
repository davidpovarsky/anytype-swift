import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Genuine original capture/state fixtures. Native and App acceptance are separate.
final class PinkhaResearchSourceStudyComparisonTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias Parent = PinkhaResearchSourceStudyState
    private typealias State = PinkhaResearchSourceStudyComparisonState
    private let date = Date(timeIntervalSince1970: 123)

    private func source(_ index: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String? = "edition-A", text: String = "בְּרֵאשִׁית e\u{0301} 📖",
                        group: String = "סוגיה") throws -> PinkhaCollectedSource {
        let reference = "Genesis 1:1"
        let context = edition.map {
            TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "installation-\(index)",
                canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        }
        var association = TorahAssociationItem(id: "original-\(index)", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: reference, canonicalKey: reference,
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: date)
        association.customMetadata = ["future-metadata": "opaque-\(index)"]
        association.unknownFields = ["future-item": .object(["kept": .bool(true), "value": .number(42)])]
        let transfer = saved ? TorahSourceTransfer(providerID: "sefaria", canonicalRef: reference,
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
            versionTitle: "Recorded display title", license: "CC-BY", direction: "rtl",
            rawProviderPayload: "{\"opaque\":\"provider-\(index)\"}", retrievedAt: date,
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

    private func changed(_ source: PinkhaCollectedSource, path: [String], value: Any) throws
        -> PinkhaCollectedSource {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(source)) as? [String: Any])
        try set(value, at: path, in: &object)
        return try JSONDecoder().decode(PinkhaCollectedSource.self,
            from: JSONSerialization.data(withJSONObject: object))
    }

    private func set(_ value: Any, at path: [String], in object: inout [String: Any]) throws {
        let key = try XCTUnwrap(path.first)
        if path.count == 1 {
            XCTAssertNotNil(object[key], "Mutate an actual encoded original field")
            object[key] = value
        } else {
            var child = try XCTUnwrap(object[key] as? [String: Any])
            try set(value, at: Array(path.dropFirst()), in: &child)
            object[key] = child
        }
    }


    private struct Fixture {
        let input: Study.Input
        let original: Parent.Presentation
        var parent: Parent
        var comparison: State
    }

    private func fixture(_ captures: [PinkhaCollectedSource], originIndex: Int = 0,
                         group: String = "סוגיה", space: String = "space",
                         object: String = "document", generation: UUID = UUID()) throws -> Fixture {
        let accepted = try input(captures, group: group, space: space, object: object, generation: generation)
        let study = try Study(input: accepted)
        var parent = Parent()
        let request = parent.begin(study)
        XCTAssertTrue(try parent.complete(request, current: accepted))
        for _ in 0..<originIndex {
            let card = try XCTUnwrap(parent.presentation)
            let next = try XCTUnwrap(parent.move(.next, from: card.id))
            XCTAssertTrue(try parent.complete(next, current: accepted))
        }
        let original = try XCTUnwrap(parent.presentation)
        let origin = try XCTUnwrap(parent.beginComparison(from: original.id))
        return try Fixture(input: accepted, original: original, parent: parent,
                           comparison: State(study: study, origin: origin))
    }

    private func present(_ fixture: inout Fixture, partner: UUID) throws -> State.Pair {
        let request = try XCTUnwrap(fixture.comparison.beginCompare(partnerID: partner))
        XCTAssertTrue(try fixture.comparison.completeCompare(request, current: fixture.input))
        return try XCTUnwrap(fixture.comparison.pair)
    }

    func testComparisonRetiresCardAndKeepsExactOriginAndCollectedCandidateOrder() throws {
        let captures = try [source(0), source(1, saved: false), source(2), source(3), source(4)]
        let f = try fixture(captures, originIndex: 2)
        XCTAssertNil(f.parent.presentation)
        XCTAssertFalse(f.parent.canRetry)
        XCTAssertFalse(f.parent.isCurrent(presentationID: f.original.id, sourceID: f.original.source.id))
        XCTAssertTrue(f.parent.isCurrent(comparisonID: f.comparison.origin.id))
        XCTAssertEqual(f.comparison.origin.sourceID, captures[3].id)
        XCTAssertEqual(f.comparison.origin.index, 2)
        XCTAssertEqual(f.comparison.candidates(matching: "").map(\.id),
                       [captures[0].id, captures[1].id, captures[2].id, captures[4].id])
        XCTAssertEqual(f.comparison.study.savedCount, 4)
        XCTAssertEqual(f.comparison.study.totalCount, 5)
    }

    func testSameReferenceEditionsAndRepeatedCapturesRemainDistinctCompleteValues() throws {
        let first = try source(0, edition: "edition-A")
        let second = try source(1, edition: "edition-B")
        let repeated = try source(2, edition: "edition-A")
        var f = try fixture([first, second, repeated])
        let pair = try present(&f, partner: repeated.id)
        XCTAssertEqual(pair.originSourceID, first.id)
        XCTAssertEqual(pair.partnerSourceID, repeated.id)
        XCTAssertEqual(try bytes(pair.sources), try bytes([first, repeated]))
        XCTAssertEqual(try bytes(f.comparison.study.input.sources), try bytes([first, second, repeated]))
        XCTAssertEqual(pair.sources[1].sourceContext?.editionID, "edition-A")
        XCTAssertEqual(pair.sources[1].excerpt?.license, "CC-BY")
        XCTAssertEqual(pair.sources[1].association.unknownFields, repeated.association.unknownFields)
    }

    func testOwnForeignAndRepeatedPartnerIntentCannotAcquireAnotherPair() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        XCTAssertNil(f.comparison.beginCompare(partnerID: captures[0].id))
        XCTAssertNil(f.comparison.beginCompare(partnerID: UUID()))
        XCTAssertTrue(f.comparison.canChoose)
        let request = try XCTUnwrap(f.comparison.beginCompare(partnerID: captures[1].id))
        XCTAssertNil(f.comparison.beginCompare(partnerID: captures[1].id))
        XCTAssertTrue(try f.comparison.completeCompare(request, current: f.input))
        XCTAssertFalse(try f.comparison.completeCompare(request, current: f.input))
        XCTAssertNil(f.comparison.beginCompare(partnerID: captures[1].id))
        XCTAssertNil(f.comparison.didDismiss(UUID()))
    }

    func testLinkOnlyPartnerRetainsOriginalPayloadWithoutInventingSavedText() throws {
        let saved = try source()
        let link = try source(1, saved: false)
        var f = try fixture([saved, link])
        let pair = try present(&f, partner: link.id)
        XCTAssertEqual(try bytes(pair.sources[1]), try bytes(link))
        XCTAssertNil(pair.sources[1].excerpt)
        XCTAssertNil(pair.sources[1].capturedDocument)
        XCTAssertEqual(pair.sources[1].sourceContext, link.sourceContext)
        XCTAssertEqual(f.comparison.study.linkOnlyCount, 1)
        XCTAssertEqual(pair.sources[0].capturedDocument?.segments.first?.text, saved.excerpt?.text)
        let legacy = try source(2, edition: nil)
        var legacyStudy = try fixture([saved, legacy])
        let legacyPair = try present(&legacyStudy, partner: legacy.id)
        XCTAssertEqual(try bytes(legacyPair.sources[1]), try bytes(legacy))
        XCTAssertNil(legacyPair.sources[1].capturedDocument?.resolvedSource)
        XCTAssertThrowsError(try legacyPair.sources[1].selection) {
            XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
        }
        let returned = try XCTUnwrap(legacyStudy.comparison.didDismiss(legacyPair.id))
        XCTAssertEqual(returned.action, .returnToOrigin)
    }

    func testFilteredChoicesStillValidateHiddenAndLinkOnlyMembers() throws {
        let origin = try source(0, text: "origin")
        let visible = try source(1, text: "needle")
        let hidden = try source(2, saved: false)
        var f = try fixture([origin, visible, hidden])
        XCTAssertEqual(f.comparison.candidates(matching: "needle").map(\.id), [visible.id])
        let request = try XCTUnwrap(f.comparison.beginCompare(partnerID: visible.id))
        let modified = try changed(hidden, path: ["association", "customMetadata", "future-metadata"],
                                   value: "changed hidden witness")
        let current = try input([origin, visible, modified], generation: f.input.sourceSnapshotID)
        XCTAssertThrowsError(try f.comparison.completeCompare(request, current: current))
        XCTAssertTrue(f.comparison.isRetired)
        XCTAssertNil(f.comparison.pair)
        XCTAssertFalse(try f.comparison.completeCompare(request, current: f.input))
    }

    func testRawUTF8ScopeGenerationOrderAndMembershipChangesRejectPair() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))
        let captures = try [source(0, group: composed), source(1, group: composed),
                            source(2, saved: false, group: composed)]
        let generation = UUID()
        let alternatives = [
            try input(captures, group: decomposed, space: composed, object: composed, generation: generation),
            try input(captures, group: composed, space: decomposed, object: composed, generation: generation),
            try input(captures, group: composed, space: composed, object: decomposed, generation: generation),
            try input(captures, group: composed, space: composed, object: composed, generation: UUID()),
            try input([captures[1], captures[0], captures[2]], group: composed,
                      space: composed, object: composed, generation: generation),
            try input(Array(captures.prefix(2)), group: composed,
                      space: composed, object: composed, generation: generation)
        ]
        for current in alternatives {
            var f = try fixture(captures, group: composed, space: composed, object: composed,
                                generation: generation)
            let request = try XCTUnwrap(f.comparison.beginCompare(partnerID: captures[1].id))
            XCTAssertThrowsError(try f.comparison.completeCompare(request, current: current))
            XCTAssertTrue(f.comparison.isRetired)
            XCTAssertNil(f.comparison.pair)
        }
    }

    func testCompleteOpaquePayloadAndUnicodeBytesRemainComparisonAuthority() throws {
        let original = try source(0, text: "\u{00e9}")
        let partner = try source(1)
        let link = try source(2, saved: false)
        let mutations: [([String], Any)] = [
            (["excerpt", "text"], "e\u{0301}"),
            (["excerpt", "license"], "different license"),
            (["excerpt", "versionTitle"], "changed title"),
            (["excerpt", "rawProviderPayload"], "{\"opaque\":\"changed\"}"),
            (["association", "future-item"], ["kept": false, "value": 43])
        ]
        for (path, value) in mutations {
            var f = try fixture([original, partner, link])
            let request = try XCTUnwrap(f.comparison.beginCompare(partnerID: partner.id))
            let altered = try changed(original, path: path, value: value)
            let current = try input([altered, partner, link], generation: f.input.sourceSnapshotID)
            XCTAssertThrowsError(try f.comparison.completeCompare(request, current: current))
            XCTAssertNil(f.comparison.presentedPair)
        }
    }

    func testOnlyMatchingActualDismissalReturnsOriginWithFreshPresentationOnce() throws {
        let captures = try [source(0), source(1, saved: false), source(2), source(3)]
        var f = try fixture(captures, originIndex: 1)
        let pair = try present(&f, partner: captures[0].id)
        f.comparison.hide(UUID())
        XCTAssertTrue(f.comparison.isPresented)
        f.comparison.hide(pair.id)
        XCTAssertFalse(f.comparison.isPresented)
        XCTAssertNil(f.parent.presentation)
        XCTAssertNil(f.comparison.didDismiss(UUID()))
        let returned = try XCTUnwrap(f.comparison.didDismiss(pair.id))
        XCTAssertEqual(returned.action, .returnToOrigin)
        XCTAssertNil(f.comparison.didDismiss(pair.id))
        XCTAssertTrue(try f.comparison.completeReturn(returned, current: f.input))
        XCTAssertTrue(try f.parent.completeComparisonReturn(f.comparison.origin.id, current: f.input))
        let card = try XCTUnwrap(f.parent.presentation)
        XCTAssertEqual(card.source.id, captures[2].id)
        XCTAssertEqual(card.index, 1)
        XCTAssertNotEqual(card.id, f.original.id)
        XCTAssertFalse(try f.parent.completeComparisonReturn(f.comparison.origin.id, current: f.input))
        XCTAssertFalse(try f.comparison.completeReturn(returned, current: f.input))
    }

    func testFailedReturnNeedsExplicitNewReadAndCannotRevivePriorCard() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        let pair = try present(&f, partner: captures[1].id)
        let failed = try XCTUnwrap(f.comparison.didDismiss(pair.id))
        XCTAssertTrue(f.comparison.fail(URLError(.timedOut), for: failed))
        XCTAssertNil(f.parent.presentation)
        XCTAssertNil(f.comparison.pair)
        XCTAssertEqual((f.comparison.error as? URLError)?.code, .timedOut)
        XCTAssertFalse(try f.comparison.completeReturn(failed, current: f.input))
        let retry = try XCTUnwrap(f.comparison.beginReturn())
        XCTAssertNotEqual(retry.id, failed.id)
        XCTAssertTrue(try f.comparison.completeReturn(retry, current: f.input))
        XCTAssertTrue(try f.parent.completeComparisonReturn(f.comparison.origin.id, current: f.input))
        XCTAssertNotEqual(f.parent.presentation?.id, f.original.id)
    }

    func testRendererSelectionIsPreservedAndConsumedOnlyAfterMatchingDismissal() throws {
        let captures = try [source(0), source(1, edition: "edition-B")]
        var f = try fixture(captures)
        let pair = try present(&f, partner: captures[1].id)
        let selection = try captures[1].readingSelection(document: captures[1].capturedDocument,
                                                         preferredSegmentRef: "Genesis 1:1")
        XCTAssertFalse(f.comparison.recordReader(selection, pairID: UUID()))
        XCTAssertTrue(f.comparison.recordReader(selection, pairID: pair.id))
        XCTAssertFalse(f.comparison.recordReader(try captures[0].selection, pairID: pair.id))
        XCTAssertNil(f.comparison.didDismiss(UUID()))
        f.comparison.hide(pair.id)
        XCTAssertFalse(f.comparison.recordReader(selection, pairID: pair.id))
        let request = try XCTUnwrap(f.comparison.didDismiss(pair.id))
        XCTAssertEqual(request.action, .openReader)
        XCTAssertFalse(try f.comparison.completeReturn(request, current: f.input))
        let returned = try XCTUnwrap(f.comparison.consumeReader(request, current: f.input))
        XCTAssertTrue(returned.providerID.utf8.elementsEqual(selection.providerID.utf8))
        XCTAssertTrue(returned.canonicalRef.utf8.elementsEqual(selection.canonicalRef.utf8))
        XCTAssertEqual(returned.preferredSegmentRef, selection.preferredSegmentRef)
        XCTAssertEqual(returned.sourceContext, selection.sourceContext)
        XCTAssertEqual(returned.expectedSource, selection.expectedSource)
        XCTAssertTrue(try f.parent.consumeComparisonReader(f.comparison.origin.id, current: f.input))
        XCTAssertNil(f.parent.study)
        XCTAssertNil(try f.comparison.consumeReader(request, current: f.input))
        XCTAssertFalse(try f.parent.consumeComparisonReader(f.comparison.origin.id, current: f.input))
    }

    func testChangedFullInputConsumesReaderIntentWithoutAllowingAnotherOpen() throws {
        let captures = try [source(0), source(1), source(2, saved: false)]
        var f = try fixture(captures)
        let pair = try present(&f, partner: captures[1].id)
        XCTAssertTrue(f.comparison.recordReader(try captures[1].selection, pairID: pair.id))
        let request = try XCTUnwrap(f.comparison.didDismiss(pair.id))
        let current = try input(Array(captures.prefix(2)), generation: f.input.sourceSnapshotID)
        XCTAssertThrowsError(try f.comparison.consumeReader(request, current: current))
        XCTAssertNil(try f.comparison.consumeReader(request, current: f.input))
        XCTAssertTrue(f.comparison.isRetired)
        XCTAssertThrowsError(try f.parent.consumeComparisonReader(f.comparison.origin.id, current: current))
        XCTAssertNil(f.parent.study)
    }

    func testParentReplacementAndRetirementRejectOldComparisonCallbacks() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        let request = try XCTUnwrap(f.comparison.beginCompare(partnerID: captures[1].id))
        let replacement = f.parent.begin(try Study(input: f.input))
        f.comparison.retire()
        XCTAssertFalse(try f.comparison.completeCompare(request, current: f.input))
        XCTAssertFalse(f.comparison.fail(URLError(.timedOut), for: request))
        XCTAssertFalse(try f.parent.completeComparisonReturn(f.comparison.origin.id, current: f.input))
        XCTAssertTrue(f.parent.isCurrent(replacement))
        XCTAssertTrue(try f.parent.complete(replacement, current: f.input))
        XCTAssertNotEqual(f.parent.presentation?.id, f.original.id)
    }

    func testReturnSupersedesPendingPairReadAndWrongActionCannotConsume() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        let pairRead = try XCTUnwrap(f.comparison.beginCompare(partnerID: captures[1].id))
        let returned = try XCTUnwrap(f.comparison.beginReturn())
        XCTAssertFalse(try f.comparison.completeCompare(pairRead, current: f.input))
        XCTAssertFalse(f.comparison.fail(URLError(.badServerResponse), for: pairRead))
        XCTAssertFalse(try f.comparison.completeCompare(returned, current: f.input))
        XCTAssertNil(try f.comparison.consumeReader(returned, current: f.input))
        XCTAssertTrue(try f.comparison.completeReturn(returned, current: f.input))
    }

    func testNoPartnerAndLargeRepeatedGroupPreserveCountsOrderAndBytes() throws {
        let single = try source()
        var only = try fixture([single])
        XCTAssertTrue(only.comparison.candidates(matching: "").isEmpty)
        XCTAssertNil(only.comparison.beginCompare(partnerID: single.id))
        let back = try XCTUnwrap(only.comparison.beginReturn())
        XCTAssertTrue(try only.comparison.completeReturn(back, current: only.input))
        let captures = try (0..<512).map {
            try source($0, saved: !$0.isMultiple(of: 4), edition: "edition-\($0 % 7)")
        }
        var f = try fixture(captures, originIndex: 190)
        let expected = captures.filter { $0.id != f.original.source.id }
        XCTAssertEqual(f.comparison.candidates(matching: "").map(\.id), expected.map(\.id))
        XCTAssertEqual(try bytes(f.comparison.candidates(matching: "")), try bytes(expected))
        let pair = try present(&f, partner: captures[0].id)
        XCTAssertNil(pair.sources[1].excerpt)
        XCTAssertEqual(f.comparison.study.totalCount, 512)
        XCTAssertEqual(f.comparison.study.savedCount, 384)
    }

    func testMissingOriginAndChangedReturnCannotAcquireNewCard() throws {
        let captures = try [source(0), source(1)]
        var f = try fixture(captures)
        let unrelated = try Study(input: input([source(2)]))
        XCTAssertThrowsError(try State(study: unrelated, origin: f.comparison.origin))
        let back = try XCTUnwrap(f.comparison.beginReturn())
        let current = try input(captures, generation: UUID())
        XCTAssertThrowsError(try f.comparison.completeReturn(back, current: current))
        XCTAssertTrue(f.comparison.isRetired)
        XCTAssertFalse(try f.comparison.completeReturn(back, current: f.input))
        XCTAssertThrowsError(try f.parent.completeComparisonReturn(f.comparison.origin.id, current: current))
        XCTAssertNil(f.parent.presentation)
        XCTAssertNil(f.parent.study)
    }

    func testCancellationAndAccessFailuresRetireOnlyTheActiveRead() throws {
        let captures = try [source(0), source(1)]
        for error in [CancellationError() as Error, TorahRelatedDocumentsAccessError.denied] {
            var f = try fixture(captures)
            let first = try XCTUnwrap(f.comparison.beginCompare(partnerID: captures[1].id))
            let current = try XCTUnwrap(f.comparison.beginReturn())
            XCTAssertFalse(f.comparison.fail(error, for: first))
            XCTAssertTrue(f.comparison.isCurrent(current))
            XCTAssertTrue(f.comparison.fail(error, for: current))
            XCTAssertTrue(f.comparison.isRetired)
            XCTAssertNil(f.comparison.beginReturn())
            XCTAssertNil(f.comparison.beginCompare(partnerID: captures[1].id))
            XCTAssertFalse(try f.comparison.completeReturn(current, current: f.input))
        }
    }
}
