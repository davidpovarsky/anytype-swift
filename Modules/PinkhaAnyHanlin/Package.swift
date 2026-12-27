// swift-tools-version: 6.2
import PackageDescription
import Foundation

let combinedRuntime = ["verified-unified-v1", "verified-unified-managed-v1", "verified-unified-managed-source-v1", "verified-unified-managed-structural-v1", "verified-unified-managed-network-v1", "verified-unified-managed-complete-v1", "verified-unified-managed-complete-rich-v1"].contains(
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] ?? "")

// Same package identity and exact revision used by PinkhaTorahPresentation and
// the canonical HanlinSDK export. The existing source materializer must provide
// Dependencies/Hanlin at the reviewed revision in Tools/Hanlin/application-source.json.
let inspectorDependency: Package.Dependency
if let inspectorRoot = ProcessInfo.processInfo.environment["TORAH_INSPECTOR_KIT_ROOT"] {
    guard inspectorRoot.hasPrefix("/"), FileManager.default.fileExists(atPath: inspectorRoot + "/Package.swift") else {
        fatalError("TORAH_INSPECTOR_KIT_ROOT must name the verified original package checkout.")
    }
    inspectorDependency = .package(name: "TorahInspectorKit", path: inspectorRoot)
} else {
    inspectorDependency = .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
        revision: "7f1e3a746d523d809ff820d4782cee5b1ca92f93")
}

let package = Package(
    name: "PinkhaAnyHanlin",
    defaultLocalization: "en",
    platforms: [.iOS("27.0"), .macOS(.v26)],
    products: [
        .library(name: "PinkhaHanlinCore", targets: ["PinkhaHanlinCore"]),
        .library(name: "PinkhaAnyHanlin", targets: ["PinkhaAnyHanlin"]),
        .library(name: "PinkhaHanlinUI", targets: ["PinkhaHanlinUI"]),
        .executable(name: "PinkhaAnyHanlinProbe", targets: ["PinkhaAnyHanlinProbe"])
    ],
    dependencies: [
        .package(name: "HanlinSDK", path: "../../Dependencies/Hanlin"),
        inspectorDependency,
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaKit"),
        .package(path: "../DesignKit"),
        .package(path: "../Assets"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(url: "https://github.com/apple/swift-crypto.git", exact: "3.12.3"),
        .package(url: "https://github.com/swiftlang/swift-markdown.git",
                 exact: "0.7.3"),
        .package(url: "https://github.com/davidpovarsky/hanlin-streaming-markdown",
                 revision: "3ab0999269666f68b0721a90fe2a7996a359dd8f")
    ],
    targets: [
        .target(name: "PinkhaHanlinCore", dependencies: [
            .product(name: "HanlinPersistenceAdapters", package: "HanlinSDK", condition: .when(platforms: [.iOS, .macOS])),
            .product(name: "HanlinTorahTools", package: "HanlinSDK"),
            .product(name: "HanlinAgentCore", package: "HanlinSDK"),
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
            .product(name: "HanlinHostContracts", package: "HanlinSDK"),
            .product(name: "HanlinPlatformContracts", package: "HanlinSDK"),
            .product(name: "Crypto", package: "swift-crypto")
        ], swiftSettings: combinedRuntime ? [.define("PINKHA_DUAL_ENGINE_RUNTIME")] : []),
        .target(name: "PinkhaAnyHanlin", dependencies: [
            "PinkhaHanlinCore", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "HanlinHostContracts", package: "HanlinSDK"),
            .product(name: "HanlinPlatformContracts", package: "HanlinSDK"),
            .product(name: "Markdown", package: "swift-markdown")
        ]),
        .target(name: "PinkhaHanlinUI", dependencies: [
            .product(name: "DesignKit", package: "DesignKit", condition: .when(platforms: [.iOS])),
            .product(name: "Assets", package: "Assets", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinExternalBridge", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinExternalBridgeUI", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinApplication", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            "PinkhaKit", "PinkhaHanlinCore", "PinkhaAnyHanlin", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "HanlinHostContracts", package: "HanlinSDK"),
            .product(name: "HanlinAgentCore", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinPersistenceAdapters", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinChatCore", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinScriptUI", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinChatUI", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinAgentActivityCore", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinAgentActivityUI", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinPresentationKit", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "SwiftStreamingMarkdown", package: "hanlin-streaming-markdown", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinMiniAppsBridge", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinMiniAppsPicker", package: "HanlinSDK", condition: .when(platforms: [.iOS]))
        ], resources: [.process("Resources")],
           swiftSettings: [.interoperabilityMode(.Cxx, .when(platforms: [.iOS]))]),
        .executableTarget(name: "PinkhaAnyHanlinProbe", dependencies: [
            "PinkhaAnyHanlin", "PinkhaHanlinCore", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "HanlinHostContracts", package: "HanlinSDK"),
            .product(name: "HanlinPlatformContracts", package: "HanlinSDK")
        ]),
        .testTarget(name: "PinkhaAnyHanlinTests", dependencies: [
            .product(name: "PinkhaKit", package: "PinkhaKit", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinMiniAppsBridge", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinPersistenceAdapters", package: "HanlinSDK", condition: .when(platforms: [.iOS, .macOS])),
            .product(name: "HanlinExternalBridge", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinExternalBridgeUI", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            .product(name: "HanlinAgentCore", package: "HanlinSDK"),
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
            .target(name: "PinkhaHanlinUI", condition: .when(platforms: [.iOS])),
            "PinkhaAnyHanlin", "PinkhaHanlinCore", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "HanlinHostContracts", package: "HanlinSDK"),
            .product(name: "HanlinPlatformContracts", package: "HanlinSDK")
        ], swiftSettings: [.interoperabilityMode(.Cxx, .when(platforms: [.iOS]))])
    ],
    swiftLanguageModes: [.v6],
    cxxLanguageStandard: .gnucxx20
)

