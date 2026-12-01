// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedDocumentsMacOSProcessAcceptance",
    platforms: [.macOS(.v14)],
    products: [.executable(name: "unified-documents-macos-process", targets: ["MacOSProcessAcceptance"])],
    dependencies: [
        .package(path: "../../../Modules/PinkhaAnyRuntime"),
        .package(path: "../../../Modules/PinkhaAnyHost"),
        .package(path: "../../../Modules/PinkhaAnyEngine"),
        .package(path: "../../../Modules/PinkhaAnyIntegration"),
        .package(path: "../../../Modules/PinkhaManagedIdentity"),
        .package(path: "../../../Modules/UnifiedDocumentsSDK")
    ],
    targets: [.executableTarget(name: "MacOSProcessAcceptance", dependencies: [
        .product(name: "PinkhaAnyRuntime", package: "PinkhaAnyRuntime"),
        .product(name: "PinkhaAnyHost", package: "PinkhaAnyHost"),
        .product(name: "PinkhaAnyEngine", package: "PinkhaAnyEngine"),
        .product(name: "PinkhaAnyIntegration", package: "PinkhaAnyIntegration"),
        .product(name: "PinkhaManagedIdentity", package: "PinkhaManagedIdentity"),
        .product(name: "UnifiedDocumentsSDK", package: "UnifiedDocumentsSDK")
    ])]
)
