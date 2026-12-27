import Foundation

/// A filename component for the existing PDF/DOCX exporter, not a document title.
/// The snapshot is never changed, normalized or decoded.
public enum PinkhaDocumentExportFileName {
    public enum Format: String, Sendable {
        case docx
        case pdf
    }

    /// Includes the dot and the controlled format extension.
    public static let maximumUTF8Bytes = 240

    public static func name(for title: String, format: Format) -> String {
        let suffix = "." + format.rawValue
        let maximumStemBytes = maximumUTF8Bytes - suffix.utf8.count
        let trimmed = title.trimmingCharacters(in: .whitespacesAndNewlines)
        var safe = ""
        for scalar in trimmed.unicodeScalars {
            switch scalar.properties.generalCategory {
            case .control, .lineSeparator, .paragraphSeparator:
                safe.append("-")
            default:
                if scalar.value == 0x2F || scalar.value == 0x5C || scalar.value == 0x3A {
                    safe.append("-")
                } else {
                    safe.unicodeScalars.append(scalar)
                }
            }
        }

        var stem = ""
        var byteCount = 0
        for character in safe {
            let characterBytes = String(character).utf8.count
            guard characterBytes <= maximumStemBytes - byteCount else { break }
            stem.append(character)
            byteCount += characterBytes
        }
        stem = stem.trimmingCharacters(in: .whitespacesAndNewlines)
        if stem.isEmpty || stem.unicodeScalars.allSatisfy({ $0.value == 0x2E }) {
            stem = PinkhaName.app.text
        }
        // A title that already ends in ".pdf" or ".docx" is still a title.
        // Preserve it as stem text; only this final suffix selects the file type.
        return stem + suffix
    }
}
