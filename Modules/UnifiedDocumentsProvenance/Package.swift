// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedDocumentsProvenance",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "UnifiedDocumentsProvenance", targets: ["UnifiedDocumentsProvenance"])],
    dependencies: [
        .package(path: "../UnifiedDocumentsSDK"),
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine")
    ],
    targets: [
        .target(name: "UnifiedDocumentsProvenance", dependencies: [
            "UnifiedDocumentsSDK", "PinkhaAnyHost", "PinkhaAnyEngine"
        ]),
        .testTarget(name: "UnifiedDocumentsProvenanceTests", dependencies: ["UnifiedDocumentsProvenance"])
    ]
)
