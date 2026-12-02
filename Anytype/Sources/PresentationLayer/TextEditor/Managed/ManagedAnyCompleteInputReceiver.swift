#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import Services

/// Original UI input route only. The legacy flat TextService has no selection
/// or IME proof, so every such programmatic mutation explicitly refuses here.
@MainActor
final class ManagedAnyCompleteInputReceiver: EditorCapturedTextInputHandling,
    EditorLocalEventPublishing, TextServiceProtocol {
    private let document: ManagedAnyCompleteDocument
    private let owner: EditorDocumentWriteOwner
    private let host: AnyManagedOriginalEditorHost

    init(document: ManagedAnyCompleteDocument, owner: EditorDocumentWriteOwner,
         host: AnyManagedOriginalEditorHost) {
        self.document = document; self.owner = owner; self.host = host
    }

    func captureAcceptedText(_ input: EditorCapturedTextInput) throws -> EditorCapturedTextSubmission {
        let capture = try document.capture(input)
        return .init(input: input) { [document, owner, host] in
            if capture.input.isComposing { return false }
            let attempt = ManagedAnyCompleteOperationAdmission.Attempt(.dispatch)
            var failed = true
            defer { document.finishDispatch(attempt, failed: failed) }
            do {
                // Coalescing belongs to the original row queue. Do not reserve
                // a one-use scheduled write for each superseded keystroke: its
                // destructor would correctly record abandonment as a failure.
                let result = try await owner.performMutation(contextId: input.contextID) {
                    try await document.dispatch(capture, attempt: attempt)
                }
                try owner.validateDocument(document)
                let saved = try document.accept(result, attempt: attempt)
                failed = false
                return saved
            } catch {
                host.onUnsupportedAction("completeBodyWrite.requiresResolution")
                throw error
            }
        }
    }

    func trackAcceptedTextTask(_ task: Task<Void, any Error>) { document.trackTextTask(task) }

    func permitsAcceptedText(contextID: String, blockID: String) -> Bool {
        ManagedAnyCompleteEvidence.exact(contextID, document.objectId) &&
            !document.isTextRowReadOnly(blockID) && !owner.isRetired
    }

    func refuseTextAction(_ action: String) {
        host.onUnsupportedAction("completeBodyWrite." + action)
    }

    func textWillEnqueue(contextId: String, blockId: String, text: MiddlewareString) throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("textWithoutCapturedSelectionAndIME")
    }
    func textDidCompleteWithoutDispatch(contextId: String, blockId: String, text: MiddlewareString) throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("flatTextCompletion")
    }

    func send(contextId: String, localEvents: [LocalEvent]) async {
        guard ManagedAnyCompleteEvidence.exact(contextId, document.objectId) else {
            document.retire(); return
        }
        if !localEvents.isEmpty { refuseTextAction("optimisticLocalMutation") }
        // No Heart event, projected text adoption, read refresh or ACK.
    }

    func checked(contextId: String, blockId: String, newValue: Bool) async throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("checked")
    }
    func merge(contextId: String, firstBlockId: String, secondBlockId: String) async throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("merge")
    }
    func setStyle(contextId: String, blockId: String, style: Style) async throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("style")
    }
    func split(contextId: String, blockId: String, range: NSRange,
               style: Style, mode: SplitMode) async throws -> String {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("split")
    }
    func setText(contextId: String, blockId: String, middlewareString: MiddlewareString) async throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("textWithoutCapturedSelectionAndIME")
    }
    func setTextForced(contextId: String, blockId: String, middlewareString: MiddlewareString) async throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("forcedTextWithoutCapturedSelectionAndIME")
    }
    func setTextIcon(contextId: String, blockId: String, imageObjectId: String, emojiUnicode: String) async throws {
        throw AnyManagedCompleteEditorFailure.unsupportedAction("textIcon")
    }
}
#endif
