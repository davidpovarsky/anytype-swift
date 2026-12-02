// swift-tools-version: 6.2
import PackageDescription
import Foundation

let managedUnifiedRuntime = ["verified-unified-managed-v1", "verified-unified-managed-source-v1", "verified-unified-managed-structural-v1"].contains(
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] ?? "")
let unifiedRuntime = ["verified-unified-v1", "verified-unified-managed-v1", "verified-unified-managed-source-v1", "verified-unified-managed-structural-v1"].contains(
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] ?? "")

let package = Package(
    name: "PinkhaAnyNative",
    platforms: [.iOS("27.0")],
    products: [.library(name: "PinkhaAnyNative", targets: ["PinkhaAnyNative"])],
    dependencies: [
        .package(path: "../PinkhaSharing"),
        .package(path: "../PinkhaManagedIdentity"),
        .package(name: "HanlinSDK", path: "../../Dependencies/Hanlin"),
        .package(path: "../PinkhaAnyRuntime"),
        .package(path: "../PinkhaAnyUI"),
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(path: "../PinkhaKit"),
        .package(path: "../PinkhaTorahPresentation"),
        .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
                 revision: "6da2de8fdc8eb8961f7b331d5ffbb3cf2737b5de"),
        .package(path: "../PinkhaAnyHanlin"),
    ],
    targets: [
        .target(name: "PinkhaAnyNative", dependencies: ["PinkhaManagedIdentity", "PinkhaSharing", "PinkhaAnyRuntime", "PinkhaAnyUI",
            "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "PinkhaHanlinCore", package: "PinkhaAnyHanlin")],
            swiftSettings: [.interoperabilityMode(.Cxx)]),
        .testTarget(name: "PinkhaAnyNativeTests", dependencies: ["PinkhaManagedIdentity", "PinkhaAnyNative", "PinkhaAnyRuntime", "PinkhaAnyEngine",
            "PinkhaAnyHost", "PinkhaAnyIntegration", "PinkhaAnyUI",
            "PinkhaKit", "PinkhaTorahPresentation",
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
            .product(name: "PinkhaAnyHanlin", package: "PinkhaAnyHanlin"),
            .product(name: "PinkhaHanlinCore", package: "PinkhaAnyHanlin"),
            .product(name: "PinkhaHanlinUI", package: "PinkhaAnyHanlin"),
            .product(name: "HanlinMiniAppsBridge", package: "HanlinSDK"),
            .product(name: "HanlinHostContracts", package: "HanlinSDK"),
            .product(name: "HanlinPlatformContracts", package: "HanlinSDK")],
            swiftSettings: [.interoperabilityMode(.Cxx)]
                + (unifiedRuntime ? [.define("PINKHA_DUAL_ENGINE_RUNTIME")] : [])
                + (managedUnifiedRuntime ? [.define("PINKHA_MANAGED_UNIFIED_ACCEPTANCE")] : []))
    ],
    cxxLanguageStandard: .gnucxx20
)

