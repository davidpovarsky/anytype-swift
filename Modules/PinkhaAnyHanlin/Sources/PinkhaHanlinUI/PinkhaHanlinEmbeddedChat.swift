#if canImport(UIKit)
import SwiftUI
import UIKit
import HanlinHostContracts

/// Owns UIKit containment around the SAME original chat presentation/controller.
/// The caller retains its original canonical host/session and supplies a live
/// Inspector/document scope validator. No model, conversation or store is made.
@MainActor
public final class PinkhaHanlinEmbeddedChatController: UIViewController {
    public let chat: PinkhaHanlinChatController
    public let scopeID: UUID
    private var tornDown = false
    private var drainTask: Task<Void, Never>?

    public init(presentation: PinkhaHanlinChatPresentation, scopeID: UUID,
                validateScope: @escaping @MainActor () throws -> Void,
                requestClose: @escaping @MainActor () -> Void) throws {
        self.chat = PinkhaHanlinChatController(presentation: presentation)
        self.scopeID = scopeID
        super.init(nibName: nil, bundle: nil)
        do {
            try presentation.prepareEmbeddedMount(controller: chat, parent: self,
                scopeID: scopeID, validateScope: validateScope, requestClose: requestClose)
        } catch {
            presentation.invalidate()
            throw error
        }
    }

    @available(*, unavailable)
    public required init?(coder: NSCoder) { nil }

    public override func viewDidLoad() {
        super.viewDidLoad()
        guard !tornDown else { return }
        view.backgroundColor = .clear
        addChild(chat)
        chat.view.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(chat.view)
        NSLayoutConstraint.activate([
            chat.view.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            chat.view.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            chat.view.topAnchor.constraint(equalTo: view.topAnchor),
            chat.view.bottomAnchor.constraint(equalTo: view.bottomAnchor)
        ])
        chat.didMove(toParent: self)
    }

    public override func willMove(toParent parent: UIViewController?) {
        if parent == nil, self.parent != nil { revoke() }
        super.willMove(toParent: parent)
    }

    /// Called synchronously when the original Inspector retires this scope.
    /// Revoke first; the original presentation owns and joins all native effects.
    public func revoke() {
        guard !tornDown else { return }
        tornDown = true
        chat.presentation.ownerWillDisappear()
        if chat.parent === self {
            chat.willMove(toParent: nil)
            chat.viewIfLoaded?.removeFromSuperview()
            chat.removeFromParent()
        }
        chat.presentation.embeddedChildDidDetach(chat)
        let presentation = chat.presentation
        drainTask = Task { await presentation.revokeAndDrain() }
    }

    public func revokeAndDrain() async {
        revoke()
        await drainTask?.value
    }

    public func revokeAndDrainForHandoff() async throws {
        revoke()
        await drainTask?.value
        try await chat.presentation.revokeAndDrainForHandoff()
    }

    /// Call only from the containing original Sheet's actual onDismiss (or its
    /// real UIKit dismissal completion), never from tab/source retirement.
    /// The original native return handoff still validates its exact target.
    public func containingSurfaceDidDismiss() {
        chat.presentation.embeddedSurfaceDidDismiss(chat)
    }
}

/// SwiftUI retains the supplied original owner; recomposition must pass the same
/// controller for this scope. A new scope needs a newly authorized original host.
@MainActor
public struct PinkhaHanlinEmbeddedChat: UIViewControllerRepresentable {
    public let controller: PinkhaHanlinEmbeddedChatController

    public init(controller: PinkhaHanlinEmbeddedChatController) {
        self.controller = controller
    }

    public func makeUIViewController(context: Context) -> PinkhaHanlinEmbeddedChatController { controller }
    public func updateUIViewController(_ uiViewController: PinkhaHanlinEmbeddedChatController, context: Context) {
        // SwiftUI identity changes require a new host scope, never rebinding an
        // existing live native session to a different controller or selection.
        if uiViewController !== controller { uiViewController.revoke() }
    }
    public static func dismantleUIViewController(_ uiViewController: PinkhaHanlinEmbeddedChatController,
                                                coordinator: ()) {
        uiViewController.revoke()
    }
}
#endif
