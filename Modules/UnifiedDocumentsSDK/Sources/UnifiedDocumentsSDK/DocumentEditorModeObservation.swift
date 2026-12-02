import Foundation

extension ManagedDocumentsAdapter {
    /// Observes the original native editor mode within the caller's task and
    /// borrowed owner lifetime. The first observation is delivered, followed
    /// only by changed mode/frontier observations for the same exact reference.
    ///
    /// This callback invalidates a host's routing assumptions. It does not
    /// refresh document content, grant a writer, switch editors, drain a queue,
    /// acknowledge an operation, or establish remote convergence. The existing
    /// native mode contract must be available; absence never means legacy.
    ///
    /// Each authenticated mode lookup and callback is awaited. Cancellation,
    /// owner/ACL/capability failure, or a callback error terminates the operation
    /// without an automatic retry or owner replacement. Cancel and await this
    /// operation before releasing the borrowed owner. An in-flight lookup or
    /// callback is joined even if it does not immediately honor cancellation.
    public func observeEditorModes(
        documents: [UnifiedDocumentReference],
        pollingInterval: Duration = .seconds(2),
        onChange: @escaping @Sendable (UnifiedDocumentEditorModeObservation) async throws -> Void
    ) async throws {
        guard !documents.isEmpty, documents.count <= 8,
              Set(documents).count == documents.count,
              pollingInterval >= .milliseconds(250), pollingInterval <= .seconds(60) else {
            throw UnifiedDocumentFailure.invalidInput("active document editor-mode observation")
        }
        for document in documents { try requireScope(document) }
        let generation = backend.generation
        let engineStartedAt = backend.engineStartedAt
        var observed: [UnifiedDocumentReference: UnifiedDocumentEditorModeObservation] = [:]
        while true {
            try Task.checkCancellation()
            for document in documents {
                try Task.checkCancellation()
                let current = try await editorMode(document)
                try Task.checkCancellation()
                guard current.document == document,
                      current.ownerGeneration == generation,
                      current.engineStartedAt.utf8.elementsEqual(engineStartedAt.utf8) else {
                    throw UnifiedDocumentFailure.wrongOwner
                }
                if observed[document] != current {
                    try Task.checkCancellation()
                    try await onChange(current)
                    try Task.checkCancellation()
                    observed[document] = current
                }
            }
            try Task.checkCancellation()
            try await Task.sleep(for: pollingInterval)
        }
    }
}
