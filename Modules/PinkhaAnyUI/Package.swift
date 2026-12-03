// swift-tools-version: 6.2
import PackageDescription
let package = Package(
    name: "PinkhaAnyUI",
    platforms: [.iOS("27.0"), .macOS(.v26)],
    products: [.library(name: "PinkhaAnyUI", targets: ["PinkhaAnyUI"])],
    dependencies: [
        .package(name: "HanlinSDK", path: "../../Dependencies/Hanlin"),
        .package(path: "../PinkhaSharing"),
        .package(path: "../PinkhaTorahPresentation"),
        .package(path: "../PinkhaAnyHost"),
        .package(path: "../PinkhaAnyEngine"),
        .package(path: "../PinkhaAnyIntegration"),
        .package(path: "../PinkhaKit"),
        .package(path: "../PinkhaAnyHanlin"),
        .package(path: "../Loc"),
        .package(path: "../DesignKit"),
        .package(path: "../AnytypeCore"),
        .package(path: "../Assets"),
        .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
                 revision: "96c94e6d730516982fc51bbdaaf78a0a2ce46963")
    ],
    targets: [
        .target(name: "PinkhaAnyUI", dependencies: [
            .product(name: "HanlinMiniAppsBridge", package: "HanlinSDK", condition: .when(platforms: [.iOS])),
            "PinkhaSharing",
            "PinkhaTorahPresentation", "PinkhaAnyHost", "PinkhaAnyHanlin",
            "PinkhaAnyEngine", "PinkhaAnyIntegration", "PinkhaKit",
            .product(name: "PinkhaHanlinCore", package: "PinkhaAnyHanlin", condition: .when(platforms: [.iOS])),
            .product(name: "PinkhaHanlinUI", package: "PinkhaAnyHanlin", condition: .when(platforms: [.iOS])),
            .product(name: "Loc", package: "Loc", condition: .when(platforms: [.iOS, .macOS])),
            .product(name: "DesignKit", package: "DesignKit", condition: .when(platforms: [.iOS])),
            .product(name: "AnytypeCore", package: "AnytypeCore", condition: .when(platforms: [.iOS])),
            .product(name: "Assets", package: "Assets", condition: .when(platforms: [.iOS])),
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
            .product(name: "TorahInspectorUI", package: "TorahInspectorKit",
                     condition: .when(platforms: [.iOS, .macOS]))
        ], swiftSettings: [.interoperabilityMode(.Cxx, .when(platforms: [.iOS]))]),
        .testTarget(name: "PinkhaAnyUITests", dependencies: [
            "PinkhaAnyUI", "PinkhaAnyHost", "PinkhaAnyEngine", "PinkhaAnyIntegration",
            .product(name: "DesignKit", package: "DesignKit", condition: .when(platforms: [.iOS]))
        ], swiftSettings: [.interoperabilityMode(.Cxx, .when(platforms: [.iOS]))])
    ],
    cxxLanguageStandard: .gnucxx20
)

