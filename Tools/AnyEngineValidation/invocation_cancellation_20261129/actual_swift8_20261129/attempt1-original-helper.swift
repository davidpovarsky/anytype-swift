import Foundation

/// Cancels the awaiting caller without pretending that already-admitted work
/// has stopped. The operation must cooperate with cancellation after admission.
public func withUncancellableHandler<T: Sendable>(
    operation: @escaping @Sendable () async throws -> T
) async throws -> T {
    let box = UncancellableResumeBox<T>()

    return try await withTaskCancellationHandler {
        try await withCheckedThrowingContinuation { (cont: CheckedContinuation<T, Error>) in
            guard box.setContinuation(cont) else { return }

            let task = Task<Void, Never> {
                guard box.beginOperation() else { return }
                do {
                    let value = try await operation()
                    box.resume(returning: value)
                } catch {
                    box.resume(throwing: error)
                }
            }
            box.setTask(task)
        }
    } onCancel: {
        box.cancelAndFail()
    }
}

/// Internal so the registration races can be exercised without timing sleeps.
/// All state belongs to this lock; cancellation and continuation callbacks run
/// only after it is released.
final class UncancellableResumeBox<T: Sendable>: @unchecked Sendable {
    private let lock = NSLock()
    private var cont: CheckedContinuation<T, Error>?
    private var task: Task<Void, Never>?
    private var cancelled = false
    private var completed = false
    private var operationStarted = false

    @discardableResult
    func setContinuation(_ c: CheckedContinuation<T, Error>) -> Bool {
        lock.lock()
        let accepted = !completed && !cancelled
        if accepted {
            precondition(cont == nil, "The continuation is installed once")
            cont = c
        }
        lock.unlock()

        if !accepted {
            c.resume(throwing: CancellationError())
        }
        return accepted
    }

    /// This is the admission point. Cancellation after it is cooperative.
    func beginOperation() -> Bool {
        lock.lock()
        let admitted = cont != nil && !completed && !cancelled && !operationStarted
        if admitted {
            operationStarted = true
        }
        lock.unlock()
        return admitted
    }

    func setTask(_ t: Task<Void, Never>) {
        lock.lock()
        let shouldCancel = cancelled
        if !completed {
            task = t
        }
        lock.unlock()

        if shouldCancel {
            t.cancel()
        }
    }

    @discardableResult
    func resume(returning value: T) -> Bool {
        guard let c = takeContinuation() else { return false }
        c.resume(returning: value)
        return true
    }

    @discardableResult
    func resume(throwing error: Error) -> Bool {
        guard let c = takeContinuation() else { return false }
        c.resume(throwing: error)
        return true
    }

    private func takeContinuation() -> CheckedContinuation<T, Error>? {
        lock.lock()
        guard !completed, let c = cont else {
            lock.unlock()
            return nil
        }
        completed = true
        cont = nil
        task = nil
        lock.unlock()
        return c
    }

    @discardableResult
    func cancelAndFail() -> Bool {
        lock.lock()
        guard !completed else {
            lock.unlock()
            return false
        }
        cancelled = true
        completed = true
        let c = cont
        let t = task
        cont = nil
        task = nil
        lock.unlock()

        t?.cancel()
        c?.resume(throwing: CancellationError())
        return true
    }
}
