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
        // Keep this standalone root on the same ASN.1 pin as its sibling roots.
        // Transitive unused constraints are pruned by SwiftPM.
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
