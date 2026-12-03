import UIKit

final class FullScreenSwipeNavigationController: UINavigationController {

    /// Fraction of the screen width the in-flight back swipe has covered.
    var onInteractivePopProgress: ((CGFloat) -> Void)?

    /// The swipe ended without UIKit driving a transition, so nobody else will report an outcome.
    var onInteractivePopAborted: (() -> Void)?

    override public func viewDidLoad() {
        super.viewDidLoad()
        setupFullScreenSwipe()
    }

    func setupFullScreenSwipe() {
        // UIKit owns recognition, gesture arbitration and the interactive transition.
        // Its public content recognizer follows the app's leading-to-trailing direction.
        // Earlier systems retain their original public edge gesture.
        observeInteractivePop(interactivePopGestureRecognizer)
        if #available(iOS 26.0, *) {
            observeInteractivePop(interactiveContentPopGestureRecognizer)
        }
    }

    private func observeInteractivePop(_ recognizer: UIGestureRecognizer?) {
        guard let recognizer else { return }
        // Reconfiguration must not duplicate progress/cancellation notifications.
        // Remove only our observer, preserving UIKit's target and delegate.
        recognizer.removeTarget(self, action: #selector(handleBackSwipe))
        recognizer.addTarget(self, action: #selector(handleBackSwipe))
    }

    @objc private func handleBackSwipe(_ recognizer: UIGestureRecognizer) {
        switch recognizer.state {
        case .began, .changed:
            guard let panRecognizer = recognizer as? UIPanGestureRecognizer else { return }
            let width = view.bounds.width
            guard width > 0 else { return }
            onInteractivePopProgress?(PinkhaNavigationGestureBridge.normalizedProgress(
                controller: self,
                translationX: panRecognizer.translation(in: view).x,
                containerWidth: width
            ))
        case .ended, .cancelled, .failed:
            // A live transition reports its own outcome through the transition coordinator.
            if transitionCoordinator == nil {
                onInteractivePopAborted?()
            }
        default:
            break
        }
    }

}
