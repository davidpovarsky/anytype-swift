import Foundation
import Services

/// A handoff to the existing link route. Native ownership, cached target
/// details, layout selection and presentation remain with the original editor.
@MainActor
enum PinkhaNativeLinkedDocument {
    enum Failure: Error, LocalizedError {
        case unavailable, changed, deleted

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text("לא ניתן לפתוח כעת את יעד הקישור. אפשר להציג את בלוק הקישור בעורך.",
                    "The link target cannot be opened right now. You can reveal its block in the editor.")
            case .changed:
                PinkhaAuthoringStrings.text("הקישור או יעדו השתנו. פתח אותו שוב מרשימת הקישורים המעודכנת.",
                    "The link or its target changed. Open it again from the current links list.")
            case .deleted:
                PinkhaAuthoringStrings.text("יעד הקישור נמחק. אפשר להציג את בלוק הקישור בעורך.",
                    "The link target was deleted. You can reveal its block in the editor.")
            }
        }
    }

    /// Exact original identity, not a cached destination or a title-derived ID.
    /// Target metadata may refresh while the sidebar is being dismissed.
    struct Selection {
        let blockID: String
        let targetObjectID: String
        let targetSpaceID: String

        init(item: PinkhaNativeSidebarItems.LinkItem, block: BlockInformation?,
             details: ObjectDetails?) throws {
            guard !item.id.isEmpty, item.canOpenTarget,
                  let details, !details.spaceId.isEmpty else { throw Failure.unavailable }
            blockID = item.id
            targetObjectID = item.targetObjectID
            targetSpaceID = details.spaceId
            _ = try resolve(block: block, details: details)
        }

        func resolve(block: BlockInformation?, details: ObjectDetails?) throws -> BlockLinkState {
            guard let block, block.id.utf8.elementsEqual(blockID.utf8),
                  case .link(let link) = block.content,
                  !targetObjectID.isEmpty, link.targetBlockID.utf8.elementsEqual(targetObjectID.utf8) else {
                throw Failure.changed
            }
            guard let details else { throw Failure.unavailable }
            guard details.id.utf8.elementsEqual(targetObjectID.utf8),
                  details.spaceId.utf8.elementsEqual(targetSpaceID.utf8) else { throw Failure.changed }
            guard !details.isDeleted else { throw Failure.deleted }
            // Original BlockLinkViewModel permits archived targets and refuses
            // deleted ones. Keep its actual layout-specific screenData.
            return BlockLinkState(details: details, blockLink: link)
        }
    }

    @MainActor
    final class Request {
        private let context: PinkhaNativeBlockNavigation.Context
        private let selection: Selection
        private var consumed = false

        init(item: PinkhaNativeSidebarItems.LinkItem,
             context suppliedContext: PinkhaNativeBlockNavigation.Context) throws {
            let editor = try suppliedContext.validate()
            let block = try PinkhaNativeLinkedDocument.block(item.id, in: suppliedContext)
            selection = try .init(item: item, block: block,
                details: suppliedContext.document.detailsStorage.get(id: item.targetObjectID))
            context = try .init(editor: editor, presentation: .documentOnly)
            guard context.document === suppliedContext.document else { throw Failure.unavailable }
            _ = try suppliedContext.validate()
        }

        /// Called by the actual overlay/tools dismissal completion, or from
        /// the already uncovered inline sidebar. This is a route request, not
        /// proof that a destination has been presented.
        func open(from expectedEditor: EditorPageController) throws {
            guard !consumed else { throw Failure.changed }
            let editor = try context.validate()
            guard editor === expectedEditor else { throw Failure.unavailable }
            let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            guard uncovered.document === context.document else { throw Failure.unavailable }
            let current = try PinkhaNativeLinkedDocument.block(selection.blockID, in: uncovered)
            let state = try selection.resolve(block: current,
                details: uncovered.document.detailsStorage.get(id: selection.targetObjectID))
            _ = try context.validate()
            _ = try uncovered.validate()
            consumed = true
            editor.viewModel.router.showEditorScreen(data: state.screenData)
        }
    }

    private static func block(_ blockID: String, in context: PinkhaNativeBlockNavigation.Context)
        throws -> BlockInformation {
        _ = try context.validate()
        let document = context.document
        // The original router rejects prepared editor routes. Do not create a
        // substitute route or infer target authority from a managed document.
        guard document is BaseDocument, let details = document.details,
              details.id.utf8.elementsEqual(document.objectId.utf8),
              details.spaceId.utf8.elementsEqual(document.spaceId.utf8),
              !details.isDeleted else { throw Failure.unavailable }
        let path = try PinkhaNativeBlockTraversal(rootID: document.objectId,
            container: document.infoContainer).path(to: blockID)
        try context.validate(path: path.map(\.id))
        guard let block = path.last, block.id.utf8.elementsEqual(blockID.utf8) else {
            throw Failure.changed
        }
        return block
    }
}
