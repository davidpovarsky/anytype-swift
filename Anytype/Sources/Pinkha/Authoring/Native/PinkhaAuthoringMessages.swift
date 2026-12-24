import Foundation
import PinkhaKit

enum PinkhaAuthoringMessages {
    static func message(for error: Error, locale: Locale = .current) -> String {
        func text(_ key: String.LocalizationValue) -> String {
            PinkhaHeartAuthoringStrings.text(key, locale: locale)
        }
        if let error = error as? PinkhaAuthoringController.Failure { return error.localizedDescription }
        if let error = error as? PinkhaDocumentExportError {
            switch error {
            case .unresolvedFootnotes:
                return text("Some footnotes need review. Open the footnote list before exporting.")
            case .unsupportedBlock, .unsupportedLink:
                return text("This document contains content or formatting that this export does not support yet. The original document is retained.")
            case .emptyDocument:
                return text("The document is empty. Add content before exporting.")
            case .invalidSnapshot:
                return text("A complete current document could not be read. Return to the document and check that saving has finished.")
            case .exportFailed:
                return text("The export file could not be created. The original document is retained.")
            }
        }
        if let error = error as? AnytypePinkhaResearchMetadataStore.Failure {
            switch error {
            case .writeUncertain, .readbackFailed:
                return text("Saving could not be verified. Check the document before trying again.")
            case .conflict:
                return text("The document changed. Refresh and review its content before saving again.")
            default: break
            }
        }
        // Each of these says what happened; the general text below hid that.
        if let explained: any LocalizedError = error as? PinkhaNativeHeadingChapter.Failure
            ?? error as? PinkhaNativeHeadingMove.Failure ?? error as? PinkhaNativeHeadingDestination.Failure
            ?? error as? PinkhaNativeHeadingHierarchy.Failure ?? error as? PinkhaNativeHeadingStyle.Failure
            ?? error as? PinkhaNativeHeadingParagraphInsertion.Failure ?? error as? PinkhaNativeBlockTraversal.Failure,
           let description = explained.errorDescription {
            return description
        }
        if error is EditorDocumentWriteError {
            return text("This action is not available for the current document. Return to the document and reopen the tools.")
        }
        return text("This action could not be completed. Check the document before trying again.")
    }
}

enum PinkhaHeartAuthoringStrings {
    private static let hebrewBundle = Bundle.main.url(forResource: "he", withExtension: "lproj").flatMap(Bundle.init(url:))
    private static let englishBundle = Bundle.main.url(forResource: "en", withExtension: "lproj").flatMap(Bundle.init(url:))

    static func text(_ key: String.LocalizationValue, locale: Locale = .current) -> String {
        String(localized: key, table: "PinkhaHeartAuthoring", bundle: bundle(for: locale), locale: locale)
    }

    static func sidebar(_ key: String.LocalizationValue, locale: Locale) -> String {
        String(localized: key, table: "PinkhaAuthoringSidebar", bundle: bundle(for: locale), locale: locale)
    }

    private static func bundle(for locale: Locale) -> Bundle {
        let language = locale.language.languageCode?.identifier
        return (language == "he" ? hebrewBundle : englishBundle) ?? .main
    }
}
