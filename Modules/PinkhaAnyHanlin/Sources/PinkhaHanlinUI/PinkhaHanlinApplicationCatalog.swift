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
            hostServices: { _, _ in
                // This context supplies only original catalog panels/picker.
                // A full-app conversation must never acquire native host authority
                // by borrowing the currently visible account or presentation.
                throw HanlinHostError.staleContext
            })
        let context = try HanlinApplicationContext(configuration: configuration)
        installed = context
        return context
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
    @Environment(\.dismiss) private var dismiss
    @State private var catalog: HanlinApplicationContext?
    @State private var loadFailed = false

    public init(panel: PinkhaHanlinCatalogSettingsPanel) {
        self.init(panel: panel, catalog: nil)
    }

    init(panel: PinkhaHanlinCatalogSettingsPanel, catalog: HanlinApplicationContext?) {
        self.panel = panel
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
                    VStack(spacing: 16) {
                        if loadFailed {
                            Text(PinkhaHanlinStrings.configurationFailed)
                                .foregroundStyle(.secondary)
                            Button(PinkhaHanlinStrings.retryCatalog, action: loadCatalog)
                                .accessibilityIdentifier("pinkha.hanlin.settings.retry")
                        } else {
                            ProgressView()
                        }
                    }
                    .padding()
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

