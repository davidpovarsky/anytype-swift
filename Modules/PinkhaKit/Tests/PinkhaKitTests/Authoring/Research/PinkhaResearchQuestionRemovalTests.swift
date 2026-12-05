import XCTest
@testable import PinkhaKit

/// The production confirmation and request boundary, not a substitute native owner.
@MainActor
final class PinkhaResearchQuestionRemovalTests: XCTestCase {
    private func question(space: String = "space", text: String = "קושיה",
                          resolution: String = "תירוץ שנשמר") throws -> PinkhaOpenQuestion {
        try PinkhaOpenQuestion(spaceID: space, objectID: "doc", blockID: "p1",
                               text: text, resolution: resolution,
                               createdAt: Date(timeIntervalSince1970: 1234))
    }

    func testConfirmedRequestRequiresSameExactQuestionAndScope() throws {
        let original = try question()
        let request = try PinkhaResearchQuestionRemoval.Request(question: original)
        let accepted = try request.validatedQuestion(in: [original], spaceID: "space", objectID: "doc")
        XCTAssertEqual(accepted, original)
        XCTAssertEqual(request.expected.id, original.id)

        var changedText = original; changedText.text += " changed"
        var changedResolution = original; changedResolution.resolution += " changed"
        var changedKind = original; changedKind.kind = .unfinishedAnswer
        var changedState = original; changedState.state = .resolved
        var changedDate = original; changedDate.updatedAt.addTimeInterval(1)
        var moved = original; moved.blockID = "p2"
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "doc")
        let anchored = try PinkhaOpenQuestion(id: original.id, spaceID: "space", objectID: "doc",
            blockID: original.blockID, anchor: anchor, text: original.text,
            kind: original.kind, state: original.state, resolution: original.resolution,
            createdAt: original.createdAt, updatedAt: original.updatedAt)
        for current in [changedText, changedResolution, changedKind, changedState, changedDate, moved, anchored] {
            XCTAssertThrowsError(try request.validatedQuestion(in: [current], spaceID: "space", objectID: "doc")) {
                XCTAssertEqual($0 as? PinkhaResearchError, .writeConflict)
            }
        }
        for (space, object) in [("other", "doc"), ("space", "other")] {
            XCTAssertThrowsError(try request.validatedQuestion(in: [original], spaceID: space, objectID: object)) {
                XCTAssertEqual($0 as? PinkhaResearchError, .invalidScope)
            }
        }
    }

    func testRequestRefusesMissingAmbiguousAndUnicodeEquivalentSnapshots() throws {
        let original = try question(space: "caf\u{00e9}", text: "\u{00e9}")
        let request = try PinkhaResearchQuestionRemoval.Request(question: original)
        for values in [[], [original, original]] {
            XCTAssertThrowsError(try request.validatedQuestion(in: values, spaceID: original.spaceID, objectID: "doc")) {
                XCTAssertEqual($0 as? PinkhaResearchError, .missingItem)
            }
        }
        XCTAssertThrowsError(try request.validatedQuestion(in: [original], spaceID: "cafe\u{0301}", objectID: "doc")) {
            XCTAssertEqual($0 as? PinkhaResearchError, .invalidScope)
        }
        var normalizedText = original
        normalizedText.text = "e\u{0301}"
        XCTAssertEqual(normalizedText.text, original.text)
        XCTAssertNotEqual(Array(normalizedText.text.utf8), Array(original.text.utf8))
        XCTAssertThrowsError(try request.validatedQuestion(in: [normalizedText], spaceID: original.spaceID, objectID: "doc")) {
            XCTAssertEqual($0 as? PinkhaResearchError, .writeConflict)
        }
    }

    func testConfirmationCancellationDoesNotDispatchOrAuthorizeAnotherRequest() async throws {
        let removal = PinkhaResearchQuestionRemoval()
        let first = try PinkhaResearchQuestionRemoval.Request(question: question())
        let second = try PinkhaResearchQuestionRemoval.Request(question: question())
        let calls = RemovalCallCount()
        XCTAssertTrue(removal.begin(first))
        XCTAssertFalse(removal.confirm(second))
        removal.cancelConfirmation()
        XCTAssertEqual(removal.phase, .idle)
        XCTAssertNil(removal.request)
        XCTAssertFalse(removal.confirm(first))
        let unconfirmed = await removal.perform(first) { _ in calls.value += 1 }
        XCTAssertFalse(unconfirmed)
        XCTAssertEqual(calls.value, 0)
        XCTAssertTrue(removal.begin(second))
        XCTAssertFalse(removal.confirm(first))
        XCTAssertTrue(removal.confirm(second))
        removal.cancelConfirmation()
        XCTAssertEqual(removal.phase, .queued)
        let confirmed = await removal.perform(second) { _ in calls.value += 1 }
        XCTAssertTrue(confirmed)
        XCTAssertEqual(calls.value, 1)
    }

    func testCancellationBeforeDispatchAndRetiredConfirmationDoNotWrite() async throws {
        let removal = PinkhaResearchQuestionRemoval()
        let request = try PinkhaResearchQuestionRemoval.Request(question: question())
        let calls = RemovalCallCount()
        XCTAssertTrue(removal.begin(request))
        XCTAssertTrue(removal.confirm(request))
        let task = Task { @MainActor in
            await removal.perform(request) { _ in calls.value += 1 }
        }
        task.cancel()
        let success = await task.value
        XCTAssertFalse(success)
        XCTAssertEqual(calls.value, 0)
        XCTAssertEqual(removal.phase, .failed)
        XCTAssertTrue(removal.error is CancellationError)

        let retired = PinkhaResearchQuestionRemoval()
        XCTAssertTrue(retired.begin(request))
        retired.retire()
        XCTAssertFalse(retired.confirm(request))
        let late = await retired.perform(request) { _ in calls.value += 1 }
        XCTAssertFalse(late)
        XCTAssertEqual(calls.value, 0)
        XCTAssertEqual(retired.phase, .retired)
    }

    func testOnlyAcknowledgementSucceedsAndDuplicateConfirmationDoesNotWrite() async throws {
        let removal = PinkhaResearchQuestionRemoval()
        let request = try PinkhaResearchQuestionRemoval.Request(question: question())
        let gate = RemovalAcknowledgementGate()
        let calls = RemovalCallCount()
        XCTAssertTrue(removal.begin(request))
        XCTAssertTrue(removal.confirm(request))
        XCTAssertTrue(removal.isInFlight)
        let task = Task { @MainActor in
            await removal.perform(request) { _ in
                calls.value += 1
                await gate.hold()
                // The fixture supplies an acknowledgement before returning.
                // A post-acknowledgement cancellation cannot invite a retry.
                withUnsafeCurrentTask { $0?.cancel() }
            }
        }
        await gate.waitUntilEntered()
        XCTAssertEqual(removal.phase, .removing)
        XCTAssertFalse(removal.confirm(request))
        XCTAssertFalse(removal.begin(request))
        let duplicate = await removal.perform(request) { _ in calls.value += 1 }
        XCTAssertFalse(duplicate)
        XCTAssertEqual(calls.value, 1)
        gate.acknowledge()
        let success = await task.value
        XCTAssertTrue(success)
        XCTAssertEqual(removal.phase, .succeeded)
        XCTAssertFalse(removal.isInFlight)
        XCTAssertFalse(removal.canBegin)
        XCTAssertNil(removal.error)
        XCTAssertEqual(calls.value, 1)
    }

    func testFailedOrUncertainWriteStaysVisibleWithoutBlindRetry() async throws {
        let removal = PinkhaResearchQuestionRemoval()
        let request = try PinkhaResearchQuestionRemoval.Request(question: question())
        let calls = RemovalCallCount()
        XCTAssertTrue(removal.begin(request))
        XCTAssertTrue(removal.confirm(request))
        let success = await removal.perform(request) { _ in
            calls.value += 1
            throw RemovalInterruptedReceipt()
        }
        XCTAssertFalse(success)
        XCTAssertEqual(removal.phase, .failed)
        XCTAssertTrue(removal.error is RemovalInterruptedReceipt)
        XCTAssertEqual(removal.request?.id, request.id)
        XCTAssertFalse(removal.canBegin)
        XCTAssertFalse(removal.isInFlight)
        XCTAssertFalse(removal.begin(request))
        XCTAssertFalse(removal.confirm(request))
        let retry = await removal.perform(request) { _ in calls.value += 1 }
        XCTAssertFalse(retry)
        XCTAssertEqual(calls.value, 1)
    }

    func testRetiredPresentationCannotAcceptLateAcknowledgement() async throws {
        let removal = PinkhaResearchQuestionRemoval()
        let request = try PinkhaResearchQuestionRemoval.Request(question: question())
        let gate = RemovalAcknowledgementGate()
        XCTAssertTrue(removal.begin(request))
        XCTAssertTrue(removal.confirm(request))
        let task = Task { @MainActor in
            await removal.perform(request) { _ in await gate.hold() }
        }
        await gate.waitUntilEntered()
        removal.retire()
        gate.acknowledge()
        let success = await task.value
        XCTAssertFalse(success)
        XCTAssertEqual(removal.phase, .retired)
        XCTAssertNil(removal.request)
        XCTAssertNil(removal.error)
        XCTAssertFalse(removal.begin(request))
    }
}

@MainActor
private final class RemovalCallCount { var value = 0 }

private struct RemovalInterruptedReceipt: Error {}

@MainActor
private final class RemovalAcknowledgementGate {
    private var entered = false
    private var waitingForEntry: CheckedContinuation<Void, Never>?
    private var waitingForAcknowledgement: CheckedContinuation<Void, Never>?

    func hold() async {
        entered = true
        waitingForEntry?.resume()
        waitingForEntry = nil
        await withCheckedContinuation { waitingForAcknowledgement = $0 }
    }

    func waitUntilEntered() async {
        if entered { return }
        await withCheckedContinuation { waitingForEntry = $0 }
    }

    func acknowledge() {
        waitingForAcknowledgement?.resume()
        waitingForAcknowledgement = nil
    }
}
