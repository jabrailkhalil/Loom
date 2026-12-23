import Foundation

func measure() throws {
    let fm = FileManager.default
    let root = fm.temporaryDirectory.appendingPathComponent("loom-attributes-\(UUID().uuidString)").resolvingSymlinksInPath()
    let dir = root.appendingPathComponent("overrides")
    let module = dir.appendingPathComponent("row.loom")
    try fm.createDirectory(at: dir, withIntermediateDirectories: true)
    defer { try? fm.removeItem(at: root) }
    func stamp() throws -> Date? {
        try dir.resourceValues(forKeys: [.contentModificationDateKey]).contentModificationDate
    }
    var same = 0, missing = 0, changed = 0
    for _ in 0..<4 {
        for text in ["first", "new", ""] {
            let previous = try stamp()
            if !text.isEmpty { try Data(text.utf8).write(to: module, options: .atomic) }
            else { try fm.removeItem(at: module) }
            let now = try stamp()
            if previous == nil || now == nil { missing += 1 }
            else if previous == now { same += 1 }
            else { changed += 1 }
            RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.01))
        }
    }
    print("STAMPS changed=\(changed) unchanged=\(same) unavailable=\(missing)")
    do {
        try fm.setAttributes([.modificationDate: Date(timeIntervalSince1970: 1000)], ofItemAtPath: dir.path)
        print("DIRECTORY_SET supported")
    } catch {
        let detail = error as NSError
        print("DIRECTORY_SET domain=\(detail.domain) error=\(detail.code)")
    }
}
try measure()
