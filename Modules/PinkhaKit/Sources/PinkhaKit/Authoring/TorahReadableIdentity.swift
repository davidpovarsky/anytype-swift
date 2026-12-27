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
}
