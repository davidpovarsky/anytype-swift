#if canImport(UIKit)
import AI_Hanlin
import Foundation
import HanlinHostContracts
import SwiftUI

/// One original application-scoped catalog, shared by both native engines.
/// It holds model/provider settings, not an account's documents, permissions,
/// conversation session or native receipts. Account switching drains those
/// existing native owners; it does not relabel this catalog as another account.
@MainActor
final class PinkhaHanlinApplicationCatalog {
    static let shared = PinkhaHanlinApplicationCatalog()
    private var installed: HanlinApplicationContext?

    private init() {}

    func context() throws -> HanlinApplicationContext {
        if let installed { return installed }
        guard let app = Bundle.main.bundleIdentifier, !app.isEmpty else {
            throw HanlinHostError.invalidArguments
        }
        let configuration = HanlinApplicationConfiguration(
            appIdentifier: app,
            accountIdentifier: "application-catalog",
            workspaceIdentifier: "shared-models-and-providers",
            storage: .applicationSupport,
            credentials: .init(service: app + ".hanlin.catalog.providers",
                               synchronizable: false, accessibility: .afterFirstUnlock),
            runtime: .applicationSupport(appIdentifier: app),
            systemIntegrations: .init(),
            embeddedHost: true,
            hostServices: { _, _ in
                // Only openHostedConversation issues an editor-specific lease.
                // No other route can borrow the currently visible account.
                throw HanlinHostError.staleContext
            })
        let context = try HanlinApplicationContext(configuration: configuration)
        installed = context
        return context
    }
}

/// Failure state in the host's typography. This module cannot import the app target's EmptyStateView,
/// so it repeats its layout: centred message, 12 pt gap, small bordered button.
struct PinkhaHanlinRetryState: View {
    let message: String
    let appearance: PinkhaHanlinAppearance
    var retryIdentifier: String = "pinkha.hanlin.retry"
    let retry: () -> Void

    var body: some View {
        VStack(spacing: 12) {
            appearance.label(message, .body)
                .multilineTextAlignment(.center)
            Button(action: retry) {
                appearance.label(PinkhaHanlinStrings.retryCatalog, .caption)
                    .padding(.horizontal, 12)
                    .frame(height: 36)
                    .overlay(RoundedRectangle(cornerRadius: 8, style: .continuous)
                        .strokeBorder(appearance.secondary, lineWidth: 1))
                    .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier(retryIdentifier)
        }
        .padding(.horizontal, 20)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

/// The two original catalog destinations exposed in the host's Settings.
/// These panels never borrow an editor session or external connection grant.
public enum PinkhaHanlinCatalogSettingsPanel: String, CaseIterable, Identifiable, Sendable {
    case models, providers

    public var id: String { rawValue }

    public var title: String {
        switch self {
        case .models: PinkhaHanlinStrings.manageModels
        case .providers: PinkhaHanlinStrings.manageProviders
        }
    }
}

/// Reuses Hanlin's original model/provider UI and the same application catalog
/// used by the live chat picker. The original provider UI owns secure key entry.
@MainActor
public struct PinkhaHanlinCatalogSettingsView: View {
    private let panel: PinkhaHanlinCatalogSettingsPanel
    private let appearance: PinkhaHanlinAppearance
    @Environment(\.dismiss) private var dismiss
    @State private var catalog: HanlinApplicationContext?
    @State private var loadFailed = false

    public init(panel: PinkhaHanlinCatalogSettingsPanel, appearance: PinkhaHanlinAppearance? = nil) {
        self.init(panel: panel, catalog: nil, appearance: appearance)
    }

    init(panel: PinkhaHanlinCatalogSettingsPanel, catalog: HanlinApplicationContext?,
         appearance: PinkhaHanlinAppearance? = nil) {
        self.panel = panel
        self.appearance = appearance ?? .system
        _catalog = State(initialValue: catalog)
    }

    public var body: some View {
        Group {
            if let catalog {
                if panel == .models {
                    // ModelsView owns both its NavigationStack and its original
                    // sheet Done button. No additional host header is needed.
                    HanlinApplicationPanelView(context: catalog, panel: .models,
                                               isPresentedInSheet: true)
                } else {
                    NavigationStack {
                        HanlinApplicationPanelView(context: catalog, panel: .providers)
                            .toolbar {
                                ToolbarItem(placement: .cancellationAction) {
                                    closeButton
                                }
                            }
                    }
                }
            } else {
                NavigationStack {
                    Group {
                        if loadFailed {
                            PinkhaHanlinRetryState(message: PinkhaHanlinStrings.configurationFailed,
                                                   appearance: appearance,
                                                   retryIdentifier: "pinkha.hanlin.settings.retry",
                                                   retry: loadCatalog)
                        } else {
                            ProgressView()
                        }
                    }
                    .navigationTitle(panel.title)
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            closeButton
                        }
                    }
                }
            }
        }
        .accessibilityIdentifier("pinkha.hanlin.settings." + panel.rawValue + ".screen")
        .task { loadCatalog() }
    }

    private var closeButton: some View {
        Button(PinkhaHanlinStrings.close) { dismiss() }
            .accessibilityIdentifier("pinkha.hanlin.settings.close")
    }

    private func loadCatalog() {
        guard catalog == nil else { return }
        do {
            catalog = try PinkhaHanlinApplicationCatalog.shared.context()
            loadFailed = false
        } catch {
            // Provider errors can contain configuration details. Keep the
            // original localized failure copy and never expose them here.
            loadFailed = true
        }
    }
}
#endif

