import XCTest
import UIKit
import UniformTypeIdentifiers
import AnytypeCore
@testable import SharedContentManager

@MainActor
final class SharedTextRepresentationTests: XCTestCase {
    func testRegisteredNSStringRetainsEveryUnicodeScalar() async throws {
        let text = "שָׁלוֹם e\u{0301} 👩🏽‍💻\nמקור שני"
        let provider = NSItemProvider()
        provider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
            completion(NSString(string: text), nil)
            return Progress(totalUnitCount: 1)
        }
        try await assertImportedText(provider, equals: text)
    }

    func testNativeUTF8AndUTF16RepresentationsRetainExactText() async throws {
        let text = "אֱמֶת e\u{0301} 👩🏽‍💻\nSecond source"
        let representations: [(String, Data)] = [
            (UTType.utf8PlainText.identifier, Data(text.utf8)),
            (UTType.utf16ExternalPlainText.identifier, try XCTUnwrap(text.data(using: .utf16)))
        ]
        for (identifier, bytes) in representations {
            let provider = NSItemProvider()
            provider.registerDataRepresentation(forTypeIdentifier: identifier, visibility: .all) { completion in
                completion(bytes, nil)
                return Progress(totalUnitCount: 1)
            }
            try await assertImportedText(provider, equals: text)
        }
    }

    private func assertImportedText(_ provider: NSItemProvider, equals expected: String) async throws {
        let root = FileManager.default.temporaryDirectory.resolvingSymlinksInPath()
            .appendingPathComponent("OriginalShareTextTests-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let importer = SharedContentImporter(sharedFileStorage: SharedFileStorage(groupContainerURL: root))
        let result = try await importer.importData(items: SafeSendable(value: [provider]))
        XCTAssertEqual(result.count, 1)
        guard case .text(let actual)? = result.first else { return XCTFail("Native text representation was lost") }
        XCTAssertEqual(Array(actual.unicodeScalars), Array(expected.unicodeScalars))
        XCTAssertEqual(Data(actual.utf8), Data(expected.utf8))
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent("Library/Caches/SharedContent").path))
    }
}
