import Foundation
import XCTest
import Combine
import Services
import ProtobufMessages
@testable import Anytype

/// ORIGINAL App-host consumer cases. These controlled original protocol events
/// qualify source behavior only when run in the actual target. App/native/SwiftUI
/// execution remains NOT_RUN at source delivery; no native durability is implied.
@MainActor
final class QuickCaptureSubscriptionLifetimeTests: XCTestCase {
    func testOriginalOpenedDocumentRefinesContentAndPublishesInitialSyncStatus() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source", name: "", snapshotName: "search snapshot")
            XCTAssertTrue(fixture.model.isNotEmpty)
            let observer = fixture.observeDirect()
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.model.isNotEmpty)
            XCTAssertEqual(fixture.model.syncStatusData, SyncStatusData(
                status: .synced, networkId: "subscription-test-network", isHidden: false
            ))
            XCTAssertEqual(document.events.requestedUpdates, [[.syncStatus]])
            XCTAssertFalse(fixture.isFinished(observer))
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
        }
    }

    func testUnopenedDocumentDoesNotFabricateInitialContentOrStatus() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source", name: "", snapshotName: "search snapshot", opened: false)
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            XCTAssertTrue(fixture.model.isNotEmpty)
            XCTAssertNil(fixture.model.syncStatusData)
            XCTAssertFalse(fixture.isFinished(observer))
            XCTAssertEqual(document.events.snapshot(.content).active, 1)
            XCTAssertEqual(document.events.snapshot(.status).active, 1)
        }
    }

    func testOriginalGeneralUpdateAfterOpeningFeedsBothConsumers() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source", name: "", snapshotName: "", opened: false)
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.model.isNotEmpty)
            XCTAssertNil(fixture.model.syncStatusData)
            document.finishOpening(name: "תוכן חדש", status: .syncing)
            try await fixture.waitForPair(document)
            XCTAssertTrue(fixture.model.isNotEmpty)
            XCTAssertEqual(fixture.model.syncStatusData?.status, .syncing)
            XCTAssertTrue(fixture.model.draftSpaceIds.contains("source"))
        }
    }

    func testLiveOriginalContentUpdatesTheDraftIndicatorWithoutDeletingIt() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source", name: "", snapshotName: "")
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.model.isNotEmpty)
            XCTAssertFalse(fixture.model.draftSpaceIds.contains("source"))
            document.publishContent("חידוש e\u{0301} 😀")
            try await fixture.waitForPair(document)
            XCTAssertTrue(fixture.model.isNotEmpty)
            XCTAssertTrue(fixture.model.draftSpaceIds.contains("source"))
            document.publishContent("")
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.model.isNotEmpty)
            // Preserve the original conservative indicator behavior.
            XCTAssertTrue(fixture.model.draftSpaceIds.contains("source"))
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testLiveSyncStatusUsesTheOriginalAccountNetworkValue() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document)
            XCTAssertEqual(fixture.model.syncStatusData, SyncStatusData(
                status: .offline, networkId: fixture.account.account.info.networkId, isHidden: false
            ))
            XCTAssertEqual(fixture.account.account.info.networkId, "subscription-test-network")
            XCTAssertNil(fixture.account.editorWriteLifetime)
        }
    }

    func testOriginalNilSyncStatusPreservesThePreviousDisplayValue() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            let previous = try XCTUnwrap(fixture.model.syncStatusData)
            document.publishStatus(nil)
            try await fixture.waitForPair(document)
            XCTAssertEqual(fixture.model.syncStatusData, previous)
            XCTAssertEqual(document.events.snapshot(.status).active, 1)
        }
    }

    func testObservationDoesNotCommitMoveClearOrCloseTheOriginalDocument() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            document.publishContent("טקסט חי")
            document.publishStatus(.syncing)
            try await fixture.waitForPair(document)
            fixture.cancel(observer)
            try await fixture.waitForAttempt(observer)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            XCTAssertEqual(document.events.closeCount, 0)
            XCTAssertEqual(document.events.snapshot(.content).active, 0)
            XCTAssertEqual(document.events.snapshot(.status).active, 0)
        }
    }

    func testDifferentObjectReplacementRetiresOldStreamsBeforeCurrentPublication() async throws {
        try await withFixture { fixture in
            let old = try await fixture.open("source", objectId: "old")
            let oldObserver = fixture.observeCurrent()
            try await fixture.waitForPair(old)
            let current = try await fixture.open("source", objectId: "current", status: .syncing)
            try await fixture.waitForAttempt(oldObserver)
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(current)
            old.publishContent("")
            old.publishStatus(.error)
            XCTAssertTrue(fixture.model.isNotEmpty)
            XCTAssertEqual(fixture.model.syncStatusData?.status, .syncing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "current")
            XCTAssertEqual(old.events.snapshot(.content).active, 0)
            XCTAssertEqual(old.events.snapshot(.status).active, 0)
        }
    }

    func testSameObjectIdWithNewDocumentInstanceCreatesANewObservationKey() async throws {
        try await withFixture { fixture in
            let old = try await fixture.open("source", objectId: "same-id")
            let oldKey = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            let oldObserver = fixture.observeCurrent()
            try await fixture.waitForPair(old)
            let current = try await fixture.open("source", objectId: "same-id", status: .offline)
            XCTAssertNotEqual(ObjectIdentifier(old), ObjectIdentifier(current))
            XCTAssertNotEqual(fixture.model.draftSubscriptionKey, oldKey)
            XCTAssertEqual(fixture.model.editorData?.objectId, "same-id")
            try await fixture.waitForAttempt(oldObserver)
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(current)
            old.publishStatus(.error)
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
            XCTAssertEqual(current.events.snapshot(.content).active, 1)
        }
    }

    func testSameObjectIdInAnotherSpaceRetiresTheOriginalSpaceObservation() async throws {
        try await withFixture { fixture in
            let old = try await fixture.open("source", objectId: "same-id")
            let oldObserver = fixture.observeCurrent()
            try await fixture.waitForPair(old)
            let current = try await fixture.open("target", objectId: "same-id", status: .syncing)
            try await fixture.waitForAttempt(oldObserver)
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(current)
            old.publishStatus(.error)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "target")
            XCTAssertEqual(fixture.model.spaceView?.targetSpaceId, "target")
            XCTAssertEqual(fixture.model.syncStatusData?.status, .syncing)
            XCTAssertEqual(old.events.snapshot(.status).active, 0)
        }
    }

    func testCanonicalEquivalentObjectBytesCannotReuseAFrozenRequest() async throws {
        try await withFixture { fixture in
            let original = "caf\u{00e9}"
            let changed = "cafe\u{0301}"
            XCTAssertEqual(original, changed)
            XCTAssertNotEqual(Array(original.utf8), Array(changed.utf8))
            let document = try await fixture.open("source", objectId: original)
            let key = fixture.model.draftSubscriptionKey
            document.mockObjectId = changed
            let rejected = fixture.observe(key: key)
            try await fixture.waitForAttempt(rejected)
            XCTAssertEqual(document.events.snapshot(.content).started, 0)
            XCTAssertEqual(document.events.snapshot(.status).started, 0)
        }
    }

    func testCanonicalEquivalentSpaceBytesCannotReuseAFrozenRequest() async throws {
        try await withFixture { fixture in
            let original = "caf\u{00e9}"
            let changed = "cafe\u{0301}"
            XCTAssertEqual(original, changed)
            XCTAssertNotEqual(Array(original.utf8), Array(changed.utf8))
            let document = try await fixture.open(original)
            let key = fixture.model.draftSubscriptionKey
            document.mockSpaceId = changed
            let rejected = fixture.observe(key: key)
            try await fixture.waitForAttempt(rejected)
            XCTAssertEqual(document.events.snapshot(.content).started, 0)
            XCTAssertEqual(document.events.snapshot(.status).started, 0)
        }
    }

    func testMissingCurrentEditorRejectsTheCapturedRequestBeforeSubscription() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let key = fixture.model.draftSubscriptionKey
            fixture.model.editorData = nil
            let rejected = fixture.observe(key: key)
            try await fixture.waitForAttempt(rejected)
            XCTAssertEqual(document.events.snapshot(.content).started, 0)
            XCTAssertEqual(document.events.snapshot(.status).started, 0)
        }
    }

    func testSelectedSpaceMismatchRejectsTheCapturedRequestBeforeSubscription() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let key = fixture.model.draftSubscriptionKey
            fixture.model.spaceView = fixture.spaces.ensure("other")
            let rejected = fixture.observe(key: key)
            try await fixture.waitForAttempt(rejected)
            XCTAssertEqual(document.events.snapshot(.content).started, 0)
            XCTAssertEqual(document.events.snapshot(.status).started, 0)
        }
    }

    func testQueuedOldViewKeyCannotAttachToTheNewCurrentDocument() async throws {
        try await withFixture { fixture in
            let old = try await fixture.open("source", objectId: "same-id")
            let oldKey = fixture.model.draftSubscriptionKey
            let current = try await fixture.open("source", objectId: "same-id")
            let rejected = fixture.observe(key: oldKey)
            try await fixture.waitForAttempt(rejected)
            XCTAssertEqual(old.events.snapshot(.content).started, 0)
            XCTAssertEqual(current.events.snapshot(.content).started, 0)
            XCTAssertEqual(current.events.snapshot(.status).started, 0)
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(current)
            XCTAssertEqual(current.events.snapshot(.content).active, 1)
        }
    }

    func testSecondCallerRetiresThePreviousPairWithoutChangingTheSourceKey() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let key = fixture.model.draftSubscriptionKey
            let first = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            let second = fixture.observeCurrent()
            try await fixture.waitForPair(document, started: 2)
            try await fixture.waitForAttempt(first)
            XCTAssertEqual(fixture.model.draftSubscriptionKey, key)
            XCTAssertFalse(fixture.isFinished(second))
            XCTAssertEqual(document.events.snapshot(.content).cancelled, 1)
            XCTAssertEqual(document.events.snapshot(.status).cancelled, 1)
        }
    }

    func testCancellingRetiredCallerLeavesTheCurrentPairLive() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let first = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            let second = fixture.observeCurrent()
            try await fixture.waitForPair(document, started: 2)
            fixture.cancel(first)
            try await fixture.waitForAttempt(first)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document, started: 2)
            XCTAssertFalse(fixture.isFinished(second))
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
            XCTAssertEqual(document.events.snapshot(.status).active, 1)
        }
    }

    func testContentStreamCompletionCancelsAndDrainsItsStatusSibling() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            document.finishContent()
            try await fixture.waitForAttempt(observer)
            XCTAssertEqual(document.events.snapshot(.content).completed, 1)
            XCTAssertEqual(document.events.snapshot(.status).cancelled, 1)
            XCTAssertEqual(document.events.snapshot(.content).active, 0)
            XCTAssertEqual(document.events.snapshot(.status).active, 0)
        }
    }

    func testStatusStreamCompletionCancelsAndDrainsItsContentSibling() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            document.finishStatus()
            try await fixture.waitForAttempt(observer)
            XCTAssertEqual(document.events.snapshot(.status).completed, 1)
            XCTAssertEqual(document.events.snapshot(.content).cancelled, 1)
            XCTAssertEqual(document.events.snapshot(.content).active, 0)
            XCTAssertEqual(document.events.snapshot(.status).active, 0)
        }
    }

    func testCancellingBeforeAnyOriginalEmissionRetiresBothConsumers() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source", opened: false)
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            fixture.cancel(observer)
            try await fixture.waitForAttempt(observer)
            XCTAssertNil(fixture.model.syncStatusData)
            XCTAssertEqual(document.events.snapshot(.content).cancelled, 1)
            XCTAssertEqual(document.events.snapshot(.status).cancelled, 1)
        }
    }

    func testAlreadyCancelledCallerCannotCreateEitherConsumer() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let observer = fixture.observeCurrent()
            fixture.cancel(observer)
            try await fixture.waitForAttempt(observer)
            XCTAssertEqual(document.events.snapshot(.content).started, 0)
            XCTAssertEqual(document.events.snapshot(.status).started, 0)
        }
    }

    func testDismissalRetiresEveryAdmittedPairAndRejectsLaterRequests() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let retainedKey = fixture.model.draftSubscriptionKey
            var observers: [Int] = []
            for count in 1...3 {
                observers.append(fixture.observeCurrent())
                try await fixture.waitForPair(document, started: count)
            }
            let before = fixture.model.syncStatusData
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(dismissal)
            for observer in observers { try await fixture.waitForAttempt(observer) }
            XCTAssertNil(fixture.model.draftSubscriptionKey)
            XCTAssertEqual(document.events.snapshot(.content).active, 0)
            XCTAssertEqual(document.events.snapshot(.status).active, 0)
            let rejected = fixture.observe(key: retainedKey)
            try await fixture.waitForAttempt(rejected)
            document.publishStatus(.error)
            XCTAssertEqual(fixture.model.syncStatusData, before)
            XCTAssertEqual(document.events.snapshot(.content).started, 3)
            XCTAssertEqual(document.events.snapshot(.status).started, 3)
        }
    }

    func testPendingAndFailedSendKeepsTheRefreshedCurrentSourceObserved() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let oldKey = fixture.model.draftSubscriptionKey
            let oldObserver = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            let sending = fixture.send()
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertNotEqual(fixture.model.draftSubscriptionKey, oldKey)
            let currentObserver = fixture.observeCurrent()
            let request = try await fixture.waitForRequest(.commit)
            try await fixture.waitForPair(document, started: 2)
            try await fixture.waitForAttempt(oldObserver)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document, started: 2)
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
            XCTAssertTrue(fixture.model.isProcessing)
            try fixture.service.failCommit(request.index)
            try await fixture.waitForAttempt(sending)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(currentObserver))
            document.publishStatus(.synced)
            try await fixture.waitForPair(document, started: 2)
            XCTAssertEqual(fixture.model.syncStatusData?.status, .synced)
        }
    }

    func testLateCancelledSendFailureDoesNotCancelCurrentObservation() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            try fixture.service.failCommit(request.index, cancelBeforeReturn: true)
            try await fixture.waitForAttempt(sending)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.isFinished(observer))
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
        }
    }

    func testOriginalPositiveAckRetiresObservationBeforeCreatedCallbackEvenAfterLateCancellation() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let sending = fixture.send()
            let request = try await fixture.waitForRequest(.commit)
            let key = fixture.model.draftSubscriptionKey
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            fixture.publication.afterRecord = { [weak model = fixture.model] _ in
                XCTAssertEqual(model?.hasPublished, true)
                XCTAssertNil(model?.draftSubscriptionKey)
                document.publishStatus(.error)
            }
            try fixture.service.completeCommit(request.index, cancelBeforeReturn: true)
            try await fixture.waitForAttempt(sending)
            try await fixture.waitForAttempt(observer)
            XCTAssertTrue(fixture.model.hasPublished)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertEqual(fixture.publication.banners.count, 1)
            XCTAssertEqual(fixture.service.acknowledgedIds, ["draft-source"])
            XCTAssertEqual(fixture.model.syncStatusData?.status, .synced)
            let rejected = fixture.observe(key: key)
            try await fixture.waitForAttempt(rejected)
            XCTAssertEqual(document.events.snapshot(.status).started, 1)
        }
    }

    func testFailedClearBeforeAckKeepsTheOriginalCurrentSourceObserved() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let clearing = try fixture.clear()
            let request = try await fixture.waitForRequest(.clear)
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            try fixture.service.failClear(request.index)
            try await fixture.waitForAttempt(clearing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.isProcessing)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.isFinished(observer))
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
        }
    }

    func testAcknowledgedClearRetiresDeletedSourceAndObservesTheFreshReopen() async throws {
        try await withFixture { fixture in
            let old = try await fixture.open("source")
            let clearing = try fixture.clear()
            let clearRequest = try await fixture.waitForRequest(.clear)
            let oldObserver = fixture.observeCurrent()
            try await fixture.waitForPair(old)
            try fixture.service.completeClear(clearRequest.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clearRequest.index)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertNil(fixture.model.draftSubscriptionKey)
            try await fixture.waitForAttempt(oldObserver)
            fixture.documents.configureNext(name: "", opened: true, status: .offline)
            try fixture.service.completeObtain(reopen.index, objectId: "fresh", name: "")
            try await fixture.waitForAttempt(clearing)
            let current = try XCTUnwrap(fixture.documents.lastDocument)
            XCTAssertNotEqual(ObjectIdentifier(old), ObjectIdentifier(current))
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(current)
            XCTAssertEqual(fixture.model.editorData?.objectId, "fresh")
            XCTAssertFalse(fixture.model.isNotEmpty)
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
            old.publishStatus(.error)
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testClearReopenFailureAndOriginalRetryCreateTheCorrectObservationKey() async throws {
        try await withFixture { fixture in
            let old = try await fixture.open("source")
            let clearing = try fixture.clear()
            let clearRequest = try await fixture.waitForRequest(.clear)
            let oldObserver = fixture.observeCurrent()
            try await fixture.waitForPair(old)
            try fixture.service.completeClear(clearRequest.index)
            let reopen = try await fixture.waitForRequest(.obtain, after: clearRequest.index)
            try fixture.service.failObtain(reopen.index)
            try await fixture.waitForAttempt(clearing)
            try await fixture.waitForAttempt(oldObserver)
            XCTAssertTrue(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.draftSubscriptionKey)
            let retrying = fixture.run { [model = fixture.model] in await model.onAppear() }
            let retry = try await fixture.waitForRequest(.obtain, after: reopen.index)
            try fixture.service.completeObtain(retry.index, objectId: "retry-draft")
            try await fixture.waitForAttempt(retrying)
            let current = try XCTUnwrap(fixture.documents.lastDocument)
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(current)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertEqual(fixture.model.editorData?.objectId, "retry-draft")
            XCTAssertEqual(fixture.model.syncStatusData?.status, .synced)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testFailedPublicOpenKeepsObservationOfTheStillVisibleSource() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let oldKey = fixture.model.draftSubscriptionKey
            let oldObserver = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            fixture.spaces.ensure("target")
            let prior = fixture.service.lastRequestIndex
            let opening = fixture.run { [model = fixture.model] in await model.openDraft(spaceId: "target") }
            let request = try await fixture.waitForRequest(.obtain, after: prior)
            XCTAssertNotEqual(fixture.model.draftSubscriptionKey, oldKey)
            let currentObserver = fixture.observeCurrent()
            try await fixture.waitForPair(document, started: 2)
            try fixture.service.failObtain(request.index)
            try await fixture.waitForAttempt(opening)
            try await fixture.waitForAttempt(oldObserver)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document, started: 2)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "source")
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.isFinished(currentObserver))
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
        }
    }

    func testFailedOriginalSpaceInspectionKeepsCurrentObservationLive() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let selecting = fixture.select("target")
            let request = try await fixture.waitForRequest(.inspect)
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            XCTAssertTrue(fixture.model.isProcessing)
            try fixture.service.failInspection(request.index)
            try await fixture.waitForAttempt(selecting)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "source")
            XCTAssertFalse(fixture.isFinished(observer))
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
        }
    }

    func testFailedOriginalMoveKeepsTheSourceObservedAfterItsNewGeneration() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let originalKey = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            let selecting = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect)
            let inspectedKey = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            XCTAssertNotEqual(inspectedKey, originalKey)
            try fixture.service.completeInspection(inspection.index, hasContent: false)
            let move = try await fixture.waitForRequest(.move, after: inspection.index)
            XCTAssertEqual(fixture.model.draftSubscriptionKey, inspectedKey)
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            try fixture.service.failMove(move.index)
            try await fixture.waitForAttempt(selecting)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "source")
            XCTAssertFalse(fixture.isFinished(observer))
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testHiddenAndRejectedClearReviewDoesNotRetireLiveObservation() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let key = fixture.model.draftSubscriptionKey
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            fixture.model.onTapClearDraft()
            let review = try XCTUnwrap(fixture.model.pendingClearDraftConfirmation)
            fixture.model.onClearDraftPresentationDismissed()
            XCTAssertEqual(fixture.model.draftSubscriptionKey, key)
            fixture.model.onCancelClearDraft(review)
            XCTAssertNil(fixture.model.onConfirmClearDraft(review))
            XCTAssertEqual(fixture.model.draftSubscriptionKey, key)
            document.publishStatus(.offline)
            try await fixture.waitForPair(document)
            XCTAssertFalse(fixture.isFinished(observer))
            XCTAssertEqual(fixture.model.syncStatusData?.status, .offline)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testReusedOriginalDocumentStillGetsANewGenerationKeyWithoutChangingEditorId() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source", objectId: "same-id")
            let key = fixture.model.draftSubscriptionKey
            let first = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            fixture.documents.reuseOpenedDocument = true
            let reused = try await fixture.open("source", objectId: "same-id")
            XCTAssertEqual(ObjectIdentifier(reused), ObjectIdentifier(document))
            XCTAssertNotEqual(fixture.model.draftSubscriptionKey, key)
            XCTAssertEqual(fixture.model.editorData?.objectId, "same-id")
            try await fixture.waitForAttempt(first)
            let obsolete = fixture.observe(key: key)
            try await fixture.waitForAttempt(obsolete)
            _ = fixture.observeCurrent()
            try await fixture.waitForPair(document, started: 2)
            XCTAssertEqual(document.events.snapshot(.content).started, 2)
            XCTAssertEqual(document.events.snapshot(.status).started, 2)
        }
    }

    func testLiveSourceMismatchRejectsPublicationAndDrainsTheOtherConsumer() async throws {
        try await withFixture { fixture in
            let document = try await fixture.open("source")
            let observer = fixture.observeCurrent()
            try await fixture.waitForPair(document)
            let previous = fixture.model.syncStatusData
            document.mockObjectId = "retired-source"
            document.publishStatus(.error)
            try await fixture.waitForAttempt(observer)
            XCTAssertEqual(fixture.model.syncStatusData, previous)
            XCTAssertEqual(document.events.snapshot(.content).cancelled, 1)
            XCTAssertEqual(document.events.snapshot(.content).active, 0)
            XCTAssertEqual(document.events.snapshot(.status).active, 0)
        }
    }

    private func withFixture(
        _ body: @MainActor (CaptureSubscriptionFixture) async throws -> Void
    ) async throws {
        let fixture = try CaptureSubscriptionFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original subscription fixture did not drain: \(error)") }
            throw error
        }
    }
}

private enum CaptureSubscriptionFixtureError: Error {
    case timeout
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
}

private enum CaptureSubscriptionTaskScope {
    @TaskLocal static var lifetime: CaptureSubscriptionLifetime?
}

private final class CaptureSubscriptionLifetime: Sendable {
    private let completion: CaptureSubscriptionCompletion
    init(_ completion: CaptureSubscriptionCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class CaptureSubscriptionCompletion: @unchecked Sendable {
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

private final class CaptureSubscriptionEvents: @unchecked Sendable {
    enum Stream: Hashable { case content, status }
    struct Counts {
        var started = 0
        var active = 0
        var cancelled = 0
        var completed = 0
        var ready = 0
    }

    private let lock = NSLock()
    private var counts: [Stream: Counts] = [:]
    private var active: [Stream: Set<UUID>] = [:]
    private var outstanding: [UUID: Subscribers.Demand] = [:]
    private var updates: [[BaseDocumentUpdate]] = []
    private var closes = 0

    func started(_ stream: Stream, id: UUID) {
        lock.lock()
        defer { lock.unlock() }
        counts[stream, default: Counts()].started += 1
        counts[stream, default: Counts()].active += 1
        active[stream, default: []].insert(id)
        outstanding[id] = Subscribers.Demand.none
    }

    func ended(_ stream: Stream, id: UUID, cancelled: Bool) {
        lock.lock()
        defer { lock.unlock() }
        guard active[stream, default: []].remove(id) != nil else { return }
        counts[stream, default: Counts()].active -= 1
        outstanding.removeValue(forKey: id)
        if cancelled {
            counts[stream, default: Counts()].cancelled += 1
        } else {
            counts[stream, default: Counts()].completed += 1
        }
    }

    func snapshot(_ stream: Stream) -> Counts {
        lock.lock()
        defer { lock.unlock() }
        var result = counts[stream, default: Counts()]
        result.ready = active[stream, default: []].filter { (outstanding[$0] ?? .none) > .none }.count
        return result
    }

    func demanded(_ demand: Subscribers.Demand, id: UUID) {
        lock.lock()
        defer { lock.unlock() }
        guard outstanding[id] != nil else { return }
        outstanding[id, default: .none] += demand
    }

    func received(id: UUID) {
        lock.lock()
        defer { lock.unlock() }
        guard outstanding[id] != nil else { return }
        outstanding[id, default: .none] -= .max(1)
    }

    func requested(_ value: [BaseDocumentUpdate]) {
        lock.lock()
        defer { lock.unlock() }
        updates.append(value)
    }

    var requestedUpdates: [[BaseDocumentUpdate]] {
        lock.lock()
        defer { lock.unlock() }
        return updates
    }

    func closed() {
        lock.lock()
        defer { lock.unlock() }
        closes += 1
    }

    var closeCount: Int {
        lock.lock()
        defer { lock.unlock() }
        return closes
    }
}

/// Fixture-local original-protocol subclass. The production document and its
/// shared mock remain unchanged. Both original APIs retain their opened-state
/// initial emissions; their endings are controlled separately for pair lifetime.
private final class CaptureSubscriptionDocument: MockBaseDocument, @unchecked Sendable {
    let events = CaptureSubscriptionEvents()
    private let contentSubject = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private let statusSubject = PassthroughSubject<[BaseDocumentUpdate], Never>()

    init(objectId: String, spaceId: String, name: String, opened: Bool, status: SpaceSyncStatus?) {
        super.init(
            objectId: objectId,
            details: CaptureSubscriptionService.details(spaceId: spaceId, objectId: objectId, name: name)
        )
        mockSpaceId = spaceId
        stubEmptyCaptureBody()
        mockIsOpened = opened
        mockSyncStatus = status
        let events = self.events
        closeHandler = { events.closed() }
    }

    override var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> {
        let id = UUID()
        let events = self.events
        return contentSubject
            .merge(with: Just(isOpened ? [.general] : []))
            .filter { !$0.isEmpty }
            .handleEvents(
                receiveSubscription: { _ in events.started(.content, id: id) },
                receiveOutput: { _ in events.received(id: id) },
                receiveCompletion: { _ in events.ended(.content, id: id, cancelled: false) },
                receiveCancel: { events.ended(.content, id: id, cancelled: true) },
                receiveRequest: { events.demanded($0, id: id) }
            )
            .eraseToAnyPublisher()
    }

    override func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        let id = UUID()
        let events = self.events
        events.requested(update)
        return statusSubject
            .merge(with: Just(isOpened ? update : []))
            .map { value in
                value.contains(.general) ? update : update.filter { value.contains($0) }
            }
            .filter { !$0.isEmpty }
            .handleEvents(
                receiveSubscription: { _ in events.started(.status, id: id) },
                receiveOutput: { _ in events.received(id: id) },
                receiveCompletion: { _ in events.ended(.status, id: id, cancelled: false) },
                receiveCancel: { events.ended(.status, id: id, cancelled: true) },
                receiveRequest: { events.demanded($0, id: id) }
            )
            .eraseToAnyPublisher()
    }

    @MainActor
    func publishContent(_ name: String) {
        mockDetails = CaptureSubscriptionService.details(spaceId: spaceId, objectId: objectId, name: name)
        contentSubject.send([.details(id: objectId)])
    }

    @MainActor
    func publishStatus(_ status: SpaceSyncStatus?) {
        mockSyncStatus = status
        statusSubject.send([.syncStatus])
    }

    @MainActor
    func finishOpening(name: String, status: SpaceSyncStatus) {
        mockIsOpened = true
        mockDetails = CaptureSubscriptionService.details(spaceId: spaceId, objectId: objectId, name: name)
        mockSyncStatus = status
        contentSubject.send([.general])
        statusSubject.send([.general])
    }

    func finishContent() { contentSubject.send(completion: .finished) }
    func finishStatus() { statusSubject.send(completion: .finished) }
}

@MainActor
private final class CaptureSubscriptionPublication {
    private(set) var banners: [QuickCaptureCreatedBanner] = []
    var afterRecord: (@MainActor (QuickCaptureCreatedBanner) -> Void)?
    func record(_ banner: QuickCaptureCreatedBanner) {
        banners.append(banner)
        afterRecord?(banner)
    }
}

@MainActor
private final class CaptureSubscriptionFixture {
    struct Attempt {
        let task: Task<Void, Never>?
        let completion: CaptureSubscriptionCompletion
    }

    let service: CaptureSubscriptionService
    let documents: CaptureSubscriptionDocuments
    let spaces: CaptureSubscriptionSpaces
    let account: CaptureSubscriptionAccount
    let publication: CaptureSubscriptionPublication
    let model: QuickCaptureCoordinatorViewModel
    private var attempts: [Attempt] = []
    private var closing = false
    private var closed = false

    init() throws {
        // Keep the original hosted App analytics/type globals. All overrides
        // below are isolated original protocol boundaries inside this fixture.
        _ = ObjectTypeProvider.shared
        _ = AnytypeAnalytics.instance()
        let service = CaptureSubscriptionService()
        let documents = CaptureSubscriptionDocuments()
        let spaces = CaptureSubscriptionSpaces()
        let account = try CaptureSubscriptionAccount(networkId: "subscription-test-network")
        let publication = CaptureSubscriptionPublication()
        self.service = service
        self.documents = documents
        self.spaces = spaces
        self.account = account
        self.publication = publication
        Container.shared.manager.push()
        Container.shared.quickCaptureService.register { service }
        Container.shared.openedDocumentProvider.register { documents }
        Container.shared.participantSpacesStorage.register { spaces }
        Container.shared.spaceRecencyStorage.register { CaptureSubscriptionRecency() }
        Container.shared.quickCaptureTypeSuggestionService.register { CaptureSubscriptionSuggestions() }
        Container.shared.accountManager.register { account }
        model = QuickCaptureCoordinatorViewModel { publication.record($0) }
    }

    @discardableResult
    func open(
        _ spaceId: String,
        objectId: String? = nil,
        name: String = "טיוטה",
        snapshotName: String = "טיוטה",
        opened: Bool = true,
        status: SpaceSyncStatus? = .synced
    ) async throws -> CaptureSubscriptionDocument {
        spaces.ensure(spaceId)
        documents.configureNext(name: name, opened: opened, status: status)
        let previous = service.lastRequestIndex
        let opening = run { [model] in await model.openDraft(spaceId: spaceId) }
        let request = try await waitForRequest(.obtain, after: previous)
        try service.completeObtain(request.index, objectId: objectId ?? "draft-\(spaceId)", name: snapshotName)
        try await waitForAttempt(opening)
        XCTAssertEqual(Array(try XCTUnwrap(model.editorData?.spaceId).utf8), Array(spaceId.utf8))
        XCTAssertEqual(Array(try XCTUnwrap(model.spaceView?.targetSpaceId).utf8), Array(spaceId.utf8))
        XCTAssertNotNil(model.draftSubscriptionKey)
        // Exercise the existing public input notification result, not private
        // cleanup state, so fixture teardown never starts a native delete.
        model.onUserInput()
        return try XCTUnwrap(documents.lastDocument)
    }

    func observeCurrent() -> Int { observe(key: model.draftSubscriptionKey) }
    func observe(key: UUID?) -> Int {
        run { [model] in await model.subscribeOnDraft(requestKey: key) }
    }
    func observeDirect() -> Int {
        run { [model] in await model.subscribeOnDraft() }
    }

    func send() -> Int {
        voidAction { model.onTapSend() }
    }

    func select(_ spaceId: String) -> Int {
        let selected = spaces.ensure(spaceId)
        return voidAction { model.onSelectSpace(selected) }
    }

    private func voidAction(_ body: () -> Void) -> Int {
        let completion = CaptureSubscriptionCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: nil, completion: completion))
        CaptureSubscriptionTaskScope.$lifetime.withValue(CaptureSubscriptionLifetime(completion)) {
            body()
        }
        return index
    }

    func clear() throws -> Int {
        model.onTapClearDraft()
        let confirmation = try XCTUnwrap(model.pendingClearDraftConfirmation)
        return track(try XCTUnwrap(model.onConfirmClearDraft(confirmation)))
    }

    func run(_ body: @escaping @MainActor () async -> Void) -> Int {
        track(Task { await body() })
    }

    private func track(_ task: Task<Void, Never>) -> Int {
        let completion = CaptureSubscriptionCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: task, completion: completion))
        Task {
            await task.value
            completion.finish()
        }
        return index
    }

    func cancel(_ index: Int) { attempts[index].task?.cancel() }
    func isFinished(_ index: Int) -> Bool { attempts[index].completion.isFinished }
    func dismiss() -> Int { run { [model] in await model.onDismiss() } }

    func waitUntil(_ condition: @MainActor () -> Bool) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !condition() {
            guard clock.now < deadline else { throw CaptureSubscriptionFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil { self.isFinished(index) }
    }

    func waitForPair(_ document: CaptureSubscriptionDocument, started: Int = 1) async throws {
        try await waitUntil {
            document.events.snapshot(.content).started == started &&
                document.events.snapshot(.status).started == started &&
                document.events.snapshot(.content).active == 1 &&
                document.events.snapshot(.status).active == 1 &&
                document.events.snapshot(.content).ready == 1 &&
                document.events.snapshot(.status).ready == 1
        }
    }

    func waitForRequest(
        _ kind: CaptureSubscriptionService.Kind,
        after index: Int = -1
    ) async throws -> CaptureSubscriptionService.Request {
        try await waitUntil { self.service.requests(of: kind).contains { $0.index > index } }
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
        for document in documents.allDocuments {
            XCTAssertEqual(document.events.snapshot(.content).active, 0)
            XCTAssertEqual(document.events.snapshot(.status).active, 0)
            XCTAssertEqual(document.events.closeCount, 0)
        }
        Container.shared.manager.pop()
        closed = true
    }
}

/// Controlled acknowledgements at unchanged original service APIs. These are
/// consumer fixture events; they are not native durability or cancellation proof.
@MainActor
private final class CaptureSubscriptionService: QuickCaptureServiceProtocol {
    enum Kind: Equatable { case obtain, commit, clear, cleanup, inspect, move }
    struct Request {
        let index: Int
        let kind: Kind
        let spaceId: String
        let objectId: String?
        let targetSpaceId: String?
    }

    private var recorded: [Request] = []
    private var obtains: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var commits: [Int: CheckedContinuation<Void, Error>] = [:]
    private var clears: [Int: CheckedContinuation<Void, Error>] = [:]
    private var inspections: [Int: CheckedContinuation<Bool, Error>] = [:]
    private var moves: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var cancelOnReturn = Set<Int>()
    private var retired = false
    private(set) var acknowledgedIds: [String] = []

    nonisolated func lastCaptureSpaceId() -> String? { "source" }
    func discoverDrafts() async throws -> QuickCaptureDraftDiscovery { .init(drafts: [], isComplete: true) }
    var lastRequestIndex: Int { recorded.last?.index ?? -1 }
    func requests(of kind: Kind) -> [Request] { recorded.filter { $0.kind == kind } }

    private func record(_ kind: Kind, spaceId: String, objectId: String? = nil, target: String? = nil) throws -> Int {
        guard !retired else { throw CancellationError() }
        let index = recorded.count
        recorded.append(Request(index: index, kind: kind, spaceId: spaceId, objectId: objectId, targetSpaceId: target))
        return index
    }

    nonisolated static func details(spaceId: String, objectId: String, name: String = "טיוטה") -> ObjectDetails {
        ObjectDetails(id: objectId, values: ["spaceId": spaceId.protobufValue, "name": name.protobufValue])
    }

    func obtainDraft(spaceId: String) async throws -> ObjectDetails {
        let index = try record(.obtain, spaceId: spaceId)
        return try await withCheckedThrowingContinuation { obtains[index] = $0 }
    }

    func commitDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.commit, spaceId: spaceId, objectId: objectId)
        defer {
            if cancelOnReturn.remove(index) != nil { withUnsafeCurrentTask { $0?.cancel() } }
        }
        try await withCheckedThrowingContinuation { commits[index] = $0 }
        acknowledgedIds.append(objectId)
    }

    func clearDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.clear, spaceId: spaceId, objectId: objectId)
        try await withCheckedThrowingContinuation { clears[index] = $0 }
    }

    func deleteDraftIfEmpty(objectId: String, spaceId: String) async throws -> Bool {
        _ = try record(.cleanup, spaceId: spaceId, objectId: objectId)
        return false
    }

    func hasDraftWithContent(spaceId: String) async throws -> Bool {
        let index = try record(.inspect, spaceId: spaceId)
        return try await withCheckedThrowingContinuation { inspections[index] = $0 }
    }

    func moveDraft(objectId: String, from sourceSpaceId: String, to targetSpaceId: String) async throws -> ObjectDetails {
        let index = try record(.move, spaceId: sourceSpaceId, objectId: objectId, target: targetSpaceId)
        return try await withCheckedThrowingContinuation { moves[index] = $0 }
    }

    func completeObtain(_ index: Int, objectId: String, name: String = "טיוטה") throws {
        guard let waiter = obtains.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        waiter.resume(returning: Self.details(spaceId: recorded[index].spaceId, objectId: objectId, name: name))
    }
    func failObtain(_ index: Int) throws {
        guard let waiter = obtains.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        waiter.resume(throwing: CaptureSubscriptionFixtureError.originalServiceFailure)
    }
    func completeCommit(_ index: Int, cancelBeforeReturn: Bool = false) throws {
        guard let waiter = commits.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        if cancelBeforeReturn { cancelOnReturn.insert(index) }
        waiter.resume()
    }
    func failCommit(_ index: Int, cancelBeforeReturn: Bool = false) throws {
        guard let waiter = commits.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        if cancelBeforeReturn { cancelOnReturn.insert(index) }
        waiter.resume(throwing: CaptureSubscriptionFixtureError.originalServiceFailure)
    }
    func completeClear(_ index: Int) throws {
        guard let waiter = clears.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        waiter.resume()
    }
    func failClear(_ index: Int) throws {
        guard let waiter = clears.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        waiter.resume(throwing: CaptureSubscriptionFixtureError.originalServiceFailure)
    }
    func completeInspection(_ index: Int, hasContent: Bool) throws {
        guard let waiter = inspections.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        waiter.resume(returning: hasContent)
    }
    func failInspection(_ index: Int) throws {
        guard let waiter = inspections.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        waiter.resume(throwing: CaptureSubscriptionFixtureError.originalServiceFailure)
    }
    func failMove(_ index: Int) throws {
        guard let waiter = moves.removeValue(forKey: index) else { throw CaptureSubscriptionFixtureError.unknownOrCompletedRequest(index) }
        waiter.resume(throwing: CaptureSubscriptionFixtureError.originalServiceFailure)
    }

    var pendingCount: Int { obtains.count + commits.count + clears.count + inspections.count + moves.count }

    func retire() {
        retired = true
        let pendingObtains = Array(obtains.values)
        let pendingCommits = Array(commits.values)
        let pendingClears = Array(clears.values)
        let pendingInspections = Array(inspections.values)
        let pendingMoves = Array(moves.values)
        obtains.removeAll()
        commits.removeAll()
        clears.removeAll()
        inspections.removeAll()
        moves.removeAll()
        for waiter in pendingObtains { waiter.resume(throwing: CancellationError()) }
        for waiter in pendingCommits { waiter.resume(throwing: CancellationError()) }
        for waiter in pendingClears { waiter.resume(throwing: CancellationError()) }
        for waiter in pendingInspections { waiter.resume(throwing: CancellationError()) }
        for waiter in pendingMoves { waiter.resume(throwing: CancellationError()) }
    }
}

private final class CaptureSubscriptionDocuments: OpenedDocumentsProviderProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var documents: [CaptureSubscriptionDocument] = []
    private var nextName = "טיוטה"
    private var nextOpened = true
    private var nextStatus: SpaceSyncStatus? = .synced
    private var shouldReuse = false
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

    func configureNext(name: String, opened: Bool, status: SpaceSyncStatus?) {
        lock.lock()
        defer { lock.unlock() }
        nextName = name
        nextOpened = opened
        nextStatus = status
    }

    var lastDocument: CaptureSubscriptionDocument? {
        lock.lock()
        defer { lock.unlock() }
        return documents.last
    }
    var allDocuments: [CaptureSubscriptionDocument] {
        lock.lock()
        defer { lock.unlock() }
        return documents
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
        let document = CaptureSubscriptionDocument(
            objectId: objectId, spaceId: spaceId, name: nextName, opened: nextOpened, status: nextStatus
        )
        documents.append(document)
        return document
    }
    func setDocument(objectId: String, spaceId: String, mode: DocumentMode) -> any SetDocumentProtocol {
        fatalError("The original Quick Capture observer must not open a set document")
    }
}

private final class CaptureSubscriptionSpaces: ParticipantSpacesStorageProtocol, @unchecked Sendable {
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
        // Original metadata/permission initializer, local fixture inputs only.
        // This does not construct a native object owner or authorize a write.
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

private final class CaptureSubscriptionAccount: AccountManagerProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var current: AccountData

    init(networkId: String) throws {
        var message = Anytype_Model_Account()
        message.id = "subscription-test-account"
        message.status.statusType = .active
        message.info.networkID = networkId
        current = try message.asModel()
    }

    var account: AccountData {
        get {
            lock.lock()
            defer { lock.unlock() }
            return current
        }
        set {
            lock.lock()
            defer { lock.unlock() }
            current = newValue
        }
    }
    var accountPublisher: AnyPublisher<AccountData, Never> { Just(account).eraseToAnyPublisher() }
    // The unchanged protocol default has no native editor write lifetime.
}

private final class CaptureSubscriptionRecency: SpaceRecencyStorageProtocol, Sendable {
    func markInteraction(spaceId: String) { }
    func lastInteractionDates() -> [String: Date] { [:] }
}

private final class CaptureSubscriptionSuggestions: QuickCaptureTypeSuggestionServiceProtocol, Sendable {
    var isAvailable: Bool { false }
    func prewarm() { }
    func suggestType(text: String, typeNames: [String]) async -> String? { nil }
}
