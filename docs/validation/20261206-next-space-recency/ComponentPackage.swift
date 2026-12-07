// swift-tools-version:6.0
import PackageDescription

// Downstream XCTest consumer only. All three original local package manifests
// and targets are consumed from the qualified source checkout without edits.
let package = Package(
    name: "OriginalSpaceRecencyComponent",
    platforms: [.iOS(.v17)],
    products: [
        .library(name: "OriginalSpaceRecencyComponent", type: .dynamic,
                 targets: ["OriginalSpaceRecencyComponent"])
    ],
    dependencies: [
        .package(name: "AnytypeCore", path: "../source/Modules/AnytypeCore")
    ],
    targets: [
        .target(
            name: "OriginalSpaceRecencyComponent",
            dependencies: [.product(name: "AnytypeCore", package: "AnytypeCore")]
        ),
        .testTarget(
            name: "OriginalSpaceRecencyComponentTests",
            dependencies: [
                "OriginalSpaceRecencyComponent",
                .product(name: "AnytypeCore", package: "AnytypeCore")
            ],
            swiftSettings: [.define("ORIGINAL_SPACE_RECENCY_COMPONENT")]
        )
    ],
    swiftLanguageModes: [.v5]
)
