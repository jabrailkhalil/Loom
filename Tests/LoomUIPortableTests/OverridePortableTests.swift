import XCTest
@testable import LoomUI

final class OverridePortableTests: XCTestCase {
    func testRecordPersistsBaseAndPendingRequest() throws {
        let versioning = LoomOverrideVersioning(flavour: "test", build: "7", abi: "a", revision: { 42 }, screen: { $0 })
        let date = Date(timeIntervalSince1970: 100)
        let base = versioning.base(id: "chat")
        let record = LoomOverrideRecord(id: "chat", base: base, baseSource: "old", source: "new", request: "Wider",
                                        diff: "+width", created: date, updated: Date(timeIntervalSince1970: 160.1236),
                                        state: .pending, attempts: 2)
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: record.encoded()) as? [String: Any])
        XCTAssertEqual(LoomOverrideBase(json: json["base"]), base)
        XCTAssertEqual(json["state"] as? String, "pending")
        XCTAssertEqual(json["request"] as? String, "Wider")
        XCTAssertEqual(json["attempts"] as? Int, 2)
        XCTAssertEqual((json["created"] as? NSNumber)?.doubleValue, 100)
        XCTAssertEqual((json["updated"] as? NSNumber)?.doubleValue, 160.124)
        let report = record.report
        XCTAssertEqual(report["made"] as? String, "1970-01-01T00:01:40Z")
        XCTAssertEqual(report["changed"] as? String, "1970-01-01T00:02:40Z")
    }

    func testEditingAfterUndoReplacesTheRedoBranch() throws {
        let date = Date(timeIntervalSince1970: 100)
        var history = LoomOverrideHistory(id: "chat", created: date)
        for request in ["A", "B"] {
            history.append(request: request, summary: request, source: request, date: date, base: nil, baseSource: "", diff: "")
        }
        history.current = try history.target(.undo(1))
        XCTAssertEqual(try history.target(.redo(1)), 2)
        history.append(request: "C", summary: "Edit", source: "new", date: date, base: nil, baseSource: "", diff: "")
        XCTAssertEqual(history.numbers, [0, 1, 2])
        XCTAssertEqual(history.requests(upTo: 2), "A\nC")
        XCTAssertEqual(history.version(2)?.source, "new")
        XCTAssertThrowsError(try history.target(.redo(1)))
    }
}
