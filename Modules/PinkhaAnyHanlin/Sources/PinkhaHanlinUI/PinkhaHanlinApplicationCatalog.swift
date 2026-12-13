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
    private let onDone: @MainActor () -> Void
    @State private var catalog: HanlinApplicationContext?
    @State private var loadFailed = false

    public init(panel: PinkhaHanlinCatalogSettingsPanel,
                onDone: @escaping @MainActor () -> Void) {
        self.init(panel: panel, catalog: nil, onDone: onDone)
    }

    init(panel: PinkhaHanlinCatalogSettingsPanel, catalog: HanlinApplicationContext?,
         onDone: @escaping @MainActor () -> Void) {
        self.panel = panel
        self.onDone = onDone
        _catalog = State(initialValue: catalog)
    }

    public var body: some View {
        Group {
            if let catalog {
                if panel == .models {
                    // ModelsView already owns its NavigationStack. Keep its
                    // original navigation while supplying host dismissal.
                    VStack(spacing: 0) {
                        closeHeader
                        HanlinApplicationPanelView(context: catalog, panel: .models)
                    }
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
                VStack(spacing: 16) {
                    closeHeader
                    if loadFailed {
                        Text(PinkhaHanlinStrings.configurationFailed)
                            .foregroundStyle(.secondary)
                        Button(PinkhaHanlinStrings.retryCatalog, action: loadCatalog)
                            .accessibilityIdentifier("pinkha.hanlin.settings.retry")
                    } else {
                        ProgressView()
                    }
                    Spacer()
                }
            }
        }
        .accessibilityIdentifier("pinkha.hanlin.settings." + panel.rawValue + ".screen")
        .task { loadCatalog() }
    }

    private var closeHeader: some View {
        HStack {
            Spacer()
            closeButton
        }.padding()
    }

    private var closeButton: some View {
        Button(PinkhaHanlinStrings.close, action: onDone)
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

