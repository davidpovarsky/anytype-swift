import Foundation

@MainActor
public final class PinkhaSpaceStudyIndex {
    public typealias Update = @MainActor @Sendable ([PinkhaStudyDocument]) -> Void
    public typealias Stop = @Sendable () async -> Void
    public typealias Subscribe = @MainActor @Sendable (String, @escaping Update) async throws -> Stop
    public typealias Load = @MainActor @Sendable (String) async throws -> PinkhaStudyRead
    public typealias LoaderFactory = @MainActor @Sendable (String) -> Load
    public typealias Instant = ContinuousClock.Instant
    private typealias Stream = AsyncStream<PinkhaSpaceStudySnapshot>

    private struct Entry {
        let date: Date?
        let read: PinkhaStudyRead?
        let failed: Bool
        let settleAt: Instant?

        var removed: Bool { read == nil && !failed }
    }

    private final class Document {
        var row: PinkhaStudyDocument
        var entry: Entry?
        var due: Instant?
        var settleAt: Instant?
        var task: Task<Void, Never>?

        init(_ row: PinkhaStudyDocument, entry: Entry?, now: Instant) {
            self.row = row
            self.entry = entry
            settleAt = entry?.settleAt
            if entry == nil || entry?.failed == true || entry?.date != row.lastModifiedDate {
                due = now
            } else {
                due = settleAt
            }
        }
    }

    // onTermination can run off the main actor. Close admission before posting teardown.
    private final class Interest: @unchecked Sendable {
        private let lock = NSLock()
        private var count = 0

        func join() { lock.withLock { count += 1 } }
        func leave() { lock.withLock { count -= 1 } }
        var active: Bool { lock.withLock { count > 0 } }
    }

    @MainActor
    private final class Run {
        let interest = Interest()
        let spaceID: String
        var streams: [UUID: Stream.Continuation] = [:]
        var subscribeTask: Task<Stop?, Never>?
        var load: Load
        var listed = false
        var documents: [String: Document] = [:]
        var ready: [Document] = []
        var settling: Task<Void, Never>?
        var pendingEmission: Task<Void, Never>?
        var last: PinkhaSpaceStudySnapshot?
        var nextEmission: Instant?

        init(spaceID: String, load: @escaping Load) {
            self.spaceID = spaceID
            self.load = load
        }

        var complete: Bool {
            listed && ready.isEmpty && settling == nil && !documents.values.contains { $0.task != nil || $0.due != nil }
        }

        func snapshot() -> PinkhaSpaceStudySnapshot {
            var questions: [PinkhaSpaceOpenQuestion] = []
            var summaries: [String: PinkhaDocumentStudySummary] = [:]
            var failed = 0
            for (id, doc) in documents {
                guard let entry = doc.entry else { continue }
                if entry.failed { failed += 1 }
                guard let read = entry.read else { continue }
                if let count = read.sourceCount {
                    summaries[id] = .init(openQuestionCount: read.questions.count, sourceCount: count)
                }
                questions += read.questions.map { .init(question: $0, documentTitle: doc.row.title) }
            }
            questions.sort {
                let a = $0.question, b = $1.question
                if a.updatedAt != b.updatedAt { return a.updatedAt > b.updatedAt }
                if a.objectID != b.objectID { return a.objectID < b.objectID }
                return a.id.uuidString < b.id.uuidString
            }
            return .init(spaceID: spaceID, questions: questions, summaries: summaries,
                         isComplete: complete, failedDocumentCount: failed)
        }
    }

    private let currentAccount: @MainActor @Sendable () -> String
    private let subscribe: Subscribe
    private let makeLoader: LoaderFactory
    private let now: @MainActor @Sendable () -> Instant
    private let sleep: @MainActor @Sendable (Instant) async throws -> Void
    private var account: String?
    private var cache: [String: [String: Entry]] = [:]
    private var runs: [String: Run] = [:]
    private var stopping: [UUID: Task<Void, Never>] = [:]
    private(set) var active = 0

    public nonisolated init(
        currentAccount: @escaping @MainActor @Sendable () -> String,
        subscribe: @escaping Subscribe,
        makeLoader: @escaping LoaderFactory,
        now: @escaping @MainActor @Sendable () -> Instant = { .now },
        sleep: @escaping @MainActor @Sendable (Instant) async throws -> Void = { try await ContinuousClock().sleep(until: $0) }
    ) {
        self.currentAccount = currentAccount
        self.subscribe = subscribe
        self.makeLoader = makeLoader
        self.now = now
        self.sleep = sleep
    }

    public func snapshots(spaceID: String) -> AsyncStream<PinkhaSpaceStudySnapshot> {
        let user = currentAccount()
        if user != account { clearAll() }
        guard !user.isEmpty, !spaceID.isEmpty else { return Stream { $0.finish() } }
        account = user
        let run = runs[spaceID] ?? Run(spaceID: spaceID, load: makeLoader(spaceID))
        let id = UUID()
        let (stream, continuation) = Stream.makeStream(bufferingPolicy: .bufferingNewest(1))
        let interest = run.interest
        interest.join()
        continuation.onTermination = { [weak self, weak run] _ in
            interest.leave()
            Task { @MainActor in
                guard let self, let run else { return }
                run.streams[id] = nil
                if run.streams.isEmpty { self.end(run) }
            }
        }
        run.streams[id] = continuation
        if runs[spaceID] == nil {
            runs[spaceID] = run
            publish(run, immediately: true)
            start(run)
        } else {
            if let last = run.last { continuation.yield(last) }
            let failures = run.documents.values.filter { $0.entry?.failed == true && $0.task == nil && $0.due == nil }
            if !failures.isEmpty {
                run.load = makeLoader(spaceID)
                for doc in failures { doc.due = now() }
                schedule(run)
                publish(run, immediately: true)
            }
        }
        return stream
    }

    public func accountDidChange() {
        if let account, account != currentAccount() { clearAll() }
    }

    public func clearAll() {
        account = nil
        for run in runs.values { end(run) }
        cache.removeAll()
    }

    public func stopAndClear() async {
        clearAll()
        for task in stopping.values { await task.value }
    }

    private func end(_ run: Run) {
        guard runs[run.spaceID] === run else { return }
        runs[run.spaceID] = nil
        if account != nil, run.listed {
            cache[run.spaceID] = run.documents.compactMapValues(\.entry)
        }
        run.settling?.cancel()
        run.pendingEmission?.cancel()
        for doc in run.documents.values { doc.task?.cancel() }
        run.documents.removeAll()
        run.ready.removeAll()
        run.last = nil
        for stream in run.streams.values {
            // finish() alone leaves the last buffered value available to the old consumer.
            if account == nil {
                stream.yield(.init(spaceID: run.spaceID, questions: [], summaries: [:],
                                   isComplete: false, failedDocumentCount: 0))
            }
            stream.finish()
        }
        run.streams.removeAll()
        if let subscription = run.subscribeTask {
            subscription.cancel()
            let id = UUID()
            // Registration may still return a receipt. Unsubscribe from an uncancelled task.
            stopping[id] = Task(priority: .utility) { [weak self] in
                if let stop = await subscription.value { await stop() }
                self?.stopping[id] = nil
            }
        }
    }

    private func live(_ run: Run) -> Bool {
        guard runs[run.spaceID] === run else { return false }
        guard run.interest.active else {
            end(run)
            return false
        }
        guard account == currentAccount() else {
            clearAll()
            return false
        }
        return true
    }

    private func start(_ run: Run) {
        let spaceID = run.spaceID
        run.subscribeTask = Task(priority: .utility) { [weak self, weak run, subscribe, now, sleep] in
            var delay = 1
            while !Task.isCancelled {
                do {
                    let stop = try await subscribe(spaceID) { [weak self, weak run] rows in
                        guard let self, let run, self.live(run) else { return }
                        self.update(run, rows: rows)
                    }
                    self?.accountDidChange()
                    return stop
                } catch {
                    guard !Task.isCancelled, let self, let run, self.live(run) else { return nil }
                    run.listed = false
                    self.publish(run, immediately: true)
                    do { try await sleep(now() + .seconds(delay)) } catch { return nil }
                    delay = min(30, delay * 2)
                }
            }
            return nil
        }
    }

    private func update(_ run: Run, rows: [PinkhaStudyDocument]) {
        let time = now()
        let previous = cache.removeValue(forKey: run.spaceID)
        var remaining = run.documents
        var current: [String: Document] = [:]
        for row in rows where current[row.objectID] == nil {
            let id = row.objectID
            if let doc = remaining.removeValue(forKey: id) {
                if doc.row.lastModifiedDate != row.lastModifiedDate {
                    // Keep the first deadline through a burst, then catch the last second of edits.
                    doc.settleAt = time + .seconds(1)
                    if doc.due == nil { doc.due = doc.settleAt }
                }
                doc.row = row
                current[id] = doc
            } else {
                current[id] = Document(row, entry: previous?[id], now: time)
            }
        }
        for doc in remaining.values { doc.task?.cancel() }
        run.documents = current
        run.listed = true
        schedule(run)
        publish(run, immediately: !remaining.isEmpty || run.last?.isComplete != run.complete)
    }

    private func schedule(_ run: Run) {
        let time = now()
        var earliest: Instant?
        run.ready = run.documents.values.filter { doc in
            guard doc.task == nil, let due = doc.due else { return false }
            if due <= time { return true }
            earliest = min(earliest ?? due, due)
            return false
        }.sorted { Self.precedes($1, $0) }
        run.settling?.cancel()
        run.settling = nil
        if let earliest {
            run.settling = Task(priority: .utility) { [weak self, weak run, sleep] in
                do { try await sleep(earliest) } catch { return }
                guard !Task.isCancelled, let self, let run, self.live(run) else { return }
                self.schedule(run)
            }
        }
        pump()
    }

    private static func precedes(_ a: Document, _ b: Document) -> Bool {
        if (a.entry == nil) != (b.entry == nil) { return a.entry == nil }
        if a.entry != nil, let lhs = a.due, let rhs = b.due, lhs != rhs { return lhs < rhs }
        let left = a.row.lastModifiedDate ?? .distantPast, right = b.row.lastModifiedDate ?? .distantPast
        return left == right ? a.row.objectID < b.row.objectID : left > right
    }

    private func pump() {
        while active < 2 {
            let candidates = runs.values.filter { !$0.ready.isEmpty }
            guard let run = candidates.min(by: { a, b in
                guard let left = a.ready.last, let right = b.ready.last else { return false }
                return Self.precedes(left, right)
            }) else { return }
            guard live(run), let doc = run.ready.popLast() else { continue }
            active += 1
            let id = doc.row.objectID, date = doc.row.lastModifiedDate
            let started = now()
            let settleAt = doc.settleAt.flatMap { $0 > started ? $0 : nil }
            doc.due = settleAt
            doc.task = Task(priority: .utility) { [weak self, weak run, weak doc, load = run.load] in
                defer {
                    if let self {
                        self.active -= 1
                        self.pump()
                    }
                }
                guard !Task.isCancelled, let self, let run, self.live(run) else { return }
                let entry: Entry
                do {
                    let result = try await load(id)
                    entry = Entry(date: date, read: result, failed: result.sourceCount == nil, settleAt: settleAt)
                } catch PinkhaStudyReadError.removed {
                    entry = Entry(date: date, read: nil, failed: false, settleAt: nil)
                } catch is CancellationError {
                    guard !Task.isCancelled, let doc, self.live(run) else { return }
                    doc.task = nil
                    doc.due = self.now() + .seconds(1)
                    self.schedule(run)
                    return
                } catch {
                    entry = Entry(date: date, read: doc?.entry?.read, failed: true, settleAt: settleAt)
                }
                guard !Task.isCancelled, let doc, self.live(run), run.documents[id] === doc else { return }
                doc.task = nil
                doc.entry = entry
                if entry.removed, doc.row.lastModifiedDate == date { doc.due = nil }
                if doc.due != nil { self.schedule(run) }
                self.publish(run, immediately: run.complete || entry.removed)
            }
        }
    }

    private func publish(_ run: Run, immediately: Bool) {
        if !immediately, let deadline = run.nextEmission, now() < deadline {
            if run.pendingEmission == nil {
                run.pendingEmission = Task(priority: .utility) { [weak self, weak run, sleep] in
                    do { try await sleep(deadline) } catch { return }
                    guard !Task.isCancelled, let self, let run, self.live(run) else { return }
                    run.pendingEmission = nil
                    self.publish(run, immediately: true)
                }
            }
            return
        }
        run.pendingEmission?.cancel()
        run.pendingEmission = nil
        let snapshot = run.snapshot()
        guard snapshot != run.last else { return }
        run.last = snapshot
        run.nextEmission = now() + .milliseconds(250)
        for stream in run.streams.values { stream.yield(snapshot) }
    }
}
