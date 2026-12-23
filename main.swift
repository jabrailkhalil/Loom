import Foundation

final class Layer {}
let layers = [Layer(), Layer()]
let ids = layers.map { ObjectIdentifier($0) }
let reader = ObjectIdentifier(Layer.self)
var log = GPUIMirrorLog()
log.add(reader)
let count = CommandLine.arguments[1] == "burst" ? GPUIMirrorLog.capacity : 64
for index in 0 ..< count { log.touch(ids[index % 2], .place) }
let burst = log.take(reader)
precondition(burst?.count == count)
var sum = 0
let start = DispatchTime.now().uptimeNanoseconds
for _ in 0 ..< 20_000 {
    for index in 0 ..< 64 { log.touch(ids[index % 2], .look) }
    sum += log.take(reader)!.count
    precondition(log.take(reader)!.isEmpty)
}
let elapsed = DispatchTime.now().uptimeNanoseconds - start
precondition(sum == 1_280_000)
precondition(burst?.last?.parts == .place)
print(log.touched.capacity * MemoryLayout<GPUIMirrorLog.Change>.stride, elapsed / 1000)
