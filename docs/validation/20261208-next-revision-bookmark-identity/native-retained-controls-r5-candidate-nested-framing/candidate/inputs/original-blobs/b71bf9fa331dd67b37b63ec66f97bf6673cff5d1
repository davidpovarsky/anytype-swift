// swift-tools-version: 6.0
import PackageDescription
let package = Package(name: "PinkhaRevisionBytesAcceptance", platforms: [.macOS(.v14)], targets: [
    .target(name: "PinkhaKit", path: "Sources/PinkhaKit", swiftSettings: [.swiftLanguageMode(.v6)]),
    .testTarget(name: "PinkhaKitTests", dependencies: ["PinkhaKit"], path: "Tests/PinkhaKitTests", swiftSettings: [.swiftLanguageMode(.v6)])
])
