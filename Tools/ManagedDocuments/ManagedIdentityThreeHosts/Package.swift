// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "ManagedIdentityThreeHostAcceptance",
    platforms: [.macOS(.v14), .iOS(.v17)],
    products: [.library(name: "ManagedIdentityThreeHostAcceptance",
                        targets: ["ManagedIdentityThreeHostAcceptance"])],
    dependencies: [.package(path: "../../../Modules/PinkhaManagedIdentity")],
    targets: [.target(name: "ManagedIdentityThreeHostAcceptance",
        dependencies: [.product(name: "PinkhaManagedIdentity", package: "PinkhaManagedIdentity")])],
    swiftLanguageModes: [.v6]
)
