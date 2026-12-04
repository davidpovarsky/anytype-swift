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

        // R2/R3 original expectations and their eight failures remain retained.
        // Apple documents locale-format RTL variable isolation (WWDC21 10221,
        // 5:36 / 6:07; NSString.localizedStringWithFormat Discussion). These
        // literals require exact FSI/PDI placement. Do not strip controls,
        // normalize strings, or derive the oracle from the actual result.
        // Pointed Hebrew and a multi-scalar emoji must survive the original
        // %@ argument handling exactly, alongside an English display name.
        let first = "דָּוִד 📖"
        let second = "Anna 👩🏽‍💻"
        check("Loc.Chat.Activity.Typing.one", Loc.Chat.Activity.Typing.one(first),
            hebrew ? "\u{2068}דָּוִד 📖\u{2069} בהקלדה" : "\u{2068}דָּוִד 📖\u{2069} is typing")
        check("Loc.Chat.Activity.Typing.several", Loc.Chat.Activity.Typing.several(first, second),
            hebrew ? "\u{2068}דָּוִד 📖\u{2069} וגם \u{2068}Anna 👩🏽‍💻\u{2069} בהקלדה" : "\u{2068}דָּוִד 📖\u{2069} and \u{2068}Anna 👩🏽‍💻\u{2069} are typing")
        check("Loc.Chat.Activity.Announcement.completed", Loc.Chat.Activity.Announcement.completed(first),
            hebrew ? "הפעילות של \u{2068}דָּוִד 📖\u{2069} הסתיימה" : "\u{2068}דָּוִד 📖\u{2069} finished")
        check("Loc.Chat.Activity.Announcement.failed", Loc.Chat.Activity.Announcement.failed(first),
            hebrew ? "\u{2068}דָּוִד 📖\u{2069}: הפעלת כלי נכשלה" : "\u{2068}דָּוִד 📖\u{2069}: a tool call failed")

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
