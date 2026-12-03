import XCTest
@testable import PinkhaAnyEngine

final class ManagedNativeRouteAdmissionTests: XCTestCase {
    private let root = ["v1", "pinkha", "bound", "spaces", "native-space", "managed-documents"]

    func testUnifiedManagedMutationAndHistoryRoutesAdmitOnlyTheirExactPOSTGrammar() {
        for suffix in [["native-object", "mutations"], ["native-object", "history", "query"],
                       ["native-object", "history", "view"]] {
            XCTAssertTrue(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "POST", path: root + suffix))
            for method in ["GET", "PUT", "PATCH", "DELETE"] {
                XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: method, path: root + suffix))
            }
            XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "POST", path: root + suffix + ["extra"]))
        }
    }

    func testUnifiedRoutesRetainBoundScopeComponentAndReservedCreationGuards() {
        let bad: [[String]] = [
            ["v1", "spaces", "native-space", "managed-documents", "native-object", "mutations"],
            ["v1", "pinkha", "spaces", "native-space", "managed-documents", "native-object", "mutations"],
            root + ["creations", "history", "query"], root + ["native-object", "history", "replace"],
            root + ["native-object", "history"], root + ["mutations"],
            root + ["native-object", "mutations", "query"],
            root + ["native-object", "history", "view", "extra"]
        ]
        for path in bad {
            XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "POST", path: path), "\(path)")
        }
        for component in ["", ".", "..", "object/other", "object%2fother", "object?query", "object#fragment", "אובייקט"] {
            XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "POST",
                path: root + [component, "mutations"]))
            var badSpace = root; badSpace[4] = component
            XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "POST",
                path: badSpace + ["native-object", "history", "query"]))
        }
    }
}
