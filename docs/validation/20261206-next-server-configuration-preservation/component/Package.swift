// swift-tools-version: 6.0
import PackageDescription

// Exact original App storage/type sources, with their full original packages.
// This named component does not replace Anytype, Services, middleware or the SDK.
let package = Package(
    name: "OriginalServerConfigurationValidation",
    platforms: [.iOS(.v17)],
    products: [.library(name: "OriginalServerConfigurationValidation", targets: ["OriginalServerConfigurationValidation"])],
    dependencies: [
        .package(path: "../../../../Modules/AnytypeCore"),
        .package(path: "../../../../Modules/PinkhaKit")
    ],
    targets: [
        .target(
            name: "OriginalServerConfigurationValidation",
            dependencies: [
                .product(name: "AnytypeCore", package: "AnytypeCore"),
                .product(name: "PinkhaKit", package: "PinkhaKit")
            ],
            path: "Sources",
            swiftSettings: [.swiftLanguageMode(.v6)]
        ),
        .testTarget(
            name: "OriginalServerConfigurationValidationTests",
            dependencies: ["OriginalServerConfigurationValidation"],
            path: "Tests",
            swiftSettings: [.swiftLanguageMode(.v6)]
        )
    ]
)
