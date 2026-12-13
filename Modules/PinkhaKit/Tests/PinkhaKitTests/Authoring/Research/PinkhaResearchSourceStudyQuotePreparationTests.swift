import Foundation
import XCTest
import CryptoKit
import TorahInspectorCore
@testable import PinkhaKit

/// Original saved-card state and original QuotePlan eligibility/selection.
/// No provider, insertion owner or alternate query implementation is introduced.
@MainActor
final class PinkhaResearchSourceStudyQuotePreparationTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias State = PinkhaResearchSourceStudyState
    private typealias Origin = PinkhaResearchSourceStudyQuotePreparation
    private typealias Plan = PinkhaResearchQuotePlan
    private struct Fixture: Decodable { let transfer: TorahSourceTransfer }

    private func source(_ ordinal: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        text: String = "needle", qualified: Bool = true,
                        group: String = "") throws -> PinkhaCollectedSource {
        let name = "PinkhaSefariaGenesis126Miqra20261204"
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(),
                       "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114")
        let original = try JSONDecoder().decode(Fixture.self, from: data).transfer
        var fields = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(original)) as? [String: Any])
        fields["text"] = text
        if !qualified {
            var context = try XCTUnwrap(fields["sourceContext"] as? [String: Any])
            context["editionID"] = "legacy-unqualified"
            fields["sourceContext"] = context
        }
        let transfer = try JSONDecoder().decode(TorahSourceTransfer.self,
            from: JSONSerialization.data(withJSONObject: fields, options: [.sortedKeys]))
        var association = TorahAssociationItem(id: "association-\(ordinal)", kind: .ref, role: .context,
            providerID: transfer.providerID, externalID: transfer.canonicalRef,
            canonicalKey: transfer.canonicalRef, labelHe: "לכידה \(ordinal)", labelEn: "capture \(ordinal)")
        association.unknownFields = ["future": .object(["ordinal": .number(Double(ordinal)), "kept": .bool(true)])]
        return try .init(id: id, association: association, excerpt: saved ? transfer : nil,
            permitsExcerptRetention: true, group: group, collectedAt: Date(timeIntervalSince1970: Double(ordinal)),
            sourceContext: transfer.sourceContext)
    }

    private func input(_ sources: [PinkhaCollectedSource], snapshot: UUID = UUID(),
                       space: String = "space", object: String = "object", group: String = "") throws -> Study.Input {
        try .init(sources: sources, group: group, spaceID: space, objectID: object, sourceSnapshotID: snapshot)
    }

    private func prepared(_ input: Study.Input, at position: Int = 0) throws -> State {
        var state = State()
        let request = state.begin(try Study(input: input))
        XCTAssertTrue(try state.complete(request, current: input))
        for _ in 0..<position {
            let card = try XCTUnwrap(state.presentation)
            let request = try XCTUnwrap(state.move(.next, from: card.id))
            XCTAssertTrue(try state.complete(request, current: input))
        }
        return state
    }

    private func focused(_ input: Study.Input, query: String = "needle") throws -> State {
        var state = try prepared(input)
        let index = try XCTUnwrap(state.beginIndex(from: try XCTUnwrap(state.presentation).id))
        let request = try XCTUnwrap(state.focus(matching: query, from: index.id))
        XCTAssertTrue(try state.complete(request, current: input))
        return state
    }

    private func origin(_ state: State, _ selection: Origin.Selection = .currentCapture) throws -> Origin {
        try XCTUnwrap(Origin(state: state, from: try XCTUnwrap(state.presentation).id, selection: selection))
    }

    private func bytes<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    func testCurrentCaptureKeepsItsSavedIndexAndCompleteHiddenGroup() throws {
        let a = try source(), link = try source(1, saved: false), b = try source(2)
        let complete = try input([a, link, b])
        let state = try prepared(complete, at: 1)
        let value = try origin(state)
        XCTAssertEqual(value.requestedIDs, [b.id])
        XCTAssertEqual(value.sourceID, b.id)
        XCTAssertEqual(value.savedIndex, 1)
        XCTAssertEqual(value.input, complete)
        XCTAssertEqual(try bytes(value.input.sources), try bytes([a, link, b]))
        XCTAssertTrue(value.isCurrent(in: state))
    }

    func testFocusedOriginKeepsOriginalMatchingSavedOrderAndHiddenWitness() throws {
        let a = try source(), hidden = try source(1, text: "elsewhere")
        let link = try source(2, saved: false), b = try source(3, text: "NEEDLE")
        let complete = try input([a, hidden, link, b])
        let state = try focused(complete)
        let value = try origin(state, .focusedCaptures)
        XCTAssertEqual(value.requestedIDs, [a.id, b.id])
        XCTAssertEqual(value.input.sources.map(\.id), [a.id, hidden.id, link.id, b.id])
        XCTAssertEqual(value.focusedQuery, "needle")
        XCTAssertEqual(value.selection, .focusedCaptures)
        XCTAssertEqual(try bytes(value.input.sources), try bytes(complete.sources))
    }

    func testUnfocusedCardCannotImplicitlyRequestEverySavedCapture() throws {
        let state = try prepared(input([source(), source(1)]))
        let card = try XCTUnwrap(state.presentation)
        XCTAssertNil(Origin(state: state, from: card.id, selection: .focusedCaptures))
        XCTAssertEqual(try origin(state).requestedIDs, [card.source.id])
    }

    func testMissingAndWrongRenderedCardsCannotCreateAnOrigin() throws {
        XCTAssertNil(Origin(state: State(), from: UUID(), selection: .currentCapture))
        let state = try prepared(input([source()]))
        XCTAssertNil(Origin(state: state, from: UUID(), selection: .currentCapture))
        XCTAssertTrue(try origin(state).isCurrent(in: state))
    }

    func testPendingMoveRetiresTheOriginBeforeTheOriginalReadReturns() throws {
        let complete = try input([source(), source(1)])
        var state = try prepared(complete)
        let old = try origin(state)
        let request = try XCTUnwrap(state.move(.next, from: old.cardID))
        XCTAssertTrue(state.isLoading)
        XCTAssertFalse(old.isCurrent(in: state))
        XCTAssertNil(Origin(state: state, from: old.cardID, selection: .currentCapture))
        XCTAssertTrue(try state.complete(request, current: complete))
        XCTAssertFalse(old.isCurrent(in: state))
    }

    func testReturningToSameCaptureDoesNotReviveAnOldRenderedOrigin() throws {
        let complete = try input([source(), source(1)])
        var state = try prepared(complete)
        let old = try origin(state)
        let next = try XCTUnwrap(state.move(.next, from: old.cardID))
        XCTAssertTrue(try state.complete(next, current: complete))
        let previous = try XCTUnwrap(state.move(.previous, from: try XCTUnwrap(state.presentation).id))
        XCTAssertTrue(try state.complete(previous, current: complete))
        XCTAssertEqual(state.presentation?.source.id, old.sourceID)
        XCTAssertNotEqual(state.presentation?.id, old.cardID)
        XCTAssertFalse(old.isCurrent(in: state))
    }

    func testSameInputRefreshStillRequiresTheNewCardIdentity() throws {
        let complete = try input([source()])
        var state = try prepared(complete)
        let old = try origin(state)
        let request = try XCTUnwrap(state.refresh(from: old.cardID))
        XCTAssertFalse(old.isCurrent(in: state))
        XCTAssertTrue(try state.complete(request, current: complete))
        XCTAssertFalse(old.isCurrent(in: state))
        XCTAssertTrue(try origin(state).isCurrent(in: state))
    }

    func testOpeningOriginalIndexRetiresTheCardForQuotePreparation() throws {
        let complete = try input([source(), source(1)])
        var state = try prepared(complete)
        let old = try origin(state)
        let index = try XCTUnwrap(state.beginIndex(from: old.cardID))
        XCTAssertTrue(state.isCurrent(indexID: index.id))
        XCTAssertFalse(old.isCurrent(in: state))
        XCTAssertNil(Origin(state: state, from: old.cardID, selection: .currentCapture))
    }

    func testOpeningOriginalComparisonRetiresTheOldQuoteOrigin() throws {
        let complete = try input([source(), source(1)])
        var state = try prepared(complete)
        let old = try origin(state)
        let child = try XCTUnwrap(state.beginComparison(from: old.cardID))
        XCTAssertTrue(state.isCurrent(comparisonID: child.id))
        XCTAssertFalse(old.isCurrent(in: state))
        XCTAssertNil(Origin(state: state, from: old.cardID, selection: .focusedCaptures))
    }

    func testDiscardAndReopenWithSameInputCannotAdoptPriorOrigin() throws {
        let complete = try input([source()])
        var state = try prepared(complete)
        let old = try origin(state)
        state.discard()
        let request = state.begin(try Study(input: complete))
        XCTAssertTrue(try state.complete(request, current: complete))
        XCTAssertEqual(state.presentation?.source.id, old.sourceID)
        XCTAssertFalse(old.isCurrent(in: state))
        XCTAssertNotEqual(try origin(state).id, old.id)
    }

    func testChangingExplicitQueryRetiresOldFocusEvenWithSameMatchingUUIDs() throws {
        let complete = try input([source(), source(1, text: "NEEDLE")])
        var state = try focused(complete)
        let old = try origin(state, .focusedCaptures)
        let index = try XCTUnwrap(state.beginIndex(from: old.cardID))
        let request = try XCTUnwrap(state.focus(matching: "NEEDLE", from: index.id))
        XCTAssertTrue(try state.complete(request, current: complete))
        let current = try origin(state, .focusedCaptures)
        XCTAssertEqual(current.requestedIDs, old.requestedIDs)
        XCTAssertNotEqual(Data(try XCTUnwrap(current.focusedQuery).utf8),
                          Data(try XCTUnwrap(old.focusedQuery).utf8))
        XCTAssertFalse(old.isCurrent(in: state))
    }

    func testReturningToAllSavedCapturesDoesNotRetainFocusedIntent() throws {
        let complete = try input([source(), source(1, text: "other")])
        var state = try focused(complete)
        let old = try origin(state, .focusedCaptures)
        let request = try XCTUnwrap(state.includeAllSavedSources(from: old.cardID))
        XCTAssertTrue(try state.complete(request, current: complete))
        XCTAssertFalse(old.isCurrent(in: state))
        XCTAssertNil(Origin(state: state, from: try XCTUnwrap(state.presentation).id, selection: .focusedCaptures))
        XCTAssertEqual(try origin(state).sourceID, old.sourceID)
    }

    func testOriginalFullInputValidationRejectsGenerationAndRawScopeChanges() throws {
        let sources = try [source(), source(1, saved: false)]
        let snapshot = UUID()
        let complete = try input(sources, snapshot: snapshot, space: "é", object: "é")
        let value = try origin(prepared(complete))
        let changed = try [
            input(sources, snapshot: UUID(), space: "é", object: "é"),
            input(sources, snapshot: snapshot, space: "e\u{301}", object: "é"),
            input(sources, snapshot: snapshot, space: "é", object: "e\u{301}")
        ]
        for current in changed {
            XCTAssertThrowsError(try value.validate(current)) {
                XCTAssertEqual($0 as? Study.Failure, .changedInput)
            }
        }
        XCTAssertNoThrow(try value.validate(complete))
    }

    func testHiddenUnselectedCaptureEditInvalidatesTheCompleteOrigin() throws {
        let a = try source(), hidden = try source(1, text: "hidden")
        let complete = try input([a, hidden])
        let value = try origin(prepared(complete))
        let changed = try source(1, id: hidden.id, text: "hidden changed")
        let current = try input([a, changed], snapshot: complete.sourceSnapshotID)
        XCTAssertEqual(value.requestedIDs, [a.id])
        XCTAssertThrowsError(try value.validate(current))
        XCTAssertEqual(value.input, complete)
    }

    func testReorderedCompleteGroupCannotBeRebasedByMatchingCaptureIDs() throws {
        let a = try source(), b = try source(1)
        let complete = try input([a, b])
        let value = try origin(focused(complete), .focusedCaptures)
        let current = try input([b, a], snapshot: complete.sourceSnapshotID)
        XCTAssertEqual(Set(current.sources.map(\.id)), Set(value.requestedIDs))
        XCTAssertThrowsError(try value.validate(current))
        XCTAssertEqual(value.requestedIDs, [a.id, b.id])
    }

    func testRepeatedCanonicalReferenceRemainsTwoDistinctSavedCaptures() throws {
        let a = try source(), b = try source(1)
        XCTAssertEqual(a.association.canonicalKey, b.association.canonicalKey)
        XCTAssertNotEqual(a.id, b.id)
        let value = try origin(focused(input([a, b])), .focusedCaptures)
        XCTAssertEqual(value.requestedIDs, [a.id, b.id])
        XCTAssertEqual(value.input.sources.count, 2)
        XCTAssertNotEqual(try bytes(value.input.sources[0]), try bytes(value.input.sources[1]))
    }

    func testOriginPreservesTheOriginalEditionPayloadAndCaptureMetadata() throws {
        let a = try source(text: "שורה ראשונה\nsecond é line"), link = try source(1, saved: false)
        let complete = try input([a, link])
        let value = try origin(prepared(complete))
        XCTAssertEqual(try bytes(value.input.sources), try bytes(complete.sources))
        XCTAssertEqual(value.input.source(for: a.id)?.collectedAt, a.collectedAt)
        XCTAssertEqual(value.input.source(for: a.id)?.excerpt?.rawProviderPayload, a.excerpt?.rawProviderPayload)
        XCTAssertEqual(try bytes(try XCTUnwrap(value.input.source(for: a.id)).transferForInsertion()),
                       try bytes(a.transferForInsertion()))
    }

    func testEligibilityRemainsTheOriginalRequestAndPlanDecision() throws {
        let qualified = try source(), legacy = try source(1, qualified: false), link = try source(2, saved: false)
        let complete = try input([qualified, legacy, link])
        let value = try origin(focused(complete), .focusedCaptures)
        let plan = Plan(input: value.input)
        XCTAssertEqual(value.requestedIDs, [qualified.id, legacy.id])
        XCTAssertTrue(plan.canSelect(qualified.id))
        XCTAssertFalse(plan.canSelect(legacy.id))
        XCTAssertFalse(plan.canSelect(link.id))
        XCTAssertNoThrow(try Plan.Request(source: qualified))
        XCTAssertThrowsError(try Plan.Request(source: legacy))
        XCTAssertThrowsError(try Plan.Request(source: link))
        XCTAssertEqual(plan.input, complete)
    }

    func testOriginalSelectionAPIKeepsRequestedEligibleOrderWithoutStartingReview() throws {
        let a = try source(), legacy = try source(1, qualified: false), b = try source(2)
        let value = try origin(focused(input([b, legacy, a])), .focusedCaptures)
        let plan = Plan(input: value.input)
        for id in value.requestedIDs where plan.canSelect(id) {
            XCTAssertTrue(plan.toggle(plan.action(for: id)))
        }
        XCTAssertEqual(plan.selectedIDs, [b.id, a.id])
        XCTAssertEqual(plan.phase, .selecting)
        XCTAssertNil(plan.currentID)
        XCTAssertNil(plan.activeAttemptID)
        XCTAssertTrue(plan.outcomes.isEmpty)
        XCTAssertEqual(plan.input.sources.map(\.id), [b.id, legacy.id, a.id])
    }

    func testUnqualifiedSavedCurrentCaptureRemainsAnExplicitUnavailableRequest() throws {
        let legacy = try source(qualified: false)
        let value = try origin(prepared(input([legacy])))
        let plan = Plan(input: value.input)
        XCTAssertEqual(value.requestedIDs, [legacy.id])
        XCTAssertNotNil(legacy.capturedDocument)
        XCTAssertFalse(plan.canSelect(legacy.id))
        XCTAssertFalse(plan.toggle(plan.action(for: legacy.id)))
        XCTAssertTrue(plan.selectedIDs.isEmpty)
        XCTAssertEqual(plan.input.source(for: legacy.id)?.id, legacy.id)
    }

    func testAmbiguousOriginalCaptureIDsCannotCreateAValidStudyInput() throws {
        let a = try source()
        XCTAssertThrowsError(try input([a, a])) {
            XCTAssertEqual($0 as? PinkhaResearchTopicDocuments.Failure, .ambiguousCapture)
        }
        XCTAssertNil(Origin(state: State(), from: a.id, selection: .currentCapture))
    }

    func testAcceptedOriginIsImmutableAfterItsStudyStateIsRetired() throws {
        let complete = try input([source(), source(1, saved: false)])
        var state = try prepared(complete)
        let value = try origin(state)
        let originalBytes = try bytes(value.input.sources)
        state.discard()
        XCTAssertFalse(value.isCurrent(in: state))
        XCTAssertEqual(value.input, complete)
        XCTAssertEqual(try bytes(value.input.sources), originalBytes)
        XCTAssertNoThrow(try value.validate(complete))
        XCTAssertEqual(value.requestedIDs.count, 1)
    }
}
