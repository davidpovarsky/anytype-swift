import XCTest
import PinkhaKit
import PinkhaHanlinUI
@testable import Anytype

/// Keeps the feature names in one place (`PinkhaNames.xcstrings`).
final class PinkhaNamingTests: XCTestCase {
    func testEveryNameHasBothLanguages() {
        for name in PinkhaName.allCases {
            XCTAssertNotEqual(name.text(hebrew: true), name.rawValue)
            XCTAssertNotEqual(name.text(hebrew: false), name.rawValue)
            XCTAssertNotEqual(name.text(hebrew: true), name.text(hebrew: false))
        }
        XCTAssertEqual(PinkhaMiniAppsHostStrings.title, PinkhaName.addOns.text)
        XCTAssertEqual(PinkhaHanlinStrings.title, PinkhaName.assistant.text)
        XCTAssertNotNil(UIImage(systemName: PinkhaMiniAppsHostStrings.symbol))
    }

    /// iOS reads these messages itself, so they cannot take the name from a variable.
    func testPermissionMessagesUseTheAddOnsName() throws {
        let keys = ["NSContactsUsageDescription", "NSHealthShareUsageDescription", "NSHealthUpdateUsageDescription",
                    "NSHomeKitUsageDescription", "NSLocationWhenInUseUsageDescription",
                    "NSSpeechRecognitionUsageDescription", "NSPhotoLibraryUsageDescription", "NSAlarmKitUsageDescription"]
        for (language, hebrew) in [("he", true), ("en", false)] {
            let path = try XCTUnwrap(Bundle.main.path(forResource: "InfoPlist", ofType: "strings",
                                                      inDirectory: nil, forLocalization: language))
            let table = try XCTUnwrap(NSDictionary(contentsOfFile: path) as? [String: String])
            for key in keys {
                let message = try XCTUnwrap(table[key], key).lowercased()
                XCTAssertTrue([PinkhaName.addOns, .addOn].contains {
                    message.contains($0.text(hebrew: hebrew).lowercased())
                }, "\(language) \(key): \(message)")
            }
        }
    }

    /// The name under the icon is read by iOS from the same place.
    func testAppIconShowsTheAppName() throws {
        XCTAssertEqual(Bundle.main.infoDictionary?["CFBundleDisplayName"] as? String, PinkhaName.app.text(hebrew: false))
        for (language, hebrew) in [("he", true), ("en", false)] {
            let path = try XCTUnwrap(Bundle.main.path(forResource: "InfoPlist", ofType: "strings",
                                                      inDirectory: nil, forLocalization: language))
            let table = try XCTUnwrap(NSDictionary(contentsOfFile: path) as? [String: String])
            XCTAssertEqual(table["CFBundleDisplayName"], PinkhaName.app.text(hebrew: hebrew))
        }
    }

    func testNoTableStillShowsAReplacedName() throws {
        let root = Bundle.main.bundleURL
        let files = try XCTUnwrap(FileManager.default.enumerator(at: root, includingPropertiesForKeys: nil))
            .compactMap { $0 as? URL }
            .filter { $0.lastPathComponent.hasPrefix("Pinkha") && $0.pathExtension == "strings" }
        XCTAssertTrue(files.contains { $0.lastPathComponent == "PinkhaTexts.strings" })
        for file in files {
            let table = try XCTUnwrap(NSDictionary(contentsOf: file) as? [String: Any], file.path)
            for (key, value) in table {
                for old in ["Pinkha", "פינקה", "פנחס", "Hanlin", "MiniApp", "mini app", "מיני־אפליקצי"] {
                    XCTAssertFalse("\(value)".localizedCaseInsensitiveContains(old), "\(file.lastPathComponent) \(key)")
                }
            }
        }
    }

    /// The add-ons windows belong to the shared SDK; they must not bring back its names.
    func testSharedWindowsUseOurNames() throws {
        let sdkTexts = ["MiniApps",
                        "Apps",
                        "Manage MiniApps",
                        "Edit list",
                        "Done",
                        "Search MiniApps",
                        "Loading MiniApps",
                        "MiniApps unavailable",
                        "No MiniApps yet",
                        "Edit MiniApps and windows",
                        "Open shared MiniApps in a new window",
                        "Opening MiniApp…",
                        "MiniApp unavailable",
                        "This MiniApp is no longer installed.",
                        "Transfer from Hanlin",
                        "The shared MiniApps container is unavailable.",
                        "This MiniApps request uses an unsupported format.",
                        "A different MiniApps request already has this identifier.",
                        "The original MiniApps request could not be found.",
                        "This MiniApps request already has a different completed result.",
                        "The selected text changed while the MiniApp was open.",
                        "The MiniApps link could not be created.",
                        "The MiniApps catalog contains a duplicate app identifier."]
        for hebrew in [true, false] {
            for sdkText in sdkTexts {
                let text = try XCTUnwrap(PinkhaMiniAppsHostNames.text(sdkText, hebrew: hebrew), sdkText)
                for old in ["Hanlin", "MiniApp", "אפליקצי", "%"] {
                    XCTAssertFalse(text.contains(old), text)
                }
                // A key missing from the catalog comes back in English.
                XCTAssertEqual(text.contains { ("א"..."ת").contains($0) }, hebrew, text)
            }
        }
        XCTAssertEqual(PinkhaMiniAppsHostNames.text("MiniApps", hebrew: true), "תוספים")
        XCTAssertEqual(PinkhaMiniAppsHostNames.text("Manage MiniApps", hebrew: true), "ניהול תוספים")
        XCTAssertEqual(PinkhaMiniAppsHostNames.text("Edit list", hebrew: true), "עריכת הרשימה")
        XCTAssertNil(PinkhaMiniAppsHostNames.text("More", hebrew: true))
    }

    /// Anytype calls a saved state of a document a version. "Edition" is kept for
    /// printed books, and learners do not know blocks or native history.
    func testHistorySpeaksOfVersions() throws {
        for (language, words) in [("he", ["מהדור", "בלוק", "היסטוריה המקורית"]), ("en", ["edition", "block", "native", "revision"])] {
            let path = try XCTUnwrap(Bundle.main.path(forResource: "PinkhaRevisionHistory", ofType: "strings",
                                                      inDirectory: nil, forLocalization: language))
            let table = try XCTUnwrap(NSDictionary(contentsOfFile: path) as? [String: String])
            for (key, text) in table {
                for word in words {
                    XCTAssertFalse(text.localizedCaseInsensitiveContains(word), "\(language) \(key): \(text)")
                }
            }
        }
    }

    func testValuesAreInsertedInEachLanguage() {
        let text: PinkhaText = "Note \(1234)"
        XCTAssertEqual(text.string(hebrew: true), "הערה 1234")
        XCTAssertEqual(text.string(hebrew: false), "Note 1234")
        // The Hebrew wording uses only the first of the two values.
        XCTAssertEqual(PinkhaText.string("Capture \(3): \(7) other links are unavailable for review.", hebrew: true),
                       "מקור 3: ייתכן שיש עוד קושיות שלא נטענו.")
        // A value that looks like a placeholder stays as it was typed.
        XCTAssertEqual(PinkhaText.string("\("%@") of \("%2$@") sources", hebrew: false), "%@ of %2$@ sources")
        // One English word, two Hebrew forms.
        XCTAssertEqual(PinkhaText.string("Next (feminine)", hebrew: true), "הבאה")
        XCTAssertEqual(PinkhaText.string("Next (feminine)", hebrew: false), "Next")
    }
}
