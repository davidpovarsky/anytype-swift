#if canImport(UIKit)
import AI_Hanlin
import SwiftUI
import UIKit
import HanlinChatUI
import HanlinScriptUI
import HanlinPresentationKit
import HanlinExternalBridgeUI

/// Pinkha owns the navigation and authority affordances. The mounted SDK
/// conversation owns its toolbar, model picker, transcript, tools and composer.
public struct PinkhaHanlinChatView: View {
    let presentation: PinkhaHanlinChatPresentation

    public init(presentation: PinkhaHanlinChatPresentation) { self.presentation = presentation }

    public var body: some View {
        VStack(spacing: 0) {
            if presentation.hasActiveLocalRun {
                HanlinLocalActivityStrip(isActive: true, activityLabel: Text(PinkhaHanlinStrings.thinking))
            }
            NavigationStack {
                VStack(spacing: 0) {
                    if let error = presentation.errorMessage {
                        HanlinChatErrorBanner(errorMessage: error)
                    }
                    if let conversation = presentation.conversation {
                        HanlinConversationView(hostedConversation: conversation)
                    } else if presentation.errorMessage != nil {
                        ContentUnavailableView {
                            Label(PinkhaHanlinStrings.openFailed, systemImage: "bubble.left")
                        } actions: {
                            Button(PinkhaHanlinStrings.retryCatalog, action: presentation.mountConversation)
                        }
                    } else {
                        ProgressView()
                    }
                }
                .navigationTitle(PinkhaHanlinStrings.title)
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button(PinkhaHanlinStrings.close, systemImage: "xmark", action: presentation.invalidate)
                            .accessibilityIdentifier("pinkha.hanlin.close")
                    }
                    if presentation.hasSource {
                        ToolbarItemGroup(placement: .primaryAction) {
                            Button(presentation.readAllowed ? PinkhaHanlinStrings.contextShared : presentation.contextLabel,
                                   systemImage: presentation.readAllowed ? "checkmark.shield" : "doc.badge.plus",
                                   action: presentation.requestContextReadConsent)
                                .disabled(presentation.hasActiveLocalRun || presentation.readAllowed || presentation.requestingRead)
                                .accessibilityIdentifier("pinkha.hanlin.share-context")
                            Button(PinkhaHanlinStrings.returnToSource, systemImage: "arrow.uturn.backward",
                                   action: presentation.returnToSource)
                                .disabled(presentation.isReturningToSource)
                                .accessibilityIdentifier("pinkha.hanlin.return-to-source")
                        }
                    }
                }
            }
        }
        .accessibilityIdentifier("pinkha.hanlin.chat")
        .environment(\.locale, Locale(identifier: presentation.session.context.localeIdentifier))
    }
}

@MainActor
public final class PinkhaHanlinChatController: UIHostingController<PinkhaHanlinChatView>, UIAdaptivePresentationControllerDelegate {
    public let presentation: PinkhaHanlinChatPresentation

    public init(presentation: PinkhaHanlinChatPresentation) {
        self.presentation = presentation
        super.init(rootView: PinkhaHanlinChatView(presentation: presentation))
        modalPresentationStyle = .pageSheet
    }

    @available(*, unavailable)
    public required init?(coder: NSCoder) { return nil }

    /// Tests real modal presentation or the exact registered containment.
    public var hasValidNativeMount: Bool { (try? presentation.validateNativeMount(self)) != nil }

    public func revoke() { presentation.invalidate() }
    public func drain() async { await presentation.revokeAndDrain() }

    public override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        presentationController?.delegate = self
        presentation.didMount(self)
    }

    public override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        if isBeingDismissed || isMovingFromParent || !hasValidNativeMount {
            presentation.ownerWillDisappear()
        }
    }

    public override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        if isBeingDismissed || !hasValidNativeMount {
            presentation.observedInvalidation("presentationRemoved")
            presentation.invalidate()
        }
    }

    public func presentationControllerDidDismiss(_ presentationController: UIPresentationController) {
        presentation.observedInvalidation("interactivePresentationDismissal")
        presentation.invalidate()
    }
}

#endif

