import Foundation
import Testing
@testable import AsyncTools

@Suite("Original task stream finite completion", .serialized, .timeLimit(.minutes(1)))
struct TaskStreamCompletionTests {
    @Test
    func emptyOperationFinishesWithoutCancellingTheConsumer() async {
        let stream = AsyncStream<Int>.task { _ in }
        let observation = StreamCollection(stream)
        let result = await observation.result()

        #expect(result.value.elements.isEmpty)
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }

    @Test
    func finiteOperationPreservesEveryOrderedUTF8ValueAndDuplicate() async {
        let expected = ["first", "אָב", "e\u{301}", "é", "duplicate", "duplicate", "last"]
        let stream = AsyncStream<String>.task { yield in
            for value in expected { yield(value) }
        }
        let result = await StreamCollection(stream).result()

        #expect(result.value.elements.map { Array($0.utf8) } == expected.map { Array($0.utf8) })
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }

    @Test
    func completedProducerKeepsBufferedValuesForALateConsumer() async {
        let operationReturned = StreamSignal()
        let expected = Array(0..<257)
        let stream = AsyncStream<Int>.task { yield in
            defer { operationReturned.open() }
            for value in expected { yield(value) }
        }
        let returned = await observed(operationReturned)
        let result = await StreamCollection(stream).result()

        #expect(returned)
        #expect(result.value.elements == expected)
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }

    @Test
    func heldProducerMayYieldAgainBeforeItsFinalCompletion() async {
        let entered = StreamSignal()
        let release = StreamSignal()
        let operationReturned = StreamSignal()
        let firstReceived = StreamSignal()
        let stream = AsyncStream<Int>.task { yield in
            defer { operationReturned.open() }
            yield(11)
            entered.open()
            await release.waitIgnoringCancellation()
            yield(22)
        }
        let observation = StreamCollection(stream) { value in
            if value == 11 { firstReceived.open() }
        }
        let enteredInTime = await observed(entered)
        let receivedInTime = await observed(firstReceived)
        let completedBeforeRelease = observation.hasCompleted
        release.open()
        let result = await observation.result()
        let returned = await observed(operationReturned)

        #expect(enteredInTime && receivedInTime)
        #expect(!completedBeforeRelease)
        #expect(result.value.elements == [11, 22])
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
        #expect(returned)
    }

    @Test
    func consumerCancellationReachesTheOriginalHeldProducerTask() async {
        let entered = StreamSignal()
        let release = StreamSignal()
        let cancellationDelivered = StreamSignal()
        let operationReturned = StreamSignal()
        let firstReceived = StreamSignal()
        let producerContext = CancellationSnapshot()
        let stream = AsyncStream<Int>.task { yield in
            defer { operationReturned.open() }
            await withTaskCancellationHandler {
                yield(7)
                entered.open()
                await release.waitIgnoringCancellation()
                producerContext.record(Task.isCancelled)
            } onCancel: {
                cancellationDelivered.open()
            }
        }
        let observation = StreamCollection(stream) { _ in firstReceived.open() }
        let enteredInTime = await observed(entered)
        let receivedInTime = await observed(firstReceived)
        observation.cancel()
        let delivered = await observed(cancellationDelivered)
        // This gate deliberately does not cooperate with cancellation. Cleanup
        // releases the real producer operation, even after a failed assertion.
        release.open()
        let result = await observation.result()
        let returned = await observed(operationReturned)

        #expect(enteredInTime && receivedInTime)
        #expect(delivered)
        #expect(result.value.elements == [7])
        #expect(result.value.wasCancelled)
        #expect(!result.timedOut)
        #expect(returned)
        #expect(producerContext.value == true)
    }

    @Test
    func earlyLoopExitAndLastStreamReleaseCancelTheOriginalProducer() async {
        let release = StreamSignal()
        let cancellationDelivered = StreamSignal()
        let operationReturned = StreamSignal()
        let producerContext = CancellationSnapshot()
        let consumer = BoundedTask<Int?> {
            // The stream and iterator exist only in this real consumer. Leaving
            // its loop releases both; no externally retained stream is assumed
            // to terminate merely because a loop used break.
            let stream = AsyncStream<Int>.task { yield in
                defer { operationReturned.open() }
                await withTaskCancellationHandler {
                    yield(19)
                    await release.waitIgnoringCancellation()
                    producerContext.record(Task.isCancelled)
                } onCancel: {
                    cancellationDelivered.open()
                }
            }
            var first: Int?
            for await element in stream {
                first = element
                break
            }
            return first
        }
        let result = await consumer.result()
        let delivered = await observed(cancellationDelivered)
        release.open()
        let returned = await observed(operationReturned)

        #expect(result.value == 19)
        #expect(!result.timedOut)
        #expect(delivered)
        #expect(returned)
        #expect(producerContext.value == true)
    }

    @Test
    func cancellingOneTaskStreamPreservesTheIndependentFiniteStream() async {
        let firstRelease = StreamSignal()
        let firstReceived = StreamSignal()
        let firstCancelled = StreamSignal()
        let firstReturned = StreamSignal()
        let secondRelease = StreamSignal()
        let secondEntered = StreamSignal()
        let secondReturned = StreamSignal()
        let first = AsyncStream<Int>.task { yield in
            defer { firstReturned.open() }
            await withTaskCancellationHandler {
                yield(1)
                await firstRelease.waitIgnoringCancellation()
            } onCancel: {
                firstCancelled.open()
            }
        }
        let second = AsyncStream<Int>.task { yield in
            defer { secondReturned.open() }
            yield(20)
            secondEntered.open()
            await secondRelease.waitIgnoringCancellation()
            yield(21)
        }
        let cancelled = StreamCollection(first) { _ in firstReceived.open() }
        let survivor = StreamCollection(second)
        let firstReady = await observed(firstReceived)
        let secondReady = await observed(secondEntered)
        cancelled.cancel()
        let delivered = await observed(firstCancelled)
        firstRelease.open()
        secondRelease.open()
        let cancelledResult = await cancelled.result()
        let survivorResult = await survivor.result()
        let firstDrained = await observed(firstReturned)
        let secondDrained = await observed(secondReturned)

        #expect(firstReady && secondReady && delivered)
        #expect(cancelledResult.value.elements == [1])
        #expect(cancelledResult.value.wasCancelled)
        #expect(!cancelledResult.timedOut)
        #expect(survivorResult.value.elements == [20, 21])
        #expect(!survivorResult.value.wasCancelled)
        #expect(!survivorResult.timedOut)
        #expect(firstDrained && secondDrained)
    }

    @Test @MainActor
    func finiteOperationKeepsItsOriginalInheritedActorContext() async {
        let originalActor = MainActorValues()
        let stream = AsyncStream<Int>.task { yield in
            originalActor.append(31)
            yield(originalActor.last)
            originalActor.append(32)
            yield(originalActor.last)
        }
        let result = await StreamCollection(stream).result()

        #expect(originalActor.values == [31, 32])
        #expect(result.value.elements == [31, 32])
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }

    @Test @MainActor
    func completedOperationReleasesItsCaptureWhileTheStreamIsRetained() async {
        let released = StreamSignal()
        let entered = StreamSignal()
        let release = StreamSignal()
        let captured = makeCapturedStream(released: released, entered: entered, release: release)
        let observation = StreamCollection(captured.stream)
        let enteredInTime = await observed(entered)
        let captureWasHeld = captured.reference.value != nil
        release.open()
        let result = await observation.result()
        let captureReleased = await observed(released)
        #expect(enteredInTime && captureWasHeld)
        // The tuple deliberately still owns the original stream here. The
        // probe is only a capture of the producer operation, not a fake task.
        withExtendedLifetime(captured.stream) {
            #expect(captured.reference.value == nil)
            #expect(captureReleased)
        }
        #expect(result.value.elements == [41])
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }

    @Test
    func originalConvertDataFinishesAfterFiniteInputAndSkipsNilValues() async {
        let input = AsyncStream<Int>.makeStream()
        for value in 0..<4 { input.continuation.yield(value) }
        input.continuation.finish()
        let values = ConversionValues(["first", nil, "e\u{301}", "אָב"])
        let stream = AsyncStream<String>.convertData(input.stream) {
            await values.next()
        }
        let result = await StreamCollection(stream).result()

        #expect(result.value.elements.map { Array($0.utf8) } == ["first", "e\u{301}", "אָב"].map { Array($0.utf8) })
        #expect(await values.callCount == 4)
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }

    @Test
    func originalConvertDataFinishesEmptyInputWithoutCallingItsTransform() async {
        let input = AsyncStream<Int>.makeStream()
        input.continuation.finish()
        let values = ConversionValues(["unexpected"])
        let stream = AsyncStream<String>.convertData(input.stream) {
            await values.next()
        }
        let result = await StreamCollection(stream).result()

        #expect(result.value.elements.isEmpty)
        #expect(await values.callCount == 0)
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }
    @Test
    func originalConvertDataFinishesWhenItsOriginalTypeEraserConsumesAnInputError() async {
        let input = AsyncThrowingStream<Int, Error>.makeStream()
        input.continuation.yield(1)
        input.continuation.yield(2)
        input.continuation.finish(throwing: OriginalInputFailure.expected)
        let values = ConversionValues(["before error", "second"])
        let stream = AsyncStream<String>.convertData(input.stream) {
            await values.next()
        }
        let result = await StreamCollection(stream).result()

        // AnyAsyncSequence originally uses try? for next(); the error ends
        // that original input. This fix does not add error propagation.
        #expect(result.value.elements == ["before error", "second"])
        #expect(await values.callCount == 2)
        #expect(!result.timedOut)
        #expect(!result.value.wasCancelled)
    }

    @Test
    func rapidFiniteProducersKeepTheirIndependentBufferedCompletion() async {
        let streams = (0..<32).map { index in
            AsyncStream<Int>.task { yield in
                if index.isMultiple(of: 2) { return }
                yield(index)
                yield(index)
                yield(index + 1)
            }
        }
        await withTaskGroup(of: (Int, ObservedResult<CollectedElements<Int>>).self) { group in
            for (index, stream) in streams.enumerated() {
                group.addTask { (index, await StreamCollection(stream).result()) }
            }
            var completed = 0
            for await (index, result) in group {
                let expected = index.isMultiple(of: 2) ? [] : [index, index, index + 1]
                #expect(result.value.elements == expected)
                #expect(!result.timedOut)
                #expect(!result.value.wasCancelled)
                completed += 1
            }
            #expect(completed == 32)
        }
    }

}

private enum OriginalInputFailure: Error { case expected }

private struct ObservedResult<Value: Sendable>: Sendable {
    let value: Value
    let timedOut: Bool
}

private struct CollectedElements<Element: Sendable>: Sendable {
    let elements: [Element]
    let wasCancelled: Bool
}

/// Every task created by this helper has its actual Task.value awaited.
/// Cancellation is cleanup after the deadline, never evidence of natural end.
private final class BoundedTask<Value: Sendable>: Sendable {
    private let task: Task<Value, Never>
    private let watchdog: Task<Void, Never>
    private let completion: CompletionRace

    init(_ operation: @escaping @Sendable () async -> Value) {
        let completion = CompletionRace()
        let task = Task {
            let result = await operation()
            completion.complete()
            return result
        }
        self.completion = completion
        self.task = task
        self.watchdog = Task {
            do { try await Task.sleep(for: .seconds(2)) }
            catch { return }
            if completion.expire() { task.cancel() }
        }
    }

    var hasCompleted: Bool { completion.hasCompleted }

    func cancel() { task.cancel() }

    func result() async -> ObservedResult<Value> {
        let value = await task.value
        watchdog.cancel()
        await watchdog.value
        return ObservedResult(value: value, timedOut: completion.didExpire)
    }
}

private final class StreamCollection<Element: Sendable>: Sendable {
    private let observation: BoundedTask<CollectedElements<Element>>

    init(_ stream: AsyncStream<Element>, received: @escaping @Sendable (Element) -> Void = { _ in }) {
        observation = BoundedTask {
            var elements: [Element] = []
            for await element in stream {
                elements.append(element)
                received(element)
            }
            return CollectedElements(elements: elements, wasCancelled: Task.isCancelled)
        }
    }

    var hasCompleted: Bool { observation.hasCompleted }

    func cancel() { observation.cancel() }

    func result() async -> ObservedResult<CollectedElements<Element>> {
        await observation.result()
    }
}

private final class CompletionRace: @unchecked Sendable {
    private let lock = NSLock()
    private var completed = false
    private var expired = false

    func complete() {
        lock.lock()
        completed = true
        lock.unlock()
    }

    func expire() -> Bool {
        lock.lock()
        defer { lock.unlock() }
        guard !completed else { return false }
        expired = true
        return true
    }

    var hasCompleted: Bool {
        lock.lock()
        defer { lock.unlock() }
        return completed
    }

    var didExpire: Bool {
        lock.lock()
        defer { lock.unlock() }
        return expired
    }
}

/// A test boundary only: ordinary waits are cancellation-aware. The separate
/// ignoring-cancellation wait models a producer suspended in an uncooperative
/// dependency; each such gate is explicitly opened before the test returns.
private final class StreamSignal: @unchecked Sendable {
    private let lock = NSLock()
    private var opened = false
    private var waiters: [UUID: CheckedContinuation<Bool, Never>] = [:]

    func open() {
        lock.lock()
        opened = true
        let pending = Array(waiters.values)
        waiters.removeAll()
        lock.unlock()
        for continuation in pending { continuation.resume(returning: true) }
    }

    func wait() async -> Bool {
        let id = UUID()
        return await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                register(id, continuation, checkCancellation: true)
            }
        } onCancel: {
            self.cancel(id)
        }
    }

    func waitIgnoringCancellation() async {
        _ = await withCheckedContinuation { continuation in
            register(UUID(), continuation, checkCancellation: false)
        }
    }

    private func register(_ id: UUID, _ continuation: CheckedContinuation<Bool, Never>, checkCancellation: Bool) {
        lock.lock()
        // Read cancellation under the same lock as registration: onCancel may
        // run before registration and must not leave an orphaned waiter.
        let cancelled = checkCancellation && Task.isCancelled
        if opened || cancelled {
            let result = opened && !cancelled
            lock.unlock()
            continuation.resume(returning: result)
        } else {
            waiters[id] = continuation
            lock.unlock()
        }
    }

    private func cancel(_ id: UUID) {
        lock.lock()
        let continuation = waiters.removeValue(forKey: id)
        lock.unlock()
        continuation?.resume(returning: false)
    }
}

private func observed(_ signal: StreamSignal) async -> Bool {
    let waiter = BoundedTask { await signal.wait() }
    let result = await waiter.result()
    return result.value && !result.timedOut
}

private final class CancellationSnapshot: @unchecked Sendable {
    private let lock = NSLock()
    private var stored: Bool?

    func record(_ value: Bool) {
        lock.lock()
        stored = value
        lock.unlock()
    }

    var value: Bool? {
        lock.lock()
        defer { lock.unlock() }
        return stored
    }
}

@MainActor
private final class MainActorValues {
    private(set) var values: [Int] = []
    var last: Int { values.last ?? -1 }
    func append(_ value: Int) { values.append(value) }
}

private final class OperationCapture: Sendable {
    private let released: StreamSignal
    init(released: StreamSignal) { self.released = released }
    deinit { released.open() }
}

@MainActor
private final class WeakOperationCapture {
    weak var value: OperationCapture?
    init(_ value: OperationCapture) { self.value = value }
}

@MainActor
private func makeCapturedStream(released: StreamSignal, entered: StreamSignal, release: StreamSignal) -> (stream: AsyncStream<Int>, reference: WeakOperationCapture) {
    let capture = OperationCapture(released: released)
    let reference = WeakOperationCapture(capture)
    let stream = AsyncStream<Int>.task { [capture] yield in
        yield(41)
        entered.open()
        await release.waitIgnoringCancellation()
        withExtendedLifetime(capture) {}
    }
    return (stream, reference)
}

private actor ConversionValues {
    private let values: [String?]
    private(set) var callCount = 0

    init(_ values: [String?]) { self.values = values }

    func next() -> String? {
        let index = callCount
        callCount += 1
        guard values.indices.contains(index) else { return nil }
        return values[index]
    }
}
