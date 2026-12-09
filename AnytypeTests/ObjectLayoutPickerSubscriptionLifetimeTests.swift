import Foundation
import XCTest
import Services
import AnytypeCore
import SwiftProtobuf
@testable import Anytype

/// Consumer-level checks of the existing document's publisher and lifetime.
/// Mounted SwiftUI task ordering, visual RTL and native provider opening remain separate gates.
@MainActor
final class ObjectLayoutPickerSubscriptionLifetimeTests: XCTestCase {
    func testInitialOriginalTypeDetailsSelectTheirActualRecommendedLayout() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setRecommended(.profile, emit: false)
            try await f.load()
            XCTAssertTrue(f.model.hasLiveDetails)
            XCTAssertEqual(f.model.selectedLayout, .profile)
            XCTAssertEqual(f.model.editingAvailability, .editable)
            XCTAssertEqual(f.provider.requests, [.init(objectID: f.requestedObjectID, spaceID: f.requestedSpaceID, mode: .handling)])
            XCTAssertEqual(f.document.activeObservations, 1)
        }
    }

    func testAllFourOriginalEditorLayoutsRemainAuthoritativeWithoutAdditionalValues() async throws {
        XCTAssertEqual(DetailsLayout.editorLayouts, [.note, .basic, .profile, .todo])
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            for layout in DetailsLayout.editorLayouts {
                f.document.setRecommended(layout)
                try await f.waitUntil("original layout \(layout.rawValue)") {
                    f.model.selectedLayout == layout
                }
                XCTAssertTrue(f.model.canSelectLayout)
            }
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testPermissionOnlySyncRefreshesReadOnlyStateAndRestoration() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setRecommended(.note, emit: false)
            try await f.load()
            f.document.setEditable(false)
            try await f.waitUntil("permission-only readonly") {
                f.model.editingAvailability == .readOnly
            }
            XCTAssertEqual(f.model.selectedLayout, .note)
            XCTAssertFalse(f.model.canSelectLayout)
            f.document.setEditable(true)
            try await f.waitUntil("permission-only restored") {
                f.model.editingAvailability == .editable
            }
            XCTAssertTrue(f.model.canSelectLayout)
        }
    }

    func testOriginalDetailsPublisherUpdatesSelectionWithoutAWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            f.document.setRecommended(.todo)
            try await f.waitUntil("original details refresh") { f.model.selectedLayout == .todo }
            XCTAssertTrue(f.model.hasLiveDetails)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertTrue(f.feedback.events.isEmpty)
        }
    }

    func testCancelledBeforeEntryAcquiresNeitherProviderNorObservation() async throws {
        try await withLayoutWorkflowFixture { f in
            let read = f.startRead(cancelBeforeEntry: true)
            try await f.waitForAttempt(read.attempt)
            XCTAssertNil(f.model.presentationID)
            XCTAssertTrue(f.provider.requests.isEmpty)
            XCTAssertEqual(f.document.observationCount, 0)
            XCTAssertEqual(f.document.activeObservations, 0)
        }
    }

    func testRepeatedSetupRetiresPriorObservationBeforeAcquiringItsReplacement() async throws {
        try await withLayoutWorkflowFixture { f in
            let first = try await f.load()
            let firstID = f.model.presentationID
            _ = try await f.load()
            try await f.waitForAttempt(first.attempt)
            XCTAssertNotEqual(f.model.presentationID, firstID)
            XCTAssertEqual(f.document.observationCount, 2)
            XCTAssertEqual(f.document.activeObservations, 1)
            XCTAssertEqual(f.document.maximumActiveObservations, 1)
            XCTAssertEqual(f.provider.requests.count, 1)
        }
    }

    func testOldCancellationCannotRetireTheNewPresentationOrSubscription() async throws {
        try await withLayoutWorkflowFixture { f in
            let old = try await f.load()
            _ = try await f.load()
            let currentID = f.model.presentationID
            f.cancelRead(old)
            try await f.waitForAttempt(old.attempt)
            XCTAssertEqual(f.model.presentationID, currentID)
            XCTAssertEqual(f.document.activeObservations, 1)
            f.document.setRecommended(.profile)
            try await f.waitUntil("current read survived old cancellation") {
                f.model.selectedLayout == .profile
            }
        }
    }

    func testOldDisappearCallbackCannotRetireCurrentPresentation() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let oldID = f.model.presentationID
            try await f.load()
            let currentID = f.model.presentationID
            f.model.onDisappear(presentationID: oldID)
            XCTAssertEqual(f.model.presentationID, currentID)
            XCTAssertEqual(f.document.activeObservations, 1)
            XCTAssertTrue(f.model.canSelectLayout)
        }
    }

    func testOldCloseCallbackCannotCloseCurrentPresentation() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let oldID = f.model.presentationID
            try await f.load()
            let currentID = f.model.presentationID
            XCTAssertFalse(f.model.close(presentationID: oldID))
            XCTAssertEqual(f.model.presentationID, currentID)
            XCTAssertEqual(f.document.activeObservations, 1)
        }
    }

    func testMatchingCloseRetiresOnlyTheConsumerAndNeverClosesProviderDocument() async throws {
        try await withLayoutWorkflowFixture { f in
            let read = try await f.load()
            XCTAssertTrue(f.model.close(presentationID: f.model.presentationID))
            try await f.waitForAttempt(read.attempt)
            XCTAssertNil(f.model.presentationID)
            XCTAssertFalse(f.model.hasLiveDetails)
            XCTAssertEqual(f.model.editingAvailability, .unavailable)
            XCTAssertEqual(f.document.activeObservations, 0)
            XCTAssertEqual(f.document.closeCalls, 0)
            XCTAssertTrue(f.document.isOpened)
        }
    }

    func testMatchingTaskCancellationRetiresConsumerWithoutClosingTheDocument() async throws {
        try await withLayoutWorkflowFixture { f in
            let read = try await f.load()
            f.cancelRead(read)
            try await f.waitForAttempt(read.attempt)
            XCTAssertNil(f.model.presentationID)
            XCTAssertEqual(f.document.activeObservations, 0)
            XCTAssertEqual(f.document.closeCalls, 0)
            XCTAssertTrue(f.document.isOpened)
            XCTAssertFalse(f.model.canSelectLayout)
        }
    }

    func testWrongReturnedSpaceNeverBecomesAnEditableProjection() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setIdentity(spaceID: "provider-returned-other-space")
            try await f.load()
            XCTAssertFalse(f.model.hasLiveDetails)
            XCTAssertEqual(f.model.editingAvailability, .unavailable)
            XCTAssertFalse(f.model.canSelectLayout)
            XCTAssertEqual(f.provider.requests.count, 1)
            XCTAssertEqual(f.document.closeCalls, 0)
        }
    }

    func testOriginalDelayedOpenUpdatesTheSameDocumentWithoutConsumerOpeningOrReplacingIt() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setOpened(false)
            f.document.setRecommended(.note, emit: false)
            try await f.load()
            XCTAssertFalse(f.model.hasLiveDetails)
            XCTAssertFalse(f.model.canSelectLayout)
            f.document.setOpened(true, emit: true)
            try await f.waitUntil("original document opened") { f.model.hasLiveDetails }
            XCTAssertEqual(f.model.selectedLayout, .note)
            XCTAssertTrue(f.model.canSelectLayout)
            XCTAssertEqual(f.provider.requests.count, 1)
            XCTAssertEqual(f.document.closeCalls, 0)
        }
    }

    func testClosureWithoutPublisherEventStillBlocksLiveAdmission() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            f.document.setOpened(false)
            XCTAssertFalse(f.model.canSelectLayout)
            XCTAssertFalse(f.select(.todo).accepted)
            XCTAssertFalse(f.model.hasLiveDetails)
            XCTAssertEqual(f.model.editingAvailability, .unavailable)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testOriginalVersionModeCannotProjectAnEditableLayout() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setMode(.version("original-revision"))
            try await f.load()
            XCTAssertFalse(f.model.hasLiveDetails)
            XCTAssertFalse(f.model.canSelectLayout)
            XCTAssertEqual(f.model.editingAvailability, .unavailable)
        }
    }

    func testForeignDetailsAreNotProjectedAsQualifiedOriginalSelection() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.updateDetails([BundledPropertyKey.spaceId.rawValue: "other-space".protobufValue], emit: false)
            f.document.setRecommended(.todo, emit: false)
            try await f.load()
            XCTAssertFalse(f.model.hasLiveDetails)
            XCTAssertEqual(f.model.selectedLayout, .basic)
            XCTAssertEqual(f.model.editingAvailability, .unavailable)
        }
    }

    func testReadOnlyPermissionRefreshStillAllowsOriginalSelectionUpdates() async throws {
        try await withLayoutWorkflowFixture(editable: false) { f in
            try await f.load()
            f.document.setRecommended(.profile)
            try await f.waitUntil("readonly original selection") { f.model.selectedLayout == .profile }
            XCTAssertTrue(f.model.hasLiveDetails)
            XCTAssertEqual(f.model.editingAvailability, .readOnly)
            XCTAssertFalse(f.model.canSelectLayout)
        }
    }

    func testReappearanceReusesOriginalLazyProviderAndCreatesOnlyOneCurrentObservation() async throws {
        try await withLayoutWorkflowFixture { f in
            let old = try await f.load()
            f.model.onDisappear(presentationID: f.model.presentationID)
            try await f.waitForAttempt(old.attempt)
            f.document.setRecommended(.todo, emit: false)
            try await f.load()
            XCTAssertEqual(f.provider.requests.count, 1)
            XCTAssertEqual(f.document.observationCount, 2)
            XCTAssertEqual(f.document.activeObservations, 1)
            XCTAssertEqual(f.model.selectedLayout, .todo)
        }
    }

    func testCancellingReaderDoesNotCancelAnAlreadyAdmittedOriginalMutation() async throws {
        try await withLayoutWorkflowFixture { f in
            let read = try await f.load()
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            f.cancelRead(read)
            try await f.waitForAttempt(read.attempt)
            XCTAssertTrue(f.model.isPerformingOperation)
            XCTAssertEqual(f.document.activeObservations, 0)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .note)])
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testPublisherCompletionDoesNotCancelOrManufactureNativeMutationCompletion() async throws {
        try await withLayoutWorkflowFixture { f in
            let read = try await f.load()
            let action = f.select(.profile)
            _ = try await f.waitForMutation(0)
            f.document.finishUpdates()
            XCTAssertTrue(f.model.isPerformingOperation)
            XCTAssertEqual(f.document.activeObservations, 0)
            XCTAssertTrue(f.feedback.events.isEmpty)
            f.cancelRead(read)
            try await f.waitForAttempt(read.attempt)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .profile)])
        }
    }

    func testOnlyMatchingDisappearanceClearsCurrentFailureAndRetryIntent() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(action.attempt)
            f.model.onDisappear(presentationID: UUID())
            XCTAssertNotNil(f.model.operationFailure)
            XCTAssertTrue(f.model.canRetryOperation)
            f.model.onDisappear(presentationID: f.model.presentationID)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertFalse(f.model.canRetryOperation)
            XCTAssertNil(f.model.presentationID)
        }
    }

    func testNilPresentationCallbacksCannotCloseOrWriteIntoCurrentPresentation() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let currentID = f.model.presentationID
            f.model.onDisappear(presentationID: nil)
            XCTAssertFalse(f.model.close(presentationID: nil))
            XCTAssertFalse(f.model.didSelectLayout(.todo, presentationID: nil) {
                XCTFail("An unbound callback must not dismiss")
            })
            XCTAssertEqual(f.model.presentationID, currentID)
            XCTAssertEqual(f.document.activeObservations, 1)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testChangedActualSpaceSyncInvalidatesAnAlreadyVisibleEditableProjection() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            XCTAssertEqual(f.model.editingAvailability, .editable)
            f.document.setIdentity(spaceID: "changed-original-space")
            f.document.signalGeneral()
            try await f.waitUntil("actual Space invalidation") {
                f.model.editingAvailability == .unavailable
            }
            XCTAssertFalse(f.model.hasLiveDetails)
            XCTAssertFalse(f.model.canSelectLayout)
            XCTAssertFalse(f.select(.todo).accepted)
            XCTAssertEqual(f.document.closeCalls, 0)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

}
