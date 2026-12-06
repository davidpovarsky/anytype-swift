// swift-tools-version:5.9
import PackageDescription

// A downstream test target around the entire original App source file.
// Cache is the full unmodified original dependency at the App's exact revision.
let package = Package(
    name: "OriginalVideoPreviewComponent",
    platforms: [.iOS("27.0")],
    products: [
        .library(name: "OriginalVideoPreviewComponent", targets: ["OriginalVideoPreviewComponent"])
    ],
    dependencies: [
        .package(url: "https://github.com/hyperoslo/Cache.git",
                 revision: "24e47109e31b2031cb26e25cc1b81b607496066c")
    ],
    targets: [
        .target(name: "OriginalVideoPreviewComponent",
                dependencies: [.product(name: "Cache", package: "Cache")]),
        .testTarget(name: "OriginalVideoPreviewComponentTests",
                    dependencies: ["OriginalVideoPreviewComponent",
                                   .product(name: "Cache", package: "Cache")],
                    swiftSettings: [.define("ORIGINAL_VIDEO_PREVIEW_COMPONENT")])
    ],
    swiftLanguageVersions: [.v5]
)
