#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaAnyHost
import Services

/// Original UI input route only. The legacy flat TextService has no selection
/// or IME proof, so every such programmatic mutation explicitly refuses here.
@MainActor
final class ManagedAnyCompleteInputReceiver: EditorCapturedTextInputHandling,
    EditorLocalEventPublishing, TextServiceProtocol, EditorCapturedRichCommandHandling {
    private let document: ManagedAnyCompleteDocument
    private let owner: EditorDocumentWriteOwner
    private let host: AnyManagedOriginalEditorHost

    init(document: ManagedAnyCompleteDocument, owner: EditorDocumentWriteOwner,
         host: AnyManagedOriginalEditorHost) {
        self.document = document; self.owner = owner; self.host = host
    }

    func captureAcceptedText(_ input: EditorCapturedTextInput) throws -> EditorCapturedTextSubmission {
        if document.isRichMode {
            do {
                let capture = try document.captureRichBody(input)
                let submission = richSubmission(for: capture)
                return .init(input: input, perform: submission.perform)
            } catch {
                // Inherent heading font traits are not silently stripped or
                // treated as native Markdown. Refuse visibly before replacing
                // the retained revision or reserving a native operation.
                refuseRichCommand("bodyRequiresExactUnambiguousSourceMapping")
                throw error
            }
        }
        return try submission(for: document.capture(input))
    }

    func captureKeyboardAction(_ input: EditorCapturedKeyboardInput) throws -> EditorCapturedTextSubmission {
        guard !document.isRichMode else {
            refuseRichCommand("keyboardUsesOriginalCompleteMode")
            throw AnyManagedCompleteEditorFailure.unsupportedAction("richKeyboardGrammar")
        }
        if input.input.isComposing {
            // Retain the real marked buffer as a deferred body draft, never as
            // a structural intent. Only a later actual unmarked event may save.
            host.onUnsupportedAction("completeKeyboard.composition")
            // The mandatory key cannot supersede a preceding body submission
            // that the original queue still owns, even with marked input.
            guard !document.hasDrafts else {
                throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
            }
            return try captureAcceptedText(input.input)
        }
        let action: AnyStructuralKeyboardAction
        switch input.action {
        case .returnKey: action = .returnKey
        case .backspace: action = .backspace
        }
        do {
            return try submission(for: document.capture(input.input, action: action))
        } catch {
            host.onUnsupportedAction("completeKeyboard.requiresEligibleParagraph")
            throw error
        }
    }

    func setVerifiedKeyboardFocus(_ handler: @escaping @MainActor (String, NSRange) -> Void) {
        document.setVerifiedKeyboardFocus { [weak self] blockID, range in
            guard let self else { throw AnyManagedCompleteEditorFailure.retired }
            try owner.validateDocument(document)
            handler(blockID, range)
            try owner.validateDocument(document)
        }
    }

    private func submission(for capture: ManagedAnyCompleteCapture) -> EditorCapturedTextSubmission {
        .init(input: capture.input) { [document, owner, host] in
            if capture.input.isComposing { return false }
            let attempt = ManagedAnyCompleteOperationAdmission.Attempt(.dispatch)
            var failed = true
            defer { document.finishDispatch(attempt, failed: failed) }
            do {
                // Coalescing belongs to the original row queue. Do not reserve
                // a one-use scheduled write for each superseded keystroke: its
                // destructor would correctly record abandonment as a failure.
                let result = try await owner.performMutation(contextId: capture.input.contextID) {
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

    var usesCapturedRichCommands: Bool { document.isRichMode }

    func permitsRichCommand(_ command: EditorCapturedRichCommand, blockIDs: [String]) -> Bool {
        !owner.isRetired && document.permitsRichCommand(command, blockIDs: blockIDs)
    }

    func captureRichCommand(_ command: EditorCapturedRichCommand, blockIDs: [String],
                            visibleInput: EditorCapturedTextInput?) throws -> EditorCapturedRichSubmission {
        try owner.validateDocument(document)
        do {
            return richSubmission(for: try document.captureRichCommand(command, blockIDs: blockIDs,
                                                                        visibleInput: visibleInput))
        } catch {
            refuseRichCommand("captureRequiresExactCurrentInput")
            throw error
        }
    }

    private func richSubmission(for capture: ManagedAnyCompleteRichCapture) -> EditorCapturedRichSubmission {
        .init(contextID: document.objectId, blockID: capture.blockID) { [document, owner, host] in
            if capture.isComposing { return false }
            let attempt = ManagedAnyCompleteOperationAdmission.Attempt(.dispatch)
            var failed = true
            defer { document.finishDispatch(attempt, failed: failed) }
            do {
                let observed = try await owner.performMutation(contextId: document.objectId) {
                    try await document.dispatchRich(capture, attempt: attempt)
                }
                try owner.validateDocument(document)
                let saved = try document.acceptRich(observed, attempt: attempt)
                failed = false
                return saved
            } catch {
                host.onUnsupportedAction("completeRichWrite.requiresResolution")
                throw error
            }
        }
    }

    func trackRichCommandTask(_ task: Task<Void, any Error>) { document.trackTextTask(task) }
    func refuseRichCommand(_ action: String) { host.onUnsupportedAction("completeRichWrite." + action) }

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
