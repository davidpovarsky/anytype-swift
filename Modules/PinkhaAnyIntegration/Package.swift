// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "PinkhaAnyIntegration",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "PinkhaAnyIntegration", targets: ["PinkhaAnyIntegration"]),
               .executable(name: "pinkha-any-integration-probe", targets: ["PinkhaAnyIntegrationProbe"])],
    dependencies: [
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaKit"),
        // TorahSpaceNoteCandidate exposes TorahInspectorCore.TorahRelatedDocument
        // across this product's dynamic framework boundary in hosted tests.
        .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
                 revision: "fc4b0aca347e6ad9f9172231b3f06d0fba184fea"),
        // Root constraints survive SwiftPM product-based pruning of transitive packages.
        .package(url: "https://github.com/apple/swift-asn1.git", exact: "1.7.6")
    ],
    targets: [
        .target(name: "PinkhaAnyIntegration", dependencies: [
            "PinkhaAnyEngine", "PinkhaKit",
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit")
        ]),
        .testTarget(name: "PinkhaAnyIntegrationTests", dependencies: ["PinkhaAnyIntegration"]),
        .executableTarget(name: "PinkhaAnyIntegrationProbe", dependencies: ["PinkhaAnyIntegration"])
    ]
)
