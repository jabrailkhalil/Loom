import Foundation

func stage(_ name: String) {
    FileHandle.standardError.write(Data((name + "\n").utf8))
}

let mode = CommandLine.arguments[1]
let name = CommandLine.arguments[2]
let month = Int(CommandLine.arguments[3])!
let day = Int(CommandLine.arguments[4])!
let zone = TimeZone(identifier: name)!
var calendar = Calendar(identifier: .gregorian)
calendar.timeZone = zone
let locale = Locale(identifier: "en_US")

func formatter(_ time: DateFormatter.Style) -> DateFormatter {
    let f = DateFormatter()
    f.locale = locale
    if mode == "named" { f.timeZone = zone }
    f.dateStyle = .medium
    f.timeStyle = time
    return f
}

let full = formatter(.short)
let written = formatter(.none)
for offset in [0, 1, -1, 3] {
    stage("calendar \(offset)")
    let date = calendar.date(from: DateComponents(year: 2026, month: month, day: day + offset, hour: 15))!
    if mode == "offset" {
        let clock = TimeZone(secondsFromGMT: zone.secondsFromGMT(for: date))!
        full.timeZone = clock
        written.timeZone = clock
    }
    stage("short \(offset)")
    let label = full.string(from: date)
    stage("date \(offset)")
    let prefix = written.string(from: date)
    precondition(!prefix.isEmpty && label.contains(prefix))
    print(name, offset, label)
}
stage("complete")
