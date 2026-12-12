import Foundation
@testable import UnifiedDocumentsSDK
import XCTest

final class TextEditInputTests: XCTestCase {
    func testExactUTF8LimitIncludingMultibyteAndEmptyReplacement() {
        XCTAssertTrue(UnifiedTextEditInput.acceptsOperationID(UUID()))
        let boundary = String(repeating: "א", count: 32_768)
        XCTAssertTrue(UnifiedTextEditInput.acceptsText(""))
        XCTAssertTrue(UnifiedTextEditInput.acceptsText(boundary))
        XCTAssertFalse(UnifiedTextEditInput.acceptsText(boundary + "a"))
    }

    func testRejectsEmbeddedNULAndZeroOperationID() throws {
        let zero = try XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000000"))
        XCTAssertFalse(UnifiedTextEditInput.acceptsText("a\0b"))
        XCTAssertFalse(UnifiedTextEditInput.acceptsOperationID(zero))
    }
}
