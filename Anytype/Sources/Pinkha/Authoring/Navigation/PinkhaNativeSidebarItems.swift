import Services

/// An ephemeral projection of the verified original block traversal. Rows keep
/// the original block ID, including repeated uses of one attachment object.
/// This does not own a document, subscribe to files, or mutate checkboxes.
struct PinkhaNativeSidebarItems: Equatable {
    struct TaskItem: Identifiable, Equatable {
        let id: String
        let text: String
        let isChecked: Bool
    }

    struct AttachmentItem: Identifiable, Equatable {
        let id: String
        let name: String?
        let contentType: FileContentType
        let state: BlockFileState
    }

    let tasks: [TaskItem]
    let attachments: [AttachmentItem]

    init(blocks: [BlockInformation], fileName: (String) -> String?) {
        var tasks: [TaskItem] = []
        var attachments: [AttachmentItem] = []
        for block in blocks {
            switch block.content {
            case .text(let text) where text.contentType == .checkbox:
                tasks.append(.init(id: block.id, text: text.text, isChecked: text.checked))
            case .file(let file):
                let target = file.metadata.targetObjectId
                // Empty/uploading blocks remain navigable in the original
                // editor, but never resolve an empty or uncommitted file target.
                let name = file.state == .done && !target.isEmpty ? fileName(target) : nil
                attachments.append(.init(id: block.id, name: name,
                    contentType: file.contentType, state: file.state))
            default:
                break
            }
        }
        self.tasks = tasks
        self.attachments = attachments
    }
}
