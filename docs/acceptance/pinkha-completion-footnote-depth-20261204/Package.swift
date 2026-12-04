// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "PinkhaFootnoteDepthAcceptance", platforms: [.macOS(.v14)], targets: [
    .target(name: "TorahInspectorCore", path: "Upstream/Sources/TorahInspectorCore", swiftSettings: [.swiftLanguageMode(.v6)]),
    .target(name: "PinkhaKit", dependencies: ["TorahInspectorCore"], path: "Sources/PinkhaKit", swiftSettings: [.swiftLanguageMode(.v6)]),
    .testTarget(name: "PinkhaKitTests", dependencies: ["PinkhaKit"], path: "Tests/PinkhaKitTests", swiftSettings: [.swiftLanguageMode(.v6)])
])
