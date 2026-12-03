#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Services

/// Scoped optimistic/layout notifications never enter Heart's global event
/// subscription, request a native refresh, or claim a save/sync ACK.
struct ManagedAnyLocalEvents: EditorLocalEventPublishing, EditorLocalTextDraftReceiving, Sendable {
    let document: ManagedAnyDocument

    func send(contextId: String, localEvents: [LocalEvent]) async {
        // The original handler sends .setText before the service commits. These
        // optimistic/layout events are never native change notifications. In
        // particular, do not read old native text over the user's new input.
        guard contextId.utf8.elementsEqual(document.objectId.utf8) else {
            document.retire()
            return
        }
    }

    @MainActor
    func textWillEnqueue(contextId: String, blockId: String, text: MiddlewareString) throws {
        try document.textWillEnqueue(contextID: contextId, blockID: blockId, value: text)
    }

    @MainActor
    func textDidCompleteWithoutDispatch(contextId: String, blockId: String,
                                        text: MiddlewareString) throws {
        try document.textDidCompleteWithoutDispatch(contextID: contextId, blockID: blockId, value: text)
    }
}
#endif
