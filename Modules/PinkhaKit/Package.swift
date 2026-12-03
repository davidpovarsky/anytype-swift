// swift-tools-version: 6.0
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
        revision: "968893c1eb902b7a78e227cb6df9aa26980f96f2")
}

// Original shared reader is a separate product: existing PinkhaKit consumers
// do not compile a second Otzaria engine merely by using document metadata.
let sharedCorpusDependency: Package.Dependency
if let root = ProcessInfo.processInfo.environment["OTZARIA_SHARED_CORPUS_ROOT"] {
    guard root.hasPrefix("/"), FileManager.default.fileExists(atPath: root + "/Package.swift") else {
        fatalError("OTZARIA_SHARED_CORPUS_ROOT must name the verified original Maktabah checkout.")
    }
    sharedCorpusDependency = .package(name: "Maktabah", path: root)
} else {
    sharedCorpusDependency = .package(url: "https://github.com/davidpovarsky/Maktabah.git",
        revision: "ea148d6551f5068b51070f07a0281affd05fdb92")
}

let package = Package(
    name: "PinkhaKit",
    defaultLocalization: "en",
    platforms: [
        .iOS(.v17),
        .macOS(.v14)
    ],
    products: [
        .library(name: "PinkhaSharedTorah", targets: ["PinkhaSharedTorah"]),
        .library(
            name: "PinkhaKit",
            targets: ["PinkhaKit"]
        ),
    ],
    dependencies: [
        pro02InspectorDependency,
        sharedCorpusDependency
    ],
    targets: [
        .testTarget(name: "PinkhaSharedTorahTests", dependencies: [
            "PinkhaSharedTorah", "PinkhaKit",
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
        ], path: "Tests/PinkhaSharedTorahTests", swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(name: "PinkhaSharedTorah", dependencies: [
            "PinkhaKit",
            .product(name: "TorahInspectorCore", package: "TorahInspectorKit"),
            .product(name: "OtzariaSharedCorpus", package: "Maktabah"),
            .product(name: "OtzariaSharedZayit", package: "Maktabah"),
        ], path: "Sources/PinkhaSharedTorah", swiftSettings: [.swiftLanguageMode(.v6)]),
        .target(
            name: "PinkhaKit",
            dependencies: [
                .product(name: "TorahInspectorCore", package: "TorahInspectorKit")
            ],
            path: "Sources/PinkhaKit",
            resources: [.process("Editor/Resources")],
            swiftSettings: [
                .swiftLanguageMode(.v6)
            ]
        ),
        .testTarget(
            name: "PinkhaKitTests",
            dependencies: [
                "PinkhaKit",
                .product(name: "TorahInspectorCore", package: "TorahInspectorKit")
            ],
            path: "Tests/PinkhaKitTests",
            resources: [
                .process("Torah/Fixtures")
            ],
            swiftSettings: [
                .swiftLanguageMode(.v6)
            ]
        ),
    ]
)
