// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedDocumentsMacOSNativeAcceptance",
    platforms: [.macOS(.v14)],
    products: [.executable(name: "unified-documents-macos-native", targets: ["MacOSNativeAcceptance"])],
    dependencies: [
        .package(path: "../../../Modules/PinkhaAnyRuntime"),
        .package(path: "../../../Modules/PinkhaAnyHost"),
        .package(path: "../../../Modules/PinkhaAnyEngine"),
        .package(path: "../../../Modules/PinkhaAnyIntegration"),
        .package(path: "../../../Modules/UnifiedDocumentsSDK")
    ],
    targets: [.executableTarget(name: "MacOSNativeAcceptance", dependencies: [
        .product(name: "PinkhaAnyRuntime", package: "PinkhaAnyRuntime"),
        .product(name: "PinkhaAnyHost", package: "PinkhaAnyHost"),
        .product(name: "PinkhaAnyEngine", package: "PinkhaAnyEngine"),
        .product(name: "PinkhaAnyIntegration", package: "PinkhaAnyIntegration"),
        .product(name: "UnifiedDocumentsSDK", package: "UnifiedDocumentsSDK")
    ])]
)
