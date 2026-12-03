import UIKit
import Services
import AnytypeCore
import Combine

enum CursorModeAccessoryViewAction {
    /// Slash button pressed
    case slashMenu
    /// Done button pressed
    case keyboardDismiss
    /// Show bottom sheet style menu
    case showStyleMenu
    /// Show mention menu
    case mention
    /// Enter editing mode
    case editingMode
    /// Show undo / redo mode
    case undoRedo
    /// Delete the current block
    case deleteBlock
    /// Indent left (outdent - move outside parent)
    case indentLeft
    /// Indent right (indent - move inside previous sibling)
    case indentRight
}


@MainActor
final class CursorModeAccessoryViewModel {
    private let hostInteraction: EditorHostInteraction?

    init(hostInteraction: EditorHostInteraction? = nil) { self.hostInteraction = hostInteraction }
    @Published var items = [CursorModeAccessoryView.Item]()
    
    var onActionHandler: ((CursorModeAccessoryViewAction) -> Void)?
    
    func update(with configuration: TextViewAccessoryConfiguration) {
        var actions: [CursorModeAccessoryView.Item]
        if configuration.contentType == .text(.title) || configuration.contentType == .text(.description) {
            actions = [.style]
        } else {
            switch configuration.usecase {
            case .editor:
                actions = [.slash, .style, .actions, .mention, .undoRedo, .deleteBlock, .indentRight, .indentLeft]
            case .simpleTable:
                actions = [.style, .actions, .mention, .undoRedo]
            }
        }

        self.items = actions.filter { hostInteraction?.permits($0.action.hostToolbarCommand) ?? true }
    }
    
    func handle(_ action: CursorModeAccessoryViewAction) {
        guard hostInteraction?.permits(action.hostToolbarCommand) ?? true else { return }
        onActionHandler?(action)
    }
}

extension CursorModeAccessoryViewAction {
    var hostToolbarCommand: AnyManagedOriginalEditorToolbarCommand? {
        switch self {
        case .slashMenu: return .insertBlock
        case .showStyleMenu: return .textStyle
        case .editingMode: return .blockSelection
        case .mention: return .mention
        case .undoRedo: return .undoRedo
        case .deleteBlock: return .deleteBlock
        case .indentLeft: return .outdent
        case .indentRight: return .indent
        case .keyboardDismiss: return nil
        }
    }
}
