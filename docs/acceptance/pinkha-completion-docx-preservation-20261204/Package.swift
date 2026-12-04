// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "PinkhaDOCXPreservationAcceptance", platforms: [.macOS(.v14)], targets: [
.target(name: "ZIPFoundation", path: "Upstream/ZIPFoundation/Sources/ZIPFoundation", swiftSettings: [.swiftLanguageMode(.v5)]),
.target(name: "TorahInspectorCore", path: "Upstream/Sources/TorahInspectorCore"),
.target(name: "PinkhaKit", dependencies: ["TorahInspectorCore"], path: "Sources/PinkhaKit"),
.testTarget(name: "PinkhaKitTests", dependencies: ["PinkhaKit", "ZIPFoundation"], path: "Tests/PinkhaKitTests", resources: [.process("Fixtures")])])
