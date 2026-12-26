import Foundation
import SwiftUI
import UIKit
import Combine
import Factory
import Services
import PinkhaKit

/// Local presentation and dispatch bookkeeping only. Native account/owner,
/// document and UIKit presentation authority are revalidated by the real Host.
enum PinkhaAuthoringLibraryDestination: Equatable {
    case library, recentOpen, recentEdit

    func screen(in spaceID: String) -> ScreenData {
        switch self {
        case .library: .widget(HomeWidgetData(spaceId: spaceID))
        case .recentOpen: .editor(RecentWidgetType.recentOpen.editorScreenData(spaceId: spaceID))
        case .recentEdit: .editor(RecentWidgetType.recentEdit.editorScreenData(spaceId: spaceID))
        }
    }
}

struct PinkhaAuthoringLibraryNavigation {
    struct Scope: Equatable {
        let accountID: String
        let spaceID: String
        let objectID: String
        let windowID: String
        let editorIdentity: ObjectIdentifier
        let modelIdentity: ObjectIdentifier
        let documentIdentity: ObjectIdentifier
        let windowIdentity: ObjectIdentifier
        let libraryPresentationID: UUID

        var hasRequiredIDs: Bool {
            !accountID.isEmpty && !spaceID.isEmpty && !objectID.isEmpty && !windowID.isEmpty
        }

        static func == (lhs: Scope, rhs: Scope) -> Bool {
            lhs.accountID.utf8.elementsEqual(rhs.accountID.utf8)
                && lhs.spaceID.utf8.elementsEqual(rhs.spaceID.utf8)
                && lhs.objectID.utf8.elementsEqual(rhs.objectID.utf8)
                && lhs.windowID.utf8.elementsEqual(rhs.windowID.utf8)
                && lhs.editorIdentity == rhs.editorIdentity
                && lhs.modelIdentity == rhs.modelIdentity
                && lhs.documentIdentity == rhs.documentIdentity
                && lhs.windowIdentity == rhs.windowIdentity
                && lhs.libraryPresentationID == rhs.libraryPresentationID
        }
    }

    struct Request {
        let id = UUID()
        let destination: PinkhaAuthoringLibraryDestination
        let scope: Scope
        let overlayID: UUID?

        var screen: ScreenData {
            destination.screen(in: scope.spaceID)
        }
    }

    struct SearchRequest {
        let id = UUID()
        let scope: Scope
        let overlayID: UUID?
    }

    /// Created only by a successful local take. The Host separately validates
    /// the original native Context before taking; this is not native authority.
    @MainActor
    final class SearchDispatch {
        let requestID: UUID
        let scope: Scope
        private var consumed = false

        fileprivate init(requestID: UUID, scope: Scope) {
            self.requestID = requestID
            self.scope = scope
        }

        /// Consume before the existing Void callback, including reentrant calls.
        /// No search presentation, result or close acknowledgement is inferred.
        @discardableResult
        func perform(using navigation: PageNavigation) -> Bool {
            guard !consumed else { return false }
            consumed = true
            navigation.openSearch()
            return true
        }
    }

    private(set) var pending: Request?
    private(set) var pendingSearch: SearchRequest?
    private(set) var activeOverlayID: UUID?
    private(set) var completedOverlayID: UUID?
    private var consumedScope: Scope?

    mutating func overlayDidPresent(_ id: UUID) {
        guard activeOverlayID != id else { return }
        pending = nil
        pendingSearch = nil
        activeOverlayID = id
        completedOverlayID = nil
    }

    /// Only the matching compact inspector dismissal calls this in the Host.
    @discardableResult
    mutating func overlayDidDismiss(_ id: UUID) -> Bool {
        guard activeOverlayID == id else { return false }
        activeOverlayID = nil
        completedOverlayID = id
        return true
    }

    func canBegin(scope: Scope, requiresOverlay: Bool) -> Bool {
        scope.hasRequiredIDs && pending == nil && pendingSearch == nil && consumedScope != scope
            && (requiresOverlay ? activeOverlayID != nil : activeOverlayID == nil)
    }

    mutating func begin(destination: PinkhaAuthoringLibraryDestination, scope: Scope, requiresOverlay: Bool) -> Request? {
        guard canBegin(scope: scope, requiresOverlay: requiresOverlay) else { return nil }
        let request = Request(destination: destination, scope: scope,
            overlayID: requiresOverlay ? activeOverlayID : nil)
        pending = request
        return request
    }

    /// Take before invoking PageNavigation. It returns a dispatch intent, never a
    /// native completion, persistence acknowledgement or permission substitute.
    mutating func take(id: UUID, currentScope: Scope, dismissedOverlayID: UUID?) -> Request? {
        guard let request = pending, request.id == id else { return nil }
        guard request.scope == currentScope, currentScope.hasRequiredIDs else {
            pending = nil
            return nil
        }
        guard activeOverlayID == nil else { return nil }
        if let required = request.overlayID {
            guard dismissedOverlayID == required, completedOverlayID == required else { return nil }
        } else {
            guard dismissedOverlayID == nil else { return nil }
        }
        pending = nil
        consumedScope = request.scope
        return request
    }

    mutating func beginSearch(scope: Scope, requiresOverlay: Bool) -> SearchRequest? {
        guard canBegin(scope: scope, requiresOverlay: requiresOverlay) else { return nil }
        let request = SearchRequest(scope: scope, overlayID: requiresOverlay ? activeOverlayID : nil)
        pendingSearch = request
        return request
    }

    @MainActor
    mutating func takeSearch(id: UUID, currentScope: Scope, dismissedOverlayID: UUID?) -> SearchDispatch? {
        guard let request = pendingSearch, request.id == id else { return nil }
        guard request.scope == currentScope, currentScope.hasRequiredIDs else {
            pendingSearch = nil
            return nil
        }
        guard activeOverlayID == nil else { return nil }
        if let required = request.overlayID {
            guard dismissedOverlayID == required, completedOverlayID == required else { return nil }
        } else {
            guard dismissedOverlayID == nil else { return nil }
        }
        pendingSearch = nil
        consumedScope = request.scope
        return SearchDispatch(requestID: request.id, scope: request.scope)
    }

    mutating func retire() {
        pending = nil
        pendingSearch = nil
    }

    var isDetached: Bool {
        pending == nil && pendingSearch == nil && activeOverlayID == nil
            && completedOverlayID == nil && consumedScope == nil
    }

    mutating func detach() {
        pending = nil
        pendingSearch = nil
        activeOverlayID = nil
        completedOverlayID = nil
        consumedScope = nil
    }
}

/// Captured when the inspector binding or close button is rendered. A logical
/// close/reopen can reuse both the model and the compact appearance controller.
@MainActor
struct PinkhaAuthoringSidebarPresentation {
    private weak var sidebar: PinkhaAuthoringSidebarModel?
    private let id: UUID?

    init(_ sidebar: PinkhaAuthoringSidebarModel?) {
        self.sidebar = sidebar
        id = sidebar?.sidebarPresentationID
    }

    func withCurrentSidebar(_ current: PinkhaAuthoringSidebarModel?, perform: (PinkhaAuthoringSidebarModel) -> Void) {
        guard let sidebar, current === sidebar, sidebar.sidebarPresentationID == id else { return }
        perform(sidebar)
    }
}

/// A new compact controller can replace the visible sheet without an
/// intervening isPresented change. Keep the last weak snapshot across a
/// dismissal, since UIKit may deliver that completion before the next appear.
@MainActor
struct PinkhaAuthoringCompactSidebar {
    private var appearanceID: UUID?
    private var presentation: PinkhaAuthoringSidebarPresentation?

    mutating func didPresent(_ id: UUID, sidebar: PinkhaAuthoringSidebarModel?) {
        guard id != appearanceID else { return }
        presentation?.withCurrentSidebar(sidebar) { current in
            if current.state.isPresented { current.retireSidebarPresentation() }
        }
        appearanceID = id
        presentation = PinkhaAuthoringSidebarPresentation(sidebar)
    }

    func didDismiss(_ id: UUID, sidebar: PinkhaAuthoringSidebarModel?) {
        guard id == appearanceID else { return }
        presentation?.withCurrentSidebar(sidebar) { $0.retireSourceRefresh() }
    }
}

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
    private var sourceOverlay = PinkhaAuthoringCompactSidebar()
    private var pendingAuthoringAction: PinkhaAuthoringAction?
    private var navigationTask: Task<Void, Never>?
    private var navigationEpoch: UInt64 = 0
    @Published private var libraryNavigation = PinkhaAuthoringLibraryNavigation()
    private var libraryRequestContext: (id: UUID, epoch: UInt64, context: PinkhaNativeBlockNavigation.Context)?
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

    func showDocumentContents(from source: EditorPageController) {
        guard editor === source, source.pinkhaAuthoringHost === self,
              scopeIsCurrent(), !inspectorPresented, source.presentedViewController == nil else { return }
        showSidebar(page: .document)
    }

    func showSidebar(page: PinkhaSidebarPage? = nil) {
        guard let sidebar else { return }
        retireLibraryNavigation()
        if let page { sidebar.state.page = page }
        sidebar.state.isPresented = true
    }

    func toggleSidebar() { sidebarPresented.toggle() }
    func hideSidebar() {
        retireLibraryNavigation()
        sidebarPresented = false
    }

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

    /// Invoked by the compact inspector dismissal completion.
    func overlayDidDismiss() {
        overlayPresented = false
        if let action = pendingAuthoringAction {
            pendingAuthoringAction = nil
            pendingNavigation = nil
            pendingAssociation = nil
            pendingBacklinks = nil
            pendingLinkedDocument = nil
            pendingAttachmentPreview = nil
            pendingSourceLocation = nil
            presentAuthoringActionIfCurrent(action)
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

    var canOpenLibraryRecent: Bool {
        guard !inspectorPresented, let scope = currentLibraryScope(),
              mountedSidebar?.state.isPresented == true else { return false }
        return libraryNavigation.canBegin(scope: scope, requiresOverlay: overlayPresented)
    }

    func openLibraryDestination(_ action: PinkhaAuthoringLibraryRenderedAction) {
        action.withCurrentSidebar(mountedSidebar) { destination in
            guard !Task.isCancelled, scopeIsCurrent(), !inspectorPresented,
                  mountedSidebar?.state.isPresented == true, let editor,
                  let scope = currentLibraryScope(),
                  libraryNavigation.canBegin(scope: scope, requiresOverlay: overlayPresented) else { return }
            do {
                // This is the original owner-bound Context, not a local UI UUID.
                let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .documentOnly)
                try context.validate()
                guard let request = libraryNavigation.begin(destination: destination, scope: scope,
                                                            requiresOverlay: overlayPresented) else { return }
                navigationTask?.cancel(); navigationEpoch &+= 1
                pendingNavigation = nil; pendingAuthoringAction = nil
                pendingAssociation = nil; pendingBacklinks = nil
                pendingLinkedDocument = nil; pendingAttachmentPreview = nil; pendingSourceLocation = nil
                libraryRequestContext = (request.id, navigationEpoch, context)
                if request.overlayID != nil {
                    // Do not call the explicit-user-close action: this admitted request
                    // owns the closing transition and waits for UIKit to uncover the editor.
                    sidebarPresented = false
                } else {
                    openLibraryRecentIfCurrent(id: request.id, dismissedOverlayID: nil)
                }
            } catch {
                retireLibraryNavigation()
                guard scopeIsCurrent(), !inspectorPresented else { return }
                mountedSidebar?.reportNavigationFailure(error)
            }
        }
    }

    func openLibrarySearch(_ action: PinkhaAuthoringLibrarySearchRenderedAction) {
        action.withCurrentSidebar(mountedSidebar) {
            guard !Task.isCancelled, scopeIsCurrent(), !inspectorPresented,
                  mountedSidebar?.state.isPresented == true, let editor,
                  let scope = currentLibraryScope(),
                  libraryNavigation.canBegin(scope: scope, requiresOverlay: overlayPresented) else { return }
            do {
                let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .documentOnly)
                try context.validate()
                guard let request = libraryNavigation.beginSearch(scope: scope,
                                                                  requiresOverlay: overlayPresented) else { return }
                navigationTask?.cancel(); navigationEpoch &+= 1
                pendingNavigation = nil; pendingAuthoringAction = nil
                pendingAssociation = nil; pendingBacklinks = nil
                pendingLinkedDocument = nil; pendingAttachmentPreview = nil; pendingSourceLocation = nil
                libraryRequestContext = (request.id, navigationEpoch, context)
                // The admitted request owns this close. Both layouts leave the
                // Library; a later explicit reopen creates a new local visit.
                // Compact waits for the identity-bearing dismissal callback.
                sidebarPresented = false
                if request.overlayID == nil {
                    openLibrarySearchIfCurrent(id: request.id, dismissedOverlayID: nil)
                }
            } catch {
                retireLibraryNavigation()
                guard scopeIsCurrent(), !inspectorPresented else { return }
                mountedSidebar?.reportNavigationFailure(error)
            }
        }
    }

    private func openLibrarySearchIfCurrent(id: UUID, dismissedOverlayID: UUID?) {
        guard !Task.isCancelled, !inspectorPresented, let scope = currentLibraryScope(),
              let retained = libraryRequestContext, retained.id == id,
              retained.epoch == navigationEpoch, let editor, let navigation = pageNavigation else {
            retireLibraryNavigation()
            return
        }
        do {
            try retained.context.validate()
            let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            try uncovered.validate()
            guard let dispatch = libraryNavigation.takeSearch(id: id, currentScope: scope,
                                                               dismissedOverlayID: dismissedOverlayID) else {
                retireLibraryNavigation()
                return
            }
            libraryRequestContext = nil
            dispatch.perform(using: navigation)
        } catch {
            retireLibraryNavigation()
            guard scopeIsCurrent(), !inspectorPresented else { return }
            mountedSidebar?.reportNavigationFailure(error)
            if editor.presentedViewController == nil { showSidebar() }
        }
    }

    private func currentLibraryScope() -> PinkhaAuthoringLibraryNavigation.Scope? {
        guard scopeIsCurrent(), let sidebar = mountedSidebar, sidebar.state.page == .library,
              sidebar.supportsLibraryNavigation,
              let editor, let originalModel, let document, let window else { return nil }
        return .init(accountID: accountID, spaceID: spaceID, objectID: objectID, windowID: windowID,
            editorIdentity: ObjectIdentifier(editor), modelIdentity: ObjectIdentifier(originalModel),
            documentIdentity: ObjectIdentifier(document), windowIdentity: ObjectIdentifier(window),
            libraryPresentationID: sidebar.libraryPresentationID)
    }

    private func openLibraryRecentIfCurrent(id: UUID, dismissedOverlayID: UUID?) {
        guard !Task.isCancelled, !inspectorPresented, let scope = currentLibraryScope(),
              let retained = libraryRequestContext, retained.id == id,
              retained.epoch == navigationEpoch, let editor, let navigation = pageNavigation else {
            retireLibraryNavigation()
            return
        }
        do {
            try retained.context.validate()
            let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            try uncovered.validate()
            guard let request = libraryNavigation.take(id: id, currentScope: scope,
                                                       dismissedOverlayID: dismissedOverlayID) else {
                retireLibraryNavigation()
                return
            }
            // Consume before invoking the existing Void callback. Reentrancy cannot
            // dispatch again; loading/Back/App completion remain native boundaries.
            libraryRequestContext = nil
            navigation.open(request.screen)
        } catch {
            retireLibraryNavigation()
            guard scopeIsCurrent(), !inspectorPresented else { return }
            mountedSidebar?.reportNavigationFailure(error)
            if editor.presentedViewController == nil { showSidebar() }
        }
    }

    private func retireLibraryNavigation() {
        libraryRequestContext = nil
        libraryNavigation.retire()
    }

    /// Identity comes from the compact inspector appearance.
    func overlayDidPresent(_ presentationID: UUID) {
        if libraryNavigation.activeOverlayID != presentationID {
            sourceOverlay.didPresent(presentationID, sidebar: sidebar)
            retireLibraryNavigation()
        }
        libraryNavigation.overlayDidPresent(presentationID)
        overlayDidPresent()
    }

    /// Old or duplicate sheet callbacks cannot consume a newer presentation.
    func overlayDidDismiss(_ presentationID: UUID) {
        guard libraryNavigation.overlayDidDismiss(presentationID) else { return }
        sourceOverlay.didDismiss(presentationID, sidebar: sidebar)
        if let pending = libraryNavigation.pendingSearch {
            overlayPresented = false
            openLibrarySearchIfCurrent(id: pending.id, dismissedOverlayID: presentationID)
        } else if let pending = libraryNavigation.pending {
            overlayPresented = false
            openLibraryRecentIfCurrent(id: pending.id, dismissedOverlayID: presentationID)
        } else {
            overlayDidDismiss()
        }
    }

    func openAuthoringAction(_ action: PinkhaAuthoringAction) {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        retireLibraryNavigation()
        navigationTask?.cancel(); navigationEpoch &+= 1; pendingNavigation = nil
        pendingAssociation = nil
        pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
        if overlayPresented {
            pendingAuthoringAction = action
            hideSidebar()
        } else {
            presentAuthoringActionIfCurrent(action)
        }
    }

    func sourceRefreshRead(in source: PinkhaAuthoringSidebarModel) -> @MainActor () async throws -> Void {
        let current = { @MainActor [weak self, weak source] in
            guard let self, let source else { return false }
            return self.scopeIsCurrent() && !self.inspectorPresented && self.sidebar === source
        }
        return { [weak self] in
            guard current(), let editor = self?.editor,
                  let controller = PinkhaAuthoringCoordinator.makeController(from: editor) else {
                throw CancellationError()
            }
            do { try await controller.refreshSources() }
            catch {
                guard current() else { throw CancellationError() }
                throw error
            }
            guard current() else { throw CancellationError() }
        }
    }

    func inspectorDidChange(_ presented: Bool) {
        guard presented else { return }
        mountedSidebar?.retireSidebarPresentation()
        retireLibraryNavigation()
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; pendingAuthoringAction = nil
        pendingAssociation = nil
        pendingBacklinks = nil
        pendingLinkedDocument = nil
        pendingAttachmentPreview = nil
        pendingSourceLocation = nil
    }

    func openDocumentAssociation(_ request: PinkhaNativeDocumentAssociation.Request) {
        guard scopeIsCurrent(), !inspectorPresented else { return }
        retireLibraryNavigation()
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; pendingAuthoringAction = nil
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
        retireLibraryNavigation()
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; pendingAuthoringAction = nil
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
        retireLibraryNavigation()
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; pendingAuthoringAction = nil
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
        retireLibraryNavigation()
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; pendingAuthoringAction = nil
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
        retireLibraryNavigation()
        navigationTask?.cancel(); navigationEpoch &+= 1
        pendingNavigation = nil; pendingAuthoringAction = nil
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

    private func presentAuthoringActionIfCurrent(_ action: PinkhaAuthoringAction) {
        guard scopeIsCurrent(), !inspectorPresented, let editor,
              editor.presentedViewController == nil else { return }
        PinkhaAuthoringCoordinator.present(action, from: editor)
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
        retireLibraryNavigation()
        navigationTask?.cancel()
        navigationEpoch &+= 1
        pendingNavigation = nil; pendingAuthoringAction = nil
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
        libraryRequestContext = nil
        sourceOverlay = PinkhaAuthoringCompactSidebar()
        // A covered editor detaches on every window observation. Publishing without a change
        // re-renders the host, which observes again: an endless loop at full CPU.
        if !libraryNavigation.isDetached { libraryNavigation.detach() }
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
        pendingAuthoringAction = nil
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
    @Environment(\.horizontalSizeClass) private var horizontalSizeClass
    let editor: EditorPageController
    private let content: Content

    init(editor: EditorPageController, @ViewBuilder content: () -> Content) {
        self.editor = editor
        self.content = content()
    }

    var body: some View {
        let presentation = PinkhaAuthoringSidebarPresentation(model.sidebar)
        content
            .inspector(isPresented: Binding(
                get: { model.sidebarPresented && !model.inspectorPresented },
                set: { presented in
                    guard !model.inspectorPresented else { return }
                    presentation.withCurrentSidebar(model.sidebar) { $0.state.isPresented = presented }
                }
            )) {
                if let sidebar = model.sidebar {
                    let closePresentation = PinkhaAuthoringSidebarPresentation(sidebar)
                    VStack(spacing: 0) {
                        // Regular width is a system inspector column; compact is a sheet.
                        if horizontalSizeClass == .compact { DragIndicator() }
                        PinkhaAuthoringSidebarView(model: sidebar,
                            openAuthoringAction: { model.openAuthoringAction($0) },
                            refreshSources: model.sourceRefreshRead(in: sidebar),
                            close: {
                                guard !model.inspectorPresented else { return }
                                closePresentation.withCurrentSidebar(model.sidebar) { _ in model.hideSidebar() }
                            },
                            openAssociation: { model.openDocumentAssociation($0) },
                            openBacklinks: { model.openBacklinks($0) },
                            openLinkedDocument: { model.openLinkedDocument($0) },
                            openAttachmentPreview: { model.openAttachmentPreview($0) },
                            openSourceLocation: { model.openSourceLocation($0) },
                            openLibraryRecent: { model.openLibraryDestination($0) },
                            openLibrarySearch: { model.openLibrarySearch($0) },
                            libraryNavigationIsAvailable: model.canOpenLibraryRecent,
                            openLibrary: { model.openLibraryDestination($0) })
                    }
                        .background(horizontalSizeClass == .compact
                            ? Color.Background.secondary : Color.Background.primary)
                        .background {
                            if horizontalSizeClass == .compact {
                                PinkhaAuthoringInspectorAppearance(
                                    appear: { model.overlayDidPresent($0) },
                                    dismiss: { model.overlayDidDismiss($0) })
                                    .allowsHitTesting(false)
                                    .accessibilityHidden(true)
                            }
                        }
                        .inspectorColumnWidth(min: 280, ideal: 340, max: 460)
                        .presentationDetents([.large])
                }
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

/// UIKit appearance callbacks cover the adaptive inspector's compact sheet
/// without observing a global presentation controller or replacing its delegate.
@MainActor
private struct PinkhaAuthoringInspectorAppearance: UIViewControllerRepresentable {
    let appear: (UUID) -> Void
    let dismiss: (UUID) -> Void

    func makeUIViewController(context: Context) -> AppearanceController {
        AppearanceController(appear: appear, dismiss: dismiss)
    }

    func updateUIViewController(_ controller: AppearanceController, context: Context) {}

    static func dismantleUIViewController(_ controller: AppearanceController, coordinator: ()) {
        controller.disappear()
    }

    final class AppearanceController: UIViewController {
        private let appear: (UUID) -> Void
        private let dismiss: (UUID) -> Void
        private var presentation = PinkhaAuthoringOverlayPresentation()

        init(appear: @escaping (UUID) -> Void, dismiss: @escaping (UUID) -> Void) {
            self.appear = appear
            self.dismiss = dismiss
            super.init(nibName: nil, bundle: nil)
        }

        required init?(coder: NSCoder) { return nil }

        override func viewDidAppear(_ animated: Bool) {
            super.viewDidAppear(animated)
            if presentation.hasDismissed { presentation = PinkhaAuthoringOverlayPresentation() }
            if let id = presentation.appear() {
                Task { @MainActor [weak self] in
                    guard let self, self.presentation.id == id, !self.presentation.hasDismissed else { return }
                    self.appear(id)
                }
            }
        }

        override func viewDidDisappear(_ animated: Bool) {
            super.viewDidDisappear(animated)
            disappear()
        }

        func disappear() {
            guard let id = presentation.dismiss() else { return }
            let completed = dismiss
            if let transitionCoordinator,
               transitionCoordinator.animate(alongsideTransition: nil, completion: { context in
                   guard !context.isCancelled else { return }
                   completed(id)
               }) {
                return
            }
            Task { @MainActor in
                completed(id)
            }
        }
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
