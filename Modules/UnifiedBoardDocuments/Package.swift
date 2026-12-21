// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedBoardDocuments",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "UnifiedBoardDocuments", targets: ["UnifiedBoardDocuments"])],
    dependencies: [
        .package(path: "../UnifiedDocumentsSDK"),
        .package(path: "../iTorahBoardKit"),
        .package(path: "../PinkhaAnyEngine")
    ],
    targets: [
        .target(name: "UnifiedBoardDocuments", dependencies: [
            "UnifiedDocumentsSDK", "iTorahBoardKit", "PinkhaAnyEngine"
        ])
    ]
)
