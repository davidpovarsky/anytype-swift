#if canImport(UIKit) && canImport(HanlinMiniAppsBridge)
import Foundation
import Observation
import UIKit
import PinkhaAnyHost
import PinkhaHanlinCore
import PinkhaHanlinUI
import HanlinMiniAppsBridge

/// Only a locally retained, exact-source request can select an Any document.
/// A URL query never supplies an account, Space, object, content or permission.
@Observable @MainActor
public final class AnyMiniAppsReturnRouter {
    public static let shared = AnyMiniAppsReturnRouter()
    public private(set) var requestID: UUID?
    public private(set) var revision: UInt64 = 0
    private let returns = PinkhaMiniAppsReturnQueue()

    @discardableResult
    public func receive(_ url: URL) -> Bool {
        guard url.scheme?.lowercased() == AnyMiniAppsCodec.callbacks.success?.scheme?.lowercased(),
              url.host == "miniapps", url.path == "/return",
              let id = MiniAppBridgeStore.requestID(from: url),
              let store = try? MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared"),
              let request = try? store.request(id: id),
              let target = returnTarget(request),
              returns.retain(target) else { return false }
        requestID = id
        revision &+= 1
        if wasAcknowledged(target, store: store) { finish(target) }
        else { AnyNativeMiniAppsCoordinator.shared.consumeReturning(target) }
        return true
    }

    public func pendingObject(accountID: String, spaceID: String) -> String? {
        nextTarget(accountID: accountID, spaceID: spaceID)?.documentID
    }

    public func didRoute(accountID: String, spaceID: String, objectID: String) {
        guard let target = nextTarget(accountID: accountID, spaceID: spaceID),
              target.documentID.utf8.elementsEqual(objectID.utf8),
              returns.beginNavigation(target) else { return }
        AnyNativeMiniAppsCoordinator.shared.consumeReturning(target)
    }

    public func suspendNavigation(accountID: String, spaceID: String) {
        returns.suspendNavigation(engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                                  accountID: accountID, spaceID: spaceID)
    }

    func suspendNavigation(_ document: AnyDocumentPresentation) {
        for target in returns.pending(engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                                      accountID: document.workspace.accountID, spaceID: document.workspace.spaceID)
            where target.documentID.utf8.elementsEqual(document.objectID.utf8) {
            returns.suspendNavigation(target)
        }
    }

    func didHandle(_ request: MiniAppInvocation, document: AnyDocumentPresentation) {
        guard AnyMiniAppsCodec.matches(request, document: document),
              (try? document.requireMounted(document.mountedOwnerID)) != nil,
              let target = returnTarget(request) else { return }
        let removed = returns.didReachEditor(target)
        let another = returns.pending(engineID: target.engineID, accountID: target.accountID, spaceID: target.spaceID)
            .contains { $0.documentID.utf8.elementsEqual(target.documentID.utf8) }
        guard removed || another else { return }
        if requestID == target.requestID { requestID = nil }
        revision &+= 1
    }

    func request(for target: PinkhaMiniAppsReturnQueue.Target) -> MiniAppInvocation? {
        guard let store = try? MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared"),
              let request = try? store.request(id: target.requestID),
              returnTarget(request) == target else { return nil }
        return request
    }

    private func nextTarget(accountID: String, spaceID: String) -> PinkhaMiniAppsReturnQueue.Target? {
        guard let store = try? MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared") else { return nil }
        for target in returns.pending(engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                                      accountID: accountID, spaceID: spaceID) {
            if wasAcknowledged(target, store: store) { finish(target) }
        }
        guard let target = returns.nextNavigation(engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                                                  accountID: accountID, spaceID: spaceID, ready: true),
              let request = try? store.request(id: target.requestID),
              returnTarget(request) == target else { return nil }
        return target
    }

    private func returnTarget(_ request: MiniAppInvocation) -> PinkhaMiniAppsReturnQueue.Target? {
        guard request.source.appID == AnyMiniAppsCodec.sourceAppID,
              PinkhaMiniAppsEngineScope.any.matches(request.source),
              let account = request.source.metadata["anytype.accountID"],
              let space = request.source.metadata["anytype.spaceID"],
              let object = request.source.documentID,
              !account.isEmpty, !space.isEmpty, AnyEditorBlock.validID(object) else { return nil }
        return .init(requestID: request.id, engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                     accountID: account, spaceID: space, documentID: object, sceneID: request.source.sceneID)
    }

    private func wasAcknowledged(_ target: PinkhaMiniAppsReturnQueue.Target, store: MiniAppBridgeStore) -> Bool {
        guard let request = try? store.request(id: target.requestID), returnTarget(request) == target,
              (try? store.result(id: target.requestID)) != nil,
              let pending = try? store.pendingResults(sourceAppID: request.source.appID) else { return false }
        return !pending.contains { $0.requestID == target.requestID }
    }

    private func finish(_ target: PinkhaMiniAppsReturnQueue.Target) {
        guard returns.didReachEditor(target) else { return }
        if requestID == target.requestID { requestID = nil }
        revision &+= 1
    }
}

@MainActor
final class AnyNativeMiniAppsCoordinator {
    static let shared = AnyNativeMiniAppsCoordinator()

    @MainActor
    private final class Registration {
        weak var document: AnyDocumentPresentation?
        let owner: UUID
        var active = true
        var task: Task<Void, Never>?
        weak var modal: UIViewController?
        var confirmation: PinkhaMiniAppsConfirmation?
        var deferred = Set<UUID>()
        init(_ document: AnyDocumentPresentation) { self.document = document; owner = document.mountedOwnerID }
    }
    private var registrations: [ObjectIdentifier: Registration] = [:]

    func attach(_ document: AnyDocumentPresentation) {
        guard document.isMounted, document.surface != nil else { return }
        let key = ObjectIdentifier(document)
        if let existing = registrations[key], existing.owner == document.mountedOwnerID, existing.active { return }
        let entry = Registration(document)
        registrations[key] = entry
        document.installPresentationLifecycle(revoke: { [weak self, weak entry] in
            guard let entry else { return }
            if let document = entry.document { AnyMiniAppsReturnRouter.shared.suspendNavigation(document) }
            entry.active = false
            entry.task?.cancel()
            entry.confirmation?.cancel()
            entry.modal?.dismiss(animated: false)
            if self?.registrations[key] === entry { self?.registrations.removeValue(forKey: key) }
        }, drain: { [weak entry] in
            guard let entry else { return }
            let task = entry.task
            entry.active = false; task?.cancel()
            await task?.value
            entry.task = nil
        })
    }

    func present(_ document: AnyDocumentPresentation, additionalInputs: [MiniAppContent] = [],
                 selection: AnyMiniAppsCapturedContext.SelectionOrigin? = nil) {
        attach(document)
        guard let entry = registration(document), entry.task == nil,
              let editor = document.surface as? AnyNativeEditorController,
              editor.presentedViewController == nil else { return }
        let origin: AnyMiniAppsCapturedContext.SelectionOrigin
        do {
            origin = try selection ?? .toolbar(document)
        } catch {
            document.message = AnyUIErrorText.describe(error)
            return
        }
        entry.task = Task { [weak self, weak document, weak editor, weak entry] in
            guard let self, let document, let editor, let entry else { return }
            defer { entry.task = nil }
            do {
                let store = try MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared")
                let captured = try await AnyMiniAppsCapturedContext.capture(
                    document: document, editor: editor, origin: origin, additionalInputs: additionalInputs)
                try require(entry, document: document)
                guard document.surface === editor, !document.blocksLegacyStructuralAccess else {
                    throw AnyHostError.changedDocument
                }
                try origin.validate(document)
                let picker = PinkhaMiniAppsPresentation.makePicker(store: store, source: captured.source,
                    inputs: captured.inputs,
                    operation: captured.source.selection?.text.isEmpty == false ? .replaceSelection : .insert,
                    authorize: { [weak self, weak document, weak entry, weak editor] in
                        guard let self, let document, let entry, let editor, document.surface === editor,
                              !document.blocksLegacyStructuralAccess else {
                            throw AnyHostError.changedDocument
                        }
                        try self.require(entry, document: document)
                        try origin.validate(document)
                    }) { [weak self, weak document, weak entry, weak editor] requestID in
                        guard let self, let document, let entry, let editor,
                              (try? self.require(entry, document: document)) != nil,
                              !document.blocksLegacyStructuralAccess,
                              editor.presentedViewController == nil else { return false }
                        // The SDK dismisses the picker asynchronously after authorization.
                        // A rejected invocation must flow back to cancelUnopened.
                        if requestID != nil {
                            guard document.surface === editor,
                                  (try? origin.validate(document)) != nil else { return false }
                        }
                        let destination = PinkhaMiniAppsPresentation.makeDestination(requestID: requestID, store: store) {
                            [weak self, weak document, weak entry] in
                            guard let self, let document, let entry,
                                  (try? self.require(entry, document: document)) != nil else { return }
                            self.consume(document)
                        }
                        entry.modal = destination
                        editor.present(destination, animated: true)
                        return true
                    }
                entry.modal = picker
                editor.present(picker, animated: true)
            } catch {
                if entry.active { document.message = AnyUIErrorText.describe(error) }
            }
        }
    }

    func consumeReturning(_ target: PinkhaMiniAppsReturnQueue.Target) {
        guard let request = AnyMiniAppsReturnRouter.shared.request(for: target) else { return }
        let entries = registrations.values.filter { entry in
            guard let document = entry.document,
                  (try? require(entry, document: document)) != nil,
                  target.matches(engineID: PinkhaMiniAppsEngineScope.any.rawValue,
                                 accountID: document.workspace.accountID, spaceID: document.workspace.spaceID,
                                 documentID: document.objectID) else { return false }
            return true
        }
        let entry = entries.first {
            let scene = ($0.document?.surface as? AnyNativeEditorController)?.viewIfLoaded?.window?.windowScene
            return target.sceneID == nil || scene?.session.persistentIdentifier == target.sceneID
        }
        guard let entry, let document = entry.document else { return }
        if entry.deferred.contains(target.requestID) {
            AnyMiniAppsReturnRouter.shared.didHandle(request, document: document)
        } else {
            consume(document)
        }
    }

    func consume(_ document: AnyDocumentPresentation, reviewDeferred: Bool = false) {
        attach(document)
        guard let entry = registration(document), entry.task == nil, !document.hasPendingEdits,
              let editor = document.surface as? AnyNativeEditorController,
              editor.presentedViewController == nil,
              let appID = AnyMiniAppsCodec.sourceAppID,
              let store = try? MiniAppBridgeStore(appGroupIdentifier: "group.com.itorah.shared"),
              let pending = try? store.pendingResults(sourceAppID: appID) else { return }
        if reviewDeferred { entry.deferred.removeAll() }
        for result in pending {
            guard !entry.deferred.contains(result.requestID), let request = try? store.request(id: result.requestID),
                  AnyMiniAppsCodec.matches(request, document: document),
                  request.source.sceneID == nil ||
                      editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier == request.source.sceneID
            else { continue }
            if result.status == .success && result.operation != .display && result.operation != .custom
                && !document.canMutate { continue }
            entry.task = Task { [weak self, weak document, weak editor, weak entry] in
                guard let self, let document, let editor, let entry else { return }
                var handledResult = false
                defer {
                    entry.task = nil
                    if handledResult, self.registration(document) === entry {
                        self.consume(document)
                    }
                }
                do {
                    try await validateRead(entry, document: document)
                    if result.status == .cancelled ||
                        (result.status == .success && result.operation == .display &&
                         result.items.isEmpty && result.message?.isEmpty != false) {
                        _ = try store.acknowledgeResult(id: result.requestID, sourceAppID: request.source.appID)
                        AnyMiniAppsReturnRouter.shared.didHandle(request, document: document)
                        handledResult = true
                    } else if result.status == .error || result.operation == .display || result.operation == .custom {
                        let modal = PinkhaMiniAppsPresentation.makeResult(result: result, store: store,
                            title: PinkhaMiniAppsHostStrings.title,
                            attachmentTitle: PinkhaMiniAppsHostStrings.attachment,
                            closeTitle: PinkhaMiniAppsHostStrings.closeAction) { [weak self, weak document, weak entry] in
                                guard let self, let document, let entry, entry.active, entry.task == nil else { return }
                                entry.task = Task {
                                    var handledResult = false
                                    defer {
                                        entry.task = nil
                                        if handledResult, self.registration(document) === entry {
                                            self.consume(document)
                                        }
                                    }
                                    do {
                                        try await self.validateRead(entry, document: document)
                                        _ = try store.acknowledgeResult(id: result.requestID, sourceAppID: request.source.appID)
                                        AnyMiniAppsReturnRouter.shared.didHandle(request, document: document)
                                        handledResult = true
                                    } catch { if entry.active { document.message = AnyUIErrorText.describe(error) } }
                                }
                            }
                        entry.modal = modal
                        editor.present(modal, animated: true)
                    } else {
                        if result.operation != request.operation {
                            let confirmation = PinkhaMiniAppsConfirmation()
                            entry.confirmation = confirmation
                            let approved = await confirmation.request(from: editor,
                                title: PinkhaMiniAppsHostStrings.operationChangeTitle,
                                message: PinkhaMiniAppsHostStrings.operationChangeMessage(
                                    result.operation, documentTitle: document.title),
                                applyTitle: PinkhaMiniAppsHostStrings.apply,
                                cancelTitle: PinkhaMiniAppsHostStrings.keepForLater)
                            entry.confirmation = nil
                            try require(entry, document: document)
                            guard approved else {
                                entry.deferred.insert(result.requestID)
                                AnyMiniAppsReturnRouter.shared.didHandle(request, document: document)
                                handledResult = true
                                return
                            }
                        }
                        editor.view.endEditing(true)
                        let preserved = try await AnyMiniAppsResultApplier.apply(
                            request: request, result: result, document: document, store: store)
                        try require(entry, document: document)
                        AnyMiniAppsReturnRouter.shared.didHandle(request, document: document)
                        handledResult = true
                        if preserved {
                            document.message = PinkhaMiniAppsHostStrings.addedAlongside
                        }
                    }
                } catch { if entry.active { document.message = AnyUIErrorText.describe(error) } }
            }
            // One real native operation may own a document at a time.
            break
        }
    }

    private func registration(_ document: AnyDocumentPresentation) -> Registration? {
        guard let value = registrations[ObjectIdentifier(document)],
              (try? require(value, document: document)) != nil else { return nil }
        return value
    }

    private func require(_ entry: Registration, document: AnyDocumentPresentation) throws {
        guard entry.active, entry.document === document, !Task.isCancelled else { throw AnyHostError.sessionClosed }
        try document.requireMounted(entry.owner)
    }

    private func validateRead(_ entry: Registration, document: AnyDocumentPresentation) async throws {
        try require(entry, document: document)
        let store = document.documents, id = document.objectID
        _ = try await document.nativeSession.perform { try await store.read(objectID: id, lease: $0) }
        try require(entry, document: document)
    }
}

extension AnyDocumentPresentation {
    public func presentMiniApps() { AnyNativeMiniAppsCoordinator.shared.present(self) }
    func consumeMiniAppsResults(reviewDeferred: Bool = false) {
        AnyNativeMiniAppsCoordinator.shared.consume(self, reviewDeferred: reviewDeferred)
    }
}
#endif
