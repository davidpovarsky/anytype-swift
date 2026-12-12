import XCTest
@testable import Anytype

/// These fixtures use the actual App property model and production projection.
/// Mounted router/Properties acceptance requires the original App graph.
@MainActor
final class PinkhaNativeBacklinksTests: XCTestCase {
    func testInstalledReadonlyBacklinksKeepNativeOptionsAndCount() throws {
        let options: [Property.Object.Option] = [
            .init(id: "live", icon: nil, title: "מָקוֹר English", type: "Page",
                  isArchived: false, isDeleted: false, editorScreenData: nil),
            .init(id: "archived", icon: nil, title: "ארכיון", type: "Page",
                  isArchived: true, isDeleted: false, editorScreenData: nil),
            .init(id: "deleted", icon: nil, title: "Deleted", type: "Page",
                  isArchived: true, isDeleted: true, editorScreenData: nil)
        ]
        let original = object(options: options)
        let result = try PinkhaNativeBacklinks.installedProperty(in: properties(installed: [.object(original)]))
        XCTAssertEqual(result, original)
        XCTAssertEqual(result.selectedObjects.map(\.id), ["live", "archived", "deleted"])
        XCTAssertEqual(result.selectedObjects.count, 3,
                       "The sidebar uses resolved original options, not a new global count")
    }

    func testSystemOnlyDeletedOnlyAndAbsentPropertiesAreNotRoutable() {
        let backlink = Property.object(object())
        for value in [properties(), properties(system: [backlink]), properties(deleted: [backlink])] {
            XCTAssertThrowsError(try PinkhaNativeBacklinks.installedProperty(in: value))
        }
    }

    func testInvalidFirstInstalledPropertyCannotFallThroughToAnotherMatch() {
        let valid = Property.object(object(id: "second"))
        for invalid in [object(editable: true), object(deleted: true), object(id: "")] {
            XCTAssertThrowsError(try PinkhaNativeBacklinks.installedProperty(
                in: properties(installed: [.object(invalid), valid])))
        }
        XCTAssertThrowsError(try PinkhaNativeBacklinks.installedProperty(
            in: properties(installed: [.object(object(key: "links"))])))
        XCTAssertThrowsError(try PinkhaNativeBacklinks.installedProperty(
            in: properties(installed: [.object(object(key: "Backlinks"))])))
    }

    func testCapturedPropertyIDCannotRetargetAfterNativeReplacement() throws {
        let original = properties(installed: [.object(object(id: "original"))])
        XCTAssertEqual(try PinkhaNativeBacklinks.installedProperty(in: original, matchingID: "original").id,
                       "original")
        XCTAssertThrowsError(try PinkhaNativeBacklinks.installedProperty(
            in: properties(installed: [.object(object(id: "replacement"))]), matchingID: "original"))
        XCTAssertThrowsError(try PinkhaNativeBacklinks.installedProperty(
            in: properties(installed: [.object(object(id: "replacement")), .object(object(id: "original"))]),
            matchingID: "original"), "The original router consumes the first matching key")
        let composed = "property-é"
        let decomposed = "property-e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertFalse(composed.utf8.elementsEqual(decomposed.utf8))
        XCTAssertThrowsError(try PinkhaNativeBacklinks.installedProperty(
            in: properties(installed: [.object(object(id: decomposed))]), matchingID: composed))
    }

    func testCurrentNativeOptionRefreshDoesNotChangePropertyIdentity() throws {
        let old = object()
        let current = object(options: [.init(id: "new-source", icon: nil, title: "מקור שנוסף",
            type: "Page", isArchived: false, isDeleted: false, editorScreenData: nil)])
        let result = try PinkhaNativeBacklinks.installedProperty(
            in: properties(installed: [.object(current)]), matchingID: old.id)
        XCTAssertEqual(result, current)
        XCTAssertEqual(result.selectedObjects.map(\.id), ["new-source"])
        XCTAssertTrue(old.selectedObjects.isEmpty)
    }

    private func object(id: String = "native-backlinks", key: String = "backlinks",
                        editable: Bool = false, deleted: Bool = false,
                        options: [Property.Object.Option] = []) -> Property.Object {
        .init(id: id, key: key, name: "Backlinks", isFeatured: false,
              isEditable: editable, canBeRemovedFromObject: false, isDeleted: deleted,
              selectedObjects: options, limitedObjectTypes: [])
    }

    private func properties(installed: [Property] = [], system: [Property] = [],
                            deleted: [Property] = []) -> ParsedProperties {
        .init(featuredProperties: [], sidebarProperties: installed, hiddenProperties: [],
              conflictedProperties: [], deletedProperties: deleted, systemProperties: system,
              legacyFeaturedProperties: [])
    }
}
