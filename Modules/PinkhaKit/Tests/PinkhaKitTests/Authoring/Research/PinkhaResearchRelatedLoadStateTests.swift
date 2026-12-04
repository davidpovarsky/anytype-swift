import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchRelatedLoadStateTests: XCTestCase {
    private typealias State = PinkhaResearchRelatedLoadState
    private let capture = UUID(uuidString: "00000000-0000-0000-0000-000000000051")!

    func testSameSourceRefreshKeepsOriginalRecordsAndCoverageUntilCompletion() throws {
        var state = State()
        let identity = key()
        let accepted = snapshot(id: "accepted", coverage: .indexedTargetsOnly,
            limitations: [.indexFreshnessUnverified, .staleCandidates, .resultLimitReached])
        let first = state.begin(for: identity)
        XCTAssertTrue(try state.complete(accepted, for: first))
        let refresh = state.begin(for: identity)
        XCTAssertTrue(state.isLoading)
        XCTAssertEqual(state.snapshot, accepted)
        XCTAssertEqual(state.snapshot?.documents.first?.blockID, "native-block")
        XCTAssertEqual(state.snapshot?.documents.first?.sourceReference, "Genesis 1:26")
        XCTAssertEqual(state.snapshot?.documents.first?.updatedAt, Date(timeIntervalSince1970: 123))
        XCTAssertNil(state.error)
        let empty = TorahRelatedDocumentsSnapshot(documents: [], coverage: .spaceWide)
        XCTAssertTrue(try state.complete(empty, for: refresh))
        XCTAssertEqual(state.snapshot, empty)
        XCTAssertFalse(state.isLoading)
        XCTAssertNil(state.error)
    }

    func testByteDistinctNativeIdentitiesAndChangedSelectionNeverSharePreviousRows() throws {
        let composed = "\u{00E9}"
        let decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed, "Swift String equality alone is insufficient for native identity")
        let base = key(space: composed, object: composed, reference: composed)
        let differentSpace = key(space: decomposed, object: composed, reference: composed)
        let differentObject = key(space: composed, object: decomposed, reference: composed)
        let differentSelection = key(space: composed, object: composed, reference: decomposed)
        let differentProvider = key(space: composed, object: composed, reference: composed, provider: "other")
        let differentCapture = key(space: composed, object: composed, reference: composed,
            capture: UUID(uuidString: "00000000-0000-0000-0000-000000000052")!)
        XCTAssertEqual(Set([base, differentSpace, differentObject, differentSelection,
                            differentProvider, differentCapture]).count, 6)

        var state = State()
        let accepted = snapshot(space: composed)
        let initial = state.begin(for: base)
        XCTAssertTrue(try state.complete(accepted, for: initial))
        let obsolete = state.begin(for: base)
        let current = state.begin(for: differentSelection)
        XCTAssertNil(state.snapshot, "The same capture UUID cannot retain a different canonical selection")
        XCTAssertFalse(try state.complete(accepted, for: obsolete))
        XCTAssertTrue(state.isLoading)
        XCTAssertTrue(try state.complete(accepted, for: current))
        XCTAssertEqual(state.identity, differentSelection)
        XCTAssertEqual(state.snapshot, accepted)
    }

    func testAccessInvalidationRetiresInFlightResultsAndCannotEraseANewRead() throws {
        for failure in [TorahRelatedDocumentsAccessError.denied, .invalidated] {
            var state = State()
            let identity = key()
            let accepted = snapshot()
            let initial = state.begin(for: identity)
            XCTAssertTrue(try state.complete(accepted, for: initial))
            let obsolete = state.begin(for: identity)
            state.discard(for: identity, error: failure)
            XCTAssertNil(state.snapshot)
            XCTAssertFalse(state.isLoading)
            XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError, failure)
            XCTAssertFalse(try state.complete(accepted, for: obsolete))
            state.cancel(obsolete)
            XCTAssertEqual(state.error as? TorahRelatedDocumentsAccessError, failure)

            let current = state.begin(for: identity)
            let updated = snapshot(id: "new")
            XCTAssertTrue(try state.complete(updated, for: current))
            state.fail(URLError(.timedOut), for: obsolete)
            XCTAssertFalse(try state.complete(accepted, for: obsolete))
            XCTAssertEqual(state.snapshot, updated)
            XCTAssertNil(state.error)
        }
    }

    func testEveryFailedOrCancelledReadDiscardsPreviousRowsWithoutAssumingPermission() throws {
        enum UnknownNativeFailure: Error { case unknown }
        let failures: [Error] = [UnknownNativeFailure.unknown, URLError(.notConnectedToInternet),
                                TorahRelatedDocumentsAccessError.denied,
                                TorahRelatedDocumentsAccessError.invalidated]
        for failure in failures {
            var state = State()
            let identity = key()
            let initial = state.begin(for: identity)
            XCTAssertTrue(try state.complete(snapshot(), for: initial))
            let refresh = state.begin(for: identity)
            state.fail(failure, for: refresh)
            XCTAssertNil(state.snapshot)
            XCTAssertNotNil(state.error)
            XCTAssertFalse(state.isLoading)
            XCTAssertFalse(try state.complete(snapshot(), for: refresh))
        }
        var state = State()
        let identity = key()
        let initial = state.begin(for: identity)
        XCTAssertTrue(try state.complete(snapshot(), for: initial))
        let cancelled = state.begin(for: identity)
        state.cancel(cancelled)
        XCTAssertNil(state.snapshot)
        XCTAssertNil(state.error)
        XCTAssertFalse(state.isLoading)
        XCTAssertFalse(try state.complete(snapshot(), for: cancelled))
        let retry = state.begin(for: identity)
        XCTAssertTrue(try state.complete(snapshot(id: "retry"), for: retry))
        XCTAssertEqual(state.snapshot?.documents.first?.id, "retry")
    }

    func testExactSpaceAndResolvedIdentityAreRequiredEvenForEmptyResults() throws {
        var state = State()
        let composed = "\u{00E9}"
        let decomposed = "e\u{0301}"
        let request = state.begin(for: key(space: composed))
        XCTAssertThrowsError(try state.complete(snapshot(space: decomposed), for: request)) { error in
            if case .invalidScope? = error as? PinkhaResearchError {} else { XCTFail("\(error)") }
        }
        XCTAssertNil(state.snapshot)
        XCTAssertFalse(state.isLoading)
        let missingSelection = State.Identity(spaceID: "space", objectID: "object", captureID: capture,
                                               selection: nil)
        let noSpace = key(space: "")
        let empty = TorahRelatedDocumentsSnapshot(documents: [], coverage: .spaceWide)
        for identity in [missingSelection, noSpace] {
            let invalid = state.begin(for: identity)
            XCTAssertThrowsError(try state.complete(empty, for: invalid))
            XCTAssertNil(state.snapshot)
        }
        let current = state.begin(for: key())
        state.discard()
        XCTAssertNil(state.identity)
        XCTAssertFalse(try state.complete(snapshot(), for: current))
        XCTAssertNil(state.snapshot)
    }

    private func key(space: String = "space", object: String = "object", reference: String = "Genesis 1:26",
                     provider: String = "sefaria", capture: UUID? = nil) -> State.Identity {
        .init(spaceID: space, objectID: object, captureID: capture ?? self.capture,
              selection: .init(providerID: provider, canonicalRef: reference))
    }

    private func snapshot(id: String = "linked", space: String = "space",
                          coverage: TorahRelatedDocumentsCoverage = .currentDocumentOnly,
                          limitations: [TorahRelatedDocumentsLimitation] = [.blockAssociationsNotIndexed])
        -> TorahRelatedDocumentsSnapshot {
        .init(documents: [.init(id: id, spaceID: space, objectID: "native-related-object",
            title: "מסמך מקור", snippet: "הקשר מקורי", sourceReference: "Genesis 1:26",
            blockID: "native-block", typeID: "native-type", iconEmoji: "📖",
            updatedAt: Date(timeIntervalSince1970: 123), canUnlink: false)],
            coverage: coverage, limitations: limitations)
    }
}
