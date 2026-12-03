import Foundation
import Loc
import HanlinHostContracts
import PinkhaHanlinUI
import PinkhaTorahPresentation
import SwiftUI
import TorahInspectorUI

/// App composition for the original Inspector and canonical Hanlin presentation.
/// The existing native owner supplies its real conversation/presenter factory;
/// this adapter creates no host session, model, permission, history or document.
@MainActor
final class TorahEditorHanlinEmbedding {
    typealias CanonicalPresentation = @MainActor (TorahEditorAIContext) throws -> PinkhaHanlinUI.PinkhaHanlinChatPresentation
    private let editorHost: TorahEditorAIHost
    private let owners: Owners
    private let makePresentation: CanonicalPresentation

    init(session: TorahEditorSession, documentRevision: String,
         validateHost: @escaping TorahEditorAIHost.ValidateOriginalHost,
         makePresentation: @escaping CanonicalPresentation) {
        let owners = Owners()
        self.owners = owners
        self.makePresentation = makePresentation
        editorHost = TorahEditorAIHost(session: session, documentRevision: documentRevision,
            validateHost: validateHost, onContextRetired: { owners.retire($0) })
    }

    func capability(id: String) -> TorahInspectorAICapability {
        let owners = owners
        let factory = makePresentation
        return editorHost.capability(id: id) { context in
            if let controller = try? owners.mount(context, factory: factory) {
                PinkhaHanlinEmbeddedChat(controller: controller)
            } else {
                ContentUnavailableView(Loc.Pinkha.Torah.Error.staleDocument, systemImage: "doc.badge.ellipsis")
            }
        }
    }

    /// Used by the real editor's lazy factory after it captured the original
    /// native host revision. This reuses the current Kit mount identity.
    func context(for inspector: TorahInspectorAIContext) throws -> TorahEditorAIContext {
        try editorHost.context(for: inspector)
    }

    @ViewBuilder
    func content(for inspector: TorahInspectorAIContext) -> some View {
        if let context = try? editorHost.context(for: inspector),
           let controller = try? owners.mount(context, factory: makePresentation) {
            PinkhaHanlinEmbeddedChat(controller: controller)
        } else {
            ContentUnavailableView(Loc.Pinkha.Torah.Error.staleDocument, systemImage: "doc.badge.ellipsis")
        }
    }

    var needsContainingDismissal: Bool { owners.needsContainingDismissal }

    /// Synchronously revoke on original account/document/scene retirement. The
    /// owner may then await the same original SDK/native receipt boundary.
    func invalidate() {
        editorHost.invalidate()
        owners.invalidate()
    }

    func invalidateAndDrain() async {
        invalidate()
        await owners.drain()
    }

    func invalidateAndDrainForHandoff() async throws {
        invalidate()
        try await owners.drainForHandoff()
    }

    func containingSurfaceDidDismiss() { owners.containingSurfaceDidDismiss() }

    @MainActor
    private final class Owners {
        private var current: (id: UUID, controller: PinkhaHanlinEmbeddedChatController)?
        private var retiring: [UUID: Task<Void, any Error>] = [:]
        private var awaitingSurfaceDismissal: [UUID: PinkhaHanlinEmbeddedChatController] = [:]
        private var isRetired = false

        var needsContainingDismissal: Bool { !awaitingSurfaceDismissal.isEmpty }

        func mount(_ context: TorahEditorAIContext, factory: CanonicalPresentation) throws -> PinkhaHanlinEmbeddedChatController {
            guard !isRetired else { throw TorahEditorSession.SessionError.staleDocument }
            try context.validate()
            let id = context.inspector.id
            if let current, current.id == id { return current.controller }
            if let current { retire(current.id) }
            // This synchronous view factory cannot await an old native receipt.
            // The original owner must finish drainForHandoff before a successor.
            guard retiring.isEmpty else { throw HanlinHostError.unresolvedWrite }
            let presentation = try factory(context)
            var candidate: PinkhaHanlinEmbeddedChatController?
            do {
                try context.validate()
                let controller = try PinkhaHanlinEmbeddedChatController(presentation: presentation, scopeID: id,
                    validateScope: { try context.validate() },
                    requestClose: { [weak self] in
                        if let current = self?.current, current.id == id {
                            self?.awaitingSurfaceDismissal[id] = current.controller
                        }
                        context.originalActions.onClose?()
                    })
                candidate = controller
                try context.validate()
                guard !isRetired, current == nil, retiring.isEmpty else { throw HanlinHostError.staleContext }
                current = (id, controller)
                return controller
            } catch {
                candidate?.revoke()
                presentation.invalidate()
                retiring[id] = Task { try await presentation.revokeAndDrainForHandoff() }
                throw error
            }
        }

        func retire(_ id: UUID) {
            guard let current, current.id == id else { return }
            self.current = nil
            let controller = current.controller
            controller.revoke()
            retiring[id] = Task { try await controller.revokeAndDrainForHandoff() }
        }

        func invalidate() {
            isRetired = true
            if let current { retire(current.id) }
        }

        func containingSurfaceDidDismiss() {
            let owners = Array(awaitingSurfaceDismissal.values)
            awaitingSurfaceDismissal.removeAll()
            for owner in owners { owner.containingSurfaceDidDismiss() }
        }

        func drain() async {
            // Dismissal joins every branch but does not issue a success receipt.
            _ = try? await drainForHandoff()
        }

        func drainForHandoff() async throws {
            let tasks = retiring
            var failure: (any Error)?
            for (id, task) in tasks {
                do { try await task.value; retiring[id] = nil }
                catch { failure = failure ?? error }
            }
            if let failure { throw failure }
        }
    }
}

@MainActor
extension View {
    /// Uses the actual existing Sheet modifier and its original actions/theme.
    func torahEditorHost(session: TorahEditorSession,
                         presentationHost: TorahEditorSession.PresentationHost = .editor,
                         hanlin: TorahEditorHanlinEmbedding,
                         capabilityID: String) -> some View {
        torahEditorHost(session: session, presentationHost: presentationHost,
                        ai: hanlin.capability(id: capabilityID),
                        onInspectorDidDismiss: { hanlin.containingSurfaceDidDismiss() })
            .onDisappear { hanlin.invalidate() }
    }
}
