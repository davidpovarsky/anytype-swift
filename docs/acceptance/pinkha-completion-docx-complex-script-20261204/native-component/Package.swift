// swift-tools-version: 6.2
import PackageDescription
// Focused qualification of original sources; this is not a native App build.
let package = Package(
    name: "PinkhaCompletionQuoteSourceQualification",
    defaultLocalization: "en",
    platforms: [.macOS(.v26)],
    targets: [
        .target(name: "ZIPFoundation", path: "Upstream/ZIPFoundation/Sources/ZIPFoundation",
                swiftSettings: [.swiftLanguageMode(.v5)]),
        .target(name: "TorahInspectorCore"),
        .target(name: "TorahInspectorUI", dependencies: ["TorahInspectorCore"],
                resources: [.process("Resources")]),
        .target(name: "PinkhaKit", dependencies: ["TorahInspectorCore"],
                resources: [.process("Editor/Resources")], swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(name: "Loc", resources: [.process("Resources")],
                swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(name: "PinkhaTorahPresentation", dependencies: ["PinkhaKit", "Loc",
                "TorahInspectorCore", "TorahInspectorUI"], swiftSettings: [.swiftLanguageMode(.v6)]),
        .testTarget(name: "PinkhaTorahPresentationTests", dependencies: ["PinkhaTorahPresentation",
                "PinkhaKit", "TorahInspectorCore"], swiftSettings: [.swiftLanguageMode(.v6)]),
        .testTarget(name: "PinkhaKitTests", dependencies: ["PinkhaKit", "TorahInspectorCore", "ZIPFoundation"],
                resources: [.process("Fixtures")], swiftSettings: [.swiftLanguageMode(.v6)])
    ])
