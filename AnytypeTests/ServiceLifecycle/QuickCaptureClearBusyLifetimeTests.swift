import XCTest
import Combine
import Services
import AnytypeCore
@testable import Anytype

/// Exercises the original coordinator and original service protocol boundary.
/// These are source fixtures for native acceptance, not a second capture engine.
@MainActor
final class QuickCaptureClearBusyLifetimeTests: XCTestCase {

    func testReplacementReleasesTheOldClearBusyLeaseBeforeItsPositiveAck() async throws {
        try await checkReplacementReleasesClear(acknowledge: true)
    }

    func testReplacementReleasesTheOldClearBusyLeaseBeforeItsFailure() async throws {
        try await checkReplacementReleasesClear(acknowledge: false)
    }

    func testReopeningTheSameIdsAndDocumentStillRetiresTheOldClearBusyLease() async throws {
        try await withFixture { fixture in
            fixture.documents.reuseOpenedDocument = true
            let objectId = "same e\u{0301} 😀"
            try await fixture.open("source", objectId: objectId)
            let originalDocument = try XCTUnwrap(fixture.documents.lastDocument)
            let old = try await fixture.startClear()
            try await fixture.open("source", objectId: objectId)
            XCTAssertTrue(originalDocument === fixture.documents.lastDocument)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            XCTAssertFalse(fixture.isFinished(old.attempt))
            try fixture.service.completeClear(old.request.index)
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertEqual(Array(try XCTUnwrap(fixture.model.editorData?.objectId).utf8), Array(objectId.utf8))
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testReplacementReleasesBusyWhileTheOldAcknowledgedClearIsStillReopening() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try fixture.service.completeClear(old.request.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: old.request.index)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.model.isProcessing)
            try await fixture.open("replacement")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            XCTAssertFalse(fixture.isFinished(old.attempt))
            try fixture.service.completeObtain(reopen.index, objectId: "retired-reopen")
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source", "draft-replacement"])
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testRetiredClearAckCannotUnlockANewerOriginalSend() async throws {
        try await checkRetiredClearAgainstSend(acknowledge: true, publishNewFirst: false)
    }

    func testRetiredClearErrorCannotUnlockANewerOriginalSend() async throws {
        try await checkRetiredClearAgainstSend(acknowledge: false, publishNewFirst: false)
    }

    func testRetiredClearAckCannotUnlockOrResetTheNewPublishedSheet() async throws {
        try await checkRetiredClearAgainstSend(acknowledge: true, publishNewFirst: true)
    }

    func testRetiredClearErrorCannotUnlockOrToastIntoTheNewPublishedSheet() async throws {
        try await checkRetiredClearAgainstSend(acknowledge: false, publishNewFirst: true)
    }

    func testRetiredClearAckCannotUnlockANewerReviewedClear() async throws {
        try await checkRetiredClearAgainstClear(acknowledge: true)
    }

    func testRetiredClearErrorCannotUnlockANewerReviewedClear() async throws {
        try await checkRetiredClearAgainstClear(acknowledge: false)
    }

    func testRetiredReopenAckCannotUnlockOrReplaceANewerClear() async throws {
        try await checkRetiredReopenAgainstClear(returnDetails: true)
    }

    func testRetiredReopenErrorCannotUnlockOrOfferRetryOverANewerClear() async throws {
        try await checkRetiredReopenAgainstClear(returnDetails: false)
    }

    func testRetiredClearAckCannotUnlockTheActualNewSpaceInspection() async throws {
        try await checkRetiredClearAgainstSpaceInspection(acknowledge: true)
    }

    func testRetiredClearErrorCannotUnlockTheActualNewSpaceInspection() async throws {
        try await checkRetiredClearAgainstSpaceInspection(acknowledge: false)
    }

    func testDismissalWaitsForRetiredClearAckAfterNewestClearAck() async throws {
        try await checkDismissalDrainsBoth(newestFirst: true, trailingFailure: false)
    }

    func testDismissalWaitsForRetiredClearErrorAfterNewestClearAck() async throws {
        try await checkDismissalDrainsBoth(newestFirst: true, trailingFailure: true)
    }

    func testDismissalWaitsForNewestClearAckAfterRetiredClearAck() async throws {
        try await checkDismissalDrainsBoth(newestFirst: false, trailingFailure: false)
    }

    func testDismissalWaitsForNewestClearErrorAfterRetiredClearAck() async throws {
        try await checkDismissalDrainsBoth(newestFirst: false, trailingFailure: true)
    }

    func testDismissalRetainsAllThreeUnfinishedClearOperations() async throws {
        try await withFixture { fixture in
            try await fixture.open("first")
            let first = try await fixture.startClear()
            try await fixture.open("second")
            let second = try await fixture.startClear()
            try await fixture.open("third")
            let third = try await fixture.startClear()
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertEqual(fixture.service.pendingRequestIndices, Set([first.request.index, second.request.index, third.request.index]))

            try fixture.service.failClear(second.request.index)
            try await fixture.waitForAttempt(second.attempt)
            try await fixture.assertStillPending(dismissal)
            try fixture.service.completeClear(third.request.index)
            try await fixture.waitForAttempt(third.attempt)
            try await fixture.assertStillPending(dismissal)
            try fixture.service.completeClear(first.request.index)
            try await fixture.waitForAttempt(first.attempt)
            try await fixture.waitForAttempt(dismissal)

            XCTAssertEqual(Set(fixture.service.clearedIds), Set(["draft-first", "draft-third"]))
            for request in [first.request, second.request, third.request] {
                XCTAssertEqual(fixture.service.cancelledOnReturn[request.index], true)
            }
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 3)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testDismissalAlsoWaitsForRetiredReopenAfterNewerClearFinishes() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try fixture.service.completeClear(old.request.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: old.request.index)
            try await fixture.open("replacement")
            let current = try await fixture.startClear()
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }

            try fixture.service.failClear(current.request.index)
            try await fixture.waitForAttempt(current.attempt)
            XCTAssertTrue(fixture.service.pendingRequestIndices.contains(reopen.index))
            try await fixture.assertStillPending(dismissal)
            try fixture.service.completeObtain(reopen.index, objectId: "retired-after-dismissal")
            try await fixture.waitForAttempt(old.attempt)
            try await fixture.waitForAttempt(dismissal)

            XCTAssertEqual(fixture.service.cancelledOnReturn[reopen.index], true)
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source", "draft-replacement"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.pendingCount, 0)
        }
    }

    func testRetiredClearCompletionDoesNotForgetTheCurrentClearBeforeDismissal() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try await fixture.open("replacement")
            let current = try await fixture.startClear()
            try fixture.service.completeClear(old.request.index)
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertTrue(fixture.model.isProcessing)

            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertTrue(fixture.service.pendingRequestIndices.contains(current.request.index))
            try await fixture.assertStillPending(dismissal)
            try fixture.service.failClear(current.request.index)
            try await fixture.waitForAttempt(current.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testCompletedCurrentClearDoesNotForgetAnOlderClearBeforeDismissal() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try await fixture.open("replacement")
            let current = try await fixture.startClear()
            try await fixture.completeCurrentClearAndReopen(current, objectId: "fresh-current")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-current")
            fixture.model.onUserInput()

            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertTrue(fixture.service.pendingRequestIndices.contains(old.request.index))
            try await fixture.assertStillPending(dismissal)
            try fixture.service.completeClear(old.request.index)
            try await fixture.waitForAttempt(old.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-current")
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 3)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testSuccessfulClearReopenReleasesItsOwnLeaseAfterReplacingTheDocument() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let oldDocument = try XCTUnwrap(fixture.documents.lastDocument)
            let current = try await fixture.startClear()
            try await fixture.completeCurrentClearAndReopen(current, objectId: "fresh-original-lookup")
            XCTAssertFalse(oldDocument === fixture.documents.lastDocument)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-original-lookup")
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            let review = try fixture.review()
            fixture.model.onCancelClearDraft(review)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testFailedCurrentClearReleasesItsLeaseAndAllowsAnExplicitNewClear() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let first = try await fixture.startClear()
            try fixture.service.failClear(first.request.index)
            try await fixture.waitForAttempt(first.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.service.clearedIds.isEmpty)

            let second = try await fixture.startClear()
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 2)
            try fixture.service.failClear(second.request.index, error: CancellationError())
            try await fixture.waitForAttempt(second.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
        }
    }

    func testLateCancelledCurrentClearAckKeepsOriginalRetryWithoutRepeatingClear() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let current = try await fixture.startClear()
            fixture.cancel(current.attempt)
            try fixture.service.completeClear(current.request.index)
            try await fixture.waitForAttempt(current.attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[current.request.index], true)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertNil(fixture.model.toastBarData)

            let retry = fixture.retryOriginalOpen()
            let lookup = try await fixture.waitForRequest(.obtain, after: current.request.index)
            try fixture.service.completeObtain(lookup.index, objectId: "fresh-after-cancelled-clear")
            try await fixture.waitForAttempt(retry)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-after-cancelled-clear")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testFailedReopenReleasesTheCurrentLeaseForTheOriginalRetryEntry() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let current = try await fixture.startClear()
            try fixture.service.completeClear(current.request.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: current.request.index)
            try fixture.service.failObtain(reopen.index)
            try await fixture.waitForAttempt(current.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.editorData)

            let retry = fixture.retryOriginalOpen()
            let lookup = try await fixture.waitForRequest(.obtain, after: reopen.index)
            try fixture.service.completeObtain(lookup.index, objectId: "fresh-after-retry")
            try await fixture.waitForAttempt(retry)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-after-retry")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
        }
    }

    func testCancellationBeforeOwnedClearEntryAllowsDismissalWithoutDispatch() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = try fixture.clear(fixture.review())
            // No suspension occurs between synchronous admission and cancel.
            fixture.cancel(attempt)
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertTrue(fixture.model.isInteractionLocked)
        }
    }

    func testOriginalVoidEntryStillAdmitsOnceAndCanBeUsedAfterActualCompletion() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let first = fixture.confirmDirectly()
            let duplicate = fixture.confirmDirectly()
            let request = try await fixture.waitForRequest(.clear)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
            try fixture.service.completeClear(request.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: request.index)
            try fixture.service.completeObtain(reopen.index, objectId: "fresh-for-direct")
            try await fixture.waitForAttempt(first)
            try await fixture.waitForAttempt(duplicate)
            XCTAssertFalse(fixture.model.isProcessing)

            let next = fixture.confirmDirectly()
            let nextClear = try await fixture.waitForRequest(.clear, after: reopen.index)
            XCTAssertEqual(nextClear.objectId, "fresh-for-direct")
            try fixture.service.failClear(nextClear.index)
            try await fixture.waitForAttempt(next)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 2)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
        }
    }

    func testBusyDismissalKeepsItsPreRetirementNoCleanupDecisionForAnEmptyDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source", name: "", markInput: false)
            XCTAssertFalse(fixture.model.isNotEmpty)
            let current = try await fixture.startClear()
            XCTAssertTrue(fixture.model.isProcessing)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            try await fixture.assertStillPending(dismissal)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            try fixture.service.completeClear(current.request.index)
            try await fixture.waitForAttempt(current.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
        }
    }

    func testDismissedCoordinatorRejectsOldReviewedAndDirectClearWithoutANewHandle() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try fixture.review()
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(dismissal)
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            let direct = fixture.confirmDirectly()
            try await fixture.waitForAttempt(direct)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertTrue(fixture.model.isInteractionLocked)
        }
    }

    private func checkReplacementReleasesClear(acknowledge: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            XCTAssertTrue(fixture.model.isProcessing)
            try await fixture.open("replacement")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            XCTAssertFalse(fixture.isFinished(old.attempt))
            XCTAssertTrue(fixture.service.pendingRequestIndices.contains(old.request.index))
            try fixture.finishClear(old.request, acknowledge: acknowledge)
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[old.request.index], true)
            XCTAssertEqual(fixture.service.clearedIds, acknowledge ? ["draft-source"] : [])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    private func checkRetiredClearAgainstSend(acknowledge: Bool, publishNewFirst: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try await fixture.open("replacement")
            XCTAssertFalse(fixture.model.isProcessing)
            let sending = fixture.send()
            let commit = try await fixture.waitForRequest(.commit)
            XCTAssertEqual(commit.objectId, "draft-replacement")
            XCTAssertTrue(fixture.model.isProcessing)
            if publishNewFirst {
                try fixture.service.completeCommit(commit.index)
                try await fixture.waitForAttempt(sending)
                XCTAssertTrue(fixture.model.hasPublished)
            }

            try fixture.finishClear(old.request, acknowledge: acknowledge)
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            XCTAssertEqual(fixture.service.cancelledOnReturn[old.request.index], true)
            if !publishNewFirst {
                XCTAssertFalse(fixture.model.hasPublished)
                XCTAssertTrue(fixture.publication.banners.isEmpty)
                XCTAssertTrue(fixture.service.pendingRequestIndices.contains(commit.index))
                try fixture.service.completeCommit(commit.index)
                try await fixture.waitForAttempt(sending)
            }
            XCTAssertTrue(fixture.model.hasPublished)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-replacement"])
            XCTAssertEqual(fixture.recency.markedSpaces, ["replacement"])
            XCTAssertEqual(fixture.service.committedIds, ["draft-replacement"])
            XCTAssertEqual(fixture.service.clearedIds, acknowledge ? ["draft-source"] : [])
        }
    }

    private func checkRetiredClearAgainstClear(acknowledge: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try await fixture.open("replacement")
            let current = try await fixture.startClear()
            XCTAssertEqual(current.request.objectId, "draft-replacement")
            try fixture.finishClear(old.request, acknowledge: acknowledge)
            try await fixture.waitForAttempt(old.attempt)

            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(current.attempt))
            XCTAssertTrue(fixture.service.pendingRequestIndices.contains(current.request.index))
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            try fixture.service.failClear(current.request.index)
            try await fixture.waitForAttempt(current.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.clearedIds, acknowledge ? ["draft-source"] : [])
        }
    }

    private func checkRetiredReopenAgainstClear(returnDetails: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try fixture.service.completeClear(old.request.index)
            let oldReopen = try await fixture.waitForRequest(.obtain, after: old.request.index)
            try await fixture.open("replacement")
            let current = try await fixture.startClear()
            if returnDetails {
                try fixture.service.completeObtain(oldReopen.index, objectId: "retired-reopen")
            } else {
                try fixture.service.failObtain(oldReopen.index)
            }
            try await fixture.waitForAttempt(old.attempt)

            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(current.attempt))
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source", "draft-replacement"])
            XCTAssertEqual(fixture.service.cancelledOnReturn[oldReopen.index], true)
            try fixture.service.failClear(current.request.index, error: CancellationError())
            try await fixture.waitForAttempt(current.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
        }
    }

    private func checkRetiredClearAgainstSpaceInspection(acknowledge: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try await fixture.open("replacement")
            let selection = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect)
            XCTAssertTrue(fixture.model.isProcessing)
            try fixture.finishClear(old.request, acknowledge: acknowledge)
            try await fixture.waitForAttempt(old.attempt)

            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(selection))
            XCTAssertTrue(fixture.service.pendingRequestIndices.contains(inspection.index))
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.toastBarData)
            try fixture.service.completeInspection(inspection.index, hasContent: true)
            try await fixture.waitForAttempt(selection)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.pendingSpaceSwitch?.targetSpaceId, "target")
            XCTAssertNotNil(fixture.model.pendingSpaceSwitchConfirmation)
            fixture.model.onCancelSpaceSwitch()
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
        }
    }

    private func checkDismissalDrainsBoth(newestFirst: Bool, trailingFailure: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.startClear()
            try await fixture.open("replacement")
            let current = try await fixture.startClear()
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            let leading = newestFirst ? current : old
            let trailing = newestFirst ? old : current
            try fixture.service.completeClear(leading.request.index)
            try await fixture.waitForAttempt(leading.attempt)
            XCTAssertTrue(fixture.service.pendingRequestIndices.contains(trailing.request.index))
            try await fixture.assertStillPending(dismissal)
            try fixture.finishClear(trailing.request, acknowledge: !trailingFailure)
            try await fixture.waitForAttempt(trailing.attempt)
            try await fixture.waitForAttempt(dismissal)

            let expected = trailingFailure
                ? [try XCTUnwrap(leading.request.objectId)]
                : ["draft-source", "draft-replacement"]
            XCTAssertEqual(Set(fixture.service.clearedIds), Set(expected))
            XCTAssertEqual(fixture.service.cancelledOnReturn[old.request.index], true)
            XCTAssertEqual(fixture.service.cancelledOnReturn[current.request.index], true)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.model.isInteractionLocked)
        }
    }

    private func withFixture(
        _ body: @MainActor (CaptureClearBusyFixture) async throws -> Void
    ) async throws {
        let fixture = CaptureClearBusyFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original Clear busy fixture did not drain: \(error)") }
            throw error
        }
    }
}

private enum CaptureClearBusyFixtureError: Error {
    case timeout
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
    case unexpectedServiceMethod
}

/// Original Void APIs inherit this value into their own Task. It lets the
/// fixture await that actual task without a production-only testing hook.
private enum CaptureClearBusyTaskScope {
    @TaskLocal static var lifetime: CaptureClearBusyLifetime?
}

private final class CaptureClearBusyLifetime: Sendable {
    private let completion: CaptureClearBusyCompletion
    init(_ completion: CaptureClearBusyCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class CaptureClearBusyCompletion: @unchecked Sendable {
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
private final class CaptureClearBusyPublication {
    private(set) var banners: [QuickCaptureCreatedBanner] = []
    func record(_ banner: QuickCaptureCreatedBanner) { banners.append(banner) }
}

@MainActor
private final class CaptureClearBusyFixture {
    struct Attempt {
        let task: Task<Void, Never>?
        let completion: CaptureClearBusyCompletion
    }

    let service: CaptureClearBusyService
    let documents: CaptureClearBusyDocuments
    let spaces: CaptureClearBusySpaces
    let recency: CaptureClearBusyRecency
    let publication: CaptureClearBusyPublication
    let model: QuickCaptureCoordinatorViewModel
    private var attempts: [Attempt] = []
    private var closing = false
    private var closed = false
    private(set) var dismissalEntered = false

    init() {
        // Keep the original hosted App singleton setup, as in the existing
        // Send fixture; never replace or reconfigure analytics/type globals.
        _ = ObjectTypeProvider.shared
        _ = AnytypeAnalytics.instance()
        let service = CaptureClearBusyService()
        let documents = CaptureClearBusyDocuments()
        let spaces = CaptureClearBusySpaces()
        let recency = CaptureClearBusyRecency()
        let publication = CaptureClearBusyPublication()
        self.service = service
        self.documents = documents
        self.spaces = spaces
        self.recency = recency
        self.publication = publication
        Container.shared.manager.push()
        Container.shared.quickCaptureService.register { service }
        Container.shared.openedDocumentProvider.register { documents }
        Container.shared.participantSpacesStorage.register { spaces }
        Container.shared.spaceRecencyStorage.register { recency }
        Container.shared.quickCaptureTypeSuggestionService.register { CaptureClearBusySuggestions() }
        model = QuickCaptureCoordinatorViewModel { publication.record($0) }
    }

    @discardableResult
    func open(
        _ spaceId: String,
        objectId: String? = nil,
        name: String = "טיוטה e\u{0301} 😀",
        markInput: Bool = true
    ) async throws -> Int {
        _ = spaces.ensure(spaceId)
        documents.nextName = name
        let previous = service.lastRequestIndex
        let attempt = run { [model] in await model.openDraft(spaceId: spaceId) }
        let request = try await waitForRequest(.obtain, after: previous, spaceId: spaceId)
        let expectedObjectId = objectId ?? "draft-\(spaceId)"
        try service.completeObtain(request.index, objectId: expectedObjectId, name: name)
        try await waitForAttempt(attempt)
        XCTAssertEqual(Array(try XCTUnwrap(model.editorData?.spaceId).utf8), Array(spaceId.utf8))
        XCTAssertEqual(Array(try XCTUnwrap(model.editorData?.objectId).utf8), Array(expectedObjectId.utf8))
        XCTAssertEqual(Array(try XCTUnwrap(model.spaceView?.targetSpaceId).utf8), Array(spaceId.utf8))
        if markInput { model.onUserInput() }
        return attempt
    }

    func review() throws -> QuickCaptureClearDraftConfirmation {
        model.onTapClearDraft()
        return try XCTUnwrap(model.pendingClearDraftConfirmation)
    }

    func clear(_ review: QuickCaptureClearDraftConfirmation) throws -> Int {
        track(try XCTUnwrap(model.onConfirmClearDraft(review)))
    }

    func startClear() async throws -> (attempt: Int, request: CaptureClearBusyService.Request) {
        let previous = service.lastRequestIndex
        let attempt = try clear(review())
        let request = try await waitForRequest(.clear, after: previous)
        return (attempt, request)
    }

    func confirmDirectly() -> Int {
        trackVoid { model.onConfirmClearDraft() }
    }

    func send() -> Int {
        trackVoid { model.onTapSend() }
    }

    func select(_ spaceId: String) -> Int {
        let selected = spaces.ensure(spaceId)
        return trackVoid { model.onSelectSpace(selected) }
    }

    func retryOriginalOpen() -> Int {
        run { [model] in await model.onAppear() }
    }

    private func trackVoid(_ body: () -> Void) -> Int {
        let completion = CaptureClearBusyCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: nil, completion: completion))
        CaptureClearBusyTaskScope.$lifetime.withValue(CaptureClearBusyLifetime(completion)) {
            body()
        }
        return index
    }

    func run(_ body: @escaping @MainActor () async -> Void) -> Int {
        track(Task { await body() })
    }

    private func track(_ task: Task<Void, Never>) -> Int {
        let completion = CaptureClearBusyCompletion()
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
            guard clock.now < deadline else { throw CaptureClearBusyFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil { self.isFinished(index) }
    }

    // Give all runnable completion continuations a bounded opportunity to run
    // while the selected original RPC remains explicitly held. This is a test
    // observation window, not a production timeout or performance assertion.
    func assertStillPending(_ index: Int, file: StaticString = #filePath, line: UInt = #line) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .milliseconds(30))
        while clock.now < deadline {
            if isFinished(index) {
                XCTFail("Dismissal/operation finished while an owned original RPC was still held", file: file, line: line)
                return
            }
            try await Task.sleep(for: .milliseconds(5))
        }
        XCTAssertFalse(isFinished(index), file: file, line: line)
    }

    func waitForRequest(
        _ kind: CaptureClearBusyService.Kind,
        after index: Int = -1,
        spaceId: String? = nil
    ) async throws -> CaptureClearBusyService.Request {
        try await waitUntil {
            self.service.requests(of: kind).contains { request in
                guard request.index > index else { return false }
                guard let spaceId else { return true }
                return request.spaceId.utf8.elementsEqual(spaceId.utf8)
            }
        }
        return try XCTUnwrap(service.requests(of: kind).last { request in
            guard request.index > index else { return false }
            guard let spaceId else { return true }
            return request.spaceId.utf8.elementsEqual(spaceId.utf8)
        })
    }

    func finishClear(_ request: CaptureClearBusyService.Request, acknowledge: Bool) throws {
        if acknowledge {
            try service.completeClear(request.index)
        } else {
            try service.failClear(request.index)
        }
    }

    func completeCurrentClearAndReopen(
        _ current: (attempt: Int, request: CaptureClearBusyService.Request),
        objectId: String
    ) async throws {
        try service.completeClear(current.request.index)
        let reopen = try await waitForRequest(.obtain, after: current.request.index)
        try service.completeObtain(reopen.index, objectId: objectId)
        try await waitForAttempt(current.attempt)
    }

    func close() async throws {
        guard !closed else { return }
        if !closing {
            closing = true
            _ = dismiss()
            for attempt in attempts { attempt.task?.cancel() }
            // Resume every fixture-controlled original suspension before
            // awaiting callers. Restore Factory only after actual completion.
            service.retire()
        }
        for index in attempts.indices { try await waitForAttempt(index) }
        XCTAssertEqual(service.pendingCount, 0)
        Container.shared.manager.pop()
        closed = true
    }
}

/// Controlled completions at the ORIGINAL service protocol boundary. Retired
/// RPCs may still positively acknowledge their admitted work. This fixture
/// does not implement native persistence, permissions or cancellation rollback.
@MainActor
private final class CaptureClearBusyService: QuickCaptureServiceProtocol {
    enum Kind: Equatable { case obtain, clear, commit, inspect, move, cleanup }
    struct Request {
        let index: Int
        let kind: Kind
        let spaceId: String
        let objectId: String?
    }

    private(set) var clearedIds: [String] = []
    private(set) var committedIds: [String] = []
    private(set) var cancelledOnReturn: [Int: Bool] = [:]
    private var recordedRequests: [Request] = []
    private var obtainWaiters: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var clearWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var commitWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var inspectionWaiters: [Int: CheckedContinuation<Bool, Error>] = [:]
    private var retired = false

    nonisolated func lastCaptureSpaceId() -> String? { "source" }
    func discoverDrafts() async throws -> QuickCaptureDraftDiscovery {
        .init(drafts: [], isComplete: true)
    }

    var lastRequestIndex: Int { recordedRequests.last?.index ?? -1 }
    func requests(of kind: Kind) -> [Request] { recordedRequests.filter { $0.kind == kind } }

    private func record(_ kind: Kind, spaceId: String, objectId: String? = nil) throws -> Int {
        guard !retired else { throw CancellationError() }
        let index = recordedRequests.count
        recordedRequests.append(Request(index: index, kind: kind, spaceId: spaceId, objectId: objectId))
        return index
    }

    nonisolated static func details(
        spaceId: String,
        objectId: String,
        name: String = "טיוטה e\u{0301} 😀"
    ) -> ObjectDetails {
        ObjectDetails(id: objectId, values: [
            "spaceId": spaceId.protobufValue,
            "name": name.protobufValue
        ])
    }

    func obtainDraft(spaceId: String) async throws -> ObjectDetails {
        let index = try record(.obtain, spaceId: spaceId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { obtainWaiters[index] = $0 }
    }

    func clearDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.clear, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        try await withCheckedThrowingContinuation { clearWaiters[index] = $0 }
        clearedIds.append(objectId)
    }

    func commitDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.commit, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        try await withCheckedThrowingContinuation { commitWaiters[index] = $0 }
        committedIds.append(objectId)
    }

    func hasDraftWithContent(spaceId: String) async throws -> Bool {
        let index = try record(.inspect, spaceId: spaceId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { inspectionWaiters[index] = $0 }
    }

    func deleteDraftIfEmpty(objectId: String, spaceId: String) async throws -> Bool {
        _ = try record(.cleanup, spaceId: spaceId, objectId: objectId)
        return false
    }

    func moveDraft(objectId: String, from sourceSpaceId: String, to targetSpaceId: String) async throws -> ObjectDetails {
        _ = try record(.move, spaceId: sourceSpaceId, objectId: objectId)
        XCTFail("The held newer space-inspection regression must not manufacture a move")
        throw CaptureClearBusyFixtureError.unexpectedServiceMethod
    }

    func completeObtain(_ index: Int, objectId: String, name: String = "טיוטה e\u{0301} 😀") throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureClearBusyFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: Self.details(spaceId: recordedRequests[index].spaceId, objectId: objectId, name: name))
    }

    func failObtain(_ index: Int, error: Error = CaptureClearBusyFixtureError.originalServiceFailure) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureClearBusyFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: error)
    }

    func completeClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureClearBusyFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failClear(_ index: Int, error: Error = CaptureClearBusyFixtureError.originalServiceFailure) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureClearBusyFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: error)
    }

    func completeCommit(_ index: Int) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureClearBusyFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failCommit(_ index: Int) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureClearBusyFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureClearBusyFixtureError.originalServiceFailure)
    }

    func completeInspection(_ index: Int, hasContent: Bool) throws {
        guard let waiter = inspectionWaiters.removeValue(forKey: index) else {
            throw CaptureClearBusyFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: hasContent)
    }

    var pendingCount: Int {
        obtainWaiters.count + clearWaiters.count + commitWaiters.count + inspectionWaiters.count
    }

    var pendingRequestIndices: Set<Int> {
        Set(obtainWaiters.keys).union(clearWaiters.keys).union(commitWaiters.keys).union(inspectionWaiters.keys)
    }

    func retire() {
        retired = true
        let obtains = Array(obtainWaiters.values)
        let clears = Array(clearWaiters.values)
        let commits = Array(commitWaiters.values)
        let inspections = Array(inspectionWaiters.values)
        obtainWaiters.removeAll()
        clearWaiters.removeAll()
        commitWaiters.removeAll()
        inspectionWaiters.removeAll()
        for waiter in obtains { waiter.resume(throwing: CancellationError()) }
        for waiter in clears { waiter.resume(throwing: CancellationError()) }
        for waiter in commits { waiter.resume(throwing: CancellationError()) }
        for waiter in inspections { waiter.resume(throwing: CancellationError()) }
    }
}

private final class CaptureClearBusyDocuments: OpenedDocumentsProviderProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var shouldReuse = false
    private var name = "טיוטה e\u{0301} 😀"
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
    var nextName: String {
        get {
            lock.lock()
            defer { lock.unlock() }
            return name
        }
        set {
            lock.lock()
            defer { lock.unlock() }
            name = newValue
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
            details: CaptureClearBusyService.details(spaceId: spaceId, objectId: objectId, name: name)
        )
        document.mockSpaceId = spaceId
        document.stubEmptyCaptureBody()
        documents.append(document)
        return document
    }

    func setDocument(objectId: String, spaceId: String, mode: DocumentMode) -> any SetDocumentProtocol {
        fatalError("Original Quick Capture clear must not open a set document")
    }
}

private final class CaptureClearBusySpaces: ParticipantSpacesStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var spaces: [ParticipantSpaceViewData] = []

    @discardableResult
    func ensure(_ id: String) -> SpaceView {
        lock.lock()
        defer { lock.unlock() }
        if let existing = spaces.first(where: { $0.spaceView.targetSpaceId.utf8.elementsEqual(id.utf8) }) {
            return existing.spaceView
        }
        let space = SpaceView.mock(id: id, accountStatus: .spaceActive, localStatus: .ok)
        let permissions = SpacePermissions(
            spaceView: space, spaceAccessType: .private, isOwner: false, participantCanEdit: true, isLocalMode: true
        )
        spaces.append(ParticipantSpaceViewData(spaceView: space, participant: nil, permissions: permissions))
        return space
    }

    var allParticipantSpaces: [ParticipantSpaceViewData] {
        lock.lock()
        defer { lock.unlock() }
        return spaces
    }
    var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        Just(allParticipantSpaces).eraseToAnyPublisher()
    }
    var spaceSharingInfo: SpaceSharingInfo? { nil }
    func startSubscription() async { }
    func stopSubscription() async { }
}

private final class CaptureClearBusyRecency: SpaceRecencyStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var marked: [String] = []
    var markedSpaces: [String] {
        lock.lock()
        defer { lock.unlock() }
        return marked
    }
    func markInteraction(spaceId: String) {
        lock.lock()
        defer { lock.unlock() }
        marked.append(spaceId)
    }
    func lastInteractionDates() -> [String: Date] { [:] }
}

private final class CaptureClearBusySuggestions: QuickCaptureTypeSuggestionServiceProtocol, Sendable {
    var isAvailable: Bool { false }
    func prewarm() { }
    func suggestType(text: String, typeNames: [String]) async -> String? { nil }
}
