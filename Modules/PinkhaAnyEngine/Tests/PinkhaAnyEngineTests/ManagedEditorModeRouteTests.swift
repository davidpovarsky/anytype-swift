import XCTest
@testable import PinkhaAnyEngine

final class ManagedEditorModeRouteTests: XCTestCase {
    func testOnlyExactBoundReadRouteAdmitsModeObservation() {
        let route = ["v1", "pinkha", "bound", "spaces", "native-space", "managed-documents", "native-root", "editor-mode"]
        XCTAssertTrue(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: route))
        for method in ["POST", "PUT", "PATCH", "DELETE"] {
            XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: method, path: route))
        }
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: route + ["legacy"]))
        var foreignShape = route
        foreignShape[3] = "other"
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: foreignShape))
        var traversal = route
        traversal[6] = "../native-root"
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: traversal))
        var encoded = route
        encoded[6] = "%2e%2e"
        XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET", path: encoded))
    }
}
