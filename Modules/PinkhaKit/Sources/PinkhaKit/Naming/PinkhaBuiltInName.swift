import Foundation

/// The name shown for a type or property that the engine creates itself.
///
/// The engine stores these names in English inside every space. They are translated only
/// when shown, and only while the stored name is still the engine's own, so a name the
/// user chose is never replaced. Searching, saving, syncing and exporting use the stored name.
///
/// `PinkhaBuiltInNames.xcstrings` holds both: its English value is the engine's name, and
/// is what a stored name is compared with. A name that does not match is shown as it is.
public enum PinkhaBuiltInName {
    public enum Form: String, Sendable {
        case one, many
    }

    /// `key` is the type's unique key without its `ot-` prefix.
    public static func type(_ key: String, stored: String, form: Form = .one, hebrew: Bool = isHebrew) -> String {
        shown("type.\(key).\(form.rawValue)", stored: stored, hebrew: hebrew)
    }

    public static func property(_ key: String, stored: String, hebrew: Bool = isHebrew) -> String {
        shown("property.\(key)", stored: stored, hebrew: hebrew)
    }

    /// Whether this app runs in Hebrew, which is not always the language of the device.
    public static let isHebrew = Bundle.main.preferredLocalizations.first?.hasPrefix("he") == true

    private static func shown(_ key: String, stored: String, hebrew: Bool) -> String {
        guard hebrew, !stored.isEmpty,
              value(key, in: PinkhaText.englishBundle) == stored,
              let translated = value(key, in: PinkhaText.hebrewBundle) else { return stored }
        return translated
    }

    private static func value(_ key: String, in bundle: Bundle) -> String? {
        let value = bundle.localizedString(forKey: key, value: key, table: "PinkhaBuiltInNames")
        return value == key ? nil : value
    }
}
