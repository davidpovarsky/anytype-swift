#if canImport(HanlinMiniAppsBridge) && canImport(PinkhaHanlinUI)
import Foundation
import HanlinMiniAppsBridge
import PinkhaKit
import XCTest
@testable import PinkhaHanlinUI

final class PinkhaMiniAppsCatalogTests: XCTestCase {
    func testNamingReplacesAssistantInEnglishAndHebrew() {
        let item = MiniAppCatalogItem(id: "shared", title: "Shared", subtitle: "Open Hanlin",
            localizedSubtitles: ["en": "Open Hanlin", "he": "פתיחה עם Hanlin"],
            hosts: ["notebook", "anytype"])

        let named = PinkhaMiniAppsHostNames.named(item)
        let hebrew = Bundle.main.preferredLocalizations.first?.hasPrefix("he") == true
        XCTAssertEqual(named.subtitle, "Open \(PinkhaName.assistant.text(hebrew: hebrew))")
        XCTAssertEqual(named.localizedSubtitles, [
            "en": "Open \(PinkhaName.assistant.text(hebrew: false))",
            "he": "פתיחה עם \(PinkhaName.assistant.text(hebrew: true))"
        ])
        XCTAssertEqual(named.hosts, item.hosts)
    }

    func testNamingPreservesCatalogMetadata() {
        let item = MiniAppCatalogItem(id: "sample", title: "Sample", subtitle: "Details",
            systemImage: "book", supportedContentTypes: ["public.text"],
            supportedOperations: [.display, .insert], actionID: "read",
            localizedTitles: ["en": "Title"], iconData: Data([1, 2]),
            localizedSubtitles: ["en": "Description"], developerOnly: false,
            hosts: ["notebook", "anytype"])

        XCTAssertEqual(PinkhaMiniAppsHostNames.named(item), item)
    }

    func testPickerListsOnlyDeclarationsForAnytype() {
        let items = [
            MiniAppCatalogItem(id: "old", title: "Old"),
            MiniAppCatalogItem(id: "other", title: "Other", hosts: ["notebook"]),
            MiniAppCatalogItem(id: "shared", title: "Shared", hosts: ["maayanot", "anytype"]),
            MiniAppCatalogItem(id: "local", title: "Local", hosts: ["anytype"])
        ]

        XCTAssertEqual(PinkhaMiniAppsHostNames.pickerCatalog(items).map(\.id), ["shared", "local"])
    }

    func testManageImportHostForBothEditors() {
        for bundleID in ["io.anytype.app", "io.pinkha.anynative.dev"] {
            let host = MiniAppCatalogHost.importingHost(
                explicit: PinkhaMiniAppsHostNames.catalogHost, bundleID: bundleID)
            XCTAssertEqual(host, .anytype, bundleID)
        }
    }
}
#endif
