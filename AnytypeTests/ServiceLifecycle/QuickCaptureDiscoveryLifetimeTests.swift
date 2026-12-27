import Foundation
import XCTest
import Combine
import Services
@testable import Anytype

/// ORIGINAL App-host consumer cases. These cases use original coordinator
/// callbacks and protocol continuations; source delivery is not runtime proof.
/// Swift/App/native/mounted SwiftUI execution remains NOT_RUN until allocated.
@MainActor
final class QuickCaptureDiscoveryLifetimeTests: XCTestCase {
    func testAlreadyCancelledCallerDoesNotDispatchDiscovery() async throws {
        try await withFixture { fixture in
            let entry = fixture.run { [model = fixture.model] in
                withUnsafeCurrentTask { $0?.cancel() }
                await model.discoverDrafts()
            }
            try await fixture.waitForAttempt(entry)
            XCTAssertTrue(fixture.service.requests(of: .discover).isEmpty)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
        }
    }

    func testDismissedSheetDoesNotAdmitAnotherDiscoveryCaller() async throws {
        try await withFixture { fixture in
            await fixture.model.onDismiss()
            let entry = fixture.startDiscovery()
            try await fixture.waitForAttempt(entry)
            XCTAssertTrue(fixture.service.requests(of: .discover).isEmpty)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
        }
    }

    func testPublishedSheetDoesNotAdmitAnotherDiscoveryCaller() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let send = try await fixture.startSend()
            try fixture.service.completeCommit(send.request.index)
            try await fixture.waitForAttempt(send.attempt)
            XCTAssertTrue(fixture.model.hasPublished)
            let entry = fixture.startDiscovery()
            try await fixture.waitForAttempt(entry)
            XCTAssertTrue(fixture.service.requests(of: .discover).isEmpty)
            XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-source"])
            XCTAssertEqual(fixture.service.committedIds, ["draft-source"])
        }
    }

    func testQueuedCallerEnteringAfterDismissalDoesNotDispatch() async throws {
        try await withFixture { fixture in
            let gate = CaptureDiscoveryStartGate()
            defer { gate.release() }
            let queued = fixture.run { [model = fixture.model] in
                await gate.wait()
                await model.discoverDrafts()
            }
            try await fixture.waitUntil { gate.hasWaiter }
            await fixture.model.onDismiss()
            gate.release()
            try await fixture.waitForAttempt(queued)
            XCTAssertTrue(fixture.service.requests(of: .discover).isEmpty)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
        }
    }

    func testCompleteSnapshotReplacesPreviousDiscoveredSpaces() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            try fixture.completeDiscovery(first.request, spaces: ["first", "retired"])
            try await fixture.waitForIndicators(["first", "retired"])
            let next = try await fixture.discover()
            try await fixture.waitForAttempt(first.attempt)
            try fixture.completeDiscovery(next.request, spaces: ["new"])
            try await fixture.waitForIndicators(["new"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 2)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.service.requests(of: .obtain).isEmpty)
        }
    }

    func testIncompleteSnapshotUnionsPreviouslyKnownSpaces() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            try fixture.completeDiscovery(first.request, spaces: ["known"])
            try await fixture.waitForIndicators(["known"])
            let next = try await fixture.discover()
            try fixture.completeDiscovery(next.request, spaces: ["partial"], isComplete: false)
            try await fixture.waitForIndicators(["known", "partial"])
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testEmptyIncompleteSnapshotRetainsKnownIndicators() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            try fixture.completeDiscovery(first.request, spaces: ["known"])
            try await fixture.waitForIndicators(["known"])
            let next = try await fixture.discover()
            try fixture.completeDiscovery(next.request, spaces: [], isComplete: false)
            try await fixture.settleDiscoveryReturn(next.request)
            XCTAssertEqual(fixture.model.draftSpaceIds, ["known"])
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testEmptyCompleteSnapshotClearsOnlyDiscoveredIndicators() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            try fixture.completeDiscovery(first.request, spaces: ["known"])
            try await fixture.waitForIndicators(["known"])
            let next = try await fixture.discover()
            try fixture.completeDiscovery(next.request, spaces: [])
            try await fixture.waitForIndicators([])
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testEmptyCompleteSnapshotPreservesTheCurrentNonemptyDraftIndicator() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let first = try await fixture.discover()
            try fixture.completeDiscovery(first.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["source", "remote"])
            let next = try await fixture.discover()
            try fixture.completeDiscovery(next.request, spaces: [])
            try await fixture.waitForIndicators(["source"])
            XCTAssertTrue(fixture.model.isNotEmpty)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
        }
    }

    func testOriginalIndexedNameDescriptionAndSnippetDetermineRemoteIndicators() async throws {
        try await withFixture { fixture in
            let discovery = try await fixture.discover()
            let drafts = [
                CaptureDiscoveryService.details(spaceId: "name", objectId: "a", name: "שם"),
                CaptureDiscoveryService.details(spaceId: "description", objectId: "b", name: "", description: "ביאור"),
                CaptureDiscoveryService.details(spaceId: "snippet", objectId: "c", name: "", snippet: "מקור"),
                CaptureDiscoveryService.details(spaceId: "blank", objectId: "d", name: ""),
                CaptureDiscoveryService.details(spaceId: "name", objectId: "e", name: "שם נוסף")
            ]
            try fixture.service.completeDiscovery(discovery.request.index, drafts: drafts, isComplete: true)
            try await fixture.waitForIndicators(["name", "description", "snippet"])
            XCTAssertFalse(fixture.model.draftSpaceIds.contains("blank"))
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
        }
    }

    func testHeldDiscoveryDoesNotDelayOriginalOnAppearLocalLookup() async throws {
        try await withFixture { fixture in
            _ = fixture.spaces.ensure("other")
            _ = fixture.spaces.ensure("source")
            let discovery = try await fixture.discover()
            let opening = fixture.run { [model = fixture.model] in await model.onAppear() }
            let obtain = try await fixture.waitForRequest(.obtain, spaceId: "source")
            XCTAssertEqual(fixture.service.pendingDiscoveryIndices, [discovery.request.index])
            try fixture.service.completeObtain(obtain.index, objectId: "local-source")
            try await fixture.waitForAttempt(opening)
            XCTAssertEqual(fixture.model.editorData?.objectId, "local-source")
            XCTAssertEqual(fixture.model.spaceView?.targetSpaceId, "source")
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            XCTAssertFalse(fixture.model.isProcessing)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["source", "remote"])
        }
    }

    func testDiscoveredOtherSpaceDoesNotChooseTheOpeningSpace() async throws {
        try await withFixture { fixture in
            _ = fixture.spaces.ensure("other")
            _ = fixture.spaces.ensure("source")
            let discovery = try await fixture.discover()
            try fixture.completeDiscovery(discovery.request, spaces: ["other"])
            try await fixture.waitForIndicators(["other"])
            let opening = fixture.run { [model = fixture.model] in await model.onAppear() }
            let obtain = try await fixture.waitForRequest(.obtain, spaceId: "source")
            try fixture.service.completeObtain(obtain.index, objectId: "local-source")
            try await fixture.waitForAttempt(opening)
            XCTAssertEqual(fixture.model.spaceView?.targetSpaceId, "source")
            XCTAssertEqual(fixture.model.pickerSpaces.first?.targetSpaceId, "other")
            XCTAssertEqual(fixture.service.requests(of: .obtain).map(\.spaceId), ["source"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
        }
    }

    func testOrdinaryDiscoveryFailurePreservesIndicatorsWithoutPresentingAToast() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            try fixture.completeDiscovery(first.request, spaces: ["known"])
            try await fixture.waitForIndicators(["known"])
            let next = try await fixture.discover()
            try fixture.service.failDiscovery(next.request.index)
            try await fixture.settleDiscoveryReturn(next.request)
            XCTAssertEqual(fixture.model.draftSpaceIds, ["known"])
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.isFinished(next.attempt))
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 2)
        }
    }

    func testOriginalThreeSecondIntervalIsPreservedAfterSnapshotAndOrdinaryFailure() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            try fixture.completeDiscovery(first.request, spaces: ["known"])
            try await fixture.waitForIndicators(["known"])
            let second = try await fixture.waitForRequest(.discover, after: first.request.index, timeout: .seconds(7))
            let firstCompletion = try XCTUnwrap(fixture.service.discoveryCompletedAt[first.request.index])
            XCTAssertGreaterThanOrEqual(firstCompletion.duration(to: second.startedAt), .seconds(3))
            try fixture.service.failDiscovery(second.index)
            let third = try await fixture.waitForRequest(.discover, after: second.index, timeout: .seconds(7))
            let secondCompletion = try XCTUnwrap(fixture.service.discoveryCompletedAt[second.index])
            XCTAssertGreaterThanOrEqual(secondCompletion.duration(to: third.startedAt), .seconds(3))
            XCTAssertEqual(fixture.model.draftSpaceIds, ["known"])
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 3)
            fixture.cancel(first.attempt)
            try await fixture.waitUntil { third.cancellation.isCancelled }
            try fixture.service.failDiscovery(third.index, error: CancellationError())
            try await fixture.waitForAttempt(first.attempt)
        }
    }

    func testOriginalCancellationErrorTerminatesWithoutAnotherSearch() async throws {
        try await withFixture { fixture in
            let discovery = try await fixture.discover()
            try fixture.service.failDiscovery(discovery.request.index, error: CancellationError())
            try await fixture.waitForAttempt(discovery.attempt)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.pendingCount, 0)
        }
    }

    func testCancellingCurrentCallerSuppressesLateCompleteSnapshot() async throws {
        try await withFixture { fixture in
            let discovery = try await fixture.discover()
            fixture.cancel(discovery.attempt)
            try await fixture.waitUntil { discovery.request.cancellation.isCancelled }
            try await fixture.assertStillPending(discovery.attempt)
            try fixture.completeDiscovery(discovery.request, spaces: ["late"])
            try await fixture.waitForAttempt(discovery.attempt)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
            XCTAssertEqual(fixture.service.cancelledOnReturn[discovery.request.index], true)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
        }
    }

    func testCancellingObserverDuringOriginalPollingSleepFinishesWithoutAnotherSearch() async throws {
        try await withFixture { fixture in
            let discovery = try await fixture.discover()
            try fixture.completeDiscovery(discovery.request, spaces: ["known"])
            try await fixture.waitForIndicators(["known"])
            fixture.cancel(discovery.attempt)
            try await fixture.waitForAttempt(discovery.attempt)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertEqual(fixture.model.draftSpaceIds, ["known"])
            XCTAssertEqual(fixture.service.pendingCount, 0)
        }
    }

    func testRetiredCompleteSnapshotCannotOverwriteTheCurrentObserver() async throws {
        try await assertRetiredResultIgnored(.complete)
    }

    func testRetiredPartialSnapshotCannotUnionIntoTheCurrentObserver() async throws {
        try await assertRetiredResultIgnored(.partial)
    }

    func testRetiredOrdinaryFailureCannotRetireOrRestartTheCurrentObserver() async throws {
        try await assertRetiredResultIgnored(.failure)
    }

    func testCancellingObsoleteCallerDoesNotCancelItsSuccessor() async throws {
        try await withFixture { fixture in
            let old = try await fixture.discover()
            let current = try await fixture.discover()
            XCTAssertTrue(old.request.cancellation.isCancelled)
            fixture.cancel(old.attempt)
            try fixture.completeDiscovery(old.request, spaces: ["obsolete"])
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertFalse(current.request.cancellation.isCancelled)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
            XCTAssertFalse(fixture.isFinished(current.attempt))
            try fixture.completeDiscovery(current.request, spaces: ["current"], isComplete: false)
            try await fixture.waitForIndicators(["current"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 2)
        }
    }

    func testDismissalWaitsForHeldDiscoveryAndRejectsItsLateSnapshot() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { discovery.request.cancellation.isCancelled }
            try await fixture.assertStillPending(dismissal)
            XCTAssertEqual(fixture.service.pendingDiscoveryIndices, [discovery.request.index])
            try fixture.completeDiscovery(discovery.request, spaces: ["late"])
            try await fixture.waitForAttempt(discovery.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.model.draftSpaceIds, ["source"])
            XCTAssertEqual(fixture.service.cancelledOnReturn[discovery.request.index], true)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertTrue(fixture.model.isInteractionLocked)
        }
    }

    func testDismissalDrainsOlderAndNewestDiscoveryWhenOlderFinishesFirst() async throws {
        try await assertDismissalDrainsBoth(newestFirst: false)
    }

    func testDismissalDrainsOlderAndNewestDiscoveryWhenNewestFinishesFirst() async throws {
        try await assertDismissalDrainsBoth(newestFirst: true)
    }

    func testDismissalRetainsThreeUnfinishedObserversThroughMixedCompletionOrder() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            let middle = try await fixture.discover()
            let latest = try await fixture.discover()
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { latest.request.cancellation.isCancelled }
            XCTAssertTrue(first.request.cancellation.isCancelled)
            XCTAssertTrue(middle.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.service.pendingDiscoveryIndices,
                           [first.request.index, middle.request.index, latest.request.index])
            try fixture.service.failDiscovery(middle.request.index)
            try await fixture.waitForAttempt(middle.attempt)
            try await fixture.assertStillPending(dismissal)
            try fixture.completeDiscovery(latest.request, spaces: ["latest"], isComplete: false)
            try await fixture.waitForAttempt(latest.attempt)
            try await fixture.assertStillPending(dismissal)
            try fixture.completeDiscovery(first.request, spaces: ["old"])
            try await fixture.waitForAttempt(first.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 3)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testRepeatedDismissalCallsBothDrainTheSameUnfinishedObserver() async throws {
        try await withFixture { fixture in
            let discovery = try await fixture.discover()
            let firstDismissal = fixture.dismiss()
            try await fixture.waitUntil { discovery.request.cancellation.isCancelled }
            let secondDismissal = fixture.dismiss()
            try await fixture.assertStillPending(firstDismissal)
            try await fixture.assertStillPending(secondDismissal)
            try fixture.service.failDiscovery(discovery.request.index, error: CancellationError())
            try await fixture.waitForAttempt(discovery.attempt)
            try await fixture.waitForAttempt(firstDismissal)
            try await fixture.waitForAttempt(secondDismissal)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertEqual(fixture.service.pendingCount, 0)
        }
    }

    func testCurrentPositiveSendAcknowledgementRetiresDiscoveryBeforeCreatedCallback() async throws {
        try await assertPublicationRetiresDiscovery(lateCancellation: false)
    }

    func testCurrentPositiveSendAcknowledgementAfterLateCancellationStillRetiresDiscovery() async throws {
        try await assertPublicationRetiresDiscovery(lateCancellation: true)
    }

    func testPublicationRetiresEveryUnfinishedDiscoveryBeforeCreatedCallback() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.discover()
            let current = try await fixture.discover()
            let send = try await fixture.startSend()
            try fixture.service.completeCommit(send.request.index)
            try await fixture.waitForAttempt(send.attempt)
            XCTAssertTrue(fixture.model.hasPublished)
            let cancellation = try XCTUnwrap(fixture.publication.cancellationAtCreation.first)
            XCTAssertEqual(cancellation[old.request.index], true)
            XCTAssertEqual(cancellation[current.request.index], true)
            XCTAssertEqual(fixture.publication.banners.count, 1)
            XCTAssertEqual(fixture.service.pendingDiscoveryIndices, [old.request.index, current.request.index])
            let dismissal = fixture.dismiss()
            try fixture.completeDiscovery(current.request, spaces: ["current-late"])
            try await fixture.waitForAttempt(current.attempt)
            try await fixture.assertStillPending(dismissal)
            try fixture.service.failDiscovery(old.request.index)
            try await fixture.waitForAttempt(old.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.model.draftSpaceIds, ["source"])
            XCTAssertEqual(fixture.service.committedIds, ["draft-source"])
        }
    }

    func testReplacedOldSendAcknowledgementDoesNotRetireCurrentSheetDiscovery() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let oldSend = try await fixture.startSend()
            try await fixture.open("replacement")
            XCTAssertFalse(fixture.model.isProcessing)
            try fixture.service.completeCommit(oldSend.request.index)
            try await fixture.waitForAttempt(oldSend.attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[oldSend.request.index], true)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["replacement", "remote"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
        }
    }

    func testFailedSendKeepsSheetDiscoveryLiveAndPreservesTheCurrentEditor() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let send = try await fixture.startSend()
            try fixture.service.failCommit(send.request.index)
            try await fixture.waitForAttempt(send.attempt)
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["source", "remote"])
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertTrue(fixture.service.committedIds.isEmpty)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testDiscoveryFailureDoesNotClearAnExistingOriginalSendFailureToast() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let send = try await fixture.startSend()
            try fixture.service.failCommit(send.request.index)
            try await fixture.waitForAttempt(send.attempt)
            XCTAssertNotNil(fixture.model.toastBarData)
            try fixture.service.failDiscovery(discovery.request.index)
            try await fixture.settleDiscoveryReturn(discovery.request)
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.model.draftSpaceIds, ["source"])
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            XCTAssertFalse(fixture.isFinished(discovery.attempt))
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
        }
    }

    func testDiscoveryCanPublishWhileTheOriginalSendIsStillBusy() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let send = try await fixture.startSend()
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"], isComplete: false)
            try await fixture.waitForIndicators(["source", "remote"])
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.hasPublished)
            XCTAssertFalse(fixture.isFinished(send.attempt))
            try fixture.service.failCommit(send.request.index)
            try await fixture.waitForAttempt(send.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(discovery.attempt))
        }
    }

    func testPublicDraftReplacementKeepsTheSheetWideDiscoveryLive() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            try await fixture.open("replacement")
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["replacement", "remote"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertFalse(fixture.isFinished(discovery.attempt))
        }
    }

    func testSameDocumentReopenGenerationDoesNotRetireSheetDiscovery() async throws {
        try await withFixture { fixture in
            try await fixture.open("source", objectId: "same-draft")
            let original = try XCTUnwrap(fixture.documents.lastDocument)
            let discovery = try await fixture.discover()
            fixture.documents.reuseOpenedDocument = true
            try await fixture.open("source", objectId: "same-draft")
            XCTAssertTrue(try XCTUnwrap(fixture.documents.lastDocument) === original)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["source", "remote"])
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
        }
    }

    func testClearAcknowledgementResetAndReopenDoNotRetireSheetDiscovery() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let clearing = try await fixture.startClear()
            try fixture.service.completeClear(clearing.request.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clearing.request.index)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["remote"])
            try fixture.service.completeObtain(reopen.index, objectId: "fresh-source")
            try await fixture.waitForAttempt(clearing.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh-source")
            XCTAssertEqual(fixture.model.draftSpaceIds, ["source", "remote"])
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertFalse(fixture.isFinished(discovery.attempt))
        }
    }

    func testClearFailureKeepsOriginalDiscoveryAndEditorAvailable() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let clearing = try await fixture.startClear()
            try fixture.service.failClear(clearing.request.index)
            try await fixture.waitForAttempt(clearing.attempt)
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"], isComplete: false)
            try await fixture.waitForIndicators(["source", "remote"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertTrue(fixture.service.clearedIds.isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
        }
    }

    func testOriginalEmptyDraftSpaceSelectionKeepsDiscoveryThroughItsNestedOpen() async throws {
        try await withFixture { fixture in
            try await fixture.open("source", name: "", markInput: false)
            let discovery = try await fixture.discover()
            fixture.documents.nextName = "טיוטת יעד"
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let obtain = try await fixture.waitForRequest(.obtain, after: previous, spaceId: "target")
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.service.completeObtain(obtain.index, objectId: "target-draft", name: "טיוטת יעד")
            try await fixture.waitForAttempt(selection)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .inspect).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["target", "remote"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testOriginalTypedDraftMoveFailureKeepsDiscoveryAcrossNestedGeneration() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "target")
            try fixture.service.completeInspection(inspection.index, hasContent: false)
            let move = try await fixture.waitForRequest(.move, after: inspection.index, spaceId: "target")
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.service.failMove(move.index)
            try await fixture.waitForAttempt(selection)
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["source", "remote"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertEqual(fixture.service.requests(of: .move).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
        }
    }

    func testNewCallerCanRestartAfterTheOriginalCancellationErrorCompletes() async throws {
        try await withFixture { fixture in
            let first = try await fixture.discover()
            try fixture.service.failDiscovery(first.request.index, error: CancellationError())
            try await fixture.waitForAttempt(first.attempt)
            let restarted = try await fixture.discover()
            XCTAssertFalse(restarted.request.cancellation.isCancelled)
            try fixture.completeDiscovery(restarted.request, spaces: ["recovered"])
            try await fixture.waitForIndicators(["recovered"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 2)
            XCTAssertFalse(fixture.isFinished(restarted.attempt))
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    private enum RetiredResult { case complete, partial, failure }

    private func assertRetiredResultIgnored(_ result: RetiredResult) async throws {
        try await withFixture { fixture in
            let old = try await fixture.discover()
            let current = try await fixture.discover()
            XCTAssertTrue(old.request.cancellation.isCancelled)
            XCTAssertFalse(current.request.cancellation.isCancelled)
            switch result {
            case .complete: try fixture.completeDiscovery(old.request, spaces: ["obsolete"])
            case .partial: try fixture.completeDiscovery(old.request, spaces: ["obsolete"], isComplete: false)
            case .failure: try fixture.service.failDiscovery(old.request.index)
            }
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(current.request.cancellation.isCancelled)
            XCTAssertFalse(fixture.isFinished(current.attempt))
            try fixture.completeDiscovery(current.request, spaces: ["current"])
            try await fixture.waitForIndicators(["current"])
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 2)
            XCTAssertEqual(fixture.service.cancelledOnReturn[old.request.index], true)
        }
    }

    private func assertDismissalDrainsBoth(newestFirst: Bool) async throws {
        try await withFixture { fixture in
            let old = try await fixture.discover()
            let current = try await fixture.discover()
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { current.request.cancellation.isCancelled }
            XCTAssertTrue(old.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.service.pendingDiscoveryIndices, [old.request.index, current.request.index])
            try await fixture.assertStillPending(dismissal)
            let first = newestFirst ? current : old
            let last = newestFirst ? old : current
            try fixture.completeDiscovery(first.request, spaces: ["first-late"], isComplete: false)
            try await fixture.waitForAttempt(first.attempt)
            try await fixture.assertStillPending(dismissal)
            XCTAssertEqual(fixture.service.pendingDiscoveryIndices, [last.request.index])
            try fixture.service.failDiscovery(last.request.index)
            try await fixture.waitForAttempt(last.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertTrue(fixture.model.draftSpaceIds.isEmpty)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 2)
            XCTAssertEqual(fixture.service.pendingCount, 0)
        }
    }

    private func assertPublicationRetiresDiscovery(lateCancellation: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let discovery = try await fixture.discover()
            let send = try await fixture.startSend()
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            XCTAssertTrue(fixture.model.isProcessing)
            fixture.service.cancelCommitAfterAcknowledgement = lateCancellation
            try fixture.service.completeCommit(send.request.index)
            try await fixture.waitForAttempt(send.attempt)
            XCTAssertTrue(fixture.model.hasPublished)
            XCTAssertEqual(fixture.service.cancelledOnReturn[send.request.index], lateCancellation)
            XCTAssertEqual(fixture.service.committedIds, ["draft-source"])
            XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-source"])
            XCTAssertEqual(fixture.publication.banners.map(\.spaceId), ["source"])
            XCTAssertEqual(fixture.publication.cancellationAtCreation.first?[discovery.request.index], true)
            XCTAssertTrue(discovery.request.cancellation.isCancelled)
            XCTAssertFalse(fixture.isFinished(discovery.attempt))
            try fixture.completeDiscovery(discovery.request, spaces: ["late"], isComplete: false)
            try await fixture.waitForAttempt(discovery.attempt)
            XCTAssertEqual(fixture.model.draftSpaceIds, ["source"])
            XCTAssertEqual(fixture.service.requests(of: .commit).count, 1)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    private func withFixture(
        _ body: @MainActor (CaptureDiscoveryFixture) async throws -> Void
    ) async throws {
        let fixture = CaptureDiscoveryFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original discovery fixture did not drain: \(error)") }
            throw error
        }
    }
}

@MainActor
private final class CaptureDiscoveryStartGate {
    private var isReleased = false
    private var continuation: CheckedContinuation<Void, Never>?
    var hasWaiter: Bool { continuation != nil }

    func wait() async {
        guard !isReleased else { return }
        await withCheckedContinuation { continuation = $0 }
    }

    func release() {
        isReleased = true
        let pending = continuation
        continuation = nil
        pending?.resume()
    }
}

private enum CaptureDiscoveryFixtureError: Error {
    case timeout
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
}

/// Track the actual Task created by an unchanged original Void API. The
/// inherited lifetime ends only when that task has actually completed.
private enum CaptureDiscoveryTaskScope {
    @TaskLocal static var lifetime: CaptureDiscoveryLifetime?
}

private final class CaptureDiscoveryLifetime: Sendable {
    private let completion: CaptureDiscoveryCompletion
    init(_ completion: CaptureDiscoveryCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class CaptureDiscoveryCompletion: @unchecked Sendable {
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

/// Cancellation is observable independently of finishing the held original RPC.
private final class CaptureDiscoveryCancellation: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false
    var isCancelled: Bool {
        lock.lock()
        defer { lock.unlock() }
        return cancelled
    }
    func cancel() {
        lock.lock()
        defer { lock.unlock() }
        cancelled = true
    }
}

@MainActor
private final class CaptureDiscoveryPublication {
    private(set) var banners: [QuickCaptureCreatedBanner] = []
    private(set) var cancellationAtCreation: [[Int: Bool]] = []

    func record(_ banner: QuickCaptureCreatedBanner, service: CaptureDiscoveryService) {
        banners.append(banner)
        cancellationAtCreation.append(Dictionary(uniqueKeysWithValues:
            service.requests(of: .discover).map { ($0.index, $0.cancellation.isCancelled) }
        ))
    }
}

@MainActor
private final class CaptureDiscoveryFixture {
    struct Attempt {
        let task: Task<Void, Never>?
        let completion: CaptureDiscoveryCompletion
    }

    let service: CaptureDiscoveryService
    let documents: CaptureDiscoveryDocuments
    let spaces: CaptureDiscoverySpaces
    let recency: CaptureDiscoveryRecency
    let publication: CaptureDiscoveryPublication
    let model: QuickCaptureCoordinatorViewModel
    private var attempts: [Attempt] = []
    private var closing = false
    private var closed = false
    private(set) var dismissalEntered = false

    init() {
        // Use the original hosted App singleton setup before scoped Factory
        // registrations. Do not replace or reconfigure analytics/type globals.
        _ = ObjectTypeProvider.shared
        _ = AnytypeAnalytics.instance()
        let service = CaptureDiscoveryService()
        let documents = CaptureDiscoveryDocuments()
        let spaces = CaptureDiscoverySpaces()
        let recency = CaptureDiscoveryRecency()
        let publication = CaptureDiscoveryPublication()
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
        Container.shared.quickCaptureTypeSuggestionService.register { CaptureDiscoverySuggestions() }
        model = QuickCaptureCoordinatorViewModel { publication.record($0, service: service) }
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
        let expectedId = objectId ?? "draft-\(spaceId)"
        try service.completeObtain(request.index, objectId: expectedId, name: name)
        try await waitForAttempt(attempt)
        XCTAssertEqual(Array(try XCTUnwrap(model.editorData?.spaceId).utf8), Array(spaceId.utf8))
        XCTAssertEqual(Array(try XCTUnwrap(model.editorData?.objectId).utf8), Array(expectedId.utf8))
        XCTAssertEqual(Array(try XCTUnwrap(model.spaceView?.targetSpaceId).utf8), Array(spaceId.utf8))
        if markInput { model.onUserInput() }
        return attempt
    }

    func startDiscovery() -> Int {
        run { [model] in await model.discoverDrafts() }
    }

    func discover() async throws -> (attempt: Int, request: CaptureDiscoveryService.Request) {
        let previous = service.lastRequestIndex
        let attempt = startDiscovery()
        let request = try await waitForRequest(.discover, after: previous)
        return (attempt, request)
    }

    func startSend() async throws -> (attempt: Int, request: CaptureDiscoveryService.Request) {
        let previous = service.lastRequestIndex
        let attempt = trackVoid { model.onTapSend() }
        let request = try await waitForRequest(.commit, after: previous)
        return (attempt, request)
    }

    func startClear() async throws -> (attempt: Int, request: CaptureDiscoveryService.Request) {
        model.onTapClearDraft()
        let review = try XCTUnwrap(model.pendingClearDraftConfirmation)
        let previous = service.lastRequestIndex
        let attempt = track(try XCTUnwrap(model.onConfirmClearDraft(review)))
        let request = try await waitForRequest(.clear, after: previous)
        return (attempt, request)
    }

    func select(_ spaceId: String) -> Int {
        let selected = spaces.ensure(spaceId)
        return trackVoid { model.onSelectSpace(selected) }
    }

    private func trackVoid(_ body: () -> Void) -> Int {
        let completion = CaptureDiscoveryCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: nil, completion: completion))
        CaptureDiscoveryTaskScope.$lifetime.withValue(CaptureDiscoveryLifetime(completion)) {
            body()
        }
        return index
    }

    func run(_ body: @escaping @MainActor () async -> Void) -> Int {
        track(Task { await body() })
    }

    private func track(_ task: Task<Void, Never>) -> Int {
        let completion = CaptureDiscoveryCompletion()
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

    func waitUntil(
        timeout: Duration = .seconds(5),
        _ condition: @MainActor () -> Bool
    ) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: timeout)
        while !condition() {
            guard clock.now < deadline else { throw CaptureDiscoveryFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil { self.isFinished(index) }
    }

    // A bounded scheduling observation while the original RPC is held.
    // This is not a production timeout, cancellation deadline or latency claim.
    func assertStillPending(_ index: Int, file: StaticString = #filePath, line: UInt = #line) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .milliseconds(30))
        while clock.now < deadline {
            if isFinished(index) {
                XCTFail("Caller finished while an owned original discovery RPC was held", file: file, line: line)
                return
            }
            try await Task.sleep(for: .milliseconds(5))
        }
        XCTAssertFalse(isFinished(index), file: file, line: line)
    }

    func waitForRequest(
        _ kind: CaptureDiscoveryService.Kind,
        after index: Int = -1,
        spaceId: String? = nil,
        timeout: Duration = .seconds(5)
    ) async throws -> CaptureDiscoveryService.Request {
        try await waitUntil(timeout: timeout) {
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

    func settleDiscoveryReturn(_ request: CaptureDiscoveryService.Request) async throws {
        try await waitUntil { self.service.returnedDiscoveries.contains(request.index) }
        // Allow the original consumer continuation to process this completed RPC.
        // Positive state assertions below still wait for their observable value.
        await Task.yield()
        try await Task.sleep(for: .milliseconds(5))
    }

    func completeDiscovery(
        _ request: CaptureDiscoveryService.Request,
        spaces: [String],
        isComplete: Bool = true
    ) throws {
        let drafts = spaces.enumerated().map { index, spaceId in
            CaptureDiscoveryService.details(spaceId: spaceId, objectId: "discovered-\(index)-\(spaceId)")
        }
        try service.completeDiscovery(request.index, drafts: drafts, isComplete: isComplete)
    }

    func waitForIndicators(_ expected: Set<String>) async throws {
        try await waitUntil { self.model.draftSpaceIds == expected }
        XCTAssertEqual(model.draftSpaceIds, expected)
    }

    func close() async throws {
        guard !closed else { return }
        if !closing {
            closing = true
            _ = dismiss()
            for attempt in attempts { attempt.task?.cancel() }
            // Complete every fixture-controlled original suspension before
            // awaiting callers. Restore Factory only after actual completion.
            service.retire()
        }
        for index in attempts.indices { try await waitForAttempt(index) }
        XCTAssertEqual(service.pendingCount, 0)
        Container.shared.manager.pop()
        closed = true
    }
}

/// Controlled ORIGINAL service-protocol completions. A held RPC deliberately
/// need not finish when cancellation is signalled; no native implementation,
/// durability, permission or cancellation rollback is simulated here.
@MainActor
private final class CaptureDiscoveryService: QuickCaptureServiceProtocol {
    enum Kind: Equatable { case discover, obtain, clear, commit, inspect, move, cleanup }
    struct Request {
        let index: Int
        let kind: Kind
        let spaceId: String
        let objectId: String?
        let cancellation: CaptureDiscoveryCancellation
        let startedAt: ContinuousClock.Instant
    }

    private(set) var returnedDiscoveries = Set<Int>()
    private(set) var discoveryCompletedAt: [Int: ContinuousClock.Instant] = [:]
    private(set) var cancelledOnReturn: [Int: Bool] = [:]
    private(set) var committedIds: [String] = []
    private(set) var clearedIds: [String] = []
    var cancelCommitAfterAcknowledgement = false
    private var recordedRequests: [Request] = []
    private var discoveryWaiters: [Int: CheckedContinuation<QuickCaptureDraftDiscovery, Error>] = [:]
    private var obtainWaiters: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var clearWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var commitWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var inspectionWaiters: [Int: CheckedContinuation<Bool, Error>] = [:]
    private var moveWaiters: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var retired = false

    nonisolated func lastCaptureSpaceId() -> String? { "source" }

    var lastRequestIndex: Int { recordedRequests.last?.index ?? -1 }
    func requests(of kind: Kind) -> [Request] { recordedRequests.filter { $0.kind == kind } }

    private func record(_ kind: Kind, spaceId: String, objectId: String? = nil) throws -> Request {
        guard !retired else { throw CancellationError() }
        let request = Request(
            index: recordedRequests.count, kind: kind, spaceId: spaceId, objectId: objectId,
            cancellation: CaptureDiscoveryCancellation(), startedAt: ContinuousClock().now
        )
        recordedRequests.append(request)
        return request
    }

    nonisolated static func details(
        spaceId: String,
        objectId: String,
        name: String = "טיוטה e\u{0301} 😀",
        description: String = "",
        snippet: String = ""
    ) -> ObjectDetails {
        ObjectDetails(id: objectId, values: [
            "spaceId": spaceId.protobufValue,
            "name": name.protobufValue,
            "description": description.protobufValue,
            "snippet": snippet.protobufValue
        ])
    }

    func discoverDrafts() async throws -> QuickCaptureDraftDiscovery {
        let request = try record(.discover, spaceId: "")
        let cancellation = request.cancellation
        defer {
            returnedDiscoveries.insert(request.index)
            cancelledOnReturn[request.index] = Task.isCancelled
        }
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { discoveryWaiters[request.index] = $0 }
        } onCancel: {
            cancellation.cancel()
        }
    }

    func obtainDraft(spaceId: String) async throws -> ObjectDetails {
        let request = try record(.obtain, spaceId: spaceId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { obtainWaiters[request.index] = $0 }
    }

    func clearDraft(objectId: String, spaceId: String) async throws {
        let request = try record(.clear, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        try await withCheckedThrowingContinuation { clearWaiters[request.index] = $0 }
        clearedIds.append(objectId)
    }

    func commitDraft(objectId: String, spaceId: String) async throws {
        let request = try record(.commit, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        try await withCheckedThrowingContinuation { commitWaiters[request.index] = $0 }
        committedIds.append(objectId)
        if cancelCommitAfterAcknowledgement {
            withUnsafeCurrentTask { $0?.cancel() }
        }
    }

    func hasDraftWithContent(spaceId: String) async throws -> Bool {
        let request = try record(.inspect, spaceId: spaceId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { inspectionWaiters[request.index] = $0 }
    }

    func moveDraft(objectId: String, from sourceSpaceId: String, to targetSpaceId: String) async throws -> ObjectDetails {
        let request = try record(.move, spaceId: targetSpaceId, objectId: objectId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        return try await withCheckedThrowingContinuation { moveWaiters[request.index] = $0 }
    }

    func deleteDraftIfEmpty(objectId: String, spaceId: String) async throws -> Bool {
        _ = try record(.cleanup, spaceId: spaceId, objectId: objectId)
        // Preserve the original service's conservative no-deletion result.
        return false
    }

    func completeDiscovery(_ index: Int, drafts: [ObjectDetails], isComplete: Bool) throws {
        guard let waiter = discoveryWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        discoveryCompletedAt[index] = ContinuousClock().now
        waiter.resume(returning: QuickCaptureDraftDiscovery(drafts: drafts, isComplete: isComplete))
    }

    func failDiscovery(_ index: Int, error: Error = CaptureDiscoveryFixtureError.originalServiceFailure) throws {
        guard let waiter = discoveryWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        discoveryCompletedAt[index] = ContinuousClock().now
        waiter.resume(throwing: error)
    }

    func completeObtain(_ index: Int, objectId: String, name: String = "טיוטה e\u{0301} 😀") throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: Self.details(spaceId: recordedRequests[index].spaceId, objectId: objectId, name: name))
    }

    func failObtain(_ index: Int, error: Error = CaptureDiscoveryFixtureError.originalServiceFailure) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: error)
    }

    func completeClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureDiscoveryFixtureError.originalServiceFailure)
    }

    func completeCommit(_ index: Int) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failCommit(_ index: Int) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureDiscoveryFixtureError.originalServiceFailure)
    }

    func completeInspection(_ index: Int, hasContent: Bool) throws {
        guard let waiter = inspectionWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: hasContent)
    }

    func failMove(_ index: Int) throws {
        guard let waiter = moveWaiters.removeValue(forKey: index) else {
            throw CaptureDiscoveryFixtureError.unknownOrCompletedRequest(index)
        }
        // The existing native conditional deletion contract is still absent.
        // Exercise original recovery; never fabricate successful native move.
        waiter.resume(throwing: QuickCaptureError.sourceDeletionUnverified)
    }

    var pendingCount: Int {
        discoveryWaiters.count + obtainWaiters.count + clearWaiters.count +
            commitWaiters.count + inspectionWaiters.count + moveWaiters.count
    }

    var pendingDiscoveryIndices: Set<Int> { Set(discoveryWaiters.keys) }

    func retire() {
        retired = true
        let discoveries = Array(discoveryWaiters.values)
        let obtains = Array(obtainWaiters.values)
        let clears = Array(clearWaiters.values)
        let commits = Array(commitWaiters.values)
        let inspections = Array(inspectionWaiters.values)
        let moves = Array(moveWaiters.values)
        discoveryWaiters.removeAll()
        obtainWaiters.removeAll()
        clearWaiters.removeAll()
        commitWaiters.removeAll()
        inspectionWaiters.removeAll()
        moveWaiters.removeAll()
        for waiter in discoveries { waiter.resume(throwing: CancellationError()) }
        for waiter in obtains { waiter.resume(throwing: CancellationError()) }
        for waiter in clears { waiter.resume(throwing: CancellationError()) }
        for waiter in commits { waiter.resume(throwing: CancellationError()) }
        for waiter in inspections { waiter.resume(throwing: CancellationError()) }
        for waiter in moves { waiter.resume(throwing: CancellationError()) }
    }
}

private final class CaptureDiscoveryDocuments: OpenedDocumentsProviderProtocol, @unchecked Sendable {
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
            details: CaptureDiscoveryService.details(spaceId: spaceId, objectId: objectId, name: name)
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

private final class CaptureDiscoverySpaces: ParticipantSpacesStorageProtocol, @unchecked Sendable {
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

private final class CaptureDiscoveryRecency: SpaceRecencyStorageProtocol, @unchecked Sendable {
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

private final class CaptureDiscoverySuggestions: QuickCaptureTypeSuggestionServiceProtocol, Sendable {
    var isAvailable: Bool { false }
    func prewarm() { }
    func suggestType(text: String, typeNames: [String]) async -> String? { nil }
}
