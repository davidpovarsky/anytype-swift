import Foundation
import CryptoKit
import XCTest
import TorahInspectorCore
@testable import PinkhaKit
#if canImport(CoreTransferable) && canImport(UniformTypeIdentifiers) && !os(Windows)
import UniformTypeIdentifiers
#endif

final class PinkhaResearchSourceDropTests: XCTestCase {
    private typealias Drop = PinkhaResearchSourceDrop
    private let scope = Drop.Scope(spaceID: "space", objectID: "document")
    private enum FixtureFailure: Error { case rejected }

#if canImport(CoreTransferable) && canImport(UniformTypeIdentifiers) && !os(Windows)
    func testOriginalItemProvidersRoundTripBothEditionsAndRepeatedTransferWithoutLoss() async throws {
        let (first, second) = try editions()
        let originals = [first, second, first]
        let providers = originals.map(\.itemProvider)
        XCTAssertTrue(providers.allSatisfy(Drop.supports))
        let replies = Replies(count: providers.count)
        let progress = providers.enumerated().map { index, provider in
            Drop.load(provider) { replies.receive($0, at: index) }
        }
        let completed = await XCTWaiter.fulfillment(of: [replies.finished], timeout: 5)
        XCTAssertEqual(completed, .completed)
        defer { progress.forEach { $0.cancel() } }
        let values = replies.values
        XCTAssertEqual(values.count, 3)
        for (index, original) in originals.enumerated() {
            let reply = try XCTUnwrap(values[index])
            XCTAssertEqual(try bytes(reply.get()), try bytes(original))
        }
    }

    func testRealMalformedSourceFailsWithoutTextFallbackAndOtherOriginalSourceStillLoads() async throws {
        let (original, _) = try editions()
        let malformed = NSItemProvider()
        malformed.registerDataRepresentation(forTypeIdentifier: UTType.torahSource.identifier,
                                             visibility: .all) { completion in
            completion(Data("not the original Codable representation".utf8), nil)
            return nil
        }
        malformed.registerObject("This text must not replace an invalid source" as NSString, visibility: .all)
        XCTAssertTrue(Drop.supports(malformed))
        XCTAssertFalse(Drop.supports(NSItemProvider(object: "plain text" as NSString)))
        let replies = Replies(count: 2)
        let progress = [malformed, original.itemProvider].enumerated().map { index, provider in
            Drop.load(provider) { replies.receive($0, at: index) }
        }
        let completed = await XCTWaiter.fulfillment(of: [replies.finished], timeout: 5)
        XCTAssertEqual(completed, .completed)
        defer { progress.forEach { $0.cancel() } }
        let values = replies.values
        XCTAssertEqual(values.count, 2)
        if case .failure = try XCTUnwrap(values[0]) {} else { XCTFail("Malformed source was accepted") }
        XCTAssertEqual(try bytes(XCTUnwrap(values[1]).get()), try bytes(original))
    }
#endif

    func testOutOfOrderLoadsKeepEveryDuplicateAndEditionInOriginalDropOrder() throws {
        let (first, second) = try editions()
        let values = [first, second, first, second]
        var drop = Drop(scope: scope, count: values.count)
        let ids = drop.entries.map(\.id)
        let requests = try ids.map { try XCTUnwrap(drop.beginLoading($0)) }
        for index in [3, 1, 0, 2] {
            XCTAssertTrue(drop.receive(.success(values[index]), for: requests[index], in: scope))
        }
        XCTAssertEqual(drop.entries.map(\.id), ids)
        XCTAssertEqual(Set(ids).count, values.count)
        XCTAssertEqual(drop.entries.map(\.position), [0, 1, 2, 3])
        for (entry, value) in zip(drop.entries, values) {
            XCTAssertEqual(entry.phase, .ready)
            XCTAssertEqual(try bytes(XCTUnwrap(entry.transfer)), try bytes(value))
        }
        let firstReview = try XCTUnwrap(drop.beginReview(ids[0], in: scope))
        XCTAssertTrue(drop.didDismiss(firstReview.id))
        let repeatedReview = try XCTUnwrap(drop.beginReview(ids[2], in: scope))
        XCTAssertNotEqual(firstReview.id, repeatedReview.id)
        XCTAssertEqual(try bytes(firstReview.transfer), try bytes(repeatedReview.transfer))
        XCTAssertEqual(drop.savedCount, 0)
    }

    func testFailedLoadRetryPauseAndSkipRejectLateResultsWithoutLosingOtherEntries() throws {
        let (first, second) = try editions()
        var drop = Drop(scope: scope, count: 2)
        let ids = drop.entries.map(\.id)
        let originalAttempt = try XCTUnwrap(drop.beginLoading(ids[0]))
        XCTAssertTrue(drop.receive(.failure(FixtureFailure.rejected), for: originalAttempt, in: scope))
        XCTAssertEqual(drop.failedCount, 1)
        XCTAssertNotNil(drop.entries[0].failure)
        let retry = try XCTUnwrap(drop.beginLoading(ids[0]))
        XCTAssertFalse(drop.receive(.success(second), for: originalAttempt, in: scope))
        drop.pauseLoads()
        XCTAssertEqual(drop.entries[0].phase, .paused)
        XCTAssertFalse(drop.receive(.success(second), for: retry, in: scope))
        let resumed = try XCTUnwrap(drop.beginLoading(ids[0]))
        let skipped = try XCTUnwrap(drop.beginLoading(ids[1]))
        XCTAssertTrue(drop.skip(ids[1]))
        XCTAssertFalse(drop.receive(.success(second), for: skipped, in: scope))
        XCTAssertTrue(drop.receive(.success(first), for: resumed, in: scope))
        XCTAssertEqual(try bytes(XCTUnwrap(drop.entries[0].transfer)), try bytes(first))
        XCTAssertEqual(drop.entries.map(\.phase), [.ready, .skipped])
        XCTAssertEqual(drop.skippedCount, 1)
        XCTAssertEqual(drop.savedCount, 0)
    }

    func testExactScopeAndFullTransferWitnessAreRecheckedAtMutationAdmission() throws {
        let (original, _) = try editions()
        let composed = Drop.Scope(spaceID: "spac\u{e9}", objectID: "docum\u{e9}nt")
        let aliasSpace = Drop.Scope(spaceID: "space\u{301}", objectID: composed.objectID)
        let aliasObject = Drop.Scope(spaceID: composed.spaceID, objectID: "docume\u{301}nt")
        XCTAssertEqual(composed.spaceID, aliasSpace.spaceID)
        XCTAssertEqual(composed.objectID, aliasObject.objectID)
        XCTAssertNotEqual(composed, aliasSpace)
        XCTAssertNotEqual(composed, aliasObject)
        let transfer = try copy(original, changes: ["license": "licens\u{e9}"])
        var drop = try loaded([transfer], in: composed)
        let id = drop.entries[0].id
        XCTAssertNil(drop.beginReview(id, in: aliasSpace))
        let review = try XCTUnwrap(drop.beginReview(id, in: composed))
        let aliases = [
            try copy(transfer, changes: ["license": "license\u{301}"]),
            try copy(transfer, changes: ["providerID": transfer.providerID + "-other"]),
            try copy(transfer, changes: ["canonicalRef": transfer.canonicalRef + ":2"]),
            try copy(transfer, changes: ["text": transfer.text + "\u{200f}"]),
            try copy(transfer, changes: ["versionTitle": "another original edition"]),
            try copy(transfer, changes: ["rawProviderPayload": #"{"changed":true}"#]),
            try copy(transfer, changes: ["retrievedAt": transfer.retrievedAt.timeIntervalSinceReferenceDate + 1])
        ]
        for changed in aliases {
            XCTAssertThrowsError(try drop.beginSubmission(review, transfer: changed, in: composed))
        }
        var payload = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(transfer)) as? [String: Any])
        var sourceContext = try XCTUnwrap(payload["sourceContext"] as? [String: Any])
        sourceContext["canonicalRef"] = "Exodus 1:1"
        payload["sourceContext"] = sourceContext
        let retargeted = try JSONDecoder().decode(TorahSourceTransfer.self,
            from: JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]))
        XCTAssertThrowsError(try drop.beginSubmission(review, transfer: retargeted, in: composed))
        let submission = try drop.beginSubmission(review, transfer: transfer, in: composed)
        XCTAssertNoThrow(try drop.validate(submission, transfer: transfer, in: composed))
        XCTAssertThrowsError(try drop.validate(submission, transfer: transfer, in: aliasSpace))
        XCTAssertThrowsError(try drop.validate(submission, transfer: transfer, in: aliasObject))
        XCTAssertThrowsError(try drop.validate(submission, transfer: aliases[0], in: composed))
        XCTAssertEqual(drop.savedCount, 0)
    }

    func testAcknowledgedSaveWaitsForActualDismissalBeforeNextReview() throws {
        let (first, second) = try editions()
        var drop = try loaded([first, second])
        let ids = drop.entries.map(\.id)
        let review = try XCTUnwrap(drop.beginReview(ids[0], in: scope))
        let submission = try drop.beginSubmission(review, transfer: first, in: scope)
        XCTAssertEqual(drop.savedCount, 0)
        XCTAssertTrue(drop.hasPendingSave)
        XCTAssertFalse(drop.canClear)
        XCTAssertNil(drop.beginReview(ids[1], in: scope))
        XCTAssertTrue(drop.finish(submission, acknowledged: true))
        XCTAssertEqual(drop.savedCount, 1)
        XCTAssertFalse(drop.hasPendingSave)
        XCTAssertFalse(drop.canClear)
        XCTAssertNil(drop.beginReview(ids[1], in: scope))
        XCTAssertFalse(drop.didDismiss(UUID()))
        XCTAssertTrue(drop.didDismiss(review.id))
        let next = try XCTUnwrap(drop.beginReview(ids[1], in: scope))
        XCTAssertFalse(drop.didDismiss(review.id))
        XCTAssertTrue(drop.isPresenting(next.id))
        XCTAssertFalse(drop.isPresenting(review.id))
        XCTAssertThrowsError(try drop.validate(submission, transfer: first, in: scope))
        XCTAssertFalse(drop.finish(submission, acknowledged: false, failure: "late stale failure"))
        XCTAssertEqual(drop.entries[0].phase, .saved)
        XCTAssertEqual(drop.entries[1].phase, .reviewing)
    }

    func testDismissedUncertainWriteKeepsItsAttemptUntilRealResultAndRetryHasANewToken() throws {
        let (first, second) = try editions()
        var drop = try loaded([first, second])
        let ids = drop.entries.map(\.id)
        let review = try XCTUnwrap(drop.beginReview(ids[0], in: scope))
        let initial = try drop.beginSubmission(review, transfer: first, in: scope)
        XCTAssertTrue(drop.didDismiss(review.id))
        XCTAssertTrue(drop.hasPendingSave)
        XCTAssertFalse(drop.canClear)
        XCTAssertNil(drop.beginReview(ids[1], in: scope))
        XCTAssertThrowsError(try drop.validate(initial, transfer: first, in: scope))
        XCTAssertTrue(drop.finish(initial, acknowledged: false, failure: "original save result is uncertain"))
        XCTAssertEqual(drop.savedCount, 0)
        XCTAssertEqual(drop.entries[0].phase, .unconfirmed)
        let retriedReview = try XCTUnwrap(drop.beginReview(ids[0], in: scope))
        let retried = try drop.beginSubmission(retriedReview, transfer: first, in: scope)
        XCTAssertNotEqual(initial.id, retried.id)
        XCTAssertFalse(drop.finish(initial, acknowledged: true))
        XCTAssertEqual(drop.entries[0].phase, .saving)
        XCTAssertTrue(drop.finish(retried, acknowledged: true))
        XCTAssertEqual(drop.savedCount, 1)
        XCTAssertTrue(drop.didDismiss(retriedReview.id))
        let other = try XCTUnwrap(drop.beginReview(ids[1], in: scope))
        XCTAssertTrue(drop.didDismiss(other.id))
        XCTAssertEqual(drop.savedCount, 1)
        XCTAssertEqual(drop.entries[1].phase, .unconfirmed)
    }

    func testRetirementBlocksNewWorkButPreservesAnOriginalLateAcknowledgement() throws {
        let (first, second) = try editions()
        var drop = Drop(scope: scope, count: 2)
        let ids = drop.entries.map(\.id)
        let firstLoad = try XCTUnwrap(drop.beginLoading(ids[0]))
        let secondLoad = try XCTUnwrap(drop.beginLoading(ids[1]))
        XCTAssertTrue(drop.receive(.success(first), for: firstLoad, in: scope))
        let review = try XCTUnwrap(drop.beginReview(ids[0], in: scope))
        let submission = try drop.beginSubmission(review, transfer: first, in: scope)
        drop.retire()
        XCTAssertFalse(drop.receive(.success(second), for: secondLoad, in: scope))
        XCTAssertNil(drop.beginLoading(ids[1]))
        XCTAssertNil(drop.beginReview(ids[1], in: scope))
        XCTAssertThrowsError(try drop.validate(submission, transfer: first, in: scope))
        XCTAssertEqual(drop.savedCount, 0)
        // State-only control: this boolean represents an actual result that the
        // App must obtain from its unchanged original owner/repository operation.
        XCTAssertTrue(drop.finish(submission, acknowledged: true))
        XCTAssertEqual(drop.savedCount, 1)
        XCTAssertTrue(drop.didDismiss(review.id))
        XCTAssertTrue(drop.canClear)
        var replacement = Drop(scope: scope, count: 1)
        XCTAssertFalse(replacement.receive(.success(second), for: secondLoad, in: scope))
        XCTAssertFalse(replacement.finish(submission, acknowledged: true))
        XCTAssertFalse(replacement.didDismiss(review.id))
        XCTAssertEqual(replacement.savedCount, 0)
    }

    func testLongDropPreservesAllRepeatedOriginalPayloadsAndUniqueReviewSlots() throws {
        let (first, second) = try editions()
        let count = 2_048
        var drop = Drop(scope: scope, count: count)
        let ids = drop.entries.map(\.id)
        let attempts = try ids.map { try XCTUnwrap(drop.beginLoading($0)) }
        for index in attempts.indices.reversed() {
            XCTAssertTrue(drop.receive(.success(index.isMultiple(of: 2) ? first : second),
                                       for: attempts[index], in: scope))
        }
        XCTAssertEqual(drop.entries.map(\.id), ids)
        XCTAssertEqual(drop.entries.map(\.position), Array(0..<count))
        var presentationIDs = Set<UUID>()
        for index in ids.indices {
            let review = try XCTUnwrap(drop.beginReview(ids[index], in: scope))
            presentationIDs.insert(review.id)
            XCTAssertEqual(try bytes(review.transfer), try bytes(index.isMultiple(of: 2) ? first : second))
            XCTAssertTrue(drop.didDismiss(review.id))
        }
        XCTAssertEqual(presentationIDs.count, count)
        XCTAssertEqual(drop.entries.filter { $0.phase == .unconfirmed }.count, count)
        XCTAssertEqual(drop.savedCount, 0)
        XCTAssertTrue(drop.canClear)
    }

    func testSequentialDequeueAdvancesAfterFailureAndSkipWithoutStartingAllProviders() throws {
        let (first, second) = try editions()
        var drop = Drop(scope: scope, count: 4)
        let ids = drop.entries.map(\.id)
        XCTAssertNil(drop.dequeueLoad(in: scope, canStart: false))
        let firstLoad = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(firstLoad.entryID, ids[0])
        XCTAssertEqual(drop.entries.filter { $0.phase == .loading }.count, 1)
        XCTAssertEqual(drop.entries.filter { $0.phase == .waiting }.count, 3)
        XCTAssertNil(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertTrue(drop.receive(.failure(FixtureFailure.rejected), for: firstLoad, in: scope))
        let secondLoad = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(secondLoad.entryID, ids[1])
        XCTAssertTrue(drop.skip(ids[1]))
        let thirdLoad = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(thirdLoad.entryID, ids[2])
        XCTAssertFalse(drop.receive(.success(second), for: secondLoad, in: scope))
        XCTAssertTrue(drop.receive(.success(first), for: thirdLoad, in: scope))
        XCTAssertTrue(drop.enqueueRetry(ids[0], in: scope))
        let retry = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(retry.entryID, ids[0])
        XCTAssertNotEqual(retry.id, firstLoad.id)
        XCTAssertFalse(drop.receive(.success(second), for: firstLoad, in: scope))
        XCTAssertTrue(drop.receive(.success(first), for: retry, in: scope))
        let fourthLoad = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(fourthLoad.entryID, ids[3])
        XCTAssertTrue(drop.receive(.success(second), for: fourthLoad, in: scope))
        XCTAssertNil(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(drop.entries.map(\.id), ids)
        XCTAssertEqual(drop.entries.map(\.phase), [.ready, .skipped, .ready, .ready])
    }

    func testQueueWaitsForSaveResultAndExplicitPauseDoesNotAutoResumeOnLaterCompletion() throws {
        let (first, second) = try editions()
        var drop = Drop(scope: scope, count: 3)
        let ids = drop.entries.map(\.id)
        let load = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertTrue(drop.receive(.success(first), for: load, in: scope))
        let review = try XCTUnwrap(drop.beginReview(ids[0], in: scope))
        let save = try drop.beginSubmission(review, transfer: first, in: scope)
        XCTAssertNil(drop.dequeueLoad(in: scope, canStart: true), "Original drop save is still pending")
        XCTAssertTrue(drop.hasQueuedLoads, "Stop stays available while the original writer holds admission")
        XCTAssertFalse(drop.hasPendingLoads)
        XCTAssertTrue(drop.finish(save, acknowledged: false, failure: "uncertain original write"))
        XCTAssertNil(drop.dequeueLoad(in: scope, canStart: false), "Another original mutation still owns the writer")
        XCTAssertTrue(drop.didDismiss(review.id))
        let next = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(next.entryID, ids[1])
        drop.pauseLoads()
        XCTAssertEqual(drop.entries.map(\.phase), [.unconfirmed, .paused, .paused])
        XCTAssertFalse(drop.hasQueuedLoads)
        XCTAssertTrue(drop.hasPausedLoads)
        XCTAssertFalse(drop.receive(.success(second), for: next, in: scope))
        XCTAssertNil(drop.dequeueLoad(in: scope, canStart: true))
        drop.resumePausedLoads(in: .init(spaceID: "other space", objectID: scope.objectID))
        XCTAssertNil(drop.dequeueLoad(in: scope, canStart: true))
        drop.resumePausedLoads(in: scope)
        let resumed = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(resumed.entryID, ids[1])
        XCTAssertNotEqual(resumed.id, next.id)
        XCTAssertFalse(drop.finish(save, acknowledged: true))
        XCTAssertTrue(drop.receive(.success(second), for: resumed, in: scope))
        let last = try XCTUnwrap(drop.dequeueLoad(in: scope, canStart: true))
        XCTAssertEqual(last.entryID, ids[2])
        XCTAssertTrue(drop.receive(.success(first), for: last, in: scope))
        XCTAssertEqual(drop.savedCount, 0)
        XCTAssertEqual(drop.entries.map(\.phase), [.unconfirmed, .ready, .ready])
    }

    private func loaded(_ transfers: [TorahSourceTransfer], in selectedScope: Drop.Scope? = nil) throws -> Drop {
        let selectedScope = selectedScope ?? scope
        var drop = Drop(scope: selectedScope, count: transfers.count)
        let ids = drop.entries.map(\.id)
        for (id, transfer) in zip(ids, transfers) {
            let request = try XCTUnwrap(drop.beginLoading(id))
            XCTAssertTrue(drop.receive(.success(transfer), for: request, in: selectedScope))
        }
        return drop
    }

    private struct Fixture: Decodable { let transfer: TorahSourceTransfer }

    private func editions() throws -> (TorahSourceTransfer, TorahSourceTransfer) {
        (try fixture("PinkhaSefariaGenesis126Miqra20261204",
                     sha256: "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114"),
         try fixture("PinkhaSefariaGenesis126Taamei20261204",
                     sha256: "f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f"))
    }

    private func fixture(_ name: String, sha256: String) throws -> TorahSourceTransfer {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(), sha256)
        return try JSONDecoder().decode(Fixture.self, from: data).transfer
    }

    private func bytes(_ value: TorahSourceTransfer) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(value)
    }

    private func copy(_ value: TorahSourceTransfer, changes: [String: Any]) throws -> TorahSourceTransfer {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(value)) as? [String: Any])
        for (key, value) in changes { object[key] = value }
        return try JSONDecoder().decode(TorahSourceTransfer.self,
            from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
    }

#if canImport(CoreTransferable) && canImport(UniformTypeIdentifiers) && !os(Windows)
    private final class Replies: @unchecked Sendable {
        let finished = XCTestExpectation(description: "actual original typed transfer callbacks")
        private let lock = NSLock()
        private var responses: [Int: Result<TorahSourceTransfer, any Error>] = [:]

        init(count: Int) {
            finished.expectedFulfillmentCount = count
            finished.assertForOverFulfill = true
        }

        func receive(_ value: Result<TorahSourceTransfer, any Error>, at index: Int) {
            lock.lock()
            responses[index] = value
            lock.unlock()
            // This is the real consumer callback after the original
            // CoreTransferable import, not a producer-completion surrogate.
            finished.fulfill()
        }

        var values: [Int: Result<TorahSourceTransfer, any Error>] {
            lock.lock()
            defer { lock.unlock() }
            return responses
        }
    }
#endif
}
