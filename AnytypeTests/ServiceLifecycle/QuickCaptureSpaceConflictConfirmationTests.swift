import Foundation
import XCTest
import Combine
import Services
@testable import Anytype

/// Exercises the ORIGINAL coordinator with controlled completions at its
/// existing service/document protocols. These are App-host component cases:
/// they do not replace the native service or establish RPC/storage atomicity.
/// The reviewed-confirmation cases require the candidate's new consumer API.
/// Keep all six pre-existing Quick Capture fixture bodies unchanged.
@MainActor
final class QuickCaptureSpaceConflictConfirmationTests: XCTestCase {
    func testReviewedKeepBothOpensTargetWithoutClearingSource() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            let attempt = try fixture.keep(review)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-target")
            XCTAssertEqual(fixture.model.editorData?.spaceId, "target")
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testReviewedDiscardResolvesTargetThenClearsExactSourceBytes() async throws {
        try await withFixture { fixture in
            let source = "מקור e\u{0301} 😀"
            let target = "יעד & <ב>"
            try await fixture.open(source)
            let review = try await fixture.review(target)
            fixture.service.holdClear = true
            let attempt = try fixture.discard(review)
            let clear = try await fixture.waitForRequest(.clear)
            XCTAssertEqual(Array(try XCTUnwrap(clear.objectId).utf8), Array("draft-\(source)".utf8))
            XCTAssertEqual(Array(clear.spaceId.utf8), Array(source.utf8))
            let obtain = try XCTUnwrap(fixture.service.requests(of: .obtain).last)
            XCTAssertEqual(Array(obtain.spaceId.utf8), Array(target.utf8))
            XCTAssertLessThan(obtain.index, clear.index)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-\(source)")
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(Array(try XCTUnwrap(fixture.model.editorData?.spaceId).utf8), Array(target.utf8))
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-\(source)"])
        }
    }

    func testReviewIsConsumedSynchronouslyAndCannotBeReplayedAfterCompletion() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.service.holdObtainSpaces.insert("target")
            let attempt = try fixture.discard(review)
            XCTAssertTrue(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(review))
            XCTAssertNil(fixture.model.onKeepBothDrafts(review))
            let target = try await fixture.waitForRequest(.obtain, spaceId: "target")
            try fixture.service.completeObtain(target.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(review))
            XCTAssertEqual(fixture.service.requests(of: .obtain).filter { $0.spaceId == "target" }.count, 1)
            XCTAssertEqual(fixture.service.requests(of: .clear).count, 1)
        }
    }

    func testExplicitCancelRetiresItsReviewedAction() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.model.onCancelSpaceSwitch(review)
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(review))
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.pendingSpaceSwitchConfirmation)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testPresentationBindingCanCloseBeforeOrAfterTheSelectedAction() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            // SwiftUI closes its presentation for an action as well as a cancel.
            fixture.model.onSpaceSwitchPresentationDismissed()
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            let attempt = try fixture.keep(review)
            fixture.model.onSpaceSwitchPresentationDismissed()
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-target")
            XCTAssertNil(fixture.model.pendingSpaceSwitchConfirmation)
        }
    }

    func testRetainedCancelCannotRetireANewerConfirmation() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let old = try await fixture.review("first-target")
            fixture.model.onCancelSpaceSwitch(old)
            let current = try await fixture.review("second-target")
            fixture.model.onCancelSpaceSwitch(old)
            let attempt = try fixture.keep(current)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.spaceId, "second-target")
        }
    }

    func testReopeningSameDraftInstanceAndIdsRetiresTheOldReview() async throws {
        try await withFixture { fixture in
            fixture.documents.reuseOpenedDocument = true
            try await fixture.open("source")
            let firstDocument = try XCTUnwrap(fixture.documents.lastDocument)
            let old = try await fixture.review("target")
            try await fixture.open("source")
            XCTAssertTrue(firstDocument === fixture.documents.lastDocument)
            let current = try await fixture.review("target")
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(old))
            let attempt = try fixture.keep(current)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testDismissedCoordinatorRejectsRetainedReviewAndDirectAction() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            let dismissal = fixture.dismiss()
            try await fixture.waitForAttempt(dismissal)
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(review))
            let direct = fixture.run {
                await fixture.model.onDiscardCurrentDraft(fixture.space("target"))
            }
            try await fixture.waitForAttempt(direct)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertNil(fixture.model.pendingSpaceSwitchConfirmation)
        }
    }

    func testOpaqueSourceIdentityUsesExactBytesAtAdmission() async throws {
        try await withFixture { fixture in
            let source = "e\u{0301}"
            try await fixture.open(source)
            let review = try await fixture.review("target")
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            let reviewedId = document.mockObjectId
            document.mockObjectId = reviewedId.precomposedStringWithCanonicalMapping
            XCTAssertEqual(reviewedId, document.mockObjectId)
            XCTAssertNotEqual(Array(reviewedId.utf8), Array(document.mockObjectId.utf8))
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(review))
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testReplacementDuringTargetAwaitPreservesBothDraftsAndNewEditor() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.service.holdObtainSpaces.insert("target")
            let attempt = try fixture.discard(review)
            let target = try await fixture.waitForRequest(.obtain, spaceId: "target")
            try await fixture.open("replacement")
            try fixture.service.completeObtain(target.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testOpaqueSourceSpaceIdentityIsRecheckedAfterTargetAwait() async throws {
        try await withFixture { fixture in
            let source = "e\u{0301}"
            try await fixture.open(source)
            let document = try XCTUnwrap(fixture.documents.lastDocument)
            let review = try await fixture.review("target")
            fixture.service.holdObtainSpaces.insert("target")
            let attempt = try fixture.discard(review)
            let target = try await fixture.waitForRequest(.obtain, spaceId: "target")
            document.mockSpaceId = source.precomposedStringWithCanonicalMapping
            XCTAssertEqual(source, document.mockSpaceId)
            XCTAssertNotEqual(Array(source.utf8), Array(document.mockSpaceId.utf8))
            try fixture.service.completeObtain(target.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-\(source)")
        }
    }

    func testDismissalDuringTargetAwaitCancelsBeforeClearAndDrains() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.service.holdObtainSpaces.insert("target")
            let attempt = try fixture.discard(review)
            let target = try await fixture.waitForRequest(.obtain, spaceId: "target")
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertFalse(fixture.isFinished(dismissal))
            // This boundary deliberately returns despite cancellation.
            try fixture.service.completeObtain(target.index)
            try await fixture.waitForAttempt(attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.cancelledOnReturn[target.index], true)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testCancellationWhileTargetReturnsCannotDispatchClear() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.service.holdObtainSpaces.insert("target")
            let attempt = try fixture.discard(review)
            let target = try await fixture.waitForRequest(.obtain, spaceId: "target")
            fixture.cancel(attempt)
            try fixture.service.completeObtain(target.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[target.index], true)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertFalse(fixture.model.isProcessing)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testPrecancelledDirectActionNeverObtainsOrClearsTarget() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = fixture.run {
                withUnsafeCurrentTask { $0?.cancel() }
                await fixture.model.onDiscardCurrentDraft(fixture.space("target"))
            }
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testTargetFailureRetainsSourceAndAllowsAnExplicitNewReview() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let firstReview = try await fixture.review("target")
            fixture.service.holdObtainSpaces.insert("target")
            let first = try fixture.discard(firstReview)
            let target = try await fixture.waitForRequest(.obtain, spaceId: "target")
            try fixture.service.failObtain(target.index)
            try await fixture.waitForAttempt(first)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertNotNil(fixture.model.toastBarData)
            fixture.service.holdObtainSpaces.remove("target")
            let retryReview = try await fixture.review("target")
            XCTAssertNil(fixture.model.onDiscardCurrentDraft(firstReview))
            let retry = try fixture.keep(retryReview)
            try await fixture.waitForAttempt(retry)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-target")
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
        }
    }

    func testClearFailureLeavesTheSourceEditorAndReportsFailure() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.service.holdClear = true
            let attempt = try fixture.discard(review)
            let clear = try await fixture.waitForRequest(.clear)
            try fixture.service.failClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.service.acknowledgedClearIds.isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertNotNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testPositiveClearAcknowledgementSurvivesLateCancellation() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.service.holdClear = true
            let attempt = try fixture.discard(review)
            let clear = try await fixture.waitForRequest(.clear)
            fixture.cancel(attempt)
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.service.cancelledOnReturn[clear.index], true)
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-source"])
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-target")
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertFalse(fixture.model.isProcessing)
        }
    }

    func testPositiveClearAcknowledgementDoesNotResurrectDismissedEditor() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let review = try await fixture.review("target")
            fixture.service.holdClear = true
            let attempt = try fixture.discard(review)
            let clear = try await fixture.waitForRequest(.clear)
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            try fixture.service.completeClear(clear.index)
            try await fixture.waitForAttempt(attempt)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.acknowledgedClearIds, ["draft-source"])
            // The retired owner is not published into again. A fresh sheet owns
            // its own model and resolves through the original service.
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
            XCTAssertTrue(fixture.model.isInteractionLocked)
            XCTAssertNil(fixture.model.pendingSpaceSwitchConfirmation)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testLateContentInspectionCannotPresentForReplacementDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.service.holdInspectSpaces.insert("target")
            let selection = fixture.select("target")
            let inspection = try await fixture.waitForRequest(.inspect, spaceId: "target")
            try await fixture.open("replacement")
            try fixture.service.completeInspection(inspection.index, hasContent: true)
            try await fixture.waitForAttempt(selection)
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.pendingSpaceSwitchConfirmation)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
        }
    }

    func testLateMoveConflictCannotPresentForReplacementDraft() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.service.targetHasContent = false
            fixture.service.holdMove = true
            let selection = fixture.select("target")
            let move = try await fixture.waitForRequest(.move, spaceId: "source")
            try await fixture.open("replacement")
            try fixture.service.failMoveWithConflict(move.index)
            try await fixture.waitForAttempt(selection)
            XCTAssertNil(fixture.model.pendingSpaceSwitch)
            XCTAssertNil(fixture.model.pendingSpaceSwitchConfirmation)
            XCTAssertNil(fixture.model.toastBarData)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
        }
    }

    func testLegacyKeepBothAPIStillWorksWithoutADialog() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = fixture.run {
                await fixture.model.onKeepBothDrafts(fixture.space("target"))
            }
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-target")
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertTrue(fixture.service.requests(of: .cleanup).isEmpty)
        }
    }

    func testLegacyDiscardCannotDiscardItsOwnDestination() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            let attempt = fixture.run {
                await fixture.model.onDiscardCurrentDraft(fixture.space("source"))
            }
            try await fixture.waitForAttempt(attempt)
            XCTAssertEqual(fixture.service.requests(of: .obtain).count, 1)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-source")
        }
    }

    func testLegacyDiscardCapturesSourceBeforeAwaitingItsDestination() async throws {
        try await withFixture { fixture in
            try await fixture.open("source")
            fixture.service.holdObtainSpaces.insert("target")
            let attempt = fixture.run {
                await fixture.model.onDiscardCurrentDraft(fixture.space("target"))
            }
            let target = try await fixture.waitForRequest(.obtain, spaceId: "target")
            try await fixture.open("replacement")
            try fixture.service.completeObtain(target.index)
            try await fixture.waitForAttempt(attempt)
            XCTAssertTrue(fixture.service.requests(of: .clear).isEmpty)
            XCTAssertEqual(fixture.model.editorData?.objectId, "draft-replacement")
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    func testPendingOpenCannotPublishAfterCoordinatorDismissal() async throws {
        try await withFixture { fixture in
            fixture.service.holdObtainSpaces.insert("source")
            let opening = fixture.run { await fixture.model.openDraft(spaceId: "source") }
            let request = try await fixture.waitForRequest(.obtain, spaceId: "source")
            let dismissal = fixture.dismiss()
            try await fixture.waitUntil { fixture.dismissalEntered }
            XCTAssertFalse(fixture.isFinished(dismissal))
            try fixture.service.completeObtain(request.index)
            try await fixture.waitForAttempt(opening)
            try await fixture.waitForAttempt(dismissal)
            XCTAssertEqual(fixture.service.cancelledOnReturn[request.index], true)
            XCTAssertNil(fixture.model.editorData)
            XCTAssertFalse(fixture.model.draftLoadFailed)
            XCTAssertNil(fixture.model.toastBarData)
        }
    }

    private func withFixture(
        _ body: @MainActor (CaptureConfirmationFixture) async throws -> Void
    ) async throws {
        let fixture = CaptureConfirmationFixture()
        do {
            try await body(fixture)
            try await fixture.close()
        } catch {
            do { try await fixture.close() }
            catch { XCTFail("Original capture fixture did not drain: \(error)") }
            throw error
        }
    }
}

private enum CaptureConfirmationFixtureError: Error {
    case timeout
    case unknownOrCompletedRequest(Int)
    case originalServiceFailure
    case unexpectedServiceMethod
}

/// Tracks completion of the original onSelectSpace task without adding a
/// production test hook. Task-local values are inherited by its original Task.
private enum CaptureConfirmationTaskScope {
    @TaskLocal static var lifetime: CaptureConfirmationLifetime?
}

private final class CaptureConfirmationLifetime: Sendable {
    private let completion: CaptureConfirmationCompletion
    init(_ completion: CaptureConfirmationCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class CaptureConfirmationCompletion: @unchecked Sendable {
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
private final class CaptureConfirmationFixture {
    struct Attempt {
        let task: Task<Void, Never>?
        let completion: CaptureConfirmationCompletion
    }

    let service: CaptureConfirmationService
    let documents: CaptureConfirmationDocuments
    let model: QuickCaptureCoordinatorViewModel
    private var attempts: [Attempt] = []
    private var closing = false
    private var closed = false
    private(set) var dismissalEntered = false

    init() {
        let service = CaptureConfirmationService()
        let documents = CaptureConfirmationDocuments()
        self.service = service
        self.documents = documents
        Container.shared.manager.push()
        Container.shared.quickCaptureService.register { service }
        Container.shared.openedDocumentProvider.register { documents }
        Container.shared.participantSpacesStorage.register { CaptureConfirmationSpaces() }
        model = QuickCaptureCoordinatorViewModel { _ in
            XCTFail("A space-conflict action must not publish a draft")
        }
    }

    func space(_ id: String) -> SpaceView {
        .mock(id: id, accountStatus: .spaceActive, localStatus: .ok)
    }

    func open(_ id: String) async throws {
        let opening = run { [model] in await model.openDraft(spaceId: id) }
        try await waitForAttempt(opening)
        XCTAssertEqual(model.editorData?.spaceId, id)
        // The controlled participant boundary is empty. Select the real
        // SpaceView explicitly; no account or production storage is mutated.
        model.spaceView = space(id)
        model.onUserInput()
    }

    func review(_ target: String) async throws -> QuickCaptureSpaceSwitchConfirmation {
        let selection = select(target)
        try await waitForAttempt(selection)
        return try XCTUnwrap(model.pendingSpaceSwitchConfirmation)
    }

    func select(_ target: String) -> Int {
        let completion = CaptureConfirmationCompletion()
        let index = attempts.count
        attempts.append(Attempt(task: nil, completion: completion))
        CaptureConfirmationTaskScope.$lifetime.withValue(CaptureConfirmationLifetime(completion)) {
            model.onSelectSpace(space(target))
        }
        return index
    }

    func keep(_ review: QuickCaptureSpaceSwitchConfirmation) throws -> Int {
        track(try XCTUnwrap(model.onKeepBothDrafts(review)))
    }

    func discard(_ review: QuickCaptureSpaceSwitchConfirmation) throws -> Int {
        track(try XCTUnwrap(model.onDiscardCurrentDraft(review)))
    }

    func run(_ body: @escaping @MainActor () async -> Void) -> Int {
        track(Task { await body() })
    }

    private func track(_ task: Task<Void, Never>) -> Int {
        let completion = CaptureConfirmationCompletion()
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
            guard clock.now < deadline else { throw CaptureConfirmationFixtureError.timeout }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForAttempt(_ index: Int) async throws {
        try await waitUntil { self.isFinished(index) }
    }

    func waitForRequest(
        _ kind: CaptureConfirmationService.Kind,
        spaceId: String? = nil
    ) async throws -> CaptureConfirmationService.Request {
        try await waitUntil {
            self.service.requests(of: kind).contains { spaceId == nil || $0.spaceId == spaceId }
        }
        return try XCTUnwrap(service.requests(of: kind).last { spaceId == nil || $0.spaceId == spaceId })
    }

    func close() async throws {
        guard !closed else { return }
        if !closing {
            closing = true
            _ = dismiss()
            for attempt in attempts { attempt.task?.cancel() }
            service.retire()
        }
        // Resume every controlled suspension before waiting, then restore the
        // previous Factory registrations/cache only after every owner drained.
        for index in attempts.indices { try await waitForAttempt(index) }
        XCTAssertEqual(service.pendingCount, 0)
        Container.shared.manager.pop()
        closed = true
    }
}

/// Controls completion/error ordering at the unchanged original protocol.
/// In held calls it deliberately returns after cancellation, representing an
/// already admitted service/RPC completion. It is not an engine replacement.
@MainActor
private final class CaptureConfirmationService: QuickCaptureServiceProtocol {
    enum Kind: Equatable { case obtain, inspect, clear, move, cleanup }
    struct Request {
        let index: Int
        let kind: Kind
        let spaceId: String
        let objectId: String?
        let targetSpaceId: String?
    }

    var holdObtainSpaces = Set<String>()
    var holdInspectSpaces = Set<String>()
    var holdClear = false
    var holdMove = false
    var targetHasContent = true
    private(set) var acknowledgedClearIds: [String] = []
    private(set) var cancelledOnReturn: [Int: Bool] = [:]
    private var recordedRequests: [Request] = []
    private var obtainWaiters: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var inspectionWaiters: [Int: CheckedContinuation<Bool, Error>] = [:]
    private var clearWaiters: [Int: CheckedContinuation<Void, Error>] = [:]
    private var moveWaiters: [Int: CheckedContinuation<ObjectDetails, Error>] = [:]
    private var retired = false

    nonisolated func lastCaptureSpaceId() -> String? { "source" }
    func discoverDrafts() async throws -> QuickCaptureDraftDiscovery {
        .init(drafts: [], isComplete: true)
    }

    func requests(of kind: Kind) -> [Request] {
        recordedRequests.filter { $0.kind == kind }
    }

    private func record(
        _ kind: Kind, spaceId: String, objectId: String? = nil, targetSpaceId: String? = nil
    ) throws -> Int {
        guard !retired else { throw CancellationError() }
        let index = recordedRequests.count
        recordedRequests.append(Request(
            index: index, kind: kind, spaceId: spaceId,
            objectId: objectId, targetSpaceId: targetSpaceId
        ))
        return index
    }

    nonisolated static func details(spaceId: String, objectId: String? = nil) -> ObjectDetails {
        ObjectDetails(id: objectId ?? "draft-\(spaceId)", values: [
            "spaceId": spaceId.protobufValue,
            "name": "טיוטה e\u{0301} 😀".protobufValue
        ])
    }

    func obtainDraft(spaceId: String) async throws -> ObjectDetails {
        let index = try record(.obtain, spaceId: spaceId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        if holdObtainSpaces.contains(spaceId) {
            return try await withCheckedThrowingContinuation { obtainWaiters[index] = $0 }
        }
        return Self.details(spaceId: spaceId)
    }

    func hasDraftWithContent(spaceId: String) async throws -> Bool {
        let index = try record(.inspect, spaceId: spaceId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        if holdInspectSpaces.contains(spaceId) {
            return try await withCheckedThrowingContinuation { inspectionWaiters[index] = $0 }
        }
        return targetHasContent
    }

    func clearDraft(objectId: String, spaceId: String) async throws {
        let index = try record(.clear, spaceId: spaceId, objectId: objectId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        if holdClear {
            try await withCheckedThrowingContinuation { clearWaiters[index] = $0 }
        }
        acknowledgedClearIds.append(objectId)
    }

    func deleteDraftIfEmpty(objectId: String, spaceId: String) async throws -> Bool {
        _ = try record(.cleanup, spaceId: spaceId, objectId: objectId)
        return false
    }

    func commitDraft(objectId: String, spaceId: String) async throws {
        throw CaptureConfirmationFixtureError.unexpectedServiceMethod
    }

    func moveDraft(objectId: String, from sourceSpaceId: String, to targetSpaceId: String) async throws -> ObjectDetails {
        let index = try record(.move, spaceId: sourceSpaceId, objectId: objectId, targetSpaceId: targetSpaceId)
        defer { cancelledOnReturn[index] = Task.isCancelled }
        if holdMove {
            return try await withCheckedThrowingContinuation { moveWaiters[index] = $0 }
        }
        throw CaptureConfirmationFixtureError.unexpectedServiceMethod
    }

    func completeObtain(_ index: Int) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureConfirmationFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: Self.details(spaceId: recordedRequests[index].spaceId))
    }

    func failObtain(_ index: Int) throws {
        guard let waiter = obtainWaiters.removeValue(forKey: index) else {
            throw CaptureConfirmationFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureConfirmationFixtureError.originalServiceFailure)
    }

    func completeInspection(_ index: Int, hasContent: Bool) throws {
        guard let waiter = inspectionWaiters.removeValue(forKey: index) else {
            throw CaptureConfirmationFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(returning: hasContent)
    }

    func completeClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureConfirmationFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume()
    }

    func failClear(_ index: Int) throws {
        guard let waiter = clearWaiters.removeValue(forKey: index) else {
            throw CaptureConfirmationFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: CaptureConfirmationFixtureError.originalServiceFailure)
    }

    func failMoveWithConflict(_ index: Int) throws {
        guard let waiter = moveWaiters.removeValue(forKey: index) else {
            throw CaptureConfirmationFixtureError.unknownOrCompletedRequest(index)
        }
        waiter.resume(throwing: QuickCaptureError.targetHasContent)
    }

    var pendingCount: Int {
        obtainWaiters.count + inspectionWaiters.count + clearWaiters.count + moveWaiters.count
    }

    func retire() {
        retired = true
        let obtains = Array(obtainWaiters.values)
        let inspections = Array(inspectionWaiters.values)
        let clears = Array(clearWaiters.values)
        let moves = Array(moveWaiters.values)
        obtainWaiters.removeAll()
        inspectionWaiters.removeAll()
        clearWaiters.removeAll()
        moveWaiters.removeAll()
        for waiter in obtains { waiter.resume(throwing: CancellationError()) }
        for waiter in inspections { waiter.resume(throwing: CancellationError()) }
        for waiter in clears { waiter.resume(throwing: CancellationError()) }
        for waiter in moves { waiter.resume(throwing: CancellationError()) }
    }
}

/// Uses the repository's existing MockBaseDocument, including its original
/// InfoContainer and details types. The lock protects only fixture bookkeeping.
private final class CaptureConfirmationDocuments: OpenedDocumentsProviderProtocol, @unchecked Sendable {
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
            details: CaptureConfirmationService.details(spaceId: spaceId, objectId: objectId)
        )
        document.mockSpaceId = spaceId
        documents.append(document)
        return document
    }

    func setDocument(objectId: String, spaceId: String, mode: DocumentMode) -> any SetDocumentProtocol {
        fatalError("Quick Capture must not open a set document")
    }
}

private final class CaptureConfirmationSpaces: ParticipantSpacesStorageProtocol, Sendable {
    var allParticipantSpaces: [ParticipantSpaceViewData] { [] }
    var allParticipantSpacesPublisher: AnyPublisher<[ParticipantSpaceViewData], Never> {
        Just(allParticipantSpaces).eraseToAnyPublisher()
    }
    var spaceSharingInfo: SpaceSharingInfo? { nil }
    func startSubscription() async { }
    func stopSubscription() async { }
}
