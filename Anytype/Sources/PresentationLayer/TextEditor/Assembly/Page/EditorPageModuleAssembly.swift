import Foundation
import SwiftUI
import Services

@MainActor
protocol EditorPageModuleAssemblyProtocol: AnyObject {
    func buildStateModel(
        data: EditorPageObject,
        output: (any EditorPageModuleOutput)?,
        showHeader: Bool,
        torahSession: TorahEditorSession?
    ) -> EditorPageViewState
}

@MainActor
final class EditorPageModuleAssembly: EditorPageModuleAssemblyProtocol {
    
    private lazy var documentService: any OpenedDocumentsProviderProtocol = Container.shared.openedDocumentProvider()
    
    nonisolated init() {}
    
    func buildStateModel(
        data: EditorPageObject,
        output: (any EditorPageModuleOutput)?,
        showHeader: Bool,
        torahSession: TorahEditorSession?
    ) -> EditorPageViewState {
        let document = documentService.document(
            objectId: data.objectId, spaceId: data.spaceId, mode: data.mode
        )
        let state = buildStateModel(data: data, document: document,
            serviceDependencies: nil, output: output, showHeader: showHeader,
            torahSession: torahSession)
        // The document may still be loading here; the model binds after its open.
        state.model.installOrdinaryReadOnlyAccess(.init(data: data, document: document))
        return state
    }

    /// Reuses the current original controller, text cells, selection, toolbar
    /// and table renderer with an explicitly prepared, opened document. This
    /// route never asks the global opened-document provider for a second owner.
    /// The supplied write owner and services must belong to that exact document.
    func buildStateModel(
        data: EditorPageObject,
        preparedDocument: any BaseDocumentProtocol,
        owner: EditorDocumentWriteOwner,
        serviceDependencies: EditorPageServiceDependencies,
        output: (any EditorPageModuleOutput)?,
        showHeader: Bool,
        torahSession: TorahEditorSession?
    ) throws -> EditorPageViewState {
        try PreparedEditorPageDocument.validate(data: data, document: preparedDocument)
        try owner.validateDocument(preparedDocument)
        let state = buildStateModel(data: data, document: preparedDocument,
            serviceDependencies: serviceDependencies, output: output,
            showHeader: showHeader, torahSession: torahSession)
        do {
            try state.model.bindPinkhaOriginalWriteOwner(owner)
        } catch EditorDocumentWriteError.rejected(.unqualifiedDispatch) {
            // The managed provider can own its native lifetime without an
            // original RPC source binding. Keep its original renderer usable;
            // downstream authoring remains unavailable for that writer.
        }
        try owner.validateDocument(preparedDocument)
        return state
    }

    private func buildStateModel(
        data: EditorPageObject,
        document: any BaseDocumentProtocol,
        serviceDependencies: EditorPageServiceDependencies?,
        output: (any EditorPageModuleOutput)?,
        showHeader: Bool,
        torahSession: TorahEditorSession?
    ) -> EditorPageViewState {
        let simpleTableMenuViewModel = SimpleTableMenuViewModel()
        let blocksOptionViewModel = SelectionOptionsViewModel(itemProvider: nil)
        
        let blocksSelectionOverlayView = buildBlocksSelectionOverlayView(
            simleTableMenuViewModel: simpleTableMenuViewModel,
            blockOptionsViewViewModel: blocksOptionViewModel
        )

        let bottomNavigationManager = EditorBottomNavigationManager()
        
        let controller = EditorPageController(
            blocksSelectionOverlayView: blocksSelectionOverlayView,
            bottomNavigationManager: bottomNavigationManager,
            showHeader: showHeader,
            preparedPresentation: serviceDependencies?.presentation
        )

        let router = EditorRouter(
            viewController: controller,
            document: document,
            output: output,
            serviceDependencies: serviceDependencies
        )

        let viewModel = buildViewModel(
            scrollView: controller.collectionView,
            viewInput: controller,
            document: document,
            router: router,
            blocksOptionViewModel: blocksOptionViewModel,
            simpleTableMenuViewModel: simpleTableMenuViewModel,
            blocksSelectionOverlayViewModel: blocksSelectionOverlayView.viewModel,
            bottomNavigationManager: bottomNavigationManager,
            configuration: EditorPageViewModelConfiguration(
                blockId: data.blockId,
                usecase: data.usecase,
                quickCapture: data.quickCapture,
                headerHint: data.headerHint
            ),
            torahSession: torahSession,
            output: output,
            serviceDependencies: serviceDependencies
        )

        bottomNavigationManager.output = viewModel

        controller.viewModel = viewModel
        
        return EditorPageViewState(viewController: controller, model: viewModel)
    }
    
    private func buildViewModel(
        scrollView: UIScrollView,
        viewInput: some EditorPageViewInput,
        document: some BaseDocumentProtocol,
        router: EditorRouter,
        blocksOptionViewModel: SelectionOptionsViewModel,
        simpleTableMenuViewModel: SimpleTableMenuViewModel,
        blocksSelectionOverlayViewModel: BlocksSelectionOverlayViewModel,
        bottomNavigationManager: some EditorBottomNavigationManagerProtocol,
        configuration: EditorPageViewModelConfiguration,
        torahSession: TorahEditorSession?,
        output: (any EditorPageModuleOutput)?,
        serviceDependencies: EditorPageServiceDependencies?
    ) -> EditorPageViewModel {
        let modelsHolder = EditorMainItemModelsHolder()
        let markupChanger = BlockMarkupChanger()
        let focusSubjectHolder = FocusSubjectsHolder()
        let rowIdentityMap = BlockRowIdentityMap()
        let blockCollectionController = EditorBlockCollectionController(viewInput: viewInput)

        let cursorManager = EditorCursorManager(
            focusSubjectHolder: focusSubjectHolder,
            focusPolicy: configuration.quickCapture ? .continueWriting : .firstEmptyTextBlock
        )
        if let captured = serviceDependencies?.localTextDrafts as? any EditorCapturedTextInputHandling {
            captured.setVerifiedKeyboardFocus { [weak cursorManager] blockID, range in
                // Preserve the original pending-focus path for a just-born row
                // whose view has not subscribed when the native ACK arrives.
                cursorManager?.blockFocus = BlockFocus(id: blockID, position: .at(range))
                cursorManager?.applyCurrentFocus(shouldInvalidateFocus: false)
            }
        }
        let forkRebinder = BlockForkRebinder(
            modelsHolder: modelsHolder,
            rowIdentityMap: rowIdentityMap,
            infoContainer: document.infoContainer,
            focusSubjectHolder: focusSubjectHolder,
            cursorManager: cursorManager,
            collectionController: blockCollectionController
        )
        let blockActionService = BlockActionService(
            documentId: document.objectId,
            modelsHolder: modelsHolder,
            cursorManager: cursorManager,
            serviceDependencies: serviceDependencies
        )
        let keyboardHandler = KeyboardActionHandler(
            documentId: document.objectId,
            spaceId: document.spaceId,
            service: blockActionService,
            toggleStorage: ToggleStorage.shared,
            container: document.infoContainer,
            modelsHolder: modelsHolder,
            editorCollectionController: .init(viewInput: viewInput),
            serviceDependencies: serviceDependencies
        )
        
        let actionHandler = BlockActionHandler(
            document: document,
            markupChanger: markupChanger,
            service: blockActionService,
            serviceDependencies: serviceDependencies
        )
        
        let blocksStateManager = EditorPageBlocksStateManager(
            document: document,
            modelsHolder: modelsHolder,
            blocksSelectionOverlayViewModel: blocksSelectionOverlayViewModel,
            actionHandler: actionHandler,
            router: router,
            initialEditingState: document.mode.isHandling ? .editing : .readonly,
            viewInput: viewInput,
            bottomNavigationManager: bottomNavigationManager,
            torahSession: torahSession,
            serviceDependencies: serviceDependencies
        )
 
        let accessoryState = AccessoryViewBuilder.accessoryState(
            actionHandler: actionHandler,
            router: router,
            document: document,
            quickCapture: configuration.quickCapture,
            serviceDependencies: serviceDependencies
        )
        
        let markdownListener = MarkdownListenerImpl(
            internalListeners: [
                BeginingOfTextMarkdownListener(),
                InlineMarkdownListener()
            ]
        )
        
        let headerModel = ObjectHeaderViewModel(
            document: document,
            targetObjectId: document.objectId,
            configuration: configuration,
            output: output,
            serviceDependencies: serviceDependencies
        )
        setupHeaderModelActions(headerModel: headerModel, using: router)
        
        let responderScrollViewHelper = ResponderScrollViewHelper(scrollView: scrollView)
        
        let simpleTableDependenciesBuilder = SimpleTableDependenciesBuilder(
            document: document,
            router: router,
            handler: actionHandler,
            markdownListener: markdownListener,
            focusSubjectHolder: focusSubjectHolder,
            mainEditorSelectionManager: blocksStateManager,
            responderScrollViewHelper: responderScrollViewHelper,
            accessoryStateManager: accessoryState.0,
            moduleOutput: output,
            serviceDependencies: serviceDependencies
        )
        
        let mediaBlockActionsProvider = MediaBlockActionsProvider(
            handler: actionHandler,
            router: router
        )
        
        let slashMenuActionHandler = SlashMenuActionHandler(
            document: document,
            actionHandler: actionHandler,
            router: router,
            cursorManager: cursorManager,
            mediaBlockActionsProvider: mediaBlockActionsProvider,
            serviceDependencies: serviceDependencies
        )
        
        let blocksConverter = BlockViewModelBuilder(
            document: document,
            handler: actionHandler,
            router: router,
            markdownListener: markdownListener,
            simpleTableDependenciesBuilder: simpleTableDependenciesBuilder,
            subjectsHolder: focusSubjectHolder,
            infoContainer: document.infoContainer,
            modelsHolder: modelsHolder,
            rowIdentityMap: rowIdentityMap,
            forkRebinder: forkRebinder,
            blockCollectionController: blockCollectionController,
            accessoryStateManager: accessoryState.0,
            cursorManager: cursorManager,
            keyboardActionHandler: keyboardHandler,
            markupChanger: BlockMarkupChanger(),
            slashMenuActionHandler: slashMenuActionHandler,
            mediaBlockActionsProvider: mediaBlockActionsProvider,
            editorPageBlocksStateManager: blocksStateManager,
            torahSession: torahSession,
            output: output,
            serviceDependencies: serviceDependencies
        )
        
        blocksStateManager.blocksSelectionOverlayViewModel = blocksSelectionOverlayViewModel
        blocksStateManager.blocksOptionViewModel = blocksOptionViewModel
        
        let editorPageTemplatesHandler = EditorPageTemplatesHandler()
        
        let viewModel = EditorPageViewModel(
            document: document,
            viewInput: viewInput,
            router: router,
            modelsHolder: modelsHolder,
            blockBuilder: blocksConverter,
            forkRebinder: forkRebinder,
            actionHandler: actionHandler,
            headerModel: headerModel,
            blocksStateManager: blocksStateManager,
            cursorManager: cursorManager,
            editorPageTemplatesHandler: editorPageTemplatesHandler,
            configuration: configuration,
            blockActionService: blockActionService,
            torahSession: torahSession,
            output: output,
            serviceDependencies: serviceDependencies
        )

        accessoryState.1.onTypeSelected = { [weak viewModel, hostInteraction = serviceDependencies?.hostInteraction] typeSelection in
            Task {
                guard hostInteraction?.permits(.changeObjectType) ?? true else { return }
                try await viewModel?.onChangeType(typeSelection: typeSelection)
            }
        }

        return viewModel
    }
    
    private func buildBlocksSelectionOverlayView(
        simleTableMenuViewModel: SimpleTableMenuViewModel,
        blockOptionsViewViewModel: SelectionOptionsViewModel
    ) -> BlocksSelectionOverlayView {
        let blocksOptionView = SelectionOptionsView(viewModel: blockOptionsViewViewModel)
        let blocksSelectionOverlayViewModel = BlocksSelectionOverlayViewModel()
        
        return BlocksSelectionOverlayView(
            viewModel: blocksSelectionOverlayViewModel,
            blocksOptionView: blocksOptionView,
            simpleTablesOptionView: SimpleTableMenuView(viewModel: simleTableMenuViewModel)
        )
    }
    
    private func setupHeaderModelActions(headerModel: ObjectHeaderViewModel, using router: some ObjectHeaderRouterProtocol) {
        headerModel.onIconPickerTap = { [weak router] document in
            router?.showIconPicker(document: document)
        }
    }
}

