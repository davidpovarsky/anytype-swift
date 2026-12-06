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
    private var navigationTask: Task<Void, Never>?
    private var navigationEpoch: UInt64 = 0
    private struct NavigationRequest {
        let blockID: String
        let expanded: Bool?
        let epoch: UInt64
        let context: PinkhaNativeBlockNavigation.Context
    }
    private var pendingNavigation: NavigationRequest?
    private var pendingAssociation: PinkhaNativeDocumentAssociation.Request?
    private var pendingBacklinks: PinkhaNativeBacklinks.Request?
    private var pendingLinkedDocument: PinkhaNativeLinkedDocument.Request?
    private var pendingAttachmentPreview: PinkhaNativeAttachmentPreview.Request?
    private var pendingSourceLocation: (request: PinkhaNativeSourceLocations.Request, epoch: UInt64)?
    private var mountedFootnoteFeed: PinkhaNativeFootnoteDisplayFeed?
    private var footnoteInitializationError: Error?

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

    var footnoteDisplayFeed: PinkhaNativeFootnoteDisplayFeed? {
        guard scopeIsCurrent(), let mountedFootnoteFeed, mountedFootnoteFeed.isCurrent else { return nil }
        return mountedFootnoteFeed
    }

    /// Diagnostic state only; a consumer must not infer native UI acceptance.
    var footnoteDisplayError: Error? {
        guard scopeIsCurrent() else { return nil }
        return mountedFootnoteFeed?.lastFailure ?? footnoteInitializationError
    }

    var inspectorPresented: Bool {
        guard scopeIsCurrent(), let session = originalModel?.torahSession else { return false }
        return session.presentationHost == .editor
            && (session.selection != nil || session.isSearchPresented || session.isInspectorPending)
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
        if toolsAfterOverlayDismissal {
            toolsAfterOverlayDismissal = false
            pendingNavigation = nil
            pendingAssociation = nil
            pendingBacklinks = nil
            pendingLinkedDocument = nil
            pendingAttachmentPreview = nil
            pendingSourceLocation = nil
            presentToolsIfCurrent()
        } else if let pending = pendingSourceLocation {
            pendingSourceLocation = nil
            openSourceLocationIfCurrent(pending.request, epoch: pending.epoch)
        } else if let request = pendingAttachmentPreview {
            pendingAttachmentPreview = nil
            pendingSourceLocation = nil
            openAttachmentPreviewIfCurrent(request)
        } else if let request = pendingLinkedDocument {
            pendingLinkedDocument = nil
            pendingAttachmentPreview = nil
            pendingSourceLocation = nil
            openLinkedDocumentIfCurrent(request)
        } else if let request = pendingBacklinks {
            pendingBacklinks = nil
            pendingLinkedDocument = nil
            pendingAttachmentPreview = nil
            pendingSourceLocation = nil
            openBacklinksIfCurrent(request)
        } else if let request = pendingAssociation {
            pendingAssociation = nil
            pendingBacklinks = nil
            pendingLinkedDocument = nil
            pendingAttachmentPreview = nil
            pendingSourceLocation = nil
            openAssociationIfCurrent(request)
        } else if let request = pendingNavigation {
            pendingNavigation = nil
            guard !inspectorPresented else { return }
            startNavigation(request)
        }
    }

    func openTools() {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        navigationTask?.cancel(); navigationEpoch &+= 1; pendingNavigation = nil
        pendingAssociation = nil
        pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        if overlayPresented {
            toolsAfterOverlayDismissal = true
            hideSidebar()
        } else {
            presentToolsIfCurrent()
        }
    }

    func inspectorDidChange(_ presented: Bool) {
        guard presented else { return }
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; toolsAfterOverlayDismissal = false
        pendingAssociation = nil
        pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
    }

    func openDocumentAssociation(_ request: PinkhaNativeDocumentAssociation.Request) {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; toolsAfterOverlayDismissal = false
        pendingAssociation = nil
        pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        if overlayPresented {
            pendingAssociation = request
            hideSidebar()
        } else {
            openAssociationIfCurrent(request)
        }
    }

    private func openAssociationIfCurrent(_ request: PinkhaNativeDocumentAssociation.Request) {
        guard scopeIsCurrent(), !inspectorPresented, let editor else { return }
        do { try request.open(from: editor) }
        catch {
            guard scopeIsCurrent() else { return }
            mountedSidebar?.reportNavigationFailure(error)
            if !inspectorPresented, editor.presentedViewController == nil { showSidebar() }
        }
    }

    func openBacklinks(_ request: PinkhaNativeBacklinks.Request) {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; toolsAfterOverlayDismissal = false
        pendingAssociation = nil; pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        if overlayPresented {
            pendingBacklinks = request
            hideSidebar()
        } else {
            openBacklinksIfCurrent(request)
        }
    }

    private func openBacklinksIfCurrent(_ request: PinkhaNativeBacklinks.Request) {
        guard scopeIsCurrent(), !inspectorPresented, let editor else { return }
        do { try request.open(from: editor) }
        catch {
            guard scopeIsCurrent() else { return }
            mountedSidebar?.reportNavigationFailure(error)
            if !inspectorPresented, editor.presentedViewController == nil { showSidebar() }
        }
    }

    func openLinkedDocument(_ request: PinkhaNativeLinkedDocument.Request) {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; toolsAfterOverlayDismissal = false
        pendingAssociation = nil; pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        if overlayPresented {
            pendingLinkedDocument = request
            hideSidebar()
        } else {
            openLinkedDocumentIfCurrent(request)
        }
    }

    private func openLinkedDocumentIfCurrent(_ request: PinkhaNativeLinkedDocument.Request) {
        guard scopeIsCurrent(), !inspectorPresented, let editor else { return }
        do { try request.open(from: editor) }
        catch {
            guard scopeIsCurrent() else { return }
            mountedSidebar?.reportNavigationFailure(error)
            if !inspectorPresented, editor.presentedViewController == nil { showSidebar() }
        }
    }

    func openSourceLocation(_ request: PinkhaNativeSourceLocations.Request) {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; toolsAfterOverlayDismissal = false
        pendingAssociation = nil; pendingBacklinks = nil
        pendingLinkedDocument = nil; pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        let epoch = navigationEpoch
        if overlayPresented {
            pendingSourceLocation = (request, epoch)
            hideSidebar()
        } else {
            openSourceLocationIfCurrent(request, epoch: epoch)
        }
    }

    private func openSourceLocationIfCurrent(_ request: PinkhaNativeSourceLocations.Request, epoch: UInt64) {
        guard scopeIsCurrent(), !inspectorPresented, navigationEpoch == epoch, let editor else { return }
        navigationTask = Task { @MainActor [weak self, weak editor] in
            guard let self, let editor else { return }
            do {
                try await request.open(from: editor) { [weak self, weak editor] in
                    guard !Task.isCancelled, let self, let editor, self.editor === editor,
                          self.scopeIsCurrent(), !self.inspectorPresented, self.navigationEpoch == epoch else {
                        throw PinkhaNativeBlockNavigationError.staleContext
                    }
                }
                guard !Task.isCancelled, self.scopeIsCurrent(), self.navigationEpoch == epoch else { return }
                self.updateActiveHeading()
            } catch {
                guard !Task.isCancelled, !(error is CancellationError),
                      self.scopeIsCurrent(), self.navigationEpoch == epoch else { return }
                self.mountedSidebar?.reportNavigationFailure(error)
                if !self.inspectorPresented, editor.presentedViewController == nil { self.showSidebar() }
            }
        }
    }

    func openAttachmentPreview(_ request: PinkhaNativeAttachmentPreview.Request) {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; toolsAfterOverlayDismissal = false
        pendingAssociation = nil; pendingBacklinks = nil
        pendingLinkedDocument = nil; pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        if overlayPresented {
            pendingAttachmentPreview = request
            hideSidebar()
        } else {
            openAttachmentPreviewIfCurrent(request)
        }
    }

    private func openAttachmentPreviewIfCurrent(_ request: PinkhaNativeAttachmentPreview.Request) {
        guard scopeIsCurrent(), !inspectorPresented, let editor else { return }
        do { try request.open(from: editor) }
        catch {
            guard scopeIsCurrent() else { return }
            mountedSidebar?.reportNavigationFailure(error)
            if !inspectorPresented, editor.presentedViewController == nil { showSidebar() }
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
                makeSearchContext: { [weak self] in
                    guard let self, self.scopeIsCurrent(), let editor = self.editor else {
                        throw PinkhaNativeBlockNavigationError.staleContext
                    }
                    return try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .unchanged)
                },
                changeChapter: { [weak self] blockID, expanded in
                    self?.navigate(blockID, expanded: expanded)
                },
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
        if mountedFootnoteFeed?.isCurrent != true {
            mountedFootnoteFeed?.invalidate(); mountedFootnoteFeed = nil
            do {
                mountedFootnoteFeed = try .init(editor: editor, accountStorage: accountStorage,
                    isCurrent: { [weak self] in self?.scopeIsCurrent() == true })
                footnoteInitializationError = nil
            } catch {
                // Original lifetime/permission failure remains explicit; never
                // create a substitute owner merely to supply an ordinal.
                footnoteInitializationError = error
            }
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
        scopeIsCurrent() && document?.infoContainer.get(id: blockID) != nil
    }

    private func reveal(_ blockID: String) {
        navigate(blockID, expanded: nil)
    }

    private func navigate(_ blockID: String, expanded: Bool?) {
        guard canNavigate(blockID), let editor else { return }
        navigationTask?.cancel()
        navigationEpoch &+= 1
        pendingNavigation = nil; toolsAfterOverlayDismissal = false
        pendingAssociation = nil
        pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        do {
            let request = NavigationRequest(blockID: blockID, expanded: expanded, epoch: navigationEpoch,
                context: try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .documentOnly))
            if overlayPresented, expanded == nil {
                pendingNavigation = request
                hideSidebar()
            } else {
                startNavigation(request)
            }
        } catch {
            mountedSidebar?.reportNavigationFailure(error)
        }
    }

    private func startNavigation(_ request: NavigationRequest) {
        guard scopeIsCurrent(), navigationEpoch == request.epoch,
              let editor = try? request.context.validate() else { return }
        navigationTask = Task { @MainActor [weak self, weak editor] in
            guard !Task.isCancelled, let self, let editor,
                  self.navigationEpoch == request.epoch, self.scopeIsCurrent(), self.editor === editor else { return }
            do {
                try request.context.validate()
                if let expanded = request.expanded {
                    try await PinkhaNativeBlockNavigation.setDisclosure(expanded: expanded,
                        blockID: request.blockID, from: editor)
                } else {
                    try await PinkhaNativeBlockNavigation.reveal(blockID: request.blockID, from: editor)
                }
                try request.context.validate()
                guard !Task.isCancelled, self.navigationEpoch == request.epoch, self.scopeIsCurrent() else { return }
                self.updateActiveHeading()
            } catch {
                guard !Task.isCancelled, !(error is CancellationError), self.navigationEpoch == request.epoch,
                      self.scopeIsCurrent(), (try? request.context.validate()) != nil else { return }
                self.mountedSidebar?.reportNavigationFailure(error)
                if !self.inspectorPresented, editor.presentedViewController == nil {
                    // A failed compact jump returns to its existing sidebar so
                    // the real failure is visible, rather than hidden offscreen.
                    self.showSidebar()
                }
            }
        }
    }

    private func updateActiveHeading() {
        guard scopeIsCurrent(), let editor, let sidebar = mountedSidebar else { return }
        let collection = editor.collectionView
        let feed = footnoteDisplayFeed
        for cell in collection.visibleCells { PinkhaNativeFootnoteDisplayFeed.bind(in: cell, feed: feed) }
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
        navigationTask?.cancel(); navigationTask = nil; navigationEpoch &+= 1
        pendingNavigation = nil
        pendingAssociation = nil
        pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        mountedFootnoteFeed?.invalidate(); mountedFootnoteFeed = nil
        if let editor {
            for cell in editor.collectionView.visibleCells { PinkhaNativeFootnoteDisplayFeed.bind(in: cell, feed: nil) }
        }
        footnoteInitializationError = nil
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
                        openTools: { model.openTools() }, close: { model.hideSidebar() },
                        openAssociation: { model.openDocumentAssociation($0) },
                        openBacklinks: { model.openBacklinks($0) },
                        openLinkedDocument: { model.openLinkedDocument($0) },
                        openAttachmentPreview: { model.openAttachmentPreview($0) },
                        openSourceLocation: { model.openSourceLocation($0) }) {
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
            .onChange(of: model.inspectorPresented) { _, presented in model.inspectorDidChange(presented) }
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
