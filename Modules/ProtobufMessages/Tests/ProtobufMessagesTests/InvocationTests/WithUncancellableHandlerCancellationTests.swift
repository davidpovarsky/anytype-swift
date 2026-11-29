import Foundation
import Dispatch

#if INVOCATION_CANCELLATION_STANDALONE
#if canImport(Glibc)
import Glibc
#else
import Darwin
#endif
#else
import Testing
@testable import ProtobufMessages
#endif

private enum CancellationSentinelError: Error {
    case expected
}

private enum CancellationOutcome: Equatable, Sendable {
    case value(Int)
    case cancelled
    case expectedError
    case unexpectedError(String)
}

private struct CancellationCheckFailure: Error, CustomStringConvertible {
    let description: String
}

private func cancellationCheck(_ condition: Bool, _ message: String) throws {
    guard condition else { throw CancellationCheckFailure(description: message) }
}

private func cancellationOutcome(
    _ body: @Sendable () async throws -> Int
) async -> CancellationOutcome {
    do {
        return .value(try await body())
    } catch is CancellationError {
        return .cancelled
    } catch CancellationSentinelError.expected {
        return .expectedError
    } catch {
        return .unexpectedError(String(reflecting: error))
    }
}

private final class CancellationLocked<Value: Sendable>: @unchecked Sendable {
    private let lock = NSLock()
    private var value: Value

    init(_ value: Value) {
        self.value = value
    }

    func update<Result>(_ body: (inout Value) -> Result) -> Result {
        lock.lock()
        defer { lock.unlock() }
        return body(&value)
    }

    func read() -> Value {
        lock.lock()
        defer { lock.unlock() }
        return value
    }
}

/// Every wait has a finite deadline. No sleep, spin, native RPC, or account is used.
private final class CancellationGate: @unchecked Sendable {
    private let semaphore = DispatchSemaphore(value: 0)

    func open() {
        semaphore.signal()
    }

    func wait() -> Bool {
        semaphore.wait(timeout: .now() + .seconds(5)) == .success
    }
}

/// A one-waiter test barrier that suspends the async caller instead of
/// blocking a cooperative executor thread. Its independent Dispatch deadline
/// remains five seconds. Task cancellation does not open the barrier: the
/// admitted worker must still observe an explicit release and then be joined.
private final class CancellationAsyncGate: @unchecked Sendable {
    private let lock = NSLock()
    private var outcome: Bool?
    private var waiter: CheckedContinuation<Bool, Never>?
    private var timeout: DispatchWorkItem?

    func open() {
        resolve(true)
    }

    func wait() async -> Bool {
        await withCheckedContinuation { continuation in
            let deadline = DispatchWorkItem { [self] in
                resolve(false)
            }
            lock.lock()
            if let outcome {
                lock.unlock()
                continuation.resume(returning: outcome)
                return
            }
            precondition(waiter == nil, "A test barrier has exactly one waiter")
            waiter = continuation
            timeout = deadline
            lock.unlock()
            DispatchQueue.global().asyncAfter(deadline: .now() + .seconds(5), execute: deadline)
        }
    }

    private func resolve(_ value: Bool) {
        lock.lock()
        guard outcome == nil else {
            lock.unlock()
            return
        }
        outcome = value
        let continuation = waiter
        let deadline = timeout
        waiter = nil
        timeout = nil
        lock.unlock()
        deadline?.cancel()
        continuation?.resume(returning: value)
    }
}

private enum InvocationCancellationCases {
    static func alreadyCancelledCallerDoesNotStartOperation() async throws {
        let calls = CancellationLocked(0)
        let caller = Task.detached {
            withUnsafeCurrentTask { $0?.cancel() }
            return await cancellationOutcome {
                try await withUncancellableHandler {
                    calls.update { $0 += 1 }
                    return 11
                }
            }
        }

        let result = await caller.value
        try cancellationCheck(result == .cancelled, "An already-cancelled caller must fail with CancellationError")
        try cancellationCheck(calls.read() == 0, "Cancellation before handler registration must not admit the operation")
    }

    static func cancellationBeforeContinuationInstallationIsRemembered() async throws {
        let box = UncancellableResumeBox<Int>()
        let cancellationWon = box.cancelAndFail()
        let accepted = CancellationLocked(true)
        let result = await cancellationOutcome {
            try await withCheckedThrowingContinuation { continuation in
                let installed = box.setContinuation(continuation)
                accepted.update { $0 = installed }
                // A finite fallback makes a lost-cancellation regression return
                // the wrong value instead of using an infinite fake operation.
                if installed {
                    box.resume(returning: 12)
                }
            }
        }

        try cancellationCheck(cancellationWon, "The first cancellation must own the terminal transition")
        try cancellationCheck(!accepted.read(), "A continuation installed after cancellation must be refused")
        try cancellationCheck(result == .cancelled, "Late continuation installation must receive cancellation")
        try cancellationCheck(!box.beginOperation(), "Cancelled state must refuse operation admission")
        try cancellationCheck(!box.resume(returning: 13), "Late success must not resume again")
        try cancellationCheck(!box.cancelAndFail(), "Repeated cancellation must not resume again")
    }

    static func cancellationBetweenContinuationAndTaskInstallationIsRemembered() async throws {
        let box = UncancellableResumeBox<Int>()
        let release = CancellationGate()
        let observation = CancellationLocked((released: false, cancelled: false, admitted: false))
        let worker = Task.detached { () -> Void in
            let released = release.wait()
            let cancelled = Task.isCancelled
            let admitted = box.beginOperation()
            observation.update { $0 = (released, cancelled, admitted) }
            if admitted {
                box.resume(returning: 14)
            }
        }
        let installed = CancellationLocked(false)
        let cancelled = CancellationLocked(false)
        let result = await cancellationOutcome {
            try await withCheckedThrowingContinuation { continuation in
                installed.update { $0 = box.setContinuation(continuation) }
                cancelled.update { $0 = box.cancelAndFail() }
                box.setTask(worker)
                release.open()
            }
        }
        await worker.value
        let observed = observation.read()

        try cancellationCheck(installed.read(), "The continuation must be installed before this cancellation")
        try cancellationCheck(cancelled.read(), "Cancellation between registrations must win")
        try cancellationCheck(result == .cancelled, "The caller must receive cancellation")
        try cancellationCheck(observed.released, "The bounded worker gate must be released")
        try cancellationCheck(observed.cancelled, "A task installed after cancellation must itself be cancelled")
        try cancellationCheck(!observed.admitted, "That late task must not admit the operation")
        try cancellationCheck(!box.resume(throwing: CancellationSentinelError.expected), "Late failure must not resume again")
    }

    static func admittedOperationIsCancelledCooperatively() async throws {
        let box = UncancellableResumeBox<Int>()
        let launch = CancellationAsyncGate()
        let entered = CancellationAsyncGate()
        let release = CancellationAsyncGate()
        let observation = CancellationLocked((launched: false, admitted: false, released: false, cancelled: false, completed: false))
        let worker = Task.detached { () -> Void in
            let launched = await launch.wait()
            let admitted = box.beginOperation()
            observation.update {
                $0.launched = launched
                $0.admitted = admitted
            }
            entered.open()
            if admitted {
                let released = await release.wait()
                let cancelled = Task.isCancelled
                let completed = box.resume(returning: 15)
                observation.update {
                    $0.released = released
                    $0.cancelled = cancelled
                    $0.completed = completed
                }
            }
        }
        let installed = CancellationLocked(false)
        let caller = Task.detached {
            await cancellationOutcome {
                try await withCheckedThrowingContinuation { continuation in
                    installed.update { $0 = box.setContinuation(continuation) }
                    box.setTask(worker)
                    launch.open()
                }
            }
        }
        let reachedAdmission = await entered.wait()
        let cancellationWon = box.cancelAndFail()
        let result = await caller.value
        // Already-admitted work is explicitly released and joined. A cancelled
        // caller is never treated as proof that its operation has stopped.
        release.open()
        await worker.value
        let observed = observation.read()

        try cancellationCheck(installed.read(), "The caller continuation must be installed")
        try cancellationCheck(reachedAdmission && observed.launched && observed.admitted, "The operation must actually reach admission")
        try cancellationCheck(cancellationWon && result == .cancelled, "Cancellation must complete the waiting caller")
        try cancellationCheck(observed.released && observed.cancelled, "The admitted worker must observe cancellation and finish within its gate")
        try cancellationCheck(!observed.completed, "The worker's later success must not complete the caller twice")
        try cancellationCheck(!box.beginOperation(), "The same box must never admit another operation")
    }

    static func successBeforeLateCancellationWins() async throws {
        let box = UncancellableResumeBox<Int>()
        let outcomes = CancellationLocked((success: false, cancellation: true, lateFailure: true))
        let result = await cancellationOutcome {
            try await withCheckedThrowingContinuation { continuation in
                _ = box.setContinuation(continuation)
                let success = box.resume(returning: 16)
                let cancellation = box.cancelAndFail()
                let lateFailure = box.resume(throwing: CancellationSentinelError.expected)
                outcomes.update { $0 = (success, cancellation, lateFailure) }
            }
        }
        let observed = outcomes.read()

        try cancellationCheck(result == .value(16), "Success that wins the lock must remain the caller's result")
        try cancellationCheck(observed.success && !observed.cancellation && !observed.lateFailure, "Only the first success may complete the caller")
    }

    static func failureBeforeLateCancellationWins() async throws {
        let box = UncancellableResumeBox<Int>()
        let outcomes = CancellationLocked((failure: false, cancellation: true, lateSuccess: true))
        let result = await cancellationOutcome {
            try await withCheckedThrowingContinuation { continuation in
                _ = box.setContinuation(continuation)
                let failure = box.resume(throwing: CancellationSentinelError.expected)
                let cancellation = box.cancelAndFail()
                let lateSuccess = box.resume(returning: 17)
                outcomes.update { $0 = (failure, cancellation, lateSuccess) }
            }
        }
        let observed = outcomes.read()

        try cancellationCheck(result == .expectedError, "An original error that wins the lock must remain the caller's error")
        try cancellationCheck(observed.failure && !observed.cancellation && !observed.lateSuccess, "Only the first failure may complete the caller")
    }

    static func concurrentCompletionAndCancellationResumeExactlyOnce() async throws {
        for iteration in 0..<8 {
            let box = UncancellableResumeBox<Int>()
            let ready = CancellationGate()
            let start = CancellationGate()
            let done = DispatchGroup()
            let wins = CancellationLocked((completion: 0, cancellation: 0, gateTimeouts: 0))
            let result = await cancellationOutcome {
                try await withCheckedThrowingContinuation { continuation in
                    _ = box.setContinuation(continuation)
                    done.enter()
                    DispatchQueue.global().async {
                        ready.open()
                        if !start.wait() {
                            wins.update { $0.gateTimeouts += 1 }
                        }
                        if box.resume(returning: iteration) {
                            wins.update { $0.completion += 1 }
                        }
                        done.leave()
                    }
                    done.enter()
                    DispatchQueue.global().async {
                        ready.open()
                        if !start.wait() {
                            wins.update { $0.gateTimeouts += 1 }
                        }
                        if box.cancelAndFail() {
                            wins.update { $0.cancellation += 1 }
                        }
                        done.leave()
                    }
                    if !ready.wait() {
                        wins.update { $0.gateTimeouts += 1 }
                    }
                    if !ready.wait() {
                        wins.update { $0.gateTimeouts += 1 }
                    }
                    start.open()
                    start.open()
                }
            }
            let joined = done.wait(timeout: .now() + .seconds(5)) == .success
            let observed = wins.read()

            try cancellationCheck(joined && observed.gateTimeouts == 0, "Both concurrent contenders must join without a gate timeout")
            try cancellationCheck(observed.completion + observed.cancellation == 1, "Exactly one terminal transition must win")
            let winnerMatches = observed.completion == 1 ? result == .value(iteration) : result == .cancelled
            try cancellationCheck(winnerMatches, "The caller's result must match the winning terminal transition")
            try cancellationCheck(!box.resume(returning: -1) && !box.cancelAndFail(), "Every later terminal attempt must be inert")
        }
    }

    static func publicSuccessAndOriginalErrorArePreserved() async throws {
        let calls = CancellationLocked(0)
        let success = await cancellationOutcome {
            try await withUncancellableHandler {
                calls.update { $0 += 1 }
                return 18
            }
        }
        let failure = await cancellationOutcome {
            try await withUncancellableHandler {
                calls.update { $0 += 1 }
                throw CancellationSentinelError.expected
            }
        }

        try cancellationCheck(success == .value(18), "The public helper must preserve success")
        try cancellationCheck(failure == .expectedError, "The public helper must preserve the original error")
        try cancellationCheck(calls.read() == 2, "Each noncancelled operation must be admitted exactly once")
    }
}

#if INVOCATION_CANCELLATION_STANDALONE
@main
private enum InvocationCancellationRegressionRunner {
    static func main() async {
        let cases: [(String, @Sendable () async throws -> Void)] = [
            ("alreadyCancelledCallerDoesNotStartOperation", InvocationCancellationCases.alreadyCancelledCallerDoesNotStartOperation),
            ("cancellationBeforeContinuationInstallationIsRemembered", InvocationCancellationCases.cancellationBeforeContinuationInstallationIsRemembered),
            ("cancellationBetweenContinuationAndTaskInstallationIsRemembered", InvocationCancellationCases.cancellationBetweenContinuationAndTaskInstallationIsRemembered),
            ("admittedOperationIsCancelledCooperatively", InvocationCancellationCases.admittedOperationIsCancelledCooperatively),
            ("successBeforeLateCancellationWins", InvocationCancellationCases.successBeforeLateCancellationWins),
            ("failureBeforeLateCancellationWins", InvocationCancellationCases.failureBeforeLateCancellationWins),
            ("concurrentCompletionAndCancellationResumeExactlyOnce", InvocationCancellationCases.concurrentCompletionAndCancellationResumeExactlyOnce),
            ("publicSuccessAndOriginalErrorArePreserved", InvocationCancellationCases.publicSuccessAndOriginalErrorArePreserved)
        ]
        var rows: [[String: String]] = []
        var failures = 0
        for (name, run) in cases {
            do {
                try await run()
                rows.append(["name": name, "status": "PASS"])
            } catch {
                failures += 1
                rows.append(["name": name, "status": "FAIL", "error": String(describing: error)])
            }
        }
        let result: [String: Any] = [
            "schema": "pinkha-invocation-cancellation-regression-v1",
            "status": failures == 0 ? "PASS_EXACT_HELPER_EIGHT_CONTROLS" : "FAIL",
            "controls": rows,
            "controlCount": cases.count,
            "failureCount": failures,
            "concurrentIterations": 8,
            "nativeRPCs": 0,
            "accountReadsOrWrites": 0,
            "fullApplicationAcceptance": false
        ]
        do {
            let data = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
            FileHandle.standardOutput.write(data)
            FileHandle.standardOutput.write(Data([10]))
        } catch {
            FileHandle.standardError.write(Data("Could not encode cancellation regression result\n".utf8))
            exit(2)
        }
        if failures != 0 {
            exit(1)
        }
    }
}
#else
@Suite(.serialized)
struct WithUncancellableHandlerCancellationTests {
    @Test func alreadyCancelledCallerDoesNotStartOperation() async throws {
        try await InvocationCancellationCases.alreadyCancelledCallerDoesNotStartOperation()
    }

    @Test func cancellationBeforeContinuationInstallationIsRemembered() async throws {
        try await InvocationCancellationCases.cancellationBeforeContinuationInstallationIsRemembered()
    }

    @Test func cancellationBetweenContinuationAndTaskInstallationIsRemembered() async throws {
        try await InvocationCancellationCases.cancellationBetweenContinuationAndTaskInstallationIsRemembered()
    }

    @Test func admittedOperationIsCancelledCooperatively() async throws {
        try await InvocationCancellationCases.admittedOperationIsCancelledCooperatively()
    }

    @Test func successBeforeLateCancellationWins() async throws {
        try await InvocationCancellationCases.successBeforeLateCancellationWins()
    }

    @Test func failureBeforeLateCancellationWins() async throws {
        try await InvocationCancellationCases.failureBeforeLateCancellationWins()
    }

    @Test func concurrentCompletionAndCancellationResumeExactlyOnce() async throws {
        try await InvocationCancellationCases.concurrentCompletionAndCancellationResumeExactlyOnce()
    }

    @Test func publicSuccessAndOriginalErrorArePreserved() async throws {
        try await InvocationCancellationCases.publicSuccessAndOriginalErrorArePreserved()
    }
}
#endif
