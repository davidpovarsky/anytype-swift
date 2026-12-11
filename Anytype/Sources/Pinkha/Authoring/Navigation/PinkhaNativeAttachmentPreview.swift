import Foundation
import Services

/// A read-only handoff to the original file preview. Capturing or validating
/// a selection never creates PreviewRemoteItem, whose initializer can download.
@MainActor
enum PinkhaNativeAttachmentPreview {
    enum Failure: Error, LocalizedError {
        case unavailable, changed, deleted

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text("הקובץ אינו זמין לתצוגה מקדימה כעת. אפשר להציג את הבלוק בעורך.",
                    "This file is not available for preview right now. You can reveal its block in the editor.")
            case .changed:
                PinkhaAuthoringStrings.text("הקובץ או הבלוק השתנו. פתח אותו שוב מרשימת הקבצים המעודכנת.",
                    "The file or its block changed. Open it again from the current files list.")
            case .deleted:
                PinkhaAuthoringStrings.text("הקובץ נמחק. אפשר להציג את הבלוק בעורך.",
                    "The file was deleted. You can reveal its block in the editor.")
            }
        }
    }

    /// Keep original target bytes, not a filename, URL or already-started preview.
    struct Selection {
        let blockID: String
        let targetObjectID: String
        let targetSpaceID: String
        private let contentType: FileContentType

        init(item: PinkhaNativeSidebarItems.AttachmentItem, block: BlockInformation?,
             details: ObjectDetails?) throws {
            guard !item.id.isEmpty, item.canPreviewTarget,
                  let details, !details.spaceId.isEmpty else { throw Failure.unavailable }
            blockID = item.id
            targetObjectID = item.targetObjectID
            targetSpaceID = details.spaceId
            contentType = item.contentType
            _ = try resolve(block: block, details: details)
        }

        /// Current original metadata may refresh during dismissal. Resolve only
        /// its value here; the original provider is invoked at the final action.
        func resolve(block: BlockInformation?, details: ObjectDetails?) throws -> FileDetails {
            guard let block, block.id.utf8.elementsEqual(blockID.utf8),
                  case .file(let file) = block.content, file.state == .done,
                  file.contentType == contentType,
                  !targetObjectID.isEmpty,
                  file.metadata.targetObjectId.utf8.elementsEqual(targetObjectID.utf8) else {
                throw Failure.changed
            }
            guard let details else { throw Failure.unavailable }
            guard details.id.utf8.elementsEqual(targetObjectID.utf8),
                  details.spaceId.utf8.elementsEqual(targetSpaceID.utf8) else { throw Failure.changed }
            guard !details.isDeleted else { throw Failure.deleted }
            // Original file preview supports archived targets and obtains its
            // type/name from FileDetails. Do not substitute block labels or URLs.
            return FileDetails(objectDetails: details)
        }
    }

    @MainActor
    final class Request {
        private let context: PinkhaNativeBlockNavigation.Context
        private let selection: Selection
        private var consumed = false

        init(item: PinkhaNativeSidebarItems.AttachmentItem,
             context suppliedContext: PinkhaNativeBlockNavigation.Context) throws {
            let editor = try suppliedContext.validate()
            let block = try PinkhaNativeAttachmentPreview.block(item.id, in: suppliedContext)
            selection = try .init(item: item, block: block,
                details: suppliedContext.document.detailsStorage.get(id: item.targetObjectID))
            context = try .init(editor: editor, presentation: .documentOnly)
            guard context.document === suppliedContext.document else { throw Failure.unavailable }
            _ = try suppliedContext.validate()
        }

        /// Called only by real dismissal completion or the uncovered inline
        /// host. The original router owns destination presentation and lifetime.
        func open(from expectedEditor: EditorPageController) throws {
            guard !consumed else { throw Failure.changed }
            let editor = try context.validate()
            guard editor === expectedEditor else { throw Failure.unavailable }
            let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            guard uncovered.document === context.document else { throw Failure.unavailable }
            let current = try PinkhaNativeAttachmentPreview.block(selection.blockID, in: uncovered)
            let details = try selection.resolve(block: current,
                details: uncovered.document.detailsStorage.get(id: selection.targetObjectID))
            _ = try context.validate()
            _ = try uncovered.validate()
            consumed = true
            // The original initializer may start its existing download. Build
            // it once, only after all source/target/presentation checks pass.
            let data = MediaFileScreenData(items: [details.previewRemoteItem])
            editor.viewModel.router.showEditorScreen(data: .preview(data))
        }
    }

    private static func block(_ blockID: String, in context: PinkhaNativeBlockNavigation.Context)
        throws -> BlockInformation {
        _ = try context.validate()
        let document = context.document
        // Prepared routes remain unsupported by the original EditorRouter.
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
