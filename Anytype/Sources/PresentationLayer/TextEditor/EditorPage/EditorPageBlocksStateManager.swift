import Services
import Combine
import AnytypeCore
import Foundation
import UIKit

enum EditorEditingState {
    case editing
    case selecting(blocks: [String], allSelected: Bool)
    case moving(indexPaths: [IndexPath])
    case readonly
    case simpleTablesSelection(block: String, selectedBlocks: [String], simpleTableMenuModel: SimpleTableMenuModel)
    case loading
    
    var allSelected: Bool {
        if case .selecting( _, let allSelected) = self {
            return allSelected
        } else {
            return false
        }
    }
}

/// Blocks drag & drop protocol.
@MainActor
protocol EditorPageMovingManagerProtocol {
    func canPlaceDividerAtIndexPath(_ indexPath: IndexPath) -> Bool
    func canMoveItemsToObject(at indexPath: IndexPath) -> Bool

    func moveItem(with blockDragConfiguration: BlockDragConfiguration)

    func didSelectMovingIndexPaths(_ indexPaths: [IndexPath])
    func didSelectEditingMode()
}

@MainActor
protocol EditorPageSelectionManagerProtocol {
    func canSelectBlock(at indexPath: IndexPath) -> Bool
    func didLongTap(at indexPath: IndexPath)
    func didUpdateSelectedIndexPathsResetIfNeeded(_ indexPaths: [IndexPath], allSelected: Bool)
    func didUpdateSelectedIndexPaths(_ indexPaths: [IndexPath], allSelected: Bool)
}

@MainActor
protocol EditorPageBlocksStateManagerProtocol: EditorPageSelectionManagerProtocol, EditorPageMovingManagerProtocol, AnyObject {
    func checkOpenedState()
    
    var editingState: EditorEditingState { get }
    var editorEditingStatePublisher: AnyPublisher<EditorEditingState, Never> { get }
    var editorSelectedBlocks: AnyPublisher<[String], Never> { get }
}

@MainActor
final class EditorPageBlocksStateManager: EditorPageBlocksStateManagerProtocol {
    private enum MovingDestination {
        case position(IndexPath)
        case object(String)
    }

    var editorEditingStatePublisher: AnyPublisher<EditorEditingState, Never> { $editingState.eraseToAnyPublisher() }
    var editorSelectedBlocks: AnyPublisher<[String], Never> { $selectedBlocks.eraseToAnyPublisher() }

    @Published var editingState: EditorEditingState = .editing
    @Published var selectedBlocks = [String]()

    private(set) var selectedBlocksIndexPaths = [IndexPath]()
    private(set) var movingBlocksIds = [String]()
    private var movingDestination: MovingDestination?

    // We need to store interspace between root and all childs to disable cursor moving between those indexPaths
    private var movingBlocksWithChildsIndexPaths = [[IndexPath]]()
    
    private let blockService: any BlockServiceProtocol
    private let onUnsupportedAction: ((String) -> Void)?
    private let hostInteraction: EditorHostInteraction?
    #if PINKHA_MANAGED_ORIGINAL_EDITOR
    private let managedAssets: (any EditorManagedAssetMediaServices)?
    #endif
    private let pasteboardService: (any PasteboardBlockDocumentServiceProtocol)?
    private let destinationDocument: @MainActor (String, String) throws -> any BaseDocumentProtocol
    private let objectActionsService: any ObjectActionsServiceProtocol

    private let document: any BaseDocumentProtocol
    private let modelsHolder: EditorMainItemModelsHolder
    private let toastPresenter: any ToastPresenterProtocol
    private let actionHandler: any BlockActionHandlerProtocol
    private let router: any EditorRouterProtocol
    private let bottomNavigationManager: any EditorBottomNavigationManagerProtocol
    private weak var torahSession: TorahEditorSession?
    
    weak var blocksOptionViewModel: SelectionOptionsViewModel? {
        didSet {
            #if PINKHA_MANAGED_ORIGINAL_EDITOR && DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
            (document as? ManagedAnyCompleteDocument)?.observeMountedRichSelection(blocksOptionViewModel)
            #endif
        }
    }
    weak var blocksSelectionOverlayViewModel: BlocksSelectionOverlayViewModel?
    weak var viewInput: (any EditorPageViewInput)?

    private var cancellables = [AnyCancellable]()

    init(
        document: some BaseDocumentProtocol,
        modelsHolder: EditorMainItemModelsHolder,
        blocksSelectionOverlayViewModel: BlocksSelectionOverlayViewModel,
        actionHandler: some BlockActionHandlerProtocol,
        router: some EditorRouterProtocol,
        initialEditingState: EditorEditingState,
        viewInput: some EditorPageViewInput,
        bottomNavigationManager: some EditorBottomNavigationManagerProtocol,
        torahSession: TorahEditorSession?,
        serviceDependencies: EditorPageServiceDependencies? = nil
    ) {
        self.blockService = serviceDependencies?.blockService ?? Container.shared.blockService()
        self.onUnsupportedAction = serviceDependencies?.presentation.onUnsupportedAction
        self.hostInteraction = serviceDependencies?.hostInteraction
        #if PINKHA_MANAGED_ORIGINAL_EDITOR
        managedAssets = serviceDependencies?.managedAssets
        #endif
        if let serviceDependencies {
            self.pasteboardService = serviceDependencies.pasteboardBlockDocumentService
        } else {
            self.pasteboardService = Container.shared.pasteboardBlockDocumentService()
        }
        if let serviceDependencies {
            self.destinationDocument = serviceDependencies.destinationDocument
        } else {
            let documentsProvider = Container.shared.documentsProvider()
            self.destinationDocument = { objectID, spaceID in
                documentsProvider.document(objectId: objectID, spaceId: spaceID)
            }
        }
        self.objectActionsService = serviceDependencies?.objectActionsService ?? Container.shared.objectActionsService()
        self.toastPresenter = serviceDependencies?.legacyToastPresenter ?? Container.shared.legacyToastPresenter()
        self.document = document
        self.modelsHolder = modelsHolder
        self.blocksSelectionOverlayViewModel = blocksSelectionOverlayViewModel
        self.actionHandler = actionHandler
        self.router = router
        self.editingState = initialEditingState
        self.viewInput = viewInput
        self.bottomNavigationManager = bottomNavigationManager
        self.torahSession = torahSession
        
        setupEditingHandlers()
    }

    func checkOpenedState() {
        if !document.isOpened {
            editingState = .loading
        } else if !document.permissions.canEditBlocks {
            editingState = .readonly
        } else if case .editing = editingState {
            // nothing
        } else {
            editingState = .editing
        }
    }
    
    // MARK: - EditorPageSelectionManagerProtocol

    func canSelectBlock(at indexPath: IndexPath) -> Bool {
        guard let block = modelsHolder.blockViewModel(at: indexPath.row) else { return false }

        if block.content.type == .text(.title) || block.content.type == .text(.description) ||
            block.content.type == .featuredRelations {
            return false
        }

        return true
    }

    func didLongTap(at indexPath: IndexPath) {
        guard canSelectBlock(at: indexPath) else { return }

        modelsHolder.blockViewModel(at: indexPath.row).map {
            didSelectEditingState(info: $0.info)
        }
    }
    func didUpdateSelectedIndexPathsResetIfNeeded(_ indexPaths: [IndexPath], allSelected: Bool) {
        guard indexPaths.count > 0 else {
            resetToEditingMode()
            return
        }
        didUpdateSelectedIndexPaths(indexPaths, allSelected: allSelected)
    }

    func didUpdateSelectedIndexPaths(_ indexPaths: [IndexPath], allSelected: Bool) {
        selectedBlocksIndexPaths = indexPaths

        blocksSelectionOverlayViewModel?.state = .editorMenu(selectedBlocksCount: indexPaths.count)

        let blocksInformation = indexPaths.compactMap {
            modelsHolder.blockViewModel(at: $0.row)?.info
        }
        updateSelectionBarActions(selectedBlocks: blocksInformation)

        if case .selecting = editingState {
            editingState = .selecting(blocks: blocksInformation.map { $0.id }, allSelected: allSelected)
            UISelectionFeedbackGenerator().selectionChanged()
        }
    }

    // MARK: - EditorPageMovingManagerProtocol
    func moveItem(with blockDragConfiguration: BlockDragConfiguration) {
        movingBlocksIds = [blockDragConfiguration.id]
        startMoving()
    }

    func didSelectMovingIndexPaths(_ indexPaths: [IndexPath]) {
        movingBlocksIds = indexPaths
            .sorted()
            .compactMap { modelsHolder.blockViewModel(at: $0.row)?.blockId }
    }

    func canPlaceDividerAtIndexPath(_ indexPath: IndexPath) -> Bool {
        guard indexPath.section == 1 else { return false }

        for indexPathRanges in movingBlocksWithChildsIndexPaths {
            var ranges = indexPathRanges.sorted()

            ranges.removeFirst()
            if ranges.contains(indexPath) { return false }
        }

        let notAllowedTypes: [BlockContentType] = [.text(.title), .featuredRelations]

        if let element = modelsHolder.blockViewModel(at: indexPath.row),
           !notAllowedTypes.contains(element.content.type) {
            movingDestination = .position(indexPath)
            return true
        }

        // Divider can be placed at the bottom of last cell.
        if indexPath.row == modelsHolder.items.count {
            movingDestination = .position(indexPath)
            return true
        }

        return false
    }

    func didSelectEditingMode() {
        if case let .simpleTablesSelection(_, _, simpleTableMenuModel) = editingState {
            simpleTableMenuModel.onDone()
        }

        editingState = .editing
    }

    func canMoveItemsToObject(at indexPath: IndexPath) -> Bool {
        guard !movingBlocksWithChildsIndexPaths.flatMap({ $0 }).contains(indexPath),
              let element = modelsHolder.blockViewModel(at: indexPath.row) else { return false }

        switch element.content.type {
        case .file, .divider, .relation,
                .dataView, .featuredRelations,
                .bookmark, .smartblock, .text(.title), .table:
            return false
        default:
            movingDestination = .object(element.blockId)

            return true
        }
    }

    // MARK: - Private

    private func setupEditingHandlers() {
        $editingState.sink { [weak self] state in
            guard let self else { return }
            switch state {
            case .selecting(let blocks, _):
                blocksSelectionOverlayViewModel?.state = .editorMenu(selectedBlocksCount: blocks.count)
            case .moving:
                blocksSelectionOverlayViewModel?.state = .moving
            case .editing:
                movingBlocksIds.removeAll()
            case .readonly, .loading:
                break
            case let .simpleTablesSelection(_,  blocks, model):
                blocksSelectionOverlayViewModel?.state = .simpleTableMenu(selectedBlocksCount: blocks.count, model: model)
            }
            switch state {
            case let .selecting(blocks, _), let .simpleTablesSelection(_, blocks, _):
                hostInteraction?.blockSelectionChanged(contextID: document.objectId, nativeBlockIDs: blocks)
            case .moving:
                hostInteraction?.blockSelectionChanged(contextID: document.objectId, nativeBlockIDs: movingBlocksIds)
            case .editing, .readonly, .loading:
                hostInteraction?.endBlockSelection()
            }
        }.store(in: &cancellables)


        blocksSelectionOverlayViewModel?.moveButtonHandler = { [weak self] in
            self?.startMoving()
        }
        blocksSelectionOverlayViewModel?.cancelButtonHandler = { [weak self] in
            self?.editingState = .editing
        }
    }

    private func updateSelectionBarActions(selectedBlocks: [BlockInformation]) {
        let availableItems = selectedBlocks
            .blocksOptionItems(document: document)
            .filter { item in
                guard torahSession != nil, selectedBlocks.count == 1 else {
                    return item != .torahLink && item != .torahOpen
                }
                if item == .torahOpen, let blockId = selectedBlocks.first?.id {
                    return (torahSession?.linkedAssociationCount(blockId: blockId) ?? 0) > 0
                }
                return true
            }
        let horizontalItems = availableItems.map { item in
            SelectionOptionsItemViewModel(
                id: "\(item.hashValue)",
                title: item.title,
                imageAsset: item.imageAsset
            ) { [weak self] in
                self?.handleBlocksOptionItemSelection(item)
            }
        }

        blocksOptionViewModel?.items = horizontalItems
    }

    func startMoving() {
        switch movingDestination {
        case let .object(blockId):
            if let info = document.infoContainer.get(id: blockId),
               case let .link(content) = info.content {
                
                guard let targetDocument = try? destinationDocument(
                    content.targetBlockID, document.spaceId
                ) else { return }
                let filteredBlocksIds = filteredMovingBlocksWith(excludedObjectId: targetDocument.objectId)
            
                Task { @MainActor [weak self] in
                    try? await targetDocument.open()
                    guard let self, let id = targetDocument.children.last?.id,
                          let details = targetDocument.details else { return }
                    if !details.isList {
                        try await move(
                            position: .bottom,
                            targetId: targetDocument.objectId,
                            dropTargetId: id,
                            blocksIds: filteredBlocksIds,
                            completion: { [weak self] success in
                                guard success else { return }
                                self?.toastPresenter.showObjectCompositeAlert(
                                    prefixText: Loc.Editor.Toast.movedTo,
                                    objectId: targetDocument.objectId,
                                    spaceId: targetDocument.spaceId,
                                    tapHandler: { [weak self] in
                                        self?.router.showEditorScreen(data: details.screenData())
                                    }
                                )
                            }
                        )
                    } else if details.isCollection {
                        try await moveObjectsToCollection(targetDocument.objectId, spaceId: targetDocument.spaceId, details: details)
                    }
                }
            } else {
                moveSync(position: .inner, targetId: document.objectId, dropTargetId: blockId, blocksIds: movingBlocksIds)
            }
        case let .position(positionIndexPath):
            let position: BlockPosition
            let dropTargetId: String
            if let targetBlock = modelsHolder.blockViewModel(at: positionIndexPath.row) {
                position = .top
                dropTargetId = targetBlock.blockId
            } else if let targetBlock = modelsHolder.blockViewModel(at: positionIndexPath.row - 1) {
                position = .bottom
                dropTargetId = targetBlock.blockId
            } else {
                anytypeAssertionFailure("Unxpected case")
                return
            }
            moveSync(position: position, targetId: document.objectId, dropTargetId: dropTargetId, blocksIds: movingBlocksIds)
        case .none:
            anytypeAssertionFailure("Unxpected case")
            return
        }
    }
    
    private func filteredMovingBlocksWith(excludedObjectId: String) -> [String] {
        movingBlocksIds.filter { [weak self] movingBlockId in
            guard let targetLinkObjectId = self?.document.targetLinkObjectIdFor(blockId: movingBlockId) else {
                return true
            }
            return targetLinkObjectId != excludedObjectId
        }
    }
    
    private func moveSync(position: BlockPosition, targetId: String, dropTargetId: String, blocksIds: [String]) {
        #if PINKHA_MANAGED_ORIGINAL_EDITOR
        if let managedAssets,
           capturedRichCommands == nil ||
             (blocksIds.count == 1 && blocksIds.first.map { managedAssets.row(blockID: $0) != nil } == true) {
            do {
                let submission = try managedAssets.captureMove(blockIDs: blocksIds, targetContextID: targetId,
                    targetID: dropTargetId, position: position)
                let task = Task { @MainActor [weak self] in
                    guard try await submission.perform() else { return }
                    self?.movingBlocksIds.removeAll(); self?.editingState = .editing
                }
                managedAssets.trackTask(task)
            } catch { managedAssets.refuse("moveRequiresSingleCurrentAsset"); managedAssets.report(error) }
            return
        }
        #endif
        if let route = capturedRichCommands {
            do {
                let submission = try route.captureRichCommand(
                    .move(targetContextID: targetId, targetID: dropTargetId, position: position),
                    blockIDs: blocksIds, visibleInput: nil)
                let task = Task { @MainActor [weak self] in
                    guard try await submission.perform() else { return }
                    self?.movingBlocksIds.removeAll()
                    self?.editingState = .editing
                }
                route.trackRichCommandTask(task)
            } catch { route.refuseRichCommand("selectionMoveRefused") }
            return
        }
        Task {
            try await move(position: position, targetId: targetId, dropTargetId: dropTargetId, blocksIds: blocksIds)
        }
    }

    private var capturedRichCommands: (any EditorCapturedRichCommandHandling)? {
        guard let route = actionHandler as? any EditorCapturedRichCommandHandling,
              route.usesCapturedRichCommands else { return nil }
        return route
    }
    
    private func move(
        position: BlockPosition,
        targetId: String,
        dropTargetId: String,
        blocksIds: [String],
        completion: ((Bool) -> Void)? = nil
    ) async throws {
        guard blocksIds.isNotEmpty, !blocksIds.contains(dropTargetId) else {
            completion?(false)
            return
        }

        UISelectionFeedbackGenerator().selectionChanged()
        AnytypeAnalytics.instance().logReorderBlock(count: blocksIds.count)
        
        try await blockService.move(
            contextId: document.objectId,
            blockIds: blocksIds,
            targetContextID: targetId,
            dropTargetID: dropTargetId,
            position: position
        )
        
        movingBlocksIds.removeAll()
        editingState = .editing
        completion?(true)
    }
    
    private func moveObjectsToCollection(_ collectionId: String, spaceId: String, details: ObjectDetails) async throws {
        var objectBlocksIdsDict = [String: [String]]()
        movingBlocksIds.forEach { blockId in
            guard let targetLinkObjectId = document.targetLinkObjectIdFor(blockId: blockId),
                  targetLinkObjectId != collectionId else { return }
            objectBlocksIdsDict[targetLinkObjectId, default: []].append(blockId)
        }
        
        guard objectBlocksIdsDict.keys.count > 0 else { return }
        
        UISelectionFeedbackGenerator().selectionChanged()
        let blocksIds = objectBlocksIdsDict.values.flatMap { $0 }
        AnytypeAnalytics.instance().logReorderBlock(count: blocksIds.count)
        
        try await objectActionsService.addObjectsToCollection(
            contextId: collectionId,
            objectIds: Array(objectBlocksIdsDict.keys)
        )
        try await blockService.delete(
            contextId: document.objectId,
            blockIds: blocksIds
        )
        
        movingBlocksIds.removeAll()
        editingState = .editing
        
        toastPresenter.showObjectCompositeAlert(
            prefixText: Loc.Editor.Toast.movedTo,
            objectId: collectionId,
            spaceId: spaceId,
            tapHandler: { [weak self] in
                self?.router.showEditorScreen(data: details.screenData())
            }
        )
    }

    private func didTapEndSelectionModeButton() {
        editingState = .editing
    }

    private func handleBlocksOptionItemSelection(_ item: BlocksOptionItem) {
        let sortedElements: [IndexPath] = selectedBlocksIndexPaths.sorted()
        let elements = sortedElements.compactMap {
            modelsHolder.blockViewModel(at: $0.row)
        }
        AnytypeAnalytics.instance().logBlockAction(type: item.analyticsEventValue)

        #if PINKHA_MANAGED_ORIGINAL_EDITOR
        if let managedAssets,
           capturedRichCommands == nil ||
             (elements.count == 1 && elements.first.map { managedAssets.row(blockID: $0.blockId) != nil } == true) {
            switch item {
            case .delete, .move:
                guard elements.count == 1, let id = elements.first?.blockId, managedAssets.row(blockID: id) != nil else {
                    managedAssets.refuse("singleCurrentAssetSelection"); return
                }
            default:
                managedAssets.refuse("unsupportedSelectionAction"); return
            }
        }
        #endif

        if let route = capturedRichCommands {
            switch item {
            case .addBlockBelow:
                do {
                    let submission = try route.captureRichCommand(.insertParagraph,
                        blockIDs: elements.map(\.blockId), visibleInput: nil)
                    let task = Task { @MainActor in _ = try await submission.perform() }
                    route.trackRichCommandTask(task)
                } catch { route.refuseRichCommand("selectionInsertRefused") }
                return
            case .delete, .style, .move:
                guard elements.count == 1 else {
                    route.refuseRichCommand("multipleSelectedBlocks"); return
                }
            case .duplicate, .turnInto, .moveTo, .paste:
                route.refuseRichCommand("unsupportedSelectionMutation"); return
            default: break
            }
        }

        switch item {
        case .delete:
            actionHandler.delete(blockIds: elements.map { $0.blockId } )
        case .addBlockBelow:
            elements.forEach { element in
                Task {
                    try await actionHandler.addBlock(.text(.text), blockId: element.blockId)
                }
            }
        case .duplicate:
            elements.forEach { actionHandler.duplicate(blockId: $0.blockId) }
        case .turnInto:
            Task {
                for block in elements {
                    try await actionHandler.turnIntoObject(blockId: block.blockId)
                }
            }
        case .moveTo:
            router.showMoveTo { [weak self] details in
                Task {
                    let blockIds = elements.map(\.blockId)
                    try await self?.actionHandler.moveToPage(blockIds: blockIds, pageId: details.id)

                    self?.editingState = .editing

                    await MainActor.run {
                        self?.toastPresenter.showObjectCompositeAlert(
                            prefixText: Loc.Editor.Toast.movedTo,
                            objectId: details.id,
                            spaceId: details.spaceId,
                            tapHandler: { [weak self] in
                                self?.router.showEditorScreen(data: details.screenData())
                            }
                        )
                    }
                }
            }
            return
        case .move:
            var onlyRootIndexPaths = selectedBlocksIndexPaths
            let allMovingBlocks = selectedBlocksIndexPaths.map { indexPath -> [IndexPath] in
                guard let model = modelsHolder.blockViewModel(at: indexPath.row) else { return [] }

                var childIndexPaths = modelsHolder.allChildIndexes(viewModel: model)
                    .map { IndexPath(row: $0, section: indexPath.section) }

                onlyRootIndexPaths = onlyRootIndexPaths.filter { !childIndexPaths.contains($0) }

                childIndexPaths.append(indexPath)
                return childIndexPaths
            }

            movingBlocksWithChildsIndexPaths = allMovingBlocks
            didSelectMovingIndexPaths(selectedBlocksIndexPaths)
            editingState = .moving(indexPaths: allMovingBlocks.flatMap { $0 })
            movingBlocksIds = onlyRootIndexPaths
                .sorted()
                .compactMap { modelsHolder.blockViewModel(at: $0.row)?.blockId }
            return
        case .download:
            anytypeAssert(
                elements.count == 1,
                "Number of elements should be 1"
            )

            if case let .file(blockFile) = elements.first?.content,
               let url = blockFile.contentUrl {
                router.saveFile(fileURL: url, type: blockFile.contentType)
            }
        case .openObject:
            anytypeAssert(
                elements.count == 1,
                "Number of elements should be 1"
            )
            guard case let .bookmark(bookmark) = elements.first?.content else { return }
            AnytypeAnalytics.instance().logOpenAsObject()
            router.showObject(objectId: bookmark.targetObjectID, forceOpenObject: true)
        case .openSource:
            anytypeAssert(
                elements.count == 1,
                "Number of elements should be 1"
            )
            guard case let .dataView(data) = elements.first?.content else { return }
            AnytypeAnalytics.instance().logOpenAsSource()
            router.showObject(objectId: data.targetObjectID)
        case .style:
            let elements = elements.map { $0.info }
            editingState = .selecting(blocks: elements.map { $0.id}, allSelected: editingState.allSelected)
            didSelectStyleSelection(infos: elements)

            return
        case .paste:
            let blockIds = elements.map(\.blockId)

            guard let pasteboardService else {
                onUnsupportedAction?("richPasteboard")
                return
            }
            pasteboardService.pasteInSelectedBlocks(objectId: document.objectId, spaceId: document.spaceId, selectedBlockIds: blockIds) { [weak self] in
                self?.router.showWaitingView(text: Loc.pasteProcessing)
            } completion: { [weak self] _ in
                self?.router.hideWaitingView()
            }

        case .copy:
            var blocksIds = elements.map(\.blockId)

            let blockInformations = blocksIds.compactMap(document.infoContainer.get(id:))

            blockInformations.forEach { blockInformation in
                if blockInformation.content == .table {
                    let recursiveChilds = document.infoContainer.recursiveChildren(of: blockInformation.id).map { $0.id }
                    blocksIds.append(contentsOf: recursiveChilds)
                }
            }

            guard let pasteboardService else {
                onUnsupportedAction?("richPasteboard")
                return
            }
            AnytypeAnalytics.instance().logCopyBlock(countBlocks: blocksIds.count)
            Task { @MainActor [blocksIds] in
                try await pasteboardService.copy(document: document, blocksIds: blocksIds, selectedTextRange: NSRange())
                toastPresenter.show(message: Loc.copied)
            }
        case .preview:
            elements.first.map {
                let blockId = $0.blockId

                guard case let .link(blockLink) = $0.info.content,
                      let details = document.detailsStorage.get(id: blockLink.targetBlockID) else { return }

                let blockLinkState = BlockLinkState(details: details, blockLink: blockLink)
                
                router.showObjectPreview(blockLinkState: blockLinkState) { [weak self] appearance in
                    self?.actionHandler.setAppearance(blockId: blockId, appearance: appearance)
                }
            }
        case .torahOpen:
            guard let blockId = elements.first?.blockId else { return }
            torahSession?.openLinkedAssociations(blockId: blockId)
        case .torahLink:
            guard let blockId = elements.first?.blockId else { return }
            torahSession?.presentSearch(scope: .block(blockId))
        }

        editingState = .editing
    }

    private func resetToEditingMode() {
        movingDestination = nil
        selectedBlocksIndexPaths.removeAll()
        movingBlocksIds.removeAll()
        movingBlocksWithChildsIndexPaths.removeAll()

        editingState = .editing
    }
}

extension EditorPageBlocksStateManager: SimpleTableSelectionHandler {
    func didStartSimpleTableSelectionMode(simpleTableBlockId: String, selectedBlockIds: [String], menuModel: SimpleTableMenuModel) {
        editingState = .simpleTablesSelection(
            block: simpleTableBlockId,
            selectedBlocks: selectedBlockIds,
            simpleTableMenuModel: menuModel
        )
    }

    func didStopSimpleTableSelectionMode() {
        editingState = .editing
    }
}

extension EditorPageBlocksStateManager {
    
    func didSelectEditingState(info: BlockInformation) {
        editingState = .selecting(blocks: [info.id], allSelected: false)
        selectedBlocks = [info.id]
        updateSelectionBarActions(selectedBlocks: [info])
    }

    func didSelectStyleSelection(infos: [BlockInformation]) {
        viewInput?.endEditing()
        bottomNavigationManager.styleViewActive(true)
        selectedBlocks = infos.map { $0.id }

        let restrictions = BlockRestrictionsBuilder.build(contents: infos.map { $0.content })
        router.showStyleMenu(informations: infos, restrictions: restrictions) { [weak self] presentedView in
            self?.viewInput?.adjustContentOffset(relatively: presentedView)
        } onDismiss: { [weak self] in
            self?.editingState = .editing
            self?.bottomNavigationManager.styleViewActive(false)
            self?.viewInput?.restoreEditingState()
        }
    }
}

extension EditorMainItemModelsHolder {
    func allChildIndexes(viewModel: some BlockViewModelProtocol) -> [Int] {
        allIndexes(for: viewModel.info.childrenIds.map { $0 })
    }

    private func allIndexes(for childs: [String]) -> [Int] {
        var indexes = [Int]()

        for child in childs {
            guard let index = items.firstIndex(blockId: child) else {
                continue
            }

            indexes.append(index)

            guard let modelChilds = blockViewModel(at: index)?.info.childrenIds else { continue }
            indexes.append(contentsOf: allIndexes(for: modelChilds.map { $0 }))
        }

        return indexes
    }
}
