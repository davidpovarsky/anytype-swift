// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "PinkhaSharing",
    defaultLocalization: "en",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [.library(name: "PinkhaSharing", targets: ["PinkhaSharing"])],
    dependencies: [
        .package(path: "../DesignKit"),
        .package(path: "../Assets")
    ],
    targets: [
        // The design system is iOS only; macOS builds the service and model without the screens.
        .target(name: "PinkhaSharing", dependencies: [
            .product(name: "DesignKit", package: "DesignKit", condition: .when(platforms: [.iOS])),
            .product(name: "Assets", package: "Assets", condition: .when(platforms: [.iOS]))
        ], resources: [.process("Resources")]),
        .testTarget(name: "PinkhaSharingTests", dependencies: ["PinkhaSharing"])
    ]
)
