import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// Original DTOs and original insertion state are exercised. The controlled
/// continuations are consumer boundaries, not simulated native-owner receipts.
@MainActor
final class PinkhaResearchQuotePlanTests: XCTestCase {
    private typealias Plan = PinkhaResearchQuotePlan
    private struct Fixture: Decodable { let transfer: TorahSourceTransfer }

    private func source(_ number: Int = 0, text: String? = nil,
                        linkOnly: Bool = false) throws -> PinkhaCollectedSource {
        let name = "PinkhaSefariaGenesis126Miqra20261204"
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(),
                       "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114")
        var transfer = try JSONDecoder().decode(Fixture.self, from: data).transfer
        if let text {
            var fields = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(transfer)) as? [String: Any])
            fields["text"] = text
            transfer = try JSONDecoder().decode(TorahSourceTransfer.self,
                from: JSONSerialization.data(withJSONObject: fields, options: [.sortedKeys]))
        }
        let association = TorahAssociationItem(kind: .ref, role: .context,
            providerID: transfer.providerID, externalID: transfer.canonicalRef,
            canonicalKey: transfer.canonicalRef, labelHe: transfer.hebrewRef ?? "", labelEn: transfer.canonicalRef)
        return try PinkhaCollectedSource(association: association, excerpt: linkOnly ? nil : transfer,
            permitsExcerptRetention: true, collectedAt: Date(timeIntervalSince1970: Double(number)),
            sourceContext: transfer.sourceContext)
    }

    private func input(_ sources: [PinkhaCollectedSource], snapshot: UUID = UUID(),
                       space: String = "space", object: String = "object", group: String = "") throws -> Plan.Input {
        try .init(sources: sources, group: group, spaceID: space, objectID: object, sourceSnapshotID: snapshot)
    }

    private func reviewing(_ sources: [PinkhaCollectedSource]) throws -> Plan {
        let plan = Plan(input: try input(sources))
        for source in sources where plan.canSelect(source.id) { XCTAssertTrue(plan.toggle(plan.action(for: source.id))) }
        XCTAssertTrue(plan.beginReview(plan.action()))
        return plan
    }

    private func bytes(_ transfer: TorahSourceTransfer) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(transfer)
    }

    private func changingDate(_ source: PinkhaCollectedSource, seconds: Double) throws -> PinkhaCollectedSource {
        try .init(id: source.id, association: source.association, excerpt: source.excerpt,
                  permitsExcerptRetention: true, group: source.group,
                  collectedAt: Date(timeIntervalSince1970: seconds), sourceContext: source.sourceContext)
    }

    private enum Refusal: Error { case read, write }

    @MainActor
    private final class Calls {
        var requests: [Plan.Request] = []
        var refreshes = 0
    }

    private actor Gate {
        var entered = false
        var released = false
        var continuation: CheckedContinuation<Void, Never>?
        func pause() async {
            guard !released else { return }
            await withCheckedContinuation { value in
                continuation = value
                entered = true
            }
        }
        func waitUntilEntered() async -> Bool {
            for _ in 0..<2_000 {
                if entered { return true }
                await Task.yield()
            }
            return false
        }
        func release() {
            released = true
            continuation?.resume()
            continuation = nil
        }
    }

    func testCompleteOriginalGroupRetainsUnselectedAndLinkOnlyWitnesses() throws {
        let a = try source(), b = try source(1), link = try source(2, linkOnly: true)
        let original = try input([a, b, link])
        let plan = Plan(input: original)
        XCTAssertEqual(plan.input, original)
        XCTAssertEqual(plan.input.sources.map(\.id), [a.id, b.id, link.id])
        XCTAssertEqual(plan.eligibleCount, 2)
        XCTAssertTrue(plan.toggle(plan.action(for: a.id)))
        XCTAssertFalse(plan.toggle(plan.action(for: link.id)))
        XCTAssertEqual(plan.input.sources.count, 3)
        XCTAssertEqual(plan.selectedIDs, [a.id])
    }

    func testLocalPreparationReorderNeverMutatesTheCapturedInputOrTransfer() throws {
        let a = try source(), b = try source(1)
        let plan = Plan(input: try input([a, b]))
        let before = plan.input
        let payload = try bytes(try a.transferForInsertion())
        XCTAssertTrue(plan.toggle(plan.action(for: a.id)))
        XCTAssertTrue(plan.toggle(plan.action(for: b.id)))
        XCTAssertTrue(plan.move(plan.action(for: b.id), by: -1))
        XCTAssertEqual(plan.selectedIDs, [b.id, a.id])
        XCTAssertEqual(plan.input, before)
        XCTAssertEqual(try bytes(try XCTUnwrap(plan.input.source(for: a.id)).transferForInsertion()), payload)
        XCTAssertFalse(plan.move(plan.action(for: b.id), by: -1))
    }

    func testRetainedSelectionActionCannotOperateAfterAnotherSelection() throws {
        let a = try source(), b = try source(1)
        let plan = Plan(input: try input([a, b]))
        let retained = plan.action(for: b.id)
        XCTAssertTrue(plan.toggle(plan.action(for: a.id)))
        XCTAssertFalse(plan.toggle(retained))
        XCTAssertEqual(plan.selectedIDs, [a.id])
    }

    func testAnEmptyPlanCannotEnterReviewOrReserveAnInsertion() throws {
        let a = try source()
        let plan = Plan(input: try input([a]))
        XCTAssertFalse(plan.beginReview(plan.action()))
        XCTAssertNil(plan.reserve(plan.action(for: a.id)))
        XCTAssertEqual(plan.phase, .selecting)
    }

    func testRepeatedReferencesRemainDistinctCapturesInDirectAndPreviousNextReview() throws {
        let a = try source(), b = try source(1), c = try source(2)
        let plan = try reviewing([a, b, c])
        XCTAssertEqual(a.association.canonicalKey, b.association.canonicalKey)
        XCTAssertTrue(plan.select(plan.action(for: c.id)))
        XCTAssertEqual(plan.currentID, c.id)
        XCTAssertFalse(plan.step(plan.action(), by: 1))
        XCTAssertTrue(plan.step(plan.action(), by: -1))
        XCTAssertEqual(plan.currentID, b.id)
        XCTAssertTrue(plan.select(plan.action(for: a.id)))
        XCTAssertFalse(plan.step(plan.action(), by: -1))
    }

    func testSkipIsExplicitAndCannotBecomeAnInsertionFromThisPlan() throws {
        let a = try source()
        let plan = try reviewing([a])
        XCTAssertTrue(plan.skip(plan.action(for: a.id)))
        XCTAssertEqual(plan.outcomes[a.id], .skipped)
        XCTAssertNil(plan.reserve(plan.action(for: a.id)))
        XCTAssertFalse(plan.skip(plan.action(for: a.id)))
    }

    func testReservationIsSynchronousAndDuplicatePerformDoesNotReleaseTheRealSlot() async throws {
        let a = try source()
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let gate = Gate(), calls = Calls()
        XCTAssertTrue(plan.isBusy)
        XCTAssertNil(plan.reserve(plan.action(for: a.id)))
        let task = Task { @MainActor in
            await plan.perform(attempt, validate: { await gate.pause() },
                operation: { calls.requests.append($0) }, refresh: { attempt.input })
        }
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        await plan.perform(attempt, validate: {}, operation: { calls.requests.append($0) }, refresh: { attempt.input })
        XCTAssertTrue(plan.isBusy)
        XCTAssertEqual(calls.requests.count, 0)
        await gate.release()
        await task.value
        XCTAssertEqual(calls.requests.count, 1)
        XCTAssertFalse(plan.isBusy)
    }

    func testOriginalFullReadFailureMakesNoInsertionAndProvidesNoBlindRetry() async throws {
        let a = try source()
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let calls = Calls()
        await plan.perform(attempt, validate: { throw Refusal.read },
            operation: { calls.requests.append($0) }, refresh: { attempt.input })
        XCTAssertEqual(calls.requests.count, 0)
        XCTAssertEqual(plan.outcomes[a.id], .pending)
        XCTAssertEqual(plan.phase, .stopped)
        XCTAssertNil(plan.reserve(plan.action(for: a.id)))
        XCTAssertFalse(plan.isBusy)
    }

    func testHiddenLinkOnlyPayloadChangeFailsFullGroupAdmission() async throws {
        let a = try source(), link = try source(1, linkOnly: true)
        let plan = try reviewing([a, link])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let changed = try changingDate(link, seconds: 50)
        let current = [a, changed]
        let calls = Calls()
        await plan.perform(attempt, validate: {
            try attempt.input.validateSources(current, spaceID: "space", objectID: "object", group: "")
        }, operation: { calls.requests.append($0) }, refresh: { attempt.input })
        XCTAssertEqual(calls.requests.count, 0)
        XCTAssertEqual(plan.phase, .stopped)
        XCTAssertEqual(plan.input.sources.count, 2)
    }

    func testInsertionReceivesTheCompleteOriginalTransferAndCaptureUUID() async throws {
        let a = try source(0, text: "prefix é אבג suffix")
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let expected = try bytes(try a.transferForInsertion())
        let calls = Calls()
        await plan.perform(attempt, validate: {}, operation: { calls.requests.append($0) }, refresh: { attempt.input })
        let received = try XCTUnwrap(calls.requests.first)
        XCTAssertEqual(received.sourceID, a.id)
        XCTAssertEqual(try bytes(received.transfer), expected)
        XCTAssertTrue(received.matches(a))
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
    }

    func testPositiveAcknowledgementRebindsOnlyTheActualSameGroupSnapshotAndDoesNotDispatchNext() async throws {
        let a = try source(), b = try source(1)
        let plan = try reviewing([a, b])
        let before = plan.input
        let actualRefresh = try input([a, b])
        XCTAssertNotEqual(before.sourceSnapshotID, actualRefresh.sourceSnapshotID)
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let calls = Calls()
        await plan.perform(attempt, validate: {}, operation: { calls.requests.append($0) },
            refresh: { calls.refreshes += 1; return actualRefresh })
        XCTAssertEqual(plan.phase, .reviewing)
        XCTAssertEqual(plan.input, actualRefresh)
        XCTAssertEqual(plan.currentID, a.id)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.outcomes[b.id], .pending)
        XCTAssertEqual(calls.requests.count, 1)
        XCTAssertEqual(calls.refreshes, 1)
        XCTAssertNil(plan.reserve(plan.action(for: a.id)))
        XCTAssertTrue(plan.step(plan.action(), by: 1))
        XCTAssertEqual(calls.requests.count, 1, "Next is selection only, never automatic insertion")
    }

    func testFailureAfterDispatchIsUnconfirmedAndCannotRetry() async throws {
        let a = try source()
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let calls = Calls()
        await plan.perform(attempt, validate: {}, operation: {
            calls.requests.append($0)
            throw Refusal.write
        }, refresh: { calls.refreshes += 1; return attempt.input })
        XCTAssertEqual(calls.requests.count, 1)
        XCTAssertEqual(calls.refreshes, 0)
        XCTAssertEqual(plan.outcomes[a.id], .unconfirmed)
        XCTAssertEqual(plan.phase, .stopped)
        XCTAssertNil(plan.reserve(plan.action(for: a.id)))
    }

    func testCancelledBeforeValidationPerformsNoReadOrWrite() async throws {
        let a = try source()
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let gate = Gate(), calls = Calls()
        let task = Task { @MainActor in
            await gate.pause()
            await plan.perform(attempt, validate: { calls.refreshes += 1 },
                operation: { calls.requests.append($0) }, refresh: { attempt.input })
        }
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        task.cancel()
        await gate.release()
        await task.value
        XCTAssertEqual(calls.requests.count, 0)
        XCTAssertEqual(calls.refreshes, 0)
        XCTAssertEqual(plan.outcomes[a.id], .pending)
        XCTAssertFalse(plan.isBusy)
    }

    func testCancellationAfterDispatchPreservesTheOriginalPositiveACK() async throws {
        let a = try source()
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let gate = Gate(), calls = Calls()
        let task = Task { @MainActor in
            await plan.perform(attempt, validate: {}, operation: {
                calls.requests.append($0)
                await gate.pause()
            }, refresh: { attempt.input })
        }
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        task.cancel()
        await gate.release()
        await task.value
        XCTAssertEqual(calls.requests.count, 1)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertNil(plan.reserve(plan.action(for: a.id)))
        XCTAssertFalse(plan.isBusy)
    }

    func testRetirementDuringOriginalWriteKeepsReservationUntilRealReturnAndCannotRestoreUI() async throws {
        let a = try source()
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let gate = Gate(), calls = Calls()
        let task = Task { @MainActor in
            await plan.perform(attempt, validate: {}, operation: {
                calls.requests.append($0)
                await gate.pause()
            }, refresh: { calls.refreshes += 1; return attempt.input })
        }
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        plan.retire()
        XCTAssertTrue(plan.isBusy)
        XCTAssertEqual(plan.phase, .retired)
        await gate.release()
        await task.value
        XCTAssertFalse(plan.isBusy)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(calls.refreshes, 0)
    }

    func testRetirementDuringSuspendedFullReadPreventsDispatch() async throws {
        let a = try source()
        let plan = try reviewing([a])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let gate = Gate(), calls = Calls()
        let task = Task { @MainActor in
            await plan.perform(attempt, validate: { await gate.pause() },
                operation: { calls.requests.append($0) }, refresh: { attempt.input })
        }
        let entered = await gate.waitUntilEntered()
        XCTAssertTrue(entered)
        plan.retire()
        XCTAssertTrue(plan.isBusy)
        await gate.release()
        await task.value
        XCTAssertEqual(calls.requests.count, 0)
        XCTAssertEqual(plan.phase, .retired)
        XCTAssertFalse(plan.isBusy)
    }

    func testPostACKChangedHiddenMemberKeepsConfirmedOutcomeButStopsFurtherAdmission() async throws {
        let a = try source(), b = try source(1)
        let plan = try reviewing([a, b])
        let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
        let changed = try changingDate(b, seconds: 500)
        let refreshed = try input([a, changed])
        await plan.perform(attempt, validate: {}, operation: { _ in }, refresh: { refreshed })
        XCTAssertEqual(plan.outcomes[a.id], .confirmed)
        XCTAssertEqual(plan.outcomes[b.id], .pending)
        XCTAssertEqual(plan.phase, .stopped)
        XCTAssertEqual(plan.input, attempt.input)
        XCTAssertFalse(plan.select(plan.action(for: b.id)))
    }

    func testRawUnicodeScopeAndCompleteOrderingMustSurviveRefresh() async throws {
        let a = try source(), b = try source(1)
        for refreshed in [try input([a, b], space: "spacé"), try input([b, a])] {
            let plan = try reviewing([a, b])
            let attempt = try XCTUnwrap(plan.reserve(plan.action(for: a.id)))
            await plan.perform(attempt, validate: {}, operation: { _ in }, refresh: { refreshed })
            XCTAssertEqual(plan.phase, .stopped)
            XCTAssertEqual(plan.confirmedCount, 1)
        }
        let composed = try input([a], space: "spacé")
        let decomposed = try input([a], snapshot: composed.sourceSnapshotID, space: "space\u{0301}")
        XCTAssertNotEqual(composed, decomposed)
    }

    func testAPlanCannotConsumeAnotherPlansActionOrAFinishedAttemptAgain() async throws {
        let a = try source()
        let one = try reviewing([a]), two = try reviewing([a])
        XCTAssertFalse(two.select(one.action(for: a.id)))
        XCTAssertNil(two.reserve(one.action(for: a.id)))
        let attempt = try XCTUnwrap(one.reserve(one.action(for: a.id)))
        let calls = Calls()
        await one.perform(attempt, validate: {}, operation: { calls.requests.append($0) }, refresh: { attempt.input })
        await one.perform(attempt, validate: {}, operation: { calls.requests.append($0) }, refresh: { attempt.input })
        XCTAssertEqual(calls.requests.count, 1)
        XCTAssertEqual(one.confirmedCount, 1)
        XCTAssertEqual(two.confirmedCount, 0)
    }

    func testPreviewStyleRevisionInvalidationDoesNotChangeTheInputOrAllowARetainedAction() throws {
        let a = try source()
        let plan = try reviewing([a])
        let old = plan.action(for: a.id)
        let original = plan.input
        plan.invalidateActions()
        XCTAssertFalse(plan.skip(old))
        XCTAssertEqual(plan.input, original)
        XCTAssertEqual(plan.currentID, a.id)
        XCTAssertEqual(plan.outcomes[a.id], .pending)
    }
}
