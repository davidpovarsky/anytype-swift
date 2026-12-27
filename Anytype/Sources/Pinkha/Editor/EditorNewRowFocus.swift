import Combine
import UIKit

/// Notices that the caret began somewhere else, on the page or in any table. A table has a caret
/// owner of its own, so it does not hear about the rest of the page in another way.
@MainActor
final class EditorCaretMoveWatch {
    private(set) var didMove = false
    private var observer: AnyCancellable?

    init(from textView: UITextView? = nil, onMove: (@MainActor () -> Void)? = nil) {
        observer = NotificationCenter.default
            .publisher(for: UITextView.textDidBeginEditingNotification)
            .sink { [weak self, weak textView] notification in
                let began = notification.object as? UITextView
                MainActor.assumeIsolated {
                    guard let self, !self.didMove, textView == nil || began !== textView else { return }
                    self.didMove = true
                    onMove?()
                }
            }
    }
}

extension EditorCursorManager {
    /// Asks for the caret in a row that `create` is about to add. The row can be on the screen before
    /// `create` returns, so the request has to be waiting for it already. It is given up when the
    /// person starts to write elsewhere first.
    func focusNewRow(_ blockId: String, create: @MainActor () async throws -> Void) async throws {
        let focus = BlockFocus(id: blockId, position: .beginning)
        blockFocus = focus
        newRowCaretWatch = EditorCaretMoveWatch { [weak self] in self?.giveUp(focus) }
        do {
            try await create()
        } catch {
            giveUp(focus)
            throw error
        }
    }

    /// A row that already took the request compares it with the current one, so a new one stops it there too.
    private func giveUp(_ focus: BlockFocus) {
        guard focusRequestId == focus.requestId else { return }
        blockFocus = nil
        registerFocusRequest()
    }
}
