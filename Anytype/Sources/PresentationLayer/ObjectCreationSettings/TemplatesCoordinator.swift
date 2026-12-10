import UIKit
import SwiftUI
import Combine
import Services
import AnytypeCore

protocol TemplatesCoordinatorProtocol {
    @MainActor
    func showTemplatesPicker(
        document: some BaseDocumentProtocol,
        onSetAsDefaultTemplate: @escaping (String) -> Void
    )

    @MainActor
    func showTemplatesPicker(
        data: TemplatePickerViewModelData,
        onSetAsDefaultTemplate: @escaping (String) -> Void
    )
}

final class TemplatesCoordinator: TemplatesCoordinatorProtocol {
    @Injected(\.legacyNavigationContext)
    private var navigationContext: any NavigationContextProtocol

    private let navigationOverride: (any NavigationContextProtocol)?

    nonisolated init() { navigationOverride = nil }

    @MainActor
    init(navigationContext: any NavigationContextProtocol) {
        navigationOverride = navigationContext
    }

    @MainActor
    func showTemplatesPicker(
        document: some BaseDocumentProtocol,
        onSetAsDefaultTemplate: @escaping (String) -> Void
    ) {
        let data = TemplatePickerViewModelData(
            mode: .objectTemplate(objectId: document.objectId),
            typeId: document.details?.objectType.id,
            spaceId: document.spaceId,
            defaultTemplateId: nil
        )
        present(data: data, document: document, onSetAsDefaultTemplate: onSetAsDefaultTemplate)
    }

    @MainActor
    func showTemplatesPicker(
        data: TemplatePickerViewModelData,
        onSetAsDefaultTemplate: @escaping (String) -> Void
    ) {
        // The original data-only type route stays available for inspection.
        // Object-mode data alone does not manufacture an authoritative document.
        present(data: data, document: nil, onSetAsDefaultTemplate: onSetAsDefaultTemplate)
    }

    @MainActor
    private func present(
        data: TemplatePickerViewModelData,
        document: (any BaseDocumentProtocol)?,
        onSetAsDefaultTemplate: @escaping (String) -> Void
    ) {
        let lifetime = TemplatePickerPresentation(data: data)
        let output = TemplatePickerSessionOutput(
            presentation: lifetime, onSetAsDefaultTemplate: onSetAsDefaultTemplate
        )
        let model = TemplatePickerViewModel(
            data: data, output: output, document: document, presentation: lifetime
        )
        output.model = model
        let picker = TemplatePickerView(viewModel: model)
        let hostViewController = TemplatePickerHostingController(
            rootView: picker, presentation: lifetime
        )
        hostViewController.modalPresentationStyle = .fullScreen
        lifetime.attach(hostViewController)
        let originalDismiss = (navigationOverride ?? navigationContext).present(
            hostViewController, animated: true, completion: { [weak hostViewController, weak lifetime] in
                guard let hostViewController else { return }
                lifetime?.transitionCompleted(hostViewController)
            }
        )
        lifetime.installDismiss(originalDismiss, for: hostViewController)
    }
}

/// The exact consumer host lifetime. It never supplies an editor/native owner
/// and never calls a global "dismiss top" route.
@MainActor
final class TemplatePickerPresentation {
    let identity = UUID()
    private let input: TemplatePickerInput
    weak var observer: TemplatePickerViewModel?
    private weak var host: UIViewController?
    private weak var presenter: UIViewController?
    private weak var window: UIWindow?
    private weak var root: UIViewController?
    private var hostIdentity: ObjectIdentifier?
    private var capturedEdge = false
    private var dismissAction: AnytypeDismiss?
    private(set) var hostVisible = false
    private(set) var isRetired = false

    init(data: TemplatePickerViewModelData) { input = TemplatePickerInput(data) }

    func accepts(_ input: TemplatePickerInput) -> Bool {
        !isRetired && self.input == input
    }

    func attach(_ host: UIViewController) {
        guard hostIdentity == nil, !isRetired else { return }
        self.host = host
        hostIdentity = ObjectIdentifier(host)
    }

    func installDismiss(_ action: AnytypeDismiss, for host: UIViewController) {
        guard self.host === host, !isRetired, dismissAction == nil else { return }
        dismissAction = action
        observer?.presentationStateDidChange()
    }

    private var structuralEdgeIsCurrent: Bool {
        guard capturedEdge, let host, let presenter, let window, let root,
              ObjectIdentifier(host) == hostIdentity else { return false }
        return host.presentingViewController === presenter
            && presenter.presentedViewController === host
            && window.rootViewController === root
    }

    var mayRead: Bool {
        guard !isRetired, hostVisible, structuralEdgeIsCurrent,
              let host, let presenter, let window else { return false }
        return !window.isHidden && host.viewIfLoaded?.window === window
            && !host.isBeingDismissed && !presenter.isBeingDismissed
    }

    var mayAct: Bool {
        guard mayRead, let host, dismissAction != nil else { return false }
        return host.presentedViewController == nil && !host.isBeingPresented
    }

    func hostDidAppear(_ host: UIViewController) {
        guard self.host === host, !isRetired else { return }
        if !capturedEdge {
            guard let presenter = host.presentingViewController,
                  presenter.presentedViewController === host,
                  let window = host.viewIfLoaded?.window,
                  let root = window.rootViewController else { return }
            self.presenter = presenter
            self.window = window
            self.root = root
            capturedEdge = true
        }
        refreshLifetime()
        guard !isRetired else { return }
        hostVisible = true
        observer?.presentationStateDidChange()
    }

    func hostWillDisappear(_ host: UIViewController) {
        guard self.host === host, !isRetired else { return }
        hostVisible = false
        if host.isBeingDismissed || presenter?.isBeingDismissed == true {
            retire()
        } else {
            observer?.presentationStateDidChange()
        }
    }

    func hostDidDisappear(_ host: UIViewController) {
        guard self.host === host else { return }
        hostVisible = false
        if host.isBeingDismissed || presenter?.isBeingDismissed == true {
            retire()
        } else {
            refreshLifetime()
            observer?.presentationStateDidChange()
        }
    }

    func transitionCompleted(_ host: UIViewController) {
        guard self.host === host else { return }
        refreshLifetime()
        observer?.presentationStateDidChange()
    }

    func refreshLifetime() {
        // A full-screen child can temporarily remove the host's view from its
        // window. Only a broken retained presentation/root edge ends the session.
        if capturedEdge && !structuralEdgeIsCurrent { retire() }
    }

    @discardableResult
    func close() -> Bool {
        refreshLifetime()
        guard mayAct, let dismissAction else { return false }
        // Retire this receiver before the original closure can trigger callbacks.
        retire()
        dismissAction()
        return true
    }

    private func retire() {
        guard !isRetired else { return }
        isRetired = true
        hostVisible = false
        observer?.presentationStateDidChange()
    }
}

@MainActor
final class TemplatePickerHostingController: UIHostingController<TemplatePickerView> {
    private let lifetime: TemplatePickerPresentation

    init(rootView: TemplatePickerView, presentation: TemplatePickerPresentation) {
        lifetime = presentation
        super.init(rootView: rootView)
    }

    @available(*, unavailable)
    required init?(coder aDecoder: NSCoder) {
        fatalError("TemplatePickerHostingController uses the original programmatic picker")
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        lifetime.hostDidAppear(self)
    }

    override func viewWillDisappear(_ animated: Bool) {
        lifetime.hostWillDisappear(self)
        super.viewWillDisappear(animated)
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        lifetime.hostDidDisappear(self)
    }
}

/// One retained receiver and original callback per real host. The model retains
/// this receiver; the receiver only refers weakly back to that original model.
@MainActor
final class TemplatePickerSessionOutput: TemplatePickerViewModuleOutput {
    let presentation: TemplatePickerPresentation
    weak var model: TemplatePickerViewModel?
    private let onSetAsDefaultTemplate: (String) -> Void

    @Injected(\.legacyToastPresenter)
    private var toastPresenter: any ToastPresenterProtocol

    init(
        presentation: TemplatePickerPresentation,
        onSetAsDefaultTemplate: @escaping (String) -> Void
    ) {
        self.presentation = presentation
        self.onSetAsDefaultTemplate = onSetAsDefaultTemplate
    }

    func onTemplatesChanged(_ templates: [ObjectDetails], completion: ([TemplatePickerData]) -> Void) {
        let editorsViews = templates.map { template in
            let editorView = EditorPageCoordinatorView(
                data: EditorPageObject(
                    objectId: template.id,
                    spaceId: template.spaceId,
                    usecase: .embedded
                ),
                showHeader: false
            ).eraseToAnyView()
            return TemplatePickerData(template: template, editorView: editorView)
        }
        completion(editorsViews)
    }
    
    func selectionOptionsView(_ provider: some OptionsItemProvider) -> AnyView {
        SelectionOptionsView(viewModel: SelectionOptionsViewModel(itemProvider: provider))
            .eraseToAnyView()
    }

    func onClose() {
        presentation.close()
    }

    // MARK: - Original ObjectSettingsCoordinatorOutput routes

    func closeEditor() {}

    func showEditorScreen(data: ScreenData) {}

    func didCreateLinkToItself(selfName: String, data: ScreenData) {}

    func didCreateTemplate(templateId: String) {}

    func didTapUseTemplateAsDefault(templateId: String) {
        guard model?.permitsCurrentDefaultForward(templateId) == true,
              presentation.mayAct else { return }
        onSetAsDefaultTemplate(templateId)
    }

    func didUndoRedo() {
        anytypeAssertionFailure("Undo/redo is not available")
    }

    func versionRestored(_ text: String) {
        toastPresenter.show(message: Loc.VersionHistory.Toast.message(text))
    }
}
