import XCTest
@testable import PinkhaKit

@MainActor
final class PinkhaSpaceStudyIndexTests: XCTestCase {
    func testNewestEditsFirstAndStableQuestionTies() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("z", 1), row("b", 3), row("a", 2)])
        try await h.wait { h.started.count == 2 }
        XCTAssertEqual(Set(h.started), ["s/a", "s/b"])
        let tied = try [question("a"), question("a")].sorted { $0.id.uuidString < $1.id.uuidString }
        let b = try question("b")
        var newer = try question("z", 0)
        newer.updatedAt = Date(timeIntervalSince1970: 2)
        try h.finish("s/b", [b, question("b", 4, .resolved)], sources: 3)
        try await h.wait { h.started.count == 3 }
        try h.finish("s/z", [newer])
        try h.finish("s/a", tied.reversed())
        let value = try await stream.complete()
        XCTAssertEqual(value.questions.map(\.question.id), [newer.id, tied[0].id, tied[1].id, b.id])
        XCTAssertEqual(value.summaries["b"], .init(openQuestionCount: 1, sourceCount: 3))
        XCTAssertEqual(value.failedDocumentCount, 0)
        XCTAssertTrue(stream.values.first?.isComplete == false)
        stream.cancel()
    }

    func testOnlyChangedDateReloadsTitleIsLiveAndReopenUsesCache() async throws {
        let h = StudyHarness()
        let first = h.watch()
        try await h.list([row("a"), row("b")])
        try await h.wait { h.started.count == 2 }
        let q = try question("a")
        try h.finish("s/a", [q])
        try h.finish("s/b")
        _ = try await first.complete()
        try await h.list([row("a", 1, "new"), row("b")])
        h.advance(249)
        let secondObserver = h.watch()
        try await h.wait { secondObserver.last != nil }
        XCTAssertTrue(secondObserver.last?.questions.first?.documentTitle == "")
        secondObserver.cancel()
        h.advance(1)
        try await h.wait { first.last?.questions.first?.documentTitle == "new" }
        try await h.list([row("a", 2, "new"), row("b")])
        try await h.wait { first.last?.isComplete == false }
        XCTAssertEqual(first.last?.questions.first?.question.id, q.id)
        h.advance(999)
        XCTAssertEqual(h.started.count, 2)
        h.advance(1)
        try await h.wait { h.started.count == 3 }
        XCTAssertEqual(h.started.last, "s/a")
        try h.finish("s/a", [question("a", 2, .resolved)])
        let result = try await first.complete()
        XCTAssertTrue(result.questions.isEmpty)
        XCTAssertEqual(result.summaries["a"]?.openQuestionCount, 0)
        first.cancel()
        try await h.wait { h.stops == 1 }
        let second = h.watch()
        try await h.list([row("a", 2), row("b")])
        _ = try await second.complete()
        XCTAssertEqual(h.started.count, 3)
        second.cancel()
    }

    func testSameSecondSettlesWithoutDebouncingContinuousChanges() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        try h.finish("s/a")
        _ = try await stream.complete()
        try await h.list([row("a", 2)])
        try await h.wait { stream.last?.isComplete == false }
        h.advance(600)
        try await h.list([row("a", 2)])
        h.advance(399)
        try await h.list([row("a", 3)])
        XCTAssertEqual(h.started.count, 1)
        h.advance(1)
        try await h.wait { h.started.count == 2 }
        let q = try question("a", 3)
        try h.finish("s/a", [q])
        try await h.wait { stream.last?.questions.first?.question.id == q.id }
        XCTAssertFalse(try XCTUnwrap(stream.last).isComplete)
        h.advance(998)
        XCTAssertEqual(h.started.count, 2)
        h.advance(1)
        try await h.wait { h.started.count == 3 }
        try h.finish("s/a")
        let value = try await stream.complete()
        XCTAssertTrue(value.questions.isEmpty)
        stream.cancel()
    }

    func testQueuedFirstReadStillNeedsASettledRead() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a"), row("b"), row("c")])
        try await h.wait { h.started.count == 2 }
        try await h.list([row("a"), row("b"), row("c", 2)])
        h.advance(5)
        try h.finish("s/a")
        try h.finish("s/b")
        try await h.wait { h.started.count == 3 }
        try h.finish("s/c", [question("c")])
        try await h.wait { h.index.active == 0 }
        h.advance(245)
        try await h.wait { stream.last?.questions.count == 1 }
        XCTAssertFalse(try XCTUnwrap(stream.last).isComplete)
        h.advance(750)
        try await h.wait { h.started.count == 4 }
        try h.finish("s/c")
        let value = try await stream.complete()
        XCTAssertTrue(value.questions.isEmpty)
        stream.cancel()
    }

    func testChangeDuringLoadShowsIntermediateThenReadsLatest() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        try await h.list([row("a", 2)])
        h.advance(300)
        try h.finish("s/a", [question("a")])
        try await h.wait { stream.last?.questions.count == 1 }
        XCTAssertFalse(try XCTUnwrap(stream.last).isComplete)
        h.advance(700)
        try await h.wait { h.started.count == 2 }
        try h.finish("s/a")
        let value = try await stream.complete()
        XCTAssertTrue(value.questions.isEmpty)
        stream.cancel()
    }

    func testRemovalEvictsCompletedAndInFlightReadsEvenAfterReappearing() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a"), row("b")])
        try await h.wait { h.started.count == 2 }
        h.advance(250)
        try h.finish("s/a", [question("a")])
        try await h.wait { stream.last?.questions.count == 1 }
        try await h.list([])
        let empty = try await stream.complete()
        XCTAssertTrue(empty.summaries.isEmpty && empty.questions.isEmpty)
        try h.finish("s/b", [question("b")])
        try await h.list([row("a"), row("b")])
        try await h.wait { h.started.count == 4 && stream.last?.isComplete == false }
        try h.finish("s/a")
        try h.finish("s/b")
        let final = try await stream.complete()
        XCTAssertTrue(final.questions.isEmpty)
        XCTAssertEqual(final.summaries.count, 2)
        stream.cancel()
    }

    func testFailuresKeepGoodRowsAndRetryOnlyOnSubscriptionOrEdit() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a"), row("b"), row("c")])
        try await h.wait { h.started.count == 2 }
        try h.fail("s/b")
        try await h.wait { h.started.count == 3 }
        try h.finish("s/a", [question("a")], sources: 2)
        try h.finish("s/c", [question("c")], sources: nil)
        let first = try await stream.complete()
        XCTAssertEqual(first.failedDocumentCount, 2)
        XCTAssertEqual(Set(first.questions.map(\.question.objectID)), ["a", "c"])
        XCTAssertEqual(Set(first.summaries.keys), ["a"])
        try await h.list([row("a", 2), row("b"), row("c")])
        try await h.wait { stream.last?.isComplete == false }
        h.advance(1_000)
        try await h.wait { h.started.count >= 4 }
        XCTAssertEqual(h.started.count, 4)
        try h.fail("s/a", PinkhaResearchError.invalidScope)
        let after = try await stream.complete()
        XCTAssertEqual(after.failedDocumentCount, 3)
        XCTAssertEqual(after.summaries["a"]?.sourceCount, 2)
        XCTAssertEqual(after.questions.count, 2)
        let second = h.watch()
        try await h.wait { h.started.count == 6 }
        try h.finish("s/a")
        try await h.wait { h.started.count == 7 }
        try h.finish("s/b")
        try h.finish("s/c")
        try await h.wait { second.last?.isComplete == true && second.last?.failedDocumentCount == 0 }
        XCTAssertEqual(second.last?.summaries.count, 3)
        stream.cancel()
        second.cancel()
    }

    func testRetryFailedDocumentOnReopenAtSameDate() async throws {
        let h = StudyHarness()
        let first = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        try h.fail("s/a", PinkhaResearchError.invalidScope)
        let failed = try await first.complete()
        XCTAssertEqual(failed.failedDocumentCount, 1)
        first.cancel()
        try await h.wait { h.stops == 1 }
        let next = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 2 || next.last?.isComplete == true }
        XCTAssertEqual(h.started.count, 2)
        try h.finish("s/a")
        let value = try await next.complete()
        XCTAssertEqual(value.failedDocumentCount, 0)
        XCTAssertNotNil(value.summaries["a"])
        next.cancel()
    }

    func testRemovalFromShowEvictsImmediatelyAndLaterEditRetries() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a"), row("b")])
        try await h.wait { h.started.count == 2 }
        h.advance(250)
        try h.finish("s/a", [question("a")])
        try await h.wait { stream.last?.questions.count == 1 }
        try await h.list([row("a", 2), row("b")])
        h.advance(1_000)
        try await h.wait { h.started.count == 3 }
        try await h.list([row("a", 2, "changed"), row("b")])
        try await h.wait { stream.last?.questions.first?.documentTitle == "changed" }
        try h.fail("s/a", PinkhaStudyReadError.removed)
        try await h.wait { h.index.active == 1 }
        let observer = h.watch()
        try await h.wait { observer.last != nil }
        XCTAssertTrue(observer.last?.questions.isEmpty == true && observer.last?.summaries.isEmpty == true)
        observer.cancel()
        try h.finish("s/b")
        let value = try await stream.complete()
        XCTAssertEqual(value.failedDocumentCount, 0)
        XCTAssertEqual(Set(value.summaries.keys), ["b"])
        try await h.list([row("a", 3), row("b")])
        try await h.wait { stream.last?.isComplete == false }
        h.advance(1_000)
        try await h.wait { h.started.count == 4 }
        try h.finish("s/a", [question("a")])
        let restored = try await stream.complete()
        XCTAssertEqual(restored.questions.count, 1)
        stream.cancel()
    }

    func testFirstReadsAcrossSpacesThenEarliestDueReread() async throws {
        let h = StudyHarness()
        let left = h.watch()
        let right = h.watch("other")
        try await h.list([row("a", 4), row("b", 3), row("c")])
        try await h.wait { h.started.count == 2 }
        try await h.list([row("d", 2)], "other")
        try await h.list([row("a", 5), row("b", 3), row("c")])
        h.advance(10)
        try await h.list([row("a", 5), row("b", 6), row("c")])
        h.advance(1_000)
        for (finished, expected) in [("s/a", "other/d"), ("s/b", "s/c"), ("s/c", "s/a")] {
            let count = h.started.count
            try h.finish(finished)
            try await h.wait { h.started.count > count }
            XCTAssertEqual(h.started.last, expected)
        }
        try h.finish("other/d")
        try await h.wait { h.started.count == 6 }
        try h.finish("s/a")
        try h.finish("s/b")
        _ = try await left.complete()
        _ = try await right.complete()
        left.cancel()
        right.cancel()
    }

    func testGlobalLimitAndSpaceIsolation() async throws {
        let h = StudyHarness()
        let left = h.watch()
        let right = h.watch("other")
        try await h.list([row("a"), row("b")])
        try await h.wait { h.started.count == 2 }
        try await h.list([row("a", 4), row("b", 3)], "other")
        XCTAssertEqual(h.index.active, 2)
        try h.finish("s/a")
        try await h.wait { h.started.count >= 3 }
        try h.finish("s/b")
        try await h.wait { h.started.count == 4 }
        try h.finish("other/a", sources: 2)
        try h.finish("other/b")
        let one = try await left.complete(), two = try await right.complete()
        XCTAssertEqual(h.peak, 2)
        XCTAssertEqual(one.summaries["a"]?.sourceCount, 0)
        XCTAssertEqual(two.summaries["a"]?.sourceCount, 2)
        XCTAssertEqual(two.spaceID, "other")
        left.cancel()
        right.cancel()
    }

    func testSharedLoadSurvivesOneConsumerCancelling() async throws {
        let h = StudyHarness()
        let first = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        let other = h.watch()
        try await h.wait { other.last != nil }
        first.cancel()
        try await h.wait { first.ended }
        try h.finish("s/a", [question("a")])
        let result = try await other.complete()
        XCTAssertEqual(result.questions.count, 1)
        XCTAssertEqual(h.starts, 1)
        XCTAssertEqual(h.started.count, 1)
        XCTAssertEqual(h.stops, 0)
        other.cancel()
        try await h.wait { h.stops == 1 }
    }

    func testCancellationStopsQueuedReadsAndSpaceSwitchDrainsSlots() async throws {
        let h = StudyHarness()
        let old = h.watch()
        try await h.list([row("a"), row("b"), row("c")])
        try await h.wait { h.started.count == 2 }
        old.cancel()
        try await h.wait { h.stops == 1 }
        let next = h.watch("next")
        try await h.list([row("a")], "next")
        try h.finish("s/a")
        try h.finish("s/b")
        try await h.wait { h.started.contains("next/a") }
        try h.finish("next/a")
        let value = try await next.complete()
        XCTAssertEqual(value.spaceID, "next")
        XCTAssertFalse(h.started.contains("s/c"))
        XCTAssertEqual(h.started.count, 3)
        next.cancel()
    }

    func testLogoutFencesLateReadAndClearsCachedAccount() async throws {
        let h = StudyHarness()
        let first = h.watch()
        try await h.list([row("a"), row("b")])
        try await h.wait { h.started.count == 2 }
        h.advance(250)
        try h.finish("s/a", [question("a")])
        try await h.wait { first.last?.questions.count == 1 }
        h.account = "other"
        h.index.clearAll()
        try await h.wait { first.ended && h.stops == 1 }
        try h.finish("s/b", [question("b")])
        let next = h.watch()
        try await h.list([row("a"), row("b")])
        try await h.wait { h.started.count == 4 }
        try h.finish("s/a")
        try h.finish("s/b")
        let value = try await next.complete()
        XCTAssertTrue(value.questions.isEmpty)
        XCTAssertFalse(first.values.contains { $0.isComplete })
        next.cancel()
    }

    func testAccountChangesBeforeLoadReturnsWithoutAnotherSubscription() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        h.account = "other"
        try h.finish("s/a", [question("a")])
        try await h.wait { stream.ended }
        XCTAssertFalse(stream.values.contains { !$0.questions.isEmpty || $0.isComplete })
    }

    func testIdleAccountChangeFinishesAndEvictsEvenWhenReturningToSameUser() async throws {
        let h = StudyHarness()
        let old = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        try h.finish("s/a", [question("a")])
        _ = try await old.complete()
        h.account = "other"
        h.index.accountDidChange()
        try await h.wait { old.ended && h.stops == 1 }
        h.account = "user"
        let reopened = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 2 }
        try h.finish("s/a")
        let value = try await reopened.complete()
        XCTAssertTrue(value.questions.isEmpty)
        reopened.cancel()
    }

    func testLogoutReplacesBufferedSnapshotBeforeFinishing() async throws {
        let h = StudyHarness()
        let stream = h.index.snapshots(spaceID: "s")
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        try h.finish("s/a", [question("a")])
        try await h.wait { h.index.active == 0 }
        h.account = ""
        h.index.accountDidChange()
        var iterator = stream.makeAsyncIterator()
        let value = await iterator.next()
        XCTAssertTrue(value?.isComplete == false && value?.questions.isEmpty == true)
        XCTAssertTrue(value?.summaries.isEmpty == true && value?.failedDocumentCount == 0)
        let end = await iterator.next()
        XCTAssertTrue(end == nil)
    }

    func testLogoutAwaitsRegistrationAndStopButNotLoad() async throws {
        let h = StudyHarness()
        let gate = AsyncStream<Void>.makeStream()
        h.registration = Task { for await _ in gate.stream {} }
        let stream = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        var returned = false
        Task {
            await h.index.stopAndClear()
            returned = true
        }
        try await h.wait { stream.ended }
        XCTAssertFalse(returned)
        gate.continuation.finish()
        try await h.wait { returned }
        XCTAssertEqual(h.stops, 1)
        XCTAssertEqual(h.index.active, 1)
        try h.finish("s/a")
        try await h.wait { h.index.active == 0 }
    }

    func testSlowConsumerGetsOnlyTheNewestSnapshot() async throws {
        let h = StudyHarness()
        let stream = h.index.snapshots(spaceID: "s")
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        try h.finish("s/a")
        try await h.wait { h.index.active == 0 }
        var iterator = stream.makeAsyncIterator()
        let next = await iterator.next()
        XCTAssertTrue(next?.isComplete == true)
        XCTAssertEqual(next?.summaries.count, 1)
        h.index.clearAll()
    }

    func testDroppingAnUnconsumedStreamStopsTheList() async throws {
        let h = StudyHarness()
        var stream: AsyncStream<PinkhaSpaceStudySnapshot>? = h.index.snapshots(spaceID: "s")
        try await h.list([])
        XCTAssertNotNil(stream)
        stream = nil
        try await h.wait { h.stops == 1 }
    }

    func testPartialEmissionThrottleFinalAndDuplicateSuppression() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        let rows = [row("a"), row("b"), row("c"), row("d")]
        try await h.list(rows)
        try await h.wait { h.started.count == 2 && stream.last != nil }
        try h.finish("s/a")
        try await h.wait { h.started.count == 3 }
        h.advance(249)
        try h.finish("s/b")
        try await h.wait { h.started.count == 4 }
        XCTAssertEqual(stream.values.count, 1)
        h.advance(1)
        try await h.wait { stream.last?.summaries.count == 2 }
        XCTAssertTrue(stream.last?.isComplete == false)
        try h.finish("s/c")
        try h.finish("s/d")
        _ = try await stream.complete()
        h.advance(500)
        try await h.list(rows)
        stream.cancel()
        try await h.wait { stream.ended }
        XCTAssertEqual(stream.values.map { $0.summaries.count }, [0, 2, 4])
    }

    func testListBackoffIsBoundedThenEmptyCompletes() async throws {
        let h = StudyHarness()
        h.listFailures = 7
        let stream = h.watch()
        for (i, seconds) in [1, 2, 4, 8, 16, 30, 30].enumerated() {
            try await h.wait { h.starts == i + 1 && !h.sleepers.isEmpty && stream.last != nil }
            XCTAssertEqual(h.sleepers.first?.deadline, h.time + .seconds(seconds))
            XCTAssertTrue(stream.last?.isComplete == false)
            h.advance(seconds * 1_000)
        }
        try await h.list([])
        let snapshot = try await stream.complete()
        XCTAssertTrue(snapshot.questions.isEmpty && snapshot.summaries.isEmpty)
        XCTAssertEqual(snapshot.failedDocumentCount, 0)
        XCTAssertEqual(stream.values.count, 2)
        stream.cancel()
    }

    func testCancelledReadDoesNotBecomeFailure() async throws {
        let h = StudyHarness()
        let stream = h.watch()
        try await h.list([row("a")])
        try await h.wait { h.started.count == 1 }
        try h.fail("s/a", CancellationError())
        try await h.wait { h.sleepers.contains { $0.deadline == h.time + .seconds(1) } }
        h.advance(1_000)
        try await h.wait { h.started.count == 2 }
        try h.finish("s/a")
        _ = try await stream.complete()
        XCTAssertTrue(stream.values.allSatisfy { $0.failedDocumentCount == 0 })
        stream.cancel()
    }
}

private func row(_ id: String, _ date: Int = 1, _ title: String = "") -> PinkhaStudyDocument {
    .init(objectID: id, title: title, lastModifiedDate: Date(timeIntervalSince1970: Double(date)))
}

private func question(_ id: String, _ date: Int = 1, _ state: PinkhaQuestionState = .open) throws -> PinkhaOpenQuestion {
    try .init(spaceID: "s", objectID: id, blockID: "p", text: "?", state: state,
              createdAt: Date(timeIntervalSince1970: Double(date)))
}

@MainActor
private final class StudyObserver {
    var values: [PinkhaSpaceStudySnapshot] = []
    var last: PinkhaSpaceStudySnapshot? { values.last }
    var ended = false
    private var task: Task<Void, Never>?

    init(_ stream: AsyncStream<PinkhaSpaceStudySnapshot>) {
        task = Task { [weak self] in
            for await value in stream { self?.values.append(value) }
            self?.ended = true
        }
    }

    func cancel() { task?.cancel() }

    func complete() async throws -> PinkhaSpaceStudySnapshot {
        try await StudyHarness.until { self.last?.isComplete == true }
        return try XCTUnwrap(last)
    }
}

@MainActor
private final class StudyHarness {
    typealias Instant = PinkhaSpaceStudyIndex.Instant
    var time = Instant.now
    var sleepers: [(deadline: Instant, continuation: AsyncStream<Void>.Continuation)] = []
    var account = "user"
    var registration: Task<Void, Never>?
    var listFailures = 0
    var starts = 0
    var stops = 0
    var started: [String] = []
    var peak = 0
    private var lists: [String: PinkhaSpaceStudyIndex.Update] = [:]
    private var pending: [String: CheckedContinuation<PinkhaStudyRead, Error>] = [:]

    lazy var index = PinkhaSpaceStudyIndex(currentAccount: { [unowned self] in self.account },
        subscribe: { [unowned self] space, update in
            self.starts += 1
            if self.starts <= self.listFailures { throw PinkhaResearchError.invalidScope }
            self.lists[space] = update
            await self.registration?.value
            return { [weak self] in await self?.stopped(space) }
        }, makeLoader: { [unowned self] space in
            { [unowned self] id in
                let key = space + "/" + id
                self.started.append(key)
                return try await withCheckedThrowingContinuation { continuation in
                    self.pending[key] = continuation
                    self.peak = max(self.peak, self.pending.count)
                }
            }
        }, now: { [unowned self] in self.time }, sleep: { [weak self] deadline in
            guard let time = self?.time, time < deadline else { return }
            let (stream, continuation) = AsyncStream<Void>.makeStream()
            self?.sleepers.append((deadline, continuation))
            for await _ in stream { break }
        })

    func watch(_ space: String = "s") -> StudyObserver { StudyObserver(index.snapshots(spaceID: space)) }

    private func stopped(_ space: String) {
        stops += 1
        lists[space] = nil
    }

    func list(_ rows: [PinkhaStudyDocument], _ space: String = "s") async throws {
        try await wait { self.lists[space] != nil }
        lists[space]?(rows)
    }

    func advance(_ milliseconds: Int) {
        time += .milliseconds(milliseconds)
        let ready = sleepers.filter { $0.deadline <= time }
        sleepers.removeAll { $0.deadline <= time }
        for item in ready { item.continuation.finish() }
    }

    func finish(_ key: String, _ questions: [PinkhaOpenQuestion] = [], sources: Int? = 0) throws {
        try XCTUnwrap(pending.removeValue(forKey: key)).resume(returning: .init(questions: questions, sourceCount: sources))
    }

    func fail(_ key: String, _ error: Error = PinkhaResearchError.malformedMetadata) throws {
        try XCTUnwrap(pending.removeValue(forKey: key)).resume(throwing: error)
    }

    func wait(_ condition: () -> Bool) async throws { try await Self.until(condition) }

    // Only yield to ready tasks. All time and every document completion are controlled by the test.
    static func until(_ condition: () -> Bool) async throws {
        for _ in 0..<10_000 {
            if condition() { return }
            await Task.yield()
        }
        throw PinkhaResearchError.missingItem
    }
}
