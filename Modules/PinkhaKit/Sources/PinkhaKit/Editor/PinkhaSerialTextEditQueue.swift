/// Serializes whole-text native writes and coalesces edits that have not begun.
/// It never retries a dispatched mutation or calls a failed write successful.
/// Engine-specific code remains responsible for persistence and conflicts.
@MainActor
public final class PinkhaSerialTextEditQueue {
    public enum SubmissionMode {
        /// Only the latest undispatched full-text edit in this segment is needed.
        case coalescing
        /// A structural operation and its captured text must run in FIFO order.
        /// It also separates the coalescing segments before and after it.
        case mandatory
    }

    private final class Submission {
        var isSuperseded = false
    }

    private var generation: UInt64 = 0
    private var revision: UInt64 = 0
    private var unsuccessfulWrites: UInt64 = 0
    private var writing = false
    private var tail: Task<Void, any Error>?
    private var latestCoalescingSubmission: Submission?
    public private(set) var hasPendingChanges = false

    public init() {}

    /// Return false only when the native adapter intentionally defers an edit,
    /// for example while a composition or a slash search owns the live buffer.
    /// Dirty ownership then remains until a later successful edit or explicit reset.
    @discardableResult
    public func enqueue(
        mode: SubmissionMode = .coalescing,
        _ write: @escaping @MainActor () async throws -> Bool
    ) -> Task<Void, any Error> {
        revision &+= 1
        let submittedRevision = revision
        let submittedGeneration = generation
        let submission = Submission()
        switch mode {
        case .coalescing:
            latestCoalescingSubmission?.isSuperseded = true
            latestCoalescingSubmission = submission
        case .mandatory:
            // Seal the previous segment without cancelling its latest text.
            // A later edit starts a new segment and cannot cancel this command.
            latestCoalescingSubmission = nil
        }
        let predecessor = tail
        hasPendingChanges = true
        let task = Task { @MainActor in
            // A failed predecessor must not prevent a later user correction.
            // Its error is still available to its own waiter; no write is retried.
            _ = try? await predecessor?.value
            guard generation == submittedGeneration, !submission.isSuperseded else { return }
            writing = true
            var saved = false
            defer {
                writing = false
                if !saved { unsuccessfulWrites &+= 1 }
            }
            saved = try await write()
            guard generation == submittedGeneration, revision == submittedRevision else { return }
            if saved { hasPendingChanges = false }
        }
        tail = task
        return task
    }

    /// Keyboard structural actions wait for the current text before splitting or
    /// merging a block. New edits queued during suspension are included.
    public func drain() async throws {
        while let task = tail {
            let observedRevision = revision
            let observedGeneration = generation
            try await task.value
            if observedRevision == revision, observedGeneration == generation { return }
        }
    }

    /// Only an explicit owner/identity reset may discard dirty ownership.
    /// Keep the old task as a predecessor: resetting must never overlap native writes.
    public func resetOwnership() {
        generation &+= 1
        revision &+= 1
        latestCoalescingSubmission = nil
        hasPendingChanges = false
    }
}

extension PinkhaSerialTextEditQueue {
    @MainActor
    public struct MergeWait {
        private let rows: [(queue: PinkhaSerialTextEditQueue, revision: UInt64, failures: UInt64)]
        private let deadline: ContinuousClock.Instant

        public init(upper: PinkhaSerialTextEditQueue?, lower: PinkhaSerialTextEditQueue,
                    timeout: Duration = .seconds(2)) {
            rows = [upper, lower].compactMap { $0 }.map { ($0, $0.revision, $0.unsuccessfulWrites) }
            deadline = .now + timeout
        }

        private var isCurrent: Bool {
            !Task.isCancelled && .now < deadline && rows.allSatisfy {
                $0.queue.revision == $0.revision && $0.queue.unsuccessfulWrites == $0.failures
            }
        }

        public var isReady: Bool {
            isCurrent && rows.allSatisfy { !$0.queue.hasPendingChanges && !$0.queue.writing }
        }

        public func wait() async -> Bool {
            guard isCurrent else { return false }
            let tails = rows.compactMap { row in
                row.queue.hasPendingChanges || row.queue.writing ? row.queue.tail : nil
            }
            guard !tails.isEmpty else { return true }

            // A timeout must never join or cancel a native write. Late observers can only signal this stream.
            let (results, sender) = AsyncStream<Void>.makeStream()
            for tail in tails {
                Task {
                    do {
                        try await tail.value
                        sender.yield()
                    } catch {
                        sender.finish()
                    }
                }
            }
            let timer = Task {
                try await Task.sleep(until: deadline, clock: .continuous)
                sender.finish()
            }
            defer {
                timer.cancel()
                sender.finish()
            }
            var remaining = tails.count
            for await _ in results {
                remaining -= 1
                if remaining == 0 { return isReady }
            }
            return false
        }
    }
}
