// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "UnifiedDocumentCatalog",
    platforms: [.iOS(.v18), .macOS(.v14)],
    products: [.library(name: "UnifiedDocumentCatalog", targets: ["UnifiedDocumentCatalog"])],
    targets: [
        .target(name: "UnifiedDocumentCatalog"),
        .testTarget(name: "UnifiedDocumentCatalogTests", dependencies: ["UnifiedDocumentCatalog"])
    ]
)
