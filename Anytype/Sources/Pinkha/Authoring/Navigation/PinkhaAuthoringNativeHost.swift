import Foundation
import SwiftUI
import UIKit
import Combine
import Factory
import Services
import PinkhaKit

/// Presentation lifetime only. The original editor retains its document, input,
/// navigation and write owner; this host observes them without creating another.
@MainActor
final class PinkhaAuthoringNativeHostModel: ObservableObject {
    @Published private var mountedSidebar: PinkhaAuthoringSidebarModel?

    private let accountStorage: any BasicUserInfoStorageProtocol
    private let preferences: UserDefaults
    private weak var observedEditor: EditorPageController?
    private weak var observedWindow: UIWindow?
    private var observedNavigation: PageNavigation?
    private var appeared = false
    // Retained across disappear/reappear so an old native document cannot be
    // relabelled with a newly signed-in account merely by changing preferences.
    private var sourceObservation: (model: ObjectIdentifier, document: ObjectIdentifier, accountID: String)?

    private weak var editor: EditorPageController?
    private weak var window: UIWindow?
    private weak var originalModel: (any EditorPageViewModelProtocol)?
    private weak var document: (any BaseDocumentProtocol)?
    private var accountID = ""
    private var spaceID = ""
    private var objectID = ""
    private var windowID = ""
    private var subscriptions = Set<AnyCancellable>()
    private var sidebarSubscription: AnyCancellable?
    private var scrollSubscriptions = Set<AnyCancellable>()
    private var overlayPresented = false
    private var toolsAfterOverlayDismissal = false

    init(accountStorage: any BasicUserInfoStorageProtocol = Container.shared.basicUserInfoStorage(),
         preferences: UserDefaults = .standard) {
        self.accountStorage = accountStorage
        self.preferences = preferences
    }

    /// Both borrowed values become unavailable immediately when the original
    /// account, document, model or actual scene/window no longer matches.
    var sidebar: PinkhaAuthoringSidebarModel? {
        scopeIsCurrent() ? mountedSidebar : nil
    }

    var pageNavigation: PageNavigation? {
        scopeIsCurrent() && mountedSidebar != nil ? observedNavigation : nil
    }

    var inspectorPresented: Bool {
        guard scopeIsCurrent(), let session = originalModel?.torahSession else { return false }
        return session.presentationHost == .editor && (session.selection != nil || session.isSearchPresented)
    }

    var sidebarPresented: Bool {
        get { sidebar?.state.isPresented == true }
        set {
            guard let sidebar else { return }
            sidebar.state.isPresented = newValue
        }
    }

    func showSidebar(page: PinkhaSidebarPage? = nil) {
        guard let sidebar else { return }
        if let page { sidebar.state.page = page }
        sidebar.state.isPresented = true
    }

    func toggleSidebar() { sidebarPresented.toggle() }
    func hideSidebar() { sidebarPresented = false }

    func appear() {
        appeared = true
        refreshMount()
    }

    func disappear() {
        appeared = false
        detach()
    }

    func receiveWindow(_ window: UIWindow?, editor: EditorPageController, navigation: PageNavigation) {
        observedEditor = editor
        observedWindow = window
        observedNavigation = navigation
        refreshMount()
    }

    func overlayDidPresent() { overlayPresented = true }

    /// Invoked by the actual SwiftUI sheet dismissal completion, never a delay.
    func overlayDidDismiss() {
        overlayPresented = false
        guard toolsAfterOverlayDismissal else { return }
        toolsAfterOverlayDismissal = false
        presentToolsIfCurrent()
    }

    func openTools() {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        if overlayPresented {
            toolsAfterOverlayDismissal = true
            hideSidebar()
        } else {
            presentToolsIfCurrent()
        }
    }

    private func presentToolsIfCurrent() {
        guard scopeIsCurrent(), !inspectorPresented, let editor, let pageNavigation,
              editor.presentedViewController == nil else { return }
        PinkhaAuthoringCoordinator.present(from: editor, pageNavigation: pageNavigation)
    }

    private func refreshMount() {
        guard appeared, let candidateEditor = observedEditor, let candidateWindow = observedWindow,
              candidateEditor.viewIfLoaded?.window === candidateWindow,
              let candidateModel = candidateEditor.viewModel,
              let actualWindowID = candidateWindow.windowScene?.session.persistentIdentifier,
              !actualWindowID.isEmpty, !accountStorage.usersId.isEmpty,
              candidateModel.document.mode.isHandling else {
            detach()
            return
        }
        let candidateDocument = candidateModel.document
        let currentAccount = accountStorage.usersId
        if let sourceObservation, !sameBytes(sourceObservation.accountID, currentAccount),
           sourceObservation.model == ObjectIdentifier(candidateModel)
            || sourceObservation.document == ObjectIdentifier(candidateDocument) {
            detach()
            return
        }
        let sameScope = editor === candidateEditor && window === candidateWindow
            && originalModel === candidateModel && document === candidateDocument
            && sameBytes(accountID, currentAccount) && sameBytes(windowID, actualWindowID)
            && sameBytes(spaceID, candidateDocument.spaceId) && sameBytes(objectID, candidateDocument.objectId)
        if !sameScope {
            detach()
            editor = candidateEditor; window = candidateWindow
            originalModel = candidateModel; document = candidateDocument
            accountID = currentAccount; windowID = actualWindowID
            spaceID = candidateDocument.spaceId; objectID = candidateDocument.objectId
            sourceObservation = (ObjectIdentifier(candidateModel), ObjectIdentifier(candidateDocument), currentAccount)
            // The actual original stream also completes attachment after its async open.
            candidateDocument.syncPublisher.receiveOnMain().sink { [weak self] _ in
                self?.refreshOpenedDocument()
            }.store(in: &subscriptions)
            NotificationCenter.default.publisher(for: UserDefaults.didChangeNotification)
                .receiveOnMain().sink { [weak self] _ in self?.refreshMount() }
                .store(in: &subscriptions)
            NotificationCenter.default.publisher(for: UIApplication.didBecomeActiveNotification)
                .receiveOnMain().sink { [weak self] _ in self?.refreshMount() }
                .store(in: &subscriptions)
        }
        refreshOpenedDocument()
    }

    private func refreshOpenedDocument() {
        guard scopeIsCurrent(requireOpened: false) else { detach(); return }
        guard let document, let editor else { return }
        guard document.isOpened else {
            if mountedSidebar != nil { detach() }
            return
        }
        if mountedSidebar == nil {
            guard editor.pinkhaAuthoringHost == nil || editor.pinkhaAuthoringHost === self else { return }
            let sidebar = PinkhaAuthoringSidebarModel(document: document, accountID: accountID,
                windowID: windowID, preferences: preferences,
                isCurrent: { [weak self] in self?.scopeIsCurrent() == true },
                canNavigate: { [weak self] in self?.canNavigate($0) == true },
                jump: { [weak self] in self?.reveal($0) })
            mountedSidebar = sidebar
            editor.pinkhaAuthoringHost = self
            sidebarSubscription = sidebar.objectWillChange.sink { [weak self] _ in
                self?.objectWillChange.send()
            }
            // KVO observes the native collection view without replacing its delegate,
            // scroll gestures, input session, row identity or restoration behavior.
            editor.collectionView.publisher(for: \.contentOffset, options: [.initial, .new])
                .throttle(for: .milliseconds(80), scheduler: RunLoop.main, latest: true)
                .sink { [weak self] _ in self?.updateActiveHeading() }
                .store(in: &scrollSubscriptions)
            editor.collectionView.publisher(for: \.contentSize, options: [.new])
                .throttle(for: .milliseconds(80), scheduler: RunLoop.main, latest: true)
                .sink { [weak self] _ in self?.updateActiveHeading() }
                .store(in: &scrollSubscriptions)
        }
        updateActiveHeading()
    }

    private func scopeIsCurrent(requireOpened: Bool = true) -> Bool {
        guard appeared, let editor, let window, let originalModel, let document,
              editor === observedEditor, window === observedWindow,
              editor.viewIfLoaded?.window === window, editor.viewModel === originalModel,
              originalModel.document === document, document.mode.isHandling,
              !accountID.isEmpty, sameBytes(accountStorage.usersId, accountID),
              sameBytes(document.spaceId, spaceID), sameBytes(document.objectId, objectID),
              let actualID = window.windowScene?.session.persistentIdentifier,
              sameBytes(actualID, windowID), document.details?.isDeleted != true else { return false }
        return !requireOpened || document.isOpened
    }

    private func canNavigate(_ blockID: String) -> Bool {
        guard scopeIsCurrent(), let editor, document?.infoContainer.get(id: blockID) != nil,
              let item = editor.dataSourceItem(for: blockID),
              editor.dataSource.indexPath(for: item) != nil else { return false }
        return true
    }

    private func reveal(_ blockID: String) {
        guard canNavigate(blockID), let editor else { return }
        // Original reveal only; no synthetic focus/selection or native folding.
        editor.revealBlock(blockId: blockID)
        updateActiveHeading()
    }

    private func updateActiveHeading() {
        guard scopeIsCurrent(), let editor, let sidebar = mountedSidebar else { return }
        let collection = editor.collectionView
        let inset = collection.adjustedContentInset
        let visible = CGRect(x: collection.contentOffset.x + inset.left,
            y: collection.contentOffset.y + inset.top,
            width: max(0, collection.bounds.width - inset.left - inset.right),
            height: max(0, collection.bounds.height - inset.top - inset.bottom))
        let first = collection.indexPathsForVisibleItems.compactMap { index -> (String, CGFloat)? in
            guard let item = editor.dataSource.itemIdentifier(for: index), case .block(let block) = item,
                  let frame = collection.layoutAttributesForItem(at: index)?.frame,
                  frame.intersects(visible) else { return nil }
            return (block.blockId, frame.minY)
        }.min { $0.1 < $1.1 }
        if let first { sidebar.editorDidScroll(firstVisibleBlockID: first.0) }
    }

    private func detach() {
        subscriptions.removeAll(); scrollSubscriptions.removeAll()
        sidebarSubscription = nil
        if editor?.pinkhaAuthoringHost === self { editor?.pinkhaAuthoringHost = nil }
        mountedSidebar?.invalidate()
        if mountedSidebar != nil { mountedSidebar = nil }
        editor = nil; window = nil; originalModel = nil; document = nil
        accountID = ""; spaceID = ""; objectID = ""; windowID = ""
        toolsAfterOverlayDismissal = false
        overlayPresented = false
    }

    private func sameBytes(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }
}

/// Wrap only EditorSwiftUIViewContainer. The original editor remains the same
/// child; original PageNavigation is inherited from this actual SwiftUI scene.
@MainActor
struct PinkhaAuthoringNativeHost<Content: View>: View {
    @StateObject private var model = PinkhaAuthoringNativeHostModel()
    @Environment(\.pageNavigation) private var pageNavigation
    let editor: EditorPageController
    private let content: Content

    init(editor: EditorPageController, @ViewBuilder content: () -> Content) {
        self.editor = editor
        self.content = content()
    }

    var body: some View {
        PinkhaAuthoringEditorLayout(
            sidebarPresented: Binding(get: { model.sidebarPresented }, set: { model.sidebarPresented = $0 }),
            inspectorPresented: model.inspectorPresented,
            onOverlayPresented: { model.overlayDidPresent() },
            onOverlayDismissed: { model.overlayDidDismiss() }) {
                if let sidebar = model.sidebar, let navigation = model.pageNavigation {
                    PinkhaAuthoringSidebarView(model: sidebar,
                        openTools: { model.openTools() }, close: { model.hideSidebar() }) {
                        HomeWidgetsCoordinatorView(data: HomeWidgetData(spaceId: editor.viewModel.document.spaceId),
                            context: .navigation)
                            .pageNavigation(navigation)
                    }
                }
            } editor: {
                content
            }
            .background {
                PinkhaAuthoringWindowProbe { window in
                    model.receiveWindow(window, editor: editor, navigation: pageNavigation)
                }
                .allowsHitTesting(false)
                .accessibilityHidden(true)
            }
            .onAppear { model.appear() }
            .onDisappear { model.disappear() }
    }
}

/// A scene-local attachment observation, not a window registry or polling loop.
@MainActor
private struct PinkhaAuthoringWindowProbe: UIViewRepresentable {
    let update: @MainActor (UIWindow?) -> Void

    func makeUIView(context: Context) -> ProbeView {
        let view = ProbeView()
        view.isUserInteractionEnabled = false
        view.update = update
        return view
    }

    func updateUIView(_ view: ProbeView, context: Context) {
        view.update = update
        view.scheduleObservation()
    }

    static func dismantleUIView(_ view: ProbeView, coordinator: ()) {
        view.observation?.cancel()
        view.update?(nil)
        view.update = nil
    }

    final class ProbeView: UIView {
        var update: (@MainActor (UIWindow?) -> Void)?
        var observation: Task<Void, Never>?

        override func didMoveToWindow() {
            super.didMoveToWindow()
            scheduleObservation()
        }

        override func layoutSubviews() {
            super.layoutSubviews()
            scheduleObservation()
        }

        func scheduleObservation() {
            observation?.cancel()
            observation = Task { @MainActor [weak self] in
                // Leave SwiftUI's update transaction before publishing attachment.
                await Task.yield()
                guard !Task.isCancelled, let self else { return }
                update?(window)
            }
        }
    }
}
