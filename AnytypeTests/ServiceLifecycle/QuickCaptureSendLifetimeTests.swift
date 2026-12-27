import Foundation
import XCTest
import Combine
import Services
@testable import Anytype

/// ORIGINAL App-host coordinator cases at its unchanged service/document APIs.
/// The native commit, provider, original App analytics configuration and SDK
/// remain their existing owners. Controlled ACKs below prove only the consumer
/// boundaries once these cases are actually run; source delivery is NOT_RUN.
@MainActor
final class QuickCaptureSendLifetimeTests: XCTestCase {
    func testOriginalVoidEntryPublishesExactCapturedSourceOnce() async throws {
        try await withFixture { fixture in
            let source = "מקור e\u{0301} 😀"
            let objectId = "טיוטה e\u{0301} <&>"
            try await fixture.open(source, objectId: objectId)
            let expectedSpaceName = try XCTUnwrap(fixture.model.spaceView?.title)
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            XCTAssertEqual(Array(try XCTUnwrap(request.objectId).utf8), Array(objectId.utf8))
            XCTAssertEqual(Array(request.spaceId.utf8), Array(source.utf8))
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)

            XCTAssertEqual(fixture.publication.banners.count, 1)
            let banner = try XCTUnwrap(fixture.publication.banners.first)
            XCTAssertEqual(Array(banner.objectId.utf8), Array(objectId.utf8))
            XCTAssertEqual(Array(banner.spaceId.utf8), Array(source.utf8))
            XCTAssertEqual(banner.spaceName, expectedSpaceName)
            XCTAssertEqual(banner.typeName, Loc.ObjectType.deletedName)
            XCTAssertEqual(fixture.service.acknowledgedIds, [objectId])
            XCTAssertEqual(fixture.recency.markedSpaces.map { Array($0.utf8) }, [Array(source.utf8)])
            XCTAssertTrue(fixture.model.hasPublished)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertTrue(fixture.model.isInteractionLocked)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
        }
    }

    func testSynchronousAdmissionRejectsBothQueuedAndPostAckDuplicates() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            XCTAssertTrue(fixture.model.isProcessing)
            let duplicate = fixture.send()
            try await fixture.waitForAttempt(duplicate)
            let request = try await fixture.waitForRequest(.commit)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            let replay = fixture.send()
            try await fixture.waitForAttempt(replay)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
            XCTAssertEqual(fixture.publication.banners.count, 1)
            XCTAssertEqual(fixture.recency.markedSpaces, ["source"])
        }
    }

    func testPublishedStatePrecedesReentrantOriginalCreatedCallback() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.publication.afterRecord = { [weak model = fixture.model] _ in
                XCTAssertEqual(model?.hasPublished, true)
                model?.onTapSend()
            }
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.publication.banners.count, 1)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
            XCTAssertEqual(fixture.recency.markedSpaces, ["source"])
        }
    }

    func testCurrentPositiveAckSurvivesLateCancellationWithoutRecommit() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            // The controlled original service cancels its CURRENT calling task
            // only after recording a positive ACK, without exposing a test hook.
            try fixture.service.completeCommit(request.index, cancelBeforeReturn: true)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.service.cancelledOnReturn[request.index], true)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-source"])
            XCTAssertEqual(fixture.recency.markedSpaces, ["source"])
            XCTAssertTrue(fixture.model.hasPublished)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            let replay = fixture.send()
            try await fixture.waitForAttempt(replay)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
        }
    }

    func testCurrentFailureKeepsDraftAndExplicitRetryCommitsOnceSuccessfully() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let first = fixture.send()
            let failed = try await fixture.waitForRequest(.commit)
            try fixture.service.failCommit(failed.index)
            try await fixture.waitForAttempt(first)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertTrue(fixture.service.acknowledgedIds.isEmpty)

            let retry = fixture.send()
            let successful = try await fixture.waitForRequest(.commit, after: failed.index)
            try fixture.service.completeCommit(successful.index)
            try await fixture.waitForAttempt(retry)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 2)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-source"])
            XCTAssertEqual(fixture.recency.markedSpaces, ["source"])
        }
    }

    func testCancellationErrorWithoutPositiveAckDoesNotPublishOrToast() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try fixture.service.failCommit(request.index, error: CancellationError())
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertTrue(fixture.service.acknowledgedIds.isEmpty)
        }
    }

    func testFailureReturnedToCancelledCurrentTaskDoesNotPublishStaleError() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try fixture.service.failCommit(request.index, cancelBeforeReturn: true)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.service.cancelledOnReturn[request.index], true)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.service.acknowledgedIds.isEmpty)
        }
    }

    func testPreCancelledCallerCannotAdmitSend() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let caller = fixture.run {
                XCTAssertTrue(Task.isCancelled)
                fixture.model.onTapSend()
            }
            fixture.cancel(caller)
            try await fixture.waitForAttempt(caller)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testMissingEditorCannotAdmitSend() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.model.editorData = nil
            let sending = fixture.send()
            try await fixture.waitForAttempt(sending)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testSelectedSpaceMismatchCannotAdmitSend() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.model.spaceView = fixture.space("replacement")
            let sending = fixture.send()
            try await fixture.waitForAttempt(sending)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
        }
    }

    func testCanonicalEquivalentObjectBytesCannotAdmitAnotherSource() async throws {
        try await withFixture { fixture in
            let original = "draft-e\u{0301}"
            let changed = "draft-\u{00e9}"
            XCTAssertEqual(original, changed)
            XCTAssertNotEqual(Array(original.utf8), Array(changed.utf8))
            try await fixture.open("source", objectId: original)
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            document.mockObjectId = changed
            let sending = fixture.send()
            try await fixture.waitForAttempt(sending)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
        }
    }

    func testCanonicalEquivalentSpaceBytesCannotAdmitAnotherSource() async throws {
        try await withFixture { fixture in
            let original = "space-e\u{0301}"
            let changed = "space-\u{00e9}"
            XCTAssertEqual(original, changed)
            XCTAssertNotEqual(Array(original.utf8), Array(changed.utf8))
            try await fixture.open(original)
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            document.mockSpaceId = changed
            let sending = fixture.send()
            try await fixture.waitForAttempt(sending)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
        }
    }

    func testSourceChangedAfterAdmissionCannotEnterCommitService() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            let sending = fixture.send()
            XCTAssertTrue(fixture.model.isProcessing)
            document.mockObjectId = "replaced-before-task-entry"
            try await fixture.waitForAttempt(sending)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testSelectedSpaceChangedAfterAdmissionCannotEnterCommitService() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            fixture.model.spaceView = fixture.space("replacement")
            try await fixture.waitForAttempt(sending)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testEditorRetiredAfterAdmissionCannotEnterCommitService() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            fixture.model.editorData = nil
            try await fixture.waitForAttempt(sending)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testPositiveAckAfterReplacementCannotPublishOrCloseTheCurrentSource() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.service.cancelledOnReturn[request.index], true)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
        }
    }

    func testSameIdsAndReusedDocumentCannotReviveAnOlderSendGeneration() async throws {
        try await withFixture { fixture in
            fixture.documents.reuseOpenedDocument = true
            try await fixture.open("source")
            let firstDocument = try XCTUnwrap(fixture.documents.lastDocument)
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try await fixture.open("source")
            XCTAssertTrue(firstDocument === fixture.documents.lastDocument)
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
        }
    }

    func testLateFailureCannotWriteAnErrorIntoAReplacementDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            try fixture.service.failCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.service.acknowledgedIds.isEmpty)
        }
    }

    func testDismissalDrainsAdmittedSendWithoutEmittingALateCreatedCallback() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertFalse(fixture.isFinished(dismissal))
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.cancelledOnReturn[request.index], true)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertTrue(fixture.model.isInteractionLocked)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testDismissalDrainsAdmittedFailureWithoutPublishingItsError() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertFalse(fixture.isFinished(dismissal))
            try fixture.service.failCommit(request.index)
            try await fixture.waitForAttempt(sending)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.service.acknowledgedIds.isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testDismissedCoordinatorCannotAcceptANewSend() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(dismissal)
            let sending = fixture.send()
            try await fixture.waitForAttempt(sending)
            XCTAssertTrue(fixture.model.isInteractionLocked)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testFailedSendThenDismissKeepsTheOriginalEditedDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try fixture.service.failCommit(request.index)
            try await fixture.waitForAttempt(sending)
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertTrue(fixture.service.acknowledgedIds.isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testImmediateDismissNeverPublishesRegardlessOfTaskEntryOrdering() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            try await fixture.waitUntil {
                fixture.isFinished(sending) || !fixture.service.requests(of: .commit).isEmpty
            }
            // Actor scheduling may admit the original RPC first. Qualify both
            // legal orders rather than treating a timing guess as coverage.
            if let request = fixture.service.requests(of: .commit).last {
                XCTAssertFalse(fixture.isFinished(dismissal))
                try fixture.service.completeCommit(request.index)
            }
            try await fixture.waitForAttempt(sending)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertLessThanOrEqual(fixture.service.requests(of: .commit).count, 1)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testPendingCommitRetainsItsOriginalDisplayMetadata() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let originalSpaceName = try XCTUnwrap(fixture.model.spaceView?.title)
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            document.mockDetails = nil
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.publication.banners.count, 1)
            let banner = try XCTUnwrap(fixture.publication.banners.first)
            XCTAssertEqual(banner.spaceName, originalSpaceName)
            XCTAssertEqual(banner.typeName, Loc.ObjectType.deletedName)
            XCTAssertEqual(banner.objectId, "draft-source")
            XCTAssertEqual(banner.spaceId, "source")
        }
    }

    func testSendRetiresAHiddenOriginalClearReview() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.model.onTapClearDraft()
            let clearReview = try XCTUnwrap(fixture.model.pendingClearDraftConfirmation)
            fixture.model.onClearDraftPresentationDismissed()
            let sending = fixture.send()
            XCTAssertNil(fixture.model.pendingClearDraftConfirmation)
            XCTAssertNil(fixture.model.onConfirmClearDraft(clearReview))
            let request = try await fixture.waitForRequest(.commit)
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertNil(fixture.model.onConfirmClearDraft(clearReview))
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testUnloadedDocumentMetadataKeepsTheOriginalBannerFallback() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            // The original search snapshot can precede opened document details.
            document.mockDetails = nil
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertEqual(fixture.publication.banners.count, 1)
            let banner = try XCTUnwrap(fixture.publication.banners.first)
            XCTAssertEqual(banner.typeName, Loc.PasteMenu.object)
            XCTAssertEqual(banner.objectId, "draft-source")
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
        }
    }

    func testReplacementReleasesOnlyTheRetiredSendBusyLeaseBeforeItsRpcFinishes() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            XCTAssertTrue(fixture.model.isProcessing)

            try await fixture.open("replacement")
            // R1 leaves this successfully replaced editor busy until the old
            // RPC returns. Replacement itself must retire that Send lease.
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            XCTAssertFalse(fixture.isFinished(sending))
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)

            try fixture.service.completeCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
        }
    }

    func testRetiredSendAckCannotUnlockANewerOriginalClearOperation() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let clearing = try fixture.clear()
            let currentClear = try await fixture.waitForRequest(.clear)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(clearing))

            try fixture.service.completeCommit(oldCommit.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertTrue(fixture.model.isInteractionLocked)
            XCTAssertFalse(fixture.isFinished(clearing))
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")

            let rejected = fixture.send()
            try await fixture.waitForAttempt(rejected)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
            try fixture.service.completeClear(currentClear.index)
            let reopening = try await fixture.waitForRequest(.obtain, after: currentClear.index)
            XCTAssertTrue(fixture.model.isProcessing)
            try fixture.service.completeObtain(reopening.index, objectId: "replacement-after-clear")
            try await fixture.waitForAttempt(clearing)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "replacement-after-clear")
            XCTAssertEqual(fixture.service.clearedIds, ["draft-replacement"])
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testRetiredSendErrorCannotUnlockOrWriteIntoANewerOriginalClearOperation() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let sending = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let clearing = try fixture.clear()
            let currentClear = try await fixture.waitForRequest(.clear)

            try fixture.service.failCommit(oldCommit.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertTrue(fixture.model.isInteractionLocked)
            XCTAssertFalse(fixture.isFinished(clearing))
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.service.acknowledgedIds.isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")

            // Only this real current Clear completion may release its busy flag
            // and publish its own original failure UI.
            try fixture.service.failClear(currentClear.index)
            try await fixture.waitForAttempt(clearing)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertTrue(fixture.service.clearedIds.isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testDismissalWaitsForRetiredSendAckAfterTheNewestSendAck() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let older = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let newer = fixture.send()
            let newCommit = try await fixture.waitForRequest(.commit, after: oldCommit.index)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered && !fixture.model.isProcessing }

            try fixture.service.completeCommit(newCommit.index)
            try await fixture.waitForAttempt(newer)
            XCTAssertFalse(fixture.isFinished(older))
            XCTAssertFalse(fixture.isFinished(dismissal))
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertEqual(fixture.service.pendingCount, 1)

            try fixture.service.completeCommit(oldCommit.index)
            try await fixture.waitForAttempt(older)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-replacement", "draft-source"])
            XCTAssertEqual(fixture.service.cancelledOnReturn[oldCommit.index], true)
            XCTAssertEqual(fixture.service.cancelledOnReturn[newCommit.index], true)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 2)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testDismissalWaitsForRetiredSendErrorAfterTheNewestSendAck() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let older = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let newer = fixture.send()
            let newCommit = try await fixture.waitForRequest(.commit, after: oldCommit.index)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered && !fixture.model.isProcessing }

            try fixture.service.completeCommit(newCommit.index)
            try await fixture.waitForAttempt(newer)
            XCTAssertFalse(fixture.isFinished(dismissal))
            XCTAssertFalse(fixture.isFinished(older))
            try fixture.service.failCommit(oldCommit.index)
            try await fixture.waitForAttempt(older)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-replacement"])
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 2)
        }
    }

    func testDismissalWaitsForNewestSendAckAfterTheRetiredSendError() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let older = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let newer = fixture.send()
            let newCommit = try await fixture.waitForRequest(.commit, after: oldCommit.index)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered && !fixture.model.isProcessing }

            try fixture.service.failCommit(oldCommit.index)
            try await fixture.waitForAttempt(older)
            XCTAssertFalse(fixture.isFinished(newer))
            XCTAssertFalse(fixture.isFinished(dismissal))
            XCTAssertNil(fixture.model.toastBarData)
            try fixture.service.completeCommit(newCommit.index)
            try await fixture.waitForAttempt(newer)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-replacement"])
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 2)
        }
    }

    func testDismissalWaitsForNewestSendErrorAfterTheRetiredSendAck() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let older = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let newer = fixture.send()
            let newCommit = try await fixture.waitForRequest(.commit, after: oldCommit.index)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered && !fixture.model.isProcessing }

            try fixture.service.completeCommit(oldCommit.index)
            try await fixture.waitForAttempt(older)
            XCTAssertFalse(fixture.isFinished(newer))
            XCTAssertFalse(fixture.isFinished(dismissal))
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            try fixture.service.failCommit(newCommit.index)
            try await fixture.waitForAttempt(newer)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 2)
        }
    }

    func testDismissalRetainsAllThreeAdmittedSendHandlesUntilActualCompletion() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let first = fixture.send()
            let firstCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("middle")
            let middle = fixture.send()
            let middleCommit = try await fixture.waitForRequest(.commit, after: firstCommit.index)
            try await fixture.open("latest")
            let latest = fixture.send()
            let latestCommit = try await fixture.waitForRequest(.commit, after: middleCommit.index)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered && !fixture.model.isProcessing }

            try fixture.service.completeCommit(middleCommit.index)
            try await fixture.waitForAttempt(middle)
            XCTAssertFalse(fixture.isFinished(dismissal))
            XCTAssertEqual(fixture.service.pendingCount, 2)
            try fixture.service.failCommit(firstCommit.index)
            try await fixture.waitForAttempt(first)
            XCTAssertFalse(fixture.isFinished(dismissal))
            XCTAssertFalse(fixture.isFinished(latest))
            XCTAssertEqual(fixture.service.pendingCount, 1)
            try fixture.service.completeCommit(latestCommit.index)
            try await fixture.waitForAttempt(latest)
            try await fixture.waitForAttempt(dismissal)

            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-middle", "draft-latest"])
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 3)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testRetiredSendAckCannotReleaseOrPublishOverTheNewCurrentSend() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let older = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let newer = fixture.send()
            let newCommit = try await fixture.waitForRequest(.commit, after: oldCommit.index)

            try fixture.service.completeCommit(oldCommit.index)
            try await fixture.waitForAttempt(older)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertFalse(fixture.isFinished(newer))
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertTrue(fixture.recency.markedSpaces.isEmpty)
            let duplicate = fixture.send()
            try await fixture.waitForAttempt(duplicate)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 2)

            try fixture.service.completeCommit(newCommit.index, cancelBeforeReturn: true)
            try await fixture.waitForAttempt(newer)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source", "draft-replacement"])
            XCTAssertEqual(fixture.service.cancelledOnReturn[newCommit.index], true)
            XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-replacement"])
            XCTAssertEqual(fixture.recency.markedSpaces, ["replacement"])
            XCTAssertTrue(fixture.model.hasPublished)
            XCTAssertTrue(fixture.model.isProcessing)
        }
    }

    func testRetiredSendErrorCannotReleaseOrToastOverTheNewCurrentSend() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let older = fixture.send()
            let oldCommit = try await fixture.waitForRequest(.commit)
            try await fixture.open("replacement")
            let newer = fixture.send()
            let newCommit = try await fixture.waitForRequest(.commit, after: oldCommit.index)

            try fixture.service.failCommit(oldCommit.index)
            try await fixture.waitForAttempt(older)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.isFinished(newer))
            XCTAssertTrue(fixture.publication.banners.isEmpty)

            try fixture.service.completeCommit(newCommit.index)
            try await fixture.waitForAttempt(newer)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-replacement"])
            XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-replacement"])
            XCTAssertEqual(fixture.recency.markedSpaces, ["replacement"])
            XCTAssertTrue(fixture.model.hasPublished)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 2)
        }
    }

    private func withFixture(
        _ body: @MainActor (CaptureSendFixture) async throws -> Void
    ) async throws {
        let fixture = CaptureSendFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original Send fixture did not drain: \(error)") }
            throw error
        }
    }
}

private enum CaptureSendFixtureError: Error {
    case timeout
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
    case unexpectedServiceMethod
}

private enum CaptureSendTaskScope {
    @TaskLocal static var lifetime: CaptureSendLifetime?
}

private final class CaptureSendLifetime: Sendable {
    private let completion: CaptureSendCompletion
    init(_ completion: CaptureSendCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class CaptureSendCompletion: @unchecked Sendable {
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
private final class CaptureSendPublication {
    private(set) var banners: [QuickCaptureCreatedBanner] = []
    var afterRecord: (@MainActor (QuickCaptureCreatedBanner) -> Void)?
    func record(_ banner: QuickCaptureCreatedBanner) {
        banners.append(banner)
        afterRecord?(banner)
    }
}

@MainActor
private final class CaptureSendFixture {
    struct Attempt {
        let task: Task<Void, Never>?
        let completion: CaptureSendCompletion
    }

    let service: CaptureSendService
    let documents: CaptureSendDocuments
    let recency: CaptureSendRecency
    let publication: CaptureSendPublication
    let model: QuickCaptureCoordinatorViewModel
    private var attempts: [Attempt] = []
    private var closing = false
    private var closed = false
    private(set) var dismissalEntered = false

    init() {
        // Resolve the existing hosted App singletons before local Factory
        // overrides. Do not replace or reconfigure analytics/type globals.
        _ = ObjectTypeProvider.shared
        _ = AnytypeAnalytics.instance()
        let service = CaptureSendService()
        let documents = CaptureSendDocuments()
        let recency = CaptureSendRecency()
        let publication = CaptureSendPublication()
        self.service = service
        self.documents = documents
        self.recency = recency
        self.publication = publication
        Container.shared.manager.push()
        Container.shared.quickCaptureService.register { service }
        Container.shared.openedDocumentProvider.register { documents }
        Container.shared.participantSpacesStorage.register { CaptureSendSpaces() }
        Container.shared.spaceRecencyStorage.register { recency }
        model = QuickCaptureCoordinatorViewModel { publication.record($0) }
    }

    func space(_ id: String) -> SpaceView {
        .mock(id: id, accountStatus: .spaceActive, localStatus: .ok)
    }

    func open(_ id: String, objectId: String? = nil) async throws {
        let previous = service.lastRequestIndex
        let opening = run { [model] in await model.openDraft(spaceId: id) }
        let request = try await waitForRequest(.obtain, after: previous)
        try service.completeObtain(request.index, objectId: objectId ?? "draft-\(id)")
        try await waitForAttempt(opening)
        XCTAssertEqual(Array(try XCTUnwrap(model.editorData?.spaceId).utf8), Array(id.utf8))
        model.spaceView = space(id)
        model.onUserInput()
    }

    /// The original Void API creates its own task. Track its inherited local
    /// lifetime without adding a production API or exposing its private handle.
    func send() -> Int {
        let completion = CaptureSendCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: nil, completion: completion))
        CaptureSendTaskScope.$lifetime.withValue(CaptureSendLifetime(completion)) {
            model.onTapSend()
        }
        return index
    }

    func clear() throws -> Int {
        service.allowControlledClear = true
        model.onTapClearDraft()
        let review = try XCTUnwrap(model.pendingClearDraftConfirmation)
        let task = try XCTUnwrap(model.onConfirmClearDraft(review))
        return track(task)
    }

    func run(_ body: @escaping @MainActor () async -> Void) -> Int {
        track(Task { await body() })
    }

    private func track(_ task: Task<Void, Never>) -> Int {
        let completion = CaptureSendCompletion()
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
            guard clock.now < deadline else { throw CaptureSendFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil { self.isFinished(index) }
    }

    func waitForRequest(
        _ kind: CaptureSendService.Kind,
        after index: Int = -1
    ) async throws -> CaptureSendService.Request {
        try await waitUntil {
            self.service.requests(of: kind).contains { $0.index > index }
        }
        return try XCTUnwrap(service.requests(of: kind).last { $0.index > index })
    }

    func close() async throws {
        guard !closed else { return }
        if !closing {
            closing = true
            _ = dismiss()
            for attempt in attempts { attempt.task?.cancel() }
            service.retire()
        }
        for index in attempts.indices { try await waitForAttempt(index) }
        XCTAssertEqual(service.pendingCount, 0)
        Container.shared.manager.pop()
        closed = true
    }
}

/// Controlled completions at the ORIGINAL service boundary, not native state.
/// Cancellation injection affects only the current owned caller task after its
/// controlled ACK/error. It does not retain an UnsafeCurrentTask across awaits.
@MainActor
private final class CaptureSendService: QuickCaptureServiceProtocol {
    enum Kind: Equatable { case obtain, commit, clear, cleanup }
    struct Request {
        let index: Int
        let kind: Kind
        let spaceId: String
        let objectId: String?
    }

    private(set) var acknowledgedIds: [String] = []
    private(set) var clearedIds: [String] = []
    private(set) var cancelledOnReturn: [Int: Bool] = [:]
    var allowControlledClear = false
    private var recordedRequests: [Request] = []
    private var obtainWaiters: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var commitWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var clearWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var cancelOnReturn = Set<Int>()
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

    nonisolated static func details(spaceId: String, objectId: String) -> ObjectDetails {
        ObjectDetails(id: objectId, values: [
            "spaceId": spaceId.protobufValue,
            "name": "טיוטה e\u{0301} 😀".protobufValue
        ])
    }

    func obtainDraft(spaceId: String) async throws -> ObjectDetails {
        let index = try record(.obtain, spaceId: spaceId)
        return try await withCheckedThrowingContinuation { obtainWaiters[index] = $0 }
    }

    func commitDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.commit, spaceId: spaceId, objectId: objectId)
        defer {
            if cancelOnReturn.remove(index) != nil {
                withUnsafeCurrentTask { $0?.cancel() }
            }
            cancelledOnReturn[index] = Task.isCancelled
        }
        try await withCheckedThrowingContinuation { commitWaiters[index] = $0 }
        acknowledgedIds.append(objectId)
    }

    func clearDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.clear, spaceId: spaceId, objectId: objectId)
        guard allowControlledClear else {
            XCTFail("Send must not clear a draft through the separate clear service")
            throw CaptureSendFixtureError.unexpectedServiceMethod
        }
        try await withCheckedThrowingContinuation { clearWaiters[index] = $0 }
        clearedIds.append(objectId)
    }

    func deleteDraftIfEmpty(objectId: String, spaceId: String) async throws -> Bool {
        _ = try record(.cleanup, spaceId: spaceId, objectId: objectId)
        return false
    }

    func hasDraftWithContent(spaceId: String) async throws -> Bool {
        XCTFail("Send must not inspect another capture space")
        throw CaptureSendFixtureError.unexpectedServiceMethod
    }

    func moveDraft(objectId: String, from sourceSpaceId: String, to targetSpaceId: String) async throws -> ObjectDetails {
        XCTFail("Send must not move the original draft")
        throw CaptureSendFixtureError.unexpectedServiceMethod
    }

    func completeObtain(_ index: Int, objectId: String) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureSendFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: Self.details(spaceId: recordedRequests[index].spaceId, objectId: objectId))
    }

    func completeCommit(_ index: Int, cancelBeforeReturn: Bool = false) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureSendFixtureError.unknownOrCompletedRequest(index)
        }
        if cancelBeforeReturn { cancelOnReturn.insert(index) }
        waiter.resume()
    }

    func failCommit(
        _ index: Int,
        error: Error = CaptureSendFixtureError.originalServiceFailure,
        cancelBeforeReturn: Bool = false
    ) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureSendFixtureError.unknownOrCompletedRequest(index)
        }
        if cancelBeforeReturn { cancelOnReturn.insert(index) }
        waiter.resume(throwing: error)
    }

    func completeClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureSendFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureSendFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureSendFixtureError.originalServiceFailure)
    }

    var pendingCount: Int { obtainWaiters.count + commitWaiters.count + clearWaiters.count }

    func retire() {
        retired = true
        let obtains = Array(obtainWaiters.values)
        let commits = Array(commitWaiters.values)
        let clears = Array(clearWaiters.values)
        obtainWaiters.removeAll()
        commitWaiters.removeAll()
        clearWaiters.removeAll()
        for waiter in obtains { waiter.resume(throwing: CancellationError()) }
        for waiter in commits { waiter.resume(throwing: CancellationError()) }
        for waiter in clears { waiter.resume(throwing: CancellationError()) }
    }
}

private final class CaptureSendDocuments: OpenedDocumentsProviderProtocol, @unchecked Sendable {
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
            details: CaptureSendService.details(spaceId: spaceId, objectId: objectId)
        )
        document.mockSpaceId = spaceId
        document.stubEmptyCaptureBody()
        documents.append(document)
        return document
    }

    func setDocument(objectId: String, spaceId: String, mode: DocumentMode) -> any SetDocumentProtocol {
        fatalError("Quick Capture must not open a set document")
    }
}

private final class CaptureSendRecency: SpaceRecencyStorageProtocol, @unchecked Sendable {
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

private final class CaptureSendSpaces: ParticipantSpacesStorageProtocol, Sendable {
    var allParticipantSpaces: [ParticipantSpaceViewData] { [] }
    var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        Just(allParticipantSpaces).eraseToAnyPublisher()
    }
    var spaceSharingInfo: SpaceSharingInfo? { nil }
    func startSubscription() async { }
    func stopSubscription() async { }
}
