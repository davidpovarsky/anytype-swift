import Foundation

enum AnyNativeDocumentCopy {
    static func text(_ key: String.LocalizationValue) -> String {
        String(localized: key, table: "PinkhaAnyNativeDocument", bundle: .module)
    }
}
