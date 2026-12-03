// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "PinkhaAnyEngine",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [
        .library(name: "PinkhaAnyEngine", targets: ["PinkhaAnyEngine"]),
        .executable(name: "PinkhaAnyEngineProbe", targets: ["PinkhaAnyEngineProbe"])
    ],
    dependencies: [
        .package(url: "https://github.com/apple/swift-crypto.git", exact: "3.12.3"),
        // One constraint for every SDK, Host, Integration and Provenance root.
        // A consumer must not silently combine different ASN.1 module versions.
        .package(url: "https://github.com/apple/swift-asn1.git", exact: "1.7.6")
    ],
    targets: [
        .target(name: "PinkhaAnyEngine", dependencies: [
            .product(name: "Crypto", package: "swift-crypto")
        ]),
        .executableTarget(name: "PinkhaAnyEngineProbe", dependencies: ["PinkhaAnyEngine"]),
        .testTarget(name: "PinkhaAnyEngineTests", dependencies: ["PinkhaAnyEngine"])
    ]
)
