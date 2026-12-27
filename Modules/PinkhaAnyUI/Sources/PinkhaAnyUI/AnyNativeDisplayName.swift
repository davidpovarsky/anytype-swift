#if canImport(SwiftUI)
import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost

/// Names for the screen. The store keeps an id where the engine has no name, because
/// saving and comparing need it; a learner cannot read it, so here it becomes a plain text.
/// Nothing in this file is written back, and the value editor keeps its exact text.
enum AnyNativeDisplayName {
    static func title(_ definition: AnyNativePropertyDefinition) -> String {
        if let name = nonempty(definition.raw["name"]?.string) { return name }
        if definition.key.ownerID == "any",
           let role = AnyDestinationCanonicalPropertyBinding.DerivedRole(rawValue: definition.key.propertyID) {
            return AnyNativeImportedPropertyDisplay.title(role, locale: .autoupdatingCurrent)
        }
        return AnyNativeDocumentCopy.text("Property without a name")
    }

    static func type(_ type: AnyNativePropertyOwner?) -> String {
        nonempty(type?.raw["name"]?.string) ?? AnyNativeDocumentCopy.text("Type without a name")
    }

    static func collection(_ collection: AnyNativePropertyOwner) -> String {
        nonempty(collection.raw["name"]?.string) ?? AnyNativeDocumentCopy.text("Collection without a name")
    }

    /// Nil means that the value is not made of ids and is shown as it always was.
    static func value(_ value: AnyJSON, of definition: AnyNativePropertyDefinition, accountID: String) -> String? {
        if definition.key.ownerID == "any", ["author", "modifiedBy"].contains(definition.key.propertyID) {
            return value.string.map { member($0, accountID: accountID) }
        }
        if definition.key.ownerID == "any", ["id", "spaceId"].contains(definition.key.propertyID) {
            return AnyNativeDocumentCopy.text("For the app's own use")
        }
        // The hierarchy keeps the parent document's id.
        if definition.key.propertyID == "parentId", let parent = value.string, !parent.isEmpty {
            return AnyNativeDocumentCopy.text("Linked documents: \(String(1))")
        }
        let items = value.array ?? [value], ids = items.compactMap(\.string)
        guard ids.count == items.count else { return nil }
        if definition.fileFormat != nil {
            return ids.isEmpty ? AnyNativeDocumentCopy.text("No value")
                : AnyNativeDocumentCopy.text("Attached files: \(String(ids.count))")
        }
        switch definition.xFormat?["type"]?.string {
        case "choice":
            guard !ids.isEmpty else { return AnyNativeDocumentCopy.text("No value") }
            let options = definition.xFormat?["options"]?.object
            return ids.map {
                nonempty(options?[$0]?["name"]?.string) ?? AnyNativeDocumentCopy.text("Option without a name")
            }.joined(separator: ", ")
        case "relation":
            return ids.isEmpty ? AnyNativeDocumentCopy.text("No value")
                : AnyNativeDocumentCopy.text("Linked documents: \(String(ids.count))")
        default:
            return nil
        }
    }

    /// The engine knows other members only by their account, so only "you" can be told apart.
    static func member(_ author: String, accountID: String) -> String {
        author.utf8.elementsEqual(accountID.utf8)
            ? AnyNativeDocumentCopy.text("You") : AnyNativeDocumentCopy.text("Space member")
    }

    private static func nonempty(_ value: String?) -> String? {
        guard let value, !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
        return value
    }
}
#endif
