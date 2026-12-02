// swift-tools-version: 6.0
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

// Separate original-renderer synthetic admission; never a production capability.
let managedCompleteEditorAcceptanceOption =
    ProcessInfo.processInfo.environment["PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE"]
if let option = managedCompleteEditorAcceptanceOption, option != "0", option != "1" {
    fatalError("PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE must be absent, 0, or 1")
}
let managedCompleteEditorAcceptance = managedCompleteEditorAcceptanceOption == "1"
if managedCompleteEditorAcceptance &&
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] != "verified-unified-managed-complete-v1" {
    fatalError("Complete editor native acceptance requires the exact complete artifact selector")
}
let managedCompleteEditorAcceptanceSettings: [SwiftSetting] = managedCompleteEditorAcceptance
    ? [.define("PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE", .when(configuration: .debug))]
    : []

let package = Package(
    name: "PinkhaAnyHost",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "PinkhaAnyHost", targets: ["PinkhaAnyHost"]),
               .executable(name: "pinkha-any-host-probe", targets: ["PinkhaAnyHostProbe"])],
    dependencies: [
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(path: "../PinkhaKit"),
        .package(url: "https://github.com/apple/swift-crypto.git", exact: "3.12.3")
    ],
    targets: [
        .target(name: "PinkhaAnyHost", dependencies: [
            "PinkhaAnyEngine", "PinkhaAnyIntegration", "PinkhaKit",
            .product(name: "Crypto", package: "swift-crypto")
        ], swiftSettings: managedStructuralNativeAcceptanceSettings + managedCompleteEditorAcceptanceSettings),
        .testTarget(name: "PinkhaAnyHostTests", dependencies: ["PinkhaAnyHost"],
                    resources: [.copy("Fixtures/native-editor-mode-wire.json")]),
        .executableTarget(name: "PinkhaAnyHostProbe", dependencies: ["PinkhaAnyHost"])
    ]
)
