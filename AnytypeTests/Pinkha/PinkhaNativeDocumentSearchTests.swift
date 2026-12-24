import Foundation
import Services
import PinkhaKit
import XCTest
@testable import Anytype

/// The original block container and traversal. Opening the search and moving to a
/// match in the mounted editor are checked in the app.
@MainActor
final class PinkhaNativeDocumentSearchTests: XCTestCase {
    func testEveryTextBlockIsSearchedInDocumentOrderIncludingNestedOnes() async throws {
        let container = container()
        let blocks = try PinkhaNativeDocumentSearch.textBlocks(rootID: "root", container: container,
            showsDescription: false)
        XCTAssertEqual(blocks.map(\.id), ["root", "title", "first", "nested", "last"])
        let found = try await PinkhaDocumentTextSearch.candidates(for: "דברים", in: blocks)
        XCTAssertEqual(found.map(\.blockID), ["first", "nested", "last"])
    }

    func testTheDescriptionIsSearchedOnlyWhenTheEditorShowsIt() throws {
        let blocks = try PinkhaNativeDocumentSearch.textBlocks(rootID: "root", container: container(),
            showsDescription: true)
        XCTAssertEqual(blocks.map(\.id), ["root", "title", "description", "first", "nested", "last"])
    }

    private func container() -> InfoContainer {
        let container = InfoContainer()
        container.add(block("root", .text(.empty(contentType: .title)),
            children: ["title", "description", "first", "line", "last"]))
        container.add(block("title", .text(.plain("הלכות שבת", contentType: .title))))
        container.add(block("description", .text(.plain("דברים שלא מוצגים", contentType: .description))))
        container.add(block("first", .text(.plain("דברים בעניין", contentType: .text)), children: ["nested"]))
        container.add(block("nested", .text(.plain("עוד דְּבָרִים", contentType: .text))))
        container.add(block("line", .divider(.init(style: .line))))
        container.add(block("last", .text(.plain("סוף דברים", contentType: .text))))
        return container
    }

    private func block(_ id: String, _ content: BlockContent, children: [String] = []) -> BlockInformation {
        .init(id: id, content: content, backgroundColor: nil, horizontalAlignment: .left,
            childrenIds: children, configurationData: .init(parentId: nil, backgroundColor: nil), fields: [:])
    }
}
