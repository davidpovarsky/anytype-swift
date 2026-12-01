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
    /// Observes up to eight active documents through the original authenticated
    /// native read. The first event is an initial observation; later events are
    /// emitted only when its content or metadata observation changes.
    ///
    /// This is explicit polling, not server push or proof of remote convergence.
    /// Scope/ACL/run failure ends the stream. The host reacquires its owner and
    /// starts another stream after reconnect; no identity is silently replaced.
    public func watch(_ documents: [UnifiedDocumentReference],
                      pollingInterval: Duration = .seconds(2)) throws
        -> AsyncThrowingStream<UnifiedDocumentChange, any Error> {
        guard !documents.isEmpty, documents.count <= 8, Set(documents).count == documents.count,
              pollingInterval >= .milliseconds(250), pollingInterval <= .seconds(60) else {
            throw UnifiedDocumentFailure.invalidInput("active document observation")
        }
        for document in documents { try requireScope(document) }
        return AsyncThrowingStream(bufferingPolicy: .bufferingNewest(32)) { continuation in
            let task = Task {
                var observed: [UnifiedDocumentReference: String] = [:]
                do {
                    while !Task.isCancelled {
                        for document in documents {
                            try Task.checkCancellation()
                            let snapshot = try await read(document)
                            let revision = try snapshot.observationRevision()
                            if observed[document] != revision {
                                observed[document] = revision
                                let result = continuation.yield(.init(document: document,
                                    nativeVersion: snapshot.nativeVersion, operationID: nil,
                                    origin: .nativeProvider, acknowledgementStrength: .nativeReadbackVerified,
                                    observationRevision: revision))
                                if case .terminated = result { return }
                            }
                        }
                        try await Task.sleep(for: pollingInterval)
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
}
