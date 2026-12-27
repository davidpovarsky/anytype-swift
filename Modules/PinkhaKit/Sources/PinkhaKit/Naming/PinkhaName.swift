import Foundation

/// The names of our features, in one place.
///
/// To rename a feature, change its value in `PinkhaNames.xcstrings` (one entry
/// per name, both languages together). Code and other string tables never repeat
/// a name: a sentence holds `%@` and takes the name from here.
///
/// System permission messages and the name under the icon cannot read a variable.
/// After renaming the add-ons or the app, update `InfoPlist.strings` too; `PinkhaNamingTests` fails until it matches.
public enum PinkhaName: String, CaseIterable, Sendable {
    /// The app itself.
    case app
    /// Small apps that open inside a document.
    case addOns
    case addOn
    /// The AI assistant.
    case assistant
    /// The sources, questions and notes collected for one document.
    case studyBoard
    case quickIdea
    /// The sidebar with the headings, search and footnotes of a document.
    case documentContents

    /// The name in the app's language.
    public var text: String { Self.value(key, in: .module) ?? text(hebrew: false) }

    /// For screens that choose Hebrew or English themselves.
    public func text(hebrew: Bool) -> String {
        Self.value(key, in: hebrew ? PinkhaText.hebrewBundle : PinkhaText.englishBundle) ?? rawValue
    }

    public func text(locale: Locale) -> String {
        text(hebrew: locale.language.languageCode?.identifier == "he")
    }

    private var key: String { "name." + rawValue }

    private static func value(_ key: String, in bundle: Bundle) -> String? {
        let value = bundle.localizedString(forKey: key, value: key, table: "PinkhaNames")
        return value == key ? nil : value
    }
}
