#if canImport(UIKit) && canImport(SwiftUI)
import Foundation
import PinkhaKit
import Observation
import SwiftUI
import UIKit
import HanlinHostContracts
import PinkhaAnyHanlin
import PinkhaHanlinCore
import PinkhaHanlinUI
import PinkhaSharedTorah
import PinkhaTorahPresentation
import TorahInspectorCore
import TorahInspectorUI

/// The native Any editor's consumer of the original Inspector AI slot. It owns
/// only containment and source lifetime; the original Hanlin host owns models,
/// tools, consent, execution, persistence and all native write receipts.
@MainActor @Observable
final class AnyNativeTorahHanlinEmbedding {
    private let identity = UUID()
    @ObservationIgnored private weak var document: AnyDocumentPresentation?
    @ObservationIgnored private let persistenceFactory: PinkhaHanlinConversationPersistence.Factory?
    private var retired = false
    @ObservationIgnored private var registered = false
    @ObservationIgnored private var attempted = Set<UUID>()
    @ObservationIgnored private var preparations: [UUID: PinkhaHanlinRevocationFence] = [:]
    @ObservationIgnored private var current: Mounted?
    @ObservationIgnored private var candidates: [UUID: Mounted] = [:]
    @ObservationIgnored private var awaitingDismissal: [UUID: PinkhaHanlinEmbeddedChatController] = [:]
    @ObservationIgnored private var draining: [UUID: Task<Void, any Error>] = [:]

    private struct Mounted {
        let id: UUID
        let host: TorahEditorAIHost
        let controller: PinkhaHanlinEmbeddedChatController
    }

    /// Side-effect-free so SwiftUI may discard an unretained initializer value.
    /// An authenticated owner can supply its original shared store factory; this
    /// consumer never derives cross-app identity from the local account or Space.
    init(document: AnyDocumentPresentation) {
        self.document = document
        self.persistenceFactory = document.sharedHanlinConversation.map {
            PinkhaHanlinConversationPersistence.shared($0)
        }
    }

    var capability: TorahInspectorAICapability? {
        guard !retired, document != nil else { return nil }
        return TorahInspectorAICapability(id: "pinkha-any-editor-" + identity.uuidString,
            onContextRetired: { [weak self] id in self?.retire(id) }
        ) { [weak self] inspector in
            if let self {
                Surface(owner: self, inspector: inspector)
            } else {
                ContentUnavailableView(AnyUIErrorText.changedDocument, systemImage: "doc.badge.ellipsis")
            }
        }
    }

    private func mount(_ inspector: TorahInspectorAIContext) async throws -> PinkhaHanlinEmbeddedChatController {
        try inspector.validate()
        guard !retired, let document,
              let editor = document.surface as? AnyNativeEditorController else { throw HanlinHostError.staleContext }
        if let current, current.id == inspector.id { return current.controller }
        guard attempted.insert(inspector.id).inserted else { throw HanlinHostError.staleContext }
        if !registered {
            registered = true
            document.installPresentationLifecycle(revoke: { [weak self] in self?.invalidate() },
                drain: { [weak self] in await self?.drain() })
        }
        retireCurrent()
        // Capture native authority before the first suspension. A source change
        // permanently revokes this intention even if matching bytes reappear.
        let original = try document.currentScope()
        guard let snapshot = original.document, !snapshot.revision.isEmpty else { throw HanlinHostError.staleContext }
        let originalRange = document.selectedTextRange
        let originalFocusedBlock = document.focusedBlockID
        let originalRevision = document.contentRevision
        let fence = PinkhaHanlinRevocationFence()
        try document.installSourceInvalidator { fence.revoke() }
        preparations[inspector.id] = fence
        let validate: @MainActor @Sendable () throws -> Void = { [weak self, weak document, weak editor] in
            guard let self, !self.retired, let document, self.document === document,
                  let editor, document.surface === editor, !fence.isRevoked,
                  document.selectedTextRange == originalRange,
                  document.focusedBlockID == originalFocusedBlock,
                  document.contentRevision == originalRevision else { throw HanlinHostError.staleContext }
            let live = try document.currentScope()
            guard live.sceneID == original.sceneID, live.ownerID == original.ownerID,
                  Self.exact(live.accountID, original.accountID), Self.exact(live.spaceID, original.spaceID),
                  let current = live.document, Self.exact(current.objectID, snapshot.objectID),
                  Self.exact(current.spaceID, snapshot.spaceID), Self.exact(current.revision, snapshot.revision),
                  Self.exact(live.selection, original.selection) else { throw HanlinHostError.staleContext }
            try inspector.validate()
            guard !fence.isRevoked, !self.retired else { throw HanlinHostError.staleContext }
        }
        let joinedHost = TorahEditorAIHost(session: document.torah, documentRevision: snapshot.revision,
            validateHost: { revision in
                guard Self.exact(revision, snapshot.revision) else { throw HanlinHostError.staleContext }
                try validate()
            }, onContextRetired: { [weak self] id in self?.retire(id) })
        var candidate: Mounted?
        do {
            let joined = try joinedHost.context(for: inspector)
            try await drainForHandoff()
            try Task.checkCancellation()
            try validate()
            try joined.validate()
            guard preparations[inspector.id] === fence else { throw HanlinHostError.staleContext }
            let authority = try AnyHanlinCreationAuthority(client: document.client, workspace: document.workspace)
            let creation = try AnyHanlinCreationServices(creator: document.objects, authority: authority)
            let controller = try AnyHanlinPresentation.embeddedForSavingMessages(
                from: editor, native: document.nativeSession, documents: document.documents,
                client: document.client, sourceOwner: document,
                conversationID: editor.conversationID, scopeID: inspector.id,
                creation: creation, persistenceFactory: persistenceFactory,
                validateScope: {
                    try validate()
                    try joined.validate()
                }, requestClose: { [weak self] in
                    self?.retainForDismissal(inspector.id)
                    joined.originalActions.onClose?()
                })
            let mounted = Mounted(id: inspector.id, host: joinedHost, controller: controller)
            candidate = mounted
            candidates[inspector.id] = mounted
            let presentation = controller.chat.presentation
            try presentation.validateOriginalSource()
            guard let services = document.sourceServices else { throw HanlinHostError.denied }
            let status = try await services.prepare()
            try Task.checkCancellation()
            try validate()
            try joined.validate()
            try presentation.validateOriginalSource()
            let provider = inspector.focus.selection.providerID
            let allowed: Set<String>
            switch provider {
            case "sefaria": allowed = status.providerIDs.intersection(["sefaria"])
            case "otzaria", "zayit": allowed = status.providerIDs.intersection(["otzaria", "zayit"])
            default: throw HanlinHostError.denied
            }
            guard allowed.contains(provider) else { throw HanlinHostError.denied }
            let installation = try PinkhaHanlinTorahInstallation(registry: services.registry,
                providerIDs: allowed, allowNetwork: provider == "sefaria",
                validateSource: {
                    try validate()
                    try joined.validate()
                })
            try presentation.installReadOnlyTorah(installation)
            // Original installation callbacks can synchronously retire the source.
            try validate()
            try joined.validate()
            try presentation.validateOriginalSource()
            guard candidates[inspector.id]?.controller === controller,
                  preparations[inspector.id] === fence else { throw HanlinHostError.staleContext }
            candidates[inspector.id] = nil
            preparations[inspector.id] = nil
            current = mounted
            return controller
        } catch {
            preparations.removeValue(forKey: inspector.id)?.revoke()
            candidates[inspector.id] = nil
            joinedHost.invalidate()
            if let candidate { retire(candidate) }
            throw error
        }
    }

    private func retainForDismissal(_ id: UUID) {
        let mounted = current?.id == id ? current : candidates[id]
        if let mounted { awaitingDismissal[id] = mounted.controller }
    }

    private func retire(_ id: UUID) {
        preparations.removeValue(forKey: id)?.revoke()
        if let candidate = candidates.removeValue(forKey: id) { retire(candidate) }
        if let mounted = current, mounted.id == id {
            current = nil
            retire(mounted)
        }
    }

    private func retire(_ mounted: Mounted) {
        // Keep only a real containing-Sheet dismissal as the Return receipt.
        awaitingDismissal[mounted.id] = mounted.controller
        mounted.host.invalidate()
        mounted.controller.revoke()
        guard draining[mounted.id] == nil else { return }
        draining[mounted.id] = Task { try await mounted.controller.revokeAndDrainForHandoff() }
    }

    private func retireCurrent() {
        if let current { retire(current.id) }
        for id in Set(candidates.keys).union(preparations.keys) { retire(id) }
    }

    func containingSurfaceDidDismiss() {
        retireCurrent()
        let controllers = Array(awaitingDismissal.values)
        awaitingDismissal.removeAll()
        for controller in controllers { controller.containingSurfaceDidDismiss() }
    }

    func invalidate() {
        guard !retired else { return }
        retired = true
        retireCurrent()
    }

    private func drain() async {
        // Account shutdown joins everything, but issues no successful handoff.
        _ = try? await drainForHandoff()
    }

    private func drainForHandoff() async throws {
        let prior = draining
        var failure: (any Error)?
        for (id, task) in prior {
            do { try await task.value; draining[id] = nil }
            catch { failure = failure ?? error }
        }
        if let failure { throw failure }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }

    private static func exact(_ lhs: [String], _ rhs: [String]) -> Bool {
        lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { exact($0.0, $0.1) }
    }

    @MainActor private struct Surface: View {
        let owner: AnyNativeTorahHanlinEmbedding
        let inspector: TorahInspectorAIContext
        @State private var controller: PinkhaHanlinEmbeddedChatController?
        @State private var failure: String?
        var body: some View {
            Group {
                if let controller { PinkhaHanlinEmbeddedChat(controller: controller) }
                else if let failure {
                    ContentUnavailableView(AnyHostCopy.text("\(PinkhaName.assistant.text) is unavailable"),
                        systemImage: "doc.badge.ellipsis", description: Text(failure))
                } else { ProgressView() }
            }
            .task(id: inspector.id) {
                controller = nil
                failure = nil
                do { controller = try await owner.mount(inspector) }
                catch is CancellationError {}
                catch { failure = AnyUIErrorText.describe(error) }
            }
        }
    }
}
#endif
