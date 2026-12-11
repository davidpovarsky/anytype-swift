import Foundation
import Services

/// Opens the installed native read-only property. The original router and
/// Properties module retain their own object list, permissions and navigation.
@MainActor
enum PinkhaNativeBacklinks {
    enum Failure: Error, LocalizedError {
        case unavailable, changed

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text("קישורים חוזרים אינם זמינים במאפייני המסמך הפתוח.",
                    "Backlinks are unavailable in the open document’s properties.")
            case .changed:
                PinkhaAuthoringStrings.text("מאפיין הקישורים החוזרים השתנה. פתח אותו שוב מהסרגל.",
                    "The backlinks property changed. Open it again from the sidebar.")
            }
        }
    }

    /// Match the first installed key that the unchanged EditorRouter consumes.
    /// A system-only/deleted property is not routable through that original API.
    static func installedProperty(in properties: ParsedProperties,
                                  matchingID: String? = nil) throws -> Property.Object {
        let key = Property.Object.Links.backlinks.rawValue
        guard let first = properties.installed.first(where: { $0.key == key }),
              case .object(let property) = first,
              property.key.utf8.elementsEqual(key.utf8), !property.id.isEmpty,
              !property.isEditable, !property.isDeleted else { throw Failure.unavailable }
        if let matchingID, !property.id.utf8.elementsEqual(matchingID.utf8) {
            throw Failure.changed
        }
        return property
    }

    static func property(in context: PinkhaNativeBlockNavigation.Context,
                         matchingID: String? = nil) throws -> Property.Object {
        _ = try context.validate()
        let document = context.document
        // Prepared/managed routes do not expose this original Properties panel.
        guard document is BaseDocument, let details = document.details,
              details.id.utf8.elementsEqual(document.objectId.utf8),
              details.spaceId.utf8.elementsEqual(document.spaceId.utf8),
              !details.isDeleted else { throw Failure.unavailable }
        let property = try installedProperty(in: document.parsedProperties, matchingID: matchingID)
        _ = try context.validate()
        return property
    }

    @MainActor
    final class Request {
        private let context: PinkhaNativeBlockNavigation.Context
        private let propertyID: String

        init(propertyID: String, context suppliedContext: PinkhaNativeBlockNavigation.Context) throws {
            let editor = try suppliedContext.validate()
            let property = try PinkhaNativeBacklinks.property(in: suppliedContext, matchingID: propertyID)
            self.propertyID = property.id
            context = try .init(editor: editor, presentation: .documentOnly)
            guard context.document === suppliedContext.document else { throw Failure.unavailable }
            _ = try suppliedContext.validate()
        }

        /// The caller waits for its real overlay/tools dismissal completion.
        /// Current installed property identity is checked again without a query.
        func open(from expectedEditor: EditorPageController) throws {
            let editor = try context.validate()
            guard editor === expectedEditor else { throw Failure.unavailable }
            let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            guard uncovered.document === context.document else { throw Failure.unavailable }
            let property = try PinkhaNativeBacklinks.property(in: uncovered, matchingID: propertyID)
            _ = try context.validate()
            _ = try uncovered.validate()
            // This is a navigation request, not a claim that UIKit presented it.
            editor.viewModel.router.showRelationValueEditingView(key: property.key)
        }
    }
}
