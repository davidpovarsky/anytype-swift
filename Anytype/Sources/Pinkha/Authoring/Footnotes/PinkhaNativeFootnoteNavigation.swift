import Foundation
import UIKit
import Services
import PinkhaKit

enum PinkhaNativeFootnoteNavigationError: Error, LocalizedError {
    case detachedEditor
    case wrongDocument
    case unresolvedFootnote(PinkhaFootnoteProjection.Issue.Reason)
    case bodyUnavailable
    case bodyNotVisible

    var errorDescription: String? {
        let hebrew = Locale.current.language.languageCode?.identifier == "he"
        switch self {
        case .detachedEditor:
            return hebrew ? "המסמך השתנה או נסגר. פתח שוב את ההפניה." : "The document changed or closed. Open the reference again."
        case .wrongDocument:
            return hebrew ? "ההפניה אינה שייכת למסמך הפתוח." : "This reference does not belong to the open document."
        case .unresolvedFootnote(.missingAnchor):
            return hebrew ? "הפניית ההערה חסרה כעת. גוף ההערה נשמר ברשימת הערות השוליים." : "The note reference is missing. Its body remains in Footnotes."
        case .unresolvedFootnote(.ambiguousAnchor):
            return hebrew ? "הפניית ההערה אינה חד־משמעית. גוף ההערה נשמר ברשימת הערות השוליים." : "The note reference is ambiguous. Its body remains in Footnotes."
        case .unresolvedFootnote(.emptyNote):
            return hebrew ? "גוף ההערה ריק. אפשר לפתוח ולערוך אותו ברשימת הערות השוליים." : "The note body is empty. Open and edit it from Footnotes."
        case .unresolvedFootnote(.nestedFootnote):
            return hebrew ? "נמצאה הפניה מקוננת בהערה. גוף ההערה נשמר לבדיקתך." : "The note contains a nested footnote. Its body has been preserved for review."
        case .bodyUnavailable:
            return hebrew ? "לא ניתן לאתר כרגע את גוף ההערה. רענן את רשימת הערות השוליים." : "The note body could not be located. Refresh Footnotes."
        case .bodyNotVisible:
            return hebrew ? "גוף ההערה נמצא בפרק מקופל או שטרם הוצג. פתח את הפרק ונסה שוב." : "The note body is folded or has not been displayed yet. Open its section and try again."
        }
    }
}

/// An additive downstream route used by the original semantic-anchor link hook.
/// Only a confirmed native footnote consumes a tap. Other anchors remain owned by
/// the existing Torah Inspector; an invalid owned note throws instead of misrouting.
@MainActor
enum PinkhaNativeFootnoteNavigation {
    static func open(anchor: PinkhaSemanticTextAnchor, from editor: EditorPageController) async throws -> Bool {
        let context = try PinkhaNativeBlockNavigation.Context(editor: editor)
        let model = try mountedModel(editor)
        guard let owner = model.pinkhaOriginalWriteOwner else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        let objectID = model.document.objectId
        let spaceID = model.document.spaceId
        let note = try await entry(anchor: anchor, from: editor)
        try Task.checkCancellation()
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        guard let note else { return false }
        guard let body = note.bodyBlocks.first else { throw PinkhaNativeFootnoteNavigationError.bodyUnavailable }
        try await PinkhaNativeBlockNavigation.reveal(blockID: body.id, from: editor)
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        return true
    }

    /// The existing accessory can display this current number/body projection.
    /// This result is ephemeral and must never be persisted as a second note model.
    static func entry(anchor: PinkhaSemanticTextAnchor,
                      from editor: EditorPageController) async throws -> PinkhaFootnoteProjection.Entry? {
        let context = try PinkhaNativeBlockNavigation.Context(editor: editor)
        let model = try mountedModel(editor)
        guard let owner = model.pinkhaOriginalWriteOwner else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        let document = model.document
        let objectID = document.objectId
        let spaceID = document.spaceId
        guard anchor.belongsTo(spaceID: spaceID, objectID: objectID) else {
            throw PinkhaNativeFootnoteNavigationError.wrongDocument
        }
        try Task.checkCancellation()
        let snapshot = try await PinkhaNativeExportSnapshot.capture(document: document, forNavigation: true,
                                                                     nativeOwner: owner)
        try Task.checkCancellation()
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        guard snapshot.spaceID == spaceID, snapshot.objectID == objectID else {
            throw PinkhaNativeFootnoteNavigationError.wrongDocument
        }
        // A Torah/open-question anchor without a native note body must not consume
        // its source tap, including when unrelated notes need review elsewhere.
        guard snapshot.blocks.contains(where: { $0.footnoteAnchor == anchor }) else { return nil }
        let projection = try await PinkhaNativeFootnoteProjection.make(snapshot)
        try Task.checkCancellation()
        try context.validate()
        try ensureMounted(editor, model: model, objectID: objectID, spaceID: spaceID, owner: owner)
        try owner.validateOwnership()
        if let issue = projection.issues.first(where: { $0.anchor == anchor }) {
            throw PinkhaNativeFootnoteNavigationError.unresolvedFootnote(issue.reason)
        }
        guard let note = projection.entries.first(where: { $0.anchor == anchor }) else {
            throw PinkhaNativeFootnoteNavigationError.bodyUnavailable
        }
        return note
    }

    private static func mountedModel(_ editor: EditorPageController) throws -> any EditorPageViewModelProtocol {
        guard let model = editor.viewModel, editor.viewIfLoaded?.window != nil else {
            throw PinkhaNativeFootnoteNavigationError.detachedEditor
        }
        return model
    }

    private static func ensureMounted(_ editor: EditorPageController, model: any EditorPageViewModelProtocol,
                                      objectID: String, spaceID: String, owner: EditorDocumentWriteOwner) throws {
        guard editor.viewIfLoaded?.window != nil, editor.viewModel === model,
              editor.viewModel.pinkhaOriginalWriteOwner === owner,
              editor.viewModel.document.objectId == objectID,
              editor.viewModel.document.spaceId == spaceID else {
            throw PinkhaNativeFootnoteNavigationError.detachedEditor
        }
    }
}
