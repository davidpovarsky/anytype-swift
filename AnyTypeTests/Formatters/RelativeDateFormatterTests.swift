import XCTest
@testable import Anytype

final class RelativeDateFormatterTests: XCTestCase {

    private let formatter = DateFormatter.relativeDateFormatter

    private var isHebrew: Bool {
        Locale.current.language.languageCode == .hebrew
    }

    func testTomorrow() throws {
        let date = Calendar.current.date(byAdding: .day, value: 1, to: Date())!
        let result = formatter.string(from: date)
        XCTAssertEqual(isHebrew ? "מחר" : "Tomorrow", result)
    }
    
    func testYesterday() throws {
        let date = Calendar.current.date(byAdding: .day, value: -1, to: Date())!
        let result = formatter.string(from: date)
        XCTAssertEqual(isHebrew ? "אתמול" : "Yesterday", result)
    }

    func testToday() throws {
        let date = Date()
        let result = formatter.string(from: date)
        XCTAssertEqual(isHebrew ? "היום" : "Today", result)
    }
    
    func testOldDate() throws {
        let date = try XCTUnwrap(Calendar.current.date(from: DateComponents(year: 2020, month: 8, day: 12)))
        let result = formatter.string(from: date)
        XCTAssertEqual(isHebrew ? "12 באוג׳ 2020" : "12 Aug 2020", result)
    }
    
    func testFutureDate() throws {
        let date = try XCTUnwrap(Calendar.current.date(from: DateComponents(year: 2030, month: 8, day: 12)))
        let result = formatter.string(from: date)
        XCTAssertEqual(isHebrew ? "12 באוג׳ 2030" : "12 Aug 2030", result)
    }
}
