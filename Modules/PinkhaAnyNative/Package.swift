// swift-tools-version: 6.2
import PackageDescription
import Foundation

// Opt-in for the one owned embedded structural acceptance fixture only.
// The ordinary package graph and production capability flags remain unchanged.
let managedStructuralNativeAcceptanceOption =
    ProcessInfo.processInfo.environment["PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE"]
if let option = managedStructuralNativeAcceptanceOption, option != "0", option != "1" {
    fatalError("PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE must be absent, 0, or 1")
}
let managedStructuralNativeAcceptance = managedStructuralNativeAcceptanceOption == "1"
if managedStructuralNativeAcceptance &&
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] != "verified-unified-managed-structural-v1" {
    fatalError("Managed structural native acceptance requires PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-structural-v1")
}
let managedStructuralNativeAcceptanceSettings: [SwiftSetting] = managedStructuralNativeAcceptance
    ? [.define("PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE", .when(configuration: .debug))]
    : []

let managedUnifiedRuntime = ["verified-unified-managed-v1", "verified-unified-managed-source-v1", "verified-unified-managed-structural-v1", "verified-unified-managed-network-v1", "verified-unified-managed-complete-v1", "verified-unified-managed-complete-rich-v1"].contains(
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] ?? "")
let unifiedRuntime = ["verified-unified-v1", "verified-unified-managed-v1", "verified-unified-managed-source-v1", "verified-unified-managed-structural-v1", "verified-unified-managed-network-v1", "verified-unified-managed-complete-v1", "verified-unified-managed-complete-rich-v1"].contains(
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
        // Root constraints survive SwiftPM pruning of unused transitive packages.
        .package(url: "https://github.com/apple/swift-asn1.git", exact: "1.7.6"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(path: "../PinkhaKit"),
        .package(path: "../PinkhaTorahPresentation"),
        .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
                 revision: "fc4b0aca347e6ad9f9172231b3f06d0fba184fea"),
        .package(path: "../PinkhaAnyHanlin"),
    ] + (managedStructuralNativeAcceptance ? [
        .package(path: "../UnifiedDocumentsSDK"),
        .package(path: "../ProtobufMessages")
    ] : []),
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
            .product(name: "HanlinPlatformContracts", package: "HanlinSDK")]
                + (managedStructuralNativeAcceptance ? [
                    .product(name: "UnifiedDocumentsSDK", package: "UnifiedDocumentsSDK"),
                    .product(name: "ProtobufMessages", package: "ProtobufMessages")
                ] : []),
            swiftSettings: [.interoperabilityMode(.Cxx)]
                + (unifiedRuntime ? [.define("PINKHA_DUAL_ENGINE_RUNTIME")] : [])
                + (managedUnifiedRuntime ? [.define("PINKHA_MANAGED_UNIFIED_ACCEPTANCE")] : [])
                + managedStructuralNativeAcceptanceSettings)
    ],
    cxxLanguageStandard: .gnucxx20
)

