from pathlib import Path
trial = Path("head.swift").read_text()
Path("bytes.swift").write_text(trial + """
var state = UInt64(0xf3724ac29)
func number(_ upper: Int) -> Int {
    state = state &* 6364136223846793005 &+ 1
    return Int(state >> 32) % upper
}
var retained = [(Data, Data)]()
for t in 0..<10000 {
    let count = number(1024)
    let words = ContiguousArray((0..<count).map { _ in UInt32(number(1 << 32)) })
    let frame = Frame(words)
    let points = (0..<number(24)).map { _ in number(count + 1) }.sorted()
    var expected = Data()
    var offset = 0
    for i in 0...count {
        while offset < points.count && points[offset] == i {
            let part = Data(repeating: UInt8(truncatingIfNeeded: offset), count: number(21))
            frame.pixels.append((i,part as NSData))
            expected.append(part)
            offset += 1
        }
        if i<count {
            let word = words[i]
            for j in 0..<4 { expected.append(UInt8(truncatingIfNeeded: word >> (8*j))) }
        }
    }
    let bytes = frame.flattened()
    precondition(bytes == expected)
    if t % 64 == 0 { retained.append((bytes,expected)) }
    precondition(frame.flattened().count == count*4)
}
precondition(retained.allSatisfy{$0.0 == $0.1})
print("STRESS",10000,retained.count)
""")
