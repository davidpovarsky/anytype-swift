#if canImport(HanlinMiniAppsBridge)
import Foundation
import HanlinMiniAppsBridge
import PinkhaKit

/// The add-ons windows are drawn by the shared SDK, which has names of its own.
/// This gives them the names of this app, so a window is called what its button is.
public enum PinkhaMiniAppsHostNames {
    static let catalogHost: MiniAppCatalogHost = .anytype

    // Both adapters keep their real bundle IDs for callbacks, including standalone builds.
    static func pickerCatalog(_ items: [MiniAppCatalogItem]) -> [MiniAppCatalogItem] {
        items.filter { MiniAppCatalogHost.lists($0.hosts, in: catalogHost) }.map(named)
    }

    @MainActor
    static func install() {
        MiniAppHostText.resolve = { text($0, hebrew: isHebrew) }
    }

    /// `nil` leaves the SDK's wording as it is.
    public static func text(_ sdkText: String, hebrew: Bool) -> String? {
        let names = PinkhaName.addOns.text(hebrew: hebrew)
        let one = PinkhaName.addOn.text(hebrew: hebrew)
        let text: PinkhaText
        switch sdkText {
        case "MiniApps", "Apps": return names
        case "Manage MiniApps": text = "Manage \(names)"
        case "Edit list": text = "Edit list"
        case "Done": text = "Done"
        case "Search MiniApps": text = "Search \(names)"
        case "Loading MiniApps": text = "Loading \(names)"
        case "MiniApps unavailable": text = "\(names) could not be loaded"
        case "No MiniApps yet": text = "No \(names) yet"
        case "Edit MiniApps and windows": text = "Edit \(names) and windows"
        case "Open shared MiniApps in a new window": text = "Open \(names) in a new window"
        case "Opening MiniApp…": text = "Opening \(one)…"
        case "MiniApp unavailable": text = "\(one) unavailable"
        case "This MiniApp is no longer installed.": text = "This \(one) is no longer installed."
        case "Transfer from Hanlin": text = "Transfer from \(PinkhaName.assistant.text(hebrew: hebrew))"
        case "The shared MiniApps container is unavailable.": text = "The shared \(names) storage is unavailable."
        case "This MiniApps request uses an unsupported format.": text = "This \(names) request uses an unsupported format."
        case "A different MiniApps request already has this identifier.": text = "Another \(names) request already uses this identifier."
        case "The original MiniApps request could not be found.": text = "The original \(names) request could not be found."
        case "This MiniApps request already has a different completed result.": text = "This \(names) request already has a different result."
        case "The selected text changed while the MiniApp was open.": text = "The selected text changed while the \(one) was open."
        case "The MiniApps link could not be created.": text = "The link to \(names) could not be created."
        case "The MiniApps catalog contains a duplicate app identifier.": text = "Two \(names) have the same identifier."
        default: return nil
        }
        return text.string(hebrew: hebrew)
    }

    /// Descriptions of single add-ons mention the assistant by its original name.
    static func named(_ item: MiniAppCatalogItem) -> MiniAppCatalogItem {
        func replaced(_ value: String, _ hebrew: Bool) -> String {
            value.replacingOccurrences(of: "Hanlin", with: PinkhaName.assistant.text(hebrew: hebrew))
        }
        return MiniAppCatalogItem(id: item.id, title: item.title, subtitle: item.subtitle.map { replaced($0, isHebrew) },
            systemImage: item.systemImage, supportedContentTypes: item.supportedContentTypes,
            supportedOperations: item.supportedOperations, actionID: item.actionID,
            localizedTitles: item.localizedTitles, iconData: item.iconData,
            localizedSubtitles: item.localizedSubtitles.map { values in
                Dictionary(uniqueKeysWithValues: values.map { ($0.key, replaced($0.value, $0.key.hasPrefix("he"))) })
            }, developerOnly: item.developerOnly, hosts: item.hosts)
    }

    private static var isHebrew: Bool {
        Bundle.main.preferredLocalizations.first?.hasPrefix("he") == true
    }
}
#endif
