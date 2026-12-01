#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import PinkhaKit
import Services

/// Uses the original UI coalescing queue and original scheduled-write ledger.
/// It holds no native service, adapter, store or engine. The document retains
/// the exact pre-suspension input/base; the SDK owns native dispatch and ACKs.
@MainActor
final class ManagedAnyCodeRowInput: EditorLiteralCodeTextInput {
    private let document: ManagedAnyDocument
    private let owner: EditorDocumentWriteOwner
    private let localEvents: ManagedAnyLocalEvents
    private let onError: (any Error) -> Void
    private var retired = false
    private var queues: [String: PinkhaSerialTextEditQueue] = [:]
    private struct Work {
        let blockID: String
        let task: Task<Void, Never>
    }
    private var work: [UUID: Work] = [:]

    init(document: ManagedAnyDocument, owner: EditorDocumentWriteOwner,
         localEvents: ManagedAnyLocalEvents, onError: @escaping (any Error) -> Void) {
        self.document = document
        self.owner = owner
        self.localEvents = localEvents
        self.onError = onError
    }

    func configuration(blockID: String, handler: any BlockActionHandlerProtocol)
        -> CodeBlockContentConfiguration.PreparedLiteralText {
        .init(blockID: blockID,
            validateLiteral: { _ = try ManagedAnyCodeTextProjection.capture(literalText: $0) },
            validateUserInput: { [self] in try validate($0, blockID: blockID) },
            acceptInput: { [self] text, composing in
                try enqueue(text, blockID: blockID, composing: composing, handler: handler)
            },
            hasPendingInput: { [self] in hasPendingInput(blockID: blockID) },
            reportError: onError)
    }

    func retire() { retired = true }

    /// Join even a coalesced or rejected queued callback before the facade
    /// releases its original owner. Reconciliation never clears this UI queue
    /// by manufacturing a successful write.
    func drain() async {
        while !work.isEmpty {
            let pending = work.values.map(\.task)
            for task in pending { await task.value }
        }
    }

    private func validate(_ text: String, blockID: String) throws {
        guard !retired else { throw ManagedAnyEditorError.retired }
        try owner.validateDocument(document)
        guard document.permissions.canEditBlocks,
              document.editableBlockIDs.contains(blockID),
              document.infoContainer.get(id: blockID)?.textContent?.contentType == .code else {
            throw EditorDocumentWriteError.rejected(.notEditable)
        }
        _ = try ManagedAnyCodeTextProjection.capture(literalText: text)
    }

    private func hasPendingInput(blockID: String) -> Bool {
        work.values.contains { $0.blockID.utf8.elementsEqual(blockID.utf8) } ||
        document.pendingTextEdit?.blockID.utf8.elementsEqual(blockID.utf8) == true ||
        document.undispatchedTextDrafts.contains { $0.blockID.utf8.elementsEqual(blockID.utf8) }
    }

    private func enqueue(_ text: String, blockID: String, composing: Bool,
                         handler: any BlockActionHandlerProtocol) throws {
        try validate(text, blockID: blockID)
        guard let handler = handler as? any EditorCapturedTextActionHandling else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        let value = try ManagedAnyCodeTextProjection.capture(literalText: text)
        try localEvents.textWillEnqueue(contextId: document.objectId, blockId: blockID, text: value)
        // A composition is a retained visible draft, not a native write. The
        // commit/end-edit callback captures the final exact value again.
        if composing { return }
        let scheduled = try owner.scheduleMutation(contextId: document.objectId)
        let queue = queues[blockID] ?? PinkhaSerialTextEditQueue()
        queues[blockID] = queue
        let queued = queue.enqueue { [self] in
            guard !retired else { throw ManagedAnyEditorError.retired }
            try owner.validateDocument(document)
            try await handler.changeCapturedLiteralCodeText(value, blockId: blockID)
            return true
        }
        let id = UUID()
        let joined = Task { @MainActor [self] in
            var failure: (any Error)?
            do {
                try await scheduled.run { try await queued.value }
            } catch { failure = error }
            // A retired reservation can reject before entering its body; the
            // original queued task still must finish before facade drain.
            _ = await queued.result
            work.removeValue(forKey: id)
            if let failure, !retired { onError(failure) }
        }
        work[id] = .init(blockID: blockID, task: joined)
    }
}
#endif
