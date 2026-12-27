#if canImport(SwiftUI)
import Foundation
import Testing
import PinkhaAnyEngine
import PinkhaKit
@testable import PinkhaAnyHost
@testable import PinkhaAnyUI

@Suite("Screens show names, never ids")
struct AnyNativeDisplayNameTests {
    private let account = "A9rLkVfXq2ZtW7mNcYb4HdEs"
    private let optionID = "bafyreib5q2k7zxw4tractateoptionpqrstuvwxyzabcdefghijklmnopq"

    private func definition(owner: String = "owner", id: String = "bafyreifieldtractate42", name: String? = nil,
                            format: [String: AnyJSON]? = nil) throws -> AnyNativePropertyDefinition {
        var raw: [String: AnyJSON] = ["id": .string(id), "kind": .string("array")]
        if let name { raw["name"] = .string(name) }
        if let format { raw["xFormat"] = .object(format) }
        return try .init(ownerID: owner, raw: .object(raw))
    }

    @Test("A field without a name does not show its id, and the stored definition is unchanged")
    func fieldTitles() throws {
        let unnamed = try definition(), named = try definition(name: "מסכת")
        #expect(AnyNativeDisplayName.title(named) == "מסכת")
        #expect(!AnyNativeDisplayName.title(unnamed).contains("bafyrei"))
        #expect(!AnyNativeDisplayName.title(unnamed).isEmpty)
        #expect(unnamed.name == "bafyreifieldtractate42")
    }

    @Test("Choices show the names of their options")
    func choices() throws {
        let field = try definition(format: ["type": .string("choice"), "options": .object([
            optionID: .object(["name": .string("בבא מציעא")]), "second": .object(["name": .string("")])])])
        #expect(AnyNativeDisplayName.value(.array([.string(optionID)]), of: field, accountID: account) == "בבא מציעא")
        for missing in ["second", "bafyreideletedoption"] {
            let shown = try #require(AnyNativeDisplayName.value(.array([.string(missing)]), of: field, accountID: account))
            #expect(!shown.contains(missing) && !shown.isEmpty)
        }
    }

    @Test("Linked documents and authors do not show their ids")
    func linksAndAuthors() throws {
        let links = try definition(format: ["type": .string("relation")])
        let shown = try #require(AnyNativeDisplayName.value(.array([.string("any://space/object1")]), of: links, accountID: account))
        #expect(!shown.contains("object1") && shown.contains("1"))
        let parent = AnyNativeDisplayName.value(.string(optionID), of: try definition(id: "parentId"), accountID: account)
        #expect(parent?.contains(optionID) == false)
        let author = try definition(owner: "any", id: "author")
        let own = try #require(AnyNativeDisplayName.value(.string(account), of: author, accountID: account))
        let other = try #require(AnyNativeDisplayName.value(.string("account-2"), of: author, accountID: account))
        #expect(own != other && !own.contains(account) && !other.contains("account-2"))
    }

    @Test("Other values stay as they are")
    func otherValues() throws {
        #expect(AnyNativeDisplayName.value(.array([.string("רש״י")]), of: try definition(), accountID: account) == nil)
        #expect(AnyNativeDisplayName.value(.array([.integer(4)]), of: try definition(format: ["type": .string("choice")]),
                                           accountID: account) == nil)
    }

    @Test("An imported author shows a text when only its id was captured")
    func importedAuthor() {
        let id = "_participant_bafyreispace_A9rLkVfXq2ZtW7mNcYb4HdEs"
        let hebrew = Locale(identifier: "he")
        let shown = AnyNativeImportedPropertyDisplay.value(.init(role: .author, originalValue: .string(id)), locale: hebrew)
        // The bundle picks the language, not the locale argument, so the text is not compared to one language.
        #expect(shown == AnyNativeImportedPropertyDisplay.text("Name was not imported", locale: hebrew))
        #expect(!shown.isEmpty && !shown.contains(id))
        #expect(AnyNativeImportedPropertyDisplay.value(.init(role: .modifiedBy, originalValue: .array([.string(id)])), locale: hebrew) == shown)
        #expect(AnyNativeImportedPropertyDisplay.value(.init(role: .author, originalValue: .string("historical-participant")), locale: hebrew) == shown)
    }

    @Test("The object's own id and its space are not printed")
    func technicalFields() throws {
        for field in ["id", "spaceId"] {
            let shown = AnyNativeDisplayName.value(.string(optionID), of: try definition(owner: "any", id: field), accountID: account)
            #expect(shown?.contains(optionID) == false)
        }
    }

    @Test("Only the screen replaces a source without a name; exports and search keep its identity")
    func sourcesOnScreen() {
        func item(_ key: String, english: String? = nil) -> TorahAssociationItem {
            .init(kind: .ref, role: .context, providerID: "sefaria", externalID: key, canonicalKey: key, labelHe: "", labelEn: english)
        }
        let hebrew = Locale(identifier: "he"), id = "bafyreib5q2k7zxw4tractateoptionpqrstuvwxyzabcdefghijklmnopq"
        #expect(TorahAssociationDisplayFormatter.screenLabel(for: item(id), locale: hebrew) == "מקור ללא שם")
        #expect(TorahAssociationDisplayFormatter.screenLabel(for: item(id, english: id), locale: hebrew) == "מקור ללא שם")
        #expect(TorahAssociationDisplayFormatter.screenLabel(for: item("Genesis 1:1"), locale: hebrew) == "Genesis 1:1")
        #expect(TorahAssociationDisplayFormatter.label(for: item(id), locale: hebrew) == id)
    }

    @Test("References that can be read are kept")
    func references() {
        for readable in ["Genesis 1:1", "Shulchan_Arukh_Orach_Chayim_1", "SeferHaMitzvotRambam123", "laws-of-returning-lost-objects-2", "ברכות ב א"] {
            #expect(!TorahReadableIdentity.isOpaque(readable))
        }
        for opaque in ["anytype-note:x", "bafyreib5q2k7zxw4tractateoptionpqrstuvwxyzabcdefghijklmnopq", "0F8FAD5B-D9CB-469F-A165-70867728950E"] {
            #expect(TorahReadableIdentity.isOpaque(opaque))
            #expect(TorahReadableIdentity.shown(opaque, locale: Locale(identifier: "he")) == "מקור ללא שם")
        }
    }
}
#endif
