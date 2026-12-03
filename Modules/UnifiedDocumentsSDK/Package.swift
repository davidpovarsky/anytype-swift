// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedDocumentsSDK",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "UnifiedDocumentsSDK", targets: ["UnifiedDocumentsSDK"])],
    dependencies: [
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration")
    ],
    targets: [
        .target(name: "UnifiedDocumentsSDK", dependencies: [
            "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration"
        ]),
        .testTarget(name: "UnifiedDocumentsSDKTests", dependencies: ["UnifiedDocumentsSDK"]),
        .testTarget(name: "UnifiedDocumentsSDKPublicAPITests", dependencies: ["UnifiedDocumentsSDK"])
    ]
)
