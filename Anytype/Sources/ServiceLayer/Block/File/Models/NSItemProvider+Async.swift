import Foundation

extension NSItemProvider {
    
    private enum LoadFileRepresentationError: Error {
        case undefined
    }
    
    func loadFileRepresentation(forTypeIdentifier typeIdentifier: String, directory: URL) async throws -> URL {
        let request = LoadFileRepresentationRequest()
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { continuation in
                guard request.install(continuation) else { return }
                let progress = loadFileRepresentation(forTypeIdentifier: typeIdentifier) { url, error in
                    guard request.isPending else { return }
                    if let error = error {
                        request.complete(.failure(error))
                    } else if let url = url {
                        let fileManager = FileManager.default
                        let importDirectory = directory.appendingPathComponent(UUID().uuidString, isDirectory: true)
                        var createdImportDirectory = false
                        do {
                            try fileManager.createDirectory(at: directory, withIntermediateDirectories: true)
                            // A new directory owns this import without replacing an
                            // earlier provider's same-name unpublished attachment.
                            try fileManager.createDirectory(at: importDirectory, withIntermediateDirectories: false)
                            createdImportDirectory = true
                            let destination = importDirectory.appendingPathComponent(url.lastPathComponent, isDirectory: false)
                            // Foundation removes its temporary URL when this callback
                            // returns, so complete the original copy inside it.
                            try fileManager.copyItem(at: url, to: destination)
                            if !request.complete(.success(destination)) {
                                // Cancellation may settle while the actual copy runs.
                                // Only this unpublished, newly owned directory is ours.
                                try? fileManager.removeItem(at: importDirectory)
                            }
                        } catch {
                            if createdImportDirectory {
                                try? fileManager.removeItem(at: importDirectory)
                            }
                            request.complete(.failure(error))
                        }
                    } else {
                        request.complete(.failure(LoadFileRepresentationError.undefined))
                    }
                }
                request.install(progress)
            }
        } onCancel: {
            request.cancel()
        }
    }

    /// Synchronizes only the continuation/Progress lifetime. Native callbacks,
    /// file I/O, continuation resumption and Progress.cancel run outside the lock.
    private final class LoadFileRepresentationRequest: @unchecked Sendable {
        private enum State {
            case pending
            case cancelled
            case completed
        }

        private let lock = NSLock()
        private var state = State.pending
        private var continuation: CheckedContinuation<URL, any Error>?
        private var progress: Progress?

        var isPending: Bool {
            lock.lock()
            defer { lock.unlock() }
            return state == .pending
        }

        func install(_ continuation: CheckedContinuation<URL, any Error>) -> Bool {
            lock.lock()
            if state == .cancelled {
                lock.unlock()
                continuation.resume(throwing: CancellationError())
                return false
            }
            self.continuation = continuation
            lock.unlock()
            return true
        }

        func install(_ progress: Progress) {
            lock.lock()
            let shouldCancel = state == .cancelled
            if state == .pending { self.progress = progress }
            lock.unlock()
            // The native call can return its Progress after cancellation or a
            // synchronous callback; never lose cancellation during registration.
            if shouldCancel { progress.cancel() }
        }

        @discardableResult
        func complete(_ result: Result<URL, any Error>) -> Bool {
            lock.lock()
            guard state == .pending, let continuation else {
                lock.unlock()
                return false
            }
            state = .completed
            self.continuation = nil
            progress = nil
            lock.unlock()
            continuation.resume(with: result)
            return true
        }

        func cancel() {
            lock.lock()
            guard state == .pending else {
                lock.unlock()
                return
            }
            state = .cancelled
            let continuation = continuation
            let progress = progress
            self.continuation = nil
            self.progress = nil
            lock.unlock()
            continuation?.resume(throwing: CancellationError())
            progress?.cancel()
        }
    }
}
