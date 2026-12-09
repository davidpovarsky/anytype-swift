import Foundation
import XCTest
@preconcurrency import Combine
import Services
import AnytypeCore
import SwiftProtobuf
@testable import Anytype

/// Exercises the original consumer and original protocol boundaries with suspended returns.
/// These fixtures do not claim native RPC, mounted-sheet, durable-save or device acceptance.
@MainActor
final class ObjectLayoutPickerOperationLifetimeTests: XCTestCase {
    func testTypeChangeWaitsForExactOriginalPayloadReturnBeforeFeedbackAndDismissal() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.todo)
            XCTAssertTrue(action.accepted)
            XCTAssertTrue(f.model.isPerformingOperation)
            let request = try await f.waitForMutation(0)
            XCTAssertEqual(request, .recommended(objectID: f.requestedObjectID, rawLayout: DetailsLayout.todo.rawValue))
            XCTAssertTrue(f.feedback.events.isEmpty)
            XCTAssertEqual(f.model.selectedLayout, .basic)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .todo), .haptic, .dismiss])
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertEqual(f.model.selectedLayout, .basic)
        }
    }

    func testRapidRepeatedTapsReserveOnlyOneOriginalMutationSynchronously() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let first = f.select(.note)
            let queuedDuplicate = f.select(.profile)
            XCTAssertTrue(first.accepted)
            XCTAssertFalse(queuedDuplicate.accepted)
            _ = try await f.waitForMutation(0)
            let suspendedDuplicate = f.select(.todo)
            XCTAssertFalse(suspendedDuplicate.accepted)
            try await f.waitForAttempt(queuedDuplicate.attempt)
            try await f.waitForAttempt(suspendedDuplicate.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
            try await f.service.complete(0)
            try await f.waitForAttempt(first.attempt)
        }
    }

    func testLiveOriginalSelectionRemainsAuthoritativeDuringAndAfterPendingWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.todo)
            _ = try await f.waitForMutation(0)
            f.document.setRecommended(.profile)
            try await f.waitUntil("original changed selection") { f.model.selectedLayout == .profile }
            XCTAssertTrue(f.model.isPerformingOperation)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.model.selectedLayout, .profile)
            XCTAssertEqual(f.document.details?.recommendedLayoutValue, .profile)
        }
    }

    func testReadOnlyTypeStillDisplaysSelectionAndRejectsMutation() async throws {
        try await withLayoutWorkflowFixture(editable: false) { f in
            f.document.setRecommended(.note, emit: false)
            try await f.load()
            XCTAssertEqual(f.model.selectedLayout, .note)
            XCTAssertEqual(f.model.editingAvailability, .readOnly)
            XCTAssertFalse(f.model.canSelectLayout)
            let action = f.select(.todo)
            XCTAssertFalse(action.accepted)
            try await f.waitForAttempt(action.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testPermissionRevokedBeforeDeferredTaskEntryPreventsOriginalWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.note)
            f.document.setEditable(false, emit: false)
            try await f.waitForAttempt(action.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertTrue(f.feedback.events.isEmpty)
        }
    }

    func testPermissionRevokedDuringNativeCallSuppressesUICompletion() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.profile)
            _ = try await f.waitForMutation(0)
            f.document.setEditable(false, emit: false)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .profile)])
            XCTAssertNil(f.model.operationFailure)
            XCTAssertFalse(f.model.canSelectLayout)
        }
    }

    func testDisappearanceBeforeTaskEntryPreventsTheOriginalWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.note)
            f.model.onDisappear(presentationID: f.model.presentationID)
            try await f.waitForAttempt(action.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertNil(f.model.presentationID)
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testDisappearanceKeepsAdmittedMutationUntilItsUncancelledOriginalReturn() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.todo)
            _ = try await f.waitForMutation(0)
            f.model.onDisappear(presentationID: f.model.presentationID)
            XCTAssertTrue(f.model.isPerformingOperation)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .todo)])
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertEqual(f.document.closeCalls, 0)
        }
    }

    func testReplacementPresentationCannotWriteUntilOldReturnAndCannotReceiveOldSuccess() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let oldID = f.model.presentationID
            let first = f.select(.todo)
            _ = try await f.waitForMutation(0)
            try await f.load()
            XCTAssertNotEqual(f.model.presentationID, oldID)
            let blocked = f.select(.profile)
            XCTAssertFalse(blocked.accepted)
            try await f.service.complete(0)
            try await f.waitForAttempt(first.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .todo)])
            XCTAssertNil(f.model.operationFailure)
            let current = f.select(.profile)
            XCTAssertTrue(current.accepted)
            _ = try await f.waitForMutation(1)
            try await f.service.complete(1)
            try await f.waitForAttempt(current.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .todo), .analytics(.type, .profile), .haptic, .dismiss])
        }
    }

    func testOldFailureCannotAppearInReplacementPresentation() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.load()
            try await f.service.fail(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertFalse(f.model.canRetryOperation)
            XCTAssertTrue(f.feedback.events.isEmpty)
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testOriginalErrorIsVisibleWithoutAutomaticRetryOrOptimisticSelection() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.model.operationFailure?.message, LayoutWorkflowFixtureError.serviceFailure.localizedDescription)
            XCTAssertTrue(f.model.canRetryOperation)
            XCTAssertEqual(f.model.selectedLayout, .basic)
            XCTAssertTrue(f.feedback.events.isEmpty)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testExplicitRetryUsesSameOriginalLayoutAndWaitsForSecondActualReturn() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let first = f.select(.profile)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(first.attempt)
            let retry = f.retry()
            XCTAssertTrue(retry.accepted)
            XCTAssertNil(f.model.operationFailure)
            let request = try await f.waitForMutation(1)
            XCTAssertEqual(request, .recommended(objectID: f.requestedObjectID, rawLayout: DetailsLayout.profile.rawValue))
            XCTAssertTrue(f.feedback.events.isEmpty)
            try await f.service.complete(1)
            try await f.waitForAttempt(retry.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .profile), .haptic, .dismiss])
        }
    }

    func testExplicitRetryRevalidatesPermissionBeforeAnotherOriginalWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let first = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(first.attempt)
            f.document.setEditable(false, emit: false)
            let retry = f.retry()
            XCTAssertFalse(retry.accepted)
            try await f.waitForAttempt(retry.attempt)
            XCTAssertFalse(f.model.canRetryOperation)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testOldRetryCallbackCannotWriteIntoAReplacementPresentation() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let oldID = f.model.presentationID
            let first = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(first.attempt)
            try await f.load()
            let retry = f.retry(presentationID: oldID)
            XCTAssertFalse(retry.accepted)
            try await f.waitForAttempt(retry.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testDismissedFailureHasNoRetryIntent() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let first = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(first.attempt)
            f.model.dismissOperationFailure(presentationID: f.model.presentationID)
            XCTAssertNil(f.model.operationFailure)
            let retry = f.retry()
            XCTAssertFalse(retry.accepted)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testWrongActualObjectIdentityRejectsWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setIdentity(objectID: "different-original-object")
            try await f.load()
            let action = f.select(.note)
            XCTAssertFalse(action.accepted)
            XCTAssertFalse(f.model.hasLiveDetails)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testWrongProviderSpaceFailsClosedWithoutReplacingProvider() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setIdentity(spaceID: "different-original-space")
            try await f.load()
            XCTAssertEqual(f.provider.requests, [.init(objectID: f.requestedObjectID, spaceID: f.requestedSpaceID, mode: .handling)])
            XCTAssertFalse(f.model.canSelectLayout)
            XCTAssertFalse(f.select(.note).accepted)
            XCTAssertEqual(f.provider.requests.count, 1)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testForeignDetailsIdentifierRejectsWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            let details = try XCTUnwrap(f.document.details)
            f.document.setDetails(ObjectDetails(id: "foreign-details", values: details.values), emit: false)
            try await f.load()
            XCTAssertFalse(f.select(.todo).accepted)
            XCTAssertFalse(f.model.hasLiveDetails)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testForeignDetailsSpaceRejectsWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.updateDetails([BundledPropertyKey.spaceId.rawValue: "foreign-space".protobufValue], emit: false)
            try await f.load()
            XCTAssertFalse(f.select(.todo).accepted)
            XCTAssertFalse(f.model.hasLiveDetails)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testDocumentClosureBeforeDeferredEntryPreventsWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.note)
            f.document.setOpened(false)
            try await f.waitForAttempt(action.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertTrue(f.feedback.events.isEmpty)
        }
    }

    func testNonHandlingOriginalDocumentCannotAdmitWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setMode(.preview)
            try await f.load()
            XCTAssertFalse(f.select(.note).accepted)
            XCTAssertFalse(f.model.canSelectLayout)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testRequestedNonEditorLayoutCannotReachTheOriginalService() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            XCTAssertFalse(f.select(.collection).accepted)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertEqual(f.model.selectedLayout, .basic)
        }
    }

    func testLostObjectTypeEligibilityBeforeQueuedEntryPreventsWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.todo)
            f.document.setResolved(.basic, emit: false)
            try await f.waitForAttempt(action.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testLostRecommendedEditorLayoutBeforeQueuedEntryPreventsWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.todo)
            f.document.setRecommended(.collection, emit: false)
            try await f.waitForAttempt(action.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testMissingLiveDetailsCannotAdmitWrite() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setDetails(nil, emit: false)
            try await f.load()
            XCTAssertFalse(f.select(.note).accepted)
            XCTAssertFalse(f.model.hasLiveDetails)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testChangedDocumentIdentityDuringNativeCallSuppressesFeedbackAndDismissal() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.profile)
            _ = try await f.waitForMutation(0)
            f.document.setIdentity(objectID: "replacement-document")
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .profile)])
            XCTAssertNil(f.model.operationFailure)
        }
    }

    func testChangedDetailsSpaceDuringNativeFailureCannotPublishError() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.profile)
            _ = try await f.waitForMutation(0)
            f.document.updateDetails([BundledPropertyKey.spaceId.rawValue: "replacement-space".protobufValue], emit: false)
            try await f.service.fail(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertFalse(f.model.canRetryOperation)
            XCTAssertTrue(f.feedback.events.isEmpty)
        }
    }

    func testOriginalTypeUsesCanEditDetailsWithoutAnObjectLayoutPermission() async throws {
        try await withLayoutWorkflowFixture { f in
            f.document.setChangeLayout(false, emit: false)
            try await f.load()
            XCTAssertTrue(f.model.canSelectLayout)
            let action = f.select(.note)
            XCTAssertTrue(action.accepted)
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
        }
    }

    func testExistingObjectAPIPreservesSetLayoutAndItsOwnPermissionWithoutANewPresenter() async throws {
        try await withLayoutWorkflowFixture(mode: .object) { f in
            f.document.setEditable(false, emit: false)
            try await f.load()
            let action = f.select(.todo)
            XCTAssertTrue(action.accepted)
            let request = try await f.waitForMutation(0)
            XCTAssertEqual(request, .object(objectID: f.requestedObjectID, layout: .todo))
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.object, .todo), .haptic, .dismiss])
        }
    }

    func testExistingObjectAPICannotSubstituteCanEditDetailsForCanChangeLayout() async throws {
        try await withLayoutWorkflowFixture(mode: .object) { f in
            f.document.setChangeLayout(false, emit: false)
            try await f.load()
            XCTAssertFalse(f.select(.note).accepted)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testAnalyticsCallbackCannotAdmitReentrantWriteOrReviveRetiredUI() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            f.feedback.onAnalytics = {
                XCTAssertTrue(f.model.isPerformingOperation)
                XCTAssertFalse(f.select(.profile).accepted)
                f.model.onDisappear(presentationID: f.model.presentationID)
            }
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .note)])
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testHapticCallbackRetirementPreventsStaleDismissalAndKeepsReservation() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            f.feedback.onHaptic = {
                XCTAssertTrue(f.model.isPerformingOperation)
                XCTAssertFalse(f.select(.profile).accepted)
                f.model.onDisappear(presentationID: f.model.presentationID)
            }
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .note), .haptic])
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testDismissalCallbackCannotAdmitAnotherWriteBeforeCompletionDrains() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            f.feedback.onDismiss = {
                XCTAssertTrue(f.model.isPerformingOperation)
                XCTAssertFalse(f.select(.todo).accepted)
            }
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0)
            try await f.waitForAttempt(action.attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testOriginalServiceCancellationErrorDoesNotBecomeSyntheticSuccess() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let action = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0, cancellation: true)
            try await f.waitForAttempt(action.attempt)
            XCTAssertNotNil(f.model.operationFailure)
            XCTAssertTrue(f.model.canRetryOperation)
            XCTAssertTrue(f.feedback.events.isEmpty)
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testFreshDifferentChoiceClearsOldFailureAndUsesOnlyNewIntent() async throws {
        try await withLayoutWorkflowFixture { f in
            try await f.load()
            let first = f.select(.note)
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(first.attempt)
            let next = f.select(.todo)
            XCTAssertTrue(next.accepted)
            XCTAssertNil(f.model.operationFailure)
            let request = try await f.waitForMutation(1)
            XCTAssertEqual(request, .recommended(objectID: f.requestedObjectID, rawLayout: DetailsLayout.todo.rawValue))
            try await f.service.complete(1)
            try await f.waitForAttempt(next.attempt)
            XCTAssertEqual(f.feedback.events, [.analytics(.type, .todo), .haptic, .dismiss])
        }
    }
}

enum LayoutWorkflowFixtureError: Error, LocalizedError {
    case timeout(String)
    case unknownCall(Int)
    case serviceFailure
    case unexpectedMethod
    case closed

    var errorDescription: String? {
        switch self {
        case .timeout(let description): return "Timed out: \(description)"
        case .unknownCall(let index): return "Unknown original layout call \(index)"
        case .serviceFailure: return "שגיאת שירות מקורית — e\u{0301}"
        case .unexpectedMethod: return "Unexpected original protocol method"
        case .closed: return "Closed component fixture"
        }
    }
}

private enum LayoutWorkflowTaskScope {
    @TaskLocal static var lifetime: LayoutWorkflowTaskLifetime?
}

private final class LayoutWorkflowTaskLifetime: Sendable {
    private let completion: LayoutWorkflowTaskCompletion
    init(_ completion: LayoutWorkflowTaskCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class LayoutWorkflowTaskCompletion: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    var isFinished: Bool { lock.withLock { finished } }
    func finish() { lock.withLock { finished = true } }
}

@MainActor
func withLayoutWorkflowFixture(
    mode: ObjectLayoutPickerMode = .type,
    editable: Bool = true,
    _ body: @MainActor (LayoutWorkflowFixture) async throws -> Void
) async throws {
    let fixture = LayoutWorkflowFixture(mode: mode, editable: editable)
    do {
        try await body(fixture)
        try await fixture.close()
    } catch {
        do { try await fixture.close() }
        catch { XCTFail("Original layout fixture cleanup failed: \(error)") }
        throw error
    }
}

@MainActor
final class LayoutWorkflowFeedback {
    enum Event: Equatable {
        case analytics(ObjectLayoutPickerMode, DetailsLayout)
        case haptic
        case dismiss
    }
    var events: [Event] = []
    var onAnalytics: (() -> Void)?
    var onHaptic: (() -> Void)?
    var onDismiss: (() -> Void)?

    func record(_ mode: ObjectLayoutPickerMode, _ layout: DetailsLayout) {
        events.append(.analytics(mode, layout))
        onAnalytics?()
    }
    func haptic() {
        events.append(.haptic)
        onHaptic?()
    }
    func dismiss() {
        events.append(.dismiss)
        onDismiss?()
    }
}

@MainActor
final class LayoutWorkflowFixture {
    struct Read {
        let index: Int
        let attempt: Int
    }
    let requestedObjectID = "original-type-" + UUID().uuidString
    let requestedSpaceID = "original-space-" + UUID().uuidString
    let document: LayoutWorkflowDocument
    let provider: LayoutWorkflowProvider
    let service = LayoutWorkflowControlledService()
    let feedback = LayoutWorkflowFeedback()
    private var storedModel: ObjectLayoutPickerViewModel?
    private var attempts: [LayoutWorkflowTaskCompletion] = []
    private var reads: [Task<Void, Never>] = []
    private var closed = false

    var model: ObjectLayoutPickerViewModel {
        precondition(storedModel != nil)
        return storedModel!
    }

    init(mode: ObjectLayoutPickerMode, editable: Bool) {
        document = LayoutWorkflowDocument(
            objectID: requestedObjectID, spaceID: requestedSpaceID,
            resolvedLayout: mode == .type ? .objectType : .basic,
            editable: editable
        )
        provider = LayoutWorkflowProvider(document: document)
        let feedback = feedback
        storedModel = ObjectLayoutPickerViewModel(
            mode: mode, objectId: requestedObjectID, spaceId: requestedSpaceID,
            analyticsType: .custom, detailsService: service,
            openDocumentsProvider: provider,
            recordSuccessfulChange: { feedback.record($0, $1) },
            selectionFeedback: { feedback.haptic() }
        )
    }

    @discardableResult
    func capture(_ action: () -> Void) -> Int {
        let index = attempts.count
        let completion = LayoutWorkflowTaskCompletion()
        attempts.append(completion)
        LayoutWorkflowTaskScope.$lifetime.withValue(
            LayoutWorkflowTaskLifetime(completion), operation: action
        )
        return index
    }

    @discardableResult
    func select(_ layout: DetailsLayout, presentationID: UUID? = nil) -> (attempt: Int, accepted: Bool) {
        let id = presentationID ?? model.presentationID
        let feedback = feedback
        var accepted = false
        let attempt = capture {
            accepted = model.didSelectLayout(layout, presentationID: id) { feedback.dismiss() }
        }
        return (attempt, accepted)
    }

    @discardableResult
    func retry(presentationID: UUID? = nil) -> (attempt: Int, accepted: Bool) {
        let id = presentationID ?? model.presentationID
        let feedback = feedback
        var accepted = false
        let attempt = capture {
            accepted = model.retryOperation(presentationID: id) { feedback.dismiss() }
        }
        return (attempt, accepted)
    }

    @discardableResult
    func startRead(cancelBeforeEntry: Bool = false) -> Read {
        let index = reads.count
        let model = model
        let attempt = capture {
            let task = Task { @MainActor [weak model] in
                guard let model else { return }
                await model.startDocumentSubscription()
            }
            reads.append(task)
            if cancelBeforeEntry { task.cancel() }
        }
        return Read(index: index, attempt: attempt)
    }

    @discardableResult
    func load() async throws -> Read {
        let previous = model.presentationID
        let read = startRead()
        try await waitUntil("matching layout presentation") {
            self.model.presentationID != nil && self.model.presentationID != previous
        }
        return read
    }

    func cancelRead(_ read: Read) { reads[read.index].cancel() }

    func waitForMutation(_ index: Int) async throws -> LayoutWorkflowControlledService.Call {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let request = await service.request(index) { return request }
            guard clock.now < deadline else { throw LayoutWorkflowFixtureError.timeout("mutation \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil("original task lifetime \(index)") { self.attempts[index].isFinished }
    }

    func waitUntil(_ description: String, _ condition: @MainActor () -> Bool) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !condition() {
            guard clock.now < deadline else { throw LayoutWorkflowFixtureError.timeout(description) }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func close() async throws {
        guard !closed else { return }
        closed = true
        feedback.onAnalytics = nil
        feedback.onHaptic = nil
        feedback.onDismiss = nil
        storedModel?.onDisappear(presentationID: storedModel?.presentationID)
        for read in reads { read.cancel() }
        await service.close()
        // Release every controlled RPC on error, then await inherited consumer tasks.
        // No cancelled reader is allowed to strand an admitted original mutation.
        for index in attempts.indices { try await waitForAttempt(index) }
        let pending = await service.pendingCount
        XCTAssertEqual(pending, 0)
        XCTAssertEqual(document.activeObservations, 0)
        XCTAssertEqual(document.closeCalls, 0)
        reads.removeAll()
        storedModel = nil
    }
}

actor LayoutWorkflowControlledService: DetailsServiceProtocol {
    enum Call: Equatable, Sendable {
        case recommended(objectID: String, rawLayout: Int)
        case object(objectID: String, layout: DetailsLayout)
    }
    private var calls: [Call] = []
    private var pending: [Int: CheckedContinuation<Void, Error>] = [:]
    private var cancellationAtReturn: [Int: Bool] = [:]
    private var closed = false

    var requestCount: Int { calls.count }
    var pendingCount: Int { pending.count }
    func request(_ index: Int) -> Call? { calls.indices.contains(index) ? calls[index] : nil }
    func returnWasCancelled(_ index: Int) -> Bool? { cancellationAtReturn[index] }

    private func enter(_ call: Call) async throws {
        guard !closed else { throw LayoutWorkflowFixtureError.closed }
        let index = calls.count
        calls.append(call)
        do {
            try await withCheckedThrowingContinuation { continuation in
                pending[index] = continuation
            }
            cancellationAtReturn[index] = Task.isCancelled
        } catch {
            cancellationAtReturn[index] = Task.isCancelled
            throw error
        }
    }

    func updateBundledDetails(objectId: String, bundledDetails: [BundledDetails]) async throws {
        guard bundledDetails.count == 1,
              case .recommendedLayout(let rawLayout) = bundledDetails[0] else {
            XCTFail("The type route must preserve its one original recommended-layout payload")
            throw LayoutWorkflowFixtureError.unexpectedMethod
        }
        try await enter(.recommended(objectID: objectId, rawLayout: rawLayout))
    }

    func setLayout(objectId: String, detailsLayout: DetailsLayout) async throws {
        try await enter(.object(objectID: objectId, layout: detailsLayout))
    }

    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws {
        XCTFail("Unexpected alternate property writer")
        throw LayoutWorkflowFixtureError.unexpectedMethod
    }

    func setCover(
        objectId: String, spaceId: String, source: FileUploadingSource,
        createdInContext: String, createdInContextRef: String
    ) async throws {
        XCTFail("Unexpected upload producer")
        throw LayoutWorkflowFixtureError.unexpectedMethod
    }

    func setCover(objectId: String, imageObjectId: String) async throws {
        XCTFail("Unexpected cover producer")
        throw LayoutWorkflowFixtureError.unexpectedMethod
    }

    func complete(_ index: Int) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw LayoutWorkflowFixtureError.unknownCall(index)
        }
        continuation.resume()
    }

    func fail(_ index: Int, cancellation: Bool = false) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw LayoutWorkflowFixtureError.unknownCall(index)
        }
        if cancellation { continuation.resume(throwing: CancellationError()) }
        else { continuation.resume(throwing: LayoutWorkflowFixtureError.serviceFailure) }
    }

    func close() {
        closed = true
        let remaining = Array(pending.values)
        pending.removeAll()
        for continuation in remaining { continuation.resume(throwing: CancellationError()) }
    }
}

final class LayoutWorkflowProvider: OpenedDocumentsProviderProtocol, @unchecked Sendable {
    struct Request: Equatable {
        let objectID: String
        let spaceID: String
        let mode: DocumentMode
    }
    let original: LayoutWorkflowDocument
    private let lock = NSLock()
    private var calls: [Request] = []
    var requests: [Request] { lock.withLock { calls } }

    init(document: LayoutWorkflowDocument) { original = document }

    func document(objectId: String, spaceId: String, mode: DocumentMode) -> any BaseDocumentProtocol {
        lock.withLock { calls.append(.init(objectID: objectId, spaceID: spaceId, mode: mode)) }
        return original
    }

    func setDocument(objectId: String, spaceId: String, mode: DocumentMode) -> any SetDocumentProtocol {
        XCTFail("The original picker must consume its original BaseDocument")
        preconditionFailure("Unexpected Set document construction in layout fixture")
    }
}

private final class LayoutWorkflowObservationLease: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    private let document: LayoutWorkflowDocument

    init(_ document: LayoutWorkflowDocument) {
        self.document = document
        document.observationStarted()
    }

    func finish() {
        let shouldFinish = lock.withLock {
            guard !finished else { return false }
            finished = true
            return true
        }
        if shouldFinish { document.observationFinished() }
    }
}

final class LayoutWorkflowDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var storedObjectID: String
    private var storedSpaceID: String
    private var storedDetails: ObjectDetails?
    private var storedMode: DocumentMode = .handling
    private var opened = true
    private var allowed: ObjectPermissions
    private var active = 0
    private var maximumActive = 0
    private var started = 0
    private var closed = 0
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private let information = InfoContainer()
    let detailsStorage = ObjectDetailsStorage()

    var objectId: String { lock.withLock { storedObjectID } }
    var spaceId: String { lock.withLock { storedSpaceID } }
    var isOpened: Bool { lock.withLock { opened } }
    var permissions: ObjectPermissions { lock.withLock { allowed } }
    var details: ObjectDetails? { lock.withLock { storedDetails } }
    var mode: DocumentMode { lock.withLock { storedMode } }
    var activeObservations: Int { lock.withLock { active } }
    var maximumActiveObservations: Int { lock.withLock { maximumActive } }
    var observationCount: Int { lock.withLock { started } }
    var closeCalls: Int { lock.withLock { closed } }
    var infoContainer: any InfoContainerProtocol { information }
    var children: [BlockInformation] { [] }
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { false }
    var isEmpty: Bool { false }
    var syncStatus: SpaceSyncStatus? { nil }

    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> {
        Deferred { [self] () -> AnyPublisher<[BaseDocumentUpdate], Never> in
            let lease = LayoutWorkflowObservationLease(self)
            return updates
                .handleEvents(receiveCompletion: { _ in lease.finish() }, receiveCancel: { lease.finish() })
                .eraseToAnyPublisher()
        }.eraseToAnyPublisher()
    }

    init(objectID: String, spaceID: String, resolvedLayout: DetailsLayout, editable: Bool) {
        storedObjectID = objectID
        storedSpaceID = spaceID
        var permissions = ObjectPermissions()
        permissions.canEditDetails = editable
        permissions.canChangeLayout = editable
        allowed = permissions
        let details = ObjectDetails(id: objectID, values: [
            BundledPropertyKey.name.rawValue: "סוג מקורי e\u{0301} 👩🏽‍💻".protobufValue,
            BundledPropertyKey.spaceId.rawValue: spaceID.protobufValue,
            BundledPropertyKey.recommendedLayout.rawValue: DetailsLayout.basic.rawValue.protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: resolvedLayout.rawValue.protobufValue
        ])
        storedDetails = details
        detailsStorage.add(details: details)
    }

    fileprivate func observationStarted() {
        lock.withLock {
            active += 1
            started += 1
            maximumActive = max(maximumActive, active)
        }
    }
    fileprivate func observationFinished() { lock.withLock { active -= 1 } }

    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        syncPublisher
            .merge(with: Just(isOpened ? update : []))
            .map { incoming in
                incoming.contains(.general) ? update : update.filter { incoming.contains($0) }
            }
            .filter { !$0.isEmpty }
            .eraseToAnyPublisher()
    }

    func setEditable(_ value: Bool, emit: Bool = true) {
        lock.withLock { allowed.canEditDetails = value }
        if emit { updates.send([.permissions]) }
    }
    func setChangeLayout(_ value: Bool, emit: Bool = true) {
        lock.withLock { allowed.canChangeLayout = value }
        if emit { updates.send([.permissions]) }
    }
    func setOpened(_ value: Bool, emit: Bool = false) {
        lock.withLock { opened = value }
        if emit { updates.send([.general]) }
    }
    func setMode(_ value: DocumentMode) { lock.withLock { storedMode = value } }
    func setIdentity(objectID: String? = nil, spaceID: String? = nil) {
        lock.withLock {
            if let objectID { storedObjectID = objectID }
            if let spaceID { storedSpaceID = spaceID }
        }
    }
    func setDetails(_ value: ObjectDetails?, emit: Bool = true) {
        if let value { detailsStorage.add(details: value) }
        lock.withLock { storedDetails = value }
        if emit { updates.send([.details(id: objectId)]) }
    }
    func updateDetails(_ values: [String: Google_Protobuf_Value], emit: Bool = true) {
        guard let current = details else { return }
        setDetails(current.updated(by: values), emit: emit)
    }
    func setRecommended(_ value: DetailsLayout, emit: Bool = true) {
        updateDetails([BundledPropertyKey.recommendedLayout.rawValue: value.rawValue.protobufValue], emit: emit)
    }
    func setResolved(_ value: DetailsLayout, emit: Bool = true) {
        updateDetails([BundledPropertyKey.resolvedLayout.rawValue: value.rawValue.protobufValue], emit: emit)
    }
    func signalGeneral() { updates.send([.general]) }
    func finishUpdates() { updates.send(completion: .finished) }

    @MainActor func open() async throws { setOpened(true, emit: true) }
    @MainActor func update() async throws { signalGeneral() }
    @MainActor func close() async throws {
        lock.withLock { closed += 1 }
        setOpened(false, emit: true)
    }
}
