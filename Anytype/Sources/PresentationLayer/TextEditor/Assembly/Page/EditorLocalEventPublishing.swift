import Foundation
import Services

/// Keeps UI-only optimistic events inside the document that owns them. Native
/// writes still require the service's acknowledged owner-bound operation.
protocol EditorLocalEventPublishing: Sendable {
    func send(contextId: String, localEvents: [LocalEvent]) async
}

/// Preserves the existing Heart route. Managed prepared documents supply an
/// explicit publisher for their projection; they never use this default.
struct OriginalEditorLocalEventPublisher: EditorLocalEventPublishing {
    func send(contextId: String, localEvents: [LocalEvent]) async {
        await EventsBunch(contextId: contextId, localEvents: localEvents).send()
    }
}

/// A prepared managed document receives the exact display intention before the
/// original per-block task waits for an older native write. This is local draft
/// retention only, not a mutation, receipt, CAS refresh or new operation ID.
@MainActor
protocol EditorLocalTextDraftReceiving: Sendable {
    func textWillEnqueue(contextId: String, blockId: String, text: MiddlewareString) throws
    func textDidCompleteWithoutDispatch(contextId: String, blockId: String, text: MiddlewareString) throws
}
