// swift-tools-version: 6.1
import PackageDescription
let package = Package(
    name: "PreparedRenditionContractProof",
    platforms: [.macOS(.v14)],
    dependencies: [.package(path: "../../inputs/dependencies/swift-crypto")],
    targets: [
        .target(name: "TorahInspectorCore", dependencies: [], swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(name: "PinkhaKit", dependencies: ["TorahInspectorCore"], swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(name: "PinkhaAnyEngine", dependencies: [.product(name: "Crypto", package: "swift-crypto")], swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(name: "PinkhaAnyIntegration", dependencies: ["PinkhaKit", "PinkhaAnyEngine"], swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(name: "PinkhaAnyHost", dependencies: ["PinkhaAnyEngine", "PinkhaAnyIntegration", .product(name: "Crypto", package: "swift-crypto")], swiftSettings: [.swiftLanguageMode(.v6)]),
        .testTarget(name: "PreparedRenditionContractTests", dependencies: ["PinkhaAnyEngine", "PinkhaAnyIntegration", "PinkhaAnyHost"], swiftSettings: [.define("PINKHA_DUAL_ENGINE_RUNTIME"), .swiftLanguageMode(.v6)])
    ]
)
