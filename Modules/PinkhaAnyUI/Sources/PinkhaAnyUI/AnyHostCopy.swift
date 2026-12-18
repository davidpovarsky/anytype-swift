import Foundation

enum AnyHostCopy {
    static func text(_ key: String.LocalizationValue) -> String {
        String(localized: key, table: "PinkhaAnyHost", bundle: .module)
    }
}
