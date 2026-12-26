
let portableTestGraph: Set<String> = [
    "LoomUIPortableTests", "LoomUI", "LoomCore", "LoomCompiler", "LoomNavigation",
    "LoomTools", "LoomSpelling", "LoomGeometry", "LoomCoreAnimation", "LoomWireBytes",
    "LoomGame", "LoomPortableSIMD", "LoomSIMD", "LoomTiledImport", "LoomAsepriteImport",
    "LoomLayoutPlans", "LoomPlans", "loom-plans", "LoomBenchSupport"
]
package.targets = package.targets.filter { portableTestGraph.contains($0.name) }
package.products = [.library(name: "LoomUI", targets: ["LoomUI"]), .executable(name: "loom-plans", targets: ["loom-plans"])]
