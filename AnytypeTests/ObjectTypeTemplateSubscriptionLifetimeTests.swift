import Foundation
import XCTest
import Services
@testable import Anytype

/// Uses the same original picker and an instance of its actual subscription
/// protocol. The controls below gate real method entry/return; they are not a
/// replacement subscription or proof of mounted App/native middleware behavior.
@MainActor
final class ObjectTypeTemplateSubscriptionLifetimeTests: XCTestCase {
    func testOriginalSubscriptionReceivesExactScopeAndPreservesOrderCountAndDefault() async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setDefault("template-b", emit: false)
            try await f.load(rows: [f.template("b"), f.template("a")])
            let start = try await f.waitForStart(0)
            XCTAssertEqual(start, .init(objectID: f.document.objectId, spaceID: f.document.spaceId))
            XCTAssertEqual(f.model.templates.prefix(2).map(\.id), ["template-b", "template-a"])
            XCTAssertEqual(f.model.templatesCount, 2)
            guard case .installed(let first) = f.model.templates[0].model.mode,
                  case .installed(let second) = f.model.templates[1].model.mode else {
                return XCTFail("Expected original installed template rows")
            }
            XCTAssertTrue(first.isDefault)
            XCTAssertFalse(second.isDefault)
            XCTAssertEqual(f.model.templates.last?.model.mode, .addTemplate)
            let count = await f.subscription.startCount
            XCTAssertEqual(count, 1)
        }
    }

    func testConcurrentSetupDoesNotStartTheSameOriginalInstanceTwice() async throws {
        try await withTemplateWorkflowFixture { f in
            await f.subscription.holdStarts(true)
            f.model.onAppear()
            let first = f.startRead()
            let second = f.startRead()
            _ = try await f.waitForStart(0)
            let starts = await f.subscription.startCount
            XCTAssertEqual(starts, 1)
            try await f.subscription.allowStart(0)
            await f.subscription.publish(0, rows: [f.template("a")])
            try await f.waitUntil("shared current read") { f.model.templatesCount == 1 }
            f.model.onDisappear()
            try await f.waitForAttempt(first)
            try await f.waitForAttempt(second)
            let stops = await f.subscription.stopCount
            let maximum = await f.subscription.maximumActiveCount
            XCTAssertEqual(stops, 1)
            XCTAssertEqual(maximum, 1)
        }
    }

    func testPermissionOnlyNotificationUpdatesEditingAndTheOriginalAddRow() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.model.onEditTap()
            XCTAssertTrue(f.model.isEditing)
            XCTAssertEqual(f.model.templates.last?.model.mode, .addTemplate)
            f.document.setEditable(false)
            try await f.waitUntil("permission-only refresh") {
                !f.model.isEditing && !f.model.templates.contains { $0.model.mode == .addTemplate }
            }
            XCTAssertEqual(f.model.templatesCount, 1)
            XCTAssertEqual(f.model.templates.map(\.id), ["template-a"])
            f.document.setEditable(true)
            try await f.waitUntil("permission restored") {
                f.model.templates.contains { $0.model.mode == .addTemplate }
            }
            let starts = await f.subscription.startCount
            XCTAssertEqual(starts, 1)
        }
    }

    func testLateOriginalPublisherValuesCannotRestoreARetiredPresentation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.model.onDisappear()
            await f.subscription.publish(0, rows: [f.template("late")])
            try await f.waitForStop(0)
            XCTAssertNil(f.model.presentationID)
            XCTAssertEqual(f.model.templatesCount, 0)
            XCTAssertTrue(f.model.templates.isEmpty)
            XCTAssertNil(f.model.operationFailure)
        }
    }

    func testSuspendedOriginalStartIsStoppedOnlyAfterItsActualReturn() async throws {
        try await withTemplateWorkflowFixture { f in
            await f.subscription.holdStarts(true)
            f.model.onAppear()
            let read = f.startRead()
            _ = try await f.waitForStart(0)
            f.model.onDisappear()
            let prematureStops = await f.subscription.stopCount
            XCTAssertEqual(prematureStops, 0)
            XCTAssertTrue(f.model.templates.isEmpty)
            try await f.subscription.allowStart(0)
            try await f.waitForAttempt(read)
            let trace = await f.subscription.trace
            XCTAssertEqual(trace, ["start-0-entered", "start-0-returned", "stop-0-entered", "stop-0-returned"])
            let active = await f.subscription.activeCount
            XCTAssertEqual(active, 0)
        }
    }

    func testReappearanceCannotStartUntilThePriorOriginalStopReturns() async throws {
        try await withTemplateWorkflowFixture { f in
            await f.subscription.holdStops(true)
            try await f.load()
            let oldPresentation = f.model.presentationID
            f.model.onDisappear()
            try await f.waitForStop(0)
            f.model.onAppear()
            _ = f.startRead()
            XCTAssertNotEqual(f.model.presentationID, oldPresentation)
            let before = await f.subscription.startCount
            XCTAssertEqual(before, 1)
            XCTAssertTrue(f.model.isLoadingTemplates)
            try await f.subscription.allowStop(0)
            _ = try await f.waitForStart(1)
            await f.subscription.publish(1, rows: [f.template("current")])
            try await f.waitUntil("replacement subscription") {
                f.model.templates.first?.id == "template-current"
            }
            let trace = await f.subscription.trace
            let oldReturn = try XCTUnwrap(trace.firstIndex(of: "stop-0-returned"))
            let newEntry = try XCTUnwrap(trace.firstIndex(of: "start-1-entered"))
            XCTAssertLessThan(oldReturn, newEntry)
            let maximum = await f.subscription.maximumActiveCount
            XCTAssertEqual(maximum, 1)
        }
    }

    func testOldStructuredTaskCancellationCannotRetireTheReplacementPresentation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.model.onDisappear()
            f.model.onAppear()
            let newPresentation = f.model.presentationID
            _ = f.startRead()
            _ = try await f.waitForStart(1)
            f.cancelRead(0)
            await f.subscription.publish(1, rows: [f.template("new")])
            try await f.waitUntil("new presentation remains live") {
                f.model.templates.first?.id == "template-new"
            }
            XCTAssertEqual(f.model.presentationID, newPresentation)
            let stops = await f.subscription.stopCount
            XCTAssertEqual(stops, 1)
        }
    }

    func testReadCancellationDoesNotCancelAnAdmittedOriginalMutation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let mutation = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            f.cancelRead(0)
            try await f.waitUntil("read cancellation retires owner") { f.model.presentationID == nil }
            try await f.waitForStop(0)
            XCTAssertTrue(f.model.isPerformingOperation)
            try await f.service.complete(0, with: "finished-after-read")
            try await f.waitForAttempt(mutation)
            let cancelled = await f.service.returnWasCancelled(0)
            XCTAssertEqual(cancelled, false)
            XCTAssertTrue(f.output!.navigations.isEmpty)
            XCTAssertFalse(f.model.isPerformingOperation)
        }
    }

    func testClosedDocumentCannotPublishNewRowsAndRetiresItsOwnedRead() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.document.setOpened(false)
            await f.subscription.publish(0, rows: [f.template("closed")])
            f.document.signalDetails()
            try await f.waitUntil("closed document read retirement") { f.model.presentationID == nil }
            try await f.waitForStop(0)
            XCTAssertTrue(f.model.templates.isEmpty)
            XCTAssertFalse(f.model.isLoadingTemplates)
        }
    }

    func testChangedDocumentScopeDuringSuspendedStartCannotPublishOrBeRelabeled() async throws {
        try await withTemplateWorkflowFixture { f in
            await f.subscription.holdStarts(true)
            f.model.onAppear()
            let read = f.startRead()
            let captured = try await f.waitForStart(0)
            f.document.setIdentity(spaceID: "different-space")
            try await f.subscription.allowStart(0)
            try await f.waitForAttempt(read)
            XCTAssertNotEqual(captured.spaceID, f.document.spaceId)
            XCTAssertNil(f.model.presentationID)
            XCTAssertTrue(f.model.templates.isEmpty)
            let stops = await f.subscription.stopCount
            XCTAssertEqual(stops, 1)
        }
    }

    func testRepeatedAppearAndDisappearBalancesEachOriginalStartAndStop() async throws {
        try await withTemplateWorkflowFixture { f in
            for index in 0..<3 {
                f.model.onAppear()
                let read = f.startRead()
                _ = try await f.waitForStart(index)
                await f.subscription.publish(index, rows: [f.template("a")])
                try await f.waitUntil("cycle \(index) rows") { f.model.templatesCount == 1 }
                f.model.onDisappear()
                try await f.waitForAttempt(read)
                let starts = await f.subscription.startCount
                let stops = await f.subscription.stopCount
                let active = await f.subscription.activeCount
                XCTAssertEqual(starts, index + 1)
                XCTAssertEqual(stops, index + 1)
                XCTAssertEqual(active, 0)
            }
            let maximum = await f.subscription.maximumActiveCount
            XCTAssertEqual(maximum, 1)
        }
    }

    func testReadOnlySubscriptionPreservesInstalledRowsWithoutAnAddAction() async throws {
        try await withTemplateWorkflowFixture(editable: false) { f in
            try await f.load(rows: [f.template("b"), f.template("a")])
            XCTAssertEqual(f.model.templates.map(\.id), ["template-b", "template-a"])
            XCTAssertFalse(f.model.templates.contains { $0.model.mode == .addTemplate })
            XCTAssertFalse(f.model.canEdit)
            f.model.onEditTap()
            XCTAssertFalse(f.model.isEditing)
            let starts = await f.subscription.startCount
            XCTAssertEqual(starts, 1)
        }
    }

    func testFailedMutationDoesNotStopIndependentOriginalTemplateUpdates() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            let failureID = f.model.operationFailure?.id
            await f.subscription.publish(0, rows: [f.template("b"), f.template("a")])
            try await f.waitUntil("new rows after failure") { f.model.templatesCount == 2 }
            XCTAssertEqual(f.model.operationFailure?.id, failureID)
            XCTAssertEqual(f.model.templates.prefix(2).map(\.id), ["template-b", "template-a"])
            let stops = await f.subscription.stopCount
            XCTAssertEqual(stops, 0)
        }
    }

    func testStructuredTaskCancellationStopsTheActualOwnedSubscriptionOnce() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.cancelRead(0)
            try await f.waitUntil("structured cancellation") { f.model.presentationID == nil }
            try await f.waitForStop(0)
            let starts = await f.subscription.startCount
            let stops = await f.subscription.stopCount
            XCTAssertEqual(starts, 1)
            XCTAssertEqual(stops, 1)
            XCTAssertTrue(f.model.templates.isEmpty)
        }
    }

    func testOriginalPublisherCompletionDoesNotAutomaticallyRestartItsProducer() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            await f.subscription.finishPublisher(0)
            f.document.finishUpdates()
            try await f.waitForStop(0)
            let starts = await f.subscription.startCount
            XCTAssertEqual(starts, 1)
            XCTAssertEqual(f.model.templatesCount, 1)
            XCTAssertFalse(f.model.isLoadingTemplates)
        }
    }

    func testPermissionLossMakesExistingFailureRetryUnavailableWithoutAnotherWrite() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            let attempt = f.capture { f.model.onAddTemplateTap() }
            _ = try await f.waitForMutation(0)
            try await f.service.fail(0)
            try await f.waitForAttempt(attempt)
            XCTAssertTrue(f.model.canRetryOperation)
            f.document.setEditable(false)
            XCTAssertFalse(f.model.canRetryOperation)
            let retry = f.capture { f.model.retryOperation(presentationID: f.model.presentationID) }
            try await f.waitForAttempt(retry)
            let count = await f.service.requestCount
            XCTAssertEqual(count, 1)
            XCTAssertNotNil(f.model.operationFailure)
        }
    }

    func testAlreadyClosedDocumentCannotKeepAnUnstartedReadPresentationLoading() async throws {
        try await withTemplateWorkflowFixture { f in
            f.document.setOpened(false)
            f.model.onAppear()
            let read = f.startRead()
            try await f.waitForAttempt(read)
            XCTAssertNil(f.model.presentationID)
            XCTAssertFalse(f.model.isLoadingTemplates)
            XCTAssertTrue(f.model.templates.isEmpty)
            let starts = await f.subscription.startCount
            let stops = await f.subscription.stopCount
            XCTAssertEqual(starts, 0)
            XCTAssertEqual(stops, 0)
        }
    }

    func testCancellationBeforeSetupEntryCannotRetireTheReplacementPresentation() async throws {
        try await withTemplateWorkflowFixture { f in
            try await f.load()
            f.model.onDisappear()
            f.model.onAppear()
            let current = try XCTUnwrap(f.model.presentationID)
            // MainActor has not yielded: this setup task has not entered or acquired a read.
            let cancelled = f.startRead()
            f.cancelRead(1)
            try await f.waitForAttempt(cancelled)
            XCTAssertEqual(f.model.presentationID, current)
            XCTAssertTrue(f.model.isLoadingTemplates)

            _ = f.startRead()
            _ = try await f.waitForStart(1)
            await f.subscription.publish(1, rows: [f.template("current-after-cancel")])
            try await f.waitUntil("current presentation after unentered cancellation") {
                f.model.templates.first?.id == "template-current-after-cancel"
            }
            XCTAssertEqual(f.model.presentationID, current)
            let starts = await f.subscription.startCount
            let maximum = await f.subscription.maximumActiveCount
            XCTAssertEqual(starts, 2)
            XCTAssertEqual(maximum, 1)
        }
    }
}
