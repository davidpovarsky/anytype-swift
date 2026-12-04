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
            let he = nonempty(item.customMetadata?["qualifiedLabelHe"]) ?? verifiedHebrewLabel(for: item)
            let en = nonempty(item.customMetadata?["qualifiedLabelEn"]) ?? nonempty(item.labelEn)
            return localized(hebrew: he, english: en, fallback: fallback, locale: locale)
        case .localized:
            return localized(hebrew: verifiedHebrewLabel(for: item), english: item.labelEn, fallback: fallback, locale: locale)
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


    /// Sefaria's resolved Talmud labels use a bare א/ב for the side. Add the
    /// conventional ע״א/ע״ב only when the retained resolver payload agrees with
    /// both identities, the original Hebrew label and every address component.
    /// Titles are copied from that Hebrew label; no English-to-Hebrew inference.
    private static func verifiedHebrewLabel(for item: TorahAssociationItem) -> String? {
        let fallback = nonempty(item.labelHe)
        guard item.kind == .ref, item.providerID == "sefaria",
              let payload = item.providerPayload, payload.utf8.count <= 65_536,
              let root = try? JSONSerialization.jsonObject(with: Data(payload.utf8)) as? [String: Any],
              root["is_ref"] as? Bool == true,
              let canonical = (root["normalized"] ?? root["ref"]) as? String,
              canonical.utf8.elementsEqual(item.canonicalKey.utf8),
              let hebrew = (root["hebrew"] ?? root["heRef"]) as? String,
              hebrew.utf8.elementsEqual(item.labelHe.utf8), containsHebrew(hebrew),
              let types = root["address_types"] as? [String], types.first == "Talmud",
              let start = root["start_labels"] as? [String],
              let end = root["end_labels"] as? [String],
              let startIndexes = root["start_indexes"] as? [Int],
              let endIndexes = root["end_indexes"] as? [Int],
              !start.isEmpty, start.count <= 16, start.count == end.count,
              start.count <= types.count, start.count == startIndexes.count,
              end.count == endIndexes.count,
              let first = addressLabels(start, indexes: startIndexes, types: types),
              let last = addressLabels(end, indexes: endIndexes, types: types),
              startIndexes == endIndexes || startIndexes.lexicographicallyPrecedes(endIndexes) else { return fallback }

        let rawStart = first.map(\.raw).joined(separator: ":")
        let displayStart = first.map(\.display).joined(separator: ":")
        let canonicalStart = start.joined(separator: ":")
        var suffixes: [(raw: String, display: String, canonical: String)] = []
        if startIndexes == endIndexes {
            suffixes.append((rawStart, displayStart, canonicalStart))
        } else {
            let common = zip(start, end).prefix(while: { $0.0.utf8.elementsEqual($0.1.utf8) }).count
            for skip in Set([0, common]).sorted() where skip < end.count {
                suffixes.append((
                    rawStart + "-" + last.dropFirst(skip).map(\.raw).joined(separator: ":"),
                    displayStart + "-" + last.dropFirst(skip).map(\.display).joined(separator: ":"),
                    canonicalStart + "-" + end.dropFirst(skip).joined(separator: ":")))
            }

        }
        for suffix in suffixes {
            let rawSuffix = " " + suffix.raw
            let canonicalSuffix = " " + suffix.canonical
            guard hebrew.utf8.suffix(rawSuffix.utf8.count).elementsEqual(rawSuffix.utf8),
                  canonical.utf8.suffix(canonicalSuffix.utf8.count).elementsEqual(canonicalSuffix.utf8) else { continue }
            let title = String(hebrew.dropLast(rawSuffix.count))
            guard containsHebrew(title) else { continue }
            return title + " " + suffix.display
        }
        return fallback
    }

    private static func addressLabels(_ labels: [String], indexes: [Int], types: [String]) -> [(raw: String, display: String)]? {
        var result: [(raw: String, display: String)] = []
        for (offset, label) in labels.enumerated() {
            let digits = types[offset] == "Talmud" ? String(label.dropLast()) : label
            guard !digits.isEmpty, digits.utf8.allSatisfy({ (48...57).contains($0) }),
                  let number = Int(digits), (1...999).contains(number),
                  digits == String(number) else { return nil }
            let numeral = hebrewNumber(number)
            if offset == 0, types[offset] == "Talmud", let side = label.last, side == "a" || side == "b" {
                guard indexes[offset] == number * 2 - (side == "a" ? 1 : 0) else { return nil }
                let raw = side == "a" ? "א" : "ב"
                result.append((numeral + " " + raw, numeral + " ע״" + raw))
            } else {
                guard types[offset] == "Integer", indexes[offset] == number else { return nil }
                result.append((numeral, numeral))
            }
        }
        return result
    }

    private static func nonempty(_ value: String?) -> String? {
        guard let trimmed = value?.trimmingCharacters(in: .whitespacesAndNewlines), !trimmed.isEmpty else { return nil }
        return trimmed
    }
}