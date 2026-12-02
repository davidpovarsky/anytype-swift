// swift-tools-version: 6.2
import PackageDescription
import Foundation

let managedUnifiedRuntime = ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-managed-v1"
let unifiedRuntime = ["verified-unified-v1", "verified-unified-managed-v1"].contains(
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] ?? "")

// The native validation job may use the exact original checkout without a second SDK copy.
let pro02InspectorDependency: Package.Dependency
if let inspectorRoot = ProcessInfo.processInfo.environment["TORAH_INSPECTOR_KIT_ROOT"] {
    guard inspectorRoot.hasPrefix("/"), FileManager.default.fileExists(atPath: inspectorRoot + "/Package.swift") else {
        fatalError("TORAH_INSPECTOR_KIT_ROOT must name the verified original package checkout.")
    }
    pro02InspectorDependency = .package(name: "TorahInspectorKit", path: inspectorRoot)
} else {
    pro02InspectorDependency = .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
        revision: "968893c1eb902b7a78e227cb6df9aa26980f96f2")
}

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
        pro02InspectorDependency,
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

