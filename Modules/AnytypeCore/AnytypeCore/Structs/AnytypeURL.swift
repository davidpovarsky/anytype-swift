import Foundation

public struct AnytypeURL: Hashable, Sendable {

    private let sourceString: String
    private let sourceURL: URL

    public init?(string: String) {
        // Establish component boundaries before decoding readable characters.
        // The same representation is persisted by bookmarks and edited again.
        guard string.isNotEmpty,
              let components = URLComponents(string: string),
              let readable = Self.readableString(from: components),
              let url = URLComponents(string: readable)?.url else {
            return nil
        }
        sourceString = string
        sourceURL = url
    }

    public init(url: URL) {
        sourceURL = url
        sourceString = URLComponents(string: url.absoluteString)
            .flatMap(Self.readableString) ?? url.absoluteString
    }

    public var absoluteString: String {
        sourceString
    }

    public var url: URL {
        sourceURL
    }

    private static func readableString(from components: URLComponents) -> String? {
        guard let encoded = components.string else { return nil }

        // Keep escaped delimiters as data. In particular, preserve a path colon
        // so a relative URL cannot acquire a scheme, and preserve encoded '+'
        // separately from a literal '+' in form-style queries.
        let parts: [(Range<String.Index>?, String)] = [
            (components.rangeOfUser, "%:/?#[]@"),
            (components.rangeOfPassword, "%:/?#[]@"),
            (components.rangeOfPath, "%:/?#.+"),
            (components.rangeOfQuery, "%&=+/?#"),
            (components.rangeOfFragment, "%#")
        ]
        var result = ""
        var cursor = encoded.startIndex
        for (range, delimiters) in parts {
            guard let range else { continue }
            result += encoded[cursor..<range.lowerBound]
            result += decodeReadableCharacters(String(encoded[range]), preserving: delimiters)
            cursor = range.upperBound
        }
        result += encoded[cursor...]
        return result
    }

    private static func decodeReadableCharacters(_ encoded: String, preserving delimiters: String) -> String {
        // Protect selected escapes from Foundation's single decoding pass.
        // An encoded percent must stay encoded to avoid decoding literal
        // sequences such as "%252F" a second time after persistence.
        let protected = encoded.split(separator: "%", omittingEmptySubsequences: false)
            .enumerated()
            .map { index, part -> String in
                guard index > 0 else { return String(part) }
                let hex = part.prefix(2)
                if hex.count == 2, let byte = UInt8(hex, radix: 16),
                   delimiters.utf8.contains(byte) || byte < 0x20 || byte == 0x7F {
                    return "%25" + part
                }
                return "%" + part
            }
            .joined()
        return protected.removingPercentEncoding ?? encoded
    }
}
