// swift-tools-version: 6.0
import Foundation
import PackageDescription

// Original shared-corpus product, separate from metadata PinkhaKit to avoid
// introducing Maktabah into the annotation SDK dependency graph.
let corpus: Package.Dependency
if let root = ProcessInfo.processInfo.environment["OTZARIA_SHARED_CORPUS_ROOT"] {
    guard root.hasPrefix("/"), FileManager.default.fileExists(atPath: root + "/Package.swift") else {
        fatalError("OTZARIA_SHARED_CORPUS_ROOT must name the verified original Maktabah checkout.")
    }
    corpus = .package(name: "Maktabah", path: root)
} else {
    corpus = .package(url: "https://github.com/davidpovarsky/Maktabah.git",
        revision: "02d59b63ee2ab1b6b076296a56aa032f659c81df")
}
let package = Package(
    name: "PinkhaSharedTorah",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [.library(name: "PinkhaSharedTorah", targets: ["PinkhaSharedTorah"])],
    dependencies: [
        .package(path: "../PinkhaKit"),
        .package(url: "https://github.com/davidpovarsky/TorahInspectorKit.git",
            revision: "7f1e3a746d523d809ff820d4782cee5b1ca92f93"),
        corpus,
    ],
    targets: [
        .target(name: "PinkhaSharedTorah", dependencies: [
            .product(name: "PinkhaKit", package: "PinkhaKit"),
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
            .product(name: "OtzariaSharedCorpus", package: "Maktabah"),
            .product(name: "OtzariaSharedZayit", package: "Maktabah"),
        ], swiftSettings: [.swiftLanguageMode(.v6)]),
        .testTarget(name: "PinkhaSharedTorahTests", dependencies: [
            "PinkhaSharedTorah",
            .product(name: "PinkhaKit", package: "PinkhaKit"),
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
        ], swiftSettings: [.swiftLanguageMode(.v6)]),
    ]
)
