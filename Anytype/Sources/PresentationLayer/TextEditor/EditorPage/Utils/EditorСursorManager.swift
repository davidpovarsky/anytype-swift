import Services
import Foundation

struct BlockFocus {
    let id: String
    let position: BlockFocusPosition
    let requestId = UUID()
}

enum EditorCursorFocusPolicy {
    case firstEmptyTextBlock
    // Quick capture reopens a draft to keep writing: put the caret at the end of what
    // is already there, so the keyboard (and the type bar above it) always comes up
    case continueWriting
}

@MainActor
final class EditorCursorManager {
    private let focusSubjectHolder: FocusSubjectsHolder
    private let focusPolicy: EditorCursorFocusPolicy
    private var currentType: String?
    private var didAppearedOnce = false
    private var isEditingApplied = false
    /// The first caret is requested once, but only when a row can take it. After a launch the
    /// page can appear before its rows load or before editing is allowed; counting that
    /// attempt as done left a new page with no caret and no keyboard.
    private(set) var awaitsInitialFocus = true
    private var lastBlockFocus: BlockFocus?
    private var pendingBlockFocus: BlockFocus?

    private(set) var focusRequestId: UUID?

    var blockFocus: BlockFocus? {
        get { pendingBlockFocus }
        set {
            let previousRequestId = pendingBlockFocus?.requestId
            pendingBlockFocus = newValue
            if let newValue {
                focusRequestId = newValue.requestId
            } else if focusRequestId == previousRequestId {
                focusRequestId = nil
            }
        }
    }

    init(focusSubjectHolder: FocusSubjectsHolder, focusPolicy: EditorCursorFocusPolicy = .firstEmptyTextBlock) {
        self.focusSubjectHolder = focusSubjectHolder
        self.focusPolicy = focusPolicy
    }

    func didAppeared(with blocks: [EditorItem], type: String?) {
        currentType = type
        didAppearedOnce = true
        deliverInitialFocusIfReady(blocks: blocks)
    }

    /// Reports the editing state the rows already carry, not the one that was only requested.
    func didApplyEditing(_ isEditing: Bool, with blocks: [EditorItem]) {
        isEditingApplied = isEditing
        deliverInitialFocusIfReady(blocks: blocks)
    }

    func handleGeneralUpdate(with blocks: [EditorItem], type: String?) {
        guard didAppearedOnce else { return }
        let typeChanged = type != currentType
        currentType = type

        if awaitsInitialFocus {
            deliverInitialFocusIfReady(blocks: blocks)
        } else if typeChanged {
            setInitialFocus(blocks: blocks)
        }
    }

    func applyCurrentFocus(shouldInvalidateFocus: Bool = true) {
        guard let blockFocus = blockFocus else { return }
        guard blockFocus.requestId == focusRequestId else {
            pendingBlockFocus = nil
            return
        }
        let focusSubject = focusSubjectHolder.focusSubject(for: blockFocus.id)
        if shouldInvalidateFocus { pendingBlockFocus = nil }
        focusSubject.send(blockFocus.position)
    }

    /// Asks for the caret in a row that `create` is about to add. The row can be on the screen before
    /// `create` returns, so the request has to be waiting for it already.
    func focusNewRow(_ blockId: String, create: @MainActor () async throws -> Void) async throws {
        let focus = BlockFocus(id: blockId, position: .beginning)
        blockFocus = focus
        do {
            try await create()
        } catch {
            // The new row may have taken the request already; this stops it there too.
            if focusRequestId == focus.requestId {
                pendingBlockFocus = nil
                focusRequestId = nil
            }
            throw error
        }
    }

    /// Transfers ownership to a row configuration without cancelling its deferred focus.
    func consumeBlockFocus(for blockId: String) -> BlockFocus? {
        guard let focus = pendingBlockFocus, focus.id == blockId else { return nil }
        pendingBlockFocus = nil
        return focus.requestId == focusRequestId ? focus : nil
    }

    @discardableResult
    func registerFocusRequest() -> UUID {
        let requestId = UUID()
        focusRequestId = requestId
        return requestId
    }

    func focus(in textView: some TextViewManagingFocus, position: BlockFocusPosition) {
        registerFocusRequest()
        textView.setFocus(position)
    }
    
    func restoreLastFocus(at blockId: String) {
        
        guard let lastBlockFocus = lastBlockFocus, lastBlockFocus.id == blockId else { return }
        focus(at: lastBlockFocus.id, position: lastBlockFocus.position)
    }
    
    func focus(at blockId: String, position: BlockFocusPosition = .end) {
        registerFocusRequest()
        let focusSubject = focusSubjectHolder.focusSubject(for: blockId)

        focusSubject.send(position)
    }
    
    func didChangeCursorPosition(at blockId: String, position: BlockFocusPosition) {
        lastBlockFocus = BlockFocus(id: blockId, position: position)
    }

    // MARK: - Private

    private func deliverInitialFocusIfReady(blocks: [EditorItem]) {
        guard awaitsInitialFocus, didAppearedOnce, isEditingApplied else { return }
        let hasRows = blocks.contains { if case .block = $0 { true } else { false } }
        guard hasRows else { return }
        awaitsInitialFocus = false
        // The person, or a more specific request, already chose where to write.
        guard focusRequestId == nil else { return }
        setInitialFocus(blocks: blocks)
    }

    /// Also keeps the request for a row whose cell is configured only after this moment.
    private func requestFocus(on model: any BlockViewModelProtocol, position: BlockFocusPosition) {
        blockFocus = BlockFocus(id: model.blockId, position: position)
        applyCurrentFocus(shouldInvalidateFocus: false)
    }

    private func setInitialFocus(blocks: [EditorItem]) {
        switch focusPolicy {
        case .firstEmptyTextBlock:
            setFocusOnFirstTextBlock(blocks: blocks)
        case .continueWriting:
            setFocusToContinueWriting(blocks: blocks)
        }
    }

    private func setFocusOnFirstTextBlock(blocks: [EditorItem]) {
        let firstModel = Array(blocks.prefix(3)).first(applying: { item -> (any BlockViewModelProtocol)? in
            if case let .block(blockViewModel) = item, blockViewModel.content.isText {
                return blockViewModel
            }

            return nil
        })

        if let firstModel, firstModel.content.isEmpty {
            requestFocus(on: firstModel, position: .beginning)
        }
    }

    private func setFocusToContinueWriting(blocks: [EditorItem]) {
        let textModels = blocks.compactMap { item -> (any BlockViewModelProtocol)? in
            if case let .block(blockViewModel) = item, blockViewModel.content.isText {
                return blockViewModel
            }
            return nil
        }

        guard let lastNonEmpty = textModels.last(where: { !$0.content.isEmpty }) else {
            setFocusOnFirstTextBlock(blocks: blocks)
            return
        }
        // Prefer an empty block after the content over the end of the content itself
        let trailingEmpty = textModels.last.flatMap { $0.content.isEmpty ? $0 : nil }
        requestFocus(on: trailingEmpty ?? lastNonEmpty, position: .end)
    }
}
