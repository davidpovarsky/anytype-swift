// swift-tools-version: 6.0
import PackageDescription
import Foundation
let documents = ProcessInfo.processInfo.environment["ITORAH_UNIFIED_BOARD_DOCUMENTS_PATH"]
let package = Package(
    name: "iTorah3DKit",
    platforms: [.iOS(.v18), .macOS(.v15)],
    products: (documents == nil ? [] : [
        Product.library(name: "UnifiedSceneDocuments", targets: ["UnifiedSceneDocuments"])
    ]) + [
        .library(name: "iTorah3DKit", targets: ["iTorah3DKit"]),
        .library(name: "iTorah3DApple", targets: ["iTorah3DApple"])
    ],
    dependencies: [.package(path: "../iTorahBoardKit")] +
        (documents.map { [Package.Dependency.package(path: $0)] } ?? []),
    targets: (documents == nil ? [] : [
        Target.target(name: "UnifiedSceneDocuments", dependencies: [
            "iTorah3DKit","iTorahBoardKit",.product(name: "UnifiedBoardDocuments", package: "UnifiedBoardDocuments")
        ])
    ]) + [
        .executableTarget(name: "SceneExchange", dependencies: ["iTorah3DApple","iTorah3DKit","iTorahBoardKit"], path: "Acceptance"),
        .target(name: "iTorah3DKit", dependencies: ["iTorahBoardKit"]),
        .target(name: "iTorah3DApple", dependencies: ["iTorah3DKit", "iTorahBoardKit"]),
        .testTarget(name: "iTorah3DKitTests", dependencies: ["iTorah3DKit","iTorahBoardKit"]),
        .testTarget(name: "iTorah3DAppleTests", dependencies: ["iTorah3DApple","iTorah3DKit","iTorahBoardKit"])
    ]
)
