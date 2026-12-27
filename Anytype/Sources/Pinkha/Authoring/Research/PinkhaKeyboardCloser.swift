import UIKit

/// Closes the on-screen keyboard and reports when UIKit has really finished.
/// Locking or closing a sheet while its keyboard is still moving can deadlock
/// SwiftUI's renderer with Core Animation; see docs/FORK_DECISIONS.md.
@MainActor
final class PinkhaKeyboardCloser: NSObject {
    private let resign: @MainActor () -> Void
    private let limit: @Sendable () async throws -> Void
    /// From will-show until did-hide, so it also covers a keyboard on its way down.
    private var isKeyboardUp = false
    /// The user went back to typing. Kept even when nothing is waiting, because
    /// UIKit can report it inside `resign` or right after did-hide.
    private var editingResumed = false
    private var waiting: CheckedContinuation<Void, Never>?

    var isWaiting: Bool { waiting != nil }

    /// `limit` is not a delay. It only stops a save from waiting forever if
    /// UIKit never reports the end, and is not reached in the usual path.
    init(center: NotificationCenter = .default,
         limit: @escaping @Sendable () async throws -> Void = { try await Task.sleep(for: .seconds(5)) },
         resign: @escaping @MainActor () -> Void = { UIApplication.shared.hideKeyboard() }) {
        self.resign = resign
        self.limit = limit
        super.init()
        center.addObserver(self, selector: #selector(keyboardMoves), name: UIResponder.keyboardWillShowNotification, object: nil)
        center.addObserver(self, selector: #selector(keyboardMoves), name: UIResponder.keyboardWillHideNotification, object: nil)
        center.addObserver(self, selector: #selector(keyboardDidHide), name: UIResponder.keyboardDidHideNotification, object: nil)
        center.addObserver(self, selector: #selector(didBeginEditing), name: UITextView.textDidBeginEditingNotification, object: nil)
    }

    /// True once no keyboard is on screen. False if the user went back to
    /// typing or the task was cancelled, so nothing should be saved.
    func close() async -> Bool {
        guard waiting == nil, !Task.isCancelled else { return false }
        editingResumed = false
        resign()
        // Hardware keyboard, or no field was being edited: nothing will move.
        if isKeyboardUp, !editingResumed { await waitUntilHidden() }
        return !editingResumed && !Task.isCancelled
    }

    private func waitUntilHidden() async {
        let timeout = Task { [weak self, limit] in
            guard (try? await limit()) != nil else { return }
            // Only while this wait is still open: a limit that fires late must
            // not hide a keyboard that has come back up since.
            guard let self, !Task.isCancelled, waiting != nil else { return }
            // A lost event must not delay the next save as well.
            isKeyboardUp = false
            finish()
        }
        defer { timeout.cancel() }
        await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                waiting = continuation
                if Task.isCancelled { finish() }
            }
        } onCancel: {
            Task { @MainActor [weak self] in self?.finish() }
        }
    }

    private func finish() {
        waiting?.resume()
        waiting = nil
    }

    /// Another app's keyboard in Split View is not ours to wait for.
    private func isOurs(_ notification: Notification) -> Bool {
        notification.userInfo?[UIResponder.keyboardIsLocalUserInfoKey] as? Bool != false
    }

    @objc private func keyboardMoves(_ notification: Notification) {
        if isOurs(notification) { isKeyboardUp = true }
    }

    @objc private func keyboardDidHide(_ notification: Notification) {
        guard isOurs(notification) else { return }
        isKeyboardUp = false
        finish()
    }

    @objc private func didBeginEditing(_ notification: Notification) {
        editingResumed = true
        finish()
    }
}
