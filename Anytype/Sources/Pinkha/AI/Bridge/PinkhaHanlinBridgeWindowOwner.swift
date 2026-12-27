import Foundation
@preconcurrency import Combine
import Factory
import HanlinAgentCore
import HanlinExternalBridge
import HanlinExternalBridgeUI
import HanlinHostContracts
import HanlinPlatformContracts
import Observation
import PinkhaHanlinCore
import PinkhaHanlinUI
import SwiftUI
import UIKit

extension EnvironmentValues {
    @Entry var pinkhaHanlinBridgeWindowOwner: PinkhaHanlinBridgeWindowOwner? = nil
}

/// Retained by ApplicationCoordinator, ABOVE its replaceable Home. Every
/// window has its own P3 client/dispatcher and original native session owner.
@MainActor @Observable
final class PinkhaHanlinBridgeWindowOwner {
    let lifetime = PinkhaHanlinExternalSceneOwner(deviceDisplayName: UIDevice.current.name)
    var scene: HanlinBridgeHostScene { lifetime.scene }
    var configurationGeneration: UUID? { configurationOwner.configuration?.generation }

    private static weak var intentWindow: PinkhaHanlinBridgeWindowOwner?
    @ObservationIgnored private weak var intentSessions: PinkhaHanlinExternalSessionOwner?

    private func bindIntent(_ sessions: PinkhaHanlinExternalSessionOwner, key: PinkhaHanlinExternalSceneKey) {
        guard key == requested, window?.isKeyWindow == true else { return }
        intentSessions = sessions
        Self.intentWindow = self
    }

    static func runIntent(alias: String, arguments: String) async throws -> String {
        guard let owner = intentWindow, owner.window?.isKeyWindow == true,
              owner.scene.snapshot.hasLiveLease(), owner.scene.snapshot.allowedTools.contains(where: { $0.id == alias }),
              let sessions = owner.intentSessions else {
            throw HanlinExternalBridgeError.offline
        }
        let text = try await sessions.runIntent(alias: alias, arguments: arguments)
        guard owner === intentWindow, owner.window?.isKeyWindow == true,
              owner.scene.snapshot.hasLiveLease(), owner.intentSessions === sessions else {
            throw HanlinExternalBridgeError.staleRoute
        }
        return text
    }

    @ObservationIgnored private let configurationOwner = PinkhaHanlinBridgeConfigurationOwner.shared
    @ObservationIgnored private let accounts = Container.shared.accountManager()
    @ObservationIgnored private let users = Container.shared.basicUserInfoStorage()
    @ObservationIgnored private let application = Container.shared.applicationStateService()
    @ObservationIgnored private weak var anchor: UIViewController?
    @ObservationIgnored private weak var window: UIWindow?
    @ObservationIgnored private weak var routeOwner: SpaceHubCoordinatorViewModel?
    @ObservationIgnored private weak var editor: EditorPageController?
    @ObservationIgnored private weak var nativeOwner: TorahEditorNativeHanlinOwner?
    @ObservationIgnored private var sourceAttachment: UUID?
    @ObservationIgnored private var windowID = UUID()
    @ObservationIgnored private var anchorID: UUID?
    @ObservationIgnored private var registeredAccount: String?
    @ObservationIgnored private var requested: PinkhaHanlinExternalSceneKey?
    @ObservationIgnored private var epoch = UUID()
    @ObservationIgnored private var transition: Task<Void, any Error>?
    @ObservationIgnored private var subscriptions: [AnyCancellable] = []
    @ObservationIgnored private var sceneSubscription: AnyCancellable?
    @ObservationIgnored private var home = false
    @ObservationIgnored private var hubIsVisible = false
    @ObservationIgnored private var windowIsActive = false
    @ObservationIgnored private var disposed = false

    init() {
        // Native authentication is authoritative even before SwiftUI consumes
        // the new Home state. AccountOwner performs the checked async close.
        NotificationCenter.default.publisher(for: UserDefaults.didChangeNotification)
            .sink { [weak self] _ in Task { @MainActor in self?.refresh() } }
            .store(in: &subscriptions)
        accounts.accountPublisher.sink { [weak self] _ in
            Task { @MainActor in self?.authenticationChanged() }
        }.store(in: &subscriptions)
        application.statePublisher.sink { [weak self] _ in
            Task { @MainActor in
                guard let self else { return }
                // Inspect the current authority after this scheduled callback;
                // an old queued launch event cannot retire a newer Home.
                if case .home = self.application.state { } else { self.leaveHome() }
            }
        }.store(in: &subscriptions)
    }

    func attachWindow(anchor: UIViewController, identity: UUID) {
        guard !disposed, let receivingWindow = anchor.viewIfLoaded?.window else { return }
        self.anchor = anchor
        anchorID = identity
        if window !== receivingWindow {
            _ = lifetime.leaveHome()
            window = receivingWindow
            windowID = UUID() // Native window lifetime, never a principal/session.
            if let scene = receivingWindow.windowScene {
                sceneSubscription = NotificationCenter.default.publisher(for: UIScene.didDisconnectNotification, object: scene)
                    .sink { [weak self, weak scene] _ in
                        Task { @MainActor in
                            guard let self, self.window?.windowScene === scene else { return }
                            self.dispose()
                        }
                    }
            }
        }
        refresh()
    }

    func rootWasRemoved(identity: UUID) {
        guard anchorID == identity else { return }
        dispose()
    }

    func setHome(_ value: Bool) {
        home = value
        lifetime.recordVisibility(value && hubIsVisible && windowIsActive)
        if value { refresh() } else { leaveHome() }
    }

    func mountHub(_ owner: SpaceHubCoordinatorViewModel) {
        if routeOwner !== owner {
            lifetime.suspend()
            routeOwner = owner
            editor = nil
            nativeOwner = nil
            sourceAttachment = nil
        }
        hubIsVisible = true
        lifetime.recordVisibility(home && windowIsActive)
        refresh()
    }

    func hubDidDisappear(_ owner: SpaceHubCoordinatorViewModel) {
        guard routeOwner === owner else { return }
        hubIsVisible = false
        lifetime.recordVisibility(false)
    }

    /// The ORIGINAL EditorPageView callback hands over its actual controller.
    /// No app-global scene lookup or second editor resolver is used.
    func attachSource(editor: EditorPageController?, owner: TorahEditorNativeHanlinOwner,
                      route: SpaceHubCoordinatorViewModel?) {
        guard !disposed else { return }
        // A native child may attach before its parent's SwiftUI onAppear.
        if routeOwner == nil, let route, case .home = application.state { routeOwner = route }
        if let editor, let route, routeOwner === route {
            if self.editor === editor, nativeOwner === owner, sourceAttachment == owner.attachmentID { return }
            lifetime.suspend()
            self.editor = editor
            nativeOwner = owner
            sourceAttachment = owner.attachmentID
        } else {
            guard nativeOwner === owner else { return }
            lifetime.suspend()
            self.editor = nil
            nativeOwner = nil
            sourceAttachment = nil
        }
        refresh()
    }

    func recordVisibility(_ active: Bool) {
        guard !disposed else { return }
        windowIsActive = active
        if active { refresh() }
        lifetime.recordVisibility(active && home && hubIsVisible)
    }
    func suspend() { lifetime.suspend() }
    func configurationChanged() { refresh() }

    func sourceChanged(in owner: SpaceHubCoordinatorViewModel) async {
        guard routeOwner === owner, let key = requested else { return }
        await lifetime.sourceChanged(matching: key)
    }

    private func authenticationChanged() {
        if let registeredAccount,
           !accounts.account.id.utf8.elementsEqual(registeredAccount.utf8) || accounts.account.status != .active {
            leaveHome()
        }
        if case .home = application.state, accounts.account.status == .active {
            home = true
            refresh()
        }
    }

    private func refresh() {
        guard !disposed, home, let window, anchor?.viewIfLoaded?.window === window,
              routeOwner != nil, accounts.account.status == .active,
              !accounts.account.id.isEmpty,
              users.usersId.utf8.elementsEqual(accounts.account.id.utf8) else { return }
        let account = accounts.account.id
        configurationOwner.synchronizeLinkedAccount(account)
        let configuration = configurationOwner.configuration.flatMap {
            $0.nativeAccountID.utf8.elementsEqual(account.utf8) ? $0 : nil
        }
        let key = PinkhaHanlinExternalSceneKey(accountID: account, windowID: windowID,
            sourceOwner: nativeOwner.map(ObjectIdentifier.init), configurationGeneration: configuration?.generation,
            sourceEditor: editor.map(ObjectIdentifier.init), sourceAttachment: sourceAttachment)
        guard requested != key || (transition == nil && lifetime.currentScene(matching: key) == nil) else { return }
        requested = key
        let ticket = UUID()
        epoch = ticket
        transition?.cancel()
        let predecessor = lifetime.leaveHome()
        guard requested == key, epoch == ticket, !disposed else { return }
        let task = Task<Void, any Error> { @MainActor [self] in
            try await predecessor.value
            try Task.checkCancellation()
            guard !disposed, home, requested == key, epoch == ticket,
                  accounts.account.id.utf8.elementsEqual(account.utf8), accounts.account.status == .active else {
                throw HanlinHostError.staleContext
            }
            // Registration precedes publishing any Connect/factory action.
            if registeredAccount?.utf8.elementsEqual(account.utf8) != true {
                PinkhaHanlinAccountOwner.shared.unregisterExternalLifetime(lifetime)
                registeredAccount = nil
                try PinkhaHanlinAccountOwner.shared.registerExternalLifetime(lifetime, account: account)
                registeredAccount = account
            } else {
                try PinkhaHanlinAccountOwner.shared.registerExternalLifetime(lifetime, account: account)
            }
            let factory: HanlinBridgeHostScene.InstallationFactory?
            if let configuration, nativeOwner != nil, editor != nil {
                factory = { [weak self] in
                    guard let self else { throw HanlinHostError.staleContext }
                    return try self.makeInstallation(configuration: configuration, key: key)
                }
            } else { factory = nil }
            try await lifetime.mount(key, makeInstallation: factory).value
            guard requested == key, epoch == ticket, !disposed else { throw HanlinHostError.staleContext }
            transition = nil
        }
        transition = task
    }

    private func leaveHome() {
        home = false
        hubIsVisible = false
        epoch = UUID()
        requested = nil
        transition?.cancel()
        transition = nil
        _ = lifetime.leaveHome() // Actual task remains retained by original P3 scene.
    }

    private func dispose() {
        guard !disposed else { return }
        disposed = true
        epoch = UUID()
        requested = nil
        transition?.cancel()
        let retirement: Task<Void, any Error>
        _ = lifetime.dispose()
        if registeredAccount != nil {
            retirement = PinkhaHanlinAccountOwner.shared.retireExternalLifetime(lifetime)
        } else { retirement = lifetime.dispose() }
        transition = Task { @MainActor [self] in
            try await retirement.value
            PinkhaHanlinAccountOwner.shared.unregisterExternalLifetime(lifetime)
            registeredAccount = nil
            subscriptions.removeAll()
            sceneSubscription = nil
        }
    }

    private func validate(configuration: PinkhaHanlinBridgeConfiguration,
                          key: PinkhaHanlinExternalSceneKey) throws {
        try validateWindow(configuration: configuration, key: key)
        try configurationOwner.validate(configuration)
        try validateWindow(configuration: configuration, key: key)
    }

    private func validateWindow(configuration: PinkhaHanlinBridgeConfiguration,
                                key: PinkhaHanlinExternalSceneKey) throws {
        guard !disposed, home, hubIsVisible, windowIsActive, requested == key,
              lifetime.currentScene(matching: key) != nil,
              let window, anchor?.viewIfLoaded?.window === window,
              window.windowScene?.activationState == .foregroundActive,
              !window.isHidden, window.alpha > 0, case .home = application.state,
              accounts.account.status == .active,
              accounts.account.id.utf8.elementsEqual(configuration.nativeAccountID.utf8),
              users.usersId.utf8.elementsEqual(configuration.nativeAccountID.utf8),
              PinkhaHanlinAccountOwner.shared.isAvailable(account: configuration.nativeAccountID) else {
            throw HanlinHostError.staleContext
        }
    }

    private func makeInstallation(configuration: PinkhaHanlinBridgeConfiguration,
                                  key: PinkhaHanlinExternalSceneKey) throws -> HanlinBridgeHostInstallation {
        try validate(configuration: configuration, key: key)
        let access = KtavimConnectionAccess()
        let sessions = PinkhaHanlinExternalSessionOwner { [weak self] in
            guard let self else { throw HanlinHostError.staleContext }
            return try self.prepareSource(configuration: configuration, key: key, access: access)
        }
        let dispatcher = HanlinHostDispatcher(host: sessions)
        try sessions.bindOriginalDispatcher(dispatcher)
        let bridge = HanlinExternalHostBridge(host: sessions, dispatcher: dispatcher)
        let nativeAccountID = configuration.nativeAccountID
        let (transport, credentials) = try configuration.connection()
        let client = HanlinExternalBridgeClient(bridge: bridge, transport: transport, device: configuration.device)
        return HanlinBridgeHostInstallation(client: client,
            sessionProvider: { [weak self] in
                guard let self else { throw HanlinHostError.staleContext }
                try await self.validate(configuration: configuration, key: key)
                let activation = try await sessions.nextActivation()
                let namespace = activation.session.context.namespace
                guard namespace.app == "anytype", namespace.account == nativeAccountID,
                      namespace.workspace == namespace.space else { throw HanlinHostError.denied }
                await credentials?.bind(activation.session.context)
                try Task.checkCancellation()
                try await self.validate(configuration: configuration, key: key)
                await self.bindIntent(sessions, key: key)
                return activation
            },
            validateHost: { [weak self] in
                guard let self else { throw HanlinHostError.staleContext }
                try self.validate(configuration: configuration, key: key)
            },
            invalidateExternalAuthority: { access.writes = false; sessions.invalidate() },
            drainExternalAuthority: { try await sessions.retire().value },
            authorizeConnection: { [weak self] in
                guard let self else { throw HanlinHostError.staleContext }
                try self.validate(configuration: configuration, key: key)
                guard let oauth = configuration.credentials else { return }
                try await oauth.authorize { [weak self] url, redirect in
                    guard let self else { throw HanlinHostError.staleContext }
                    return try await self.authorize(configuration: configuration, key: key, url: url, redirect: redirect)
                }
                try self.validate(configuration: configuration, key: key)
            },
            requestWriteAccess: { [weak self] allow in
                guard let self else { throw HanlinHostError.staleContext }
                try self.validate(configuration: configuration, key: key)
                access.writes = allow
            })
    }

    private func authorize(configuration: PinkhaHanlinBridgeConfiguration, key: PinkhaHanlinExternalSceneKey,
                           url: URL, redirect: URL) async throws -> URL {
        try validate(configuration: configuration, key: key)
        guard let window else { throw HanlinHostError.staleContext }
        let callback = try await configuration.authorizationSession(window, url, redirect)
        try Task.checkCancellation()
        try validate(configuration: configuration, key: key)
        guard self.window === window else { throw HanlinHostError.staleContext }
        return callback
    }

    private func prepareSource(configuration: PinkhaHanlinBridgeConfiguration,
                               key: PinkhaHanlinExternalSceneKey, access: KtavimConnectionAccess) throws -> PinkhaHanlinExternalSourcePreparation {
        try validate(configuration: configuration, key: key)
        guard let editor, let nativeOwner, let routeOwner, let attachment = sourceAttachment,
              key.sourceOwner == ObjectIdentifier(nativeOwner) else { throw HanlinHostError.invalidContext }
        try validateSource(editor: editor, owner: nativeOwner, attachment: attachment,
                           route: routeOwner, configuration: configuration, key: key)
        let conversation = try nativeOwner.externalReadConversationID(attachment: attachment)
        let source = try PinkhaHanlinNativeAccess.prepareSource(editor: editor, routeOwner: routeOwner)
        return .init(validate: { [weak self, weak editor, weak nativeOwner, weak routeOwner] in
            guard let self, let editor, let nativeOwner, let routeOwner else { throw HanlinHostError.staleContext }
            try self.validateSource(editor: editor, owner: nativeOwner, attachment: attachment,
                                    route: routeOwner, configuration: configuration, key: key)
            try source.validate()
        }, makeSession: { [weak self, weak editor, weak nativeOwner, weak routeOwner] in
            guard let self, let editor, let nativeOwner, let routeOwner else { throw HanlinHostError.staleContext }
            try await nativeOwner.drainBeforeExternalRead(attachment: attachment)
            try self.validateSource(editor: editor, owner: nativeOwner, attachment: attachment,
                                    route: routeOwner, configuration: configuration, key: key)
            try source.validate()
            let claim = try nativeOwner.claimExternalRead(attachment: attachment)
            do { try PinkhaHanlinExternalReadExclusion.acquire(claim, editor: editor) }
            catch { nativeOwner.releaseExternalReadClaim(claim); throw error }
            let validateMount: @MainActor () throws -> Void = { [weak self, weak editor, weak nativeOwner, weak routeOwner] in
                guard let self, let editor, let nativeOwner, let routeOwner else { throw HanlinHostError.staleContext }
                try self.validateSource(editor: editor, owner: nativeOwner, attachment: attachment,
                                        route: routeOwner, configuration: configuration, key: key)
                try nativeOwner.validateExternalReadClaim(claim, attachment: attachment)
                try PinkhaHanlinExternalReadExclusion.validate(claim, editor: editor)
            }
            let release: @MainActor () -> Void = { [weak editor, weak nativeOwner] in
                if let editor { PinkhaHanlinExternalReadExclusion.release(claim, editor: editor) }
                nativeOwner?.releaseExternalReadClaim(claim)
            }
            do {
                let mount = PinkhaHanlinNativeAccess.ExternalReadMount(validate: validateMount,
                    promptController: { [weak self] in
                        try validateMount()
                        guard let self else { throw HanlinHostError.staleContext }
                        return try self.promptController()
                    })
                let host: PinkhaHanlinReadWriteHost
                if access.writes {
                    host = try .makeForExternalWrites(presenter: editor, routeOwner: routeOwner,
                        conversationID: conversation, mount: mount, validateGrant: {
                            try validateMount()
                            guard access.writes else { throw HanlinHostError.denied }
                        })
                } else {
                    host = try .makeForExternalRead(presenter: editor, routeOwner: routeOwner,
                        conversationID: conversation, mount: mount)
                }
                // Return ownership before any further callback or await; the
                // forwarding owner validates the original captured source and
                // owns the checked cleanup of every rejected native candidate.
                return PinkhaHanlinExternalReadSession(host: host, permitsCreation: access.writes,
                    providers: configuration.torahProviderIDs, allowNetwork: configuration.allowTorahNetwork,
                    validateScope: validateMount, releaseSource: release)
            } catch {
                release()
                throw error
            }
        }, validateSession: { try source.validate($0.context) }, retire: { source.retire() })
    }

    private func validateSource(editor: EditorPageController, owner: TorahEditorNativeHanlinOwner,
                                attachment: UUID, route: SpaceHubCoordinatorViewModel,
                                configuration: PinkhaHanlinBridgeConfiguration,
                                key: PinkhaHanlinExternalSceneKey) throws {
        try validate(configuration: configuration, key: key)
        guard self.editor === editor, nativeOwner === owner, routeOwner === route,
              sourceAttachment == attachment, let window, editor.viewIfLoaded?.window === window,
              !editor.isBeingDismissed, !editor.isMovingFromParent,
              !hasLocalChat(in: window.rootViewController) else { throw HanlinHostError.staleContext }
        try owner.validateExternalReadPreparation(attachment: attachment)
        var controller: UIViewController? = editor
        while let current = controller {
            guard !current.isBeingDismissed, !current.isMovingFromParent else { throw HanlinHostError.staleContext }
            if let nav = current.parent as? UINavigationController, nav.visibleViewController !== current {
                throw HanlinHostError.staleContext
            }
            if let tabs = current.parent as? UITabBarController, tabs.selectedViewController !== current {
                throw HanlinHostError.staleContext
            }
            controller = current.parent
        }
        var view: UIView? = editor.viewIfLoaded
        while let current = view {
            guard !current.isHidden, current.alpha > 0 else { throw HanlinHostError.staleContext }
            view = current.superview
        }
    }

    private func hasLocalChat(in controller: UIViewController?) -> Bool {
        guard let controller else { return false }
        if controller is PinkhaHanlinChatController, controller.viewIfLoaded?.window === window { return true }
        return hasLocalChat(in: controller.presentedViewController) || controller.children.contains { hasLocalChat(in: $0) }
    }

    private func promptController() throws -> UIViewController {
        guard let window, var current = window.rootViewController else { throw HanlinHostError.staleContext }
        while true {
            if let presented = current.presentedViewController { current = presented; continue }
            if let nav = current as? UINavigationController, let visible = nav.visibleViewController { current = visible; continue }
            if let tabs = current as? UITabBarController, let selected = tabs.selectedViewController { current = selected; continue }
            break
        }
        guard current.viewIfLoaded?.window === window, !current.isBeingDismissed,
              current.presentedViewController == nil else { throw HanlinHostError.staleContext }
        return current
    }
}

/// This anchor identifies the actual receiving window, not a global key window.
struct PinkhaHanlinBridgeWindowAnchor: UIViewControllerRepresentable {
    let owner: PinkhaHanlinBridgeWindowOwner
    func makeUIViewController(context: Context) -> Controller { Controller(owner: owner) }
    func updateUIViewController(_ controller: Controller, context: Context) { controller.bind() }
    static func dismantleUIViewController(_ controller: Controller, coordinator: ()) {
        controller.owner.rootWasRemoved(identity: controller.identity)
    }

    @MainActor
    final class Controller: UIViewController {
        let owner: PinkhaHanlinBridgeWindowOwner
        let identity = UUID()
        init(owner: PinkhaHanlinBridgeWindowOwner) { self.owner = owner; super.init(nibName: nil, bundle: nil) }
        @available(*, unavailable) required init?(coder: NSCoder) { fatalError("unavailable") }
        override func loadView() {
            let anchor = AnchorView()
            anchor.isUserInteractionEnabled = false
            anchor.didAttach = { [weak self] in self?.bind() }
            view = anchor
        }
        override func viewDidAppear(_ animated: Bool) { super.viewDidAppear(animated); bind() }
        func bind() { owner.attachWindow(anchor: self, identity: identity) }
    }

    @MainActor
    private final class AnchorView: UIView {
        var didAttach: (() -> Void)?
        override func didMoveToWindow() { super.didMoveToWindow(); didAttach?() }
    }
}

/// Only the existing SDK's Allow Writes action sets this for the current installation.
@MainActor
private final class KtavimConnectionAccess {
    var writes = false
}
