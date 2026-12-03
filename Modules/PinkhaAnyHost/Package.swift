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

// Distinct original-renderer synthetic admissions. Neither is production authority.
func fixtureOption(_ name: String) -> Bool {
    let option = ProcessInfo.processInfo.environment[name]
    if let option, option != "0", option != "1" { fatalError("\(name) must be absent, 0, or 1") }
    return option == "1"
}
let managedCompleteEditorAcceptance = fixtureOption("PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE")
let managedCompleteRichEditorAcceptance = fixtureOption("PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE")
let artifact = ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"]
if managedCompleteRichEditorAcceptance && artifact != "verified-unified-managed-complete-rich-v1" {
    fatalError("Rich editor native acceptance requires the exact rich artifact selector")
}
if managedCompleteEditorAcceptance && artifact != "verified-unified-managed-complete-v1" &&
    !(managedCompleteRichEditorAcceptance && artifact == "verified-unified-managed-complete-rich-v1") {
    fatalError("Complete editor native acceptance requires its exact artifact or explicit rich fixture")
}
let managedCompleteEditorAcceptanceSettings: [SwiftSetting] =
    (managedCompleteEditorAcceptance || managedCompleteRichEditorAcceptance
        ? [.define("PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE", .when(configuration: .debug))] : []) +
    (managedCompleteRichEditorAcceptance
        ? [.define("PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE", .when(configuration: .debug))] : [])

let package = Package(
    name: "PinkhaAnyHost",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "PinkhaAnyHost", targets: ["PinkhaAnyHost"]),
               .executable(name: "pinkha-any-host-probe", targets: ["PinkhaAnyHostProbe"])],
    dependencies: [
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(path: "../PinkhaKit"),
        .package(url: "https://github.com/apple/swift-crypto.git", exact: "3.12.3"),
        // Root constraints survive SwiftPM product-based pruning of transitive packages.
        .package(url: "https://github.com/apple/swift-asn1.git", exact: "1.7.6")
    ],
    targets: [
        .target(name: "PinkhaAnyHost", dependencies: [
            "PinkhaAnyEngine", "PinkhaAnyIntegration", "PinkhaKit",
            .product(name: "Crypto", package: "swift-crypto")
        ], swiftSettings: managedStructuralNativeAcceptanceSettings + managedCompleteEditorAcceptanceSettings),
        .testTarget(name: "PinkhaAnyHostTests", dependencies: ["PinkhaAnyHost"],
                    resources: [.copy("Fixtures/native-editor-mode-wire.json"),
                                .copy("Fixtures/native-rich-read.json")]),
        .executableTarget(name: "PinkhaAnyHostProbe", dependencies: ["PinkhaAnyHost"])
    ]
)
