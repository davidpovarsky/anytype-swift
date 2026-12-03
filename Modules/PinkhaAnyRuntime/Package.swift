// swift-tools-version: 6.0
import PackageDescription
import Foundation

let nativeMode = ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"]
precondition(nativeMode == nil || nativeMode == "verified-v1" || nativeMode == "verified-prepared-v1" ||
             nativeMode == "verified-prepared-inline-v1" || nativeMode == "verified-prepared-file-v1" || nativeMode == "verified-prepared-components-v1" || nativeMode == "verified-prepared-components-v2" || nativeMode == "verified-unified-v1" || nativeMode == "verified-managed-v1" || nativeMode == "verified-unified-managed-v1" || nativeMode == "verified-unified-managed-source-v1" || nativeMode == "verified-unified-managed-structural-v1" || nativeMode == "verified-unified-managed-network-v1" || nativeMode == "verified-unified-managed-complete-v1" || nativeMode == "verified-unified-managed-complete-rich-v1", "Unknown native artifact selection")
let isManagedCandidate = nativeMode == "verified-managed-v1"
let isManagedSource = nativeMode == "verified-unified-managed-source-v1"
let isManagedCompleteRich = nativeMode == "verified-unified-managed-complete-rich-v1"
let isManagedComplete = isManagedCompleteRich || nativeMode == "verified-unified-managed-complete-v1"
let isManagedNetwork = isManagedComplete || nativeMode == "verified-unified-managed-network-v1"
let isManagedStructural = nativeMode == "verified-unified-managed-structural-v1"
let isUnifiedManaged = nativeMode == "verified-unified-managed-v1" || isManagedSource || isManagedStructural || isManagedNetwork
let isUnified = nativeMode == "verified-unified-v1" || isUnifiedManaged
let isManagedAcceptance = isManagedCandidate || isUnifiedManaged
let isPreparedCandidate = nativeMode == "verified-prepared-v1"
let isPreparedInlineCandidate = nativeMode == "verified-prepared-inline-v1"
let isPreparedFileCandidate = nativeMode == "verified-prepared-file-v1"
let isPreparedComponentsCandidate = nativeMode == "verified-prepared-components-v1"
let isPreparedComponentsV2Candidate = nativeMode == "verified-prepared-components-v2"
let isNative = isManagedCandidate || isUnified || nativeMode == "verified-v1" || isPreparedCandidate || isPreparedInlineCandidate || isPreparedFileCandidate || isPreparedComponentsCandidate || isPreparedComponentsV2Candidate
// This acceptance-only host is never added to the retained runtime test lane.
let readAcceptance = ProcessInfo.processInfo.environment["PINKHA_ANY_AUTHORIZED_READ_ACCEPTANCE"]
precondition(readAcceptance == nil || readAcceptance == "candidate-v10", "Unknown authorized read acceptance selection")
let isReadCandidate = readAcceptance == "candidate-v10"
precondition(!isReadCandidate || isNative, "Authorized read acceptance requires an explicitly installed candidate binary")
precondition(!isReadCandidate || !(isManagedCandidate || isUnified || isPreparedCandidate || isPreparedInlineCandidate || isPreparedFileCandidate || isPreparedComponentsCandidate || isPreparedComponentsV2Candidate), "Acceptance candidates require separate explicit selections")
let isHostAcceptance = isManagedAcceptance || isReadCandidate || isPreparedCandidate || isPreparedInlineCandidate || isPreparedFileCandidate || isPreparedComponentsCandidate || isPreparedComponentsV2Candidate
let binaries: [Target] = isUnified ? [] : [isNative
    ? .binaryTarget(name: "AnyLib", path: "Vendor/any.xcframework")
    : .binaryTarget(
        name: "AnyLib",
        url: "https://github.com/anyproto/any/releases/download/v0.5.0/any.xcframework.zip",
        checksum: "68e0de076baba94770c3367cebca08459620445e21a6aec2c05b1a54800d1812"
    )]
let runtimeDependencies: [Target.Dependency] = ["PinkhaAnyEngine"] + (isUnified
    ? [.product(name: "ProtobufMessages", package: "ProtobufMessages")]
    : ["AnyLib"])

// Bound intermediate types keep the acceptance selector matrix below the
// Swift manifest compiler's expression-inference complexity limit.
var packageDependencies: [Package.Dependency] = [.package(path: "../PinkhaAnyEngine")]
if isUnified { packageDependencies.append(.package(path: "../ProtobufMessages")) }
if isHostAcceptance {
    packageDependencies += [.package(path: "../PinkhaAnyIntegration"),
                            .package(path: "../PinkhaAnyHost"), .package(path: "../PinkhaKit")]
}
var runtimeSettings: [SwiftSetting] = []
if isUnified { runtimeSettings.append(.define("PINKHA_DUAL_ENGINE_RUNTIME")) }
if isManagedSource { runtimeSettings.append(.define("PINKHA_MANAGED_SOURCE_RUNTIME")) }
if isManagedStructural { runtimeSettings.append(.define("PINKHA_MANAGED_STRUCTURAL_RUNTIME")) }
if isManagedNetwork { runtimeSettings.append(.define("PINKHA_MANAGED_NETWORK_RUNTIME")) }
if isManagedComplete { runtimeSettings.append(.define("PINKHA_MANAGED_COMPLETE_RUNTIME")) }
if isManagedCompleteRich { runtimeSettings.append(.define("PINKHA_MANAGED_COMPLETE_RICH_RUNTIME")) }
if isNative { runtimeSettings.append(.define("PINKHA_NATIVE_RUNTIME")) }
if isPreparedCandidate { runtimeSettings.append(.define("PINKHA_PREPARED_MIGRATION_RUNTIME")) }
if isPreparedInlineCandidate { runtimeSettings.append(.define("PINKHA_PREPARED_INLINE_MIGRATION_RUNTIME")) }
if isPreparedFileCandidate { runtimeSettings.append(.define("PINKHA_PREPARED_FILE_MIGRATION_RUNTIME")) }
if isPreparedComponentsCandidate { runtimeSettings.append(.define("PINKHA_PREPARED_COMPONENTS_RUNTIME")) }
if isPreparedComponentsV2Candidate { runtimeSettings.append(.define("PINKHA_PREPARED_COMPONENTS_V2_RUNTIME")) }
if isManagedCandidate { runtimeSettings.append(.define("PINKHA_MANAGED_DOCUMENT_RUNTIME")) }
var acceptanceSettings: [SwiftSetting] = []
if isManagedNetwork { acceptanceSettings.append(.define("PINKHA_MANAGED_NETWORK_RUNTIME")) }
if isManagedComplete { acceptanceSettings.append(.define("PINKHA_MANAGED_COMPLETE_RUNTIME")) }
if isManagedCompleteRich { acceptanceSettings.append(.define("PINKHA_MANAGED_COMPLETE_RICH_RUNTIME")) }
if isReadCandidate { acceptanceSettings.append(.define("PINKHA_AUTHORIZED_READ_CANDIDATE")) }
if isPreparedCandidate { acceptanceSettings.append(.define("PINKHA_PREPARED_MIGRATION_ACCEPTANCE")) }
if isPreparedInlineCandidate { acceptanceSettings.append(.define("PINKHA_PREPARED_INLINE_MIGRATION_ACCEPTANCE")) }
if isPreparedFileCandidate { acceptanceSettings.append(.define("PINKHA_PREPARED_FILE_MIGRATION_ACCEPTANCE")) }
if isPreparedComponentsCandidate { acceptanceSettings.append(.define("PINKHA_PREPARED_COMPONENTS_ACCEPTANCE")) }
if isPreparedComponentsV2Candidate { acceptanceSettings.append(.define("PINKHA_PREPARED_COMPONENTS_V2_ACCEPTANCE")) }
if isManagedAcceptance { acceptanceSettings.append(.define("PINKHA_MANAGED_DOCUMENT_ACCEPTANCE")) }
if isUnifiedManaged { acceptanceSettings.append(.define("PINKHA_MANAGED_UNIFIED_ACCEPTANCE")) }
var testDependencies: [Target.Dependency] = ["PinkhaAnyRuntime"]
if isHostAcceptance {
    testDependencies += ["PinkhaAnyEngine", "PinkhaAnyIntegration", "PinkhaAnyHost", "PinkhaKit"]
}

if isManagedAcceptance { testDependencies.append("NotebookManagedClient") }
let acceptanceTargets: [Target] = isManagedAcceptance ? [.target(
    name: "NotebookManagedClient", path: "Acceptance/NotebookManagedClient")] : []

let package = Package(
    name: "PinkhaAnyRuntime",
    platforms: [.iOS("18.4"), .macOS(.v14)],
    products: [.library(name: "PinkhaAnyRuntime", targets: ["PinkhaAnyRuntime"])],
    dependencies: packageDependencies,
    targets: binaries + acceptanceTargets + [
        .target(
            name: "PinkhaAnyRuntime",
            dependencies: runtimeDependencies,
            swiftSettings: runtimeSettings,
            linkerSettings: [.linkedFramework("Security"), .linkedFramework("SystemConfiguration"), .linkedLibrary("resolv")]
        ),
        .testTarget(
            name: "PinkhaAnyRuntimeTests",
            dependencies: testDependencies,
            swiftSettings: acceptanceSettings
        )
    ]
)
