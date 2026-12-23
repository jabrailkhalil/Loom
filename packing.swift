import Foundation
import LoomWireBytes
SEGMENT_POLICY
struct Writer {
    var words: ContiguousArray<UInt32>
    var count: Int { words.count }
APPEND_METHOD
}
final class Frame {
    var writer: Writer
    var pixels: [(wordOffset: Int, data: NSData)] = []
    init(_ words: ContiguousArray<UInt32>) { writer = Writer(words: words) }
PACK_METHODS
    func flattened() -> Data { take().reduce(into: Data()) { $0.append($1 as Data) } }
}
@inline(never) func sample(_ frame: Frame, _ pixels: [(wordOffset: Int, data: NSData)], _ count: Int) -> (UInt64, Int) {
    var check = 0
    let start = DispatchTime.now().uptimeNanoseconds
    for i in 0..<count {
        frame.pixels = pixels
        let d = frame.flattened()
        check &+= Int(d[(i &* 89) % d.count])
    }
    return (DispatchTime.now().uptimeNanoseconds - start, check)
}
for (n, splits) in [(0,0), (1,1), (64,4), (8192,0), (8192,64), (65536,0), (65536,128)] {
    let words = ContiguousArray((0..<n).map { UInt32(truncatingIfNeeded: $0 &* 0x794ab177 &+ 0xb9c855dd) })
    let frame = Frame(words)
    let pieces: [(wordOffset: Int,data: NSData)] = (0..<splits).map { ($0*n/max(1,splits), Data(repeating: UInt8($0), count: 21 + $0%8) as NSData) }
    var expected = Data()
    for i in 0...n {
        for p in pieces where p.wordOffset == i { expected.append(p.data as Data) }
        if i<n {
            let w = words[i]
            for j in 0..<4 { expected.append(UInt8(truncatingIfNeeded: w >> (8*j))) }
        }
    }
    frame.pixels = pieces
    let retained = frame.flattened()
    precondition(retained == expected)
    let unpacked = frame.flattened()
    precondition(unpacked.count == 4*n && retained == expected)
    if n < 8000 { continue }
    let count = 8_388_608/n
    let warmup = sample(frame, pieces, 10)
    let pair = sample(frame, pieces, count)
    print("PACK",n,splits,Double(pair.0)/Double(count),warmup.1 + pair.1)
}
