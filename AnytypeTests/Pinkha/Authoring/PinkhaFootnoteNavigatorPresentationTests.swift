import Foundation
import XCTest
import PinkhaKit
@testable import Anytype

/// Exercises the actual production presentation state with original canonical
/// snapshots. This does not fabricate a mounted editor, writer or native ACK.
final class PinkhaFootnoteNavigatorPresentationTests: XCTestCase {
    typealias Core = PinkhaFootnoteNavigator
    typealias Presentation = PinkhaFootnoteNavigatorPresentation

    @MainActor
    func testNoActionBeforeAnActualCurrentReadCompletes() throws {
        let value = try fixture()
        var slot = Presentation()
        XCTAssertNil(slot.beginAction(try body(value)))
        XCTAssertFalse(slot.isFresh)
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertNil(slot.beginAction(try body(value)))
        XCTAssertTrue(slot.finishRead(read, snapshotID: value.id))
        XCTAssertNotNil(slot.beginAction(try body(value)))
    }

    @MainActor
    func testSupersededReadCannotReplaceTheCurrentSnapshot() throws {
        let old = try fixture(), current = try fixture()
        var slot = Presentation()
        let first = try XCTUnwrap(slot.beginRead())
        let second = try XCTUnwrap(slot.beginRead())
        XCTAssertFalse(slot.finishRead(first, snapshotID: old.id))
        XCTAssertTrue(slot.acceptsRead(second))
        XCTAssertTrue(slot.finishRead(second, snapshotID: current.id))
        XCTAssertEqual(slot.snapshotID, current.id)
        XCTAssertFalse(slot.finishRead(first, snapshotID: old.id))
    }

    @MainActor
    func testOldReadFailureCannotInvalidateANewerSuccessfulRead() throws {
        let value = try fixture()
        var slot = Presentation()
        let first = try XCTUnwrap(slot.beginRead())
        let second = try XCTUnwrap(slot.beginRead())
        XCTAssertTrue(slot.finishRead(second, snapshotID: value.id))
        XCTAssertFalse(slot.failRead(first))
        XCTAssertTrue(slot.isFresh)
        XCTAssertEqual(slot.snapshotID, value.id)
    }

    @MainActor
    func testFailedRefreshRetainsOldIdentityButDisablesNavigation() throws {
        let value = try fixture()
        var slot = try ready(value)
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertEqual(slot.snapshotID, value.id)
        XCTAssertFalse(slot.isFresh)
        XCTAssertTrue(slot.failRead(read))
        XCTAssertEqual(slot.snapshotID, value.id)
        XCTAssertNil(slot.beginAction(try body(value)))
    }

    @MainActor
    func testQueryChangeDoesNotCancelAnInFlightSameDocumentRead() throws {
        let value = try fixture()
        var slot = Presentation()
        let read = try XCTUnwrap(slot.beginRead())
        slot.selectionChanged()
        XCTAssertTrue(slot.acceptsRead(read))
        XCTAssertTrue(slot.finishRead(read, snapshotID: value.id))
        XCTAssertTrue(slot.isFresh)
    }

    @MainActor
    func testLatestQueryCanReconcileSelectionAfterARead() throws {
        let value = try fixture()
        var slot = Presentation()
        let read = try XCTUnwrap(slot.beginRead())
        var selection = Core.Selection(anchor: try XCTUnwrap(value.rows.first?.anchor))
        slot.selectionChanged()
        XCTAssertTrue(slot.finishRead(read, snapshotID: value.id))
        selection.reconcile(in: value.filteredRows(query: "לא נמצא"))
        XCTAssertNil(selection.anchor)
        XCTAssertTrue(slot.isFresh, "Filtering changes display, not the accepted native read.")
    }

    @MainActor
    func testSelectionChangeRetiresPreparedButUnhandedNavigation() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        slot.selectionChanged()
        XCTAssertFalse(slot.acceptsAction(action))
        XCTAssertFalse(slot.handOff(action))
        XCTAssertNil(slot.handoff)
        XCTAssertTrue(slot.isFresh)
    }

    @MainActor
    func testSelectionChangeInvalidatesAnEarlierAcceptedHandoff() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.handOff(action))
        slot.selectionChanged()
        XCTAssertFalse(slot.acceptsHandoff(action))
        XCTAssertNotNil(slot.beginAction(try body(value)))
    }

    @MainActor
    func testRefreshRetiresUnhandedActionAndRequiresAnotherRead() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertFalse(slot.handOff(action))
        XCTAssertNil(slot.beginAction(try body(value)))
        XCTAssertTrue(slot.finishRead(read, snapshotID: value.id))
    }

    @MainActor
    func testRefreshRetiresAnAcceptedHandoff() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.handOff(action))
        XCTAssertNotNil(slot.beginRead())
        XCTAssertFalse(slot.acceptsHandoff(action))
    }

    @MainActor
    func testOriginalSourcePublicationRetiresReadAndAction() throws {
        let value = try fixture()
        var reading = Presentation()
        let read = try XCTUnwrap(reading.beginRead())
        reading.sourceChanged()
        XCTAssertFalse(reading.finishRead(read, snapshotID: value.id))
        XCTAssertFalse(reading.isFresh)
        var acting = try ready(value)
        let action = try XCTUnwrap(acting.beginAction(body(value)))
        acting.sourceChanged()
        XCTAssertFalse(acting.handOff(action))
        XCTAssertNil(acting.beginAction(try body(value)))
    }

    @MainActor
    func testOriginalSourcePublicationRetiresAcceptedHandoff() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.handOff(action))
        slot.sourceChanged()
        XCTAssertFalse(slot.acceptsHandoff(action))
        XCTAssertFalse(slot.isFresh)
    }

    @MainActor
    func testDuplicateTapCannotCreateASecondPreparingAction() throws {
        let value = try fixture()
        var slot = try ready(value)
        let first = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertNil(slot.beginAction(try body(value)))
        XCTAssertTrue(slot.acceptsAction(first))
    }

    @MainActor
    func testDifferentSessionCannotClaimOrFailAnAction() throws {
        let value = try fixture()
        var slot = try ready(value)
        let actual = try XCTUnwrap(slot.beginAction(body(value)))
        let foreign = Presentation.Action(sessionID: UUID(), id: actual.id, request: actual.request)
        XCTAssertFalse(slot.acceptsAction(foreign))
        XCTAssertFalse(slot.handOff(foreign))
        XCTAssertFalse(slot.failAction(foreign))
        XCTAssertTrue(slot.acceptsAction(actual))
    }

    @MainActor
    func testSameActionIDDoesNotSubstituteAnotherBody() throws {
        let value = try fixture(twoBodies: true)
        var slot = try ready(value)
        let request = try body(value)
        let actual = try XCTUnwrap(slot.beginAction(request))
        let anchor = try XCTUnwrap(value.rows.first?.anchor)
        let other = try value.request(anchor: anchor, destination: .body, bodyBlockID: "second",
                                      id: request.id)
        let substituted = Presentation.Action(sessionID: actual.sessionID, id: actual.id, request: other)
        XCTAssertNotEqual(actual, substituted)
        XCTAssertFalse(slot.handOff(substituted))
        XCTAssertTrue(slot.handOff(actual))
    }

    @MainActor
    func testSameActionIDDoesNotSubstituteReferenceForBody() throws {
        let value = try fixture()
        var slot = try ready(value)
        let request = try body(value)
        let actual = try XCTUnwrap(slot.beginAction(request))
        let other = try value.request(anchor: request.anchor, destination: .reference, id: request.id)
        XCTAssertFalse(slot.handOff(.init(sessionID: actual.sessionID, id: actual.id, request: other)))
        XCTAssertTrue(slot.acceptsAction(actual))
    }

    @MainActor
    func testOnlyTheMatchingAcceptedHandoffSurvivesItsOwnDisappearance() throws {
        let value = try fixture()
        var slot = try ready(value)
        let actual = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.handOff(actual))
        XCTAssertTrue(slot.disappear(sessionID: slot.id))
        XCTAssertTrue(slot.isRetired)
        XCTAssertTrue(slot.acceptsHandoff(actual))
        XCTAssertFalse(slot.acceptsHandoff(.init(sessionID: actual.sessionID, id: UUID(), request: actual.request)))
        XCTAssertNil(slot.beginRead())
        XCTAssertNil(slot.beginAction(try body(value)))
    }

    @MainActor
    func testAHiddenOrDisappearingViewCannotUpgradeAnUnhandedAction() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.disappear(sessionID: slot.id))
        XCTAssertFalse(slot.handOff(action))
        XCTAssertFalse(slot.acceptsHandoff(action))
    }

    @MainActor
    func testWrongSessionDisappearanceCannotRetireTheCurrentOne() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertFalse(slot.disappear(sessionID: UUID()))
        XCTAssertFalse(slot.isRetired)
        XCTAssertTrue(slot.acceptsAction(action))
    }

    @MainActor
    func testDuplicateDisappearanceCannotCreateNewAuthority() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.handOff(action))
        let id = slot.id
        XCTAssertTrue(slot.disappear(sessionID: id))
        XCTAssertFalse(slot.disappear(sessionID: id))
        XCTAssertTrue(slot.acceptsHandoff(action))
        slot.close()
        XCTAssertFalse(slot.acceptsHandoff(action))
    }

    @MainActor
    func testExplicitCloseRetiresEvenAnAcceptedHandoff() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.handOff(action))
        slot.close()
        XCTAssertTrue(slot.isRetired)
        XCTAssertFalse(slot.acceptsHandoff(action))
        XCTAssertFalse(slot.isFresh)
        XCTAssertNil(slot.beginRead())
    }

    @MainActor
    func testClosePreventsDelayedReadCompletionAndFailureFromRevivingSession() throws {
        let value = try fixture()
        var slot = Presentation()
        let read = try XCTUnwrap(slot.beginRead())
        slot.close()
        XCTAssertFalse(slot.finishRead(read, snapshotID: value.id))
        XCTAssertFalse(slot.failRead(read))
        XCTAssertFalse(slot.isFresh)
        XCTAssertNil(slot.snapshotID)
    }

    @MainActor
    func testLateFailureFromOldActionCannotRetireANewerOne() throws {
        let value = try fixture()
        var slot = try ready(value)
        let old = try XCTUnwrap(slot.beginAction(body(value)))
        slot.selectionChanged()
        let current = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertFalse(slot.failAction(old))
        XCTAssertTrue(slot.acceptsAction(current))
        XCTAssertTrue(slot.handOff(current))
        XCTAssertFalse(slot.failAction(old))
        XCTAssertTrue(slot.acceptsHandoff(current))
    }

    @MainActor
    func testMatchingActionFailureReleasesOnlyItsOwnSlot() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.failAction(action))
        XCTAssertTrue(slot.isFresh)
        XCTAssertNotNil(slot.beginAction(try body(value)))
    }

    @MainActor
    func testAnOldSnapshotRequestCannotReviveAfterAnEqualNewRead() throws {
        let first = try fixture(), second = try fixture()
        var slot = try ready(first)
        let old = try body(first)
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertTrue(slot.finishRead(read, snapshotID: second.id))
        XCTAssertNil(slot.beginAction(old), "Equal document data does not resurrect an old UI request.")
        XCTAssertNotNil(slot.beginAction(try body(second)))
    }

    @MainActor
    func testIssueBodyUsesActualCanonicalInputWhileReferenceRemainsRefused() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let value = try Core(snapshot: .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he",
            blocks: [.init(id: "body", text: try .init(text: "שמור"), footnoteAnchor: anchor)]))
        var slot = try ready(value)
        XCTAssertEqual(value.rows.first?.issue, .missingAnchor)
        XCTAssertThrowsError(try value.request(anchor: anchor, destination: .reference))
        let request = try value.request(anchor: anchor, destination: .body)
        XCTAssertNotNil(slot.beginAction(request))
        XCTAssertNil(value.rows.first?.number)
    }

    @MainActor
    func testFullRequestEqualityKeepsCanonicallyEquivalentOriginalBodyBytesDistinct() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let snapshotID = UUID(), requestID = UUID()
        func request(_ body: String) throws -> Core.Request {
            let value = try Core(snapshot: .init(spaceID: "space", objectID: "document", title: "", localeIdentifier: "he",
                blocks: [.init(id: "body", text: try .init(text: body), footnoteAnchor: anchor)]), id: snapshotID)
            return try value.request(anchor: anchor, destination: .body, id: requestID)
        }
        let first = try request("\u{fb2a}"), second = try request("\u{05e9}\u{05c1}")
        XCTAssertEqual(first.id, second.id)
        XCTAssertEqual(first.snapshotID, second.snapshotID)
        XCTAssertNotEqual(first, second)
    }

    @MainActor
    func testAFailedSourcePreparationRequiresANewReadBeforeRetry() throws {
        let value = try fixture()
        var slot = try ready(value)
        let action = try XCTUnwrap(slot.beginAction(body(value)))
        XCTAssertTrue(slot.failAction(action))
        slot.sourceChanged()
        XCTAssertNil(slot.beginAction(try body(value)))
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertTrue(slot.finishRead(read, snapshotID: value.id))
        XCTAssertNotNil(slot.beginAction(try body(value)))
    }

    @MainActor
    private func ready(_ value: Core) throws -> Presentation {
        var slot = Presentation()
        let read = try XCTUnwrap(slot.beginRead())
        XCTAssertTrue(slot.finishRead(read, snapshotID: value.id))
        return slot
    }

    @MainActor
    private func body(_ value: Core) throws -> Core.Request {
        try value.request(anchor: XCTUnwrap(value.rows.first?.anchor), destination: .body)
    }

    @MainActor
    private func fixture(twoBodies: Bool = false) throws -> Core {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document",
            id: UUID(uuid: (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1)))
        var blocks: [PinkhaAuthoringBlock] = [
            .init(id: "reference", text: try .init(text: "מקור", marks: [
                .init(anchor: anchor, range: NSRange(location: 0, length: 4))
            ])),
            .init(id: "body", text: try .init(text: "גוף מלא 📖"), footnoteAnchor: anchor)
        ]
        if twoBodies { blocks.append(.init(id: "second", text: try .init(text: "גוף שני"), footnoteAnchor: anchor)) }
        return try .init(snapshot: .init(spaceID: "space", objectID: "document",
            title: "", localeIdentifier: "he", blocks: blocks))
    }
}
