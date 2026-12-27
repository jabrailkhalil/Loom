#if os(macOS)
import AppKit

func applySystemColors(to colors: inout [String: Ink], dark: Bool) {
    let saved = NSAppearance.current
    if #available(macOS 10.14, *), let appearance = NSAppearance(named: dark ? .darkAqua : .aqua) {
        NSAppearance.current = appearance
    }
    defer { NSAppearance.current = saved }
    for (name, value) in [("systemBlue", NSColor.systemBlue), ("systemTeal", NSColor.systemTeal), ("systemOrange", NSColor.systemOrange), ("systemYellow", NSColor.systemYellow)] {
        guard let color = value.usingColorSpace(.sRGB) else { continue }
        colors[name] = Ink(Double(color.redComponent), Double(color.greenComponent), Double(color.blueComponent))
    }
}
#endif
