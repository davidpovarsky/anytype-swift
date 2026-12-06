// swift-tools-version:6.0
import PackageDescription

let package = Package(
    name: "OriginalItemProviderFileValidation",
    platforms: [.iOS(.v17)],
    products: [
        .library(name: "OriginalItemProviderFileValidation",
                 targets: ["OriginalItemProviderFileValidation"])
    ],
    targets: [
        .target(name: "OriginalItemProviderFileValidation",
                path: "Sources",
                swiftSettings: [.swiftLanguageMode(.v6)]),
        .testTarget(name: "OriginalItemProviderFileValidationTests",
                    dependencies: ["OriginalItemProviderFileValidation"],
                    path: "Tests",
                    swiftSettings: [.swiftLanguageMode(.v6)])
    ]
)
