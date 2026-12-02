import Foundation
import Factory
import HanlinHostContracts
import Loc
import Observation
import PinkhaHanlinUI
import PinkhaHanlinCore
import PinkhaSharedTorah
import SwiftUI
import TorahInspectorUI
import UIKit

/// Retained by the actual EditorPageCoordinator. EditorPageView hands over its
/// original native controller directly; there is no global window/editor scan.
/// The canonical builder owns model, host, consent and storage implementation.
@MainActor
@Observable
final class TorahEditorNativeHanlinOwner {
    typealias MakePresentation = @MainActor (EditorPageController, SpaceHubCoordinatorViewModel, UUID) throws -> PinkhaHanlinChatPresentation

    private(set) var attachmentID = UUID()
    private(set) var isAttached = false
    @ObservationIgnored private weak var editor: EditorPageController?
    @ObservationIgnored private weak var routeOwner: SpaceHubCoordinatorViewModel?
    @ObservationIgnored private weak var session: TorahEditorSession?
    @ObservationIgnored private var conversationID = UUID()
    @ObservationIgnored private let makePresentation: MakePresentation
    @ObservationIgnored private var current: (id: UUID, embedding: TorahEditorHanlinEmbedding)?
    @ObservationIgnored private var preparing: [UUID: PinkhaHanlinChatPresentation] = [:]
    @ObservationIgnored private var awaitingDismissal: [UUID: TorahEditorHanlinEmbedding] = [:]
    @ObservationIgnored private var draining: [UUID: Task<Void, Never>] = [:]
    @ObservationIgnored private var attemptedContexts = Set<UUID>()

    /// PRO-01 may inject its canonical persistent-conversation builder here.
    /// The default is the same real builder used by the original standalone UI;
    /// its in-memory store is not claimed to be shared persistent history.
    init(makePresentation: @escaping MakePresentation = { editor, owner, conversation in
        try Container.shared.pinkhaHanlinPresentationBuilder().make(
            presenter: editor, routeOwner: owner, conversationID: conversation)
    }) {
        self.makePresentation = makePresentation
    }

    func attach(editor: EditorPageController?, session: TorahEditorSession?,
                routeOwner: SpaceHubCoordinatorViewModel?, canonicalConversationID: UUID? = nil) {
        if self.editor === editor, self.session === session, self.routeOwner === routeOwner,
           canonicalConversationID == nil || canonicalConversationID == conversationID { return }
        retireCurrent()
        self.editor = editor
        self.session = session
        self.routeOwner = routeOwner
        attachmentID = UUID()
        attemptedContexts.removeAll()
        // One original editor owner owns this identity; no Kit scope is used as
        // a conversation ID. An injected canonical owner may supply its real ID.
        if let canonicalConversationID { conversationID = canonicalConversationID }
        isAttached = editor != nil && session != nil && routeOwner != nil
    }

    var capability: TorahInspectorAICapability? {
        guard isAttached else { return nil }
        let identity = attachmentID
        return TorahInspectorAICapability(id: "pinkha-native-editor-" + identity.uuidString,
            onContextRetired: { [weak self] id in self?.retire(id) }
        ) { [weak self] inspector in
            if let self {
                NativeSurface(owner: self, inspector: inspector, attachment: identity)
            } else {
                ContentUnavailableView(Loc.Pinkha.Torah.Error.staleDocument, systemImage: "doc.badge.ellipsis")
            }
        }
    }

    /// Called from the existing Inspector's real Sheet onDismiss, never merely
    /// because the selected AI tab or the editor context stopped being current.
    func containingSurfaceDidDismiss() {
        retireCurrent()
        let waiting = Array(awaitingDismissal.values)
        awaitingDismissal.removeAll()
        for embedding in waiting { embedding.containingSurfaceDidDismiss() }
    }

    private func embedding(for inspector: TorahInspectorAIContext, attachment: UUID) async throws -> TorahEditorHanlinEmbedding {
        try inspector.validate()
        try validateAttachment(attachment)
        if let current, current.id == inspector.id { return current.embedding }
        // Failure/retirement cannot silently capture a later source revision
        // for the same intention when SwiftUI recomposes this context.
        guard attemptedContexts.insert(inspector.id).inserted else { throw HanlinHostError.staleContext }
        retireCurrent()
        guard let editor, let session, let routeOwner else { throw HanlinHostError.staleContext }
        let presentation = try makePresentation(editor, routeOwner, conversationID)
        preparing[inspector.id] = presentation
        var joining: TorahEditorHanlinEmbedding?
        do {
            let context = presentation.session.context
            guard Self.exact(context.namespace.space, session.spaceId),
                  context.objectReference.map({ Self.exact($0, session.objectId) }) == true,
                  let revision = context.sourceRevision, !revision.isEmpty else {
                throw HanlinHostError.staleContext
            }
            try presentation.validateOriginalSource()
            try inspector.validate()
            try validateAttachment(attachment)
            let embedding = TorahEditorHanlinEmbedding(session: session, documentRevision: revision,
                validateHost: { [weak self, weak presentation] expected in
                    guard let self, let presentation, Self.exact(expected, revision),
                          presentation.session.context == context else { throw HanlinHostError.staleContext }
                    try self.validateAttachment(attachment)
                    try presentation.validateOriginalSource()
                }, makePresentation: { joined in
                    guard Self.exact(joined.spaceID, context.namespace.space),
                          context.objectReference.map({ Self.exact(joined.objectID, $0) }) == true,
                          Self.exact(joined.documentRevision, revision) else { throw HanlinHostError.staleContext }
                    try presentation.validateOriginalSource()
                    return presentation
                })
            joining = embedding
            let joined = try embedding.context(for: inspector)
            // Capture the ORIGINAL native source before suspending. Loading
            // corpus services cannot refresh this intention to a later revision.
            let providerID = inspector.focus.selection.providerID
            let sources = try TorahSharedSources.service()
            let status = try await sources.prepare()
            try Task.checkCancellation()
            try joined.validate()
            try inspector.validate()
            try validateAttachment(attachment)
            try presentation.validateOriginalSource()
            guard preparing[inspector.id] === presentation else { throw HanlinHostError.staleContext }
            let allowed: Set<String>
            switch providerID {
            case "sefaria": allowed = status.providerIDs.intersection(["sefaria"])
            case "otzaria": allowed = status.providerIDs.intersection(["otzaria", "zayit"])
            default: throw HanlinHostError.denied
            }
            guard allowed.contains(providerID) else {
                throw PinkhaSharedTorahError.localUnavailable(status.localFailure ?? "The selected source is unavailable.")
            }
            let installation = try PinkhaHanlinTorahInstallation(registry: sources.registry,
                providerIDs: allowed, allowNetwork: providerID == "sefaria",
                validateSource: { try joined.validate() })
            try presentation.installReadOnlyTorah(installation)
            preparing[inspector.id] = nil
            current = (inspector.id, embedding)
            return embedding
        } catch {
            joining?.invalidate()
            preparing[inspector.id] = nil
            revoke(presentation, id: inspector.id)
            throw error
        }
    }

    private func validateAttachment(_ identity: UUID) throws {
        guard isAttached, attachmentID == identity, let editor, let session, let routeOwner,
              let model = editor.viewModel, let scene = editor.viewIfLoaded?.window?.windowScene,
              scene.activationState == .foregroundActive,
              !editor.isBeingDismissed, !editor.isMovingFromParent,
              Self.exact(model.document.objectId, session.objectId),
              Self.exact(model.document.spaceId, session.spaceId),
              routeOwner.currentSpaceId.map({ Self.exact($0, session.spaceId) }) == true else {
            throw HanlinHostError.staleContext
        }
    }

    private func retireCurrent() {
        if let current { retire(current.id) }
        for id in Array(preparing.keys) { retire(id) }
    }

    private func retire(_ id: UUID) {
        if let presentation = preparing.removeValue(forKey: id) {
            revoke(presentation, id: id)
        }
        guard let current, current.id == id else { return }
        self.current = nil
        let embedding = current.embedding
        embedding.invalidate()
        if embedding.needsContainingDismissal { awaitingDismissal[id] = embedding }
        draining[id] = Task { [weak self] in
            await embedding.invalidateAndDrain()
            self?.draining[id] = nil
        }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }

    private func revoke(_ presentation: PinkhaHanlinChatPresentation, id: UUID) {
        presentation.invalidate()
        guard draining[id] == nil else { return }
        draining[id] = Task { [weak self] in
            await presentation.revokeAndDrain()
            self?.draining[id] = nil
        }
    }

    @MainActor
    private struct NativeSurface: View {
        let owner: TorahEditorNativeHanlinOwner
        let inspector: TorahInspectorAIContext
        let attachment: UUID
        @State private var embedding: TorahEditorHanlinEmbedding?
        @State private var failure: String?

        var body: some View {
            Group {
                if let embedding { embedding.content(for: inspector) }
                else if let failure {
                    ContentUnavailableView(Loc.Pinkha.Torah.title, systemImage: "doc.badge.ellipsis",
                        description: Text(failure))
                } else { ProgressView() }
            }
            .task(id: inspector.id) {
                embedding = nil
                failure = nil
                do { embedding = try await owner.embedding(for: inspector, attachment: attachment) }
                catch is CancellationError { }
                catch { failure = error.localizedDescription }
            }
        }
    }
}
