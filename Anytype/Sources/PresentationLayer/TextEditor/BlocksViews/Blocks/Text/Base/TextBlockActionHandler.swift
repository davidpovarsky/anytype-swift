import Combine
import UIKit
import Services
import AnytypeCore
import Factory
import DeepLinks
import PinkhaKit

struct TextBlockURLInputParameters {
    let textView: UITextView
    let rect: CGRect
    let options: [EditorContextualOption]
    let optionHandler: (EditorContextualOption) -> Void
}

@MainActor
final class TextBlockActionHandler: TextBlockActionHandlerProtocol, LinkToSearchDelegate {
    private let document: any BaseDocumentProtocol
    var info: BlockInformation

    let showObject: (String) -> Void
    let openURL: (URL) -> Void
    private let onShowStyleMenu: (BlockInformation) -> Void
    private let onEnterSelectionMode: (BlockInformation) -> Void
    private let onSelectUndoRedo: () -> Void
    private let onDeleteBlock: (BlockInformation) -> Void
    private let onIndentLeft: (BlockInformation) -> Void
    private let onIndentRight: (BlockInformation) -> Void
    let showTextIconPicker: () -> Void
    let resetSubject = PassthroughSubject<NSAttributedString?, Never>()
    let focusSubject: PassthroughSubject<BlockFocusPosition, Never>

    private let showWaitingView: (String) -> Void
    private let hideWaitingView: () -> Void
    private let openLinkToObject: @MainActor (LinkToObjectSearchModuleData) -> Void
    private let showURLBookmarkPopup: (TextBlockURLInputParameters) -> Void
    private let actionHandler: any BlockActionHandlerProtocol
    private let markupChanger: any BlockMarkupChangerProtocol
    
    // Fix retain cycle for long paste action
    private weak var pasteboardService: (any PasteboardBlockDocumentServiceProtocol)?
    private let mentionDetecter = MentionTextDetector()
    private let markdownListener: any MarkdownListener
    private let keyboardHandler: any KeyboardActionHandlerProtocol
    private let slashMenuActionHandler: SlashMenuActionHandler
    private let collectionController: any EditorCollectionReloadable
    
    private let cursorManager: EditorCursorManager
    private let accessoryViewStateManager: any AccessoryViewStateManager
    // Set only for the trailing "tap to type" placeholder, and only until it materializes.
    // While unmaterialized, mutating paths must not target `info.id` — the block does not
    // exist in the middleware yet. Cleared on materialization so the block behaves as an
    // ordinary text block from then on — in particular, a later refill of the (emptied)
    // block must fork its identity like any other empty block would (IOS-6572).
    private var virtualBlockSession: (any VirtualTrailingBlockSessionProtocol)?
    // Applies the empty-block identity fork to the live editor row in the caller's turn:
    // aliases the row identity, rebinds the row's model to the replacement and refreshes its
    // cell. Returns false when there is no live row to rebind (the model is not part of the
    // editor's list — e.g. a simple-table cell); the fork then falls back to a pending focus
    // for the freshly rendered row.
    private let rebindForkedBlock: @MainActor (_ oldInfo: BlockInformation, _ replacement: BlockInformation) -> Bool
    // Inverse of `rebindForkedBlock` for the replace RPC failing: the middleware never saw
    // the replacement, so the row must return to the still-existing old block.
    private let rollbackForkedBlockRebind: @MainActor (_ replacementId: String, _ oldId: String) -> Void
    // Refreshes the live on-screen cell for a block id from current model state. A
    // programmatic text write from the paste menu must refresh the live cell explicitly —
    // this re-syncs its text view before the next keystroke can read stale text back.
    private let reconfigureLiveBlock: @MainActor (String) -> Void

    private let linkToSearchHelper: (any LinkToSearchHelperProtocol)?
    private let deepLinkParser: (any DeepLinkParserProtocol)?
    private let universalLinkParser: (any UniversalLinkParserProtocol)?
    private let searchService: any SearchServiceProtocol
    private let localTextDrafts: (any EditorLocalTextDraftReceiving)?
    private let permitsEmptyBlockIdentityFork: Bool
    private let onUnsupportedAction: ((String) -> Void)?
    private let hostInteraction: EditorHostInteraction?
    private let typeAhead: EditorTypeAhead?
    
    weak var viewModel: TextBlockViewModel?
    
    // MARK: - Dynamic
    private var changeType: TextChangeType?

    var accessoryState: AccessoryViewInputState = .none

    // First fill of an existing empty block replaces it with a fresh identity; see
    // forkEmptyBlockIfNeeded. Kept for the handler's lifetime — once forked, later fills
    // only await the in-flight replace. The generation counter invalidates awaits that were
    // in flight when resetEmptyBlockFork dissolved the fork (undo restored the replaced
    // block): their resumed continuation must not act on the forked (deleted) id.
    private var emptyBlockFork: Task<Void, any Error>?
    private var restoredForkTarget: (failed: BlockInformation, original: BlockInformation)?
    // Freeze the pre-edit binding. Reconfiguration can put a peer's value in info during a save.
    private var defocusBase: (block: BlockInformation, published: SafeNSAttributedString?)?
    private var forkGeneration = 0
    private let textEditQueue = PinkhaSerialTextEditQueue()
    var hasPendingTextChanges: Bool { textEditQueue.hasPendingChanges }

    init(
        document: some BaseDocumentProtocol,
        info: BlockInformation,
        focusSubject: PassthroughSubject<BlockFocusPosition, Never>,
        showObject: @escaping (String) -> Void,
        openURL: @escaping (URL) -> Void,
        onShowStyleMenu: @escaping (BlockInformation) -> Void,
        onEnterSelectionMode: @escaping (BlockInformation) -> Void,
        onSelectUndoRedo: @escaping () -> Void,
        onDeleteBlock: @escaping (BlockInformation) -> Void,
        onIndentLeft: @escaping (BlockInformation) -> Void,
        onIndentRight: @escaping (BlockInformation) -> Void,
        showTextIconPicker: @escaping () -> Void,
        showWaitingView: @escaping (String) -> Void,
        hideWaitingView: @escaping () -> Void,
        showURLBookmarkPopup: @escaping (TextBlockURLInputParameters) -> Void,
        actionHandler: some BlockActionHandlerProtocol,
        pasteboardService: (any PasteboardBlockDocumentServiceProtocol)?,
        markdownListener: some MarkdownListener,
        collectionController: some EditorCollectionReloadable,
        cursorManager: EditorCursorManager,
        accessoryViewStateManager: some AccessoryViewStateManager,
        keyboardHandler: some KeyboardActionHandlerProtocol,
        markupChanger: some BlockMarkupChangerProtocol,
        slashMenuActionHandler: SlashMenuActionHandler,
        openLinkToObject: @MainActor @escaping (LinkToObjectSearchModuleData) -> Void,
        virtualBlockSession: (any VirtualTrailingBlockSessionProtocol)? = nil,
        // No defaults: a construction site that forgot these would fork without rebinding
        // the row — the delete+insert keyboard dip this wiring exists to prevent.
        rebindForkedBlock: @MainActor @escaping (_ oldInfo: BlockInformation, _ replacement: BlockInformation) -> Bool,
        rollbackForkedBlockRebind: @MainActor @escaping (_ replacementId: String, _ oldId: String) -> Void,
        reconfigureLiveBlock: @MainActor @escaping (String) -> Void = { _ in },
        typeAhead: EditorTypeAhead? = nil,
        serviceDependencies: EditorPageServiceDependencies? = nil
    ) {
        if let serviceDependencies {
            linkToSearchHelper = serviceDependencies.textRowObjectLinks?.helper
            deepLinkParser = serviceDependencies.textRowObjectLinks?.deepLinkParser
            universalLinkParser = serviceDependencies.textRowObjectLinks?.universalLinkParser
            searchService = serviceDependencies.searchService
            onUnsupportedAction = serviceDependencies.presentation.onUnsupportedAction
        } else {
            linkToSearchHelper = Container.shared.linkToSearchHelper()
            deepLinkParser = Container.shared.deepLinkParser()
            universalLinkParser = Container.shared.universalLinkParser()
            searchService = Container.shared.searchService()
            onUnsupportedAction = nil
        }
        localTextDrafts = serviceDependencies?.localTextDrafts
        hostInteraction = serviceDependencies?.hostInteraction
        permitsEmptyBlockIdentityFork = serviceDependencies?.permitsEmptyBlockIdentityFork ?? true
        self.document = document
        self.info = info
        self.focusSubject = focusSubject
        self.showObject = showObject
        self.openURL = openURL
        self.onShowStyleMenu = onShowStyleMenu
        self.onEnterSelectionMode = onEnterSelectionMode
        self.onSelectUndoRedo = onSelectUndoRedo
        self.onDeleteBlock = onDeleteBlock
        self.onIndentLeft = onIndentLeft
        self.onIndentRight = onIndentRight
        self.showTextIconPicker = showTextIconPicker
        self.showWaitingView = showWaitingView
        self.hideWaitingView = hideWaitingView
        self.showURLBookmarkPopup = showURLBookmarkPopup
        self.actionHandler = actionHandler
        self.pasteboardService = pasteboardService
        self.markdownListener = markdownListener
        self.collectionController = collectionController
        self.cursorManager = cursorManager
        self.accessoryViewStateManager = accessoryViewStateManager
        self.keyboardHandler = keyboardHandler
        self.markupChanger = markupChanger
        self.slashMenuActionHandler = slashMenuActionHandler
        self.openLinkToObject = openLinkToObject
        self.virtualBlockSession = virtualBlockSession
        self.rebindForkedBlock = rebindForkedBlock
        self.rollbackForkedBlockRebind = rollbackForkedBlockRebind
        self.reconfigureLiveBlock = reconfigureLiveBlock
        self.typeAhead = typeAhead
    }

    // MARK: - Virtual trailing block

    private var isVirtualUnmaterialized: Bool {
        guard let virtualBlockSession else { return false }
        return !virtualBlockSession.isMaterialized
    }

    /// Creates the real trailing block carrying `attrText` and rebinds this handler to it.
    /// The block keeps the id the placeholder row was born with, so nothing else changes.
    /// Returns true when this call's content was carried by the BlockCreate request, so no
    /// follow-up text sync is needed.
    @discardableResult
    private func materializeVirtualBlock(
        carrying attrText: NSAttributedString,
        style: BlockText.Style? = nil
    ) async throws -> Bool {
        guard let virtualBlockSession, !virtualBlockSession.isMaterialized else { return false }
        guard var content = info.textContent else { return false }
        let middlewareString = AttributedTextConverter.asMiddleware(attributedText: attrText)
        content.text = middlewareString.text
        content.marks = middlewareString.marks
        if let style {
            content.contentType = style
        }
        let generation = forkGeneration
        let materialization = try await virtualBlockSession.materialize(carrying: content)
        guard generation == forkGeneration else { throw CancellationError() }
        info = materialization.info
        defocusBase = (info, nil)
        self.virtualBlockSession = nil
        return materialization.contentCarried
    }

    private func virtualBlockCanSyncTextChange(hasMarkedText: Bool, textLength: Int) -> Bool {
        // Wait for the IME commit — creating the block mid-composition would bounce the
        // first responder and break the composition.
        guard !hasMarkedText else { return false }
        // During a slash/mention session typing is a local search filter; the commit paths
        // (setNewText, didSelectSlashAction) materialize with the final text.
        if case .search = accessoryState { return false }
        // Empty text creates nothing, but a deletion racing an in-flight creation must
        // still propagate to the created block.
        return textLength > 0 || virtualBlockSession?.isMaterializing == true
    }

    private func endOfTextFocus(_ attrText: NSAttributedString) -> BlockFocusPosition {
        .at(NSRange(location: attrText.length, length: 0))
    }

    // MARK: - Empty block identity fork

    private func canForkEmptyBlockOnFill(_ newText: NSAttributedString) -> Bool {
        guard permitsEmptyBlockIdentityFork, FeatureFlags.forkEmptyBlockOnFill else { return false }
        // The virtual trailing block creates its real block with content directly.
        guard virtualBlockSession == nil else { return false }
        guard newText.length > 0 else { return false }
        guard let content = info.textContent, content.text.isEmpty else { return false }
        // Replacing a block with children would orphan them.
        guard info.childrenIds.isEmpty else { return false }
        switch content.contentType {
        case .title, .description, .code:
            return false
        default:
            return true
        }
    }

    private func restoredOriginal(_ original: BlockInformation) -> BlockInformation? {
        guard info.id == original.id, viewModel == nil || viewModel?.info.id == original.id,
              let current = document.infoContainer.get(id: original.id),
              case let .text(content) = current.content, let previous = original.textContent else { return nil }
        // IndentationBuilder recomputes numbering and the display color. Keep the parent and stored color.
        let normalized = current.updated(content: .text(content.updated(number: previous.number)),
            metadata: .init(parentId: current.configurationData.parentId, backgroundColor: original.configurationData.backgroundColor))
        return normalized == original ? current : nil
    }

    /// First content into an existing empty block forks its identity via BlockReplace: two
    /// clients filling the same empty block concurrently end up with two blocks — both texts
    /// survive — instead of one whole-value last-writer-wins text (the IOS-6572 guarantee).
    ///
    /// The replacement's id is minted client-side, so the whole identity change applies
    /// synchronously in this turn: the live row rebinds before the RPC is sent and no event
    /// can observe an intermediate state. Returns true when this call's content was carried
    /// by the replace request.
    @discardableResult
    private func forkEmptyBlockIfNeeded(carrying attrText: NSAttributedString, focusAt: BlockFocusPosition?) async throws -> Bool {
        if let emptyBlockFork {
            // The rebind already happened synchronously at initiation; racing callers only
            // wait for the middleware to commit the replace, ordering their own follow-up
            // mutations after the block exists.
            let generation = forkGeneration
            try await emptyBlockFork.value
            guard generation == forkGeneration else { throw CancellationError() }
            return false
        }
        let detachedRecovery = restoredForkTarget != nil && viewModel == nil
        if let target = restoredForkTarget?.original {
            guard document.isOpened, !document.isLocked, let current = restoredOriginal(target) else {
                resetEmptyBlockFork()
                throw CancellationError()
            }
            info = current
            restoredForkTarget = nil
        }
        guard canForkEmptyBlockOnFill(attrText) else { return false }

        let middlewareString = AttributedTextConverter.asMiddleware(attributedText: attrText)
        let oldInfo = info
        guard let replacement = actionHandler.makeEmptyBlockReplacement(info: oldInfo, middlewareString: middlewareString) else {
            return false
        }
        // A released row must never rebind a newer model or move its caret.
        if !detachedRecovery, !rebindForkedBlock(oldInfo, replacement), let focusAt {
            // No live row to rebind: the replace event renders as a fresh row; a pending
            // focus moves the caret into it when its cell configures.
            cursorManager.blockFocus = BlockFocus(id: replacement.id, position: focusAt)
        }
        info = replacement
        defocusBase = (replacement, nil)
        let generation = forkGeneration
        let task = Task { try await actionHandler.replaceEmptyBlock(replacement: replacement, replacingBlockId: oldInfo.id) }
        emptyBlockFork = task
        do {
            try await task.value
            guard generation == forkGeneration else { throw CancellationError() }
            return true
        } catch {
            anytypeAssertionFailure("Empty block identity fork failed", info: ["error": error.localizedDescription])
            // A reset (undo restored the replaced block) while this await was suspended
            // already put the row back; rolling back again would fight it.
            guard generation == forkGeneration else { throw error }
            emptyBlockFork = nil
            // The middleware never saw the replacement: put the row back on the old id so
            // edits keep routing to a block that exists.
            rollbackForkedBlockRebind(replacement.id, oldInfo.id)
            let restored = document.infoContainer.get(id: oldInfo.id)
            if info.id == replacement.id { info = restored ?? oldInfo }
            guard let original = restoredOriginal(oldInfo) else {
                resetEmptyBlockFork()
                throw error
            }
            // A later full snapshot may fork the restored empty row again. Never replay the failed write.
            defocusBase = (original, nil)
            restoredForkTarget = (replacement, original)
            throw error
        }
    }

    /// Undo restored the block this handler forked away from: the completed fork must not
    /// gate a fresh first fill. Bumping the generation also invalidates any fork await
    /// suspended right now — its resumed continuation must not act on the forked (deleted) id.
    func resetEmptyBlockFork() {
        restoredForkTarget = nil
        defocusBase = nil
        emptyBlockFork = nil
        forkGeneration += 1
        textEditQueue.resetOwnership()
    }

    /// Ensures a concrete middleware block carries `attrText` before a text mutation: first via the
    /// virtual placeholder's BlockCreate, then via the empty-block identity fork. Each step is a
    /// no-op when it doesn't apply. Returns true when one of them carried the content, so the caller
    /// can skip its own text sync.
    private func carryOrSync(_ attrText: NSAttributedString, focusAt: BlockFocusPosition?) async throws -> Bool {
        if try await materializeVirtualBlock(carrying: attrText) { return true }
        return try await forkEmptyBlockIfNeeded(carrying: attrText, focusAt: focusAt)
    }

    func textBlockActions() -> TextBlockContentConfiguration.Actions {
        TextBlockContentConfiguration.Actions(
            shouldPaste: { [weak self] range, textView in
                return self?.shouldPaste(range: range, textView: textView) ?? false
            },
            copy: { [weak self] range in
                self?.copy(range: range)
            },
            cut: { [weak self] range in
                self?.cut(range: range)
            },
            createEmptyBlock: { [weak self] in
                self?.createEmptyBlock()
            },
            showObject: { [weak self] in
                self?.showObject($0)
            },
            openURL: { [weak self] in
                self?.openURL($0)
            },
            handleKeyboardAction: { [weak self] action, textView in
                self?.handleKeyboardAction(action: action, textView: textView)
            },
            becomeFirstResponder: { },
            resignFirstResponder: { },
            textBlockSetNeedsLayout: { [weak self] textView in
                self?.textBlockSetNeedsLayout(textView: textView)
            },
            textViewDidChangeText: { [weak self] textView in
                self?.textViewDidChangeText(textView: textView)
            },
            textViewWillBeginEditing: { [weak self] textView in
                self?.textViewWillBeginEditing(textView: textView)
            },
            textViewDidBeginEditing: { [weak self] textView in
                self?.textViewDidBeginEditing(textView: textView)
            },
            textViewDidEndEditing: { [weak self] textView in
                self?.textViewDidEndEditing(textView: textView)
            },
            textViewDidChangeCaretPosition: { [weak self] textView, range in
                self?.textViewDidChangeCaretPosition(textView: textView, range: range)
            },
            textViewShouldReplaceText: { [weak self] textView, replacementText, range in
                return self?.textViewShouldReplaceText(textView: textView, replacementText: replacementText, range: range) ?? false
            },
            toggleCheckBox: { [weak self] in
                self?.toggleCheckBox()
            },
            toggleDropDown: { [weak self] in
                self?.toggleDropdownView()
            },
            tapOnCalloutIcon: { [weak self] in
                self?.showTextIconPicker()
            },
            escalateToBlockSelection: { [weak self] in
                self?.escalateToBlockSelection()
            }
        )
    }

    private func escalateToBlockSelection() {
        guard !isVirtualUnmaterialized else { return }
        guard info.content.type != .text(.title), info.content.type != .text(.description) else { return }
        onEnterSelectionMode(info)
    }

    private var capturedTextInput: (any EditorCapturedTextInputHandling)? {
        localTextDrafts as? any EditorCapturedTextInputHandling
    }

    private var capturedRichCommands: (any EditorCapturedRichCommandHandling)? {
        guard let route = localTextDrafts as? any EditorCapturedRichCommandHandling,
              route.usesCapturedRichCommands else { return nil }
        return route
    }

    private func enqueueCapturedRich(_ command: EditorCapturedRichCommand, textView: UITextView?) {
        guard let route = capturedRichCommands, !isVirtualUnmaterialized else { return }
        let contextID = document.objectId, blockID = info.id
        let input = textView.map { EditorCapturedTextInput.capture(contextID: contextID,
            blockID: blockID, textView: $0) }
        do {
            // Synchronous capture/refusal precedes the original mandatory row
            // queue. Rejection cannot supersede a preceding body capture.
            let submission = try route.captureRichCommand(command, blockIDs: [blockID], visibleInput: input)
            let task = textEditQueue.enqueue(mode: .mandatory) { [weak self] in
                guard let self else { return false }
                guard document.objectId.utf8.elementsEqual(contextID.utf8),
                      info.id.utf8.elementsEqual(blockID.utf8) else {
                    throw EditorDocumentWriteError.rejected(.documentChanged)
                }
                return try await submission.perform()
            }
            route.trackRichCommandTask(task)
        } catch { route.refuseRichCommand("rowCommandRefused") }
    }

    /// The optional complete-window route narrows this original UI. Callers
    /// without it retain every existing callback and queue below.
    private func refuseUncapturedMutation(_ action: String) -> Bool {
        guard let capturedTextInput else { return false }
        capturedTextInput.refuseTextAction(action)
        return true
    }

    private func accessoryConfiguration(using textView: UITextView) -> TextViewAccessoryConfiguration {
        TextViewAccessoryConfiguration(
            textView: textView,
            contentType: info.content.type,
            usecase: .editor,
            output: self
        )
    }


    private func textViewShouldReplaceText(
        textView: UITextView,
        replacementText: String,
        range: NSRange
    ) -> Bool {
        if let capturedTextInput {
            guard capturedTextInput.permitsAcceptedText(contextID: document.objectId, blockID: info.id) else {
                capturedTextInput.refuseTextAction("rowNotReady")
                return false
            }
            guard !replacementText.contains("\n"), !replacementText.contains("\r") else {
                capturedTextInput.refuseTextAction("paragraphReturn")
                return false
            }
            let current = textView.attributedText.string as NSString
            guard range.location >= 0, range.length >= 0,
                  range.location <= current.length, range.length <= current.length - range.location,
                  replacementText.utf8.count <= 65_536, !replacementText.utf8.contains(0),
                  current.replacingCharacters(in: range, with: replacementText).utf8.count <= 65_536 else {
                capturedTextInput.refuseTextAction("bodyLimitOrSelection")
                return false
            }
            // UIKit owns the accepted text and IME. Do not turn its text into
            // an automatic Markdown, relation, mention, bookmark or block action.
            return true
        }
        if typeAhead?.hold(replacementText, range: range, in: textView) == true { return false }
        changeType = textView
            .textChangeType(changeTextRange: range, replacementText: replacementText)
        
        if mentionDetecter.removeMentionIfNeeded(textView: textView, replacementText: replacementText) {
            Task { @MainActor in
                if try await carryOrSync(textView.attributedText, focusAt: nil) { return }
                try await actionHandler.changeText(textView.attributedText.sendable(), blockId: info.id)
            }
            return false
        }

        if shouldCreateBookmark(textView: textView, replacementText: replacementText, range: range) {
            return false
        }

        if let markdownChange = markdownListener.markdownChange(
            textView: textView,
            replacementText: replacementText,
            range: range
        ) {
            if isVirtualUnmaterialized {
                handleVirtualMarkdownChange(markdownChange)
                return false
            }
            // These rewrite the row and move its caret when they return, so letters typed
            // meanwhile would be erased or left behind the caret.
            switch markdownChange {
            case let .turnInto(style, newText):
                guard let content = info.textContent, content.contentType != style else { return true }
                guard BlockRestrictionsBuilder.build(content:  info.content).canApplyTextStyle(style) else { return true }

                let held = typeAhead?.begin(in: textView)
                Task { @MainActor in
                    defer { finishTypeAhead(held) }
                    try await forkEmptyBlockIfNeeded(carrying: newText, focusAt: .beginning)
                    try await actionHandler.turnInto(style, blockId: info.id)
                    try await setNewText(attributedString: newText.sendable())
                    resetSubject.send(nil)
                    cursorManager.focus(in: textView, position: .beginning)
                }
            case let .addBlock(type, newText):
                let held = typeAhead?.begin(in: textView)
                Task { @MainActor in
                    defer { finishTypeAhead(held) }
                    try await forkEmptyBlockIfNeeded(carrying: newText, focusAt: .beginning)
                    try await setNewText(attributedString: newText.sendable())
                    try await actionHandler.addBlock(type, blockId: info.id, blockText: newText.sendable(), position: .top)
                    resetSubject.send(nil)
                    cursorManager.focus(in: textView, position: .beginning)
                }
            case let .addStyle(style, currentText, styleRange, focusRange):
                let held = typeAhead?.begin(in: textView)
                Task { @MainActor in
                    defer { finishTypeAhead(held) }
                    try await forkEmptyBlockIfNeeded(carrying: currentText, focusAt: .at(focusRange))
                    let newText = try await actionHandler.setTextStyle(
                        style,
                        range: styleRange,
                        blockId: info.id,
                        currentText: currentText.sendable(),
                        contentType: info.content.type
                    )
                    resetSubject.send(newText.value)
                    cursorManager.focus(in: textView, position: .at(focusRange))
                }
            }
            
            return false
                
        }

        return true
    }

    private func handleVirtualMarkdownChange(_ markdownChange: MarkdownChange) {
        // The placeholder cell keeps first responder through materialization, so the caret
        // correction happens synchronously right after the reset rewrite — the same way the
        // non-virtual markdown branches set it, not one round trip later. Caret tracking
        // has recorded a pre-markdown pending focus for this id; consumed by the reset's
        // configuration it would race the correction below, so drop it first.
        if cursorManager.blockFocus?.id == info.id {
            cursorManager.blockFocus = nil
        }
        switch markdownChange {
        case let .turnInto(style, newText):
            guard let content = info.textContent, content.contentType != style else { return }
            guard BlockRestrictionsBuilder.build(content: info.content).canApplyTextStyle(style) else { return }
            resetSubject.send(newText)
            cursorManager.focus(at: info.id, position: .beginning)
            Task { @MainActor in
                try await materializeVirtualBlock(carrying: newText, style: style)
            }
        case let .addBlock(type, newText):
            resetSubject.send(newText)
            cursorManager.focus(at: info.id, position: .beginning)
            Task { @MainActor in
                try await materializeVirtualBlock(carrying: newText)
                try await actionHandler.addBlock(type, blockId: info.id, blockText: newText.sendable(), position: .top)
            }
        case let .addStyle(style, currentText, styleRange, focusRange):
            let styledText = markupChanger.setMarkup(
                style,
                range: styleRange,
                attributedString: currentText,
                contentType: info.content.type
            )
            resetSubject.send(styledText)
            cursorManager.focus(at: info.id, position: .at(focusRange))
            Task { @MainActor in
                try await materializeVirtualBlock(carrying: styledText)
            }
        }
    }

    private func makeAttributedString(
        attributedText: NSAttributedString,
        replacementURL: URL?,
        replacementText: String,
        range: NSRange
    ) -> NSAttributedString {
        let newRange = NSRange(location: range.location, length: replacementText.count)
        let mutableAttributedString = attributedText.mutable
        mutableAttributedString.replaceCharacters(in: range, with: replacementText)
        
        guard let content = info.textContent else { return mutableAttributedString }

        let anytypeText = UIKitAnytypeText(
            attributedString: mutableAttributedString,
            style: content.contentType.uiFont,
            lineBreakModel: .byWordWrapping
        )
        
        if let replacementURL = replacementURL {
            anytypeText.apply(.link(replacementURL), range: newRange)
        }

        return NSAttributedString(attributedString: anytypeText.attrString)
    }

    private func shouldCreateBookmark(
        textView: UITextView,
        replacementText: String,
        range: NSRange
    ) -> Bool {
        guard isCreateBookmarkAvailableForBlock() else { return false }
        
        let originalAttributedString = textView.attributedText
        let trimmedText = replacementText.trimmed

        let urlString = trimmedText

        guard urlString.isValidURL(), let url = AnytypeURL(string: urlString) else {
            return false
        }

        // Link blocks can only target objects in the current space.
        // Cross-space links and self-links fall back to the standard menu.
        // Accept both anytype:// deep links and https://object.any.coop/... web links.
        let pastedObjectId: String? = parsedLocalObjectId(from: url.url)

        let options: [EditorContextualOption] = pastedObjectId != nil
            ? [.object, .createBookmark, .pasteAsLink, .pasteAsText]
            : [.createBookmark, .pasteAsLink, .pasteAsText]

        let newTextWithLink = makeAttributedString(
            attributedText: textView.attributedText,
            replacementURL: url.url,
            replacementText: replacementText.trimmed,
            range: range
        )
        
        Task { @MainActor in
            try await setNewText(attributedString: newTextWithLink.sendable())
            
            let replacementRange = NSRange(location: range.location, length: trimmedText.count)
            
            guard let textRect = textView.textRectForRange(range: replacementRange) else { return }
            
            let urlIputParameters = TextBlockURLInputParameters(
                textView: textView,
                rect: textRect,
                options: options) { [info, weak self] option in
                    switch option {
                    case .createBookmark:
                        let position: BlockPosition = textView.text == trimmedText ?
                            .replace : .bottom
                        
                        let safeSendableAttributedString = SafeSendable(value: originalAttributedString)
                        Task { @MainActor [weak self] in
                            try await self?.actionHandler.createAndFetchBookmark(
                                targetID: info.id,
                                position: position,
                                url: url
                            )
                            // For .replace the source block is destroyed, so restoring its text
                            // would target a nonexistent block (BlockTextSetText: not found).
                            if position == .bottom, let value = safeSendableAttributedString.value {
                                try await self?.setNewText(attributedString: value.sendable())
                            }
                        }
                    case .pasteAsLink:
                        break
                    case .pasteAsText:
                        let newText = self?.makeAttributedString(
                            attributedText: originalAttributedString ?? NSAttributedString(),
                            replacementURL: nil,
                            replacementText: replacementText.trimmed,
                            range: range
                        )
                        if let newText {
                            self?.setNewTextRefreshingLiveBlock(attributedString: newText)
                        }

                        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
                            SharingTip.didCopyText = true
                        }
                    case .object:
                        guard let pastedObjectId else { break }
                        let position: BlockPosition = textView.text == trimmedText ?
                            .replace : .bottom

                        let safeSendableAttributedString = SafeSendable(value: originalAttributedString)
                        Task { @MainActor [weak self] in
                            guard let self else { return }
                            do {
                                let details = try await self.objectDetails(forObjectId: pastedObjectId)
                                try await self.actionHandler.addLink(
                                    targetDetails: details,
                                    blockId: info.id,
                                    position: position,
                                    route: .clipboard
                                )
                                // For .replace the source block is destroyed; nothing to restore.
                                if position == .bottom, let value = safeSendableAttributedString.value {
                                    try await self.setNewText(attributedString: value.sendable())
                                }
                            } catch {
                                anytypeAssertionFailure(error.localizedDescription)
                            }
                        }
                    }
                }
                showURLBookmarkPopup(urlIputParameters)
        }
        
        return true
    }

    private func shouldPaste(range: NSRange, textView: UITextView) -> Bool {
        if refuseUncapturedMutation("paste") { return false }
        guard pasteboardService != nil else { return false }

        if pasteboardService?.hasValidURL == true {
            return true
        }

        if isVirtualUnmaterialized {
            Task { @MainActor in
                try await materializeVirtualBlock(carrying: textView.attributedText)
                performPaste(range: range, textView: textView)
            }
            return false
        }

        performPaste(range: range, textView: textView)
        return false
    }

    private func performPaste(range: NSRange, textView: UITextView) {
        guard let pasteboardService else { return }

        pasteboardService.pasteInsideBlock(objectId: document.objectId, spaceId: document.spaceId, focusedBlockId: info.id, range: range) { [weak self] in
            self?.showWaitingView(Loc.pasteProcessing)
        } completion: { [weak textView, weak self] pasteResult in
            // Before any early exit - a torn down text view must not strand the waiting popup
            defer {
                self?.hideWaitingView()
            }

            guard let textView else { return }

            guard let pasteResult = pasteResult else { return }

            if pasteResult.isSameBlockCaret || pasteResult.blockIds.isEmpty {
                let range = NSRange(location: pasteResult.caretPosition, length: 0)
                self?.cursorManager.focus(in: textView, position: .at(range))
            }

            SharingTip.didCopyText = true
        }
    }

    private func copy(range: NSRange) {
        guard !isVirtualUnmaterialized else { return }
        guard let pasteboardService else {
            onUnsupportedAction?("richPasteboard")
            return
        }
        AnytypeAnalytics.instance().logCopyBlock(countBlocks: 1)
        Task {
            try await pasteboardService.copy(document: document, blocksIds: [info.id], selectedTextRange: range)
        }
    }

    private func cut(range: NSRange) {
        if refuseUncapturedMutation("cut") { return }
        guard !isVirtualUnmaterialized else { return }
        guard let pasteboardService else {
            onUnsupportedAction?("richPasteboard")
            return
        }
        Task {
            try await pasteboardService.cut(document: document, blocksIds: [info.id], selectedTextRange: range)
        }
    }

    private func createEmptyBlock() {
        if refuseUncapturedMutation("createBlock") { return }
        guard !isVirtualUnmaterialized else { return }
        actionHandler.createEmptyBlock(parentId: info.id)
    }

    private func finishTypeAhead(_ held: UUID?, movesFocus: Bool = false) {
        guard let held else { return }
        typeAhead?.finish(held, movesFocus: movesFocus)
    }

    private func handleKeyboardAction(action: CustomTextView.KeyboardAction, textView: UITextView) {
        if let capturedTextInput {
            guard capturedTextInput.permitsAcceptedText(contextID: document.objectId, blockID: info.id) else {
                capturedTextInput.refuseTextAction("keyboardRowNotReady")
                return
            }
            let input = Result { try EditorCapturedKeyboardInput.capture(
                contextID: document.objectId, blockID: info.id, action: action, textView: textView) }
            let submission = input.flatMap { keyboard in
                Result { try capturedTextInput.captureKeyboardAction(keyboard) }
            }
            let task = textEditQueue.enqueue(mode: .mandatory) { [weak self] in
                guard let self else { return false }
                let keyboard = try input.get()
                guard document.objectId.utf8.elementsEqual(keyboard.input.contextID.utf8),
                      info.id.utf8.elementsEqual(keyboard.input.blockID.utf8) else {
                    throw EditorDocumentWriteError.rejected(.documentChanged)
                }
                return try await submission.get().dispatchAcceptedInput()
            }
            capturedTextInput.trackAcceptedTextTask(task)
            return
        }
        let heldKey = if case .delete = action { "" } else { "\n" }
        if typeAhead?.hold(heldKey, range: textView.selectedRange, in: textView) == true { return }
        var ancestor: UIView? = textView
        while ancestor != nil, !(ancestor is TextBlockContentView) {
            ancestor = ancestor?.superview
        }
        guard let row = ancestor as? TextBlockContentView,
              let lifetime = row.keyboardInputLifetime(
                for: textView, ownerIdentity: ObjectIdentifier(self), blockID: info.id),
              textView.isFirstResponder, textView.markedTextRange == nil else { return }

        // Freeze the accepted command before any await. A later keystroke or
        // selection move must not be overwritten by this command's old range.
        let text = NSAttributedString(attributedString: textView.attributedText)
        // Compare the original native markup, not theme/font-size decoration.
        // The converter enumerates a dictionary of range sets, so mark order
        // is not meaningful. Capturing now also freezes semantic-anchor links.
        let marks = Set(AttributedTextConverter.asMiddleware(attributedText: text).marks.marks)
        let selection = textView.selectedRange
        let generation = forkGeneration
        let capturedAction: CustomTextView.KeyboardAction
        switch action {
        case let .enterInside(string, range):
            capturedAction = .enterInside(string: NSAttributedString(attributedString: string), range)
        case let .enterAtTheEnd(string, range):
            capturedAction = .enterAtTheEnd(string: NSAttributedString(attributedString: string), range)
        default:
            capturedAction = action
        }
        if textEditQueue.hasPendingChanges, text.length > 0 {
            // Commit the accepted search buffer through the original serial writer.
            // Marked text was rejected above, so this cannot force an IME commit.
            enqueueTextChange(textView: textView, allowDeferral: false)
        }
        let held = typeAhead?.begin(in: textView)
        let enterMovesFocus = keyboardActionMovesFocus(capturedAction)
        // Backspace may also remove the empty row above and leave the caret here, which is known
        // only afterwards; waiting for a move that never comes would delay the held letters.
        let movesFocus = { @MainActor [cursorManager] in
            guard case .delete = capturedAction else { return enterMovesFocus }
            guard let request = cursorManager.blockFocus?.requestId else { return false }
            return request == cursorManager.focusRequestId
        }
        Task { @MainActor [weak self, weak row, weak textView, typeAhead] in
            var completed = false
            defer {
                if let held { typeAhead?.finish(held, movesFocus: completed && movesFocus()) }
            }
            guard let self, let row, let textView else { return }
            @MainActor func ownsInput() -> Bool {
                !Task.isCancelled && generation == forkGeneration &&
                document.isOpened && document.mode == .handling && !document.isLocked &&
                row.keyboardInputLifetime(for: textView, ownerIdentity: ObjectIdentifier(self), blockID: info.id) == lifetime
            }
            @MainActor func hasCurrentCommand() -> Bool {
                ownsInput() && textView.isFirstResponder &&
                textView.window?.isKeyWindow == true &&
                textView.window?.windowScene?.activationState == .foregroundActive &&
                textView.markedTextRange == nil && textView.selectedRange == selection &&
                textView.attributedText.string.utf8.elementsEqual(text.string.utf8) &&
                Set(AttributedTextConverter.asMiddleware(attributedText: textView.attributedText).marks.marks) == marks
            }
            guard hasCurrentCommand() else { return }
            try await textEditQueue.drain()
            guard hasCurrentCommand() else { return }
            if isVirtualUnmaterialized {
                if case .delete = capturedAction {
                    virtualBlockSession?.dismissAndFocusPreviousBlock()
                    completed = true
                    return
                }
                try await materializeVirtualBlock(carrying: text)
                guard hasCurrentCommand() else { return }
            }
            // A keyboard action racing ahead of the first keystroke's task can become the fork
            // initiator; carry a real focus so the caret survives either ordering. Actions that
            // set their own focus afterwards (split/merge) simply overwrite it.
            try await forkEmptyBlockIfNeeded(carrying: text, focusAt: endOfTextFocus(text))
            guard hasCurrentCommand() else { return }
            try await keyboardHandler.handle(
                info: info,
                textView: textView,
                action: capturedAction
            )
            completed = true

            // A successful Enter may legitimately move first responder to its
            // new row. Refresh only the still-owned original row, not its reuse.
            guard ownsInput() else { return }
            viewModel.map { collectionController.reconfigure(items: [.block($0)]) }
        }
    }

    /// Mirrors KeyboardActionHandler: a list row turns into plain text and keeps the caret, and
    /// Enter before the text adds a row above it.
    private func keyboardActionMovesFocus(_ action: CustomTextView.KeyboardAction) -> Bool {
        guard case let .text(text) = info.content else { return false }
        switch action {
        case .enterInside, .enterAtTheEnd:
            return true
        case .enterAtTheBegining:
            return false
        case .enterForEmpty:
            return !text.contentType.isList && info.childrenIds.isEmpty
        case .delete:
            return false
        }
    }

    private func textBlockSetNeedsLayout(textView: UITextView) {
        viewModel.map {
            collectionController.itemDidChangeFrame(item: .block($0))
        }
    }
    
    private func isCreateBookmarkAvailableForBlock() -> Bool {
        info.content.type != .text(.title) && info.content.type != .text(.description)
    }

    @MainActor
    private func textViewDidChangeText(textView: UITextView) {
        if capturedTextInput != nil {
            enqueueTextChange(textView: textView, allowDeferral: true)
            publishHostSelection(textView: textView, range: textView.selectedRange)
            return
        }
        changeType.map { accessoryViewStateManager.textDidChange(changeType: $0) }
        enqueueTextChange(textView: textView, allowDeferral: true)
        publishHostSelection(textView: textView, range: textView.selectedRange)
    }

    /// Capture the real native base before either of the original serial queues
    /// can suspend. Legacy Heart rows retain their existing identity-fork flow.
    /// A failed admission remains a dirty queued error; it never dispatches.
    private func captureTextDraft(_ text: SafeNSAttributedString) -> Result<String?, any Error> {
        guard let localTextDrafts else { return .success(nil) }
        return Result {
            let blockID = info.id
            try localTextDrafts.textWillEnqueue(contextId: document.objectId,
                blockId: blockID,
                text: AttributedTextConverter.asMiddleware(attributedText: text.value))
            return blockID
        }
    }

    private func validateCapturedTextDraft(_ capture: Result<String?, any Error>) throws {
        if let blockID = try capture.get() {
            guard info.id.utf8.elementsEqual(blockID.utf8) else {
                throw EditorDocumentWriteError.rejected(.documentChanged)
            }
        }
    }

    private func dispatchCapturedText(_ text: SafeNSAttributedString,
                                      capture: Result<String?, any Error>) async throws {
        if let blockID = try capture.get() {
            try validateCapturedTextDraft(capture)
            guard let capturedHandler = actionHandler as? any EditorCapturedTextActionHandling else {
                throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
            }
            try await capturedHandler.changeCapturedText(text, blockId: blockID)
        } else {
            try await actionHandler.changeText(text, blockId: info.id)
        }
    }

    private func canFinishEditing(blockID: String, text: SafeNSAttributedString) -> Bool {
        func matches(_ content: BlockText, _ snapshot: SafeNSAttributedString) -> Bool {
            let value = AttributedTextConverter.asMiddleware(attributedText: snapshot.value)
            // The converter enumerates dictionaries and sets, so equivalent marks can arrive reordered.
            return content.text.utf8.elementsEqual(value.text.utf8) &&
                Dictionary(grouping: content.marks.marks, by: { $0 }) == Dictionary(grouping: value.marks.marks, by: { $0 })
        }
        // Defocus during a failed first fill must not retry the identical replacement.
        if let failed = restoredForkTarget?.failed, failed.id == blockID,
           let prefix = failed.textContent, matches(prefix, text) { return false }
        // Defocus supersedes queued typing. Only a write that outlives its row needs the extra guard.
        if viewModel != nil { return true }
        guard document.isOpened, document.mode.isHandling, !document.isLocked, document.permissions.canEditBlocks,
              info.id == blockID || restoredForkTarget?.failed.id == blockID else { return false }
        if isVirtualUnmaterialized, virtualBlockSession?.blockId != info.id { return false }
        guard let current = document.infoContainer.get(id: info.id) else {
            // A virtual row can still create its minted ID after placeholder removal.
            return isVirtualUnmaterialized
        }
        guard let base = defocusBase, base.block.id == current.id,
              case let .text(content) = current.content, case let .text(initial) = base.block.content,
              content.contentType == initial.contentType else { return false }
        if let published = base.published { return matches(content, published) }
        return content.text.utf8.elementsEqual(initial.text.utf8) && content.marks == initial.marks
    }

    /// Capture UIKit's accepted edit synchronously. Re-reading a reused text view
    /// after suspension can read another row; dispatching one Task per key can
    /// also resume old snapshots out of order after the same native fork.
    private func enqueueTextChange(textView: UITextView, allowDeferral: Bool, endingEditing: Bool = false) {
        if let capturedTextInput {
            // A verified structural save can defocus/remove this original row.
            // Its old UIKit buffer is not a new accepted edit. The existing
            // pending/row readiness gate retains the first input instead.
            if !allowDeferral, !capturedTextInput.permitsAcceptedText(
                contextID: document.objectId, blockID: info.id) { return }
            let input = EditorCapturedTextInput.capture(contextID: document.objectId,
                blockID: info.id, textView: textView)
            let submission = Result { try capturedTextInput.captureAcceptedText(input) }
            let task = textEditQueue.enqueue { [weak self] in
                guard let self else { return false }
                guard document.objectId.utf8.elementsEqual(input.contextID.utf8),
                      info.id.utf8.elementsEqual(input.blockID.utf8) else {
                    throw EditorDocumentWriteError.rejected(.documentChanged)
                }
                // Never force a marked buffer through on defocus/structural
                // action. Only a later ACTUAL unmarked UIKit input may save it.
                return try await submission.get().dispatchAcceptedInput()
            }
            capturedTextInput.trackAcceptedTextTask(task)
            return
        }
        let text = textView.attributedText.sendable()
        let caret = textView.selectedRange
        let hasMarkedText = textView.markedTextRange != nil
        let draft = captureTextDraft(text)
        // The row may disappear while the last ordinary edit waits for its predecessor.
        if localTextDrafts == nil, defocusBase == nil { defocusBase = (info, nil) }
        let finishing = endingEditing && localTextDrafts == nil ? self : nil
        let blockID = info.id
        textEditQueue.enqueue { [weak self] in
            guard let self else { return false }
            if let finishing, !finishing.canFinishEditing(blockID: blockID, text: text) { return false }
            try validateCapturedTextDraft(draft)
            if localTextDrafts != nil, allowDeferral, hasMarkedText { return false }
            let generation = forkGeneration
            if isVirtualUnmaterialized {
                // Search sessions may open just after the delegate returns.
                if allowDeferral {
                    guard virtualBlockCanSyncTextChange(hasMarkedText: hasMarkedText, textLength: text.value.length) else { return false }
                }
                let carried = try await materializeVirtualBlock(carrying: text.value)
                guard generation == forkGeneration else { throw CancellationError() }
                if carried { return true }
            } else if allowDeferral, emptyBlockFork == nil, canForkEmptyBlockOnFill(text.value) {
                if hasMarkedText { return false }
                if case .search = accessoryState { return false }
            }
            let carried = try await forkEmptyBlockIfNeeded(carrying: text.value, focusAt: .at(caret))
            guard generation == forkGeneration else { throw CancellationError() }
            if carried { return true }
            if let finishing, !finishing.canFinishEditing(blockID: blockID, text: text) { return false }
            if localTextDrafts == nil { defocusBase = (info, text) }
            try await dispatchCapturedText(text, capture: draft)
            return true
        }
    }

    @MainActor
    private func textViewWillBeginEditing(textView: UITextView) {
        if !textEditQueue.hasPendingChanges { defocusBase = nil }
        collectionController.textBlockWillBeginEditing()
        accessoryViewStateManager.willBeginEditing(with: accessoryConfiguration(using: textView))
    }

    @MainActor
    private func textViewDidBeginEditing(textView: UITextView) {
        accessoryViewStateManager.didBeginEdition(with: accessoryConfiguration(using: textView))
        collectionController.textBlockDidBeginEditing(firstResponderView: textView)
        typeAhead?.didFocus(textView)
        publishHostSelection(textView: textView, range: textView.selectedRange, began: true)
    }

    @MainActor
    private func textViewDidEndEditing(textView: UITextView) {
        if textEditQueue.hasPendingChanges ||
            (isVirtualUnmaterialized && textView.attributedText.length > 0) {
            // Defocus commits a deferred composition/search buffer through the same
            // serial writer; it must not race another detached materialization task.
            enqueueTextChange(textView: textView, allowDeferral: false, endingEditing: true)
        } else if isVirtualUnmaterialized {
            virtualBlockSession?.dismiss()
        }
        let configuration = accessoryConfiguration(using: textView)

        collectionController.blockDidFinishEditing()
        accessoryViewStateManager.didEndEditing(with: configuration)
        hostInteraction?.textSelectionEnded(contextID: document.objectId,
            nativeBlockID: info.id, textView: textView)
    }

    @MainActor
    private func textViewDidChangeCaretPosition(textView: UITextView, range: NSRange) {
        // A cleared selection during the Enter handoff is not a restorable caret position.
        guard range.location != NSNotFound else { return }
        accessoryViewStateManager.selectionDidChange(range: range)
        // Selection is observed state, not a pending focus command. A native echo consumes
        // blockFocus during reconfiguration and would replay this old offset while typing.
        cursorManager.didChangeCursorPosition(at: info.id, position: .at(range))
        publishHostSelection(textView: textView, range: range)
    }

    private func publishHostSelection(textView: UITextView, range: NSRange, began: Bool = false) {
        guard !isVirtualUnmaterialized else { return }
        if began {
            hostInteraction?.textSelectionBegan(contextID: document.objectId,
                nativeBlockID: info.id, textView: textView, rangeUTF16: range)
        } else {
            hostInteraction?.textSelectionChanged(contextID: document.objectId,
                nativeBlockID: info.id, textView: textView, rangeUTF16: range)
        }
    }

    private func toggleCheckBox() {
        if capturedRichCommands != nil {
            guard let content = info.textContent else { return }
            enqueueCapturedRich(.checked(!content.checked), textView: nil)
            return
        }
        if refuseUncapturedMutation("checked") { return }
        guard !isVirtualUnmaterialized else { return }
        guard let content = info.textContent else { return }
        actionHandler.checkbox(selected: !content.checked, blockId: info.id)
    }

    private func toggleDropdownView() {
        if refuseUncapturedMutation("toggle") { return }
        guard !isVirtualUnmaterialized else { return }
        info.toggle()
        actionHandler.toggle(blockId: info.id)
        viewModel.map { collectionController.reconfigure(items: [.block($0)]) }
    }

    private func objectDetails(forObjectId objectId: String) async throws -> ObjectDetails {
        guard linkToSearchHelper != nil, deepLinkParser != nil, universalLinkParser != nil else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        if let cached = document.detailsStorage.get(id: objectId) {
            return cached
        }
        let results = try await searchService.searchObjects(spaceId: document.spaceId, objectIds: [objectId])
        guard let details = results.first else {
            throw CommonError.undefined
        }
        return details
    }

    private func parsedLocalObjectId(from url: URL) -> String? {
        guard let deepLinkParser, let universalLinkParser else { return nil }
        // Web link form (https://object.any.coop/...) is what desktop and iOS share/copy generate,
        // so it covers nearly every real paste. Fall back to anytype:// deep link form only if the
        // web parser didn't recognize the URL at all (rare edge case — internal scheme rarely ends
        // up on the clipboard).
        let candidate: (objectId: String, spaceId: String)? = {
            if let universalLink = universalLinkParser.parse(url: url) {
                if case let .object(objectId, spaceId, _, _) = universalLink {
                    return (objectId, spaceId)
                }
                return nil
            }
            if let deepLink = deepLinkParser.parse(url: url),
               case let .object(objectId, spaceId, _, _) = deepLink {
                return (objectId, spaceId)
            }
            return nil
        }()
        guard let candidate,
              candidate.spaceId == document.spaceId,
              candidate.objectId != document.objectId else {
            return nil
        }
        return candidate.objectId
    }
}

extension TextBlockActionHandler: AccessoryViewOutput, EditorCapturedRichAccessoryHandling {
    var usesCapturedRichAccessory: Bool { capturedRichCommands != nil }

    func permitsCapturedRichMarkup(_ markup: MarkupType) -> Bool {
        (hostInteraction?.permits(.richTextFormatting) ?? true) &&
            (capturedRichCommands?.permitsRichCommand(.format(markup), blockIDs: [info.id]) ?? false)
    }

    func enqueueCapturedRichMarkup(_ markup: MarkupType, textView: UITextView) {
        guard permitsCapturedRichMarkup(markup) else {
            capturedRichCommands?.refuseRichCommand("markupRowNotReady"); return
        }
        enqueueCapturedRich(.format(markup), textView: textView)
    }

    func refuseCapturedRichAccessory(_ action: String) { capturedRichCommands?.refuseRichCommand(action) }
    @MainActor
    func showLinkToSearch(range: NSRange, text: NSAttributedString) {
        if refuseUncapturedMutation("objectLink") { return }
        guard !isVirtualUnmaterialized else { return }
        guard let linkToSearchHelper else {
            onUnsupportedAction?("objectLinks")
            return
        }
        linkToSearchHelper.showLinkToSearch(
            range: range,
            text: text,
            delegate: self,
            document: document,
            markupChanger: markupChanger,
            info: info
        )
    }
    
    // MARK: - LinkToSearchDelegate
    
    func updateTextForLinkToObject(newText: NSAttributedString, range: NSRange, originalText: NSAttributedString) {
        setNewTextSync(attributedString: newText)
    }
    
    func updateTextForLinkToUrl(newText: NSAttributedString, range: NSRange, originalText: NSAttributedString) {
        setNewTextSync(attributedString: newText)
    }
    
    func removeLink(markup: MarkupType, newText: NSAttributedString, range: NSRange, originalText: NSAttributedString) {
        setNewTextSync(attributedString: newText)
    }
    
    func openLinkToObject(data: LinkToObjectSearchModuleData) {
        openLinkToObject(data)
    }
    
    func setNewText(attributedString: SafeNSAttributedString) async throws {
        let generation = forkGeneration
        let task = enqueueNewText(attributedString: attributedString)
        try await finishNewText(task, generation: generation)
    }

    /// Accept an explicit replacement before notifying synchronous subscribers.
    /// Link callbacks use this same entry point before their first Task suspension.
    private func enqueueNewText(attributedString: SafeNSAttributedString) -> Task<Void, any Error> {
        if let capturedTextInput {
            capturedTextInput.refuseTextAction("programmaticTextReplacement")
            let task = textEditQueue.enqueue {
                throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
            }
            capturedTextInput.trackAcceptedTextTask(task)
            return task
        }
        let draft = captureTextDraft(attributedString)
        let task = textEditQueue.enqueue { [weak self] in
            guard let self else { return false }
            try validateCapturedTextDraft(draft)
            if try await carryOrSync(attributedString.value, focusAt: endOfTextFocus(attributedString.value)) { return true }
            try await dispatchCapturedText(attributedString, capture: draft)
            return true
        }
        resetSubject.send(attributedString.value)
        return task
    }

    private func finishNewText(_ task: Task<Void, any Error>, generation: Int) async throws {
        try await task.value
        try await textEditQueue.drain()
        guard forkGeneration == generation else { return }
        viewModel.map { collectionController.itemDidChangeFrame(item: .block($0)) }
    }

    func changeText(attributedString: SafeNSAttributedString) {
        if refuseUncapturedMutation("textWithoutCapturedSelectionAndIME") { return }
        let draft = captureTextDraft(attributedString)
        textEditQueue.enqueue { [weak self] in
            guard let self else { return false }
            try validateCapturedTextDraft(draft)
            if try await carryOrSync(attributedString.value, focusAt: nil) { return true }
            try await dispatchCapturedText(attributedString, capture: draft)
            return true
        }
    }
    
    func didSelectAddMention(
        _ mention: MentionObject,
        at position: Int,
        attributedString: SafeNSAttributedString
    ) async throws {
        guard let textContent = info.textContent else { return }
        
        let mutableString = NSMutableAttributedString(attributedString: attributedString.value)
        
        mutableString.replaceCharacters(in: .init(location: position, length: 0), with: mention.name)
        
        let anytypeText = UIKitAnytypeText(
            attributedString: mutableString,
            style: textContent.contentType.uiFont,
            lineBreakModel: .byWordWrapping
        )
        
        anytypeText.apply(.mention(mention), range: .init(location: position, length: mention.name.utf16.count))
        anytypeText.appendSpace()
        
        let newAttributedString = anytypeText.attrString
                
        try await setNewText(attributedString: newAttributedString.sendable())
        cursorManager.focus(at: info.id, position: .at(.init(location: position + mention.name.utf16.count + 2, length: 0)))
    }
    
    func didSelectSlashAction(
        _ action: SlashAction,
        at position: Int,
        textView: UITextView?
    ) async throws {
        if refuseUncapturedMutation("slashAction") {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        // setNewText normally materializes first; this covers actions reached without it.
        _ = try await carryOrSync(textView?.attributedText ?? NSAttributedString(), focusAt: nil)
        try await slashMenuActionHandler.handle(
            action,
            textView: textView,
            blockInformation: info,
            modifiedStringHandler: { [weak resetSubject] modifiedAttributedString in
                resetSubject?.send(modifiedAttributedString?.value)
            }
        )
    }
    
    func didSelectEditButton() {
        if isVirtualUnmaterialized {
            Task { @MainActor in
                try await materializeVirtualBlock(carrying: NSAttributedString())
                onEnterSelectionMode(info)
            }
            return
        }
        onEnterSelectionMode(info)
    }

    func didSelectShowStyleMenu() {
        if let route = capturedRichCommands {
            guard !isVirtualUnmaterialized,
                  route.permitsRichCommand(.style(.text), blockIDs: [info.id]) ||
                    route.permitsRichCommand(.style(.header), blockIDs: [info.id]) else {
                route.refuseRichCommand("styleRowNotReady"); return
            }
            onShowStyleMenu(info)
            return
        }
        if refuseUncapturedMutation("style") { return }
        if isVirtualUnmaterialized {
            Task { @MainActor in
                try await materializeVirtualBlock(carrying: NSAttributedString())
                onShowStyleMenu(info)
            }
            return
        }
        onShowStyleMenu(info)
    }

    func didSelectUndoRedo() {
        if refuseUncapturedMutation("undoRedo") { return }
        onSelectUndoRedo()
    }

    func didSelectDeleteBlock() {
        if capturedRichCommands != nil {
            enqueueCapturedRich(.remove, textView: nil)
            return
        }
        if refuseUncapturedMutation("deleteBlock") { return }
        if isVirtualUnmaterialized {
            virtualBlockSession?.dismissAndFocusPreviousBlock()
            return
        }
        onDeleteBlock(info)
    }

    func didSelectIndentLeft() {
        if refuseUncapturedMutation("indentLeft") { return }
        guard !isVirtualUnmaterialized else { return }
        onIndentLeft(info)
    }

    func didSelectIndentRight() {
        if refuseUncapturedMutation("indentRight") { return }
        guard !isVirtualUnmaterialized else { return }
        onIndentRight(info)
    }

    private func setNewTextSync(attributedString: NSAttributedString) {
        let generation = forkGeneration
        let task = enqueueNewText(attributedString: attributedString.sendable())
        Task { try await finishNewText(task, generation: generation) }
    }

    /// Like `setNewTextSync`, but after the write refreshes the live cell for the current block id.
    /// The paste-menu callbacks can outlive this handler's cell: an ignoreCache rebuild rewires the
    /// cell to a fresh handler, after which this handler's `resetSubject` reaches nothing.
    /// Reconfiguring the live cell from the freshly written model both shows the new value and
    /// re-syncs its text view, so the next keystroke cannot read the stale link back and overwrite
    /// the plain text.
    private func setNewTextRefreshingLiveBlock(attributedString: NSAttributedString) {
        let generation = forkGeneration
        let task = enqueueNewText(attributedString: attributedString.sendable())
        Task { @MainActor in
            try await finishNewText(task, generation: generation)
            guard forkGeneration == generation else { return }
            reconfigureLiveBlock(info.id)
        }
    }
}
