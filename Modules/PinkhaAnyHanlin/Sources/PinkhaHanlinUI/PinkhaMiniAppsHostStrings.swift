#if canImport(UIKit) && canImport(HanlinMiniAppsBridge)
import Foundation
import HanlinMiniAppsBridge
import PinkhaKit

public enum PinkhaMiniAppsHostStrings {
    public static var title: String { PinkhaName.addOns.text }
    /// The one place for the add-ons icon. An outline, because the editor bar is
    /// drawn in thin outlines; a grid of squares already means "gallery view" here.
    public static let symbol = "puzzlepiece.extension"
    public static var operationChangeTitle: String { text("Confirm changed action") }
    public static var apply: String { text("Apply result") }
    public static var cancel: String { text("Cancel") }
    public static var attachment: String { text("Attachment") }
    public static var close: String { text("Done") }
    public static var closeAction: String { text("Close") }
    public static var back: String { text("Back") }
    public static var search: String { text("Search") }
    public static var keepForLater: String { text("Keep for later") }
    public static var addedAlongside: String {
        text("The content changed. The result was added alongside it.")
    }
    public static var documentUnavailable: String {
        text("Document unavailable. The result was saved and will return when it opens.")
    }
    public static var attachmentUnavailable: String {
        text("Could not prepare the attachment for sharing.")
    }
    public static var sourceChanged: String {
        text("The original content changed. The result was saved separately in the document.")
    }
    public static var unsupportedResult: String {
        text("The edit cannot be applied to this document. The result was saved.")
    }
    public static var resultNotSaved: String {
        text("Could not confirm that the edit was saved. The result was kept.")
    }
    public static var companionMissing: String {
        text("Install the \(PinkhaName.addOns.text) app to continue.")
    }

    public static func operationChangeMessage(_ operation: MiniAppOperation) -> String {
        switch operation {
        case .replaceDocument:
            text("The action changed. Replace the document content?")
        case .replaceSelection:
            text("The action changed. Replace the selected text?")
        case .insert:
            text("The action changed. Add content to the document?")
        case .display, .custom:
            text("Apply the changed action?")
        }
    }

    public static func operationChangeMessage(_ operation: MiniAppOperation, documentTitle: String) -> String {
        guard !documentTitle.isEmpty else { return operationChangeMessage(operation) }
        switch operation {
        case .replaceDocument:
            return text("The action changed. Replace the contents of \(documentTitle)?")
        case .replaceSelection:
            return text("The action changed. Replace the selected text in \(documentTitle)?")
        case .insert:
            return text("The action changed. Add content to \(documentTitle)?")
        case .display, .custom:
            return text("Apply the changed action to \(documentTitle)?")
        }
    }

    private static func text(_ key: String.LocalizationValue) -> String {
        String(localized: key, table: "PinkhaMiniApps", bundle: .module)
    }
}
#endif
