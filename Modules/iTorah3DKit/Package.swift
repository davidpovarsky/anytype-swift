// swift-tools-version: 6.0
import PackageDescription
let package = Package(
    name: "iTorah3DKit",
    platforms: [.iOS(.v18), .macOS(.v15)],
    products: [
        .library(name: "iTorah3DKit", targets: ["iTorah3DKit"]),
        .library(name: "iTorah3DApple", targets: ["iTorah3DApple"])
    ],
    dependencies: [.package(path: "../iTorahBoardKit")],
    targets: [
        .target(name: "iTorah3DKit", dependencies: ["iTorahBoardKit"]),
        .target(name: "iTorah3DApple", dependencies: ["iTorah3DKit", "iTorahBoardKit"]),
        .testTarget(name: "iTorah3DKitTests", dependencies: ["iTorah3DKit","iTorahBoardKit"]),
        .testTarget(name: "iTorah3DAppleTests", dependencies: ["iTorah3DApple","iTorah3DKit","iTorahBoardKit"])
    ]
)
