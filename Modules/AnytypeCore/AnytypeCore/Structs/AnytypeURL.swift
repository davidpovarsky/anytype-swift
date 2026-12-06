import Foundation

public struct AnytypeURL: Hashable, Sendable {

    private let sourceString: String
    private let sourceURL: URL

    public init?(string: String) {
        guard string.isNotEmpty,
              let components = Self.encodedComponents(from: string),
              let url = components.url else {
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

    // Foundation remains the parser. Encode invalid input characters first:
    // automatic encoding of a mixed Unicode/escaped component would otherwise
    // encode its existing '%' signs again on supported native runtimes.
    private static let urlCharacters = CharacterSet(
        charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~:/?#[]@!$&'()*+,;=%"
    )

    private static func encodedComponents(from string: String) -> URLComponents? {
        let escapedPercents = string.split(separator: "%", omittingEmptySubsequences: false)
            .enumerated()
            .map { index, part -> String in
                guard index > 0 else { return String(part) }
                let hex = part.prefix(2)
                if hex.count == 2, UInt8(hex, radix: 16) != nil {
                    return "%" + part
                }
                return "%25" + part
            }
            .joined()
        guard let encoded = escapedPercents.addingPercentEncoding(withAllowedCharacters: urlCharacters),
              var components = URLComponents(string: encoded, encodingInvalidCharacters: false) else {
            return nil
        }

        // Retain Foundation's original authority/IDNA interpretation. In
        // particular, an unescaped Unicode hostname still becomes its native
        // IDNA hostname, while an already encoded hostname stays encoded.
        if let originalHost = URLComponents(string: string)?.percentEncodedHost {
            components.percentEncodedHost = originalHost
        }
        return components
    }

    private static func readableString(from components: URLComponents) -> String? {
        guard let encoded = components.string else { return nil }
        let parts = [
            components.rangeOfUser,
            components.rangeOfPassword,
            components.rangeOfPath,
            components.rangeOfQuery,
            components.rangeOfFragment
        ]
        var result = ""
        var cursor = encoded.startIndex
        for range in parts {
            guard let range else { continue }
            result += encoded[cursor..<range.lowerBound]
            result += decodeReadableCharacters(String(encoded[range]))
            cursor = range.upperBound
        }
        result += encoded[cursor...]
        return result
    }

    private static func decodeReadableCharacters(_ encoded: String) -> String {
        // Only reveal characters that input preparation will encode again.
        // Keep every escaped URI character, including all reserved characters,
        // percent, plus and dots, so a saved/editable value retains its target.
        let protected = encoded.split(separator: "%", omittingEmptySubsequences: false)
            .enumerated()
            .map { index, part -> String in
                guard index > 0 else { return String(part) }
                let hex = part.prefix(2)
                if hex.count == 2, let byte = UInt8(hex, radix: 16),
                   urlCharacters.contains(UnicodeScalar(byte)) || byte < 0x20 || byte == 0x7F || byte == 0x5C {
                    return "%25" + part
                }
                return "%" + part
            }
            .joined()
        return protected.removingPercentEncoding ?? encoded
    }
}
