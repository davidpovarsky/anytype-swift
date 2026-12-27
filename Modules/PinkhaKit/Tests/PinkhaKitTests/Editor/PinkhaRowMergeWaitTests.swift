import Testing
@testable import PinkhaKit

@MainActor
struct PinkhaRowMergeWaitTests {
    private let upper = PinkhaSerialTextEditQueue()
    private let lower = PinkhaSerialTextEditQueue()

    @Test func waitsForBothTailsAndRefusesNewRevisions() async throws {
        let a = AsyncStream<Void>.makeStream()
        let b = AsyncStream<Void>.makeStream()
        defer { a.continuation.finish(); b.continuation.finish() }
        var calls = [String]()
        upper.enqueue(mode: .mandatory) {
            for await _ in a.stream {}
            calls.append("first")
            return true
        }
        upper.enqueue { calls.append("last"); return true }
        lower.enqueue {
            for await _ in b.stream {}
            return true
        }
        let wait = PinkhaSerialTextEditQueue.MergeWait(upper: upper, lower: lower)
        let result = Task { await wait.wait() }
        b.continuation.finish()
        try await lower.drain()
        #expect(!wait.isReady)
        a.continuation.finish()
        #expect(await result.value)
        #expect(calls == ["first", "last"])
        upper.enqueue { true }
        try await upper.drain()
        #expect(!wait.isReady)
    }

    @Test(arguments: [true, false])
    func failureOrDeferralOnEitherSide(refuseUpper: Bool) async {
        let queue = refuseUpper ? upper : lower
        queue.enqueue { false }
        let deferred = PinkhaSerialTextEditQueue.MergeWait(upper: upper, lower: lower)
        #expect(await !deferred.wait())
        queue.enqueue(mode: .mandatory) { throw CancellationError() }
        queue.enqueue { true }
        let failed = PinkhaSerialTextEditQueue.MergeWait(upper: upper, lower: lower)
        #expect(await !failed.wait())
        #expect(!queue.hasPendingChanges)
        #expect(PinkhaSerialTextEditQueue.MergeWait(upper: upper, lower: lower).isReady)
    }

    @Test func newInputAndIdentityChangesInvalidateEvenCleanRows() async throws {
        let clean = PinkhaSerialTextEditQueue.MergeWait(upper: upper, lower: lower)
        #expect(await clean.wait())
        lower.enqueue { true }
        try await lower.drain()
        #expect(!clean.isReady)
        let next = PinkhaSerialTextEditQueue.MergeWait(upper: upper, lower: lower)
        upper.resetOwnership()
        #expect(await !next.wait())
    }

    @Test func deadlineDoesNotJoinOrCancelASave() async throws {
        let gate = AsyncStream<Void>.makeStream()
        defer { gate.continuation.finish() }
        let save = upper.enqueue {
            for await _ in gate.stream {}
            return !Task.isCancelled
        }
        let wait = PinkhaSerialTextEditQueue.MergeWait(upper: upper, lower: lower, timeout: .milliseconds(30))
        let safety = Task {
            try await Task.sleep(for: .seconds(1))
            gate.continuation.finish()
        }
        defer { safety.cancel() }
        #expect(await !wait.wait())
        #expect(upper.hasPendingChanges)
        gate.continuation.finish()
        try await save.value
        #expect(!upper.hasPendingChanges)
        #expect(!wait.isReady)
    }
}

extension PinkhaRowMergeWaitTests {
    @Test func noPredecessorStillRequiresACleanSource() async throws {
        try await lower.enqueue { false }.value
        let dirty = PinkhaSerialTextEditQueue.MergeWait(upper: nil, lower: lower)
        #expect(await !dirty.wait())
        lower.enqueue { true }
        let retry = PinkhaSerialTextEditQueue.MergeWait(upper: nil, lower: lower)
        #expect(await retry.wait())
        #expect(!dirty.isReady)
    }
}
