import Loc
import Services
import Testing
@testable import Anytype

@Suite("Name shown for an empty featured property")
struct PropertyFeaturedPlaceholderNameTests {
    @Test("Only the built-in Tag property with its original name is translated")
    func builtInTagOnly() {
        let translated = Loc.tag(1)
        let expected = translated.contains(where: \.isNumber) ? "Tag" : translated
        #expect(item(key: "tag", name: "Tag").featuredPlaceholderName == expected)
        #expect(item(key: "tag", name: "Tag").name == "Tag")
        #expect(item(key: "tag", name: "Topics").featuredPlaceholderName == "Topics")
        #expect(item(key: "custom", name: "Tag").featuredPlaceholderName == "Tag")
    }

    private func item(key: String, name: String) -> PropertyItemModel {
        .tag(Property.Tag(
            id: key, key: key, name: name,
            isFeatured: true, isEditable: true,
            canBeRemovedFromObject: true, isDeleted: false,
            selectedTags: []
        ))
    }
}
