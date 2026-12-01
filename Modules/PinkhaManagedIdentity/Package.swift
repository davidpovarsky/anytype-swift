// swift-tools-version: 6.0
import PackageDescription
let package = Package(
    name: "PinkhaManagedIdentity",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [.library(name: "PinkhaManagedIdentity", targets: ["PinkhaManagedIdentity"])],
    targets: [
        .target(name: "PinkhaManagedIdentity"),
        .testTarget(name: "PinkhaManagedIdentityTests", dependencies: ["PinkhaManagedIdentity"])
    ])
