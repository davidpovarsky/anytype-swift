// swift-tools-version: 6.0
import PackageDescription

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
