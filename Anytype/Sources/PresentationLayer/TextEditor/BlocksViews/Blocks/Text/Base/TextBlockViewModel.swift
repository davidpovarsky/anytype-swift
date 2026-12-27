import Combine
import UIKit
import Services

// TODO: Delete it. Use document subscription in blocks
final class BlockModelInfomationProvider: @unchecked Sendable {
    @Published private(set) var info: BlockInformation
    
    private let document: any BaseDocumentProtocol
    private var subscription: AnyCancellable?
    private let publicationLifetime: EditorDocumentWriteLifetime?
    
    init(
        document: some BaseDocumentProtocol,
        info: BlockInformation,
        publicationLifetime: EditorDocumentWriteLifetime? = nil
    ) {
        self.document = document
        self.info = info
        self.publicationLifetime = publicationLifetime
        
        setupPublisher()
    }
    
    private func setupPublisher() {
        // An Any projection has its own original document lifetime. It must not
        // consult a thread-local Heart semantic publication fence.
        if let publicationLifetime {
            guard let token = publicationLifetime.token() else {
                subscription = nil
                return
            }
            let blockID = info.id
            subscription = document.subscribeForBlockInfo(blockId: blockID)
                .sinkOnMain { [weak self] updated in
                    guard let self,
                          publicationLifetime.isCurrent(token),
                          self.document.isOpened,
                          self.info.id.utf8.elementsEqual(blockID.utf8),
                          updated.id.utf8.elementsEqual(blockID.utf8) else { return }
                    self.info = updated
                }
            return
        }
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
        let blockID = info.id
        subscription = document.subscribeForBlockInfo(blockId: blockID)
            .pinkhaSinkSemanticUpdates(spaceID: document.spaceId, objectID: document.objectId,
                ownerIsCurrent: { [weak self] in
                    guard let self else { return false }
                    return self.document.isOpened && self.info.id.utf8.elementsEqual(blockID.utf8)
                }, receiveValue: { [weak self] in self?.info = $0 })
#else
        subscription = document.subscribeForBlockInfo(blockId: info.id)
            .sinkOnMain { [weak self] in self?.info = $0 }
#endif
    }

    /// Points this provider at the block that replaced `info.id` in place (empty-block
    /// identity fork). The old subscription targets a deleted id and would never fire again.
    func rebind(to info: BlockInformation) {
        self.info = info
        setupPublisher()
    }
}

@MainActor
final class TextBlockViewModel: BlockViewModelProtocol {
    enum Style {
        case none
        case todo
    }
    
    nonisolated var info: BlockInformation { blockInformationProvider.info }
    private let blockInformationProvider: BlockModelInfomationProvider
    private var document: any BaseDocumentProtocol
    private var style: Style = .none
    
    private var content: BlockText = .empty(contentType: .text)
    private var anytypeText: UIKitAnytypeText?
    
    private let actionHandler: any TextBlockActionHandlerProtocol
    var mergeHandler: TextBlockActionHandler? { actionHandler as? TextBlockActionHandler }
    private var customBackgroundColor: UIColor?
    private var cursorManager: EditorCursorManager
    
    let className = "TextBlockViewModel"
    // The row this model renders into, fixed for the model's lifetime: the block id it was
    // built for, resolved through fork aliases (BlockRowIdentityMap). Kept stable across
    // rebind(to:) so the diffable identifier — and with it the live cell and its keyboard
    // input session — survives the in-place id change of the empty-block identity fork.
    nonisolated let rowIdentity: String

    nonisolated var hashable: AnyHashable { className + rowIdentity }

    private var cancellables = [AnyCancellable]()


    init(
        document: some BaseDocumentProtocol,
        blockInformationProvider: BlockModelInfomationProvider,
        actionHandler: some TextBlockActionHandlerProtocol,
        cursorManager: EditorCursorManager,
        rowIdentity: String,
        customBackgroundColor: UIColor? = nil,
        collectionController: EditorBlockCollectionController? = nil
    ) {
        self.blockInformationProvider = blockInformationProvider
        self.document = document
        self.actionHandler = actionHandler
        self.cursorManager = cursorManager
        self.rowIdentity = rowIdentity
        self.customBackgroundColor = customBackgroundColor

        document.detailsPublisher.receiveOnMain().sink { [weak self] objectDetails in
            guard let self, let collectionController else { return }
            let newStyle = styleFromDetails(objectDetails: objectDetails)
            if style != newStyle {
                style = newStyle
                collectionController.reconfigure(items: [.block(self)])
            }
        }.store(in: &cancellables)
    }

    func set(focus: BlockFocusPosition) {
        cursorManager.focus(at: info.id, position: focus)
    }

    /// Rebinds this row to the block that replaced its current one in place. The instance —
    /// and with it the diffable identifier (`rowIdentity`) and the live cell wired to its
    /// action handler — stays; only the backing block changes. The handler rebinds its own
    /// `info` at fork initiation.
    func rebind(to info: BlockInformation) {
        blockInformationProvider.rebind(to: info)
    }

    /// Inverse of `rebind(to:)`: the replaced block is back (undo restored it, or the replace
    /// RPC failed) and this row must carry it again. The handler's fork points at the
    /// now-nonexistent id and is reset so a later first fill forks fresh instead of routing
    /// edits to that id.
    func rebindAfterIdentityUndo(to info: BlockInformation) {
        blockInformationProvider.rebind(to: info)
        actionHandler.info = info
        actionHandler.resetEmptyBlockFork()
    }

    /// Changes the current native disclosure through this row's existing action.
    /// The result reports expansion state; callers still await the rendered child row.
    @discardableResult
    func pinkhaSetDisclosureExpanded(_ expanded: Bool) -> Bool {
        guard document.isOpened, document.mode.isHandling,
              let current = document.infoContainer.get(id: info.id),
              case let .text(text) = current.content,
              !current.childrenIds.isEmpty else { return false }
        switch text.contentType {
        case .toggle, .toggleHeader, .toggleHeader2, .toggleHeader3:
            break
        default:
            return false
        }
        guard current.isToggled != expanded else { return true }
        actionHandler.info = current
        actionHandler.textBlockActions().toggleDropDown()
        return document.infoContainer.get(id: current.id)?.isToggled == expanded
    }

    func didSelectRowInTableView(editorEditingState: EditorEditingState) {}
    
    func textBlockContentConfiguration(
        attributedString: NSAttributedString? = nil,
        takesFocus: Bool = true
    ) -> TextBlockContentConfiguration {
        guard let info = document.infoContainer.get(id: blockInformationProvider.info.id),
              case let .text(content) = info.content else {
            return .empty
        }
        
        actionHandler.info = info

        
        let isCheckable = content.contentType == .title ? style == .todo : false
        let anytypeText = content.anytypeText(document: document)
        self.anytypeText = anytypeText
        let pinkhaWritingContext = PinkhaTextDirectionUIKitAdapter.context(
            document: document,
            info: info,
            text: anytypeText.attrString.string
        )
        
        let attributes: [NSAttributedString.Key: Any] = [
            .font: anytypeText.anytypeFont.uiKitFont,
            .foregroundColor: UIColor.Text.tertiary,
        ]
        
        let initialFocus = takesFocus ? cursorManager.consumeBlockFocus(for: info.id) : nil
        
        let contentConfiguration = TextBlockContentConfiguration(
            blockId: info.id,
            content: content,
            attributedString: (attributedString ?? anytypeText.attrString),
            placeholderAttributes: attributes,
            typingAttributes: { [weak self] cursorPosition in
                self?.anytypeText?.typingAttributes(for: cursorPosition) ?? [:]
            },
            textContainerInsets: .init(
                top: anytypeText.verticalSpacing,
                left: 0,
                bottom: anytypeText.verticalSpacing,
                right: 0
            ),
            alignment: blockAlignment(blockText: content, info: info).asNSTextAlignment,
            pinkhaWritingContext: pinkhaWritingContext,
            pinkhaFootnoteContext: .init(spaceID: document.spaceId, objectID: document.objectId),
            isCheckable: isCheckable,
            isToggled: info.isToggled,
            isChecked: content.checked,
            shouldDisplayPlaceholder: info.isToggled && info.childrenIds.isEmpty, 
            initialBlockFocusPosition: initialFocus?.position,
            initialFocusRequestId: initialFocus?.requestId,
            focusContext: cursorManager,
            focusPublisher: takesFocus ? actionHandler.focusSubject.eraseToAnyPublisher() : .empty(),
            resetPublisher: takesFocus ? actionHandler.resetSubject
                .map { [weak self] attributedString in
                    self?.textBlockContentConfiguration(attributedString: attributedString)
                }
                .eraseToAnyPublisher() : .empty(),
            actions: actionHandler.textBlockActions(),
            hasPendingLocalTextChanges: { [weak actionHandler] in
                actionHandler?.hasPendingTextChanges ?? false
            },
            inputOwnerIdentity: ObjectIdentifier(actionHandler),
            isExplicitTextReplacement: attributedString != nil,
            isTextReadOnly: (document as? any EditorTextRowReadOnlyProviding)?.isTextRowReadOnly(info.id) ?? false
        )

        return contentConfiguration
    }
    
    private func blockAlignment(blockText: BlockText, info: BlockInformation) -> LayoutAlignment {
        if blockText.contentType == .title, let details = document.details {
            return details.objectAlignValue // we use alignment from type for title
        } else {
            return info.horizontalAlignment
        }
    }
    
    func makeContentConfiguration(maxWidth _ : CGFloat) -> any UIContentConfiguration {
        let contentConfiguration = textBlockContentConfiguration()
        
        let isDragConfigurationAvailable =
        content.contentType != .description && content.contentType != .title
        
        let backgroundColor = info.backgroundColor?.backgroundColor.color
                                ?? contentConfiguration.content.defaultBackgroundColor
        
        let info = blockInformationProvider.info
        return contentConfiguration.cellBlockConfiguration(
            dragConfiguration: isDragConfigurationAvailable ? .init(id: info.id) : nil,
            styleConfiguration: CellStyleConfiguration(backgroundColor: backgroundColor)
        )
    }
    
    func makeSpreadsheetConfiguration() -> any UIContentConfiguration {
        spreadsheetConfiguration(takesFocus: true)
    }

    /// The table measures its rows before it shows them. The measured cell must leave the caret
    /// request for the real one.
    func makeSpreadsheetMeasuringConfiguration() -> any UIContentConfiguration {
        spreadsheetConfiguration(takesFocus: false)
    }

    private func spreadsheetConfiguration(takesFocus: Bool) -> any UIContentConfiguration {
        let info = blockInformationProvider.info
        
        let color: UIColor = info.configurationData.backgroundColor.map { UIColor.VeryLight.uiColor(from: $0) }
        ?? customBackgroundColor
        ?? .Background.primary
        
        return textBlockContentConfiguration(takesFocus: takesFocus)
            .spreadsheetConfiguration(
                dragConfiguration: .init(id: info.id),
                styleConfiguration: CellStyleConfiguration(backgroundColor: color)
            )
    }
    
    private func styleFromDetails(objectDetails: ObjectDetails?) -> Style {
        guard let objectDetails else { return .none }
        return objectDetails.resolvedLayoutValue == .todo ? .todo : .none
    }
}
