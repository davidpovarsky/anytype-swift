// swift-tools-version:6.0
import PackageDescription

// This validation package compiles the actual original App storage file through a
// symlink. It does not replace the Anytype App, its Services, or any native SDK.
let package = Package(
    name: "OriginalQuickCaptureStorageValidation",
    platforms: [.iOS(.v17)],
    dependencies: [
        .package(path: "../../Modules/AnytypeCore")
    ],
    targets: [
        .target(
            name: "OriginalQuickCaptureStorageValidation",
            dependencies: [.product(name: "AnytypeCore", package: "AnytypeCore")],
            swiftSettings: [.swiftLanguageMode(.v6)]
        ),
        .testTarget(
            name: "OriginalQuickCaptureStorageValidationTests",
            dependencies: [
                "OriginalQuickCaptureStorageValidation",
                .product(name: "AnytypeCore", package: "AnytypeCore")
            ],
            swiftSettings: [.swiftLanguageMode(.v6)]
        )
    ]
)
