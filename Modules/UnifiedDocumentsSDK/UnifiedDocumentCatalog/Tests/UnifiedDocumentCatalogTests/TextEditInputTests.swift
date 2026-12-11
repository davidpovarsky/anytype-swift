import Foundation
import UnifiedDocumentCatalog
import XCTest

final class TextEditInputTests: XCTestCase {
    func testExactUTF8LimitIncludingMultibyteAndEmptyReplacement() {
        let operation = UUID()
        let boundary = String(repeating: "א", count: 32_768)
        XCTAssertTrue(UnifiedTextEditInput.accepts("", operationID: operation))
        XCTAssertTrue(UnifiedTextEditInput.accepts(boundary, operationID: operation))
        XCTAssertFalse(UnifiedTextEditInput.accepts(boundary + "a", operationID: operation))
    }

    func testRejectsEmbeddedNULAndZeroOperationID() throws {
        let zero = try XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000000"))
        XCTAssertFalse(UnifiedTextEditInput.accepts("a\0b", operationID: UUID()))
        XCTAssertFalse(UnifiedTextEditInput.accepts("text", operationID: zero))
    }
}
