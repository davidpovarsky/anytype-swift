import UIKit
import Social
import SwiftUI
import UniformTypeIdentifiers
import MobileCoreServices
import SharedContentManager
import DeepLinks
import AnytypeCore
import AppTarget
import LayoutKit
import Intents

class ShareViewController: UIViewController {

    private let sharedContentManager = SharingDI.shared.sharedContentManager()
    private var importTask: Task<Void, Never>?
    #if DEBUG || RELEASE_NIGHTLY
        private let deepLinkParser = DeepLinkDI.shared.parser(targetType: .debug)
    #elseif RELEASE_ANYTYPE
        private let deepLinkParser = DeepLinkDI.shared.parser(targetType: .releaseAnytype)
    #endif
    
    override func viewDidLoad() {
        super.viewDidLoad()
        
        let activity = UIActivityIndicatorView(style: .large)
        activity.color = .label
        activity.startAnimating()
        view.addSubview(activity) {
            $0.center(in: view)
        }
        
        view.backgroundColor = .systemBackground
    }
    
    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        
        // viewDidAppear may be repeated while the host presents its keyboard.
        // One invocation owns the entire original share handoff.
        guard importTask == nil else { return }
        guard let extensionItems = extensionContext?.inputItems as? [NSExtensionItem],
              !extensionItems.isEmpty else {
            extensionContext?.cancelRequest(withError: CocoaError(.fileReadCorruptFile))
            return
        }
        importTask = Task { [weak self] in
            guard let self else { return }
            do {
                // Preserve the original Telegram keyboard/layout workaround.
                try await Task.sleep(for: .milliseconds(300))
                view.endEditing(true)
                try await storeSharedItems(extensionItems: extensionItems)
            } catch {
                // Do not dismiss an incomplete import as a successful share.
                extensionContext?.cancelRequest(withError: error)
            }
        }
    }

    private func storeSharedItems(extensionItems: [NSExtensionItem]) async throws {
        let sharedItems = try await sharedContentManager.importAndSaveItems(
            items: SafeSendable(value: extensionItems),
            suggestedConversationId: extractConversationIdFromIntent()
        )
        if !sharedItems.items.isEmpty {
            openMainApp()
        }
        extensionContext?.completeRequest(returningItems: nil, completionHandler: nil)
    }

    private func extractConversationIdFromIntent() -> String? {
        guard let intent = extensionContext?.intent as? INSendMessageIntent else { return nil }
        return intent.conversationIdentifier
    }
    
    private func openMainApp() {
        guard let url = deepLinkParser.createUrl(deepLink: .showSharingExtension, scheme: .buildSpecific) else { return }
        openURL(url)
    }
    
    private func openURL(_ url: URL) {
        var responder: UIResponder? = self
        while responder != nil {
            if let application = responder as? UIApplication {
                application.open(url)
                return
            }
            responder = responder?.next
        }
    }
}
