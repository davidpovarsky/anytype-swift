import Foundation
import Factory
import HanlinHostContracts
import Loc
import Observation
import PinkhaHanlinUI
import PinkhaHanlinCore
import PinkhaSharedTorah
import SwiftUI
import TorahInspectorCore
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
    private var externalReadClaim: UUID?
    @ObservationIgnored private let makePresentation: MakePresentation
    @ObservationIgnored private var current: (id: UUID, embedding: TorahEditorHanlinEmbedding, presentation: PinkhaHanlinChatPresentation)?
    @ObservationIgnored private var preparing: [UUID: PinkhaHanlinChatPresentation] = [:]
    @ObservationIgnored private var sourcePreparations: [UUID: PinkhaHanlinNativeAccess.SourcePreparation] = [:]
    @ObservationIgnored private var awaitingDismissal: [UUID: TorahEditorHanlinEmbedding] = [:]
    @ObservationIgnored private var draining: [UUID: Task<Void, any Error>] = [:]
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
        guard isAttached, externalReadClaim == nil else { return nil }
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
        guard let originalSelection = session.selection else { throw HanlinHostError.staleContext }
        let originalAssociation = session.associationContext
        let originalPresentationHost = session.presentationHost
        let source = try PinkhaHanlinNativeAccess.prepareSource(editor: editor, routeOwner: routeOwner)
        sourcePreparations[inspector.id] = source
        var candidate: PinkhaHanlinChatPresentation?
        var joining: TorahEditorHanlinEmbedding?
        do {
            // The source witness predates this suspension; only the original
            // canonical owner's completed native/persistence barrier permits a
            // new factory. Cancellation cannot be treated as a successful drain.
            try await drainPriorPresentations()
            try Task.checkCancellation()
            try source.validate()
            try inspector.validate()
            try validateAttachment(attachment)
            guard sourcePreparations[inspector.id] === source,
                  self.editor === editor, self.session === session, self.routeOwner === routeOwner,
                  session.associationContext == originalAssociation,
                  Self.exact(session.associationContext.id, originalAssociation.id),
                  session.presentationHost == originalPresentationHost,
                  let currentSelection = session.selection,
                  Self.sameSelection(currentSelection, originalSelection) else { throw HanlinHostError.staleContext }
            let presentation = try makePresentation(editor, routeOwner, conversationID)
            candidate = presentation
            try source.validate(presentation.session.context)
            try inspector.validate()
            try validateAttachment(attachment)
            guard sourcePreparations[inspector.id] === source else { throw HanlinHostError.staleContext }
            preparing[inspector.id] = presentation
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
                    try self.validateAttachment(attachment)
                    guard presentation.session.context == context else { throw HanlinHostError.staleContext }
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
            // Installation invokes original owner callbacks and can reenter
            // retirement synchronously. Never publish without a final join.
            try joined.validate()
            try inspector.validate()
            try validateAttachment(attachment)
            try presentation.validateOriginalSource()
            try source.validate(presentation.session.context)
            guard preparing[inspector.id] === presentation,
                  sourcePreparations[inspector.id] === source else { throw HanlinHostError.staleContext }
            preparing[inspector.id] = nil
            sourcePreparations[inspector.id] = nil
            source.retire()
            current = (inspector.id, embedding, presentation)
            return embedding
        } catch {
            joining?.invalidate()
            if preparing[inspector.id] === candidate { preparing[inspector.id] = nil }
            if sourcePreparations[inspector.id] === source { sourcePreparations[inspector.id] = nil }
            source.retire()
            if let candidate { revoke(candidate, id: inspector.id) }
            throw error
        }
    }

    /// The real editor/window owner captures this before waiting for any prior
    /// native work. An open local chat/Return surface must close normally first.
    func externalReadConversationID(attachment: UUID) throws -> UUID {
        try validateExternalReadPreparation(attachment: attachment)
        return conversationID
    }

    func validateExternalReadPreparation(attachment: UUID) throws {
        try validateAttachment(attachment, requiresLocalAI: false)
        guard current == nil, preparing.isEmpty, sourcePreparations.isEmpty,
              awaitingDismissal.isEmpty else { throw HanlinHostError.denied }
    }

    func drainBeforeExternalRead(attachment: UUID) async throws {
        try validateExternalReadPreparation(attachment: attachment)
        do { try await drainPriorPresentations() }
        catch { throw PinkhaHanlinExternalSessionError.originalNativeDrainFailed }
        try validateExternalReadPreparation(attachment: attachment)
    }

    func claimExternalRead(attachment: UUID) throws -> UUID {
        try validateExternalReadPreparation(attachment: attachment)
        guard externalReadClaim == nil else { throw HanlinHostError.denied }
        let claim = UUID()
        externalReadClaim = claim
        return claim
    }

    func validateExternalReadClaim(_ claim: UUID, attachment: UUID) throws {
        guard externalReadClaim == claim else { throw HanlinHostError.staleContext }
        try validateExternalReadPreparation(attachment: attachment)
    }

    /// Only the actual external host's successful checked drain releases this
    /// local UI exclusion. A cancellation/requested dismissal is insufficient.
    func releaseExternalReadClaim(_ claim: UUID) {
        if externalReadClaim == claim { externalReadClaim = nil }
    }

    private func validateAttachment(_ identity: UUID, requiresLocalAI: Bool = true) throws {
        guard isAttached, attachmentID == identity, let editor, let session, let routeOwner,
              !requiresLocalAI || externalReadClaim == nil,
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
        for id in Set(preparing.keys).union(sourcePreparations.keys) { retire(id) }
    }

    private func retire(_ id: UUID) {
        sourcePreparations.removeValue(forKey: id)?.retire()
        if let presentation = preparing.removeValue(forKey: id) {
            revoke(presentation, id: id)
        }
        guard let current, current.id == id else { return }
        self.current = nil
        let embedding = current.embedding
        embedding.invalidate()
        if embedding.needsContainingDismissal { awaitingDismissal[id] = embedding }
        let presentation = current.presentation
        presentation.invalidate() // Also covers retirement before the first UI mount.
        draining[id] = Task {
            // Join every owned branch even if one barrier reports uncertainty.
            var failure: (any Error)?
            do { try await embedding.invalidateAndDrainForHandoff() } catch { failure = error }
            do { try await presentation.revokeAndDrainForHandoff() } catch { failure = failure ?? error }
            if let failure { throw failure }
        }
    }

    private func drainPriorPresentations() async throws {
        let prior = draining
        var failure: (any Error)?
        for (id, task) in prior {
            do {
                try await task.value
                draining[id] = nil
            } catch {
                // Keep the original failed barrier. Recomposition or a new
                // source cannot turn uncertainty into permission to start again.
                failure = failure ?? error
            }
        }
        if let failure { throw failure }
    }

    private static func sameSelection(_ lhs: TorahInspectorSelection, _ rhs: TorahInspectorSelection) -> Bool {
        guard exact(lhs.providerID, rhs.providerID), exact(lhs.canonicalRef, rhs.canonicalRef),
              lhs.scope == rhs.scope else { return false }
        switch (lhs.preferredSegmentRef, rhs.preferredSegmentRef) {
        case (nil, nil): return true
        case let (lhs?, rhs?): return exact(lhs, rhs)
        default: return false
        }
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }

    private func revoke(_ presentation: PinkhaHanlinChatPresentation, id: UUID) {
        presentation.invalidate()
        guard draining[id] == nil else { return }
        draining[id] = Task { try await presentation.revokeAndDrainForHandoff() }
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
