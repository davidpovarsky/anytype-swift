import UIKit
import SwiftUI
import PinkhaHanlinUI

@MainActor
enum PinkhaMiniAppsEntry {
    static func windowHeader(_ title: String, _ back: Bool, _ close: @escaping () -> Void) -> AnyView {
        AnyView(NavigationHeader {
            Button(action: close) {
                Image(asset: back ? .X24.back : .X24.close)
                    .renderingMode(.template)
                    .foregroundStyle(Color.Control.primary)
                    .frame(width: 44, height: 44)
            }
            .glassEffectInteractiveIOS26(in: Circle())
            .accessibilityLabel(back ? Loc.back : PinkhaMiniAppsStrings.close)
            .accessibilityIdentifier("miniapps-picker-dismiss")
        } titleContent: {
            NavigationHeaderTitle(title: title)
        } rightContent: {
            EmptyView()
        }
        // The sheet draws the system grabber over its content; this is its height.
        .padding(.top, 12))
    }

    static func appSearch(_ query: Binding<String>) -> AnyView {
        AnyView(SearchBar(text: query, focused: false,
                          textFieldAccessibilityIdentifier: "miniapps-picker-search"))
    }

    static func button(action: @escaping () -> Void) -> UIButton {
        var configuration = UIButton.Configuration.glassIOS26()
        configuration.image = UIImage(systemName: PinkhaMiniAppsStrings.symbol)
        // The symbol is wider than the 24pt icons beside it; at the default size it looks heavier.
        configuration.preferredSymbolConfigurationForImage = .init(pointSize: 15)
        configuration.baseForegroundColor = .Control.primary
        let button = UIButton(configuration: configuration)
        button.accessibilityLabel = PinkhaMiniAppsStrings.title
        button.accessibilityIdentifier = "pinkha.miniapps.open"
        #if DEBUG
        if ProcessInfo.processInfo.environment["PINKHA_UI27_ROUTE_OBSERVATION"] == "1" {
            button.accessibilityValue = "pid:\(ProcessInfo.processInfo.processIdentifier)"
        }
        #endif
        button.addAction(UIAction { _ in action() }, for: .touchUpInside)
        button.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([
            button.widthAnchor.constraint(equalToConstant: 44),
            button.heightAnchor.constraint(equalToConstant: 44)
        ])
        return button
    }

    static func selectionAction(textView: UITextView, range: NSRange) -> UIAction? {
        var responder: UIResponder? = textView
        while let current = responder {
            if let editor = current as? EditorPageController {
                guard let selection = PinkhaMiniAppsTextSelection(
                    textView: textView, range: range, editor: editor) else { return nil }
                return UIAction(title: PinkhaMiniAppsStrings.title,
                    image: UIImage(systemName: PinkhaMiniAppsStrings.symbol),
                    identifier: .init("pinkha.miniapps.selection")) { [weak editor] _ in
                    guard let editor else { return }
                    PinkhaMiniAppsCoordinator.shared.present(editor: editor, selection: selection)
                }
            }
            responder = current.next
        }
        return nil
    }
}

@MainActor
struct PinkhaMiniAppsSettingsRow: View {
    @State private var showsCatalog = false

    var body: some View {
        SettingsSectionItemView(
            name: PinkhaMiniAppsStrings.title,
            imageAsset: .system(name: PinkhaMiniAppsStrings.symbol),
            onTap: { showsCatalog = true }
        )
        .accessibilityIdentifier("pinkha.miniapps.settings")
        .fullScreenCover(isPresented: $showsCatalog) {
            PinkhaMiniAppsPresentation.catalog(appearance: .anytype)
        }
    }
}
