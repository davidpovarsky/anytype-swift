// swift-tools-version: 6.2
import Foundation
import PackageDescription
// The native validation job may use the exact original checkout without a second SDK copy.
let pro02InspectorDependency: Package.Dependency
if let inspectorRoot = ProcessInfo.processInfo.environment["TORAH_INSPECTOR_KIT_ROOT"] {
    guard inspectorRoot.hasPrefix("/"), FileManager.default.fileExists(atPath: inspectorRoot + "/Package.swift") else {
        fatalError("TORAH_INSPECTOR_KIT_ROOT must name the verified original package checkout.")
    }
    pro02InspectorDependency = .package(name: "TorahInspectorKit", path: inspectorRoot)
} else {
    pro02InspectorDependency = .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
        revision: "7f1e3a746d523d809ff820d4782cee5b1ca92f93")
}

let package = Package(
    name: "PinkhaAnyUI",
    defaultLocalization: "en",
    platforms: [.iOS("27.0"), .macOS(.v26)],
    products: [.library(name: "PinkhaAnyUI", targets: ["PinkhaAnyUI"])],
    dependencies: [
        .package(name: "HanlinSDK", path: "../../Dependencies/Agents/Hanlin"),
        .package(path: "../PinkhaSharing"),
        .package(path: "../PinkhaTorahPresentation"),
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(path: "../PinkhaKit"),
        .package(path: "../PinkhaSharedTorah"),
        .package(path: "../PinkhaAnyHanlin"),
        .package(path: "../Loc"),
        .package(path: "../DesignKit"),
        .package(path: "../AnytypeCore"),
        .package(path: "../Assets"),
        pro02InspectorDependency
    ],
    targets: [
        .target(name: "PinkhaAnyUI", dependencies: [
            .product(name: "HanlinMiniAppsBridge", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            "PinkhaSharing",
            "PinkhaTorahPresentation", "PinkhaAnyHost", "PinkhaAnyHanlin",
            "PinkhaAnyEngine", "PinkhaAnyIntegration", "PinkhaKit",
            .product(name: "PinkhaSharedTorah", package: "PinkhaSharedTorah"),
            .product(name: "PinkhaHanlinCore", package: "PinkhaAnyHanlin", condition: .when(platforms: [.iOS, .macOS])),
            .product(name: "PinkhaHanlinUI", package: "PinkhaAnyHanlin", condition: .when(platforms: [.iOS])),
            .product(name: "Loc", package: "Loc", condition: .when(platforms: [.iOS, .macOS])),
            .product(name: "DesignKit", package: "DesignKit", condition: .when(platforms: [.iOS])),
            .product(name: "AnytypeCore", package: "AnytypeCore", condition: .when(platforms: [.iOS])),
            .product(name: "Assets", package: "Assets", condition: .when(platforms: [.iOS])),
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
            .product(name: "TorahInspectorUI", package: "TorahInspectorKit",
                     condition: .when(platforms: [.iOS, .macOS]))
        ], resources: [.process("Resources")],
           swiftSettings: [.interoperabilityMode(.Cxx, .when(platforms: [.iOS]))]),
        .testTarget(name: "PinkhaAnyUITests", dependencies: [
            "PinkhaAnyUI", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "DesignKit", package: "DesignKit", condition: .when(platforms: [.iOS]))
        ], swiftSettings: [.interoperabilityMode(.Cxx, .when(platforms: [.iOS]))])
    ],
    cxxLanguageStandard: .gnucxx20
)

