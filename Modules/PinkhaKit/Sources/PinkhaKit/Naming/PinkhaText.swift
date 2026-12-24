import Foundation

/// A text shown to the user, written in code as its English key.
///
/// The wording itself lives in `PinkhaTexts.xcstrings`, Hebrew and English side by
/// side, and is changed there without touching code. Inserted values become `%@`
/// in the key: `"Note \(number)"` is stored under `Note %@`. A wording that needs
/// the values in another order, or only some of them, uses `%1$@`, `%2$@`.
///
/// A key ending in a remark, such as `Next (feminine)`, exists because Hebrew needs
/// two forms where English has one.
public struct PinkhaText: ExpressibleByStringInterpolation, Sendable {
    let key: String
    let values: [String]

    public init(stringLiteral value: String) {
        key = value
        values = []
    }

    public init(stringInterpolation: Interpolation) {
        key = stringInterpolation.key
        values = stringInterpolation.values
    }

    public struct Interpolation: StringInterpolationProtocol {
        var key = ""
        var values: [String] = []

        public init(literalCapacity: Int, interpolationCount: Int) {
            key.reserveCapacity(literalCapacity + interpolationCount * 2)
        }

        public mutating func appendLiteral(_ literal: String) { key += literal }

        /// Plain description, as in an ordinary Swift string: no locale grouping.
        public mutating func appendInterpolation<Value>(_ value: Value) {
            key += "%@"
            values.append(String(describing: value))
        }
    }

    public func string(hebrew: Bool) -> String {
        let bundle = hebrew ? Self.hebrewBundle : Self.englishBundle
        return Self.fill(bundle.localizedString(forKey: key, value: key, table: "PinkhaTexts"), values)
    }

    public static func string(_ text: PinkhaText, hebrew: Bool) -> String {
        text.string(hebrew: hebrew)
    }

    static let hebrewBundle = languageBundle("he")
    static let englishBundle = languageBundle("en")

    private static func languageBundle(_ language: String) -> Bundle {
        Bundle.module.path(forResource: language, ofType: "lproj").flatMap(Bundle.init(path:)) ?? .module
    }

    /// Replaces `%@` in order and `%2$@` by position, in one pass, so that a value
    /// which itself contains `%@` (a search term, a title) is left as it is.
    static func fill(_ template: String, _ values: [String]) -> String {
        guard !values.isEmpty else { return template }
        var result = ""
        var rest = template[...]
        var next = 0
        while let percent = rest.firstIndex(of: "%") {
            result += rest[..<percent]
            var end = rest.index(after: percent)
            let digits = rest[end...].prefix { $0.isNumber }
            var index = next
            if !digits.isEmpty, rest[digits.endIndex...].first == "$", let position = Int(digits) {
                index = position - 1
                end = rest.index(after: digits.endIndex)
            }
            if rest[end...].first == "@", values.indices.contains(index) {
                result += values[index]
                next = index + 1
                rest = rest[rest.index(after: end)...]
            } else {
                result += "%"
                rest = rest[rest.index(after: percent)...]
            }
        }
        return result + rest
    }
}
