import Foundation

/// Formatting changes presentation only. Canonical source identity and provider
/// labels are retained unchanged in the native association payload.
public enum TorahReferenceFormatStyle: String, CaseIterable, Sendable {
    case localized
    case canonical
    case qualified
}

public enum TorahAssociationDisplayFormatter {
    public static let customLabelKey = "pinkha.referenceLabel"

    public static func prefersHebrew(_ locale: Locale) -> Bool {
        let language = locale.identifier.split(whereSeparator: { $0 == "_" || $0 == "-" }).first?.lowercased()
        return language == "he" || language == "iw"
    }

    public static func label(for item: TorahAssociationItem, locale: Locale) -> String {
        label(for: item, locale: locale, style: .localized)
    }

    public static func label(for item: TorahAssociationItem, locale: Locale,
                             style: TorahReferenceFormatStyle, customLabel: String? = nil) -> String {
        let fallback = item.canonicalKey.isEmpty ? item.externalID : item.canonicalKey
        // An explicit canonical export is an identity label, even when the
        // native association has a user-defined display title.
        if style == .canonical { return fallback }
        if let label = nonempty(customLabel) ?? nonempty(item.customMetadata?[customLabelKey]) { return label }
        switch style {
        case .canonical:
            return fallback
        case .qualified:
            // Qualified labels must come from verified provider metadata. Never
            // invent a Hebrew ref or infer a tractate from an English string.
            let he = nonempty(item.customMetadata?["qualifiedLabelHe"]) ?? nonempty(item.labelHe)
            let en = nonempty(item.customMetadata?["qualifiedLabelEn"]) ?? nonempty(item.labelEn)
            return localized(hebrew: he, english: en, fallback: fallback, locale: locale)
        case .localized:
            return localized(hebrew: item.labelHe, english: item.labelEn, fallback: fallback, locale: locale)
        }
    }

    public static func localized(hebrew: String?, english: String?, fallback: String, locale: Locale) -> String {
        let preferred = prefersHebrew(locale) ? hebrew : english
        let secondary = prefersHebrew(locale) ? english : hebrew
        return nonempty(preferred) ?? nonempty(secondary) ?? fallback
    }

    public static func containsHebrew(_ value: String) -> Bool {
        value.unicodeScalars.contains { (0x0590...0x05FF).contains(Int($0.value)) }
    }

    /// Number labels, never source-ID rewriting. Handles the conventional
    /// spellings for 15 and 16 and returns decimal outside the supported range.
    public static func hebrewNumber(_ number: Int) -> String {
        guard (1...999).contains(number) else { return String(number) }
        var remaining = number
        var letters = ""
        for (value, letter) in [(400,"ת"),(300,"ש"),(200,"ר"),(100,"ק")] {
            while remaining >= value { letters += letter; remaining -= value }
        }
        if remaining == 15 { letters += "טו"; remaining = 0 }
        if remaining == 16 { letters += "טז"; remaining = 0 }
        for (value, letter) in [(90,"צ"),(80,"פ"),(70,"ע"),(60,"ס"),(50,"נ"),(40,"מ"),(30,"ל"),(20,"כ"),(10,"י"),(9,"ט"),(8,"ח"),(7,"ז"),(6,"ו"),(5,"ה"),(4,"ד"),(3,"ג"),(2,"ב"),(1,"א")] {
            if remaining >= value { letters += letter; remaining -= value }
        }
        if letters.count == 1 { return letters + "׳" }
        letters.insert("״", at: letters.index(before: letters.endIndex))
        return letters
    }

    private static func nonempty(_ value: String?) -> String? {
        guard let trimmed = value?.trimmingCharacters(in: .whitespacesAndNewlines), !trimmed.isEmpty else { return nil }
        return trimmed
    }
}
