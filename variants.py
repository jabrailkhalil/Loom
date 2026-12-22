from pathlib import Path
src = Path("base.swift").read_text()
line = "        LoomWireBytes.appendWords(Array(words[range]), to: &data)"
assert src.count(line) == 1
for key, keybody in {
    "span": """        if #available(macOS 10.14.4, *) {
            let source = words.span.extracting(range)
            let start = data.count
            data.count += source.count * 4
            var buffer = data.mutableSpan
            for i in 0..<source.count {
                let word = source[i]
                let index = start + i * 4
                buffer[index] = UInt8(truncatingIfNeeded: word)
                buffer[index + 1] = UInt8(truncatingIfNeeded: word >> 8)
                buffer[index + 2] = UInt8(truncatingIfNeeded: word >> 16)
                buffer[index + 3] = UInt8(truncatingIfNeeded: word >> 24)
            }
            return
        }""",
    "slice": """        if #available(macOS 10.14.4, *) {
            var index = data.count
            data.count += range.count * 4
            var buffer = data.mutableSpan
            for word in words[range] {
                buffer[index] = UInt8(truncatingIfNeeded: word)
                buffer[index + 1] = UInt8(truncatingIfNeeded: word >> 8)
                buffer[index + 2] = UInt8(truncatingIfNeeded: word >> 16)
                buffer[index + 3] = UInt8(truncatingIfNeeded: word >> 24)
                index += 4
            }
            return
        }""",
}.items():
    decl = keybody+"\n"+line
    Path(key+".swift").write_text(src.replace(line, decl))
    if key == 'span':
        decl = decl.replace("start + i * 4", "start &+ (i &* 4)").replace("index + ", "index &+ ")
        Path("fixed.swift").write_text(src.replace(line, decl))
