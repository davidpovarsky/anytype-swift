import Foundation
import XCTest
import Combine
import Services
@testable import Anytype

/// App-host component cases for the ORIGINAL Quick Capture coordinator.
/// Controlled completions use the unchanged service/document protocols and the
/// repository's MockBaseDocument. They do not establish native RPC atomicity,
/// cancellation, rendered dialog behavior or runtime acceptance.
/// Keep the original six fixtures and the space-conflict fixture unchanged.
@MainActor
final class QuickCaptureDraftActionLifetimeTests: XCTestCase {
    func testReviewedClearUsesExactSourceBytesAndReopensThroughOriginalService() async throws {
        try await withFixture { fixture in
            let source = "מקור e\u{0301} 😀"
            let objectId = "טיוטה e\u{0301} <&>"
            try await fixture.open(source, objectId: objectId)
            let review = try fixture.review()
            let attempt = try fixture.clear(review)
            let clear = try await fixture.waitForRequest(.clear)
            XCTAssertEqual(Array(try XCTUnwrap(clear.objectId).utf8), Array(objectId.utf8))
            XCTAssertEqual(Array(clear.spaceId.utf8), Array(source.utf8))
            XCTAssertEqual(fixture.model.editorData?.objectId, objectId)
            try fixture.service.completeClear(clear.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clear.index)
            XCTAssertEqual(Array(reopen.spaceId.utf8), Array(source.utf8))
            XCTAssertNil(fixture.model.editorData)
            try fixture.service.completeObtain(reopen.index, objectId: "new-\(objectId)")
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(Array(try XCTUnwrap(fixture.model.editorData?.objectId).utf8), Array("new-\(objectId)".utf8))
            XCTAssertEqual(fixture.service.acknowledgedClearIds, [objectId])
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testReviewLocksEditingAndSpaceSelectionUntilExplicitCancel() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            XCTAssertTrue(fixture.model.showClearDraftConfirmation)
            XCTAssertTrue(fixture.model.isInteractionLocked)
            fixture.model.onTapSpaceChip()
            XCTAssertFalse(fixture.model.showSpacePicker)
            fixture.model.onSelectSpace(fixture.space("replacement"))
            XCTAssertTrue(fixture.service.requests(of: .inspect).isEmpty)
            fixture.model.onCancelClearDraft(review)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            XCTAssertFalse(fixture.model.showClearDraftConfirmation)
            XCTAssertNil(fixture.model.pendingClearDraftConfirmation)
        }
    }

    func testAdmissionConsumesReviewBeforeSchedulingAndRejectsReplay() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            let attempt = try fixture.clear(review)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.pendingClearDraftConfirmation)
            XCTAssertFalse(fixture.model.showClearDraftConfirmation)
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            fixture.model.onConfirmClearDraft()
            try await fixture.completeClearAndReopen(attempt)
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testExplicitCancelRetiresOnlyItsReview() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            fixture.model.onCancelClearDraft(review)
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertNil(fixture.model.pendingClearDraftConfirmation)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testOldCancelCannotRetireANewerReviewOfTheSameDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let oldReview = try fixture.review()
            fixture.model.onClearDraftPresentationDismissed()
            let newReview = try fixture.review()
            fixture.model.onCancelClearDraft(oldReview)
            XCTAssertTrue(fixture.model.showClearDraftConfirmation)
            XCTAssertNil(fixture.model.onConfirmClearDraft(oldReview))
            let attempt = try fixture.clear(newReview)
            try await fixture.completeClearAndReopen(attempt)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testBindingClosureBeforeOrAfterActionDoesNotLoseTheSelectedReview() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            // SwiftUI closes this binding for an action as well as dismissal.
            // This case is not a claim about outside-tap cancellation semantics.
            fixture.model.onClearDraftPresentationDismissed()
            XCTAssertFalse(fixture.model.showClearDraftConfirmation)
            let attempt = try fixture.clear(review)
            fixture.model.onClearDraftPresentationDismissed()
            try await fixture.completeClearAndReopen(attempt)
            XCTAssertNil(fixture.model.pendingClearDraftConfirmation)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testReviewCannotDeleteAReplacementDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            try await fixture.open("replacement")
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testReopeningSameIdsAndSameDocumentInstanceStillRetiresOldGeneration() async throws {
        try await withFixture { fixture in
            fixture.documents.reuseOpenedDocument = true
            try await fixture.open("source")
            let firstDocument = try XCTUnwrap(fixture.documents.lastDocument)
            let review = try fixture.review()
            try await fixture.open("source")
            XCTAssertTrue(firstDocument === fixture.documents.lastDocument)
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testCanonicalEquivalentObjectIdBytesCannotRetargetAReview() async throws {
        try await withFixture { fixture in
            let reviewed = "draft-e\u{0301}"
            let replacement = "draft-\u{00e9}"
            XCTAssertEqual(reviewed, replacement)
            XCTAssertNotEqual(Array(reviewed.utf8), Array(replacement.utf8))
            try await fixture.open("source", objectId: reviewed)
            let review = try fixture.review()
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            document.mockObjectId = replacement
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testCanonicalEquivalentSpaceIdBytesCannotRetargetAReview() async throws {
        try await withFixture { fixture in
            let reviewed = "space-e\u{0301}"
            let replacement = "space-\u{00e9}"
            XCTAssertEqual(reviewed, replacement)
            XCTAssertNotEqual(Array(reviewed.utf8), Array(replacement.utf8))
            try await fixture.open(reviewed)
            let review = try fixture.review()
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            document.mockSpaceId = replacement
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testChangedSelectedSpaceCannotRedirectClearOrItsReopen() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            fixture.model.spaceView = fixture.space("replacement")
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
        }
    }

    func testPreCancelledCallerCannotAdmitTheReviewedClear() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            let caller = fixture.run {
                XCTAssertTrue(Task.isCancelled)
                XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            }
            fixture.cancel(caller)
            try await fixture.waitForAttempt(caller)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testCancellationBeforeOwnedTaskStartsDoesNotEnterTheService() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            fixture.cancel(attempt)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testFailedClearPreservesTheEditorAndAllowsANewExplicitReview() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.failClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.service.acknowledgedClearIds.isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)

            let retry = try fixture.clear(try fixture.review())
            try await fixture.completeClearAndReopen(retry, after: clear.index)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 2)
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-source"])
        }
    }

    func testCancelledClearWithoutPositiveAckPreservesTheEditorWithoutErrorToast() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.failClear(clear.index, error: CancellationError())
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.service.acknowledgedClearIds.isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
        }
    }

    func testPositiveClearAckAfterCancellationRemovesDeletedEditorAndOffersRetry() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            fixture.cancel(attempt)
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[clear.index], true)
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-source"])
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testFailedReopenUsesOriginalRetryEntryWithoutClearingAgain() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.completeClear(clear.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clear.index)
            XCTAssertNil(fixture.model.editorData)
            try fixture.service.failObtain(reopen.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNotNil(fixture.model.toastBarData)

            let retry = fixture.run { await fixture.model.onAppear() }
            let retryObtain = try await fixture.waitForRequest(.obtain, after: reopen.index)
            XCTAssertEqual(retryObtain.spaceId, "source")
            try fixture.service.completeObtain(retryObtain.index, objectId: "fresh-after-retry")
            try await fixture.waitForAttempt(retry)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-after-retry")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-source"])
        }
    }

    func testCancelledReopenCannotPublishEvenACompletedFreshLookup() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.completeClear(clear.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clear.index)
            fixture.cancel(attempt)
            try fixture.service.completeObtain(reopen.index, objectId: "late-fresh-source")
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[reopen.index], true)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source"])
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testCancellationErrorDuringReopenExposesRetryWithoutFailureToast() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.completeClear(clear.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clear.index)
            try fixture.service.failObtain(reopen.index, error: CancellationError())
            try await fixture.waitForAttempt(attempt)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testLatePositiveClearAckCannotResetOrReopenAReplacementDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try await fixture.open("replacement")
            let obtainsBeforeAck = fixture.service.requests(of: .obtain).count
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[clear.index], true)
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-source"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, obtainsBeforeAck)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testLateClearFailureCannotPublishAnErrorIntoAReplacementDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try await fixture.open("replacement")
            try fixture.service.failClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertTrue(fixture.service.acknowledgedClearIds.isEmpty)
        }
    }

    func testDismissalDrainsAnAdmittedClearAndDoesNotReopenAfterItsAck() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertFalse(fixture.isFinished(dismissal))
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.cancelledOnReturn[clear.index], true)
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-source"])
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertTrue(fixture.model.isInteractionLocked)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testDismissalDrainsPendingReopenAndSuppressesItsPublication() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.completeClear(clear.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clear.index)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertFalse(fixture.isFinished(dismissal))
            try fixture.service.completeObtain(reopen.index, objectId: "late-after-dismissal")
            try await fixture.waitForAttempt(attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source"])
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testCoordinatorDismissalRetiresAStillUnselectedReview() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(dismissal)
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertNil(fixture.model.pendingClearDraftConfirmation)
            XCTAssertFalse(fixture.model.showClearDraftConfirmation)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testOriginalNoArgumentEntryCapturesSourceAndAdmitsOnceSynchronously() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = fixture.confirmDirectly()
            XCTAssertTrue(fixture.model.isProcessing)
            let duplicate = fixture.confirmDirectly()
            try await fixture.waitForAttempt(duplicate)
            try await fixture.completeClearAndReopen(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-source")
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testOriginalNoArgumentEntryUsesThePendingReviewWithoutRetargeting() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            _ = try fixture.review()
            fixture.model.spaceView = fixture.space("replacement")
            let attempt = fixture.confirmDirectly()
            try await fixture.waitForAttempt(attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testPendingSpaceReviewPreventsDirectClearAdmission() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.model.pendingSpaceSwitch = fixture.space("replacement")
            let attempt = fixture.confirmDirectly()
            try await fixture.waitForAttempt(attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
        }
    }

    func testLateReopenFailureCannotReplaceNewDraftWithRetryOrError() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(try fixture.review())
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.completeClear(clear.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clear.index)
            try await fixture.open("replacement")
            try fixture.service.failObtain(reopen.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    private func withFixture(
        _ body: @MainActor (CaptureDraftActionFixture) async throws -> Void
    ) async throws {
        let fixture = CaptureDraftActionFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original clear fixture did not drain: \(error)") }
            throw error
        }
    }
}

private enum CaptureDraftActionFixtureError: Error {
    case timeout
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
    case unexpectedServiceMethod
}

/// The original no-argument API returns Void. Its owned Task inherits this
/// lifetime value, allowing the fixture to drain it without a production hook.
private enum CaptureDraftActionTaskScope {
    @TaskLocal static var lifetime: CaptureDraftActionLifetime?
}

private final class CaptureDraftActionLifetime: Sendable {
    private let completion: CaptureDraftActionCompletion
    init(_ completion: CaptureDraftActionCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class CaptureDraftActionCompletion: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    var isFinished: Bool {
        lock.lock()
        defer { lock.unlock() }
        return finished
    }
    func finish() {
        lock.lock()
        defer { lock.unlock() }
        finished = true
    }
}

@MainActor
private final class CaptureDraftActionFixture {
    struct Attempt {
        let task: Task<Void, Never>?
        let completion: CaptureDraftActionCompletion
    }

    let service: CaptureDraftActionService
    let documents: CaptureDraftActionDocuments
    let model: QuickCaptureCoordinatorViewModel
    private var attempts: [Attempt] = []
    private var closing = false
    private var closed = false
    private(set) var dismissalEntered = false

    init() {
        let service = CaptureDraftActionService()
        let documents = CaptureDraftActionDocuments()
        self.service = service
        self.documents = documents
        Container.shared.manager.push()
        Container.shared.quickCaptureService.register { service }
        Container.shared.openedDocumentProvider.register { documents }
        Container.shared.participantSpacesStorage.register { CaptureDraftActionSpaces() }
        Container.shared.spaceRecencyStorage.register { CaptureDraftActionRecency() }
        Container.shared.quickCaptureTypeSuggestionService.register { CaptureDraftActionSuggestions() }
        model = QuickCaptureCoordinatorViewModel { _ in
            XCTFail("Clearing a draft must not publish a captured object")
        }
    }

    func space(_ id: String) -> SpaceView {
        .mock(id: id, accountStatus: .spaceActive, localStatus: .ok)
    }

    func open(_ id: String, objectId: String? = nil) async throws {
        let previous = service.lastRequestIndex
        let opening = run { [model] in await model.openDraft(spaceId: id) }
        let request = try await waitForRequest(.obtain, after: previous, spaceId: id)
        try service.completeObtain(request.index, objectId: objectId ?? "draft-\(id)")
        try await waitForAttempt(opening)
        XCTAssertEqual(Array(try XCTUnwrap(model.editorData?.spaceId).utf8), Array(id.utf8))
        model.spaceView = space(id)
        model.onUserInput()
    }

    func review() throws -> QuickCaptureClearDraftConfirmation {
        model.onTapClearDraft()
        return try XCTUnwrap(model.pendingClearDraftConfirmation)
    }

    func clear(_ review: QuickCaptureClearDraftConfirmation) throws -> Int {
        track(try XCTUnwrap(model.onConfirmClearDraft(review)))
    }

    func confirmDirectly() -> Int {
        let completion = CaptureDraftActionCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: nil, completion: completion))
        CaptureDraftActionTaskScope.$lifetime.withValue(CaptureDraftActionLifetime(completion)) {
            model.onConfirmClearDraft()
        }
        return index
    }

    func run(_ body: @escaping @MainActor () async -> Void) -> Int {
        track(Task { await body() })
    }

    private func track(_ task: Task<Void, Never>) -> Int {
        let completion = CaptureDraftActionCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: task, completion: completion))
        Task {
            await task.value
            completion.finish()
        }
        return index
    }

    func dismiss() -> Int {
        run { [self] in
            dismissalEntered = true
            await model.onDismiss()
        }
    }

    func cancel(_ index: Int) { attempts[index].task?.cancel() }
    func isFinished(_ index: Int) -> Bool { attempts[index].completion.isFinished }

    func waitUntil(_ condition: @MainActor () -> Bool) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !condition() {
            guard clock.now < deadline else { throw CaptureDraftActionFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil { self.isFinished(index) }
    }

    func waitForRequest(
        _ kind: CaptureDraftActionService.Kind,
        after index: Int = -1,
        spaceId: String? = nil
    ) async throws -> CaptureDraftActionService.Request {
        try await waitUntil {
            self.service.requests(of: kind).contains {
                $0.index > index && (spaceId == nil || $0.spaceId == spaceId)
            }
        }
        return try XCTUnwrap(service.requests(of: kind).last {
            $0.index > index && (spaceId == nil || $0.spaceId == spaceId)
        })
    }

    func completeClearAndReopen(_ attempt: Int, after index: Int = -1) async throws {
        let clear = try await waitForRequest(.clear, after: index)
        try service.completeClear(clear.index)
        let reopen = try await waitForRequest(.obtain, after: clear.index)
        try service.completeObtain(reopen.index, objectId: "fresh-\(reopen.spaceId)")
        try await waitForAttempt(attempt)
    }

    func close() async throws {
        guard !closed else { return }
        if !closing {
            closing = true
            _ = dismiss()
            for attempt in attempts { attempt.task?.cancel() }
            service.retire()
        }
        // Resume all controlled protocol suspensions before draining every
        // owned attempt. Restore Factory only after those owners finish.
        for index in attempts.indices { try await waitForAttempt(index) }
        XCTAssertEqual(service.pendingCount, 0)
        Container.shared.manager.pop()
        closed = true
    }
}

/// Holds the existing clear/obtain calls to order original consumer boundaries.
/// Completion after cancellation represents an already admitted original RPC;
/// it does not simulate native storage, implement a provider or prove rollback.
@MainActor
private final class CaptureDraftActionService: QuickCaptureServiceProtocol {
    enum Kind: Equatable { case obtain, inspect, clear, cleanup }
    struct Request {
        let index: Int
        let kind: Kind
        let spaceId: String
        let objectId: String?
    }

    private(set) var acknowledgedClearIds: [String] = []
    private(set) var cancelledOnReturn: [Int: Bool] = [:]
    private var recordedRequests: [Request] = []
    private var obtainWaiters: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var clearWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var retired = false

    nonisolated func lastCaptureSpaceId() -> String? { "source" }
    func discoverDrafts() async throws -> QuickCaptureDraftDiscovery {
        .init(drafts: [], isComplete: true)
    }

    var lastRequestIndex: Int { recordedRequests.last?.index ?? -1 }

    func requests(of kind: Kind) -> [Request] {
        recordedRequests.filter { $0.kind == kind }
    }

    private func record(_ kind: Kind, spaceId: String, objectId: String? = nil) throws -> Int {
        guard !retired else { throw CancellationError() }
        let index = recordedRequests.count
        recordedRequests.append(Request(index: index, kind: kind, spaceId: spaceId, objectId: objectId))
        return index
    }

    nonisolated static func details(spaceId: String, objectId: String) -> ObjectDetails {
        ObjectDetails(id: objectId, values: [
            "spaceId": spaceId.protobufValue,
            "name": "טיוטה e\u{0301} 😀".protobufValue
        ])
    }

    func obtainDraft(spaceId: String) async throws -> ObjectDetails {
        let index = try record(.obtain, spaceId: spaceId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { obtainWaiters[index] = $0 }
    }

    func hasDraftWithContent(spaceId: String) async throws -> Bool {
        _ = try record(.inspect, spaceId: spaceId)
        return true
    }

    func clearDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.clear, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        try await withCheckedThrowingContinuation { clearWaiters[index] = $0 }
        acknowledgedClearIds.append(objectId)
    }

    func deleteDraftIfEmpty(objectId: String, spaceId: String) async throws -> Bool {
        _ = try record(.cleanup, spaceId: spaceId, objectId: objectId)
        return false
    }

    func commitDraft(objectId: String, spaceId: String) async throws {
        throw CaptureDraftActionFixtureError.unexpectedServiceMethod
    }

    func moveDraft(objectId: String, from sourceSpaceId: String, to targetSpaceId: String) async throws -> ObjectDetails {
        throw CaptureDraftActionFixtureError.unexpectedServiceMethod
    }

    func completeObtain(_ index: Int, objectId: String) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureDraftActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: Self.details(spaceId: recordedRequests[index].spaceId, objectId: objectId))
    }

    func failObtain(_ index: Int, error: Error = CaptureDraftActionFixtureError.originalServiceFailure) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureDraftActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: error)
    }

    func completeClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureDraftActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failClear(_ index: Int, error: Error = CaptureDraftActionFixtureError.originalServiceFailure) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureDraftActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: error)
    }

    var pendingCount: Int { obtainWaiters.count + clearWaiters.count }

    func retire() {
        retired = true
        let obtains = Array(obtainWaiters.values)
        let clears = Array(clearWaiters.values)
        obtainWaiters.removeAll()
        clearWaiters.removeAll()
        for waiter in obtains { waiter.resume(throwing: CancellationError()) }
        for waiter in clears { waiter.resume(throwing: CancellationError()) }
    }
}

private final class CaptureDraftActionDocuments: OpenedDocumentsProviderProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var shouldReuse = false
    private var documents: [MockBaseDocument] = []

    var reuseOpenedDocument: Bool {
        get {
            lock.lock()
            defer { lock.unlock() }
            return shouldReuse
        }
        set {
            lock.lock()
            defer { lock.unlock() }
            shouldReuse = newValue
        }
    }

    var lastDocument: MockBaseDocument? {
        lock.lock()
        defer { lock.unlock() }
        return documents.last
    }

    var openedObjectIds: [String] {
        lock.lock()
        defer { lock.unlock() }
        return documents.map(\.objectId)
    }

    func document(objectId: String, spaceId: String, mode: DocumentMode) -> any BaseDocumentProtocol {
        lock.lock()
        defer { lock.unlock() }
        if shouldReuse, let existing = documents.last(where: {
            $0.objectId.utf8.elementsEqual(objectId.utf8) && $0.spaceId.utf8.elementsEqual(spaceId.utf8)
        }) {
            documents.append(existing)
            return existing
        }
        let document = MockBaseDocument(
            objectId: objectId,
            details: CaptureDraftActionService.details(spaceId: spaceId, objectId: objectId)
        )
        document.mockSpaceId = spaceId
        documents.append(document)
        return document
    }

    func setDocument(objectId: String, spaceId: String, mode: DocumentMode) -> any SetDocumentProtocol {
        fatalError("Quick Capture must not open a set document")
    }
}

/// A finite original participant snapshot for the actual onAppear retry path.
private final class CaptureDraftActionSpaces: ParticipantSpacesStorageProtocol, Sendable {
    var allParticipantSpaces: [ParticipantSpaceViewData] {
        ["source", "replacement"].map { id in
            ParticipantSpaceViewData(
                spaceView: .mock(id: id, accountStatus: .spaceActive, localStatus: .ok),
                participant: nil,
                permissions: SpacePermissions(
                    canBeShared: false, canStopSharing: false, canEdit: true,
                    canLeave: false, canBeDeleted: false, canBeArchived: false,
                    canCancelJoinRequest: false, canDeleteLink: false,
                    canEditPermissions: false, canApproveRequests: false,
                    canSetHomepage: false
                )
            )
        }
    }
    var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        Just(allParticipantSpaces).eraseToAnyPublisher()
    }
    var spaceSharingInfo: SpaceSharingInfo? { nil }
    func startSubscription() async { }
    func stopSubscription() async { }
}

private final class CaptureDraftActionRecency: SpaceRecencyStorageProtocol, Sendable {
    func markInteraction(spaceId: String) { XCTFail("Clearing a draft must not record a publish interaction") }
    func lastInteractionDates() -> [String: Date] { [:] }
}

private final class CaptureDraftActionSuggestions: QuickCaptureTypeSuggestionServiceProtocol, Sendable {
    var isAvailable: Bool { false }
    func prewarm() { }
    func suggestType(text: String, typeNames: [String]) async -> String? { nil }
}
