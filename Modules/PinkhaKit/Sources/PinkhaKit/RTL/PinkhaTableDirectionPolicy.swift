import Foundation

/// The side a table starts from. The editor, its column menu and the Word and PDF
/// exports all ask here, so that one table never starts from different sides.
/// Only the presentation changes; the stored column order does not.
public enum PinkhaTableDirectionPolicy {
    /// Every cell votes with the script of most of its letters, so one long cell or a
    /// few Latin names do not turn a Hebrew table around. Without a majority (an empty
    /// table, or Hebrew beside English) the application's language decides.
    public static func isRightToLeft(cellTexts: some Sequence<String>, locale: Locale) -> Bool {
        var balance = 0
        for text in cellTexts {
            var letters = 0
            for scalar in text.unicodeScalars where scalar.properties.isAlphabetic {
                letters += isRightToLeft(scalar) ? 1 : -1
            }
            balance += letters.signum()
        }
        return balance == 0 ? TorahAssociationDisplayFormatter.prefersHebrew(locale) : balance > 0
    }

    /// Hebrew, Arabic and the other right-to-left blocks, with their presentation forms.
    private static func isRightToLeft(_ scalar: Unicode.Scalar) -> Bool {
        switch scalar.value {
        case 0x0590...0x08FF, 0xFB1D...0xFDFF, 0xFE70...0xFEFF: true
        default: false
        }
    }
}
