import Foundation
import Testing

@testable import Anytype

/// The sidebar speaks to learners: editor jargon came back several times through new strings.
struct PinkhaSidebarWordingTests {
    @Test(arguments: ["PinkhaAuthoringSidebar", "PinkhaHeartAuthoring", "PinkhaSemanticAnchors"])
    func hebrewAvoidsEditorJargon(table: String) throws {
        let values = try hebrewTexts(table: table, in: .main)
        for word in ["בלוק", "מופע", "עוגן", "עוגנ", "שיוך", "שיוכ", "ההורה"] {
            #expect(values.filter { $0.contains(word) } == [])
        }
    }

    /// The owner chose one word for a space. The upstream texts mixed it with a second one.
    @Test(arguments: ["UI", "Workspace"])
    func aSpaceHasOneName(table: String) throws {
        let url = try #require(Bundle.main.url(forResource: "Loc_Loc", withExtension: "bundle"))
        let values = try hebrewTexts(table: table, in: #require(Bundle(url: url)))
        #expect(values.filter { $0.contains("ערוץ") || $0.contains("ערוצ") } == [])
    }

    private func hebrewTexts(table: String, in bundle: Bundle) throws -> [String] {
        let folder = try #require(bundle.url(forResource: "he", withExtension: "lproj"))
        var values: [String] = []
        if let strings = NSDictionary(contentsOf: folder.appending(path: "\(table).strings")) {
            values += strings.allValues.compactMap { $0 as? String }
        }
        if let plurals = NSDictionary(contentsOf: folder.appending(path: "\(table).stringsdict")) {
            values += plurals.allValues.map { String(describing: pluralTexts($0)) }
        }
        #expect(!values.isEmpty)
        return values
    }

    private func pluralTexts(_ value: Any) -> [String] {
        if let text = value as? String { return [text] }
        return (value as? [String: Any])?.values.flatMap(pluralTexts) ?? []
    }
}
