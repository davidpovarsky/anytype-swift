// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedDocumentsMigration",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "UnifiedDocumentsMigration", targets: ["UnifiedDocumentsMigration"])],
    dependencies: [
        .package(path: "../UnifiedDocumentsSDK"),
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration")
    ],
    targets: [
        .target(name: "UnifiedDocumentsMigration", dependencies: [
            "UnifiedDocumentsSDK", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration"
        ]),
        .testTarget(name: "UnifiedDocumentsMigrationTests", dependencies: [
            "UnifiedDocumentsMigration", "PinkhaAnyHost"
        ])
    ]
)
