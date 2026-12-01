import Foundation
import PinkhaAnyEngine

extension UnifiedDocumentSnapshot {
    /// Stable refresh identity over the observed native block revision and full
    /// metadata projection. This is a UI observation token, never a native CAS.
    public func observationRevision() throws -> String {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        var bytes = Data(native.revision.utf8)
        bytes.append(0)
        bytes.append(try encoder.encode(nativeObject))
        return AnyContentDigest.sha256(bytes)
    }
}

extension ManagedDocumentsAdapter {
    /// Observes up to eight documents within the caller's task and borrowed
    /// owner lifetime. Each native read and change callback is awaited; this
    /// method creates no worker task that can outlive its return.
    ///
    /// The initial event and later changes are polling observations, never
    /// operation acknowledgements or proof of remote convergence. Cancellation,
    /// scope/ACL/run failure, or a callback error ends observation by throwing.
    /// A host must cancel and await this operation before releasing its owner.
    /// An already-running native read or callback is awaited even if that
    /// operation does not cooperate with cancellation immediately.
    public func observe(
        documents: [UnifiedDocumentReference],
        pollingInterval: Duration = .seconds(2),
        onChange: @escaping @Sendable (UnifiedDocumentChange) async throws -> Void
    ) async throws {
        try requireObservationInput(documents, pollingInterval: pollingInterval)
        var observed: [UnifiedDocumentReference: String] = [:]
        while true {
            try Task.checkCancellation()
            for document in documents {
                try Task.checkCancellation()
                let snapshot = try await read(document)
                try Task.checkCancellation()
                let revision = try snapshot.observationRevision()
                if observed[document] != revision {
                    let change = UnifiedDocumentChange(document: document,
                        nativeVersion: snapshot.nativeVersion, operationID: nil,
                        origin: .nativeProvider, acknowledgementStrength: .nativeReadbackVerified,
                        observationRevision: revision)
                    try Task.checkCancellation()
                    try await onChange(change)
                    try Task.checkCancellation()
                    observed[document] = revision
                }
            }
            try Task.checkCancellation()
            try await Task.sleep(for: pollingInterval)
        }
    }

    /// Observes up to eight active documents through the original authenticated
    /// native read. The first event is an initial observation; later events are
    /// emitted only when its content or metadata observation changes.
    ///
    /// This is explicit polling, not server push or proof of remote convergence.
    /// Scope/ACL/run failure ends the stream. The host reacquires its owner and
    /// starts another stream after reconnect; no identity is silently replaced.
    /// Stream termination cancels its worker. Hosts that must await complete
    /// owner drainage use `observe(documents:pollingInterval:onChange:)` instead.
    public func watch(_ documents: [UnifiedDocumentReference],
                      pollingInterval: Duration = .seconds(2)) throws
        -> AsyncThrowingStream<UnifiedDocumentChange, any Error> {
        try requireObservationInput(documents, pollingInterval: pollingInterval)
        return AsyncThrowingStream(bufferingPolicy: .bufferingNewest(32)) { continuation in
            let task = Task {
                do {
                    try await observe(documents: documents, pollingInterval: pollingInterval) { change in
                        if case .terminated = continuation.yield(change) {
                            throw CancellationError()
                        }
                    }
                    continuation.finish()
                } catch is CancellationError {
                    continuation.finish()
                } catch {
                    continuation.finish(throwing: error)
                }
            }
            continuation.onTermination = { @Sendable _ in task.cancel() }
        }
    }

    private func requireObservationInput(_ documents: [UnifiedDocumentReference],
                                         pollingInterval: Duration) throws {
        guard !documents.isEmpty, documents.count <= 8, Set(documents).count == documents.count,
              pollingInterval >= .milliseconds(250), pollingInterval <= .seconds(60) else {
            throw UnifiedDocumentFailure.invalidInput("active document observation")
        }
        for document in documents { try requireScope(document) }
    }
}
