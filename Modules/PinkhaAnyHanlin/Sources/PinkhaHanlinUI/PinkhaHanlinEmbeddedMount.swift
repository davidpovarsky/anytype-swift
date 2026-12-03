#if canImport(UIKit)
import UIKit
import HanlinHostContracts

/// An explicit native containment record. A scope UUID identifies this view
/// lifetime; it never replaces the canonical host's source/permission authority.
@MainActor
final class PinkhaHanlinEmbeddedMount {
    let scopeID: UUID
    private weak var parent: UIViewController?
    private weak var child: PinkhaHanlinChatController?
    private let validateScope: @MainActor () throws -> Void
    private let requestClose: @MainActor () -> Void
    private var retired = false
    private var closeRequested = false
    private var containingSurfaceDismissed = false
    private var completion: (@MainActor @Sendable () -> Void)?

    init(scopeID: UUID, parent: UIViewController, child: PinkhaHanlinChatController,
         validateScope: @escaping @MainActor () throws -> Void,
         requestClose: @escaping @MainActor () -> Void) throws {
        guard parent !== child, child.parent == nil, child.presentingViewController == nil else {
            throw HanlinHostError.staleContext
        }
        try validateScope()
        self.scopeID = scopeID
        self.parent = parent
        self.child = child
        self.validateScope = validateScope
        self.requestClose = requestClose
    }

    func validate(child expected: PinkhaHanlinChatController, scene: UIWindowScene,
                  window expectedWindow: UIWindow) throws {
        guard !retired, let parent, let child, child === expected,
              child.parent === parent, parent.children.contains(where: { $0 === child }),
              !child.isBeingDismissed, !child.isMovingFromParent,
              !parent.isBeingDismissed, !parent.isMovingFromParent,
              let parentView = parent.viewIfLoaded, let childView = child.viewIfLoaded,
              let window = parentView.window, window === expectedWindow, childView.window === window,
              window.windowScene === scene, !window.isHidden,
              parent.parent != nil || window.rootViewController === parent,
              childView.isDescendant(of: parentView),
              !parentView.isHidden, !childView.isHidden,
              parentView.alpha > 0, childView.alpha > 0,
              window.alpha > 0, !childView.bounds.isEmpty,
              childView.convert(childView.bounds, to: window).intersects(window.bounds),
              scene.activationState == .foregroundActive else { throw HanlinHostError.staleContext }
        // Hidden/removing ancestors retain their window while they cease to be
        // the current surface. An owned consent prompt may still be presented.
        var view: UIView? = childView
        var reachedWindow = false
        while let current = view {
            guard !current.isHidden, current.alpha > 0 else { throw HanlinHostError.staleContext }
            if current === window { reachedWindow = true; break }
            view = current.superview
        }
        guard reachedWindow else { throw HanlinHostError.staleContext }
        var controller: UIViewController? = child
        while let current = controller {
            guard !current.isBeingDismissed, !current.isMovingFromParent else {
                throw HanlinHostError.staleContext
            }
            if let navigation = current.parent as? UINavigationController,
               navigation.visibleViewController !== current { throw HanlinHostError.staleContext }
            if let tabs = current.parent as? UITabBarController,
               tabs.selectedViewController !== current { throw HanlinHostError.staleContext }
            controller = current.parent
        }
        try validateScope()
    }

    func retire() { retired = true }

    /// The trusted host closes the original containing surface. A return receipt
    /// completion waits for BOTH physical child detachment and the containing
    /// original Sheet's actual onDismiss callback. Detachment alone is early.
    func close(completion: (@MainActor @Sendable () -> Void)?) {
        retired = true
        if let completion { self.completion = completion }
        guard !closeRequested else { return }
        closeRequested = true
        requestClose()
    }

    func didDetach() {
        guard let child, child.parent == nil, child.viewIfLoaded?.superview == nil else { return }
        retired = true
        finishDismissalIfReady()
    }

    func containingSurfaceDidDismiss() {
        containingSurfaceDismissed = true
        finishDismissalIfReady()
    }

    private func finishDismissalIfReady() {
        guard containingSurfaceDismissed, let child,
              child.parent == nil, child.viewIfLoaded?.superview == nil else { return }
        let completion = completion
        self.completion = nil
        completion?()
    }
}
#endif
