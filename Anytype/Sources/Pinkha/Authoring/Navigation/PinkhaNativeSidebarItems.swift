import Services

/// An ephemeral projection of the verified original block traversal. Rows keep
/// the original block ID, including repeated uses of one attachment or link target.
/// This does not own a document, fetch targets, or mutate native blocks.
struct PinkhaNativeSidebarItems: Equatable {
    struct TaskItem: Identifiable, Equatable {
        let id: String
        let text: String
        let isChecked: Bool
    }

    struct AttachmentItem: Identifiable, Equatable {
        let id: String
        let targetObjectID: String
        let name: String?
        let contentType: FileContentType
        let state: BlockFileState

        var canPreviewTarget: Bool { state == .done && !targetObjectID.isEmpty }

        static func == (lhs: Self, rhs: Self) -> Bool {
            let namesMatch: Bool
            if let left = lhs.name, let right = rhs.name {
                namesMatch = left.utf8.elementsEqual(right.utf8)
            } else {
                namesMatch = lhs.name == nil && rhs.name == nil
            }
            return lhs.id.utf8.elementsEqual(rhs.id.utf8)
                && lhs.targetObjectID.utf8.elementsEqual(rhs.targetObjectID.utf8)
                && namesMatch && lhs.contentType == rhs.contentType && lhs.state == rhs.state
        }
    }

    /// The caller derives this small label from the original BlockLinkState.
    /// No target content or additional provider state is retained by the sidebar.
    struct LinkLabel: Equatable {
        let title: String
        let archived: Bool
        let deleted: Bool
    }

    struct LinkItem: Identifiable, Equatable {
        enum TargetState: Equatable {
            case empty, unavailable, available, archived, deleted
        }

        let id: String
        let targetObjectID: String
        let title: String?
        let targetState: TargetState

        var canOpenTarget: Bool {
            !targetObjectID.isEmpty && (targetState == .available || targetState == .archived)
        }

        static func == (lhs: Self, rhs: Self) -> Bool {
            lhs.id.utf8.elementsEqual(rhs.id.utf8)
                && lhs.targetObjectID.utf8.elementsEqual(rhs.targetObjectID.utf8)
                && lhs.title == rhs.title && lhs.targetState == rhs.targetState
        }
    }

    let tasks: [TaskItem]
    let attachments: [AttachmentItem]
    let links: [LinkItem]

    init(blocks: [BlockInformation], linkLabel: (BlockLink) -> LinkLabel? = { _ in nil },
         fileName: (String) -> String?) {
        var tasks: [TaskItem] = []
        var attachments: [AttachmentItem] = []
        var links: [LinkItem] = []
        for block in blocks {
            switch block.content {
            case .text(let text) where text.contentType == .checkbox:
                tasks.append(.init(id: block.id, text: text.text, isChecked: text.checked))
            case .file(let file):
                let target = file.metadata.targetObjectId
                // Empty/uploading blocks remain navigable in the original
                // editor, but never resolve an empty or uncommitted file target.
                let name = file.state == .done && !target.isEmpty ? fileName(target) : nil
                attachments.append(.init(id: block.id, targetObjectID: target, name: name,
                    contentType: file.contentType, state: file.state))
            case .link(let link):
                let label = link.targetBlockID.isEmpty ? nil : linkLabel(link)
                let state: LinkItem.TargetState
                if link.targetBlockID.isEmpty { state = .empty }
                else if let label {
                    state = label.deleted ? .deleted : (label.archived ? .archived : .available)
                } else { state = .unavailable }
                links.append(.init(id: block.id, targetObjectID: link.targetBlockID,
                    title: label?.title, targetState: state))
            default:
                break
            }
        }
        self.tasks = tasks
        self.attachments = attachments
        self.links = links
    }
}
