import Foundation
import Darwin
import Loc

struct NativeLocObservation: Codable {
    let api: String
    let expected: String
    let actual: String
    var passed: Bool { actual.utf8.elementsEqual(expected.utf8) }
}

struct NativeLocResult: Codable {
    let requestedLanguage: String
    let currentLocale: String
    let preferredLanguages: [String]
    let argumentLanguages: [String]
    let operatingSystem: String
    let executablePath: String
    let mainBundlePath: String
    let resourceBundlePath: String
    let resourceBundleIdentifier: String?
    let resourcePreferredLocalizations: [String]
    let resourceLocalizations: [String]
    let sourceCommit: String
    let generatedStringsBlob: String
    let workspaceCatalogBlob: String
    let observations: [NativeLocObservation]
    let failedCount: Int
    let localeMatches: Bool
    let resourceSelectionMatches: Bool
    let scope: String
}

@main
enum NativeLocProbe {
    static func main() throws {
        guard let marker = CommandLine.arguments.firstIndex(of: "--language"),
              CommandLine.arguments.indices.contains(marker + 1),
              ["he", "en"].contains(CommandLine.arguments[marker + 1]) else {
            throw NSError(domain: "NativeLocProbe", code: 1,
                userInfo: [NSLocalizedDescriptionKey: "Pass --language he or --language en"])
        }
        let language = CommandLine.arguments[marker + 1]
        let hebrew = language == "he"
        var observations: [NativeLocObservation] = []
        func check(_ api: String, _ actual: String, _ expected: String) {
            observations.append(.init(api: api, expected: expected, actual: actual))
        }

        // These are explicit test expectations for the retained original
        // catalog, not a replacement localization or plural-format function.
        // Every actual value comes from the already-compiled original Loc API.
        let counts = [0, 1, 2, 5]
        let pluralAPIs: [(String, (Int) -> String)] = [
            ("Loc.Chat.Activity.activities", Loc.Chat.Activity.activities),
            ("Loc.Chat.Activity.running", Loc.Chat.Activity.running),
            ("Loc.Chat.Activity.failed", Loc.Chat.Activity.failed),
            ("Loc.Chat.Activity.toolCalls", Loc.Chat.Activity.toolCalls),
            ("Loc.Chat.Activity.Typing.others", Loc.Chat.Activity.Typing.others),
            ("Loc.selectedBlocks", Loc.selectedBlocks)
        ]
        let hebrewPlurals = [
            ["פעילויות: 0", "פעילויות: 1", "פעילויות: 2", "פעילויות: 5"],
            ["בביצוע: 0", "בביצוע: 1", "בביצוע: 2", "בביצוע: 5"],
            ["נכשלו: 0", "נכשלו: 1", "נכשלו: 2", "נכשלו: 5"],
            ["הפעלות כלים: 0", "הפעלות כלים: 1", "הפעלות כלים: 2", "הפעלות כלים: 5"],
            ["0 נוספים", "1 נוסף", "2 נוספים", "5 נוספים"],
            ["0 בלוקים נבחרו", "בלוק 1 נבחר", "2 בלוקים נבחרו", "5 בלוקים נבחרו"]
        ]
        let englishPlurals = [
            ["0 activities", "1 activity", "2 activities", "5 activities"],
            ["0 running", "1 running", "2 running", "5 running"],
            ["0 failed", "1 failed", "2 failed", "5 failed"],
            ["0 tool calls", "1 tool call", "2 tool calls", "5 tool calls"],
            ["0 others", "1 other", "2 others", "5 others"],
            ["0 selected blocks", "1 selected block", "2 selected blocks", "5 selected blocks"]
        ]
        let expectedPlurals = hebrew ? hebrewPlurals : englishPlurals
        for (index, item) in pluralAPIs.enumerated() {
            for (countIndex, count) in counts.enumerated() {
                check("\(item.0)(\(count))", item.1(count), expectedPlurals[index][countIndex])
            }
        }

        // Pointed Hebrew and a multi-scalar emoji must survive the original
        // %@ argument handling exactly, alongside an English display name.
        let first = "דָּוִד 📖"
        let second = "Anna 👩🏽‍💻"
        check("Loc.Chat.Activity.Typing.one", Loc.Chat.Activity.Typing.one(first),
            hebrew ? "דָּוִד 📖 בהקלדה" : "דָּוִד 📖 is typing")
        check("Loc.Chat.Activity.Typing.several", Loc.Chat.Activity.Typing.several(first, second),
            hebrew ? "דָּוִד 📖 וגם Anna 👩🏽‍💻 בהקלדה" : "דָּוִד 📖 and Anna 👩🏽‍💻 are typing")
        check("Loc.Chat.Activity.Announcement.completed", Loc.Chat.Activity.Announcement.completed(first),
            hebrew ? "הפעילות של דָּוִד 📖 הסתיימה" : "דָּוִד 📖 finished")
        check("Loc.Chat.Activity.Announcement.failed", Loc.Chat.Activity.Announcement.failed(first),
            hebrew ? "דָּוִד 📖: הפעלת כלי נכשלה" : "דָּוִד 📖: a tool call failed")

        let labels: [(String, String, String, String)] = [
            ("Loc.Chat.Activity.copyAsJson", Loc.Chat.Activity.copyAsJson, "העתקה כ־JSON", "Copy as JSON"),
            ("Loc.Chat.Activity.defaultText", Loc.Chat.Activity.defaultText, "בהקלדה", "Typing"),
            ("Loc.Chat.Activity.Settings.showTyping", Loc.Chat.Activity.Settings.showTyping, "להציג לאחרים כשאני בהקלדה", "Show others when I'm typing"),
            ("Loc.Chat.Activity.showDetails", Loc.Chat.Activity.showDetails, "הצגת פרטים", "Show details"),
            ("Loc.Chat.Activity.toolCall", Loc.Chat.Activity.toolCall, "הפעלת כלי", "Tool call"),
            ("Loc.Chat.Activity.Status.completed", Loc.Chat.Activity.Status.completed, "הושלמה", "Completed"),
            ("Loc.Chat.Activity.Status.failed", Loc.Chat.Activity.Status.failed, "נכשלה", "Failed"),
            ("Loc.Chat.Activity.Status.noRecentUpdates", Loc.Chat.Activity.Status.noRecentUpdates, "אין עדכונים אחרונים", "No recent updates"),
            ("Loc.Chat.Activity.Status.running", Loc.Chat.Activity.Status.running, "בביצוע", "Running"),
            ("Loc.BlockText.ContentType.Bulleted.placeholder", Loc.BlockText.ContentType.Bulleted.placeholder, "פריט ברשימת תבליטים", "Bulleted list item"),
            ("Loc.BlockText.ContentType.Checkbox.placeholder", Loc.BlockText.ContentType.Checkbox.placeholder, "תיבת סימון", "Checkbox"),
            ("Loc.BlockText.ContentType.Description.placeholder", Loc.BlockText.ContentType.Description.placeholder, "הוסף תיאור", "Add a description"),
            ("Loc.BlockText.ContentType.Header.placeholder", Loc.BlockText.ContentType.Header.placeholder, "כותרת", "Title"),
            ("Loc.BlockText.ContentType.Header2.placeholder", Loc.BlockText.ContentType.Header2.placeholder, "כותרת משנה", "Heading"),
            ("Loc.BlockText.ContentType.Header3.placeholder", Loc.BlockText.ContentType.Header3.placeholder, "כותרת קטנה", "Subheading"),
            ("Loc.BlockText.ContentType.Numbered.placeholder", Loc.BlockText.ContentType.Numbered.placeholder, "פריט ברשימה ממוספרת", "Numbered list item"),
            ("Loc.BlockText.ContentType.Quote.placeholder", Loc.BlockText.ContentType.Quote.placeholder, "טקסט מודגש", "Highlighted text"),
            ("Loc.BlockText.ContentType.Title.placeholder", Loc.BlockText.ContentType.Title.placeholder, "ללא כותרת", "Untitled"),
            ("Loc.BlockText.ContentType.Toggle.placeholder", Loc.BlockText.ContentType.Toggle.placeholder, "בלוק מתקפל", "Toggle block")
        ]
        for (api, actual, he, en) in labels { check(api, actual, hebrew ? he : en) }

        // Metadata only, after Loc has executed through its unmodified
        // generated Bundle.module accessor. This bundle is not injected into Loc.
        let executable = URL(fileURLWithPath: CommandLine.arguments[0])
        let copiedResourceURL = executable.deletingLastPathComponent().appendingPathComponent("Loc_Loc.bundle")
        guard let resources = Bundle(url: copiedResourceURL) else {
            throw NSError(domain: "NativeLocProbe", code: 2,
                userInfo: [NSLocalizedDescriptionKey: "The original complete resource bundle is missing"])
        }
        let localeMatches = Locale.current.identifier.hasPrefix(language)
        let selectionMatches = resources.preferredLocalizations.first == language
        let failedCount = observations.filter { !$0.passed }.count
        let result = NativeLocResult(requestedLanguage: language,
            currentLocale: Locale.current.identifier, preferredLanguages: Locale.preferredLanguages,
            argumentLanguages: UserDefaults.standard.stringArray(forKey: "AppleLanguages") ?? [],
            operatingSystem: ProcessInfo.processInfo.operatingSystemVersionString,
            executablePath: executable.path, mainBundlePath: Bundle.main.bundlePath,
            resourceBundlePath: resources.bundlePath, resourceBundleIdentifier: resources.bundleIdentifier,
            resourcePreferredLocalizations: resources.preferredLocalizations,
            resourceLocalizations: resources.localizations,
            sourceCommit: "f23b79b1b86c64e491ad318b267c5ca88915cbc6",
            generatedStringsBlob: "59734004d96d3f55be78513515413aaa108bb608",
            workspaceCatalogBlob: "88765ebbd7b5f66cbfa3746235c5d7922c73fb36",
            observations: observations, failedCount: failedCount,
            localeMatches: localeMatches, resourceSelectionMatches: selectionMatches,
            scope: "Original compiled Loc API and complete Apple-compiled resources on Simulator Foundation; no mounted App, direction/layout, VoiceOver or UI acceptance")
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        FileHandle.standardOutput.write(try encoder.encode(result))
        FileHandle.standardOutput.write(Data("\n".utf8))
        if failedCount != 0 || !localeMatches || !selectionMatches { exit(2) }
    }
}
