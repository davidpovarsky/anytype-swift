import Foundation

/// Tells a reference that a learner can read ("Genesis 1:1") from an identity made by a machine.
/// Used only to choose what is shown; it never decides what is stored, matched or opened.
public enum TorahReadableIdentity {
    public static func isOpaque(_ value: String) -> Bool {
        if value.hasPrefix("anytype-note:") || value.hasPrefix("_participant_") || value.hasPrefix("any://") { return true }
        if UUID(uuidString: value) != nil { return true }
        // Object ids (59) and account ids (48) are one unbroken run of Latin letters and digits,
        // and relation keys are 24 hex digits. Shorter names such as "SeferHaMitzvot123" are kept.
        let bytes = value.utf8
        func isDigit(_ byte: UInt8) -> Bool { (48...57).contains(byte) }
        if bytes.count == 24, bytes.contains(where: isDigit), bytes.allSatisfy({ isDigit($0) || (97...102).contains($0) }) {
            return true
        }
        return bytes.count >= 40 && bytes.contains(where: isDigit) && bytes.allSatisfy {
            isDigit($0) || (65...90).contains($0) || (97...122).contains($0)
        }
    }

    /// The reference itself when it can be read, and otherwise a plain text.
    public static func shown(_ reference: String, locale: Locale) -> String {
        guard isOpaque(reference) || reference.isEmpty else { return reference }
        return PinkhaText.string("Source without a name", hebrew: TorahAssociationDisplayFormatter.prefersHebrew(locale))
    }
}

extension TorahAssociationDisplayFormatter {
    /// `label` for rows on the screen. Exports, search and comparison keep `label`, where two
    /// sources without a name must stay different from each other.
    public static func screenLabel(for item: TorahAssociationItem, locale: Locale) -> String {
        TorahReadableIdentity.shown(label(for: item, locale: locale), locale: locale)
    }

    /// `screenLabel` for a list whose rows have an action such as Unlink. Rows that would look the
    /// same get a number in list order, so that the learner can tell which one is about to go.
    public static func screenLabel(for item: TorahAssociationItem, among items: [TorahAssociationItem],
                                   locale: Locale) -> String {
        screenLabels(for: items, locale: locale)[item.id] ?? screenLabel(for: item, locale: locale)
    }

    /// The numbered names of a whole list, by item id. Each name is worked out once.
    public static func screenLabels(for items: [TorahAssociationItem], locale: Locale) -> [String: String] {
        let named = items.map { (id: $0.id, label: screenLabel(for: $0, locale: locale)) }
        let counts = Dictionary(named.map { ($0.label, 1) }, uniquingKeysWith: +)
        var numbers: [String: Int] = [:]
        var result: [String: String] = [:]
        for row in named where result[row.id] == nil {
            guard counts[row.label, default: 0] > 1 else { result[row.id] = row.label; continue }
            numbers[row.label, default: 0] += 1
            result[row.id] = row.label + " · \(numbers[row.label, default: 1])"
        }
        return result
    }
}

// The study board filters, sorts, copies and exports by the names below without "screen",
// so only the text that is drawn may be replaced.
extension PinkhaCollectedSource {
    public func screenTitle(prefersHebrew: Bool) -> String {
        TorahReadableIdentity.shown(title(prefersHebrew: prefersHebrew),
                                    locale: Locale(identifier: prefersHebrew ? "he" : "en"))
    }
}

extension PinkhaSourceComparisonChoice {
    public func screenTitle(locale: Locale) -> String {
        TorahReadableIdentity.shown(referenceTitle, locale: locale)
    }
}

extension PinkhaResearchQuestionSources.Row {
    public func screenLabel(locale: Locale) -> String {
        TorahReadableIdentity.shown(label(locale: locale), locale: locale)
    }
}

extension PinkhaResearchQuestionTopics.Choice {
    public func screenLabel(locale: Locale) -> String {
        let label = self.label(locale: locale)
        guard TorahReadableIdentity.isOpaque(label) || label.isEmpty else { return label }
        return PinkhaText.string("Topic without a name", hebrew: TorahAssociationDisplayFormatter.prefersHebrew(locale))
    }

    /// Menu names, in the order of `choices`. Topics that share a name get their provider, and
    /// those that still look the same get a number, so that every one can be told apart.
    public static func menuLabels(for choices: [Self], locale: Locale) -> [String] {
        func repeated(_ names: [String]) -> Set<String> {
            Set(Dictionary(grouping: names, by: { $0 }).filter { $0.value.count > 1 }.keys)
        }
        let labels = choices.map { $0.screenLabel(locale: locale) }
        let shared = repeated(labels)
        let named = zip(choices, labels).map { shared.contains($1) ? $1 + " · " + $0.id.providerID : $1 }
        let same = repeated(named)
        var numbers: [String: Int] = [:]
        return named.map {
            guard same.contains($0) else { return $0 }
            numbers[$0, default: 0] += 1
            return $0 + " · \(numbers[$0]!)"
        }
    }
}
