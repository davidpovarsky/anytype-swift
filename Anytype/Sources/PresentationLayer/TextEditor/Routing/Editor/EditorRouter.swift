import UIKit
import Services
import SafariServices
import SwiftUI
import FloatingPanel
import AnytypeCore
#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Combine
import UniformTypeIdentifiers
#endif

final class EditorRouter: NSObject, EditorRouterProtocol, ObjectSettingsCoordinatorOutput {
    private weak var viewController: UIViewController?
    private let navigationContext: any NavigationContextProtocol
    private let fileCoordinator: FileDownloadingCoordinator?
    private let preparedPresentation: EditorPreparedPresentation?
    private let document: any BaseDocumentProtocol
    private let templatesCoordinator: any TemplatesCoordinatorProtocol
    private let setObjectCreationSettingsCoordinator: any SetObjectCreationSettingsCoordinatorProtocol
    private let toastPresenter: any ToastPresenterProtocol
    private weak var output: (any EditorPageModuleOutput)?
    
    private let templateService: any TemplatesServiceProtocol

    private var waitingViewDismiss: AnytypeDismiss?
    #if PINKHA_MANAGED_ORIGINAL_EDITOR
    private let managedAssets: (any EditorManagedAssetMediaServices)?
    private var managedPickerSubscription: AnyCancellable?
    private var managedPickerRevocation: AnyCancellable?
    private weak var managedPicker: UIViewController?
    #endif

    init(
        viewController: UIViewController,
        document: some BaseDocumentProtocol,
        output: (any EditorPageModuleOutput)?,
        serviceDependencies: EditorPageServiceDependencies? = nil
    ) {
        #if PINKHA_MANAGED_ORIGINAL_EDITOR
        managedAssets = serviceDependencies?.managedAssets
        #endif
        self.navigationContext = serviceDependencies?.legacyNavigationContext ?? Container.shared.legacyNavigationContext()
        self.templatesCoordinator = serviceDependencies?.legacyTemplatesCoordinator ?? Container.shared.legacyTemplatesCoordinator()
        self.setObjectCreationSettingsCoordinator = serviceDependencies?.legacySetObjectCreationSettingsCoordinator ?? Container.shared.legacySetObjectCreationSettingsCoordinator()
        self.toastPresenter = serviceDependencies?.legacyToastPresenter ?? Container.shared.legacyToastPresenter()
        self.templateService = serviceDependencies?.templatesService ?? Container.shared.templatesService()
        self.viewController = viewController
        self.document = document
        self.preparedPresentation = serviceDependencies?.presentation
        if serviceDependencies == nil {
            self.fileCoordinator = FileDownloadingCoordinator(viewController: viewController)
        } else {
            self.fileCoordinator = nil
        }
        self.output = output
        
        super.init()
    }

    func showObject(objectId: String, forceOpenObject: Bool) {
        if rejectPrepared("showObject") { return }
        guard let details = document.detailsStorage.get(id: objectId) else {
            anytypeAssertionFailure("Details not found")
            return
        }
        guard !details.isDeleted else { return }
        
        showEditorScreen(data: details.screenData(openBookmarkAsObject: forceOpenObject))
    }
    
    func showObject(objectId: String) {
        if rejectPrepared("showObject") { return }
        showObject(objectId: objectId, forceOpenObject: false)
    }
    
    func showEditorScreen(data: ScreenData) {
        if rejectPrepared("showEditorScreen") { return }
        Task { @MainActor in
            output?.showEditorScreen(data: data)
        }
    }

    func replaceCurrentPage(with data: EditorScreenData) {
        if rejectPrepared("replaceCurrentPage") { return }
        Task { @MainActor in
            output?.replaceEditorScreen(data: data)
        }
    }
    
    func showAlert(alertModel: AlertModel) {
        let alertController = AlertsFactory.alertController(from: alertModel)
        navigationContext.present(alertController)
    }
    
    func showLinkContextualMenu(inputParameters: TextBlockURLInputParameters) {
        let contextualMenuView = EditorContextualMenuView(
            options: inputParameters.options,
            optionTapHandler: { [weak self] option in
                self?.navigationContext.dismissTopPresented(animated: false)
                inputParameters.optionHandler(option)
            }
        )

        let hostViewController = UIHostingController(rootView: contextualMenuView)
        hostViewController.modalPresentationStyle = .popover

        hostViewController.preferredContentSize = hostViewController
            .sizeThatFits(in: hostViewController.view.bounds.size)

        if let popoverPresentationController = hostViewController.popoverPresentationController {
            popoverPresentationController.sourceRect = inputParameters.rect
            popoverPresentationController.sourceView = inputParameters.textView
            popoverPresentationController.delegate = self
            popoverPresentationController.permittedArrowDirections = [.up, .down]
            // No backgroundColor override: on iOS 26 the popover chrome (including the arrow)
            // automatically adopts Liquid Glass; on earlier iOS the system white background renders.
            navigationContext.present(hostViewController)
        }
    }
    
    func showBookmarkBar(completion: @escaping (AnytypeURL) -> ()) {
        if rejectPrepared("showBookmarkBar") { return }
        showURLInputViewController { url in
            guard let url = url else { return }
            completion(url)
        }
    }
    
    func showLinkMarkup(url: AnytypeURL?, completion: @escaping (AnytypeURL?) -> Void) {
        showURLInputViewController(url: url, completion: completion)
    }
    
    func showFilePicker(model: AnytypePicker.ViewModel) {
        if rejectPrepared("showFilePicker") { return }
        let vc = AnytypePicker(model)
        navigationContext.present(vc)
    }

    #if PINKHA_MANAGED_ORIGINAL_EDITOR
    func showManagedAssetPicker(imagesOnly: Bool) -> Bool {
        guard let media = managedAssets, media.canAppend, managedPicker == nil else { return false }
        let model = AnytypePicker.ViewModel(types: imagesOnly ? [.image] : [.item])
        let controller = AnytypePicker(model)
        managedPicker = controller
        managedPickerSubscription = model.$resultInformation.safelyUnwrapOptionals().prefix(1).sinkOnMain { [weak self, weak media] result in
            guard let self, let media else { return }
            let url = URL(fileURLWithPath: result.filePath)
            let task = Task { @MainActor in
                guard media.canAppend else { throw AnyManagedCompleteEditorFailure.unavailable }
                let mime = (try? url.resourceValues(forKeys: [.contentTypeKey]).contentType?.preferredMIMEType) ?? "application/octet-stream"
                guard !imagesOnly || mime.hasPrefix("image/") else {
                    throw AnyManagedCompleteEditorFailure.unsupportedAction("assetOriginalImageFile")
                }
                // Selecting this single original file is the explicit append
                // gesture. No placeholder or automatic reference insertion.
                try await media.append(fileURL: url, name: url.lastPathComponent, mime: mime, consent: true)
            }
            media.trackTask(task)
            self.managedPickerSubscription = nil
        }
        managedPickerRevocation = media.invalidated.sinkOnMain { [weak self, weak controller] in
            self?.managedPickerSubscription = nil
            controller?.dismiss(animated: false)
        }
        navigationContext.present(controller)
        return true
    }

    func showManagedAssetPreview(row: ManagedAnyAssetRow, sourceView: UIView?) -> Bool {
        guard let media = managedAssets, media.row(blockID: row.blockID) == row else { return false }
        let task = Task { @MainActor [weak self, weak sourceView] in
            let item = try await media.preview(for: row)
            guard let self, media.row(blockID: row.blockID) == row, !Task.isCancelled else {
                await item.close(); throw AnyManagedCompleteEditorFailure.retired
            }
            navigationContext.present(AnytypePreviewController(managedItem: item, sourceView: sourceView))
        }
        media.trackTask(task)
        return true
    }
    #endif
    
    func showImagePicker(contentType: MediaPickerContentType, onSelect: @escaping (NSItemProvider?) -> Void) {
        if rejectPrepared("showImagePicker") { return }
        let vc = UIHostingController(
            rootView: MediaPickerView(
                contentType: contentType,
                onSelect: { [weak self] in
                    onSelect($0)
                    self?.navigationContext.dismissTopPresented()
                }
            )
        )
        navigationContext.present(vc)
    }
    
    func showCamera(onMediaTaken: @escaping (ImagePickerMediaType) -> Void) {
        if rejectPrepared("showCamera") { return }
        output?.showCamera(SimpleCameraData(onMediaTaken: onMediaTaken))
    }
    
    func showDocumentScanner(completion: @escaping (Result<[UIImage], any Error>) -> Void) {
        if rejectPrepared("showDocumentScanner") { return }
        let vc = DocumentScannerView(completion: completion).ignoresSafeArea()
        navigationContext.present(vc, modalPresentationStyle: .overFullScreen)
    }
    
    func saveFile(fileURL: URL, type: FileContentType) {
        if rejectPrepared("saveFile") { return }
        fileCoordinator?.downloadFileAt(fileURL, withType: type, spaceId: document.spaceId)
    }
        
    @MainActor
    func showStyleMenu(
        informations: [BlockInformation],
        restrictions: any BlockRestrictions,
        didShow: @escaping (UIView) -> Void,
        onDismiss: @escaping () -> Void
    ) {
        let rich = (viewController as? EditorPageController)?.viewModel.actionHandler as? any EditorCapturedRichCommandHandling
        if rich?.usesCapturedRichCommands != true, rejectPrepared("showStyleMenu") { return }
        let infos = informations.compactMap { document.infoContainer.get(id: $0.id) }
        guard
            let controller = viewController,
            infos.isNotEmpty
        else { return }
        guard let controller = controller as? EditorPageController else {
            anytypeAssertionFailure("Not supported type of controller", info: ["controller": "\(controller)"])
            return
        }

        let popup = BottomSheetsFactory.createStyleBottomSheet(
            parentViewController: controller,
            infos: infos,
            actionHandler: controller.viewModel.actionHandler,
            restrictions: restrictions,
            showMarkupMenu: { [weak controller, weak self] styleView, viewDidClose in
                guard let self = self else { return }
                guard let controller = controller else { return }
                if rich?.usesCapturedRichCommands == true {
                    rich?.refuseRichCommand("formattingRequiresActualTextSelection")
                    return
                }

                BottomSheetsFactory.showMarkupBottomSheet(
                    parentViewController: controller,
                    styleView: styleView,
                    document: self.document,
                    blockIds: infos.map { $0.id },
                    actionHandler: controller.viewModel.actionHandler,
                    viewDidClose: viewDidClose,
                    openLinkToObject: { [weak self] data in
                        self?.output?.showLinkToObject(data: data)
                    }
                )
            },
            onDismiss: onDismiss
        )

        guard let popup = popup else {
            return
        }

        popup.addPanel(toParent: controller, animated: true) {
            didShow(popup.surfaceView)
        }
    }
    
    func showMoveTo(onSelect: @escaping (ObjectDetails) -> ()) {
        if rejectPrepared("showMoveTo") { return }
        let excludedLayouts = DetailsLayout.fileAndMediaLayouts + DetailsLayout.listLayouts + [.participant, .objectType]
        let data = BlockObjectSearchData(
            title: Loc.moveTo,
            spaceId: document.spaceId,
            excludedObjectIds: [document.objectId],
            excludedLayouts: excludedLayouts,
            onSelect: onSelect
        )
        output?.showBlockObjectSearch(data: data)
    }

    func showLinkTo(onSelect: @escaping (ObjectDetails) -> ()) {
        if rejectPrepared("showLinkTo") { return }
        let data = BlockObjectSearchData(
            title: Loc.linkTo,
            spaceId: document.spaceId,
            excludedObjectIds: [document.objectId],
            excludedLayouts: [],
            onSelect: onSelect
        )
        output?.showBlockObjectSearch(data: data)
    }

    func showTextIconPicker(contextId: String, objectId: String) {
        if rejectPrepared("showTextIconPicker") { return }
        // In feature space id should be read from blockInfo, when we will create "link to" between sapces
        output?.showTextIconPicker(data: TextIconPickerData(contextId: contextId, objectId: objectId, spaceId: document.spaceId))
    }
    
    func showTypes(selectedObjectId: String?, onSelect: @escaping (ObjectType) -> ()) {
        if rejectPrepared("showTypes") { return }
        let view = ObjectTypeSearchView(
            title: Loc.changeType,
            spaceId: document.spaceId,
            settings: .editorChangeType
        ) { [weak self] type in
            self?.navigationContext.dismissTopPresented()
            onSelect(type)
        }
        
        navigationContext.presentSwiftUIView(view: view)
    }
    
    func showTypeSearchForObjectCreation(
        selectedObjectId: String?,
        settings: ObjectTypeSearchViewSettings,
        onSelect: @escaping (TypeSelectionResult) -> ()
    ) {
        if rejectPrepared("showTypeSearchForObjectCreation") { return }
        let view = ObjectTypeSearchView(
            title: Loc.changeType,
            spaceId: document.spaceId,
            settings: settings
        ) { [weak self] result in
            self?.navigationContext.dismissTopPresented()
            onSelect(result)
        }
        
        navigationContext.presentSwiftUIView(view: view)
    }
    
    func showWaitingView(text: String) {
        let popup = PopupViewBuilder.createWaitingPopup(text: text)
        waitingViewDismiss = navigationContext.present(popup)
    }

    // Dismiss the popup we actually presented. The waiting view only appears for slow
    // operations, so a blind dismissTopPresented would close whatever is on top when it
    // never appeared - the quick capture sheet hosting the editor, for instance
    func hideWaitingView() {
        waitingViewDismiss?()
        waitingViewDismiss = nil
    }
    
    func closeEditor() {
        if let preparedPresentation { preparedPresentation.onBack(); return }
        Task { @MainActor in
            output?.closeEditor()
        }
    }
    
    func presentSheet(_ vc: UIViewController) {
        if rejectPrepared("presentSheet") { return }
        if let sheet = vc.sheetPresentationController {
            sheet.detents = [.medium(), .large()]
            sheet.selectedDetentIdentifier = .medium
        }
        navigationContext.present(vc)
    }
    
    func presentFullscreen(_ vc: UIViewController) {
        if rejectPrepared("presentFullscreen") { return }
        navigationContext.present(vc)
    }
    
    @MainActor
    func showObjectPreview(
        blockLinkState: BlockLinkState,
        onSelect: @escaping (BlockLink.Appearance) -> Void
    ) {
        if rejectPrepared("showObjectPreview") { return }
        let router = ObjectPreviewRouter(viewController: viewController)
        let viewModel = ObjectPreviewViewModel(
            blockLinkState: blockLinkState,
            router: router,
            onSelect: onSelect
        )

        let contentView = ObjectPreviewView(viewModel: viewModel)
        let popup = AnytypePopup(contentView: contentView)

        navigationContext.present(popup)

    }

    // MARK: - Settings
    func showIconPicker(document: some BaseDocumentProtocol) {
        if rejectPrepared("showIconPicker") { return }
        output?.showIconPicker(document: document)
    }

    func showColorPicker(
        onColorSelection: @escaping (ColorView.ColorItem) -> Void,
        selectedColor: UIColor?,
        selectedBackgroundColor: UIColor?
    ) {
        if rejectPrepared("showColorPicker") { return }
        guard let viewController = viewController else { return }

        let styleColorViewController = StyleColorViewController(
            selectedColor: selectedColor,
            selectedBackgroundColor: selectedBackgroundColor,
            onColorSelection: onColorSelection) { viewController in
                viewController.removeFromParentEmbed()
            }

        viewController.embedChild(styleColorViewController)

        styleColorViewController.view.pinAllEdges(to: viewController.view)
        styleColorViewController.colorView.containerView.layoutUsing.anchors {
            $0.width.equal(to: 260)
            $0.height.equal(to: 176)
            $0.centerX.equal(to: viewController.view.centerXAnchor, constant: 10)
            $0.bottom.equal(to: viewController.view.bottomAnchor, constant: -50)
        }
        UISelectionFeedbackGenerator().selectionChanged()
    }

    @MainActor
    func showMarkupBottomSheet(
        selectedBlockIds: [String],
        viewDidClose: @escaping () -> Void
    ) {
        if rejectPrepared("showMarkupBottomSheet") { return }
        guard let controller = viewController else { return }
        guard let controller = controller as? EditorPageController else {
            anytypeAssertionFailure("Not supported type of controller", info: ["controller": "\(controller)"])
            return
        }
        
        let viewModel = MarkupViewModel(
            document: document,
            blockIds: selectedBlockIds,
            actionHandler: controller.viewModel.actionHandler,
            openLinkToObject: { [weak self] data in
                self?.output?.showLinkToObject(data: data)
            }
        )
        let viewController = MarkupsViewController(
            viewModel: viewModel,
            viewDidClose: viewDidClose
        )

        viewModel.view = viewController

        controller.embedChild(viewController)

        viewController.view.pinAllEdges(to: controller.view)
        viewController.containerShadowView.layoutUsing.anchors {
            $0.width.equal(to: 240)
            $0.height.equal(to: 158)
            $0.centerX.equal(to: controller.view.centerXAnchor, constant: 10)
            $0.bottom.equal(to: controller.view.bottomAnchor, constant: -50)
        }
    }
    
    @MainActor
    func showTemplatesPicker() {
        if rejectPrepared("showTemplatesPicker") { return }
        templatesCoordinator.showTemplatesPicker(
            document: document,
            onSetAsDefaultTemplate: { [weak self] templateId in
                self?.didTapUseTemplateAsDefault(templateId: templateId)
            }
        )
    }
    
    func didUndoRedo() {
        if rejectPrepared("didUndoRedo") { return }
        output?.didUndoRedo()
    }
    
    func versionRestored(_ text: String) {
        if rejectPrepared("versionRestored") { return }
        output?.versionRestored(text)
    }
    
    func showDatePicker(onDateSelection: @escaping (Date) -> Void) {
        if rejectPrepared("showDatePicker") { return }
        let view = CalendarConfirmationDateView(
            date: Date(),
            onApply: { newDate in
                onDateSelection(newDate)
            }
        )
        navigationContext.presentSwiftUIView(view: view)
    }

    // MARK: - Private

    /// Reject unsupported managed routes before constructing their original
    /// feature controllers, which may otherwise resolve Heart providers.
    private func rejectPrepared(_ route: String) -> Bool {
        guard let preparedPresentation else { return false }
        preparedPresentation.onUnsupportedAction(route)
        return true
    }
    
    private func showURLInputViewController(
        url: AnytypeURL? = nil,
        completion: @escaping(AnytypeURL?) -> Void
    ) {
        let controller = URLInputViewController(url: url, didSetURL: completion)
        controller.modalPresentationStyle = .overCurrentContext
        navigationContext.present(controller, animated: false)
    }
}

// MARK: - Relations
extension EditorRouter {
    @MainActor
    func showRelationValueEditingView(key: String) {
        if rejectPrepared("showRelationValueEditingView") { return }
        let relation = document.parsedProperties.installed.first { $0.key == key }
        guard let relation = relation else { return }
        
        output?.showRelationValueEditingView(document: document, relation: relation)
    }

    @MainActor
    func showAddPropertyInfoView(document: some BaseDocumentProtocol, onSelect: @escaping (PropertyDetails, _ isNew: Bool) -> Void) {
        if rejectPrepared("showAddPropertyInfoView") { return }
        output?.showAddPropertyInfoView(document: document, onSelect: onSelect)
    }
}

extension EditorRouter: PropertyValueCoordinatorOutput {
    func openObject(screenData: ScreenData) {
        if rejectPrepared("openObject") { return }
        navigationContext.dismissAllPresented()
        showEditorScreen(data: screenData)
    }
}

extension EditorRouter {
    func didCreateLinkToItself(selfName: String, data: ScreenData) {
        if rejectPrepared("didCreateLinkToItself") { return }
        guard let objectId = data.objectId else { return }
        UIApplication.shared.hideKeyboard()
        toastPresenter.showObjectName(selfName, middleAction: Loc.Editor.Toast.linkedTo, secondObjectId: objectId, spaceId: data.spaceId) { [weak self] in
            self?.showEditorScreen(data: data)
        }
    }
    
    @MainActor
    func didCreateTemplate(templateId: String) {
        if rejectPrepared("didCreateTemplate") { return }
        guard let objectType = document.details?.objectType else { return }
        let setting = ObjectCreationSetting(objectTypeId: objectType.id, spaceId: document.spaceId, templateId: templateId)
        setObjectCreationSettingsCoordinator.showTemplateEditing(
            setting: setting,
            onTemplateSelection: nil,
            onSetAsDefaultTemplate: { [weak self] templateId in
                self?.didTapUseTemplateAsDefault(templateId: templateId)
            },
            completion: { [weak self] in
                self?.toastPresenter.showObjectCompositeAlert(
                    prefixText: Loc.Templates.Popup.wasAddedTo,
                    objectId: objectType.id,
                    spaceId: objectType.spaceId,
                    tapHandler: { }
                )
            }
        )
    }
    
    func didTapUseTemplateAsDefault(templateId: String) {
        if rejectPrepared("didTapUseTemplateAsDefault") { return }
        guard let details = document.details else { return }
       
        Task { @MainActor in
            try await templateService.setTemplateAsDefaultForType(
                objectTypeId: details.type,
                templateId: templateId
            )
            navigationContext.dismissTopPresented(animated: true, completion: nil)
            toastPresenter.show(message: templateId.isEmpty ? Loc.unsetAsDefault : Loc.Templates.Popup.default)
        }
    }
}


// MARK: - UIPopoverPresentationControllerDelegate

extension EditorRouter: UIPopoverPresentationControllerDelegate {
    func adaptivePresentationStyle(for controller: UIPresentationController) -> UIModalPresentationStyle {
        return .none
    }

    func popoverPresentationControllerDidDismissPopover(_ popoverPresentationController: UIPopoverPresentationController) {

    }

    func popoverPresentationControllerShouldDismissPopover(_ popoverPresentationController: UIPopoverPresentationController) -> Bool {
        return true
    }
}
