#if os(macOS) || os(iOS)
import PaperKit
import PencilKit
import SwiftUI

@available(iOS 27, macOS 27, *)
public struct BoardPaperEditor: View {
    @ObservedObject private var session: BoardPaperSession
    @Environment(\.openURL) private var openURL
    private let adornments: [MarkupAdornment]
    private let onAdornment: (UUID) -> Void

    public init(session: BoardPaperSession, adornments: [MarkupAdornment] = [],
                onAdornment: @escaping (UUID) -> Void = { _ in }) {
        self.session = session
        self.adornments = adornments
        self.onAdornment = onAdornment
    }

    public var body: some View {
        PaperBridge(session: session, adornments: adornments + session.linkAdornments) { id in
            if let url = session.link(for: id) { openURL(url) }
            else { onAdornment(id) }
        }
            .id(ObjectIdentifier(session))
            .overlay(alignment: .bottomTrailing) {
                if !session.readOnlyIDs.isEmpty {
                    Label("\(session.readOnlyIDs.count) unavailable", systemImage: "lock")
                        .padding(6).background(.regularMaterial, in: Capsule()).padding()
                }
            }
    }
}

@available(iOS 27, macOS 27, *)
@MainActor
private struct PaperBridge {
    let session: BoardPaperSession
    let adornments: [MarkupAdornment]
    let onAdornment: (UUID) -> Void
    func makeCoordinator() -> Coordinator { Coordinator(self) }

    @MainActor
    final class Coordinator: NSObject, @preconcurrency PaperMarkupViewController.Delegate {
        // Offer only insertions accepted by BoardDocument.applying. Existing native-only
        // objects remain in their extensions; this policy does not alter Notebook PDF tools.
        private static var features: FeatureSet {
            var features = FeatureSet.latest
            features.shapes = [.rectangle, .roundedRectangle, .ellipse, .line]
            features.remove(.stickers)
            features.remove(.loupes)
            features.remove(.links)
            return features
        }
        var host: PaperBridge
        let canvas: PaperMarkupViewController
        #if os(macOS)
        let tools = MarkupToolbarViewController(supportedFeatureSet: Coordinator.features)
        #else
        let tools = PKToolPicker()
        #endif

        init(_ host: PaperBridge) {
            self.host = host
            canvas = PaperMarkupViewController(markup: host.session.markup, supportedFeatureSet: Self.features)
            super.init()
            canvas.isEditable = host.session.editable
            canvas.zoomRange = 0.1...8
            canvas.adornments = host.adornments
            canvas.delegate = self
            #if os(macOS)
            canvas.view.setAccessibilityIdentifier("itorah.board.paper")
            #else
            canvas.view.accessibilityIdentifier = "itorah.board.paper"
            #endif
        }

        func paperMarkupViewControllerDidChangeMarkup(_ controller: PaperMarkupViewController) {
            if let markup = controller.markup { host.session.update(markup) }
        }

        func paperMarkupViewControllerDidChangeSelection(_ controller: PaperMarkupViewController) {
            host.session.select(controller.selection)
        }

        func paperMarkupViewController(_ controller: PaperMarkupViewController, didTapAdornmentWithID id: UUID) {
            host.onAdornment(id)
        }

        func refresh(_ host: PaperBridge) {
            self.host = host
            if canvas.adornments != host.adornments { canvas.adornments = host.adornments }
        }

        #if os(iOS)
        func insert() {
            guard canvas.presentedViewController == nil, host.session.editable else { return }
            let edit = MarkupEditViewController(supportedFeatureSet: Self.features)
            edit.delegate = canvas
            edit.modalPresentationStyle = .popover
            edit.popoverPresentationController?.sourceItem = tools.accessoryItem
            canvas.present(edit, animated: true)
        }
        #endif
    }
}

#if os(iOS)
@available(iOS 27, *)
extension PaperBridge: UIViewControllerRepresentable {
    func makeUIViewController(context: Context) -> PaperMarkupViewController {
        let coordinator = context.coordinator
        let canvas = coordinator.canvas
        if session.editable {
            let picker = coordinator.tools
            picker.stateAutosaveName = "iTorahBoard"
            picker.accessoryItem = UIBarButtonItem(systemItem: .add, primaryAction: UIAction { [weak coordinator] _ in
                coordinator?.insert()
            })
            picker.addObserver(canvas)
            picker.setVisible(true, forFirstResponder: canvas)
            canvas.view.pencilKitResponderState.activeToolPicker = picker
            canvas.view.pencilKitResponderState.toolPickerVisibility = .visible
            Task { @MainActor [weak canvas] in
                guard let canvas, canvas.view.window != nil else { return }
                canvas.becomeFirstResponder()
            }
        }
        return canvas
    }

    func updateUIViewController(_ controller: PaperMarkupViewController, context: Context) {
        context.coordinator.refresh(self)
    }

    static func dismantleUIViewController(_ controller: PaperMarkupViewController, coordinator: Coordinator) {
        coordinator.tools.setVisible(false, forFirstResponder: controller)
        coordinator.tools.removeObserver(controller)
        controller.delegate = nil
    }
}
#else
@available(macOS 27, *)
extension PaperBridge: NSViewControllerRepresentable {
    func makeNSViewController(context: Context) -> NSViewController {
        let coordinator = context.coordinator
        let parent = NSViewController()
        let stack = NSStackView()
        stack.orientation = .vertical
        stack.alignment = .width
        parent.view = stack
        if session.editable {
            coordinator.tools.delegate = coordinator.canvas
            parent.addChild(coordinator.tools)
            stack.addArrangedSubview(coordinator.tools.view)
        }
        parent.addChild(coordinator.canvas)
        stack.addArrangedSubview(coordinator.canvas.view)
        return parent
    }

    func updateNSViewController(_ controller: NSViewController, context: Context) {
        context.coordinator.refresh(self)
    }
}
#endif
#endif
