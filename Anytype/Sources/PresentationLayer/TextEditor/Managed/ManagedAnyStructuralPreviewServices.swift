#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import Services

/// No mutation route exists for this preview. The original renderer receives
/// an explicit refusal even if a programmatic call bypasses its preview UI.
@MainActor
final class ManagedAnyStructuralPreviewServices: TextServiceProtocol, EditorLocalEventPublishing {
    private let document: ManagedAnyStructuralDocument
    private let host: AnyManagedOriginalEditorHost

    init(document: ManagedAnyStructuralDocument, host: AnyManagedOriginalEditorHost) {
        self.document = document
        self.host = host
    }

    func send(contextId: String, localEvents: [LocalEvent]) async {
        guard contextId.utf8.elementsEqual(document.objectId.utf8) else {
            document.retire()
            return
        }
        if !localEvents.isEmpty { host.onUnsupportedAction("structuralPreviewLocalMutation") }
        // Optimistic events cannot overwrite the original retained observation,
        // refresh its frontier, become a native save or enter Heart's event bus.
    }

    func checked(contextId: String, blockId: String, newValue: Bool) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("structuralPreview.checked")
    }
    func merge(contextId: String, firstBlockId: String, secondBlockId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("structuralPreview.merge")
    }
    func setStyle(contextId: String, blockId: String, style: Style) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("structuralPreview.setStyle")
    }
    func split(contextId: String, blockId: String, range: NSRange,
               style: Style, mode: SplitMode) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("structuralPreview.split")
    }
    func setText(contextId: String, blockId: String, middlewareString: MiddlewareString) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("structuralPreview.setText")
    }
    func setTextForced(contextId: String, blockId: String, middlewareString: MiddlewareString) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("structuralPreview.setTextForced")
    }
    func setTextIcon(contextId: String, blockId: String,
                     imageObjectId: String, emojiUnicode: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("structuralPreview.setTextIcon")
    }
}
#endif
