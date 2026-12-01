import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost

final class ManagedEditorModeWireTests: XCTestCase {
    private func wire() throws -> AnyJSON {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "native-editor-mode-wire", withExtension: "json"))
        return try JSONDecoder().decode(AnyJSON.self, from: Data(contentsOf: url))
    }

    func testActualOriginalNativeWireKeepsModeIdentityAndFrontier() throws {
        let fixture = try wire()
        for (key, expected) in [("legacy", AnyManagedDocumentEditorMode.legacy),
                                ("structuralRequired", .structuralRequired)] {
            let value = try XCTUnwrap(fixture[key])
            let spaceID = try XCTUnwrap(value["spaceId"]?.string)
            let objectID = try XCTUnwrap(value["objectId"]?.string)
            let decoded = try AnyManagedDocumentEditorModeObservation.decode(value, spaceID: spaceID, objectID: objectID)
            XCTAssertEqual(decoded.mode, expected)
            XCTAssertEqual(decoded.spaceID, spaceID)
            XCTAssertEqual(decoded.objectID, objectID)
            XCTAssertEqual(decoded.nativeFrontier, try XCTUnwrap(value["nativeFrontier"]?.array).map { $0.string! })
            XCTAssertTrue(decoded.currentReaderCheckedAtObservation)
        }
    }

    func testNativeWireCannotChangeScopeFlagsOrFallbackToLegacy() throws {
        let fixture = try wire()
        let value = try XCTUnwrap(fixture["structuralRequired"])
        let spaceID = try XCTUnwrap(value["spaceId"]?.string)
        let objectID = try XCTUnwrap(value["objectId"]?.string)
        XCTAssertThrowsError(try AnyManagedDocumentEditorModeObservation.decode(value, spaceID: "other-space", objectID: objectID))
        XCTAssertThrowsError(try AnyManagedDocumentEditorModeObservation.decode(value, spaceID: spaceID, objectID: "other-object"))
        let changes: [(String, AnyJSON)] = [
            ("mode", .string("legacy")),
            ("mode", .string("future-mode")),
            ("contract", .string("unversioned")),
            ("currentReaderCheckedAtObservation", .bool(false)),
            ("hasStructuralControls", .bool(false)),
            ("nativeFrontier", .array([])),
            ("nativeFrontier", .array([.string("same-head"), .string("same-head")])),
            ("nativeFrontier", .array([.string("../not-a-native-id")]))
        ]
        for (field, changed) in changes {
            var fields = try XCTUnwrap(value.object)
            fields[field] = changed
            XCTAssertThrowsError(try AnyManagedDocumentEditorModeObservation.decode(.object(fields), spaceID: spaceID, objectID: objectID), field)
        }
    }
}
