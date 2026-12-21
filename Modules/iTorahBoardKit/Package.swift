// swift-tools-version: 6.0
import PackageDescription
import Foundation

let package = Package(
    name: "iTorahBoardKit",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [
        .library(name: "iTorahBoardKit", targets: ["iTorahBoardKit"]),
        .library(name: "iTorahBoardApple", targets: ["iTorahBoardApple"])
    ],
    targets: [
        .target(name: "iTorahBoardKit"),
        .target(name: "iTorahBoardApple", dependencies: ["iTorahBoardKit"]),
        .testTarget(name: "iTorahBoardKitTests", dependencies: ["iTorahBoardKit"]),
        .testTarget(name: "iTorahBoardAppleTests", dependencies: ["iTorahBoardApple"])
    ]
)

if ProcessInfo.processInfo.environment["BOARD_LOOPBACK_TEST"] == "1" {
    package.targets.append(.executableTarget(name: "BoardLiveTest",
        dependencies: ["iTorahBoardKit", "iTorahBoardApple"], path: "Integration/BoardLiveTest"))
}
