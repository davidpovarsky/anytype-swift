import XCTest
@testable import PinkhaAnyEngine

final class ManagedSourceRouteTests: XCTestCase {
    func testSourceRoutesAreExactAndKeepOriginalBoundRoutes() throws {
        let base = ["v1", "pinkha", "bound", "spaces", "space", "managed-sources"]
        for action in ["commit", "recover", "resolve"] {
            XCTAssertTrue(AnyNativeAccountRunBinding.isManagedSourceRoute(method:"POST",path:base+[action]))
            XCTAssertNoThrow(try AnyNativeAccountRunBinding.requireRoute(method:"POST",path:base+[action]))
            XCTAssertFalse(AnyNativeAccountRunBinding.isManagedSourceRoute(method:"GET",path:base+[action]))
        }
        XCTAssertNoThrow(try AnyNativeAccountRunBinding.requireRoute(method:"GET",path:base+["object","identity"]))
        for path in [base+["commit","extra"],base+["unknown"],base+["..","identity"],base+["id%2Fother","identity"],
                     ["v1","spaces","space","managed-sources","commit"]] {
            XCTAssertThrowsError(try AnyNativeAccountRunBinding.requireRoute(method:"POST",path:path))
        }
        XCTAssertThrowsError(try AnyNativeAccountRunBinding.requireRoute(method:"POST",path:base+["object","identity"]))
        XCTAssertNoThrow(try AnyNativeAccountRunBinding.requireRoute(method:"POST",
            path:["v1","pinkha","bound","spaces","space","managed-documents","object","mutations"]))
    }
}
