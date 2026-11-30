#if canImport(UIKit)
import AI_Hanlin
import Foundation
import HanlinHostContracts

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
#endif

