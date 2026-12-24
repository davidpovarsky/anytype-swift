import Foundation
import Services
import Combine
import TorahInspectorCore

@MainActor
protocol EditorPageViewModelProtocol: AnyObject {
    var blocksStateManager: any EditorPageBlocksStateManagerProtocol { get }

    var document: any BaseDocumentProtocol { get }
    
    var modelsHolder: EditorMainItemModelsHolder { get }
    var actionHandler: any BlockActionHandlerProtocol { get }
    
    var router: any EditorRouterProtocol { get }
    var torahSession: TorahEditorSession? { get }
    var pinkhaOriginalWriteOwner: EditorDocumentWriteOwner? { get }
    func bindPinkhaOriginalWriteOwner(_ owner: EditorDocumentWriteOwner) throws
    
    func viewDidLoad()
    func viewWillAppear()
    func viewDidAppear()
    var awaitsInitialFocus: Bool { get }
    func didApplyEditing(_ isEditing: Bool)
    func viewWillDisappear()
    func viewDidDissapear()

    func shakeMotionDidAppear()

    func didSelectBlock(at indexPath: IndexPath)
    func didFinishEditing(blockId: String)

    func setupSubscriptions()
    
    func showTemplates()
    
    func cursorFocus(blockId: String)
    
    func tapOnEmptyPlace(isBelowContent: Bool)
    
    func showSyncStatusInfo()

    func showWidgets()

    func onPublishingBannerTap()

    func torahDropTargetBlockId(at indexPath: IndexPath?) -> String?
    func makeExternalTorahDropInsertion(targetBlockId: String?) -> TorahSourceInsertionAction?
}

extension EditorPageViewModelProtocol {
    // Existing non-production conformers have no qualified native writer.
    var pinkhaOriginalWriteOwner: EditorDocumentWriteOwner? { nil }

    func bindPinkhaOriginalWriteOwner(_ owner: EditorDocumentWriteOwner) throws {
        throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
    }
}
