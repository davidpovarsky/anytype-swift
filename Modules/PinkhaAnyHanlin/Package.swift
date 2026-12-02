// swift-tools-version: 6.2
import PackageDescription
import Foundation

let combinedRuntime = ["verified-unified-v1", "verified-unified-managed-v1"].contains(
    ProcessInfo.processInfo.environment["PINKHA_ANY_NATIVE_ARTIFACT"] ?? "")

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
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(url: "https://github.com/apple/swift-crypto.git", exact: "3.12.3"),
        .package(url: "https://github.com/swiftlang/swift-markdown.git",
                 exact: "0.7.3"),
        .package(url: "https://github.com/davidpovarsky/hanlin-streaming-markdown",
                 revision: "3233b4965317b73f68567b08e8509e4b7205da67")
    ],
    targets: [
        .target(name: "PinkhaHanlinCore", dependencies: [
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
            .product(name: "HanlinApplication", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            "PinkhaHanlinCore", "PinkhaAnyHanlin", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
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
            .target(name: "PinkhaHanlinUI", condition: .when(platforms: [.iOS])),
            "PinkhaAnyHanlin", "PinkhaHanlinCore", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "HanlinHostContracts", package: "HanlinSDK"),
            .product(name: "HanlinPlatformContracts", package: "HanlinSDK")
        ], swiftSettings: [.interoperabilityMode(.Cxx, .when(platforms: [.iOS]))])
    ],
    swiftLanguageModes: [.v6],
    cxxLanguageStandard: .gnucxx20
)

