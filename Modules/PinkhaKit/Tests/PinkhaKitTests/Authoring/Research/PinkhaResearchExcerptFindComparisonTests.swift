import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Genuine original Find/State/navigation values. No provider, App mount or
/// native reader acceptance is inferred from these source fixtures.
final class PinkhaResearchExcerptFindComparisonTests: XCTestCase {
    private typealias Find = PinkhaResearchExcerptFind
    private typealias Parent = PinkhaResearchExcerptFindState
    private typealias Navigation = PinkhaResearchExcerptFindNavigationState
    private let date = Date(timeIntervalSince1970: 123)

    private struct Fixture {
        let context: Find.Context
        let result: Find
        let oldCard: Parent.Presentation
        let origin: Parent.NavigationOrigin
        var parent: Parent
        var navigation: Navigation
    }

    private func source(_ index: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String = "edition-A", text: String = "needle",
                        group: String = "סוגיה") throws -> PinkhaCollectedSource {
        let reference = "Genesis 1:1"
        let identity = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: edition, profileID: "original-profile", generationID: "installation-\(index)",
            canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        var association = TorahAssociationItem(id: "original-\(index)", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: reference, canonicalKey: reference,
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: date)
        association.customMetadata = ["future-metadata": "opaque-\(index)"]
        association.unknownFields = ["future-item": .object(["kept": .bool(true), "value": .number(42)])]
        let transfer = saved ? TorahSourceTransfer(providerID: "sefaria", canonicalRef: reference,
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
            versionTitle: "Recorded display title", license: "CC-BY", direction: "rtl",
            rawProviderPayload: "{\"opaque\":\"provider-\(index)\"}", retrievedAt: date,
            sourceContext: identity) : nil
        return try .init(id: id, association: association, excerpt: transfer,
            permitsExcerptRetention: saved, group: group, collectedAt: date, sourceContext: identity)
    }

    private func context(_ sources: [PinkhaCollectedSource], query: String = "needle",
                         locale: String = "en_US", snapshot: UUID = UUID(),
                         group: String = "סוגיה", space: String = "space", object: String = "document") throws -> Find.Context {
        try .init(input: .init(sources: sources, group: group, spaceID: space,
                              objectID: object, sourceSnapshotID: snapshot),
                  query: query, localeIdentifier: locale)
    }

    private func prepared(_ sources: [PinkhaCollectedSource], query: String = "needle",
                          locale: String = "en_US", originIndex: Int = 0) throws -> Fixture {
        let current = try context(sources, query: query, locale: locale)
        let result = try Find(context: current)
        var parent = Parent()
        let search = parent.begin(current)
        XCTAssertTrue(try parent.complete(result, for: search, current: current))
        if originIndex > 0 {
            for _ in 0..<originIndex {
                let card = try XCTUnwrap(parent.presentation)
                let read = try XCTUnwrap(try parent.move(.next, from: card.id, current: current))
                XCTAssertTrue(try parent.complete(read, current: current))
            }
        }
        let old = try XCTUnwrap(parent.presentation)
        let origin = try XCTUnwrap(try parent.beginNavigation(from: old.id, current: current))
        return Fixture(context: current, result: result, oldCard: old, origin: origin, parent: parent,
                       navigation: try Navigation(result: result, origin: origin))
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private func changedMetadata(_ source: PinkhaCollectedSource) throws -> PinkhaCollectedSource {
        var value = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(source)) as? [String: Any])
        var association = try XCTUnwrap(value["association"] as? [String: Any])
        var metadata = try XCTUnwrap(association["customMetadata"] as? [String: Any])
        XCTAssertNotNil(metadata["future-metadata"])
        metadata["future-metadata"] = "changed-hidden-value"
        association["customMetadata"] = metadata
        value["association"] = association
        return try JSONDecoder().decode(PinkhaCollectedSource.self,
                                        from: JSONSerialization.data(withJSONObject: value))
    }

    func testDirectSelectionUsesActualOccurrenceAndRetiresOriginalCardBeforeRead() throws {
        let captures = try [source(text: "needle x needle"), source(1, saved: false), source(2)]
        for selectedIndex in 0..<3 {
            var fixture = try prepared(captures)
            XCTAssertNil(fixture.parent.presentation)
            XCTAssertTrue(fixture.parent.isCurrent(navigationID: fixture.origin.id))
            XCTAssertFalse(fixture.parent.isCurrent(presentationID: fixture.oldCard.id, sourceID: captures[0].id))
            XCTAssertFalse(try fixture.parent.consumeReader(from: fixture.oldCard.id, current: fixture.context,
                                                            selected: fixture.oldCard.input))
            let selected = fixture.result.matches[selectedIndex].id
            let request = try XCTUnwrap(fixture.navigation.beginSelection(selected))
            XCTAssertTrue(fixture.navigation.isLoading)
            let returned = try XCTUnwrap(try fixture.navigation.completeSelection(request, current: fixture.context))
            XCTAssertEqual(returned, selected)
            XCTAssertTrue(try fixture.parent.resume(fixture.origin, selecting: returned, current: fixture.context))
            let card = try XCTUnwrap(fixture.parent.presentation)
            XCTAssertEqual(card.match.id, selected)
            XCTAssertEqual(card.index, selectedIndex)
            XCTAssertEqual(card.match.range, fixture.result.matches[selectedIndex].range)
            XCTAssertEqual(card.match.sourceIndex, fixture.result.matches[selectedIndex].sourceIndex)
            XCTAssertNotEqual(card.id, fixture.oldCard.id)
            XCTAssertFalse(fixture.parent.isCurrent(navigationID: fixture.origin.id))
            XCTAssertFalse(try fixture.parent.resume(fixture.origin, selecting: returned, current: fixture.context))
        }
    }

    func testReturningFromNonFirstUnicodeOccurrenceKeepsRawQueryRangeAndOriginalIndex() throws {
        let text = "📖 \u{00e9} e\u{0301} \u{00c9}"
        var fixture = try prepared([source(text: text), source(1, text: "é")],
                                   query: " \u{00e9} \n", originIndex: 1)
        XCTAssertEqual(fixture.origin.index, 1)
        XCTAssertEqual(fixture.origin.matchID.occurrence, 1)
        XCTAssertEqual(fixture.origin.range, NSRange(location: 5, length: 2))
        XCTAssertEqual(Data(fixture.origin.context.query.utf8), Data(" \u{00e9} \n".utf8))
        let request = try XCTUnwrap(fixture.navigation.beginReturn())
        let selected = try XCTUnwrap(try fixture.navigation.completeSelection(request, current: fixture.context))
        XCTAssertEqual(selected, fixture.origin.matchID)
        XCTAssertTrue(try fixture.parent.resume(fixture.origin, selecting: selected, current: fixture.context))
        let card = try XCTUnwrap(fixture.parent.presentation)
        XCTAssertEqual(card.index, 1)
        XCTAssertEqual(card.match.range, NSRange(location: 5, length: 2))
        XCTAssertEqual(Data(card.match.snippet.matched.utf8), Data("e\u{0301}".utf8))
        XCTAssertEqual(try bytes(card.source), try bytes(fixture.context.input.sources[0]))
        XCTAssertEqual(Data(try XCTUnwrap(card.source.excerpt).text.utf8), Data(text.utf8))
    }

    func testSameCaptureCannotBePairedButDuplicateReferencesAndEditionsRemainDistinct() throws {
        let captures = try [source(text: "needle needle"), source(1, edition: "edition-B")]
        var fixture = try prepared(captures)
        XCTAssertFalse(fixture.navigation.canCompare(fixture.result.matches[1].id))
        XCTAssertNil(fixture.navigation.beginCompare(fixture.result.matches[1].id))
        XCTAssertTrue(fixture.navigation.canCompare(fixture.result.matches[2].id))
        let request = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[2].id))
        XCTAssertTrue(try fixture.navigation.completeCompare(request, current: fixture.context))
        let pair = try XCTUnwrap(fixture.navigation.presentedPair)
        XCTAssertEqual(pair.sources.map(\.id), captures.map(\.id))
        XCTAssertEqual(pair.sources[0].association.canonicalKey, pair.sources[1].association.canonicalKey)
        XCTAssertEqual(pair.sources[0].sourceContext?.editionID, "edition-A")
        XCTAssertEqual(pair.sources[1].sourceContext?.editionID, "edition-B")
        XCTAssertNotEqual(pair.sources[0].id, pair.sources[1].id)
        XCTAssertEqual(pair.originMatchID, fixture.result.matches[0].id)
        XCTAssertEqual(pair.partnerMatchID, fixture.result.matches[2].id)
        XCTAssertNil(fixture.navigation.beginCompare(fixture.result.matches[2].id))
    }

    func testComparisonPassesCompleteOriginalPayloadAndNotASnippetOrDerivedPosition() throws {
        let first = try source(text: String(repeating: "א", count: 180) + "needle" + String(repeating: "ב", count: 180))
        let second = try source(1, edition: "edition-B", text: "prefix needle suffix")
        var fixture = try prepared([first, second])
        let request = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[1].id))
        XCTAssertTrue(try fixture.navigation.completeCompare(request, current: fixture.context))
        let pair = try XCTUnwrap(fixture.navigation.pair)
        XCTAssertEqual(try bytes(pair.sources), try bytes([first, second]))
        XCTAssertEqual(fixture.origin.range, NSRange(location: 180, length: 6))
        XCTAssertLessThan(fixture.result.matches[0].snippet.before.count, try XCTUnwrap(first.excerpt).text.count)
        XCTAssertEqual(pair.sources[0].excerpt?.text, first.excerpt?.text)
        XCTAssertEqual(pair.sources[1].excerpt?.rawProviderPayload, second.excerpt?.rawProviderPayload)
        XCTAssertEqual(try bytes(pair.sources[0].association), try bytes(first.association))
        XCTAssertEqual(pair.sources[0].excerpt?.license, "CC-BY")
        XCTAssertEqual(pair.sources[0].sourceContext?.startLine, 7)
        XCTAssertEqual(pair.sources[0].sourceContext?.endLine, 9)
    }

    func testRawQueryAndLocaleChangesConsumeSelectionAuthority() throws {
        let captures = try [source(text: "é e\u{0301}"), source(1, text: "é")]
        let base = try prepared(captures, query: "\u{00e9}")
        let variants = [
            try Find.Context(input: base.context.input, query: "e\u{0301}", localeIdentifier: "en_US"),
            try Find.Context(input: base.context.input, query: " \u{00e9} ", localeIdentifier: "en_US"),
            try Find.Context(input: base.context.input, query: "\u{00e9}", localeIdentifier: "en_us")
        ]
        XCTAssertEqual("\u{00e9}", "e\u{0301}")
        for current in variants {
            var fixture = base
            let request = try XCTUnwrap(fixture.navigation.beginSelection(fixture.result.matches[1].id))
            XCTAssertThrowsError(try fixture.navigation.completeSelection(request, current: current))
            XCTAssertTrue(fixture.navigation.isRetired)
            XCTAssertNil(try fixture.navigation.completeSelection(request, current: fixture.context))
            XCTAssertThrowsError(try fixture.parent.resume(fixture.origin, selecting: fixture.origin.matchID, current: current))
            XCTAssertNil(fixture.parent.presentation)
            XCTAssertFalse(fixture.parent.isCurrent(navigationID: fixture.origin.id))
        }
    }

    func testNonmatchingLinkOnlyAndSavedEmptyMembersRemainFullWitnesses() throws {
        let captures = try [source(), source(1, saved: false), source(2, text: ""),
                            source(3, text: "unrelated"), source(4)]
        let base = try prepared(captures)
        XCTAssertEqual(base.result.matches.map(\.sourceIndex), [0, 4])
        for index in [1, 2, 3] {
            var changed = captures
            changed[index] = try changedMetadata(changed[index])
            let current = try context(changed, snapshot: base.context.input.sourceSnapshotID)
            var fixture = base
            let request = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[1].id))
            XCTAssertThrowsError(try fixture.navigation.completeCompare(request, current: current))
            XCTAssertNil(fixture.navigation.pair)
            XCTAssertTrue(fixture.navigation.isRetired)
            XCTAssertFalse(try fixture.navigation.completeCompare(request, current: base.context))
        }
    }

    func testNavigationOriginCannotBeAdoptedByChangedResultWithReusedCaptureIDs() throws {
        let capture = try source(text: "needle needle")
        let fixture = try prepared([capture])
        let modified = try source(id: capture.id, text: "needle changed needle")
        let current = try context([modified], snapshot: fixture.context.input.sourceSnapshotID)
        let changedResult = try Find(context: current)
        XCTAssertEqual(changedResult.matches[0].id, fixture.result.matches[0].id)
        XCTAssertThrowsError(try Navigation(result: changedResult, origin: fixture.origin))
        XCTAssertNoThrow(try Navigation(result: fixture.result, origin: fixture.origin))
    }

    func testReplacementSearchRejectsOldSuspensionAndCannotBeRetiredByOldCallbacks() throws {
        var fixture = try prepared([source(text: "needle needle"), source(1)])
        let request = try XCTUnwrap(fixture.navigation.beginSelection(fixture.result.matches[1].id))
        let replacement = fixture.parent.begin(fixture.context)
        XCTAssertTrue(try fixture.parent.complete(fixture.result, for: replacement, current: fixture.context))
        let newCard = try XCTUnwrap(fixture.parent.presentation)
        let selected = try XCTUnwrap(try fixture.navigation.completeSelection(request, current: fixture.context))
        XCTAssertFalse(try fixture.parent.resume(fixture.origin, selecting: selected, current: fixture.context))
        XCTAssertFalse(try fixture.parent.consumeNavigation(fixture.origin, current: fixture.context))
        XCTAssertEqual(fixture.parent.presentation?.id, newCard.id)
        XCTAssertNil(try fixture.parent.beginNavigation(from: fixture.oldCard.id, current: fixture.context))
        XCTAssertEqual(fixture.parent.presentation?.id, newCard.id)
    }

    func testInvalidOccurrenceCannotAdmitAnActionAndFailedParentResumeCannotReplay() throws {
        var fixture = try prepared([source()])
        let invalid = Find.MatchID(sourceID: fixture.origin.matchID.sourceID, occurrence: 9)
        XCTAssertNil(fixture.navigation.beginSelection(invalid))
        XCTAssertNil(fixture.navigation.beginCompare(invalid))
        XCTAssertFalse(fixture.navigation.isLoading)
        XCTAssertThrowsError(try fixture.parent.resume(fixture.origin, selecting: invalid, current: fixture.context))
        XCTAssertNil(fixture.parent.result)
        XCTAssertNil(fixture.parent.presentation)
        XCTAssertFalse(try fixture.parent.resume(fixture.origin, selecting: fixture.origin.matchID, current: fixture.context))
    }

    func testHideDoesNotReturnAndActualMatchingDismissalRestoresExactOrigin() throws {
        var fixture = try prepared([source(text: "needle needle"), source(1)], originIndex: 1)
        let compare = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[2].id))
        XCTAssertTrue(try fixture.navigation.completeCompare(compare, current: fixture.context))
        let pair = try XCTUnwrap(fixture.navigation.pair)
        fixture.navigation.hide(pair.id)
        XCTAssertNil(fixture.navigation.presentedPair)
        XCTAssertNotNil(fixture.navigation.pair)
        XCTAssertNil(fixture.navigation.beginReturn())
        XCTAssertNil(fixture.parent.presentation)
        XCTAssertFalse(fixture.navigation.isLoading)
        let returned = try XCTUnwrap(fixture.navigation.didDismiss(pair.id))
        XCTAssertEqual(returned.action, .returnToOrigin)
        let selected = try XCTUnwrap(try fixture.navigation.completeSelection(returned, current: fixture.context))
        XCTAssertEqual(selected, fixture.origin.matchID)
        XCTAssertTrue(try fixture.parent.resume(fixture.origin, selecting: selected, current: fixture.context))
        XCTAssertEqual(fixture.parent.presentation?.match.id.occurrence, 1)
        XCTAssertEqual(fixture.parent.presentation?.match.range, fixture.origin.range)
    }

    func testRendererSelectionIsRetainedExactlyAndConsumedOnceAfterActualDismissal() throws {
        let captures = try [source(), source(1, edition: "edition-B")]
        var fixture = try prepared(captures)
        let compare = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[1].id))
        XCTAssertTrue(try fixture.navigation.completeCompare(compare, current: fixture.context))
        let pair = try XCTUnwrap(fixture.navigation.pair)
        let selection = try captures[1].selection
        XCTAssertTrue(fixture.navigation.recordReader(selection, pairID: pair.id))
        XCTAssertFalse(fixture.navigation.recordReader(try captures[0].selection, pairID: pair.id))
        fixture.navigation.hide(pair.id)
        let read = try XCTUnwrap(fixture.navigation.didDismiss(pair.id))
        XCTAssertEqual(read.action, .openReader)
        let returned = try XCTUnwrap(try fixture.navigation.consumeReader(read, current: fixture.context))
        XCTAssertEqual(Data(returned.providerID.utf8), Data(selection.providerID.utf8))
        XCTAssertEqual(Data(returned.canonicalRef.utf8), Data(selection.canonicalRef.utf8))
        XCTAssertEqual(returned.preferredSegmentRef, selection.preferredSegmentRef)
        XCTAssertEqual(returned.expectedSource, selection.expectedSource)
        XCTAssertEqual(returned.sourceContext, selection.sourceContext)
        XCTAssertTrue(try fixture.parent.consumeNavigation(fixture.origin, current: fixture.context))
        XCTAssertNil(try fixture.navigation.consumeReader(read, current: fixture.context))
        XCTAssertFalse(try fixture.parent.consumeNavigation(fixture.origin, current: fixture.context))
        XCTAssertNil(fixture.parent.result)
    }

    func testWrongRepeatedAndPostHideReaderCallbacksHaveNoAuthority() throws {
        var fixture = try prepared([source(), source(1)])
        let compare = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[1].id))
        XCTAssertTrue(try fixture.navigation.completeCompare(compare, current: fixture.context))
        let pair = try XCTUnwrap(fixture.navigation.pair)
        let selection = try fixture.result.source(at: 1).selection
        XCTAssertNil(fixture.navigation.didDismiss(UUID()))
        XCTAssertFalse(fixture.navigation.recordReader(selection, pairID: UUID()))
        XCTAssertEqual(fixture.navigation.pair?.id, pair.id)
        fixture.navigation.hide(pair.id)
        XCTAssertFalse(fixture.navigation.recordReader(selection, pairID: pair.id))
        let returned = try XCTUnwrap(fixture.navigation.didDismiss(pair.id))
        XCTAssertNil(fixture.navigation.didDismiss(pair.id))
        XCTAssertTrue(fixture.navigation.isCurrent(returned))
        XCTAssertFalse(fixture.navigation.recordReader(selection, pairID: pair.id))
        XCTAssertEqual(returned.action, .returnToOrigin)
    }

    func testReadFailureIsHonestAndCancellationOrAccessFailureRetiresNavigation() throws {
        let base = try prepared([source(), source(1)])
        var ordinary = base
        let failed = try XCTUnwrap(ordinary.navigation.beginCompare(ordinary.result.matches[1].id))
        XCTAssertTrue(ordinary.navigation.fail(URLError(.timedOut), for: failed))
        XCTAssertFalse(ordinary.navigation.isRetired)
        XCTAssertNil(ordinary.navigation.pair)
        XCTAssertTrue(ordinary.navigation.canChoose)
        XCTAssertEqual((ordinary.navigation.error as? URLError)?.code, .timedOut)
        let returned = try XCTUnwrap(ordinary.navigation.beginReturn())
        XCTAssertFalse(ordinary.navigation.fail(URLError(.badServerResponse), for: failed))
        XCTAssertTrue(ordinary.navigation.isCurrent(returned))
        XCTAssertNotNil(try ordinary.navigation.completeSelection(returned, current: ordinary.context))
        let errors: [Error] = [CancellationError(), TorahRelatedDocumentsAccessError.denied,
                               TorahRelatedDocumentsAccessError.invalidated]
        for error in errors {
            var fixture = base
            let request = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[1].id))
            XCTAssertTrue(fixture.navigation.fail(error, for: request))
            XCTAssertTrue(fixture.navigation.isRetired)
            XCTAssertNil(fixture.navigation.pair)
            XCTAssertNil(fixture.navigation.beginReturn())
            XCTAssertFalse(try fixture.navigation.completeCompare(request, current: fixture.context))
        }
    }

    func testExplicitReturnSupersedesPendingCompareAndOldFailureCannotClearIt() throws {
        var fixture = try prepared([source(), source(1)])
        let compare = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[1].id))
        let returned = try XCTUnwrap(fixture.navigation.beginReturn())
        XCTAssertNotEqual(compare.id, returned.id)
        XCTAssertFalse(try fixture.navigation.completeCompare(compare, current: fixture.context))
        XCTAssertFalse(fixture.navigation.fail(URLError(.timedOut), for: compare))
        XCTAssertTrue(fixture.navigation.isCurrent(returned))
        let selected = try XCTUnwrap(try fixture.navigation.completeSelection(returned, current: fixture.context))
        XCTAssertEqual(selected, fixture.origin.matchID)
        XCTAssertNil(fixture.navigation.pair)
        XCTAssertTrue(fixture.navigation.isRetired)
    }

    func testSnapshotScopeOrderAndPayloadChangesRejectReaderAndReturnEvenAfterPairRead() throws {
        let captures = try [source(), source(1)]
        let base = try prepared(captures)
        let variants = [
            try context(captures, snapshot: UUID()),
            try context(captures, snapshot: base.context.input.sourceSnapshotID, space: "other-space"),
            try context(captures, snapshot: base.context.input.sourceSnapshotID, object: "other-document"),
            try context(Array(captures.reversed()), snapshot: base.context.input.sourceSnapshotID),
            try context([changedMetadata(captures[0]), captures[1]], snapshot: base.context.input.sourceSnapshotID)
        ]
        for current in variants {
            var fixture = base
            let compare = try XCTUnwrap(fixture.navigation.beginCompare(fixture.result.matches[1].id))
            XCTAssertTrue(try fixture.navigation.completeCompare(compare, current: fixture.context))
            let pair = try XCTUnwrap(fixture.navigation.pair)
            XCTAssertTrue(fixture.navigation.recordReader(try captures[1].selection, pairID: pair.id))
            let reader = try XCTUnwrap(fixture.navigation.didDismiss(pair.id))
            XCTAssertThrowsError(try fixture.navigation.consumeReader(reader, current: current))
            XCTAssertTrue(fixture.navigation.isRetired)
            XCTAssertNil(try fixture.navigation.consumeReader(reader, current: fixture.context))
            XCTAssertThrowsError(try fixture.parent.consumeNavigation(fixture.origin, current: current))
            XCTAssertNil(fixture.parent.result)
        }
    }

    func testBoundedOriginalResultNeverOffersAnUnreturnedCaptureAndLastRealOccurrenceCanBeSelected() throws {
        let first = try source(text: String(repeating: "needle ", count: Find.maximumMatches))
        let extra = try source(1)
        var fixture = try prepared([first, extra])
        XCTAssertEqual(Find.maximumMatches, 4096)
        XCTAssertEqual(fixture.result.matches.count, 4096)
        XCTAssertTrue(fixture.result.isTruncated)
        XCTAssertNil(fixture.navigation.beginCompare(.init(sourceID: extra.id, occurrence: 0)))
        let last = try XCTUnwrap(fixture.result.matches.last)
        let request = try XCTUnwrap(fixture.navigation.beginSelection(last.id))
        let selected = try XCTUnwrap(try fixture.navigation.completeSelection(request, current: fixture.context))
        XCTAssertTrue(try fixture.parent.resume(fixture.origin, selecting: selected, current: fixture.context))
        XCTAssertEqual(fixture.parent.presentation?.index, 4095)
        XCTAssertEqual(fixture.parent.presentation?.match.range, NSRange(location: 4095 * 7, length: 6))
        XCTAssertEqual(try bytes(fixture.result.context.input.sources), try bytes([first, extra]))
    }
}
