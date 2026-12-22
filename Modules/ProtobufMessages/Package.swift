// swift-tools-version:6.0
import Foundation
import PackageDescription

let managedCompleteRichRuntime = ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-managed-complete-rich-v1"
let managedCompleteRuntime = managedCompleteRichRuntime || ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-managed-complete-v1"
let managedNetworkRuntime = managedCompleteRuntime || ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-managed-network-v1"
let managedStructuralRuntime = ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-managed-structural-v1"
let managedSourceRuntime = ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-managed-source-v1"
let managedUnifiedRuntime = managedNetworkRuntime || managedStructuralRuntime || managedSourceRuntime || ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-managed-v1"
let combinedRuntime = managedUnifiedRuntime || ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] == "verified-unified-v1"
let authorizedReadCandidate = combinedRuntime || ProcessInfo.processInfo.environment["PINKHA_NATIVE_T2_AUTHORIZED_READ_V1"] == "1"
// The enabled source directly references the new generated Lib symbol and
// verifies this exact native runtime before a capture can be dispatched.
let semanticAnchorPage154 = combinedRuntime || authorizedReadCandidate
    && ProcessInfo.processInfo.environment["PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1"]
        == "2f76212f9fcd749aeb9e806b941e0fd0b54eba17e5cc842adb81c7eb3bae0f38"
let authorizedReadFixture = authorizedReadCandidate
    && ProcessInfo.processInfo.environment["PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE"] == "1"

// Libraryfile moved to Heart v0.51.17. The custom Pinkha Hearts predate it: some are patched
// v0.51.7 and the current app Heart is a later source, but none exports AccountGlobalP2PSet or
// DeviceSetHidden. Leave those two calls out when this build links a custom Heart. Remove this
// once the custom patches are rebased on v0.51.17.
let packageRoot = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
let customHeartInstalled = FileManager.default.fileExists(
    atPath: packageRoot.appendingPathComponent("../../Dependencies/Middleware/PinkhaNativeHeartBuild.json").standardizedFileURL.path)
let heartPinnedV0517 = combinedRuntime || authorizedReadCandidate || customHeartInstalled

precondition(!combinedRuntime || !authorizedReadFixture, "A shipping combined runtime never links acceptance fixtures")

let package = Package(
    name: "ProtobufMessages",
    defaultLocalization: "en",
    platforms: [
        .iOS(.v17),
        .macOS(.v14),
    ],
    products: [
        .library(
            name: "ProtobufMessages",
            type: .dynamic,
            targets: ["ProtobufMessages"]),
    ],
    dependencies: [
        .package(url: "https://github.com/apple/swift-protobuf", revision: "1.32.0")
    ],
    targets: [
        .target(
            name: "ProtobufMessages",
            dependencies: [
                .product(name: "SwiftProtobuf", package: "swift-protobuf"),
                "Lib"
            ],
            path: "Sources",
            resources: [.process("Loc/Resources")],
            swiftSettings: [
                .swiftLanguageMode(.v6)
            ] + (authorizedReadCandidate ? [.define("PINKHA_NATIVE_T2_AUTHORIZED_READ_V1")] : [])
              + (heartPinnedV0517 ? [.define("PINKHA_HEART_PINNED_V0_51_7")] : [])
              + (authorizedReadFixture ? [.define("PINKHA_NATIVE_T2_AUTHORIZED_READ_FIXTURE")] : [])
              + (semanticAnchorPage154 ? [.define("PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1")] : [])
              + (combinedRuntime ? [.define("PINKHA_DUAL_ENGINE_RUNTIME")] : [])
              + (managedUnifiedRuntime ? [.define("PINKHA_MANAGED_UNIFIED_RUNTIME")] : [])
              + (managedSourceRuntime ? [.define("PINKHA_MANAGED_SOURCE_RUNTIME")] : [])
              + (managedStructuralRuntime ? [.define("PINKHA_MANAGED_STRUCTURAL_RUNTIME")] : [])
              + (managedNetworkRuntime ? [.define("PINKHA_MANAGED_NETWORK_RUNTIME")] : [])
              + (managedCompleteRuntime ? [.define("PINKHA_MANAGED_COMPLETE_RUNTIME")] : [])
              + (managedCompleteRichRuntime ? [.define("PINKHA_MANAGED_COMPLETE_RICH_RUNTIME")] : []),
            linkerSettings: [
                .linkedLibrary("c++"),
                .linkedLibrary("resolv")
            ]
        ),
        .testTarget(
            name: "ProtobufMessagesTests",
            dependencies: ["ProtobufMessages"],
            resources: [.copy("Fixtures/NativePage")]
        ),
        .binaryTarget(name: "Lib", path: managedCompleteRuntime
            ? "../../Dependencies/ManagedCompleteMiddleware/Lib.xcframework"
            : managedNetworkRuntime ? "../../Dependencies/ManagedNetworkMiddleware/Lib.xcframework"
            : managedStructuralRuntime ? "../../Dependencies/ManagedStructuralMiddleware/Lib.xcframework"
            : managedSourceRuntime ? "../../Dependencies/ManagedSourceMiddleware/Lib.xcframework"
            : managedUnifiedRuntime ? "../../Dependencies/ManagedMiddleware/Lib.xcframework"
            : "../../Dependencies/Middleware/Lib.xcframework")
    ]
)
