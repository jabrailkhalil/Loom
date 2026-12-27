#if os(macOS)
import AppKit

func applySystemColors(to colors: inout [String: Ink], dark: Bool) {
    func apply() {
        for (name, value) in [("systemBlue", NSColor.systemBlue), ("systemTeal", NSColor.systemTeal), ("systemOrange", NSColor.systemOrange), ("systemYellow", NSColor.systemYellow)] {
            guard let color = value.usingColorSpace(.sRGB) else { continue }
            colors[name] = Ink(Double(color.redComponent), Double(color.greenComponent), Double(color.blueComponent))
        }
    }
    guard #available(macOS 10.14, *), let appearance = NSAppearance(named: dark ? .darkAqua : .aqua) else { return apply() }
    if #available(macOS 11, *) { return appearance.performAsCurrentDrawingAppearance { apply() } }
    let previous = NSAppearance.current
    NSAppearance.current = appearance
    apply()
    NSAppearance.current = previous
}
#endif
