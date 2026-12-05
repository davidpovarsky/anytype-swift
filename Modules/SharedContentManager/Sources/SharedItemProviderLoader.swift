import Foundation
import AnytypeCore

/// Original loadItem returns Void: cancellation settles this await without
/// inventing a Progress handle or changing the native coercion API.
enum SharedItemProviderLoader {
    typealias Item = SafeSendable<(any NSSecureCoding)?>

    static func loadItem(from provider: SafeNSItemProvider, forTypeIdentifier identifier: String) async throws -> Item {
        try Task.checkCancellation()
        let pending = Pending()
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { continuation in
                guard pending.install(continuation) else { return }
                guard !Task.isCancelled else { pending.cancel(); return }
                provider.value.loadItem(forTypeIdentifier: identifier, options: nil) { item, error in
                    if let error { pending.finish(.failure(error)) }
                    else { pending.finish(.success(SafeSendable(value: item))) }
                }
            }
        } onCancel: {
            pending.cancel()
        }
    }

    private final class Pending: @unchecked Sendable {
        private let lock = NSLock()
        private var continuation: CheckedContinuation<Item, Error>?
        private var finished = false

        func install(_ continuation: CheckedContinuation<Item, Error>) -> Bool {
            lock.lock()
            if finished {
                lock.unlock()
                continuation.resume(throwing: CancellationError())
                return false
            }
            self.continuation = continuation
            lock.unlock()
            return true
        }

        func cancel() { finish(.failure(CancellationError())) }

        func finish(_ result: Result<Item, Error>) {
            lock.lock()
            guard !finished else { lock.unlock(); return }
            finished = true
            let continuation = self.continuation
            self.continuation = nil
            lock.unlock()
            // The terminal transition precedes resumption; callbacks after
            // cancellation cannot resume again or retain the waiting task.
            continuation?.resume(with: result)
        }
    }
}
