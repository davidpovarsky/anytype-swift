import Foundation
import XCTest
import Combine
import Services
@testable import Anytype

/// Original App-host coordinator cases. Controlled protocol completions qualify
/// consumer ordering and lifetime, not native move authority or service atomicity.
/// Swift/App/native/mounted UI execution remains NOT_RUN until separately allocated.
@MainActor
final class QuickCaptureSpaceActionLifetimeTests: XCTestCase {
    func testAlreadyCancelledAppearanceStartsNoServiceWorkOrPrewarm() async throws {
        try await withFixture { fixture in
            _ = fixture.spaces.ensure("source")
            let entry = fixture.run { [model = fixture.model] in
                withUnsafeCurrentTask { $0?.cancel() }
                await model.onAppear()
            }
            try await fixture.waitForAttempt(entry)
            XCTAssertTrue(fixture.service.requests(of: .obtain).isEmpty)
            XCTAssertEqual(fixture.suggestions.prewarmCount, 0)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.editorData)
        }
    }

    func testDuplicateAppearanceAdmitsOneOriginalHeldObtain() async throws {
        try await withFixture { fixture in
            let first = try await fixture.appear()
            XCTAssertTrue(fixture.model.isProcessing)
            let duplicate = fixture.run { [model = fixture.model] in await model.onAppear() }
            try await fixture.waitForAttempt(duplicate)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertEqual(fixture.suggestions.prewarmCount, 1)
            XCTAssertFalse(first.request.cancellation.isCancelled)
            try fixture.service.completeObtain(first.request.index, objectId: "draft-source")
            try await fixture.waitForAttempt(first.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testAppearanceKeepsOriginalLastCaptureOneToOneAndRecencyPreference() async throws {
        try await withFixture { fixture in
            _ = fixture.spaces.ensure("source", oneToOne: true)
            _ = fixture.spaces.ensure("regular")
            fixture.recency.setDate(Date(timeIntervalSince1970: 200), for: "regular")
            fixture.recency.setDate(Date(timeIntervalSince1970: 100), for: "source")
            XCTAssertEqual(fixture.model.sortedEditableSpaces.map(\.targetSpaceId), ["regular", "source"])
            let appearance = try await fixture.appear()
            XCTAssertEqual(appearance.request.spaceId, "source")
            try fixture.service.completeObtain(appearance.request.index, objectId: "chosen-conversation-draft")
            try await fixture.waitForAttempt(appearance.attempt)
            XCTAssertEqual(fixture.model.spaceView?.isOneToOne, true)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "source")
            XCTAssertFalse(fixture.model.isProcessing)
        }
        try await withFixture { fixture in
            _ = fixture.spaces.ensure("older")
            _ = fixture.spaces.ensure("newer")
            _ = fixture.spaces.ensure("conversation", oneToOne: true)
            fixture.recency.setDate(Date(timeIntervalSince1970: 100), for: "older")
            fixture.recency.setDate(Date(timeIntervalSince1970: 200), for: "newer")
            fixture.recency.setDate(Date(timeIntervalSince1970: 300), for: "conversation")
            XCTAssertEqual(fixture.model.sortedEditableSpaces.map(\.targetSpaceId), ["newer", "older", "conversation"])
            let appearance = try await fixture.appear("newer")
            try fixture.service.completeObtain(appearance.request.index, objectId: "recent-draft")
            try await fixture.waitForAttempt(appearance.attempt)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "newer")
            XCTAssertEqual(fixture.suggestions.prewarmCount, 1)
        }
    }

    func testAppearanceWithoutEditableSpacesLeavesNoBusyStateOrRPC() async throws {
        try await withFixture { fixture in
            _ = fixture.spaces.ensure("read-only", canEdit: false)
            let appearance = fixture.run { [model = fixture.model] in await model.onAppear() }
            try await fixture.waitForAttempt(appearance)
            XCTAssertTrue(fixture.model.sortedEditableSpaces.isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .obtain).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.suggestions.prewarmCount, 1)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.editorData)
        }
    }

    func testReplacementReleasesAppearanceBusyBeforeItsLateSuccess() async throws {
        try await withFixture { fixture in
            let old = try await fixture.appear()
            try await fixture.open("replacement")
            XCTAssertTrue(old.request.cancellation.isCancelled)
            XCTAssertFalse(fixture.isFinished(old.attempt))
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.model.isInteractionLocked)
            try fixture.service.completeObtain(old.request.index, objectId: "obsolete-source")
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-replacement"])
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.cancelledOnReturn[old.request.index], true)
        }
    }

    func testReplacementReleasesAppearanceBusyBeforeItsLateError() async throws {
        try await withFixture { fixture in
            let old = try await fixture.appear()
            try await fixture.open("replacement")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(old.attempt))
            try fixture.service.failObtain(old.request.index)
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertFalse(fixture.model.isInteractionLocked)
        }
    }

    func testLateAppearanceSuccessCannotUnlockANewerRealClear() async throws {
        try await withFixture { fixture in
            let old = try await fixture.appear()
            try await fixture.open("replacement")
            let clear = try await fixture.startClear()
            XCTAssertEqual(clear.request.objectId, "draft-replacement")
            try fixture.service.completeObtain(old.request.index, objectId: "obsolete-source")
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(clear.attempt))
            XCTAssertFalse(clear.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
            try fixture.service.failClear(clear.request.index)
            try await fixture.waitForAttempt(clear.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testLateAppearanceErrorCannotUnlockANewerRealSend() async throws {
        try await withFixture { fixture in
            let old = try await fixture.appear()
            try await fixture.open("replacement")
            let send = try await fixture.startSend()
            try fixture.service.failObtain(old.request.index)
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(send.attempt))
            XCTAssertFalse(send.request.cancellation.isCancelled)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            try fixture.service.failCommit(send.request.index)
            try await fixture.waitForAttempt(send.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
        }
    }

    func testExternalOpenRetainsItsOriginalNonbusyBehavior() async throws {
        try await withFixture { fixture in
            let opening = try await fixture.startOpen("external")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.spaceView?.targetSpaceId, "external")
            XCTAssertNil(fixture.model.editorData)
            XCTAssertFalse(fixture.isFinished(opening.attempt))
            XCTAssertEqual(fixture.suggestions.prewarmCount, 0)
            try fixture.service.completeObtain(opening.request.index, objectId: "external-draft")
            try await fixture.waitForAttempt(opening.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "external-draft")
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testCancellingAnOldOpenCallerDoesNotCancelItsSuccessor() async throws {
        try await withFixture { fixture in
            let old = try await fixture.startOpen("old")
            let current = try await fixture.startOpen("current")
            XCTAssertTrue(old.request.cancellation.isCancelled)
            fixture.cancel(old.attempt)
            XCTAssertFalse(current.request.cancellation.isCancelled)
            try fixture.service.completeObtain(current.request.index, objectId: "current-draft")
            try await fixture.waitForAttempt(current.attempt)
            XCTAssertFalse(fixture.isFinished(old.attempt))
            try fixture.service.completeObtain(old.request.index, objectId: "obsolete-draft")
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "current-draft")
            XCTAssertEqual(fixture.service.cancelledOnReturn[old.request.index], true)
            XCTAssertEqual(fixture.service.cancelledOnReturn[current.request.index], false)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testDismissalAwaitsBothExternalOpensInEitherCompletionOrder() async throws {
        for newestFirst in [false, true] {
            try await assertBothOpenHandlesDrain(newestFirst: newestFirst)
        }
    }

    func testQueuedOpenAndAppearanceAfterDismissalOrPublicationStartNoRPC() async throws {
        for publish in [false, true] {
            try await withFixture { fixture in
                if publish { try await fixture.open("source") }
                let openGate = CaptureSpaceActionStartGate()
                let appearanceGate = CaptureSpaceActionStartGate()
                defer {
                    openGate.release()
                    appearanceGate.release()
                }
                let queuedOpen = fixture.run { [model = fixture.model] in
                    await openGate.wait()
                    await model.openDraft(spaceId: "late")
                }
                let queuedAppearance = fixture.run { [model = fixture.model] in
                    await appearanceGate.wait()
                    await model.onAppear()
                }
                try await fixture.waitUntil { openGate.hasWaiter && appearanceGate.hasWaiter }
                if publish {
                    let send = try await fixture.startSend()
                    try fixture.service.completeCommit(send.request.index)
                    try await fixture.waitForAttempt(send.attempt)
                    XCTAssertTrue(fixture.model.hasPublished)
                    XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-source"])
                } else {
                    await fixture.model.onDismiss()
                }
                let count = fixture.service.requests(of: .obtain).count
                openGate.release()
                appearanceGate.release()
                try await fixture.waitForAttempt(queuedOpen)
                try await fixture.waitForAttempt(queuedAppearance)
                XCTAssertEqual(fixture.service.requests(of: .obtain).count, count)
                XCTAssertEqual(fixture.suggestions.prewarmCount, 0)
                XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            }
        }
    }

    func testEmptySourceSelectionOpensWithinItsOwnAdmissionWithoutSelfCancellation() async throws {
        try await withFixture { fixture in
            try await fixture.open("source", name: "", markInput: false)
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let obtain = try await fixture.waitForRequest(.obtain, after: previous, spaceId: "target")
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(obtain.cancellation.isCancelled)
            XCTAssertTrue(fixture.service.requests(of: .inspect).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            fixture.documents.nextName = "טיוטת יעד"
            try fixture.service.completeObtain(obtain.index, objectId: "target-draft", name: "טיוטת יעד")
            try await fixture.waitForAttempt(selection)
            XCTAssertEqual(fixture.model.editorData?.objectId, "target-draft")
            XCTAssertEqual(fixture.service.cancelledOnReturn[obtain.index], false)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testContentWithoutLocalEditsKeepsOriginalOpenTargetRoute() async throws {
        try await withFixture { fixture in
            try await fixture.open("source", markInput: false)
            XCTAssertTrue(fixture.model.isNotEmpty)
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let obtain = try await fixture.waitForRequest(.obtain, after: previous, spaceId: "target")
            XCTAssertTrue(fixture.service.requests(of: .inspect).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            try fixture.service.completeObtain(obtain.index, objectId: "target-draft")
            try await fixture.waitForAttempt(selection)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testTypedSourceReachesOriginalMoveArgumentsAndConservativeFailure() async throws {
        try await withFixture { fixture in
            try await fixture.open("מקור-e\u{0301}", objectId: "טיוטה-😀")
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("יעד-é")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "יעד-é")
            try fixture.service.completeInspection(inspection.index, hasContent: false)
            let move = try await fixture.waitForRequest(.move, after: inspection.index, spaceId: "יעד-é")
            XCTAssertEqual(Array(try XCTUnwrap(move.sourceSpaceId).utf8), Array("מקור-e\u{0301}".utf8))
            XCTAssertEqual(Array(try XCTUnwrap(move.objectId).utf8), Array("טיוטה-😀".utf8))
            XCTAssertEqual(Array(move.spaceId.utf8), Array("יעד-é".utf8))
            XCTAssertFalse(move.cancellation.isCancelled)
            try fixture.service.failMove(move.index)
            try await fixture.waitForAttempt(selection)
            XCTAssertEqual(fixture.model.editorData?.objectId, "טיוטה-😀")
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .commit).isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
        }
    }

    func testMoveTargetHasContentPublishesAnActionableOriginalReview() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "target")
            try fixture.service.completeInspection(inspection.index, hasContent: false)
            let move = try await fixture.waitForRequest(.move, after: inspection.index, spaceId: "target")
            try fixture.service.failMove(move.index, error: .targetHasContent)
            try await fixture.waitForAttempt(selection)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
            let review = try XCTUnwrap(fixture.model.pendingSpaceSwitchConfirmation)
            let resolution = try await fixture.accept(review)
            try fixture.service.completeObtain(resolution.request.index, objectId: "existing-target")
            try await fixture.waitForAttempt(resolution.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "existing-target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testSelectionReviewRemainsValidAfterItsTaskActuallyCompletes() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.pendingSpaceSwitch?.targetSpaceId, "target")
            let resolution = try await fixture.accept(review)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.pendingSpaceSwitchConfirmation)
            try fixture.service.completeObtain(resolution.request.index, objectId: "target-draft")
            try await fixture.waitForAttempt(resolution.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "target")
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
        }
    }

    func testSelectionReevaluatesLiveContentAfterTheOriginalTargetInspection() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "target")
            let key = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            let observation = fixture.run { [model = fixture.model] in
                await model.subscribeOnDraft(requestKey: key)
            }
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            document.mockDetails = CaptureSpaceActionService.details(spaceId: "source", objectId: "draft-source", name: "")
            try await fixture.waitUntil {
                document.simulateUpdate([])
                return !fixture.model.isNotEmpty
            }
            XCTAssertTrue(fixture.model.isProcessing)
            try fixture.service.completeInspection(inspection.index, hasContent: true)
            let obtain = try await fixture.waitForRequest(.obtain, after: inspection.index, spaceId: "target")
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            try fixture.service.completeObtain(obtain.index, objectId: "target-draft")
            try await fixture.waitForAttempt(selection)
            try await fixture.waitForAttempt(observation)
            XCTAssertEqual(fixture.model.editorData?.objectId, "target-draft")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testDuplicateSelectionWhileInspectionIsHeldDispatchesOnlyOnce() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let previous = fixture.service.lastRequestIndex
            let first = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "target")
            let duplicate = fixture.select("other")
            try await fixture.waitForAttempt(duplicate)
            XCTAssertEqual(fixture.service.requests(of: .inspect).count, 1)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(inspection.cancellation.isCancelled)
            try fixture.service.completeInspection(inspection.index, hasContent: true)
            try await fixture.waitForAttempt(first)
            XCTAssertEqual(fixture.model.pendingSpaceSwitch?.targetSpaceId, "target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
        }
    }

    func testSameSpaceSelectionClosesTheOriginalPickerWithoutWork() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.model.onTapSpaceChip()
            XCTAssertTrue(fixture.model.showSpacePicker)
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("source")
            try await fixture.waitForAttempt(selection)
            XCTAssertFalse(fixture.model.showSpacePicker)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.lastRequestIndex, previous)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
        }
    }

    func testReplacementRetiresSelectionBeforeItsLateSuccessOrFailure() async throws {
        for fails in [false, true] {
            try await withFixture { fixture in
                try await fixture.open("source")
                let previous = fixture.service.lastRequestIndex
                let selection = fixture.select("obsolete-target")
                let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "obsolete-target")
                try await fixture.open("replacement")
                XCTAssertTrue(inspection.cancellation.isCancelled)
                XCTAssertFalse(fixture.isFinished(selection))
                XCTAssertFalse(fixture.model.isProcessing)
                XCTAssertFalse(fixture.model.isInteractionLocked)
                if fails {
                    try fixture.service.failInspection(inspection.index)
                } else {
                    try fixture.service.completeInspection(inspection.index, hasContent: true)
                }
                try await fixture.waitForAttempt(selection)
                XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
                XCTAssertNil(fixture.model.pendingSpaceSwitch)
                XCTAssertNil(fixture.model.toastBarData)
                XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
                XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            }
        }
    }

    func testLateSelectionCannotUnlockANewerClearOrSpaceConflict() async throws {
        try await assertSelectionCannotUnlockSuccessor(useConflict: false, oldFails: false)
        try await assertSelectionCannotUnlockSuccessor(useConflict: true, oldFails: true)
    }

    func testDismissalAwaitsTheActualAdmittedSelectionInspection() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "target")
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { inspection.cancellation.isCancelled }
            try await fixture.assertStillPending(dismissal)
            XCTAssertFalse(fixture.isFinished(selection))
            try fixture.service.completeInspection(inspection.index, hasContent: true)
            try await fixture.waitForAttempt(selection)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            XCTAssertEqual(fixture.service.pendingCount, 0)
        }
    }

    func testKeepBothObtainsAndShowsTargetWithoutDeletingSource() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let resolution = try await fixture.conflict("target")
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            try fixture.service.completeObtain(resolution.request.index, objectId: "existing-target")
            try await fixture.waitForAttempt(resolution.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "existing-target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testDiscardResolvesTheOriginalTargetBeforeExplicitSourceDeletion() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let resolution = try await fixture.conflict("target", discard: true)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            try fixture.service.completeObtain(resolution.request.index, objectId: "existing-target")
            let clear = try await fixture.waitForRequest(.clear, after: resolution.request.index, spaceId: "source")
            XCTAssertGreaterThan(clear.index, resolution.request.index)
            XCTAssertEqual(clear.objectId, "draft-source")
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source"])
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(resolution.attempt)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "existing-target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testCurrentPositiveDiscardAcknowledgementSurvivesLateCallerCancellation() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let resolution = try await fixture.conflict("target", discard: true)
            try fixture.service.completeObtain(resolution.request.index, objectId: "existing-target")
            let clear = try await fixture.waitForRequest(.clear, after: resolution.request.index, spaceId: "source")
            fixture.cancel(resolution.attempt)
            try await fixture.waitUntil { clear.cancellation.isCancelled }
            XCTAssertFalse(fixture.isFinished(resolution.attempt))
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(resolution.attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[clear.index], true)
            XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "existing-target")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testSupersededConflictLookupCannotDeleteOrInstallItsOldTarget() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.conflict("obsolete-target", discard: true)
            try await fixture.open("replacement")
            XCTAssertTrue(old.request.cancellation.isCancelled)
            XCTAssertFalse(fixture.model.isProcessing)
            try fixture.service.completeObtain(old.request.index, objectId: "obsolete-target-draft")
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertFalse(fixture.documents.openedObjectIds.contains("obsolete-target-draft"))
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testLateConflictAcknowledgementOrErrorCannotUnlockNewSendOrClear() async throws {
        try await assertOldConflictCannotUnlockSuccessor(oldAcknowledges: true)
        try await assertOldConflictCannotUnlockSuccessor(oldAcknowledges: false)
    }

    func testDismissalAwaitsBothDirectAndReviewedConflictHandlesInEitherOrder() async throws {
        for newestFirst in [false, true] {
            try await assertBothConflictHandlesDrain(newestFirst: newestFirst)
        }
    }

    func testRetainedReviewedActionIsConsumedSynchronouslyAndOnlyOnce() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.model.onSpaceSwitchPresentationDismissed()
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNotNil(fixture.model.pendingSpaceSwitchConfirmation)
            let firstTask = try XCTUnwrap(fixture.model.onKeepBothDrafts(review))
            let first = fixture.track(firstTask)
            XCTAssertNil(fixture.model.onKeepBothDrafts(review))
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(review))
            let obtain = try await fixture.waitForRequest(.obtain, spaceId: "target")
            try fixture.service.completeObtain(obtain.index, objectId: "target-draft")
            try await fixture.waitForAttempt(first)
            XCTAssertNil(fixture.model.onKeepBothDrafts(review))
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 2)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "target-draft")
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testCurrentTargetLookupErrorKeepsOriginalSourceAndFailureBehavior() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let resolution = try await fixture.conflict("target", discard: true)
            try fixture.service.failObtain(resolution.request.index)
            try await fixture.waitForAttempt(resolution.attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.clearedIds.isEmpty)
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source"])
        }
    }

    func testDismissalDrainsMixedAppearanceOpenSelectionAndConflictHandles() async throws {
        try await withFixture { fixture in
            let appearance = try await fixture.appear()
            let opening = try await fixture.startOpen("opening")
            try await fixture.open("selection-source")
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("selection-target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "selection-target")
            try await fixture.open("conflict-source")
            let conflict = try await fixture.conflict("conflict-target")
            XCTAssertEqual(fixture.service.pendingCount, 4)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { conflict.request.cancellation.isCancelled }
            XCTAssertTrue(appearance.request.cancellation.isCancelled)
            XCTAssertTrue(opening.request.cancellation.isCancelled)
            XCTAssertTrue(inspection.cancellation.isCancelled)
            try await fixture.assertStillPending(dismissal)

            try fixture.service.failObtain(conflict.request.index)
            try await fixture.waitForAttempt(conflict.attempt)
            try await fixture.assertStillPending(dismissal)
            try fixture.service.completeObtain(opening.request.index, objectId: "obsolete-opening")
            try await fixture.waitForAttempt(opening.attempt)
            try await fixture.assertStillPending(dismissal)
            try fixture.service.completeInspection(inspection.index, hasContent: true)
            try await fixture.waitForAttempt(selection)
            try await fixture.assertStillPending(dismissal)
            try fixture.service.completeObtain(appearance.request.index, objectId: "obsolete-appearance")
            try await fixture.waitForAttempt(appearance.attempt)
            try await fixture.waitForAttempt(dismissal)

            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-conflict-source")
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-selection-source", "draft-conflict-source"])
        }
    }

    func testDismissalKeepsItsOriginalBusyVersusIdleCleanupDecision() async throws {
        try await withFixture { fixture in
            try await fixture.open("source", name: "", markInput: false)
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let obtain = try await fixture.waitForRequest(.obtain, after: previous, spaceId: "target")
            XCTAssertTrue(fixture.model.isProcessing)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { obtain.cancellation.isCancelled }
            try await fixture.assertStillPending(dismissal)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            try fixture.service.completeObtain(obtain.index, objectId: "obsolete-target")
            try await fixture.waitForAttempt(selection)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
        try await withFixture { fixture in
            try await fixture.open("source", name: "", markInput: false)
            XCTAssertFalse(fixture.model.isProcessing)
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(dismissal)
            let cleanup = try XCTUnwrap(fixture.service.requests(of: .cleanup).first)
            XCTAssertEqual(cleanup.objectId, "draft-source")
            XCTAssertEqual(cleanup.spaceId, "source")
            XCTAssertEqual(fixture.service.requests(of: .cleanup).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.clearedIds.isEmpty)
        }
    }

    func testDiscoveryStaysSheetWideAcrossAppearanceSelectionAndConfirmation() async throws {
        try await withFixture { fixture in
            let appearance = try await fixture.appear()
            let discovery = try await fixture.discover()
            try fixture.service.completeObtain(appearance.request.index, objectId: "draft-source")
            try await fixture.waitForAttempt(appearance.attempt)
            fixture.model.onUserInput()
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            let review = try await fixture.review("target")
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            let resolution = try await fixture.accept(review)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            try fixture.service.completeObtain(resolution.request.index, objectId: "target-draft")
            try await fixture.waitForAttempt(resolution.attempt)
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.service.requests(of: .discover).count, 1)
            try fixture.completeDiscovery(discovery.request, spaces: ["remote"])
            try await fixture.waitForIndicators(["target", "remote"])
            XCTAssertFalse(discovery.request.cancellation.isCancelled)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testOriginalSubscriptionKeysRefreshAtExternalAdmissionAndSetupOnly() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let initialKey = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "target")
            let admittedKey = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            XCTAssertNotEqual(admittedKey, initialKey)
            let observation = fixture.run { [model = fixture.model] in
                await model.subscribeOnDraft(requestKey: admittedKey)
            }
            let originalDocument = try XCTUnwrap(fixture.documents.lastDocument)
            originalDocument.mockDetails = CaptureSpaceActionService.details(spaceId: "source", objectId: "draft-source", name: "")
            try await fixture.waitUntil {
                originalDocument.simulateUpdate([])
                return !fixture.model.isNotEmpty
            }
            originalDocument.mockDetails = CaptureSpaceActionService.details(spaceId: "source", objectId: "draft-source", name: "עריכה")
            try await fixture.waitUntil {
                originalDocument.simulateUpdate([])
                return fixture.model.isNotEmpty
            }
            try fixture.service.completeInspection(inspection.index, hasContent: false)
            let move = try await fixture.waitForRequest(.move, after: inspection.index, spaceId: "target")
            XCTAssertEqual(fixture.model.draftSubscriptionKey, admittedKey)
            try fixture.service.failMove(move.index)
            try await fixture.waitForAttempt(selection)
            XCTAssertEqual(fixture.model.draftSubscriptionKey, admittedKey)

            originalDocument.mockDetails = CaptureSpaceActionService.details(spaceId: "source", objectId: "draft-source", name: "")
            try await fixture.waitUntil {
                originalDocument.simulateUpdate([])
                return !fixture.model.isNotEmpty
            }
            let nextPrevious = fixture.service.lastRequestIndex
            let opening = fixture.select("target")
            let obtain = try await fixture.waitForRequest(.obtain, after: nextPrevious, spaceId: "target")
            let openingKey = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            XCTAssertNotEqual(openingKey, admittedKey)
            try await fixture.waitForAttempt(observation)
            try fixture.service.completeObtain(obtain.index, objectId: "target-draft")
            try await fixture.waitForAttempt(opening)
            let targetKey = try XCTUnwrap(fixture.model.draftSubscriptionKey)
            XCTAssertNotEqual(targetKey, openingKey)
            let staleObservation = fixture.run { [model = fixture.model] in
                await model.subscribeOnDraft(requestKey: admittedKey)
            }
            try await fixture.waitForAttempt(staleObservation)
            originalDocument.simulateUpdate([])
            XCTAssertEqual(fixture.model.draftSubscriptionKey, targetKey)
            XCTAssertEqual(fixture.model.editorData?.objectId, "target-draft")
            XCTAssertTrue(fixture.model.isNotEmpty)
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertEqual(fixture.service.requests(of: .inspect).count, 1)
            XCTAssertEqual(fixture.service.requests(of: .move).count, 1)
        }
    }

    private func assertBothOpenHandlesDrain(newestFirst: Bool) async throws {
        try await withFixture { fixture in
            let old = try await fixture.startOpen("old")
            let current = try await fixture.startOpen("current")
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { current.request.cancellation.isCancelled }
            XCTAssertTrue(old.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.service.pendingCount, 2)
            try await fixture.assertStillPending(dismissal)
            let first = newestFirst ? current : old
            let last = newestFirst ? old : current
            try fixture.service.completeObtain(first.request.index, objectId: "first-obsolete")
            try await fixture.waitForAttempt(first.attempt)
            try await fixture.assertStillPending(dismissal)
            XCTAssertEqual(fixture.service.pendingCount, 1)
            try fixture.service.failObtain(last.request.index)
            try await fixture.waitForAttempt(last.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.documents.openedObjectIds.isEmpty)
        }
    }

    private func assertSelectionCannotUnlockSuccessor(useConflict: Bool, oldFails: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let previous = fixture.service.lastRequestIndex
            let selection = fixture.select("old-target")
            let inspection = try await fixture.waitForRequest(.inspect, after: previous, spaceId: "old-target")
            try await fixture.open("replacement")
            XCTAssertFalse(fixture.model.isProcessing)
            let successor: (attempt: Int, request: CaptureSpaceActionService.Request)
            if useConflict {
                successor = try await fixture.conflict("new-target")
            } else {
                successor = try await fixture.startClear()
            }
            XCTAssertTrue(inspection.cancellation.isCancelled)
            if oldFails {
                try fixture.service.failInspection(inspection.index)
            } else {
                try fixture.service.completeInspection(inspection.index, hasContent: false)
            }
            try await fixture.waitForAttempt(selection)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(successor.attempt))
            XCTAssertFalse(successor.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.service.requests(of: .move).isEmpty)
            if useConflict {
                try fixture.service.completeObtain(successor.request.index, objectId: "new-target-draft")
            } else {
                try fixture.service.failClear(successor.request.index)
            }
            try await fixture.waitForAttempt(successor.attempt)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    private func assertOldConflictCannotUnlockSuccessor(oldAcknowledges: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.conflict("old-target", discard: oldAcknowledges)
            var oldClear: CaptureSpaceActionService.Request?
            if oldAcknowledges {
                try fixture.service.completeObtain(old.request.index, objectId: "old-target-draft")
                oldClear = try await fixture.waitForRequest(.clear, after: old.request.index, spaceId: "source")
            }
            try await fixture.open("replacement")
            XCTAssertFalse(fixture.model.isProcessing)
            let successor: (attempt: Int, request: CaptureSpaceActionService.Request)
            if oldAcknowledges {
                successor = try await fixture.startSend()
            } else {
                successor = try await fixture.startClear()
            }
            let held = oldClear ?? old.request
            XCTAssertTrue(held.cancellation.isCancelled)
            XCTAssertFalse(fixture.isFinished(old.attempt))
            if let oldClear {
                try fixture.service.completeClear(oldClear.index)
            } else {
                try fixture.service.failObtain(old.request.index)
            }
            try await fixture.waitForAttempt(old.attempt)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertFalse(fixture.isFinished(successor.attempt))
            XCTAssertFalse(successor.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertFalse(fixture.documents.openedObjectIds.contains("old-target-draft"))
            XCTAssertTrue(fixture.publication.banners.isEmpty)
            XCTAssertNil(fixture.model.toastBarData)
            if oldAcknowledges {
                XCTAssertEqual(fixture.service.clearedIds, ["draft-source"])
                try fixture.service.completeCommit(successor.request.index)
                try await fixture.waitForAttempt(successor.attempt)
                XCTAssertTrue(fixture.model.hasPublished)
                XCTAssertTrue(fixture.model.isProcessing)
                XCTAssertEqual(fixture.publication.banners.map(\.objectId), ["draft-replacement"])
                XCTAssertEqual(fixture.service.committedIds, ["draft-replacement"])
            } else {
                XCTAssertTrue(fixture.service.clearedIds.isEmpty)
                try fixture.service.failClear(successor.request.index)
                try await fixture.waitForAttempt(successor.attempt)
                XCTAssertFalse(fixture.model.isProcessing)
                XCTAssertFalse(fixture.model.hasPublished)
            }
        }
    }

    private func assertBothConflictHandlesDrain(newestFirst: Bool) async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.conflict("old-target")
            try await fixture.open("replacement")
            let review = try await fixture.review("current-target")
            let current = try await fixture.accept(review)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { current.request.cancellation.isCancelled }
            XCTAssertTrue(old.request.cancellation.isCancelled)
            XCTAssertEqual(fixture.service.pendingCount, 2)
            try await fixture.assertStillPending(dismissal)
            let first = newestFirst ? current : old
            let last = newestFirst ? old : current
            try fixture.service.completeObtain(first.request.index, objectId: "first-obsolete")
            try await fixture.waitForAttempt(first.attempt)
            try await fixture.assertStillPending(dismissal)
            XCTAssertEqual(fixture.service.pendingCount, 1)
            try fixture.service.failObtain(last.request.index)
            try await fixture.waitForAttempt(last.attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.pendingCount, 0)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.documents.openedObjectIds, ["draft-source", "draft-replacement"])
        }
    }

    private func withFixture(
        _ body: @MainActor (CaptureSpaceActionFixture) async throws -> Void
    ) async throws {
        let fixture = CaptureSpaceActionFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original space fixture did not drain: \(error)") }
            throw error
        }
    }
}

@MainActor
private final class CaptureSpaceActionStartGate {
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

private enum CaptureSpaceActionFixtureError: Error {
    case timeout
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
}

/// Track the actual Task created by an unchanged original Void API. The
/// inherited lifetime ends only when that task has actually completed.
private enum CaptureSpaceActionTaskScope {
    @TaskLocal static var lifetime: CaptureSpaceActionLifetime?
}

private final class CaptureSpaceActionLifetime: Sendable {
    private let completion: CaptureSpaceActionCompletion
    init(_ completion: CaptureSpaceActionCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class CaptureSpaceActionCompletion: @unchecked Sendable {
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
private final class CaptureSpaceActionCancellation: @unchecked Sendable {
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
private final class CaptureSpaceActionPublication {
    private(set) var banners: [QuickCaptureCreatedBanner] = []
    private(set) var cancellationAtCreation: [[Int: Bool]] = []

    func record(_ banner: QuickCaptureCreatedBanner, service: CaptureSpaceActionService) {
        banners.append(banner)
        cancellationAtCreation.append(Dictionary(uniqueKeysWithValues:
            service.requests(of: .discover).map { ($0.index, $0.cancellation.isCancelled) }
        ))
    }
}

@MainActor
private final class CaptureSpaceActionFixture {
    struct Attempt {
        let task: Task<Void, Never>?
        let completion: CaptureSpaceActionCompletion
    }

    let service: CaptureSpaceActionService
    let documents: CaptureSpaceActionDocuments
    let spaces: CaptureSpaceActionSpaces
    let recency: CaptureSpaceActionRecency
    let suggestions: CaptureSpaceActionSuggestions
    let publication: CaptureSpaceActionPublication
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
        let service = CaptureSpaceActionService()
        let documents = CaptureSpaceActionDocuments()
        let spaces = CaptureSpaceActionSpaces()
        let recency = CaptureSpaceActionRecency()
        let suggestions = CaptureSpaceActionSuggestions()
        let publication = CaptureSpaceActionPublication()
        self.service = service
        self.documents = documents
        self.spaces = spaces
        self.recency = recency
        self.suggestions = suggestions
        self.publication = publication
        Container.shared.manager.push()
        Container.shared.quickCaptureService.register { service }
        Container.shared.openedDocumentProvider.register { documents }
        Container.shared.participantSpacesStorage.register { spaces }
        Container.shared.spaceRecencyStorage.register { recency }
        Container.shared.quickCaptureTypeSuggestionService.register { suggestions }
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

    func appear(_ spaceId: String = "source") async throws -> (attempt: Int, request: CaptureSpaceActionService.Request) {
        _ = spaces.ensure(spaceId)
        let previous = service.lastRequestIndex
        let attempt = run { [model] in await model.onAppear() }
        let request = try await waitForRequest(.obtain, after: previous, spaceId: spaceId)
        return (attempt, request)
    }

    func startOpen(_ spaceId: String) async throws -> (attempt: Int, request: CaptureSpaceActionService.Request) {
        _ = spaces.ensure(spaceId)
        let previous = service.lastRequestIndex
        let attempt = run { [model] in await model.openDraft(spaceId: spaceId) }
        let request = try await waitForRequest(.obtain, after: previous, spaceId: spaceId)
        return (attempt, request)
    }

    func conflict(
        _ spaceId: String,
        discard: Bool = false
    ) async throws -> (attempt: Int, request: CaptureSpaceActionService.Request) {
        let selected = spaces.ensure(spaceId)
        let previous = service.lastRequestIndex
        let attempt = run { [model] in
            if discard {
                await model.onDiscardCurrentDraft(selected)
            } else {
                await model.onKeepBothDrafts(selected)
            }
        }
        let request = try await waitForRequest(.obtain, after: previous, spaceId: spaceId)
        return (attempt, request)
    }

    func review(_ spaceId: String) async throws -> QuickCaptureSpaceSwitchConfirmation {
        let previous = service.lastRequestIndex
        let selection = select(spaceId)
        let inspection = try await waitForRequest(.inspect, after: previous, spaceId: spaceId)
        try service.completeInspection(inspection.index, hasContent: true)
        try await waitForAttempt(selection)
        return try XCTUnwrap(model.pendingSpaceSwitchConfirmation)
    }

    func accept(
        _ review: QuickCaptureSpaceSwitchConfirmation,
        discard: Bool = false
    ) async throws -> (attempt: Int, request: CaptureSpaceActionService.Request) {
        let previous = service.lastRequestIndex
        let task = discard ? model.onDiscardCurrentDraft(review) : model.onKeepBothDrafts(review)
        let attempt = track(try XCTUnwrap(task))
        let request = try await waitForRequest(.obtain, after: previous, spaceId: review.target.targetSpaceId)
        return (attempt, request)
    }

    func startDiscovery() -> Int {
        run { [model] in await model.discoverDrafts() }
    }

    func discover() async throws -> (attempt: Int, request: CaptureSpaceActionService.Request) {
        let previous = service.lastRequestIndex
        let attempt = startDiscovery()
        let request = try await waitForRequest(.discover, after: previous)
        return (attempt, request)
    }

    func startSend() async throws -> (attempt: Int, request: CaptureSpaceActionService.Request) {
        let previous = service.lastRequestIndex
        let attempt = trackVoid { model.onTapSend() }
        let request = try await waitForRequest(.commit, after: previous)
        return (attempt, request)
    }

    func startClear() async throws -> (attempt: Int, request: CaptureSpaceActionService.Request) {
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
        let completion = CaptureSpaceActionCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: nil, completion: completion))
        CaptureSpaceActionTaskScope.$lifetime.withValue(CaptureSpaceActionLifetime(completion)) {
            body()
        }
        return index
    }

    func run(_ body: @escaping @MainActor () async -> Void) -> Int {
        track(Task { await body() })
    }

    func track(_ task: Task<Void, Never>) -> Int {
        let completion = CaptureSpaceActionCompletion()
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
            guard clock.now < deadline else { throw CaptureSpaceActionFixtureError.timeout }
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
                XCTFail("Caller finished while an owned original space RPC was held", file: file, line: line)
                return
            }
            try await Task.sleep(for: .milliseconds(5))
        }
        XCTAssertFalse(isFinished(index), file: file, line: line)
    }

    func waitForRequest(
        _ kind: CaptureSpaceActionService.Kind,
        after index: Int = -1,
        spaceId: String? = nil,
        timeout: Duration = .seconds(5)
    ) async throws -> CaptureSpaceActionService.Request {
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

    func settleDiscoveryReturn(_ request: CaptureSpaceActionService.Request) async throws {
        try await waitUntil { self.service.returnedDiscoveries.contains(request.index) }
        // Allow the original consumer continuation to process this completed RPC.
        // Positive state assertions below still wait for their observable value.
        await Task.yield()
        try await Task.sleep(for: .milliseconds(5))
    }

    func completeDiscovery(
        _ request: CaptureSpaceActionService.Request,
        spaces: [String],
        isComplete: Bool = true
    ) throws {
        let drafts = spaces.enumerated().map { index, spaceId in
            CaptureSpaceActionService.details(spaceId: spaceId, objectId: "discovered-\(index)-\(spaceId)")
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
private final class CaptureSpaceActionService: QuickCaptureServiceProtocol {
    enum Kind: Equatable { case discover, obtain, clear, commit, inspect, move, cleanup }
    struct Request {
        let index: Int
        let kind: Kind
        let spaceId: String
        let objectId: String?
        let sourceSpaceId: String?
        let cancellation: CaptureSpaceActionCancellation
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

    private func record(
        _ kind: Kind, spaceId: String, objectId: String? = nil, sourceSpaceId: String? = nil
    ) throws -> Request {
        guard !retired else { throw CancellationError() }
        let request = Request(
            index: recordedRequests.count, kind: kind, spaceId: spaceId, objectId: objectId,
            sourceSpaceId: sourceSpaceId,
            cancellation: CaptureSpaceActionCancellation(), startedAt: ContinuousClock().now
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
        let cancellation = request.cancellation
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { obtainWaiters[request.index] = $0 }
        } onCancel: {
            cancellation.cancel()
        }
    }

    func clearDraft(objectId: String, spaceId: String) async throws {
        let request = try record(.clear, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        let cancellation = request.cancellation
        try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { clearWaiters[request.index] = $0 }
        } onCancel: {
            cancellation.cancel()
        }
        clearedIds.append(objectId)
    }

    func commitDraft(objectId: String, spaceId: String) async throws {
        let request = try record(.commit, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        let cancellation = request.cancellation
        try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { commitWaiters[request.index] = $0 }
        } onCancel: {
            cancellation.cancel()
        }
        committedIds.append(objectId)
        if cancelCommitAfterAcknowledgement {
            withUnsafeCurrentTask { $0?.cancel() }
        }
    }

    func hasDraftWithContent(spaceId: String) async throws -> Bool {
        let request = try record(.inspect, spaceId: spaceId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        let cancellation = request.cancellation
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { inspectionWaiters[request.index] = $0 }
        } onCancel: {
            cancellation.cancel()
        }
    }

    func moveDraft(objectId: String, from sourceSpaceId: String, to targetSpaceId: String) async throws -> ObjectDetails {
        let request = try record(.move, spaceId: targetSpaceId, objectId: objectId, sourceSpaceId: sourceSpaceId)
        defer { cancelledOnReturn[request.index] = Task.isCancelled }
        let cancellation = request.cancellation
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { moveWaiters[request.index] = $0 }
        } onCancel: {
            cancellation.cancel()
        }
    }

    func deleteDraftIfEmpty(objectId: String, spaceId: String) async throws -> Bool {
        _ = try record(.cleanup, spaceId: spaceId, objectId: objectId)
        // Preserve the original service's conservative no-deletion result.
        return false
    }

    func completeDiscovery(_ index: Int, drafts: [ObjectDetails], isComplete: Bool) throws {
        guard let waiter = discoveryWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        discoveryCompletedAt[index] = ContinuousClock().now
        waiter.resume(returning: QuickCaptureDraftDiscovery(drafts: drafts, isComplete: isComplete))
    }

    func failDiscovery(_ index: Int, error: Error = CaptureSpaceActionFixtureError.originalServiceFailure) throws {
        guard let waiter = discoveryWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        discoveryCompletedAt[index] = ContinuousClock().now
        waiter.resume(throwing: error)
    }

    func completeObtain(_ index: Int, objectId: String, name: String = "טיוטה e\u{0301} 😀") throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: Self.details(spaceId: recordedRequests[index].spaceId, objectId: objectId, name: name))
    }

    func failObtain(_ index: Int, error: Error = CaptureSpaceActionFixtureError.originalServiceFailure) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: error)
    }

    func completeClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureSpaceActionFixtureError.originalServiceFailure)
    }

    func completeCommit(_ index: Int) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failCommit(_ index: Int) throws {
        guard let waiter = commitWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureSpaceActionFixtureError.originalServiceFailure)
    }

    func completeInspection(_ index: Int, hasContent: Bool) throws {
        guard let waiter = inspectionWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: hasContent)
    }

    func failInspection(_ index: Int) throws {
        guard let waiter = inspectionWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureSpaceActionFixtureError.originalServiceFailure)
    }

    func failMove(_ index: Int, error: QuickCaptureError = .sourceDeletionUnverified) throws {
        guard let waiter = moveWaiters.removeValue(forKey: index) else {
            throw CaptureSpaceActionFixtureError.unknownOrCompletedRequest(index)
        }
        // The existing native conditional deletion contract is still absent.
        // Exercise original recovery; never fabricate successful native move.
        waiter.resume(throwing: error)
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

private final class CaptureSpaceActionDocuments: OpenedDocumentsProviderProtocol, @unchecked Sendable {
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
            details: CaptureSpaceActionService.details(spaceId: spaceId, objectId: objectId, name: name)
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

private final class CaptureSpaceActionSpaces: ParticipantSpacesStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var spaces: [ParticipantSpaceViewData] = []

    @discardableResult
    func ensure(_ id: String, oneToOne: Bool = false, canEdit: Bool = true) -> SpaceView {
        lock.lock()
        defer { lock.unlock() }
        if let existing = spaces.first(where: { $0.spaceView.targetSpaceId.utf8.elementsEqual(id.utf8) }) {
            return existing.spaceView
        }
        let space = SpaceView(
            id: id, name: "Space \(id)", description: "",
            objectIconImage: .object(.space(.mock)), targetSpaceId: id,
            createdDate: .distantPast, joinDate: .distantPast,
            accountStatus: .spaceActive, localStatus: .ok, spaceAccessType: .private,
            readersLimit: nil, writersLimit: nil, chatId: "", spaceOrder: "",
            spaceType: oneToOne ? .oneToOne : .regular,
            pushNotificationEncryptionKey: "", pushNotificationMode: .all,
            forceAllIds: [], forceMuteIds: [], forceMentionIds: [],
            oneToOneIdentity: "", homepage: .empty
        )
        let permissions = SpacePermissions(
            spaceView: space, spaceAccessType: .private, isOwner: false, participantCanEdit: canEdit, isLocalMode: true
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

private final class CaptureSpaceActionRecency: SpaceRecencyStorageProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var marked: [String] = []
    private var dates: [String: Date] = [:]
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
    func setDate(_ date: Date, for spaceId: String) {
        lock.lock()
        defer { lock.unlock() }
        dates[spaceId] = date
    }
    func lastInteractionDates() -> [String: Date] {
        lock.lock()
        defer { lock.unlock() }
        return dates
    }
}

private final class CaptureSpaceActionSuggestions: QuickCaptureTypeSuggestionServiceProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var count = 0
    var isAvailable: Bool { false }
    var prewarmCount: Int {
        lock.lock()
        defer { lock.unlock() }
        return count
    }
    func prewarm() {
        lock.lock()
        defer { lock.unlock() }
        count += 1
    }
    func suggestType(text: String, typeNames: [String]) async -> String? { nil }
}
