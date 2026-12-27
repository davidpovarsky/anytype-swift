#if canImport(UIKit)
import Foundation
import SwiftUI
import UIKit
import AI_Hanlin
import HanlinMiniAppsBridge
import HanlinMiniAppsPicker

/// One source-ownership key shared by both adapters. Existing bridge requests
/// without this key were issued by the original Heart-only application.
public enum PinkhaMiniAppsEngineScope: String, Sendable {
    case heart, any
    public static let metadataKey = "pinkha.engine"
    public func matches(_ source: MiniAppSourceContext) -> Bool {
        guard let engine = source.metadata[Self.metadataKey] else { return self == .heart }
        return engine == rawValue
    }
}

/// Engine adapters own source capture, authorization, native writes and ACK.
/// This shared presentation owns only the common picker and result sheet.
@MainActor
public enum PinkhaMiniAppsPresentation {
    public typealias Header = (String, Bool, @escaping () -> Void) -> AnyView
    public typealias SearchField = (Binding<String>) -> AnyView

    public static func makePicker(store: MiniAppBridgeStore, source: MiniAppSourceContext,
                                  inputs: [MiniAppContent], operation: MiniAppOperation,
                                  header: Header? = nil, searchField: SearchField? = nil,
                                  authorize: @escaping () throws -> Void = {},
                                  onOpen: @escaping (UUID?) -> Bool) -> UIViewController {
        PinkhaMiniAppsHostNames.install()
        let controller = UIHostingController(rootView: AnyView(EmptyView()))
        let chrome = MiniAppPickerChrome(header: header ?? nativeHeader, searchField: searchField ?? nativeSearch)
        let picker = MiniAppPicker(store: store, source: source, inputs: inputs,
            operation: operation, chrome: chrome,
            closeHost: { [weak controller] completed in
                controller?.dismiss(animated: true, completion: completed)
            }, authorize: { [weak controller] in
                guard let controller, controller.viewIfLoaded?.window != nil, !controller.isBeingDismissed else {
                    throw CancellationError()
                }
                try authorize()
            }, embeddedCatalog: {
                _ = try PinkhaHanlinApplicationCatalog.shared.context()
                let items = try await HanlinExternalMiniAppView.embeddedCatalog()
                return PinkhaMiniAppsHostNames.pickerCatalog(items)
            },
            onManagePackages: { _ = onOpen(nil) },
            onInvoke: { onOpen($0) })
        controller.rootView = AnyView(picker)
        configureWindow(controller)
        return controller
    }

    public static func catalog(appearance: PinkhaHanlinAppearance? = nil) -> some View {
        PinkhaMiniAppsCatalogPresentation(appearance: appearance ?? .system, host: PinkhaMiniAppsHostNames.catalogHost)
    }

    public static func makeDestination(requestID: UUID?, store: MiniAppBridgeStore,
                                       appearance: PinkhaHanlinAppearance? = nil,
                                       onReturned: @escaping () -> Void) -> UIViewController {
        PinkhaMiniAppsHostNames.install()
        let controller = UIHostingController(rootView: AnyView(EmptyView()))
        if let requestID {
            let destination = HanlinExternalMiniAppView(requestID: requestID, store: store,
                onReturn: { [weak controller] _ in
                    guard let controller, controller.presentingViewController != nil else { return }
                    await withCheckedContinuation { continuation in
                        controller.dismiss(animated: true) {
                            onReturned()
                            continuation.resume()
                        }
                    }
                }, onClose: { [weak controller] in
                    controller?.dismiss(animated: true, completion: onReturned)
                })
            controller.rootView = AnyView(destination)
            controller.isModalInPresentation = true
            configureWindow(controller)
        } else {
            controller.modalPresentationStyle = .fullScreen
            // Manage must include packages that are no longer listed for this app.
            controller.rootView = AnyView(PinkhaMiniAppsCatalogPresentation(
                appearance: appearance ?? .system, host: nil, onDismiss: { [weak controller] in
                    controller?.dismiss(animated: true)
                }))
        }
        return controller
    }

    public static func makeResult(result: MiniAppResult, store: MiniAppBridgeStore,
                                  title: String, attachmentTitle: String, closeTitle: String, header: Header? = nil,
                                  appearance: PinkhaHanlinAppearance? = nil,
                                  onClosed: @escaping () -> Void) -> UIViewController {
        let controller = PinkhaMiniAppsResultController(result: result, store: store,
            title: title, attachmentTitle: attachmentTitle, closeTitle: closeTitle,
            header: header ?? nativeHeader, appearance: appearance ?? .system, onClosed: onClosed)
        configureWindow(controller)
        controller.presentationController?.delegate = controller
        return controller
    }

    private static func configureWindow(_ controller: UIViewController) {
        controller.modalPresentationStyle = .formSheet
        controller.sheetPresentationController?.prefersGrabberVisible = true
    }

    private static func nativeHeader(_ title: String, _ back: Bool, _ close: @escaping () -> Void) -> AnyView {
        AnyView(HStack {
            Button(action: close) {
                Image(systemName: back ? "chevron.backward" : "xmark")
                    .frame(width: 44, height: 44)
            }
            .accessibilityLabel(back ? PinkhaMiniAppsHostStrings.back : PinkhaMiniAppsHostStrings.closeAction)
            .accessibilityIdentifier("miniapps-picker-dismiss")
            Spacer()
            Text(title).font(.headline)
            Spacer()
            Color.clear.frame(width: 44, height: 44).accessibilityHidden(true)
        }.padding(.horizontal, 16))
    }

    private static func nativeSearch(_ query: Binding<String>) -> AnyView {
        AnyView(TextField(PinkhaMiniAppsHostStrings.search, text: query)
            .textFieldStyle(.roundedBorder)
            .padding(.horizontal, 16).padding(.vertical, 8)
            .accessibilityIdentifier("miniapps-picker-search"))
    }
}

@MainActor
private struct PinkhaMiniAppsCatalogPresentation: View {
    @Environment(\.dismiss) private var dismiss
    @State private var content: AnyView?
    @State private var loadFailed = false
    let appearance: PinkhaHanlinAppearance
    let host: MiniAppCatalogHost?
    var onDismiss: (() -> Void)?

    var body: some View {
        Group {
            if let content {
                content
            } else {
                NavigationStack {
                    Group {
                        if loadFailed {
                            PinkhaHanlinRetryState(message: PinkhaHanlinStrings.configurationFailed,
                                                   appearance: appearance, retry: load)
                        } else {
                            ProgressView()
                        }
                    }
                    .toolbar {
                        ToolbarItem(placement: .confirmationAction) {
                            Button(HanlinExternalMiniAppView.embeddedDoneTitle, action: close)
                        }
                    }
                }
            }
        }
        .task { if content == nil { load() } }
    }

    private func close() {
        if let onDismiss { onDismiss() }
        else { dismiss() }
    }

    private func load() {
        PinkhaMiniAppsHostNames.install()
        do {
            _ = try PinkhaHanlinApplicationCatalog.shared.context()
            // Retain only the dismissal handles, not this view's content state.
            let dismissSheet = dismiss
            let dismissHost = onDismiss
            // Manage lists every package, but imports still belong to Anytype in standalone builds.
            content = HanlinExternalMiniAppView.embeddedPackageManagement(host: host,
                importHost: PinkhaMiniAppsHostNames.catalogHost) {
                if let dismissHost { dismissHost() }
                else { dismissSheet() }
            }
        } catch {
            loadFailed = true
        }
    }
}

@MainActor
private final class PinkhaMiniAppsResultController: UIHostingController<PinkhaMiniAppsResultView>, UIAdaptivePresentationControllerDelegate {
    private let onClosed: () -> Void
    private var finished = false

    init(result: MiniAppResult, store: MiniAppBridgeStore, title: String, attachmentTitle: String,
         closeTitle: String, header: @escaping PinkhaMiniAppsPresentation.Header,
         appearance: PinkhaHanlinAppearance, onClosed: @escaping () -> Void) {
        self.onClosed = onClosed
        super.init(rootView: PinkhaMiniAppsResultView(result: result, store: store, title: title,
            attachmentTitle: attachmentTitle, closeTitle: closeTitle, header: header, appearance: appearance, onDone: {}))
        rootView = PinkhaMiniAppsResultView(result: result, store: store, title: title,
            attachmentTitle: attachmentTitle, closeTitle: closeTitle, header: header, appearance: appearance) { [weak self] in
            guard let self else { return }
            dismiss(animated: true) { self.finish() }
        }
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("unavailable initializer") }

    func presentationControllerDidDismiss(_ presentationController: UIPresentationController) {
        finish()
    }

    private func finish() {
        guard !finished else { return }
        finished = true
        onClosed()
    }
}

private struct PinkhaMiniAppsResultView: View {
    let result: MiniAppResult
    let store: MiniAppBridgeStore
    let title: String
    let attachmentTitle: String
    let closeTitle: String
    let header: PinkhaMiniAppsPresentation.Header
    let appearance: PinkhaHanlinAppearance
    let onDone: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            header(title, false, onDone)
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 16) {
                if let message = result.message, !message.isEmpty {
                    appearance.label(message, .body).textSelection(.enabled)
                }
                ForEach(Array(result.items.enumerated()), id: \.offset) { _, item in
                    switch item.kind {
                    case .text, .json:
                        appearance.label(item.text ?? "", .body).textSelection(.enabled)
                    case .url:
                        if let url = item.url {
                            Link(destination: url) { appearance.label(item.name ?? url.absoluteString, .body).underline() }
                        }
                    case .file:
                        if let id = item.attachmentID, let url = try? store.attachmentURL(id: id) {
                            ShareLink(item: url) {
                                Label { appearance.label(item.name ?? attachmentTitle, .body) } icon: {
                                    Image(systemName: "doc").foregroundStyle(appearance.secondary)
                                }
                            }
                        }
                    }
                }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(16)
            }
        }
    }
}

#endif
