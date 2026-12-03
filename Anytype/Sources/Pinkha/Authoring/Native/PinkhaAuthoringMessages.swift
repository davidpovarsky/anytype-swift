import Foundation
import PinkhaKit

enum PinkhaAuthoringMessages {
    static func message(for error: Error, locale: Locale = .current) -> String {
        func text(_ he: String, _ en: String) -> String { PinkhaAuthoringStrings.text(he, en, locale: locale) }
        if let error = error as? PinkhaAuthoringController.Failure { return error.localizedDescription }
        if let error = error as? PinkhaDocumentExportError {
            switch error {
            case .unresolvedFootnotes:
                return text("יש הערות שוליים שדורשות בדיקה. פתח את רשימת ההערות לפני הייצוא.",
                            "Some footnotes need review. Open the footnote list before exporting.")
            case .unsupportedBlock, .unsupportedLink:
                return text("המסמך כולל תוכן או עיצוב שאינם נתמכים עדיין בייצוא הזה. המסמך המקורי נשמר.",
                            "This document contains content or formatting that this export does not support yet. The original document is retained.")
            case .emptyDocument:
                return text("המסמך ריק. הוסף תוכן לפני הייצוא.", "The document is empty. Add content before exporting.")
            case .invalidSnapshot:
                return text("לא ניתן לקרוא כעת נוסח שלם ועדכני של המסמך. חזור למסמך ובדוק שהשמירה הסתיימה.",
                            "A complete current document could not be read. Return to the document and check that saving has finished.")
            case .exportFailed:
                return text("לא ניתן ליצור כעת קובץ ייצוא. המסמך המקורי נשמר.",
                            "The export file could not be created. The original document is retained.")
            }
        }
        if let error = error as? AnytypePinkhaResearchMetadataStore.Failure {
            switch error {
            case .writeUncertain, .readbackFailed:
                return text("לא ניתן לאמת את השמירה. בדוק את המסמך לפני ניסיון נוסף.",
                            "Saving could not be verified. Check the document before trying again.")
            case .conflict:
                return text("המסמך השתנה. רענן ובדוק את התוכן לפני שמירה נוספת.",
                            "The document changed. Refresh and review its content before saving again.")
            default: break
            }
        }
        if error is EditorDocumentWriteError {
            return text("לא ניתן לבצע כעת את הפעולה במסמך הזה. אפשר לחזור למסמך ולפתוח את הכלים מחדש.",
                        "This action is not available for the current document. Return to the document and reopen the tools.")
        }
        return text("לא ניתן להשלים כרגע. חזור למסמך ובדוק את מצבו לפני ניסיון נוסף.",
                    "This action could not be completed. Check the document before trying again.")
    }
}
