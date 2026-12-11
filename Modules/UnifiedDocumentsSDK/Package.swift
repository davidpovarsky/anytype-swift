// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedDocumentsSDK",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "UnifiedDocumentsSDK", targets: ["UnifiedDocumentsSDK"])],
    dependencies: [
        .package(path: "UnifiedDocumentCatalog"),
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        // Root constraints survive SwiftPM product-based pruning of transitive packages.
        .package(url: "https://github.com/apple/swift-asn1.git", exact: "1.7.6")
    ],
    targets: [
        .target(name: "UnifiedDocumentsSDK", dependencies: [
            "UnifiedDocumentCatalog", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration"
        ]),
        .testTarget(name: "UnifiedDocumentsSDKTests", dependencies: ["UnifiedDocumentsSDK", "UnifiedDocumentCatalog"]),
        .testTarget(name: "UnifiedDocumentsSDKPublicAPITests", dependencies: ["UnifiedDocumentsSDK"])
    ]
)
