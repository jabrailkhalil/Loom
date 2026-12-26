// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "LoomPortableChecks",
    platforms: [.macOS(.v10_13)],
    dependencies: [.package(path: "../app")],
    targets: [
        .testTarget(
            name: "LoomUIPortableTests",
            dependencies: [
                .product(name: "LoomUI", package: "app"),
                .product(name: "LoomCore", package: "app"),
                .product(name: "LoomCompiler", package: "app"),
                .product(name: "LoomNavigation", package: "app"),
                .product(name: "LoomSpelling", package: "app"),
                .product(name: "LoomTools", package: "app"),
                .product(name: "LoomCoreAnimation", package: "app"),
                .product(name: "LoomGeometry", package: "app")
            ],
            swiftSettings: [.define("LOOM_PORTABLE")]
        )
    ]
)
