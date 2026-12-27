import AppIntents
import Foundation

/// Siri and Shortcuts use the foreground editor's live catalog, never a separate host.
struct KtavimActionIntent: AppIntent {
    static let title: LocalizedStringResource = "פעולה בכתבים"
    static let openAppWhenRun = true
    static let authenticationPolicy: IntentAuthenticationPolicy = .requiresAuthentication

    @Parameter(title: "פעולה", default: "anytype_read_context_text")
    var action: String

    @Parameter(title: "פרמטרים", default: "{}")
    var arguments: String

    func perform() async throws -> some IntentResult & ReturnsValue<String> {
        let value = try await PinkhaHanlinBridgeWindowOwner.runIntent(alias: action, arguments: arguments)
        return .result(value: value)
    }
}

struct KtavimShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(intent: KtavimActionIntent(), phrases: ["קריאת המסמך ב־\(.applicationName)"],
                    shortTitle: "קריאת המסמך", systemImageName: "doc.text")
    }
}
