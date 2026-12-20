#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import UIKit
import Services
import UnifiedDocumentsSDK

/// An observed selection in one actual original renderer owner. This is not a
/// permission, a saved event, a source quotation or a programmatic selection command.
public struct AnyManagedOriginalEditorSelection: Sendable {
    public enum State: Sendable {
        case text(nativeBlockID: String, rangeUTF16: NSRange, markedRangeUTF16: NSRange?)
        case blocks(nativeBlockIDs: [String])
        case cleared
    }

    public let reference: UnifiedDocumentReference
    public let ownerGeneration: UUID
    public let state: State
}

/// Real host UI callbacks. None of these callbacks supplies account, native
/// object, participant, annotation or document-write authority.
@MainActor
public struct AnyManagedOriginalEditorHost {
    public let onCloseRequested: () -> Void
    public let onUnsupportedAction: (String) -> Void
    public let onMessage: (String) -> Void
    public let onOpenURL: (URL) -> Void
    public let onError: (any Error) -> Void
    public let onSelectionChanged: ((AnyManagedOriginalEditorSelection) -> Void)?
    public let toolbarConfiguration: AnyManagedOriginalEditorToolbarConfiguration

    public init(onCloseRequested: @escaping () -> Void,
                onUnsupportedAction: @escaping (String) -> Void,
                onMessage: @escaping (String) -> Void,
                onOpenURL: @escaping (URL) -> Void,
                onError: @escaping (any Error) -> Void,
                onSelectionChanged: ((AnyManagedOriginalEditorSelection) -> Void)? = nil,
                toolbarConfiguration: AnyManagedOriginalEditorToolbarConfiguration = .original) {
        self.onCloseRequested = onCloseRequested
        self.onUnsupportedAction = onUnsupportedAction
        self.onMessage = onMessage
        self.onOpenURL = onOpenURL
        self.onError = onError
        self.onSelectionChanged = onSelectionChanged
        self.toolbarConfiguration = toolbarConfiguration
    }
}

/// Presents only this mount's real UIKit controls. Unqualified original routes
/// report their capability; they never resolve the legacy Container or return
/// invented membership/type data.
@MainActor
final class ManagedAnyHostUI: NavigationContextProtocol, TemplatesCoordinatorProtocol,
    SetObjectCreationSettingsCoordinatorProtocol, ToastPresenterProtocol, EditorPageModuleOutput {
    weak var presenter: UIViewController?
    private let host: AnyManagedOriginalEditorHost

    private final class Presented {
        weak var controller: UIViewController?
        init(_ controller: UIViewController) { self.controller = controller }
    }
    private var presented: [Presented] = []

    init(host: AnyManagedOriginalEditorHost) { self.host = host }

    func makeInteraction(reference: UnifiedDocumentReference, ownerGeneration: UUID,
                         isCurrent: @escaping @MainActor () -> Bool) -> EditorHostInteraction {
        let callback = host.onSelectionChanged
        return EditorHostInteraction(contextID: reference.nativeObjectID,
            toolbarConfiguration: host.toolbarConfiguration, isCurrent: isCurrent) { observed in
                let state: AnyManagedOriginalEditorSelection.State
                switch observed {
                case let .text(blockID, range, markedRange):
                    state = .text(nativeBlockID: blockID, rangeUTF16: range, markedRangeUTF16: markedRange)
                case let .blocks(blockIDs): state = .blocks(nativeBlockIDs: blockIDs)
                case .cleared: state = .cleared
                }
                callback?(.init(reference: reference, ownerGeneration: ownerGeneration, state: state))
            }
    }

    private func unsupported(_ route: String) { host.onUnsupportedAction(route) }
    func report(_ error: any Error) { host.onError(error) }

    @discardableResult
    func present(_ controller: UIViewController, animated: Bool,
                 completion: (() -> Void)?) -> AnytypeDismiss {
        presented.removeAll { $0.controller?.presentingViewController == nil }
        guard let root = presenter else {
            unsupported("presentationUnavailable")
            return AnytypeDismiss(dismiss: {})
        }
        let source = presented.last?.controller ?? root
        guard source.presentedViewController == nil else {
            unsupported("presentationAlreadyOwnedByHost")
            return AnytypeDismiss(dismiss: {})
        }
        presented.append(Presented(controller))
        source.present(controller, animated: animated, completion: completion)
        return AnytypeDismiss { [weak self, weak controller] in
            guard let self, let controller,
                  presented.contains(where: { $0.controller === controller }),
                  controller.presentingViewController != nil else { return }
            controller.dismiss(animated: animated)
        }
    }

    func dismissTopPresented(animated: Bool, completion: (() -> Void)?) {
        presented.removeAll { $0.controller?.presentingViewController == nil }
        guard let controller = presented.last?.controller else { completion?(); return }
        controller.dismiss(animated: animated, completion: completion)
    }

    func dismissAllPresented(animated: Bool, completion: (() -> Void)?) {
        presented.removeAll { $0.controller?.presentingViewController == nil }
        guard let controller = presented.first?.controller else { completion?(); return }
        controller.dismiss(animated: animated, completion: completion)
    }

    func push(_ viewControllerToPresent: UIViewController, animated: Bool) {
        unsupported("objectNavigation")
    }
    func pop(animated: Bool) { host.onCloseRequested() }

    func showTemplatesPicker(document: some BaseDocumentProtocol,
                             onSetAsDefaultTemplate: @escaping (String) -> Void) {
        unsupported("templates")
    }
    func showTemplatesPicker(data: TemplatePickerViewModelData,
                             onSetAsDefaultTemplate: @escaping (String) -> Void) {
        unsupported("templates")
    }
    func showTemplateEditing(setting: ObjectCreationSetting,
                             onTemplateSelection: (() -> Void)?,
                             onSetAsDefaultTemplate: @escaping (String) -> Void,
                             completion: (() -> Void)?) {
        unsupported("templates")
    }
    func onObjectTypesSearchAction(setDocument: some SetDocumentProtocol,
                                   completion: @escaping (ObjectType) -> Void) {
        unsupported("objectTypeSearch")
    }
    func templateEditingHandler(setting: ObjectCreationSetting,
                                onSetAsDefaultTemplate: @escaping (String) -> Void,
                                onTemplateSelection: ((ObjectCreationSetting) -> Void)?) {
        unsupported("templates")
    }

    func show(message: String) { host.onMessage(message) }
    func show(message: NSAttributedString) { host.onMessage(message.string) }
    func showSuccessAlert(message: String) { host.onMessage(message) }
    func showFailureAlert(message: String) { host.onMessage(message) }
    func dismiss(completion: @escaping () -> Void) { completion() }
    func showObjectName(_ firstObjectName: String, middleAction: String,
                        secondObjectId: String, spaceId: String,
                        tapHandler: @escaping () -> Void) {
        unsupported("objectNameNavigation")
    }
    func showObjectCompositeAlert(prefixText: String, objectId: String,
                                  spaceId: String, tapHandler: @escaping () -> Void) {
        unsupported("objectNameNavigation")
    }

    func showEditorScreen(data: ScreenData) { unsupported("objectNavigation") }
    func replaceEditorScreen(data: EditorScreenData) { unsupported("objectNavigation") }
    func closeEditor() { host.onCloseRequested() }
    func onSelectCodeLanguage(objectId: String, spaceId: String, blockId: String) {
        unsupported("codeLanguage")
    }
    func showRelationValueEditingView(document: some BaseDocumentProtocol, relation: Property) {
        unsupported("relations")
    }
    func showLinkToObject(data: LinkToObjectSearchModuleData) { unsupported("objectLinks") }
    func showIconPicker(document: some BaseDocumentProtocol) { unsupported("objectIcon") }
    func showTextIconPicker(data: TextIconPickerData) { unsupported("textIcon") }
    func showBlockObjectSearch(data: BlockObjectSearchData) { unsupported("objectSearch") }
    func didUndoRedo() { unsupported("nativeUndoRedo") }
    func versionRestored(_ text: String) { unsupported("versionRestore") }
    #if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
    var openBoard: ((UUID) -> Void)?

    static func boardID(_ url: URL) -> UUID? {
        guard url.scheme?.lowercased() == "itorah", url.host?.lowercased() == "board",
              let id = UUID(uuidString: url.lastPathComponent),
              url.absoluteString.lowercased() == "itorah://board/\(id.uuidString.lowercased())"
        else { return nil }
        return id
    }
    #endif

    func openUrl(_ url: URL) {
        #if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
        if let openBoard, let id = Self.boardID(url) {
            openBoard(id)
            return
        }
        #endif
        guard let scheme = url.scheme?.lowercased(), ["https", "http"].contains(scheme) else {
            unsupported("unqualifiedSourceLink")
            return
        }
        host.onOpenURL(url)
    }
    func showSyncStatusInfo(spaceId: String) { unsupported("peerConvergenceStatus") }
    func showAddPropertyInfoView(document: some BaseDocumentProtocol,
                                onSelect: @escaping (PropertyDetails, _ isNew: Bool) -> Void) {
        unsupported("relations")
    }
    func showCamera(_ data: SimpleCameraData) { unsupported("cameraAttachment") }
    func onWidgetsSelected(spaceId: String) { unsupported("workspaceWidgets") }
    func showFailureToast(message: String) { host.onMessage(message) }
    func showCoverPicker(document: some BaseDocumentProtocol) { unsupported("objectCover") }
}
#endif
