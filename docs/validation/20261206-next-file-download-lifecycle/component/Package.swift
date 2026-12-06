// swift-tools-version: 6.0
import PackageDescription

// Component validation of the exact original App source files. The module is
// deliberately named separately; it is not an Anytype App or SDK replacement.
let package = Package(
    name: "OriginalFileDownloadValidation",
    platforms: [.iOS(.v17)],
    products: [.library(name: "OriginalFileDownloadValidation", targets: ["OriginalFileDownloadValidation"])],
    dependencies: [
        .package(path: "../../../../Modules/AnytypeCore"),
        .package(path: "../../../../Modules/Loc")
    ],
    targets: [
        .target(
            name: "OriginalFileDownloadValidation",
            dependencies: [
                .product(name: "AnytypeCore", package: "AnytypeCore"),
                .product(name: "Loc", package: "Loc")
            ],
            path: "Sources",
            swiftSettings: [.swiftLanguageMode(.v6)]
        ),
        .testTarget(
            name: "OriginalFileDownloadValidationTests",
            dependencies: ["OriginalFileDownloadValidation"],
            path: "Tests",
            swiftSettings: [.swiftLanguageMode(.v6)]
        )
    ]
)
