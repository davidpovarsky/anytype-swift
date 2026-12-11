import Foundation
import PinkhaKit
import Services

/// A downstream presentation handoff. The original session still owns source
/// resolution, provider permissions, Inspector preparation and every mutation.
@MainActor
enum PinkhaNativeDocumentAssociation {
    enum Failure: Error, LocalizedError {
        case unavailable, changed

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text("שיוכי המקורות אינם זמינים במסמך הפתוח.",
                    "Source associations are unavailable in the open document.")
            case .changed:
                PinkhaAuthoringStrings.text("השיוך השתנה. פתח אותו שוב מרשימת המקורות המעודכנת.",
                    "The association changed. Open it again from the current sources list.")
            }
        }
    }

    static func session(in context: PinkhaNativeBlockNavigation.Context) throws -> TorahEditorSession {
        let editor = try context.validate()
        guard let session = editor.viewModel.torahSession,
              session.spaceId.utf8.elementsEqual(context.document.spaceId.utf8),
              session.objectId.utf8.elementsEqual(context.document.objectId.utf8) else {
            throw Failure.unavailable
        }
        return session
    }

    @MainActor
    final class Request {
        private let context: PinkhaNativeBlockNavigation.Context
        private weak var originalSession: TorahEditorSession?
        private let selection: PinkhaSidebarAssociationSelection

        init(item: TorahAssociationItem, context suppliedContext: PinkhaNativeBlockNavigation.Context) throws {
            let editor = try suppliedContext.validate()
            let session = try PinkhaNativeDocumentAssociation.session(in: suppliedContext)
            selection = try .init(spaceID: session.spaceId, objectID: session.objectId, item: item)
            originalSession = session
            context = try .init(editor: editor, presentation: .documentOnly)
            guard context.document === suppliedContext.document else { throw Failure.unavailable }
            _ = try resolve(in: session)
            _ = try suppliedContext.validate()
        }

        /// Called only from the real overlay/tools dismissal completion, or
        /// directly from the already uncovered inline sidebar. No timed retry.
        func open(from expectedEditor: EditorPageController) throws {
            let editor = try context.validate()
            guard editor === expectedEditor, let session = originalSession,
                  editor.viewModel.torahSession === session else { throw Failure.unavailable }
            let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            guard uncovered.document === context.document else { throw Failure.unavailable }
            let current = try resolve(in: session)
            _ = try context.validate()
            _ = try uncovered.validate()
            // The native API owns ref vs topic/word handling and its existing
            // search fallback. No source or Inspector selection is synthesized.
            session.openDocumentAssociation(current)
        }

        private func resolve(in session: TorahEditorSession) throws -> TorahAssociationItem {
            guard session.spaceId.utf8.elementsEqual(context.document.spaceId.utf8),
                  session.objectId.utf8.elementsEqual(context.document.objectId.utf8) else {
                throw Failure.unavailable
            }
            do {
                let projection = session.documentPropertyProjection
                let selected = try selection.resolve(spaceID: session.spaceId, objectID: session.objectId,
                    items: projection.sources + projection.topics + projection.words)
                // Match the exact first item the unchanged original open API
                // will consume, including aliases in its broader visible list.
                guard let nativeItem = session.visibleDocumentAssociations.first(where: { $0.id == selected.id }) else {
                    throw Failure.changed
                }
                return try selection.resolve(spaceID: session.spaceId, objectID: session.objectId,
                                             items: [nativeItem])
            } catch {
                throw Failure.changed
            }
        }
    }
}
