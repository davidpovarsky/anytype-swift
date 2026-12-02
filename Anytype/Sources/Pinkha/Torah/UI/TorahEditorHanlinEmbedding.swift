import Foundation
import Loc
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

    func containingSurfaceDidDismiss() { owners.containingSurfaceDidDismiss() }

    @MainActor
    private final class Owners {
        private var current: (id: UUID, controller: PinkhaHanlinEmbeddedChatController)?
        private var retiring: [UUID: Task<Void, Never>] = [:]
        private var awaitingSurfaceDismissal: [UUID: PinkhaHanlinEmbeddedChatController] = [:]
        private var isRetired = false

        var needsContainingDismissal: Bool { !awaitingSurfaceDismissal.isEmpty }

        func mount(_ context: TorahEditorAIContext, factory: CanonicalPresentation) throws -> PinkhaHanlinEmbeddedChatController {
            guard !isRetired else { throw TorahEditorSession.SessionError.staleDocument }
            try context.validate()
            let id = context.inspector.id
            if let current, current.id == id { return current.controller }
            if let current { retire(current.id) }
            let presentation = try factory(context)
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
                current = (id, controller)
                return controller
            } catch {
                presentation.invalidate()
                throw error
            }
        }

        func retire(_ id: UUID) {
            guard let current, current.id == id else { return }
            self.current = nil
            let controller = current.controller
            controller.revoke()
            retiring[id] = Task { [weak self] in
                await controller.revokeAndDrain()
                self?.retiring[id] = nil
            }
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
            let tasks = Array(retiring.values)
            for task in tasks { await task.value }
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
