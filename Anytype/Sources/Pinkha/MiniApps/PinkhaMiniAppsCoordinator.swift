import Foundation
import Combine
import SwiftUI
import UIKit
import DeepLinks
import HanlinMiniAppsBridge
import PinkhaHanlinCore
import PinkhaHanlinUI

@MainActor
final class PinkhaMiniAppsCoordinator {
    static let shared = PinkhaMiniAppsCoordinator()

    private final class Registration {
        weak var editor: EditorPageController?
        let accountID: String
        var subscriptions: Set<AnyCancellable> = []
        var checks = ResultChecks()
        init(editor: EditorPageController, accountID: String) {
            self.editor = editor
            self.accountID = accountID
        }
    }
    private final class Presentation {
        weak var controller: UIViewController?
        let confirmation: Bool
        init(_ controller: UIViewController, confirmation: Bool) {
            self.controller = controller
            self.confirmation = confirmation
        }
    }
    private let lifetime = PinkhaMiniAppsLifetime()
    private let returns = PinkhaMiniAppsReturnQueue()
    private var returnSubscriptions: Set<AnyCancellable> = []
    private var routedReturn: PinkhaMiniAppsReturnQueue.Target?
    private var presentations: [Presentation] = []
    private var confirmations: [UUID: PinkhaMiniAppsConfirmation] = [:]
    private var registrations: [ObjectIdentifier: Registration] = [:]
    private var preparing = Set<ObjectIdentifier>()
    private var applying = Set<UUID>()
    struct DocumentIdentity: Hashable {
        let account: String
        let space: String
        let object: String
    }
    // A registration lasts for one page opening. Sync must not keep rereading an
    // uncertain write, but anything that failed before a write (for example while
    // edit permission is still loading) has to be retried by the next sync.
    struct ResultChecks {
        enum Mode { case interactive, recovery, skip }
        private(set) var checked = Set<UUID>()

        func mode(_ id: UUID, prior: PinkhaMiniAppsEditPlan?) -> Mode {
            guard !checked.contains(id) else { return .skip }
            guard let prior else { return .interactive }
            guard let dispatch = prior.heartDispatch, !prior.completed,
                  prior.appliedBlocks.isEmpty, prior.insertedBlocks.isEmpty,
                  dispatch.mutations.isEmpty, dispatch.insertions.isEmpty, dispatch.uploads.isEmpty
            else { return .recovery }
            return .interactive
        }

        mutating func didFindUncertainWrite(_ id: UUID) { checked.insert(id) }
        mutating func didActivate() { checked.removeAll() }
    }

    struct DocumentApplications {
        private var editors: [DocumentIdentity: Set<ObjectIdentifier>] = [:]

        mutating func begin(_ document: DocumentIdentity, editor: ObjectIdentifier) -> Bool {
            let available = editors[document] == nil
            // A callback can reach its own window while another window holds the document.
            editors[document, default: []].insert(editor)
            return available
        }

        mutating func finish(_ document: DocumentIdentity) -> Set<ObjectIdentifier> {
            editors.removeValue(forKey: document) ?? []
        }
    }
    private var applyingDocuments = DocumentApplications()
    private var reported = Set<UUID>()

    /// Returns only after all issued native work has returned. The caller keeps its
    /// hold while Heart is unavailable and releases it after its own transition ends.
    @discardableResult
    func prepareEngineAccountChange() async throws -> UUID {
        observeCallback("account-change-begin")
        let token = lifetime.revoke()
        suspendReturnNavigation()
        for confirmation in Array(confirmations.values) { confirmation.cancel() }
        let mounted = presentations.filter { !$0.confirmation }.compactMap(\.controller)
        presentations.removeAll()
        for controller in mounted where controller.presentingViewController != nil {
            await withCheckedContinuation { continuation in
                controller.dismiss(animated: false) { continuation.resume() }
            }
        }
        await lifetime.drain()
        // A task revoked before it started never entered the adapter's defer block.
        preparing.removeAll()
        applying.removeAll()
        applyingDocuments = DocumentApplications()
        return token
    }

    func resumeAfterAccountChange(_ token: UUID) {
        lifetime.resume(token)
        observeCallback("account-change-resumed")
        guard lifetime.acceptsOperations else { return }
        let accountID = Container.shared.accountManager().account.id
        registrations = registrations.filter { $0.value.editor != nil && $0.value.accountID == accountID }
        for editor in registrations.values.compactMap(\.editor) { consume(editor: editor) }
        routePendingReturns()
    }

    func attach(editor: EditorPageController) {
        observeCallback("editor-attach", editor: editor)
        let id = ObjectIdentifier(editor)
        let accountID = Container.shared.accountManager().account.id
        guard registrations[id]?.accountID != accountID else {
            consume(editor: editor)
            routePendingReturns()
            return
        }
        let registration = Registration(editor: editor, accountID: accountID)
        registrations[id] = registration
        editor.viewModel.document.syncPublisher.receive(on: DispatchQueue.main).sink { [weak self, weak editor] _ in
            guard let editor else { return }
            self?.consume(editor: editor)
            self?.routePendingReturns()
        }.store(in: &registration.subscriptions)
        NotificationCenter.default.publisher(for: UIScene.didActivateNotification)
            .receive(on: DispatchQueue.main).sink { [weak self, weak editor, weak registration] notification in
                guard let editor, let scene = notification.object as? UIScene,
                      scene === editor.viewIfLoaded?.window?.windowScene else { return }
                registration?.checks.didActivate()
                self?.consume(editor: editor)
                self?.routePendingReturns()
            }.store(in: &registration.subscriptions)
        consume(editor: editor)
        routePendingReturns()
    }

    func detach(editor: EditorPageController) {
        observeCallback("editor-detach", editor: editor)
        registrations.removeValue(forKey: ObjectIdentifier(editor))
    }

    func present(editor: EditorPageController, selection: PinkhaMiniAppsTextSelection? = nil) {
        let id = ObjectIdentifier(editor)
        guard lifetime.acceptsOperations, isCurrent(editor), isVisible(editor),
              editor.presentedViewController == nil, preparing.insert(id).inserted else { return }
        do {
            let origin = try PinkhaMiniAppsContext.origin(editor: editor, selection: selection)
            try lifetime.submit { [weak self, weak editor] lease in
                guard let self else { return }
                defer { preparing.remove(id) }
                guard let editor else { return }
                do {
                    try validate(lease, editor: editor)
                    let store = try MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared")
                    let context = try await PinkhaMiniAppsContext.capture(
                        editor: editor, store: store, origin: origin,
                        authorize: { try self.validate(lease, editor: editor) })
                    try validate(lease, editor: editor)
                    guard isVisible(editor),
                          context.source.documentID == editor.viewModel.document.objectId,
                          context.source.metadata["anytype.accountID"] == Container.shared.accountManager().account.id
                    else { throw PinkhaMiniAppsError.documentUnavailable }
                    let controller = PinkhaMiniAppsPresentation.makePicker(store: store, source: context.source,
                        inputs: context.inputs,
                        operation: context.source.selection?.text.isEmpty == false ? .replaceSelection : .insert,
                        header: PinkhaMiniAppsEntry.windowHeader, searchField: PinkhaMiniAppsEntry.appSearch,
                        authorize: { [weak self, weak editor] in
                            guard let self, let editor else { throw PinkhaMiniAppsError.documentUnavailable }
                            try self.validate(lease, editor: editor)
                        },
                        onOpen: { [weak self, weak editor] requestID in
                            guard let self, let editor, (try? self.validate(lease, editor: editor)) != nil,
                                  editor.presentedViewController == nil else { return false }
                            let destination = PinkhaMiniAppsPresentation.makeDestination(requestID: requestID, store: store, appearance: .anytype) {
                                [weak self, weak editor] in
                                guard let self, let editor, (try? self.validate(lease, editor: editor)) != nil else { return }
                                self.consume(editor: editor)
                            }
                            self.track(destination)
                            editor.present(destination, animated: true)
                            return true
                        })
                    track(controller)
                    editor.present(controller, animated: true)
                } catch {
                    if lifetime.isCurrent(lease), isCurrent(editor) { show(error: error, on: editor) }
                }
            }
        } catch {
            preparing.remove(id)
            show(error: error, on: editor)
        }
    }

    /// A callback may arrive before authentication or while the Heart engine is
    /// suspended. Retain its authenticated identity, then use the existing object
    /// route only after the original account and scene are ready.
    func routeCallback(_ url: URL) -> (handled: Bool, link: DeepLink?) {
        guard url.scheme?.lowercased() == PinkhaMiniAppsContext.callbacks.success?.scheme?.lowercased(),
              url.host == "miniapps", url.path == "/return" else { return (false, nil) }
        observeCallback("callback-url", requestID: MiniAppBridgeStore.requestID(from: url))
        guard let id = MiniAppBridgeStore.requestID(from: url),
              let store = try? MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared"),
              let request = try? store.request(id: id),
              request.source.appID == PinkhaMiniAppsContext.sourceAppID else {
            observeCallback("callback-request-unavailable")
            return (true, nil)
        }
        guard PinkhaMiniAppsEngineScope.heart.matches(request.source) else { return (false, nil) }
        guard let target = returnTarget(request), returns.retain(target) else {
            observeCallback("callback-target-invalid", requestID: id)
            return (true, nil)
        }
        observeCallback("callback-retained", requestID: id, details: [
            "accountMatches": String(target.accountID.utf8.elementsEqual(
                Container.shared.accountManager().account.id.utf8))
        ])
        observeReturnReadiness()
        routePendingReturns()
        return (true, nil)
    }

    private func returnTarget(_ request: MiniAppInvocation) -> PinkhaMiniAppsReturnQueue.Target? {
        guard request.source.appID == PinkhaMiniAppsContext.sourceAppID,
              PinkhaMiniAppsEngineScope.heart.matches(request.source),
              let account = request.source.metadata["anytype.accountID"],
              let space = request.source.metadata["anytype.spaceID"],
              let object = request.source.documentID else { return nil }
        return .init(requestID: request.id, engineID: PinkhaMiniAppsEngineScope.heart.rawValue,
                     accountID: account, spaceID: space, documentID: object,
                     sceneID: request.source.sceneID)
    }

    private func observeReturnReadiness() {
        guard returnSubscriptions.isEmpty else { return }
        NotificationCenter.default.publisher(for: UIScene.didActivateNotification)
            .receive(on: DispatchQueue.main).sink { [weak self] _ in
                self?.routePendingReturns()
            }.store(in: &returnSubscriptions)
        Container.shared.accountManager().accountPublisher
            .receive(on: DispatchQueue.main).sink { [weak self] _ in
                self?.routePendingReturns()
            }.store(in: &returnSubscriptions)
        Container.shared.applicationStateService().statePublisher
            .receive(on: DispatchQueue.main).sink { [weak self] _ in
                self?.routePendingReturns()
            }.store(in: &returnSubscriptions)
        Container.shared.appActionStorage().$action
            .receive(on: DispatchQueue.main).sink { [weak self] action in
                guard action == nil, Container.shared.appActionStorage().action == nil else { return }
                self?.routedReturn = nil
                self?.routePendingReturns()
            }.store(in: &returnSubscriptions)
    }

    private func routePendingReturns() {
        let account = Container.shared.accountManager().account.id
        guard lifetime.acceptsOperations, !account.isEmpty,
              Container.shared.applicationStateService().state == .home,
              UIApplication.shared.connectedScenes.contains(where: {
                  $0.activationState == .foregroundActive
              }),
              let store = try? MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared")
        else { return }
        let engine = PinkhaMiniAppsEngineScope.heart.rawValue
        for target in returns.pending(engineID: engine, accountID: account) {
            guard let request = try? store.request(id: target.requestID),
                  returnTarget(request) == target else { continue }
            let original = registrations.values.compactMap(\.editor).first {
                isCurrent($0) && isVisible($0) && matchesEditor(target, editor: $0)
            }
            guard let original, original.viewModel.document.isOpened,
                  original.presentedViewController == nil else { continue }
            returns.didReachEditor(target)
            if routedReturn == target { routedReturn = nil }
            observeCallback("callback-mounted-editor", editor: original, requestID: target.requestID)
            consume(editor: original)
        }
        // Do not overwrite another real app action or a callback navigation that
        // is still opening its editor.
        let actions = Container.shared.appActionStorage()
        guard actions.action == nil,
              let target = returns.nextNavigation(engineID: engine, accountID: account, ready: true),
              let request = try? store.request(id: target.requestID), returnTarget(request) == target,
              returns.beginNavigation(target) else { return }
        routedReturn = target
        observeCallback("callback-object-navigation", requestID: target.requestID)
        actions.action = .deepLink(.object(objectId: target.documentID, spaceId: target.spaceID), .external)
    }

    private func suspendReturnNavigation() {
        // A route authorized for the old account must not stay queued while the
        // authentication decorator selects a different native account.
        let actions = Container.shared.appActionStorage()
        if let target = routedReturn, let action = actions.action,
           case let .deepLink(.object(objectID, spaceID, cid, key), _) = action,
           cid == nil, key == nil,
           target.matches(engineID: PinkhaMiniAppsEngineScope.heart.rawValue,
                          accountID: target.accountID, spaceID: spaceID, documentID: objectID) {
            actions.action = nil
        }
        routedReturn = nil
        returns.suspendNavigation()
    }

    func consume(editor: EditorPageController, skipping: Set<UUID> = []) {
        guard lifetime.acceptsOperations, isCurrent(editor), isVisible(editor),
              let registration = registrations[ObjectIdentifier(editor)],
              editor.viewModel.document.isOpened, editor.presentedViewController == nil,
              let store = try? MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared"),
              let results = try? store.pendingResults(sourceAppID: PinkhaMiniAppsContext.sourceAppID)
        else { return }
        let document = editor.viewModel.document
        let identity = DocumentIdentity(account: Container.shared.accountManager().account.id,
            space: document.spaceId, object: document.objectId)
        for result in results {
            guard !skipping.contains(result.requestID), !applying.contains(result.requestID),
                  !registration.checks.checked.contains(result.requestID),
                  let request = try? store.request(id: result.requestID),
                  let target = returnTarget(request), target.requestID == result.requestID,
                  matchesEditor(target, editor: editor)
            else { continue }
            guard applyingDocuments.begin(identity, editor: ObjectIdentifier(editor)) else { return }
            observeCallback("result-apply-admitted", editor: editor, requestID: result.requestID)
            applying.insert(result.requestID)
            do {
                try lifetime.submit { [weak self, weak editor] lease in
                    guard let self else { return }
                    defer {
                        applying.remove(result.requestID)
                        let retry = applyingDocuments.finish(identity)
                        for id in retry {
                            if let mounted = registrations[id]?.editor {
                                consume(editor: mounted, skipping: skipping.union([result.requestID]))
                            }
                        }
                    }
                    guard let editor, isVisible(editor), registrations[ObjectIdentifier(editor)] === registration else { return }
                    var mode = ResultChecks.Mode.interactive
                    do {
                        try validate(lease, editor: editor, target: target)
                        if result.status == .cancelled ||
                            (result.status == .success && result.operation == .display &&
                             result.items.isEmpty && result.message?.isEmpty != false) {
                            _ = try store.acknowledgeResult(id: result.requestID, sourceAppID: request.source.appID)
                        } else if result.status == .error || result.operation == .display || result.operation == .custom {
                            presentResult(result, request: request, target: target, store: store, editor: editor, lease: lease)
                        } else {
                            let journal = try PinkhaMiniAppsJournal(request: request)
                            mode = registration.checks.mode(result.requestID, prior: try journal.load())
                            guard mode != .skip else { return }
                            if mode == .interactive, result.operation != request.operation {
                                let confirmation = PinkhaMiniAppsConfirmation()
                                confirmations[result.requestID] = confirmation
                                defer { confirmations.removeValue(forKey: result.requestID) }
                                let accepted = await confirmation.request(from: editor,
                                    title: PinkhaMiniAppsStrings.operationChangeTitle,
                                    message: PinkhaMiniAppsStrings.operationChangeMessage(result.operation),
                                    applyTitle: PinkhaMiniAppsStrings.apply,
                                    cancelTitle: PinkhaMiniAppsStrings.cancel,
                                    register: { [weak self] in self?.track($0, confirmation: true) },
                                    unregister: { [weak self] controller in
                                        self?.presentations.removeAll { $0.controller === controller }
                                    })
                                try validate(lease, editor: editor, target: target)
                                guard accepted else { return }
                            }
                            if mode == .interactive { editor.view.endEditing(true) }
                            let preserved = try await PinkhaMiniAppsResultApplier.apply(
                                request: request, result: result, editor: editor, store: store, journal: journal,
                                authorize: { try self.validate(lease, editor: editor, target: target) })
                            try validate(lease, editor: editor, target: target)
                            if mode == .interactive, preserved { show(message: PinkhaMiniAppsStrings.sourceChanged, on: editor) }
                        }
                        observeCallback("result-apply-returned", editor: editor, requestID: result.requestID)
                        reported.remove(result.requestID)
                    } catch is PinkhaMiniAppsResultApplier.UnconfirmedPriorWrite {
                        registration.checks.didFindUncertainWrite(result.requestID)
                        // Leave it pending for exact readback without alerting on every document sync.
                        return
                    } catch {
                        observeCallback("result-apply-error", editor: editor, requestID: result.requestID,
                            details: ["errorType": String(reflecting: type(of: error))])
                        if mode == .interactive, lifetime.isCurrent(lease), isCurrent(editor),
                           reported.insert(result.requestID).inserted { show(error: error, on: editor) }
                    }
                }
            } catch {
                applying.remove(result.requestID)
                _ = applyingDocuments.finish(identity)
            }
            // Serialize mutations for one editor, including separate invocations.
            break
        }
    }

    private func presentResult(_ result: MiniAppResult, request: MiniAppInvocation,
                               target: PinkhaMiniAppsReturnQueue.Target, store: MiniAppBridgeStore, editor: EditorPageController,
                               lease: PinkhaMiniAppsLifetime.Lease) {
        guard editor.presentedViewController == nil else { return }
        let controller = PinkhaMiniAppsPresentation.makeResult(result: result, store: store,
            title: PinkhaMiniAppsStrings.title, attachmentTitle: PinkhaMiniAppsStrings.attachment,
            closeTitle: PinkhaMiniAppsStrings.close, header: PinkhaMiniAppsEntry.windowHeader,
            appearance: .anytype) { [weak self, weak editor] in
            guard let self, let editor, (try? validate(lease, editor: editor, target: target)) != nil else { return }
            do {
                _ = try store.acknowledgeResult(id: result.requestID, sourceAppID: request.source.appID)
                consume(editor: editor)
            } catch { show(error: error, on: editor) }
        }
        track(controller)
        editor.present(controller, animated: true)
    }

    private func track(_ controller: UIViewController, confirmation: Bool = false) {
        presentations.removeAll { $0.controller == nil }
        presentations.append(Presentation(controller, confirmation: confirmation))
    }

    private func validate(_ lease: PinkhaMiniAppsLifetime.Lease, editor: EditorPageController) throws {
        try lifetime.validate(lease)
        guard isCurrent(editor) else { throw PinkhaMiniAppsError.documentUnavailable }
    }

    private func matchesEditor(_ target: PinkhaMiniAppsReturnQueue.Target, editor: EditorPageController) -> Bool {
        let document = editor.viewModel.document
        return target.matchesEditor(engineID: PinkhaMiniAppsEngineScope.heart.rawValue,
                                    accountID: Container.shared.accountManager().account.id,
                                    spaceID: document.spaceId, documentID: document.objectId,
                                    sceneID: editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier)
    }

    private func validate(_ lease: PinkhaMiniAppsLifetime.Lease, editor: EditorPageController,
                          target: PinkhaMiniAppsReturnQueue.Target) throws {
        try validate(lease, editor: editor)
        guard matchesEditor(target, editor: editor) else { throw PinkhaMiniAppsError.documentUnavailable }
    }

    private func isCurrent(_ editor: EditorPageController) -> Bool {
        let registration = registrations[ObjectIdentifier(editor)]
        return registration?.editor === editor &&
            registration?.accountID.utf8.elementsEqual(Container.shared.accountManager().account.id.utf8) == true
    }

    private func isVisible(_ editor: EditorPageController) -> Bool {
        editor.viewIfLoaded?.window?.windowScene?.activationState == .foregroundActive
    }

    /// Passive, opt-in simulator evidence. No content, account identifiers or URL
    /// strings are recorded, and observation never changes routing or persistence.
    private func observeCallback(_ phase: String, editor: EditorPageController? = nil,
                                 requestID: UUID? = nil, details: [String: String] = [:]) {
        #if DEBUG && targetEnvironment(simulator)
        guard ProcessInfo.processInfo.environment["PINKHA_UI27_ROUTE_OBSERVATION"] == "1" else { return }
        var row: [String: Any] = [
            "phase": phase,
            "pid": ProcessInfo.processInfo.processIdentifier,
            "uptime": ProcessInfo.processInfo.systemUptime,
            "time": Date().timeIntervalSince1970,
            "acceptsOperations": lifetime.acceptsOperations,
            "accountPresent": !Container.shared.accountManager().account.id.isEmpty,
            "registrations": registrations.count,
            "scenes": UIApplication.shared.connectedScenes.map { $0.activationState.rawValue }.sorted(),
            "details": details
        ]
        if let requestID { row["requestID"] = requestID.uuidString.lowercased() }
        if let editor {
            row["currentEditor"] = isCurrent(editor)
            row["visibleEditor"] = isVisible(editor)
            row["mountedEditor"] = editor.viewIfLoaded?.window != nil
            row["documentOpened"] = editor.viewModel.document.isOpened
            row["hasPresentation"] = editor.presentedViewController != nil
        }
        do {
            let cache = try FileManager.default.url(for: .cachesDirectory, in: .userDomainMask,
                appropriateFor: nil, create: true)
            let directory = cache.appendingPathComponent("PinkhaMiniAppsCallback", isDirectory: true)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true,
                attributes: [.posixPermissions: 0o700])
            let file = directory.appendingPathComponent("observations.jsonl")
            if !FileManager.default.fileExists(atPath: file.path) {
                guard FileManager.default.createFile(atPath: file.path, contents: nil,
                    attributes: [.posixPermissions: 0o600]) else { return }
            }
            let handle = try FileHandle(forWritingTo: file)
            defer { try? handle.close() }
            guard try handle.seekToEnd() < 1_048_576 else { return }
            var bytes = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
            bytes.append(0x0a)
            try handle.write(contentsOf: bytes)
        } catch {
            // Diagnostics cannot authorize, reject, acknowledge or retry a result.
        }
        #endif
    }

    static func errorMessage(_ error: Error) -> String {
        (error as? PinkhaMiniAppsError)?.errorDescription ?? PinkhaMiniAppsStrings.resultNotSaved
    }

    private func show(error: Error, on editor: EditorPageController) {
        show(message: Self.errorMessage(error), on: editor)
    }

    private func show(message: String, on editor: EditorPageController) {
        guard lifetime.acceptsOperations, isCurrent(editor), isVisible(editor),
              editor.presentedViewController == nil else { return }
        let alert = UIAlertController(title: PinkhaMiniAppsStrings.title, message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: PinkhaMiniAppsStrings.close, style: .cancel) { [weak self, weak editor, weak alert] _ in
            alert?.dismiss(animated: true) {
                if let editor { self?.consume(editor: editor) }
            }
        })
        track(alert)
        editor.present(alert, animated: true)
    }
}
