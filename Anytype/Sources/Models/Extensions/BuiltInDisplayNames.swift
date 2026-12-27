import Foundation
import PinkhaKit
import Services

// Names for display only. Saving and comparison keep using the stored `name`.
// A list that is filtered on the screen uses `matchesSearch`, which finds both names.

extension PropertyDetails {
    var displayName: String { PropertyItemModel.displayName(key: key, stored: name) }

    func matchesSearch(_ text: String) -> Bool {
        displayName.localizedStandardContains(text) || name.localizedStandardContains(text)
    }
}

extension Property {
    var displayName: String { PropertyItemModel.displayName(key: key, stored: name) }
}

extension PropertyItemModel {
    var displayName: String { Self.displayName(key: key, stored: name) }

    static func displayName(key: String, stored: String) -> String {
        let shown = PinkhaBuiltInName.property(key, stored: stored)
        guard shown == stored, key == BundledPropertyKey.tag.rawValue, stored == "Tag" else { return shown }
        // Anytype already has this name in its other languages. Some have only a counted
        // form ("1 Тэг"), which is not a name.
        let translated = Loc.tag(1)
        return translated.contains(where: \.isNumber) ? stored : translated
    }
}

extension ObjectTypeUniqueKey {
    func displayName(stored: String, form: PinkhaBuiltInName.Form = .one) -> String {
        PinkhaBuiltInName.type(value.replacingOccurrences(of: "ot-", with: "", options: .anchored),
                               stored: stored, form: form)
    }
}

extension ObjectDetails {
    /// `title`, except that an object which is itself a built-in type or property is translated.
    var displayTitle: String { builtInTitle(title, form: .one) }

    /// `pluralTitle` is the singular name when there is no plural one. A plural that the
    /// user chose is shown as it is, also when it equals the engine's singular name.
    var pluralDisplayTitle: String { builtInTitle(pluralTitle, form: pluralName.isEmpty ? .one : .many) }

    func matchesSearch(_ text: String) -> Bool {
        displayTitle.localizedStandardContains(text) || title.localizedStandardContains(text)
    }

    private func builtInTitle(_ stored: String, form: PinkhaBuiltInName.Form) -> String {
        switch resolvedLayoutValue {
        case .objectType: uniqueKeyValue.displayName(stored: stored, form: form)
        case .relation: PropertyItemModel.displayName(key: relationKey, stored: stored)
        default: stored
        }
    }
}
