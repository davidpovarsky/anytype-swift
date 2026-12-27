import Foundation
import XCTest
@preconcurrency import Combine
import Services
import AnytypeCore
import SwiftProtobuf
@testable import Anytype

/// Component tests of the original picker and its real protocol boundaries.
/// Controlled returns are not native RPC, rollback, mounted-sheet or SDK acceptance.
@MainActor
final class ObjectTypeTemplateOperationLifetimeTests: XCTestCase {
    func testCreateWaitsForTheOriginalReturnAndUsesTheExactDocumentScope() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let attempt = f.capture { f.model.onAddTemplateTap() }
            let request = try await f.waitForMutation(0)
            XCTAssertEqual(request, .create(typeID: f.document.objectId, spaceID: f.document.spaceId))
            XCTAssertTrue(f.model.isPerformingOperation)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertNil(f.model.toastBarData)
            try await f.service.complete(0, with: "created-template")
            try await f.waitForAttempt(attempt)
            XCTAssertEqual(f.output!.navigations, [.init(objectID: f.document.objectId,
                spaceID: f.document.spaceId, templateID: "created-template")])
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertNotNil(f.model.toastBarData)
            XCTAssertNil(f.model.operationFailure)
        }
    }

    func testRapidRepeatedCreateAdmitsOnlyOneOriginalCall() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let first = f.capture { f.model.onAddTemplateTap() }
            let duplicate = f.capture { f.model.onAddTemplateTap() }
            try await f.waitForAttempt(duplicate)
            _ = try await f.waitForMutation(0)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
            try await f.service.complete(0, with: "one-template")
            try await f.waitForAttempt(first)
            XCTAssertEqual(f.output!.navigations.count, 1)
        }
    }

    func testCreateFailurePreservesRowsAndDoesNotRetryAutomatically() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let before = f.model.templates.map(\.model)
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            XCTAssertEqual(f.model.templates.map(\.model), before)
            XCTAssertEqual(f.model.operationFailure?.kind, .create)
            XCTAssertEqual(f.model.operationFailure?.message, TemplateWorkflowFixtureError.serviceFailure.localizedDescription)
            XCTAssertTrue(f.model.canRetryOperation)
            XCTAssertNil(f.model.toastBarData)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
        }
    }

    func testOnlyAnExplicitRetryStartsAFreshCreateAndWaitsForItsReturn() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let first = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(first)
            let retry = f.capture { f.model.retryOperation(presentationID: f.model.presentationID) }
            _ = try await f.waitForMutation(1)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertTrue(f.model.isPerformingOperation)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            try await f.service.complete(1, with: "retry-template")
            try await f.waitForAttempt(retry)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["retry-template"])
        }
    }

    func testEmptyCreatedIdentifierIsVisibleFailureAndCannotNavigate() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0, with: "")
            try await f.waitForAttempt(attempt)
            XCTAssertEqual(f.model.operationFailure?.kind, .create)
            XCTAssertFalse(try XCTUnwrap(f.model.operationFailure).message.isEmpty)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertNil(f.model.toastBarData)
        }
    }

    func testRetirementBeforeTaskEntryPreventsTheOriginalWrite() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let attempt = f.capture {
                f.model.onAddTemplateTap()
                f.model.onDisappear()
            }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testRetirementDuringCreateKeepsReservationUntilActualReturnAndSuppressesNavigation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            f.model.onDisappear()
            XCTAssertTrue(f.model.isPerformingOperation)
            try await f.service.complete(0, with: "late-template")
            try await f.waitForAttempt(attempt)
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertNil(f.model.toastBarData)
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(cancelled, false)
        }
    }

    func testOldFailureCannotAppearOnTheReopenedPresentation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let oldID = f.model.presentationID
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            f.model.onDisappear()
            f.model.onAppear()
            XCTAssertNotEqual(f.model.presentationID, oldID)
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertNil(f.model.toastBarData)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testReappearanceCannotAdmitAnotherWriteBeforeTheOldCallReturns() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let first = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            f.model.onDisappear()
            f.model.onAppear()
            let blocked = f.capture { f.model.onAddTemplateTap() }
            try await f.waitForAttempt(blocked)
            let before = await f.service.requestCount
            XCTAssertEqual(before, 1)
            XCTAssertTrue(f.model.isPerformingOperation)
            try await f.service.complete(0, with: "old-result")
            try await f.waitForAttempt(first)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            let next = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(1)
            try await f.service.complete(1, with: "current-result")
            try await f.waitForAttempt(next)
            XCTAssertEqual(f.output!.navigations.map(\.templateID), ["current-result"])
        }
    }

    func testReadOnlyDocumentRejectsEveryOriginalMutation() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load()
            let row = try f.row()
            let attempt = f.capture {
                f.model.onAddTemplateTap()
                row.onOptionSelection(.duplicate)
                row.onOptionSelection(.delete)
                row.onOptionSelection(.toggleIsDefault(currentlyDefault: false))
            }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testInstalledTemplateNavigationDoesNotAcquireAnEditPermissionGate() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load()
            let row = try f.row()
            f.model.onTemplateTap(model: row.model, presentationID: f.model.presentationID)
            XCTAssertEqual(f.output!.navigations, [.init(objectID: f.document.objectId,
                spaceID: f.document.spaceId, templateID: row.id)])
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testPermissionLossBeforeQueuedTaskEntryPreventsTheWrite() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let attempt = f.capture {
                f.model.onAddTemplateTap()
                f.document.setEditable(false)
            }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertNil(f.model.operationFailure)
        }
    }

    func testPermissionLossBeforeAnOldRowCallbackPreventsTheWrite() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let row = try f.row()
            f.document.setEditable(false)
            let attempt = f.capture { row.onOptionSelection(.delete) }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testRemovedRowCallbackCannotWriteAfterTheRealPublisherRefresh() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let row = try f.row()
            await f.subscription.publish(0, rows: [])
            try await f.waitUntil("row removal") { f.model.templatesCount == 0 }
            let attempt = f.capture { row.onOptionSelection(.duplicate) }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testChangedSameIdentifierRowCannotReuseItsPreviousCallback() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let old = try f.row()
            let changed = f.template("a", title: "תבנית אחרת e\u{0301} 👩🏽‍💻")
            await f.subscription.publish(0, rows: [changed])
            try await f.waitUntil("changed preview") {
                f.model.templates.first?.model != old.model
            }
            let attempt = f.capture { old.onOptionSelection(.delete) }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testOldPresentationCallbackCannotWriteIntoAnIdenticalNewRow() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let row = try f.row()
            let oldPresentation = f.model.presentationID
            f.model.onDisappear()
            f.model.onAppear()
            _ = f.startRead()
            _ = try await f.waitForStart(1)
            await f.subscription.publish(1, rows: [f.template("a")])
            try await f.waitUntil("new identical row") { f.model.templatesCount == 1 }
            XCTAssertNotEqual(f.model.presentationID, oldPresentation)
            let attempt = f.capture {
                row.onOptionSelection(.delete)
                f.model.onTemplateTap(model: row.model, presentationID: oldPresentation)
            }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testUnsettingRechecksTheLiveDefaultBeforeTheThrottledRowChanges() async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setDefault("template-a", emit: false)
            try await f.load()
            let oldDefault = try f.row()
            // Real document metadata is newer than the throttled preview.
            f.document.setDefault("template-other", emit: false)
            let attempt = f.capture { oldDefault.onOptionSelection(.toggleIsDefault(currentlyDefault: true)) }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertEqual(f.document.details?.defaultTemplateId, "template-other")
        }
    }

    func testSettingRejectsTheOldIntentWhenTheRowAlreadyBecameDefault() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let old = try f.row()
            f.document.setDefault(old.id, emit: false)
            let attempt = f.capture { old.onOptionSelection(.toggleIsDefault(currentlyDefault: false)) }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testDuplicateUsesTheExactTemplateAndWaitsForTheOriginalAcknowledgement() async throws {
        try await assertOption(.duplicate, expected: .duplicate("template-a"), defaultID: "")
    }

    func testRemovalUsesTheExactOriginalArchiveOperationAndWaitsForReturn() async throws {
        try await assertOption(.delete, expected: .remove("template-a"), defaultID: "")
    }

    func testSetDefaultUsesTheOriginalTypeAndTemplateIdentity() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let row = try f.row()
            let attempt = f.capture { row.onOptionSelection(.toggleIsDefault(currentlyDefault: false)) }
            let request = try await f.waitForMutation(0)
            XCTAssertEqual(request, .setDefault(typeID: f.document.objectId, templateID: row.id))
            XCTAssertNil(f.model.toastBarData)
            try await f.service.complete(0)
            try await f.waitForAttempt(attempt)
            XCTAssertNotNil(f.model.toastBarData)
        }
    }

    func testUnsetDefaultPreservesTheOriginalEmptyIdentifierConvention() async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setDefault("template-a", emit: false)
            try await f.load()
            let row = try f.row()
            let attempt = f.capture { row.onOptionSelection(.toggleIsDefault(currentlyDefault: true)) }
            let request = try await f.waitForMutation(0)
            XCTAssertEqual(request, .setDefault(typeID: f.document.objectId, templateID: ""))
            try await f.service.complete(0)
            try await f.waitForAttempt(attempt)
            XCTAssertNotNil(f.model.toastBarData)
        }
    }

    func testEveryOriginalOptionFailureIsVisibleWithoutSuccessFeedback() async throws {
        let cases: [(TemplateOptionAction, ObjectTypeTemplatePickerViewModel.OperationKind)] = [
            (.duplicate, .duplicate), (.delete, .remove),
            (.toggleIsDefault(currentlyDefault: false), .setDefault)
        ]
        for (option, kind) in cases {
            try await withTemplateWorkflowFixture { f in
                try await f.load()
                let row = try f.row()
                let attempt = f.capture { row.onOptionSelection(option) }
                _ = try await f.waitForMutation(0)
                try await f.service.fail(0)
                try await f.waitForAttempt(attempt)
                XCTAssertEqual(f.model.operationFailure?.kind, kind)
                XCTAssertNil(f.model.toastBarData)
                XCTAssertEqual(f.model.templatesCount, 1)
                XCTAssertTrue(f.output!.navigations.isEmpty)
            }
        }
    }

    func testUnsupportedEditOptionCannotInventAnotherEditorOrServiceCall() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let row = try f.row()
            let attempt = f.capture { row.onOptionSelection(.editTemplate) }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
            XCTAssertTrue(f.output!.navigations.isEmpty)
        }
    }

    func testSynchronousSuccessOutputReentryCannotAdmitAnotherCreate() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.output!.onNavigation = { [weak f] _ in f?.model.onAddTemplateTap() }
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0, with: "one-template")
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertEqual(f.output!.navigations.count, 1)
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testSynchronousFeedbackRetirementPreventsSubsequentNavigation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let observation = f.model.$toastBarData.sink { [weak f] value in
                if value != nil { f?.model.onDisappear() }
            }
            defer { observation.cancel() }
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0, with: "retired-during-feedback")
            try await f.waitForAttempt(attempt)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertNil(f.model.presentationID)
            XCTAssertNil(f.model.toastBarData)
        }
    }

    func testFailureObserverRetirementCannotRepopulateTheRetiredError() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let observation = f.model.$operationFailure.sink { [weak f] value in
                if value != nil { f?.model.onDisappear() }
            }
            defer { observation.cancel() }
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            XCTAssertNil(f.model.presentationID)
            XCTAssertNil(f.model.operationFailure)
            XCTAssertFalse(f.model.canRetryOperation)
        }
    }

    func testRetryCannotReuseARowThatChangedAfterTheOriginalFailure() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let row = try f.row()
            let first = f.capture { row.onOptionSelection(.duplicate) }
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(first)
            await f.subscription.publish(0, rows: [])
            try await f.waitUntil("remove failed target") { f.model.templatesCount == 0 }
            XCTAssertFalse(f.model.canRetryOperation)
            let retry = f.capture { f.model.retryOperation(presentationID: f.model.presentationID) }
            try await f.waitForAttempt(retry)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertNotNil(f.model.operationFailure)
        }
    }

    func testClosedDocumentCannotEnterAnOriginalMutation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.document.setOpened(false)
            let attempt = f.capture { f.model.onAddTemplateTap() }
            try await f.waitForAttempt(attempt)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 0)
        }
    }

    func testSameObjectIdentifierInDifferentDocumentInstancesKeepsTheExactSpace() async throws {
        try await withTemplateWorkflowFixture(objectID: "same-type", spaceID: "space-one") { first in
            try await withTemplateWorkflowFixture(objectID: "same-type", spaceID: "space-two") { second in
                try await first.load()
                try await second.load()
                let a = first.capture { first.model.onAddTemplateTap() }
                let b = second.capture { second.model.onAddTemplateTap() }
                let ar = try await first.waitForMutation(0)
                let br = try await second.waitForMutation(0)
                XCTAssertEqual(ar, .create(typeID: "same-type", spaceID: "space-one"))
                XCTAssertEqual(br, .create(typeID: "same-type", spaceID: "space-two"))
                first.model.onDisappear()
                try await first.service.complete(0, with: "first-template")
                try await second.service.complete(0, with: "second-template")
                try await first.waitForAttempt(a)
                try await second.waitForAttempt(b)
                XCTAssertTrue(first.output!.navigations.isEmpty)
                XCTAssertEqual(second.output!.navigations.map(\.spaceID), ["space-two"])
            }
        }
    }

    func testTheOriginalOutputIsNotKeptAliveOnlyByThePicker() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            weak var releasedOutput = f.output
            f.output = nil
            XCTAssertNil(releasedOutput)
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.complete(0, with: "created-without-output")
            try await f.waitForAttempt(attempt)
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertNil(releasedOutput)
        }
    }

    func testReturnedServiceCancellationIsVisibleOnlyForTheCurrentPresentation() async throws {
        for retire in [false, true] {
            try await withTemplateWorkflowFixture { f in
                try await f.load()
                let attempt = f.capture { f.model.onAddTemplateTap() }
                _ = try await f.waitForMutation(0)
                if retire { f.model.onDisappear() }
                try await f.service.fail(0, cancellation: true)
                try await f.waitForAttempt(attempt)
                XCTAssertEqual(f.model.operationFailure != nil, !retire)
                XCTAssertNil(f.model.toastBarData)
                XCTAssertTrue(f.output!.navigations.isEmpty)
                let cancelled = await f.service.returnWasCancelled(0)
                XCTAssertEqual(cancelled, false)
            }
        }
    }

    private func assertOption(
        _ option: TemplateOptionAction,
        expected: TemplateWorkflowControlledService.Call,
        defaultID: String
    ) async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setDefault(defaultID, emit: false)
            try await f.load()
            let row = try f.row()
            let attempt = f.capture { row.onOptionSelection(option) }
            let request = try await f.waitForMutation(0)
            XCTAssertEqual(request, expected)
            XCTAssertTrue(f.model.isPerformingOperation)
            XCTAssertNil(f.model.toastBarData)
            try await f.service.complete(0)
            try await f.waitForAttempt(attempt)
            XCTAssertFalse(f.model.isPerformingOperation)
            XCTAssertNotNil(f.model.toastBarData)
            XCTAssertNil(f.model.operationFailure)
        }
    }
}

// Shared helpers for the two canonical App fixtures. No production hooks,
// write owners, success receipts, replacement editor or alternate state machine.
enum TemplateWorkflowFixtureError: Error, LocalizedError {
    case timeout(String)
    case missingRow
    case unknownCall(Int)
    case serviceFailure
    case unexpectedMethod
    case closed

    var errorDescription: String? {
        switch self {
        case .timeout(let description): return "Timed out: \(description)"
        case .missingRow: return "Missing original template row"
        case .unknownCall(let index): return "Unknown controlled original call \(index)"
        case .serviceFailure: return "Controlled original service failure"
        case .unexpectedMethod: return "Unexpected original protocol method"
        case .closed: return "Closed component fixture"
        }
    }
}

private enum TemplateWorkflowTaskScope {
    @TaskLocal static var lifetime: TemplateWorkflowTaskLifetime?
}

private final class TemplateWorkflowTaskLifetime: Sendable {
    private let completion: TemplateWorkflowTaskCompletion
    init(_ completion: TemplateWorkflowTaskCompletion) { self.completion = completion }
    deinit { completion.finish() }
}

private final class TemplateWorkflowTaskCompletion: @unchecked Sendable {
    private let lock = NSLock()
    private var finished = false
    var isFinished: Bool { lock.withLock { finished } }
    func finish() { lock.withLock { finished = true } }
}

@MainActor
func withTemplateWorkflowFixture(
    editable: Bool = true,
    objectID: String? = nil,
    spaceID: String? = nil,
    _ body: @MainActor (TemplateWorkflowFixture) async throws -> Void
) async throws {
    let fixture = TemplateWorkflowFixture(editable: editable, objectID: objectID, spaceID: spaceID)
    do {
        try await body(fixture)
        try await fixture.close()
    } catch {
        do { try await fixture.close() }
        catch { XCTFail("Original template fixture cleanup failed: \(error)") }
        throw error
    }
}

@MainActor
final class TemplateWorkflowFixture {
    let document: TemplateWorkflowDocument
    let service = TemplateWorkflowControlledService()
    let subscription = TemplateWorkflowControlledSubscription()
    var output: TemplateWorkflowOutput?
    private var storedModel: ObjectTypeTemplatePickerViewModel?
    private var attempts: [TemplateWorkflowTaskCompletion] = []
    private var reads: [Task<Void, Never>] = []
    private var closed = false

    var model: ObjectTypeTemplatePickerViewModel {
        precondition(storedModel != nil)
        return storedModel!
    }

    init(editable: Bool, objectID: String?, spaceID: String?) {
        document = TemplateWorkflowDocument(
            objectID: objectID ?? "original-type-" + UUID().uuidString,
            spaceID: spaceID ?? "original-space-" + UUID().uuidString,
            editable: editable
        )
        let output = TemplateWorkflowOutput()
        self.output = output
        storedModel = ObjectTypeTemplatePickerViewModel(
            document: document, output: output,
            templatesService: service, templatesSubscription: subscription
        )
    }

    @discardableResult
    func capture(_ action: () -> Void) -> Int {
        let index = attempts.count
        let completion = TemplateWorkflowTaskCompletion()
        attempts.append(completion)
        TemplateWorkflowTaskScope.$lifetime.withValue(TemplateWorkflowTaskLifetime(completion), operation: action)
        return index
    }

    @discardableResult
    func startRead() -> Int {
        let model = model
        return capture {
            reads.append(Task { @MainActor [weak model] in
                guard let model else { return }
                await model.setupSubscriptions()
            })
        }
    }

    func cancelRead(_ index: Int) {
        precondition(reads.indices.contains(index))
        reads[index].cancel()
    }

    func load(rows: [ObjectDetails]? = nil) async throws {
        model.onAppear()
        _ = startRead()
        _ = try await waitForStart(0)
        let rows = rows ?? [template("a")]
        await subscription.publish(0, rows: rows)
        try await waitUntil("original initial rows") {
            !self.model.isLoadingTemplates && self.model.templatesCount == rows.count
        }
    }

    func template(_ suffix: String, title: String? = nil) -> ObjectDetails {
        ObjectDetails(id: "template-" + suffix, values: [
            // Note previews take their title from the snippet.
            BundledPropertyKey.snippet.rawValue: (title ?? "מקור " + suffix + " e\u{0301}").protobufValue,
            BundledPropertyKey.spaceId.rawValue: document.spaceId.protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: DetailsLayout.note.rawValue.protobufValue,
            BundledPropertyKey.targetObjectType.rawValue: document.objectId.protobufValue
        ])
    }

    func row(_ id: String = "template-a") throws -> TemplatePreviewViewModel {
        guard let row = model.templates.first(where: { $0.id == id }) else {
            throw TemplateWorkflowFixtureError.missingRow
        }
        return row
    }

    func waitForMutation(_ index: Int) async throws -> TemplateWorkflowControlledService.Call {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let request = await service.request(index) { return request }
            guard clock.now < deadline else { throw TemplateWorkflowFixtureError.timeout("mutation \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForStart(_ index: Int) async throws -> TemplateWorkflowControlledSubscription.Start {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while true {
            if let request = await subscription.start(index) { return request }
            guard clock.now < deadline else { throw TemplateWorkflowFixtureError.timeout("start \(index)") }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func waitForStop(_ index: Int) async throws {
        let clock = ContinuousClock()
        let deadline = clock.now.advanced(by: .seconds(5))
        while !(await subscription.hasEnteredStop(for: index)) {
            guard clock.now < deadline else { throw TemplateWorkflowFixtureError.timeout("stop \(index)") }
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
            guard clock.now < deadline else { throw TemplateWorkflowFixtureError.timeout(description) }
            try await Task.sleep(for: .milliseconds(5))
        }
    }

    func close() async throws {
        guard !closed else { return }
        closed = true
        output?.onNavigation = nil
        storedModel?.onDisappear()
        for read in reads { read.cancel() }
        await service.close()
        await subscription.close()
        // Includes tasks inherited by the unchanged protocol call sites and
        // the original consumer worker; release all controlled waits on failure.
        for index in attempts.indices { try await waitForAttempt(index) }
        let pending = await service.pendingCount
        let active = await subscription.activeCount
        XCTAssertEqual(pending, 0)
        XCTAssertEqual(active, 0)
        reads.removeAll()
        storedModel = nil
        output = nil
    }
}

actor TemplateWorkflowControlledService: TemplatesServiceProtocol {
    enum Call: Equatable, Sendable {
        case create(typeID: String, spaceID: String)
        case duplicate(String)
        case remove(String)
        case setDefault(typeID: String, templateID: String)
    }
    private var calls: [Call] = []
    private var pending: [Int: CheckedContinuation<String, Error>] = [:]
    private var cancellationAtReturn: [Int: Bool] = [:]
    private var closed = false

    var requestCount: Int { calls.count }
    var pendingCount: Int { pending.count }
    func request(_ index: Int) -> Call? { calls.indices.contains(index) ? calls[index] : nil }
    func returnWasCancelled(_ index: Int) -> Bool? { cancellationAtReturn[index] }

    private func enter(_ call: Call) async throws -> String {
        guard !closed else { throw TemplateWorkflowFixtureError.closed }
        let index = calls.count
        calls.append(call)
        do {
            let value = try await withCheckedThrowingContinuation { continuation in
                pending[index] = continuation
            }
            cancellationAtReturn[index] = Task.isCancelled
            return value
        } catch {
            cancellationAtReturn[index] = Task.isCancelled
            throw error
        }
    }

    func createTemplateFromObjectType(objectTypeId: String, spaceId: String) async throws -> String {
        try await enter(.create(typeID: objectTypeId, spaceID: spaceId))
    }
    func cloneTemplate(blockId: String) async throws { _ = try await enter(.duplicate(blockId)) }
    func deleteTemplate(templateId: String) async throws { _ = try await enter(.remove(templateId)) }
    func setTemplateAsDefaultForType(objectTypeId: String, templateId: String) async throws {
        _ = try await enter(.setDefault(typeID: objectTypeId, templateID: templateId))
    }
    func createTemplateFromObject(objectId: String) async throws -> String {
        XCTFail("The type picker must not create a different producer route")
        throw TemplateWorkflowFixtureError.unexpectedMethod
    }

    func complete(_ index: Int, with result: String = "ack") throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw TemplateWorkflowFixtureError.unknownCall(index)
        }
        continuation.resume(returning: result)
    }

    func fail(_ index: Int, cancellation: Bool = false) throws {
        guard let continuation = pending.removeValue(forKey: index) else {
            throw TemplateWorkflowFixtureError.unknownCall(index)
        }
        if cancellation { continuation.resume(throwing: CancellationError()) }
        else { continuation.resume(throwing: TemplateWorkflowFixtureError.serviceFailure) }
    }

    func close() {
        closed = true
        let remaining = Array(pending.values)
        pending.removeAll()
        for continuation in remaining { continuation.resume(throwing: CancellationError()) }
    }
}

actor TemplateWorkflowControlledSubscription: TemplatesSubscriptionServiceProtocol {
    struct Start: Equatable, Sendable {
        let objectID: String
        let spaceID: String
    }
    private var starts: [Start] = []
    private var subjects: [Int: CurrentValueSubject<[ObjectDetails], Never>] = [:]
    private var pendingStarts: [Int: CheckedContinuation<Void, Never>] = [:]
    private var pendingStops: [Int: CheckedContinuation<Void, Never>] = [:]
    private var stopEntries: [Int] = []
    private var completedStops = Set<Int>()
    private var active = 0
    private var maximumActive = 0
    private var holdStart = false
    private var holdStop = false
    private var closed = false
    private var events: [String] = []

    var startCount: Int { starts.count }
    var stopCount: Int { stopEntries.count }
    var activeCount: Int { active }
    var maximumActiveCount: Int { maximumActive }
    var trace: [String] { events }
    func start(_ index: Int) -> Start? { starts.indices.contains(index) ? starts[index] : nil }
    func hasEnteredStop(for index: Int) -> Bool { stopEntries.contains(index) }
    func holdStarts(_ value: Bool) { holdStart = value }
    func holdStops(_ value: Bool) { holdStop = value }

    func startSubscription(
        objectType: String,
        spaceId: String,
        update: (@Sendable ([ObjectDetails]) async -> Void)?
    ) async -> AnyPublisher<[ObjectDetails], Never> {
        guard !closed else {
            XCTFail("Subscription started after fixture retirement")
            return Empty<[ObjectDetails], Never>().eraseToAnyPublisher()
        }
        XCTAssertNil(update)
        let index = starts.count
        starts.append(Start(objectID: objectType, spaceID: spaceId))
        let subject = CurrentValueSubject<[ObjectDetails], Never>([])
        subjects[index] = subject
        active += 1
        maximumActive = max(maximumActive, active)
        events.append("start-\(index)-entered")
        if holdStart {
            await withCheckedContinuation { pendingStarts[index] = $0 }
        }
        events.append("start-\(index)-returned")
        return subject.eraseToAnyPublisher()
    }

    func stopSubscription() async {
        guard let index = starts.indices.first(where: { !stopEntries.contains($0) }) else {
            XCTFail("Original subscription stopped without its matching start")
            return
        }
        stopEntries.append(index)
        events.append("stop-\(index)-entered")
        if holdStop && !closed {
            await withCheckedContinuation { pendingStops[index] = $0 }
        }
        completedStops.insert(index)
        active -= 1
        subjects[index]?.send(completion: .finished)
        events.append("stop-\(index)-returned")
    }

    func finishPublisher(_ index: Int) {
        subjects[index]?.send(completion: .finished)
    }

    func publish(_ index: Int, rows: [ObjectDetails]) {
        guard let subject = subjects[index] else {
            XCTFail("No original publisher for \(index)")
            return
        }
        subject.send(rows)
    }

    func allowStart(_ index: Int) throws {
        guard let continuation = pendingStarts.removeValue(forKey: index) else {
            throw TemplateWorkflowFixtureError.unknownCall(index)
        }
        continuation.resume()
    }

    func allowStop(_ index: Int) throws {
        guard let continuation = pendingStops.removeValue(forKey: index) else {
            throw TemplateWorkflowFixtureError.unknownCall(index)
        }
        continuation.resume()
    }

    func close() {
        closed = true
        holdStart = false
        holdStop = false
        let startWaiters = Array(pendingStarts.values)
        let stopWaiters = Array(pendingStops.values)
        pendingStarts.removeAll()
        pendingStops.removeAll()
        for continuation in startWaiters { continuation.resume() }
        for continuation in stopWaiters { continuation.resume() }
        // Actual stop calls still decrement active; cleanup does not manufacture closure.
        for subject in subjects.values { subject.send(completion: .finished) }
    }
}

final class TemplateWorkflowDocument: BaseDocumentProtocol, @unchecked Sendable {
    private let lock = NSLock()
    private var storedObjectID: String
    private var storedSpaceID: String
    private var opened = true
    private var allowed: ObjectPermissions
    private let updates = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private let information = InfoContainer()
    let detailsStorage = ObjectDetailsStorage()

    var objectId: String { lock.withLock { storedObjectID } }
    var spaceId: String { lock.withLock { storedSpaceID } }
    var isOpened: Bool { lock.withLock { opened } }
    var permissions: ObjectPermissions { lock.withLock { allowed } }
    var infoContainer: any InfoContainerProtocol { information }
    var children: [BlockInformation] { [] }
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { false }
    var isEmpty: Bool { false }
    var mode: DocumentMode { .handling }
    var details: ObjectDetails? { detailsStorage.get(id: objectId) }
    var syncStatus: SpaceSyncStatus? { nil }
    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> { updates.eraseToAnyPublisher() }

    init(objectID: String, spaceID: String, editable: Bool) {
        storedObjectID = objectID
        storedSpaceID = spaceID
        var permissions = ObjectPermissions()
        permissions.canEditDetails = editable
        allowed = permissions
        detailsStorage.add(details: ObjectDetails(id: objectID, values: [
            BundledPropertyKey.name.rawValue: "סוג מקורי e\u{0301}".protobufValue,
            BundledPropertyKey.spaceId.rawValue: spaceID.protobufValue,
            BundledPropertyKey.defaultTemplateId.rawValue: "".protobufValue
        ]))
    }

    // Same original protocol stream contract; the actual original extension
    // builds detailsPublisher/permissionsPublisher and is exercised by the model.
    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        updates
            .merge(with: Just(isOpened ? update : []))
            .map { incoming in
                incoming.contains(.general) ? update : update.filter { incoming.contains($0) }
            }
            .filter { !$0.isEmpty }
            .eraseToAnyPublisher()
    }

    func setEditable(_ editable: Bool) {
        lock.withLock { allowed.canEditDetails = editable }
        updates.send([.permissions])
    }
    func setOpened(_ value: Bool) { lock.withLock { opened = value } }
    func setIdentity(objectID: String? = nil, spaceID: String? = nil) {
        lock.withLock {
            if let objectID { storedObjectID = objectID }
            if let spaceID { storedSpaceID = spaceID }
        }
    }
    func setDefault(_ value: String, emit: Bool = true) {
        guard let details else { return }
        detailsStorage.add(details: details.updated(by: [
            BundledPropertyKey.defaultTemplateId.rawValue: value.protobufValue
        ]))
        if emit { updates.send([.details(id: objectId)]) }
    }
    func signalDetails() { updates.send([.details(id: objectId)]) }
    func finishUpdates() { updates.send(completion: .finished) }

    @MainActor func open() async throws { setOpened(true) }
    @MainActor func update() async throws { signalDetails() }
    @MainActor func close() async throws { setOpened(false) }
}

@MainActor
final class TemplateWorkflowOutput: EditorSetModuleOutput {
    struct Navigation: Equatable {
        let objectID: String
        let spaceID: String
        let templateID: String?
    }
    var navigations: [Navigation] = []
    var onNavigation: ((Navigation) -> Void)?
    func onObjectTypeSingleTemplateTap(objectId: String, spaceId: String, defaultTemplateId: String?) {
        let value = Navigation(objectID: objectId, spaceID: spaceId, templateID: defaultTemplateId)
        navigations.append(value)
        onNavigation?(value)
    }
    func showEditorScreen(data: ScreenData) { XCTFail("Unexpected navigation route") }
    func replaceEditorScreen(data: EditorScreenData) { XCTFail("Unexpected replacement editor") }
    func closeEditor() { XCTFail("Unexpected editor close") }
    func showSetViewPicker(document: some SetDocumentProtocol, subscriptionDetailsStorage: ObjectDetailsStorage) { XCTFail("Unexpected Set picker") }
    func showSetViewSettings(document: some SetDocumentProtocol, subscriptionDetailsStorage: ObjectDetailsStorage) { XCTFail("Unexpected Set settings") }
    func showQueries(document: some SetDocumentProtocol, selectedObjectId: String?, onSelect: @escaping (String) -> ()) { XCTFail("Unexpected query") }
    func showCreateObject(document: some SetDocumentProtocol, setting: ObjectCreationSetting?, prefilledFields: [String: Google_Protobuf_Value]) { XCTFail("Unexpected object producer") }
    func showKanbanColumnSettings(hideColumn: Bool, selectedColor: BlockBackgroundColor?, onSelect: @escaping (Bool, BlockBackgroundColor?) -> Void) { XCTFail("Unexpected kanban route") }
    func showCoverPicker(document: some BaseDocumentProtocol) { XCTFail("Unexpected cover route") }
    func showIconPicker(document: some BaseDocumentProtocol) { XCTFail("Unexpected icon route") }
    func showRelationValueEditingView(objectDetails: ObjectDetails, relation: Property) { XCTFail("Unexpected property route") }
    func showSetObjectCreationSettings(document: some SetDocumentProtocol, viewId: String, onTemplateSelection: @escaping (ObjectCreationSetting) -> ()) { XCTFail("Unexpected creation settings") }
    func showSyncStatusInfo(spaceId: String) { XCTFail("Unexpected sync route") }
    func onWidgetsSelected(spaceId: String) { XCTFail("Unexpected widgets route") }
    func showFailureToast(message: String) { XCTFail("Failure must be shown by this original picker") }
    func onObjectTypeLayoutTap(_ data: LayoutPickerData) { XCTFail("Unexpected layout route") }
    func onObjectTypePropertiesTap(document: some SetDocumentProtocol) { XCTFail("Unexpected properties route") }
    func onObjectTypeTemplatesTap(document: some SetDocumentProtocol) { XCTFail("Unexpected nested template selector") }
    func showTypeInfoEditor(info: ObjectTypeInfo) { XCTFail("Unexpected type editor") }
}
