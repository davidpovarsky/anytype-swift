import Foundation
import Services
import ProtobufMessages
import XCTest
@testable import Anytype

/// Original Services/protobuf fixtures. They do not invoke RPC or replace the
/// original App's owner, Context, engine, or mounted UI acceptance.
@MainActor
final class PinkhaNativeDocumentSearchTests: XCTestCase {
    func testOriginalNativeRequestBindsOneObjectAndSpaceWithoutChangingQueryBytes() throws {
        let query = "  שָׁלוֹם e\u{0301} 👩🏽‍💻  "
        let request = try PinkhaNativeDocumentSearch.request(spaceID: "space", objectID: "document", query: query)
        XCTAssertEqual(request.spaceId, "space")
        XCTAssertTrue(request.fullText.utf8.elementsEqual(query.utf8))
        XCTAssertEqual(request.offset, 0)
        XCTAssertEqual(request.limit, 1)
        XCTAssertEqual(request.filters, [
            SearchHelper.includeIdsFilter(["document"]),
            SearchHelper.spaceIdFilter("space"),
            SearchHelper.isDeletedFilter(isDeleted: false)
        ])
        XCTAssertTrue(request.sorts.isEmpty)
        XCTAssertTrue(request.keys.isEmpty)
        XCTAssertThrowsError(try PinkhaNativeDocumentSearch.request(spaceID: "", objectID: "document", query: query))
        XCTAssertThrowsError(try PinkhaNativeDocumentSearch.request(spaceID: "space", objectID: "", query: query))
        XCTAssertThrowsError(try PinkhaNativeDocumentSearch.request(spaceID: "space", objectID: "document", query: " \n"))
    }

    func testOriginalMetadataKeepsBlockIDsExcerptsAndUTF16RangesWithoutPropertySubstitution() throws {
        var first = SearchMeta()
        first.blockID = "original-block"
        first.highlight = "שָׁלוֹם 👩🏽‍💻"
        var good = Anytype_Model_Range()
        good.from = 0
        good.to = Int32(("שָׁלוֹם" as NSString).length)
        var negative = Anytype_Model_Range()
        negative.from = -1
        negative.to = 2
        first.highlightRanges = [good, negative]
        var second = first
        second.highlight = "another excerpt of the same block"
        var property = first
        property.blockID = ""
        property.relationKey = BundledPropertyKey.name.rawValue
        var empty = first
        empty.highlight = ""
        let before = [first, second, property, empty]
        let result = PinkhaNativeDocumentSearch.candidates(from: before)
        XCTAssertEqual(result.count, 2)
        guard result.count == 2 else { return }
        XCTAssertEqual(result.map(\.blockID), ["original-block", "original-block"])
        XCTAssertTrue(result[0].excerpt.utf8.elementsEqual(first.highlight.utf8))
        XCTAssertEqual(result[0].highlights, [NSRange(location: 0, length: Int(good.to))])
        XCTAssertEqual(result[1].excerpt, second.highlight)
        XCTAssertEqual(before, [first, second, property, empty])
    }
}
