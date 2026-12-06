import Foundation
import PinkhaKit
import Services

/// A consumer of the original explicit checkbox command. It does not create a
/// service, writer, task queue, optimistic state or completion acknowledgement.
@MainActor
enum PinkhaNativeTaskCompletion {
    enum Failure: Error, LocalizedError {
        case changed, notEditable, unavailable

        var errorDescription: String? {
            switch self {
            case .changed:
                PinkhaAuthoringStrings.text("המשימה השתנתה או הוסרה. בדוק את מצבה הנוכחי ונסה שוב.",
                    "The task changed or was removed. Review its current state and try again.")
            case .notEditable:
                PinkhaAuthoringStrings.text("לא ניתן לשנות משימות במסמך זה כעת.",
                    "Tasks in this document cannot currently be changed.")
            case .unavailable:
                PinkhaAuthoringStrings.text("פעולת המשימה אינה זמינה כעת בעורך המקורי.",
                    "This task action is not currently available in the original editor.")
            }
        }
    }

    static func perform(item: PinkhaNativeSidebarItems.TaskItem, checked: Bool,
                        in context: PinkhaNativeBlockNavigation.Context) throws {
        let editor = try context.validate()
        let document = context.document
        guard document.mode.isHandling, document.isOpened,
              document.details?.isDeleted != true,
              !document.isLocked, document.permissions.canEditBlocks else {
            throw Failure.notEditable
        }

        let intent: PinkhaTaskCompletionIntent
        do {
            intent = try .init(expected: .init(spaceID: document.spaceId,
                objectID: document.objectId, blockID: item.id,
                text: item.text, isChecked: item.isChecked), checked: checked)
        } catch { throw Failure.changed }

        let path = try PinkhaNativeBlockTraversal(rootID: document.objectId,
            container: document.infoContainer).path(to: item.id)
        let decision = try Self.decision(for: intent, spaceID: document.spaceId,
            objectID: document.objectId, block: path.last)

        try context.validate(path: path.map(\.id))
        guard let model = editor.viewModel, model.document === document,
              document.mode.isHandling, document.isOpened,
              document.details?.isDeleted != true,
              !document.isLocked, document.permissions.canEditBlocks else {
            throw Failure.notEditable
        }

        guard case .submit(let desiredChecked) = decision else { return }
        let handler = model.actionHandler
        if let captured = handler as? any EditorCapturedRichCommandHandling,
           captured.usesCapturedRichCommands,
           !captured.permitsRichCommand(.checked(desiredChecked), blockIDs: [item.id]) {
            throw Failure.unavailable
        }
        // The original handler synchronously captures/tracks its own rich
        // command when installed, or retains its original service route. Its
        // Void return does not establish persistence or a successful RPC.
        handler.checkbox(selected: desiredChecked, blockId: item.id)
    }

    /// A native byte change must retire the displayed row even when Swift
    /// String equality considers the two representations equivalent.
    static func sameTask(_ lhs: PinkhaNativeSidebarItems.TaskItem,
                         _ rhs: PinkhaNativeSidebarItems.TaskItem) -> Bool {
        lhs.id.utf8.elementsEqual(rhs.id.utf8)
            && lhs.text.utf8.elementsEqual(rhs.text.utf8)
            && lhs.isChecked == rhs.isChecked
    }

    static func decision(for intent: PinkhaTaskCompletionIntent, spaceID: String,
                         objectID: String, block: BlockInformation?) throws
        -> PinkhaTaskCompletionIntent.Decision {
        guard let block, case .text(let text) = block.content,
              text.contentType == .checkbox else { throw Failure.changed }
        do {
            return try intent.decision(current: .init(spaceID: spaceID, objectID: objectID,
                blockID: block.id, text: text.text, isChecked: text.checked))
        } catch { throw Failure.changed }
    }
}
