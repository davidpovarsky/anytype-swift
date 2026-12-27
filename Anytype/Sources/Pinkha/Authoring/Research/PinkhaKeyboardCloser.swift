import UIKit

/// Closes the on-screen keyboard and reports when UIKit has really finished.
/// Locking or closing a sheet while its keyboard is still moving can deadlock
/// SwiftUI's renderer with Core Animation; see docs/FORK_DECISIONS.md.
@MainActor
final class PinkhaKeyboardCloser: NSObject {
    private let resign: @MainActor () -> Void
    private let limit: Duration
    private var isKeyboardUp = false
    private var waiting: CheckedContinuation<Bool, Never>?

    /// `limit` is not a delay. It only stops a save from waiting forever if
    /// UIKit never reports the end, and is not reached in the usual path.
    init(center: NotificationCenter = .default, limit: Duration = .seconds(5),
         resign: @escaping @MainActor () -> Void = { UIApplication.shared.hideKeyboard() }) {
        self.resign = resign
        self.limit = limit
        super.init()
        center.addObserver(self, selector: #selector(willShow), name: UIResponder.keyboardWillShowNotification, object: nil)
        center.addObserver(self, selector: #selector(didHide), name: UIResponder.keyboardDidHideNotification, object: nil)
        center.addObserver(self, selector: #selector(didBeginEditing), name: UITextView.textDidBeginEditingNotification, object: nil)
    }

    /// True once no keyboard is on screen. False if the user went back to
    /// typing or the task was cancelled, so nothing should be saved.
    func close() async -> Bool {
        resign()
        // Hardware keyboard, or no field was being edited: nothing will move.
        guard isKeyboardUp else { return !Task.isCancelled }
        let timeout = Task { [weak self, limit] in
            guard (try? await Task.sleep(for: limit)) != nil else { return }
            self?.finish(true)
        }
        defer { timeout.cancel() }
        let closed = await withTaskCancellationHandler {
            await withCheckedContinuation { continuation in
                waiting = continuation
                if Task.isCancelled { finish(false) }
            }
        } onCancel: {
            Task { @MainActor [weak self] in self?.finish(false) }
        }
        return closed && !Task.isCancelled
    }

    private func finish(_ closed: Bool) {
        waiting?.resume(returning: closed)
        waiting = nil
    }

    @objc private func willShow(_ notification: Notification) {
        // Another app's keyboard in Split View is not ours to wait for.
        guard notification.userInfo?[UIResponder.keyboardIsLocalUserInfoKey] as? Bool != false else { return }
        isKeyboardUp = true
    }

    @objc private func didHide() {
        isKeyboardUp = false
        finish(true)
    }

    @objc private func didBeginEditing() { finish(false) }
}
