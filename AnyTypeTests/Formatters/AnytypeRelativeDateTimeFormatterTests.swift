import XCTest
@testable import Anytype

final class AnytypeRelativeDateTimeFormatterTests: XCTestCase {

    private let formatter = AnytypeRelativeDateTimeFormatter()

    private var isHebrew: Bool {
        Locale.current.language.languageCode == .hebrew
    }

    func testTomorrow() throws {
        let date = Calendar.current.date(byAdding: .day, value: 1, to: Date())!
        let result = formatter.localizedString(for: date, relativeTo: Date())
        XCTAssertEqual(isHebrew ? "מחר" : "Tomorrow", result)
    }
    
    func testYesterday() throws {
        let date = Calendar.current.date(byAdding: .day, value: -1, to: Date())!
        let result = formatter.localizedString(for: date, relativeTo: Date())
        XCTAssertEqual(isHebrew ? "אתמול" : "Yesterday", result)
    }

    func testToday() throws {
        let date = Date()
        let result = formatter.localizedString(for: date, relativeTo: Date())
        XCTAssertEqual(isHebrew ? "היום" : "Today", result)
    }
    
    func test7DaysAgo() throws {
        let date = Calendar.current.date(byAdding: .day, value: -7, to: Date())!
        let result = formatter.localizedString(for: date, relativeTo: Date())
        XCTAssertEqual(isHebrew ? "7 ימים" : "Previous 7 days", result)
    }
    
    func test14DaysAgo() throws {
        let date = Calendar.current.date(byAdding: .day, value: -14, to: Date())!
        let result = formatter.localizedString(for: date, relativeTo: Date())
        XCTAssertEqual(isHebrew ? "14 ימים" : "Previous 14 days", result)
    }
    
    func testMonth() throws {
        let someDate = Date(timeIntervalSince1970: 748439750.379512)
        let someDatePlus31days = Date(timeIntervalSince1970: 745761350.379514)
        let result = formatter.localizedString(for: someDatePlus31days, relativeTo: someDate)
        XCTAssertEqual(isHebrew ? "אוגוסט" : "August", result)
    }
    
    func testMonthAndYear() throws {
        let date = try XCTUnwrap(Calendar.current.date(from: DateComponents(year: 1970, month: 1, day: 15)))
        let result = formatter.localizedString(for: date, relativeTo: Date())
        XCTAssertEqual(isHebrew ? "ינואר 1970" : "January 1970", result)
    }
    
    func testFutureDate() throws {
        let date = Calendar.current.date(byAdding: .year, value: 6, to: Date())!
        let result = formatter.localizedString(for: date, relativeTo: Date())
        XCTAssertEqual(isHebrew ? "בעוד שש שנים" : "In six years", result)
    }
}
