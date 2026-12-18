import Foundation
import HanlinMiniAppsBridge

enum PinkhaMiniAppsStrings {
    static var title: String { text("MiniApps") }
    static var operationChangeTitle: String { text("Confirm changed action") }
    static var apply: String { text("Apply result") }
    static var cancel: String { text("Cancel") }
    static var attachment: String { text("Attachment") }
    static var close: String { text("Done") }
    static var documentUnavailable: String {
        text("Document unavailable. The result was saved and will return when it opens.")
    }
    static var attachmentUnavailable: String {
        text("Could not prepare the attachment for sharing.")
    }
    static var sourceChanged: String {
        text("The original content changed. The result was saved separately in the document.")
    }
    static var unsupportedResult: String {
        text("The edit cannot be applied to this document. The result was saved.")
    }
    static var resultNotSaved: String {
        text("Could not confirm that the edit was saved. The result was kept.")
    }
    static var companionMissing: String {
        text("Install Hanlin MiniApps to continue.")
    }

    static func operationChangeMessage(_ operation: MiniAppOperation) -> String {
        switch operation {
        case .replaceDocument:
            text("The action changed. Replace the document content?")
        case .replaceSelection:
            text("The action changed. Replace the selected text?")
        default:
            text("The action changed. Add content to the document?")
        }
    }

    private static func text(_ key: String.LocalizationValue) -> String {
        String(localized: key, table: "PinkhaMiniApps", bundle: .main)
    }
}
