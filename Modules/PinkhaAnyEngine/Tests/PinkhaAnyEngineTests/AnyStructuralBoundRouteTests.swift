import Foundation
import XCTest
@testable import PinkhaAnyEngine

final class AnyStructuralBoundRouteTests: XCTestCase {
    func testOnlyExactStructuralRolesAreAdmittedUnderTheExistingRunBinding() throws {
        let base = ["v1","pinkha","bound","spaces","space","objects","object","structural"]
        try AnyNativeAccountRunBinding.requireRoute(method: "GET", path: base + ["capabilities"])
        for role in ["discover","read","keyboard/capture","activation/capture","activation/prepare","activation/commit",
                     "activation/status","epoch/prepare","epoch/commit","epoch/status","group/prepare","group/commit",
                     "group/status","inverse/read","inverse/capture"] {
            try AnyNativeAccountRunBinding.requireRoute(method: "POST", path: base + role.split(separator: "/").map(String.init))
        }
        for (method, path) in [
            ("PATCH", base + ["group","commit"]), ("GET", base + ["read"]),
            ("POST", base + ["capabilities"]), ("POST", base + ["group","commit","extra"]),
            ("POST", ["v1","spaces","space","objects","object","structural","group","commit"]),
            ("POST", ["v1","pinkha","bound","spaces","..","objects","object","structural","read"]),
            ("POST", base + ["legacy-patch"])
        ] {
            XCTAssertThrowsError(try AnyNativeAccountRunBinding.requireRoute(method: method, path: path))
        }
    }
}
