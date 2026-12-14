import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// Original captured-group/state operations. No provider, native owner or query
/// implementation is replaced by this fixture.
final class PinkhaResearchSourceStudyFocusedNavigationTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias State = PinkhaResearchSourceStudyState
    private enum ReadFailure: Error { case offline }
    private let date = Date(timeIntervalSince1970: 118)

    private func source(_ ordinal: Int, id: UUID = UUID(), saved: Bool = true,
                        text: String = "needle", label: String = "source",
                        edition: String = "edition-A", group: String = "topic") throws -> PinkhaCollectedSource {
        let context = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: edition, profileID: "original-profile", generationID: "install-\(ordinal)",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 4, endLine: 8)
        var association = TorahAssociationItem(id: "association-\(ordinal)", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
            labelHe: label, labelEn: label, createdAt: date)
        association.customMetadata = ["opaque": "value-\(ordinal)"]
        association.unknownFields = ["future": .object(["kept": .bool(true), "ordinal": .number(Double(ordinal))])]
        let excerpt = saved ? TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text, versionTitle: edition,
            license: "CC-BY", direction: "rtl", rawProviderPayload: "{\"opaque\":\(ordinal)}",
            retrievedAt: date, sourceContext: context) : nil
        return try .init(id: id, association: association, excerpt: excerpt,
            permitsExcerptRetention: saved, group: group, collectedAt: date, sourceContext: context)
    }

    private func input(_ sources: [PinkhaCollectedSource], generation: UUID = UUID(),
                       space: String = "space", object: String = "document", group: String = "topic") throws -> Study.Input {
        try .init(sources: sources, group: group, spaceID: space, objectID: object,
                  sourceSnapshotID: generation)
    }

    private func mixed() throws -> [PinkhaCollectedSource] {
        try [source(0), source(1, text: "other"), source(2, saved: false, label: "needle link"),
             source(3, text: "NEEDLE", edition: "edition-B"), source(4, text: "elsewhere")]
    }

    private func prepared(_ input: Study.Input, at position: Int = 0) throws -> State {
        var state = State()
        let request = state.begin(try Study(input: input))
        XCTAssertTrue(try state.complete(request, current: input))
        for _ in 0..<position {
            let card = try XCTUnwrap(state.presentation)
            let next = try XCTUnwrap(state.move(.next, from: card.id))
            XCTAssertTrue(try state.complete(next, current: input))
        }
        return state
    }

    private func focused(_ input: Study.Input, query: String = "needle", at position: Int = 0) throws -> State {
        var state = try prepared(input, at: position)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        let request = try XCTUnwrap(state.focus(matching: query, from: index.id))
        XCTAssertTrue(try state.complete(request, current: input))
        return state
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    func testUnfocusedNavigationPreservesOriginalSavedOrderAndCounts() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try prepared(accepted)
        let first = try XCTUnwrap(state.presentation)
        XCTAssertEqual(first.index, 0)
        XCTAssertEqual(first.navigationIndex, 0)
        XCTAssertEqual(first.savedCount, 4)
        XCTAssertEqual(first.navigationCount, 4)
        XCTAssertEqual(first.totalCount, 5)
        XCTAssertEqual(first.linkOnlyCount, 1)
        XCTAssertNil(first.focusedQuery)
        let next = try XCTUnwrap(state.move(.next, from: first.id))
        XCTAssertTrue(try state.complete(next, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, sources[1].id)
        XCTAssertEqual(state.study?.input, accepted)
    }

    func testFocusReusesOriginalBoardMatchingAndKeepsFullPayloadWitness() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        let original = try Study(input: accepted)
        let focus = try XCTUnwrap(original.focusing(matching: "needle"))
        let board = PinkhaResearchBoardProjection(spaceID: accepted.spaceID,
            sources: sources, questions: [], related: nil, query: "needle")
        XCTAssertEqual(original.indexSources(matching: "needle").map(\.id), board.sources.map(\.id))
        XCTAssertEqual(focus.navigationSourceIDs, [sources[0].id, sources[3].id])
        XCTAssertEqual(focus.savedSourceIDs, original.savedSourceIDs)
        XCTAssertEqual(focus.input, accepted)
        XCTAssertEqual(try bytes(focus.input.sources), try bytes(sources))
        XCTAssertEqual(focus.totalCount, 5)
        XCTAssertEqual(focus.savedCount, 4)
        XCTAssertEqual(focus.linkOnlyCount, 1)
        XCTAssertNil(original.focusedQuery)
    }

    func testBlankQueryDoesNotStartFocusOrConsumeIndex() throws {
        let accepted = try input(mixed())
        var state = try prepared(accepted)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        for query in ["", " ", "\n\t"] {
            XCTAssertNil(state.focus(matching: query, from: index.id))
            XCTAssertTrue(state.isCurrent(indexID: index.id))
            XCTAssertNil(state.study?.focusedQuery)
        }
    }

    func testZeroMatchesLeaveOriginalIndexAndOriginIntact() throws {
        let accepted = try input(mixed())
        var state = try prepared(accepted, at: 1)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        XCTAssertNil(state.focus(matching: "absent-token", from: index.id))
        XCTAssertTrue(state.isCurrent(indexID: index.id))
        XCTAssertEqual(state.indexPresentation?.originSourceID, card.source.id)
        XCTAssertFalse(state.isLoading)
    }

    func testOnlyMatchingLinksCannotCreateSavedTextOrConsumeIndex() throws {
        let sources = try [source(0, text: "other"), source(1, saved: false, label: "only-link")]
        let accepted = try input(sources)
        var state = try prepared(accepted)
        let index = try XCTUnwrap(state.beginIndex(from: try XCTUnwrap(state.presentation).id))
        XCTAssertEqual(state.study?.indexSources(matching: "only-link").map(\.id), [sources[1].id])
        XCTAssertEqual(state.study?.matchingSavedSourceIDs("only-link"), [])
        XCTAssertNil(state.focus(matching: "only-link", from: index.id))
        XCTAssertTrue(state.isCurrent(indexID: index.id))
        XCTAssertEqual(state.study?.input.sources.count, 2)
    }

    func testExplicitFocusKeepsMatchingOriginAtItsOriginalOffset() throws {
        let sources = try mixed()
        let state = try focused(input(sources), at: 2)
        let card = try XCTUnwrap(state.presentation)
        XCTAssertEqual(card.source.id, sources[3].id)
        XCTAssertEqual(card.index, 2)
        XCTAssertEqual(card.navigationIndex, 1)
        XCTAssertEqual(card.navigationCount, 2)
        XCTAssertTrue(card.canMovePrevious)
        XCTAssertFalse(card.canMoveNext)
    }

    func testExplicitFocusFromNonmatchStartsFirstMatchingCapture() throws {
        let sources = try mixed()
        let state = try focused(input(sources), at: 1)
        XCTAssertEqual(state.presentation?.source.id, sources[0].id)
        XCTAssertEqual(state.presentation?.navigationIndex, 0)
        XCTAssertEqual(state.study?.navigationSourceIDs, [sources[0].id, sources[3].id])
    }

    func testNextAndPreviousSkipNonmatchesAndLinkOnlyRowsByOriginalUUID() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let first = try XCTUnwrap(state.presentation)
        let next = try XCTUnwrap(state.move(.next, from: first.id))
        XCTAssertEqual(next.index, 2)
        XCTAssertNil(state.presentation)
        XCTAssertTrue(try state.complete(next, current: accepted))
        let second = try XCTUnwrap(state.presentation)
        XCTAssertEqual(second.source.id, sources[3].id)
        XCTAssertEqual(second.index, 2)
        let previous = try XCTUnwrap(state.move(.previous, from: second.id))
        XCTAssertTrue(try state.complete(previous, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, sources[0].id)
        XCTAssertNotEqual(state.presentation?.id, first.id)
    }

    func testFocusedBoundsDoNotRetireOrReplaceCurrentCard() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted)
        let first = try XCTUnwrap(state.presentation)
        XCTAssertNil(state.move(.previous, from: first.id))
        XCTAssertEqual(state.presentation?.id, first.id)
        let next = try XCTUnwrap(state.move(.next, from: first.id))
        XCTAssertTrue(try state.complete(next, current: accepted))
        let last = try XCTUnwrap(state.presentation)
        XCTAssertNil(state.move(.next, from: last.id))
        XCTAssertEqual(state.presentation?.id, last.id)
        XCTAssertFalse(state.isLoading)
    }

    func testFocusConsumesIndexBeforeReadAndOldIndexCannotSelect() throws {
        let accepted = try input(mixed())
        var state = try prepared(accepted)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        let request = try XCTUnwrap(state.focus(matching: "needle", from: index.id))
        XCTAssertTrue(state.isLoading)
        XCTAssertNil(state.presentation)
        XCTAssertNil(state.indexPresentation)
        XCTAssertNil(state.select(sourceID: card.source.id, from: index.id))
        XCTAssertNil(state.focus(matching: "needle", from: index.id))
        XCTAssertNil(state.move(.next, from: card.id))
        XCTAssertTrue(try state.complete(request, current: accepted))
    }

    func testReturnToAllPreservesCurrentCaptureAndRequiresFreshRead() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted, at: 2)
        let card = try XCTUnwrap(state.presentation)
        let request = try XCTUnwrap(state.includeAllSavedSources(from: card.id))
        XCTAssertEqual(request.index, 2)
        XCTAssertTrue(state.isLoading)
        XCTAssertNil(state.presentation)
        XCTAssertNil(state.study?.focusedQuery)
        XCTAssertTrue(try state.complete(request, current: accepted))
        let restored = try XCTUnwrap(state.presentation)
        XCTAssertEqual(restored.source.id, sources[3].id)
        XCTAssertEqual(restored.index, 2)
        XCTAssertEqual(restored.navigationIndex, 2)
        XCTAssertEqual(restored.navigationCount, 4)
        XCTAssertNotEqual(restored.id, card.id)
    }

    func testReturnToAllFromIndexKeepsItsOrigin() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted, at: 2)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        let request = try XCTUnwrap(state.includeAllSavedSources(fromIndex: index.id))
        XCTAssertTrue(try state.complete(request, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, card.source.id)
        XCTAssertNil(state.presentation?.focusedQuery)
        XCTAssertEqual(state.presentation?.navigationCount, 4)
    }

    func testSelectingOutsideFocusedSetIsHonestAndNeverAutoJumps() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        let request = try XCTUnwrap(state.select(sourceID: sources[1].id, from: index.id))
        XCTAssertTrue(try state.complete(request, current: accepted))
        let outside = try XCTUnwrap(state.presentation)
        XCTAssertEqual(outside.source.id, sources[1].id)
        XCTAssertNil(outside.navigationIndex)
        XCTAssertEqual(outside.focusedQuery, "needle")
        XCTAssertFalse(outside.canMovePrevious)
        XCTAssertFalse(outside.canMoveNext)
        XCTAssertNil(state.move(.next, from: outside.id))
        XCTAssertEqual(state.presentation?.id, outside.id)
        let all = try XCTUnwrap(state.includeAllSavedSources(from: outside.id))
        XCTAssertTrue(try state.complete(all, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, sources[1].id)
        XCTAssertTrue(try XCTUnwrap(state.presentation).canMoveNext)
    }

    func testReturningFromIndexKeepsFocusedNavigationAndFreshensCard() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted, at: 2)
        let card = try XCTUnwrap(state.presentation)
        let index = try XCTUnwrap(state.beginIndex(from: card.id))
        let request = try XCTUnwrap(state.returnFromIndex(index.id))
        XCTAssertTrue(try state.complete(request, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, card.source.id)
        XCTAssertEqual(state.presentation?.navigationIndex, 1)
        XCTAssertEqual(state.presentation?.focusedQuery, "needle")
        XCTAssertNotEqual(state.presentation?.id, card.id)
    }

    func testRefreshKeepsFocusAndExactOriginalCapture() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted, at: 2)
        let card = try XCTUnwrap(state.presentation)
        let request = try XCTUnwrap(state.refresh(from: card.id))
        XCTAssertTrue(try state.complete(request, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, card.source.id)
        XCTAssertEqual(state.presentation?.focusedQuery, "needle")
        XCTAssertEqual(state.study?.input, accepted)
        XCTAssertNotEqual(state.presentation?.id, card.id)
    }

    func testGenericFailureRetryKeepsFocusedTargetWithoutRearmingOldCard() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let card = try XCTUnwrap(state.presentation)
        let next = try XCTUnwrap(state.move(.next, from: card.id))
        XCTAssertTrue(state.fail(ReadFailure.offline, for: next))
        XCTAssertTrue(state.canRetry)
        XCTAssertNil(state.presentation)
        XCTAssertNil(state.move(.next, from: card.id))
        let retry = try XCTUnwrap(state.retry())
        XCTAssertEqual(retry.index, 2)
        XCTAssertFalse(try state.complete(next, current: accepted))
        XCTAssertTrue(try state.complete(retry, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, sources[3].id)
        XCTAssertEqual(state.presentation?.focusedQuery, "needle")
    }

    func testCancellationDiscardsFocusedAuthority() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted)
        let card = try XCTUnwrap(state.presentation)
        let request = try XCTUnwrap(state.move(.next, from: card.id))
        XCTAssertTrue(state.fail(CancellationError(), for: request))
        XCTAssertNil(state.study)
        XCTAssertNil(state.presentation)
        XCTAssertFalse(state.canRetry)
        XCTAssertFalse(try state.complete(request, current: accepted))
    }

    func testAccessFailureDiscardsFocusedAuthority() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted)
        let card = try XCTUnwrap(state.presentation)
        let request = try XCTUnwrap(state.move(.next, from: card.id))
        XCTAssertTrue(state.fail(TorahRelatedDocumentsAccessError.invalidated, for: request))
        XCTAssertNil(state.study)
        XCTAssertNotNil(state.error)
        XCTAssertFalse(state.canRetry)
    }

    func testChangedHiddenLinkPayloadStillRejectsFocusedRead() throws {
        var sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let request = try XCTUnwrap(state.move(.next, from: try XCTUnwrap(state.presentation).id))
        sources[2] = try source(2, id: sources[2].id, saved: false, label: "changed hidden link")
        let current = try input(sources, generation: accepted.sourceSnapshotID)
        XCTAssertThrowsError(try state.complete(request, current: current))
        XCTAssertNil(state.study)
        XCTAssertNil(state.presentation)
    }

    func testChangedNonmatchingSavedPayloadStillRejectsFocusedRead() throws {
        var sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let request = try XCTUnwrap(state.move(.next, from: try XCTUnwrap(state.presentation).id))
        sources[1] = try source(1, id: sources[1].id, text: "changed hidden payload")
        XCTAssertThrowsError(try state.complete(request,
            current: try input(sources, generation: accepted.sourceSnapshotID)))
        XCTAssertNil(state.study)
    }

    func testChangedOriginalOrderIsNotAcceptedAsSameMatchingSubset() throws {
        var sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let request = try XCTUnwrap(state.move(.next, from: try XCTUnwrap(state.presentation).id))
        sources.swapAt(1, 4)
        XCTAssertThrowsError(try state.complete(request,
            current: try input(sources, generation: accepted.sourceSnapshotID)))
        XCTAssertNil(state.presentation)
    }

    func testOrdinaryMoveDoesNotAcceptNewSnapshotGeneration() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let request = try XCTUnwrap(state.move(.next, from: try XCTUnwrap(state.presentation).id))
        XCTAssertThrowsError(try state.complete(request, current: try input(sources)))
        XCTAssertNil(state.study)
    }

    func testForeignScopeCannotReturnToAllEvenWhenCapturesMatch() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let request = try XCTUnwrap(state.includeAllSavedSources(from: try XCTUnwrap(state.presentation).id))
        let foreign = try input(sources, generation: accepted.sourceSnapshotID, space: "other-space")
        XCTAssertThrowsError(try state.complete(request, current: foreign))
        XCTAssertNil(state.study)
        XCTAssertNil(state.presentation)
    }

    func testQuestionChildActualReturnKeepsFocusAcrossAuthorizedGenerationChange() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted, at: 2)
        let study = try XCTUnwrap(state.study)
        let card = try XCTUnwrap(state.presentation)
        var child = try PinkhaResearchSourceStudyQuestionHandoff(study: study, presentation: card,
                                                               parentIsVisible: true)
        state.discard()
        let entry = try XCTUnwrap(child.beginEntry())
        XCTAssertTrue(try child.completeEntry(entry, current: accepted))
        let id = try XCTUnwrap(child.child?.id)
        child.parentDidDisappear()
        child.hide(id)
        XCTAssertNil(child.beginReturn())
        XCTAssertTrue(child.didDismiss(id))
        XCTAssertNil(child.beginReturn())
        child.parentDidAppear()
        let request = try XCTUnwrap(child.beginReturn())
        let current = try input(accepted.sources)
        let origin = try XCTUnwrap(child.completeReturn(request, current: current))
        let restored = try state.beginQuestionReturn(origin, current: current)
        XCTAssertTrue(try state.complete(restored, current: current))
        XCTAssertEqual(state.presentation?.source.id, card.source.id)
        XCTAssertEqual(state.presentation?.focusedQuery, "needle")
        XCTAssertEqual(state.presentation?.navigationIndex, 1)
        XCTAssertEqual(state.study?.input.sourceSnapshotID, current.sourceSnapshotID)
        XCTAssertNil(child.beginReturn(explicitRetry: true))
    }

    func testDocumentChildActualReturnKeepsFocusAndExactCapture() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted, at: 2)
        let card = try XCTUnwrap(state.presentation)
        var child = try PinkhaResearchSourceStudyDocumentHandoff(study: try XCTUnwrap(state.study),
                                                               presentation: card, parentIsVisible: true)
        state.discard()
        let entry = try XCTUnwrap(child.beginEntry())
        XCTAssertTrue(try child.completeEntry(entry, current: accepted))
        let id = try XCTUnwrap(child.child?.id)
        child.hide(id)
        XCTAssertNil(child.beginReturn())
        XCTAssertFalse(child.didDismiss(UUID()))
        XCTAssertTrue(child.didDismiss(id))
        let request = try XCTUnwrap(child.beginReturn())
        let current = try input(accepted.sources)
        let origin = try XCTUnwrap(child.completeReturn(request, current: current))
        let restored = try state.beginDocumentReturn(origin, current: current)
        XCTAssertTrue(try state.complete(restored, current: current))
        XCTAssertEqual(state.presentation?.source.id, card.source.id)
        XCTAssertEqual(state.presentation?.focusedQuery, "needle")
        XCTAssertEqual(state.presentation?.navigationCount, 2)
        XCTAssertTrue(child.isConsumed)
    }

    func testChildReplacementRejectsChangedHiddenMembersDespiteSameFocusMatches() throws {
        var sources = try mixed()
        let accepted = try input(sources)
        let state = try focused(accepted)
        let study = try XCTUnwrap(state.study)
        let card = try XCTUnwrap(state.presentation)
        let question = try PinkhaResearchSourceStudyQuestionHandoff.Origin(study: study, presentation: card)
        let document = try PinkhaResearchSourceStudyDocumentHandoff.Origin(study: study, presentation: card)
        sources[4] = try source(4, id: sources[4].id, text: "different hidden payload")
        let current = try input(sources)
        XCTAssertThrowsError(try question.replacementStudy(current: current))
        XCTAssertThrowsError(try document.replacementStudy(current: current))
    }

    func testComparisonStillOffersOutsideFocusAndRestoresFocusedOrigin() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let study = try XCTUnwrap(state.study)
        let card = try XCTUnwrap(state.presentation)
        let origin = try XCTUnwrap(state.beginComparison(from: card.id))
        var child = try PinkhaResearchSourceStudyComparisonState(study: study, origin: origin)
        XCTAssertTrue(child.candidates(matching: "").contains { $0.id == sources[1].id })
        let compare = try XCTUnwrap(child.beginCompare(partnerID: sources[1].id))
        XCTAssertTrue(try child.completeCompare(compare, current: accepted))
        let pair = try XCTUnwrap(child.pair)
        XCTAssertEqual(pair.sources.map(\.id), [sources[0].id, sources[1].id])
        child.hide(pair.id)
        let returned = try XCTUnwrap(child.didDismiss(pair.id))
        XCTAssertTrue(try child.completeReturn(returned, current: accepted))
        XCTAssertTrue(try state.completeComparisonReturn(origin.id, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, card.source.id)
        XCTAssertEqual(state.presentation?.focusedQuery, "needle")
        XCTAssertEqual(state.presentation?.navigationCount, 2)
    }

    func testOriginalReaderConsumesFocusedCardOnceWithCompleteWitness() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted)
        let card = try XCTUnwrap(state.presentation)
        XCTAssertTrue(try state.consumeReader(from: card.id, current: accepted, selected: card.input))
        XCTAssertNil(state.study)
        XCTAssertNil(state.presentation)
        XCTAssertFalse(try state.consumeReader(from: card.id, current: accepted, selected: card.input))
    }

    func testLateFocusedCompletionCannotReplaceNewOrdinaryStudy() throws {
        let accepted = try input(mixed())
        var state = try focused(accepted)
        let old = try XCTUnwrap(state.move(.next, from: try XCTUnwrap(state.presentation).id))
        let fresh = state.begin(try Study(input: accepted))
        XCTAssertFalse(try state.complete(old, current: accepted))
        XCTAssertTrue(try state.complete(fresh, current: accepted))
        XCTAssertNil(state.presentation?.focusedQuery)
        XCTAssertEqual(state.presentation?.navigationCount, 4)
        XCTAssertFalse(state.fail(ReadFailure.offline, for: old))
    }

    func testRawUnicodeQueryBytesSurviveFocusedNavigationAndReturn() throws {
        let sources = try [source(0, text: "café"), source(1, text: "other"), source(2, text: "CAFE")]
        let accepted = try input(sources)
        let raw = "  cafe\u{0301}  "
        var state = try focused(accepted, query: raw)
        XCTAssertEqual(state.presentation?.focusedQuery.map { Data($0.utf8) }, Data(raw.utf8))
        XCTAssertEqual(state.study?.navigationSourceIDs, [sources[0].id, sources[2].id])
        let next = try XCTUnwrap(state.move(.next, from: try XCTUnwrap(state.presentation).id))
        XCTAssertTrue(try state.complete(next, current: accepted))
        XCTAssertEqual(state.presentation?.focusedQuery.map { Data($0.utf8) }, Data(raw.utf8))
        XCTAssertEqual(try bytes(state.study?.input.sources), try bytes(Optional(sources)))
    }

    func testRepeatedReferenceAndDifferentEditionsRemainSeparateCaptures() throws {
        let sources = try [source(0, text: "needle", edition: "edition-A"),
                           source(1, text: "needle", edition: "edition-B"),
                           source(2, text: "needle", edition: "edition-A")]
        let accepted = try input(sources)
        var state = try focused(accepted)
        XCTAssertEqual(state.study?.navigationSourceIDs, sources.map(\.id))
        XCTAssertEqual(state.study?.navigationCount, 3)
        let next = try XCTUnwrap(state.move(.next, from: try XCTUnwrap(state.presentation).id))
        XCTAssertTrue(try state.complete(next, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, sources[1].id)
        XCTAssertEqual(try bytes(try XCTUnwrap(state.presentation?.source)), try bytes(sources[1]))
    }

    func testNewExplicitFocusReplacesOnlyNavigationAndKeepsFullInput() throws {
        let sources = try mixed()
        let accepted = try input(sources)
        var state = try focused(accepted)
        let index = try XCTUnwrap(state.beginIndex(from: try XCTUnwrap(state.presentation).id))
        let request = try XCTUnwrap(state.focus(matching: "elsewhere", from: index.id))
        XCTAssertTrue(try state.complete(request, current: accepted))
        XCTAssertEqual(state.presentation?.source.id, sources[4].id)
        XCTAssertEqual(state.presentation?.navigationCount, 1)
        XCTAssertEqual(state.presentation?.focusedQuery, "elsewhere")
        XCTAssertEqual(state.study?.input, accepted)
        XCTAssertEqual(state.study?.savedSourceIDs.count, 4)
    }
}
