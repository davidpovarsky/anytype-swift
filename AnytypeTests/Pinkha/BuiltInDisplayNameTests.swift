import AnytypeCore
import Loc
import PinkhaKit
import Services
import Testing
@testable import Anytype

@Suite("Names shown for built-in types and properties")
struct BuiltInDisplayNameTests {
    @Test("A built-in type is shown in Hebrew, singular and plural")
    func types() {
        #expect(PinkhaBuiltInName.type("page", stored: "Page", hebrew: true) == "דף")
        #expect(PinkhaBuiltInName.type("page", stored: "Pages", form: .many, hebrew: true) == "דפים")
        #expect(PinkhaBuiltInName.type("page", stored: "Page", hebrew: false) == "Page")
    }

    @Test("A renamed type, a custom type and an unknown key keep the stored name")
    func storedNamesWin() {
        #expect(PinkhaBuiltInName.type("page", stored: "מאמר", hebrew: true) == "מאמר")
        #expect(PinkhaBuiltInName.type("page", stored: "My Page", hebrew: true) == "My Page")
        #expect(PinkhaBuiltInName.type("65f0c0", stored: "Page", hebrew: true) == "Page")
        #expect(PinkhaBuiltInName.property("custom", stored: "Tag", hebrew: true) == "Tag")
        #expect(PinkhaBuiltInName.property("tag", stored: "", hebrew: true) == "")
    }

    @Test("Built-in properties are shown in Hebrew", arguments: [
        ("tag", "Tag", "תגית"), ("createdDate", "Creation date", "תאריך יצירה"), ("creator", "Created by", "נוצר על ידי")
    ])
    func properties(key: String, stored: String, hebrew: String) {
        #expect(PinkhaBuiltInName.property(key, stored: stored, hebrew: true) == hebrew)
        #expect(PinkhaBuiltInName.property(key, stored: stored, hebrew: false) == stored)
    }

    @Test("The stored names are not changed, and Tag keeps Anytype's own translations")
    func modelsKeepStoredNames() {
        let item = PropertyItemModel.tag(Property.Tag(
            id: "tag", key: "tag", name: "Tag",
            isFeatured: true, isEditable: true,
            canBeRemovedFromObject: true, isDeleted: false,
            selectedTags: []
        ))
        #expect(item.name == "Tag")
        let translated = Loc.tag(1)
        let original = translated.contains(where: \.isNumber) ? "Tag" : translated
        #expect(item.displayName == (PinkhaBuiltInName.isHebrew ? "תגית" : original))
        #expect(PropertyItemModel.displayName(key: "tag", stored: "Topics") == "Topics")

        let type = ObjectDetails(id: "type", values: [
            BundledPropertyKey.name.rawValue: "Page".protobufValue,
            BundledPropertyKey.pluralName.rawValue: "Pages".protobufValue,
            BundledPropertyKey.uniqueKey.rawValue: "ot-page".protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: DetailsLayout.objectType.rawValue.protobufValue
        ])
        let model = ObjectType(details: type)
        #expect(model.name == "Page" && model.pluralName == "Pages")
        #expect(model.displayName == PinkhaBuiltInName.type("page", stored: "Page"))
        #expect(type.displayTitle == PinkhaBuiltInName.type("page", stored: "Page"))
        #expect(model.pluralDisplayName == PinkhaBuiltInName.type("page", stored: "Pages", form: .many))
        #expect(type.homePickerTitle == PinkhaBuiltInName.type("page", stored: "Pages", form: .many))
        let page = ObjectDetails(id: "page", values: [BundledPropertyKey.name.rawValue: "Pages".protobufValue])
        #expect(page.homePickerTitle == "Pages")
        #expect(ObjectDetails(id: "empty", values: [:]).homePickerTitle == Loc.untitled)
    }

    @Test("A list can be searched by the shown name and by the stored one", arguments: ["תאריך", "Creation"])
    @MainActor
    func searchFindsBothNames(query: String) async {
        let model = SimpleSearchListViewModel(items: [
            SimpleSearchListItem(icon: nil, title: "תאריך יצירה", storedTitle: "Creation date", onTap: {}),
            SimpleSearchListItem(icon: nil, title: "מסכת", onTap: {})
        ])
        model.searchText = query
        await model.search()
        #expect(model.searchedItems.map(\.title) == ["תאריך יצירה"])
    }

    @Test("Loaded types and properties are found by the shown name and by the stored one")
    func loadedNamesAreFoundBothWays() {
        let type = ObjectDetails(id: "type", values: [
            BundledPropertyKey.name.rawValue: "Page".protobufValue,
            BundledPropertyKey.uniqueKey.rawValue: "ot-page".protobufValue,
            BundledPropertyKey.resolvedLayout.rawValue: DetailsLayout.objectType.rawValue.protobufValue
        ])
        #expect(type.matchesSearch("page") && type.matchesSearch(type.displayTitle))
        let property = PropertyDetails(details: ObjectDetails(id: "property", values: [
            BundledPropertyKey.name.rawValue: "Creation date".protobufValue,
            BundledPropertyKey.relationKey.rawValue: "createdDate".protobufValue
        ]))
        #expect(property.matchesSearch("creation") && property.matchesSearch(property.displayName))
        #expect(!property.matchesSearch("no such name"))
        if PinkhaBuiltInName.isHebrew {
            #expect(type.matchesSearch("דף") && property.matchesSearch("יצירה"))
        }
    }

    @Test("A plural that equals the engine's singular name is the user's own")
    func chosenPluralWins() {
        func title(plural: String) -> String {
            ObjectDetails(id: "type", values: [
                BundledPropertyKey.name.rawValue: "Page".protobufValue,
                BundledPropertyKey.pluralName.rawValue: plural.protobufValue,
                BundledPropertyKey.uniqueKey.rawValue: "ot-page".protobufValue,
                BundledPropertyKey.resolvedLayout.rawValue: DetailsLayout.objectType.rawValue.protobufValue
            ]).pluralDisplayTitle
        }
        #expect(title(plural: "Page") == "Page")
        #expect(title(plural: "Pages") == PinkhaBuiltInName.type("page", stored: "Pages", form: .many))
        #expect(title(plural: "") == PinkhaBuiltInName.type("page", stored: "Page"))
    }
}
