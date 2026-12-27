#if os(macOS)
import AppKit

enum SystemColors {
    static func apply(to colors: inout [String: Ink], dark: Bool) {
        guard #available(macOS 11, *) else { return }
        let system: [String: NSColor] = ["systemBlue": .systemBlue, "systemTeal": .systemTeal, "systemOrange": .systemOrange, "systemYellow": .systemYellow]
        NSAppearance(named: dark ? .darkAqua : .aqua)?.performAsCurrentDrawingAppearance {
            for (name, value) in system {
                guard let color = value.usingColorSpace(.sRGB) else { continue }
                colors[name] = Ink(Double(color.redComponent), Double(color.greenComponent), Double(color.blueComponent))
            }
        }
    }
}
#endif
