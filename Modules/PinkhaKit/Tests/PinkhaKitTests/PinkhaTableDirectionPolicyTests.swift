import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaTableDirectionPolicyTests: XCTestCase {
    private let hebrew = Locale(identifier: "he_IL")
    private let english = Locale(identifier: "en_US")

    func testTheTablesOwnTextDecidesInEitherInterfaceLanguage() {
        for locale in [hebrew, english] {
            XCTAssertTrue(PinkhaTableDirectionPolicy.isRightToLeft(
                cellTexts: ["שיטה", "ראיה", "רש״י", "דִּיּוּק לשון המשנה"], locale: locale))
            XCTAssertFalse(PinkhaTableDirectionPolicy.isRightToLeft(
                cellTexts: ["Opinion", "Proof", "Rashi", "The wording"], locale: locale))
        }
    }

    func testOneLongForeignCellDoesNotTurnTheTableAround() {
        XCTAssertTrue(PinkhaTableDirectionPolicy.isRightToLeft(
            cellTexts: ["כתב יד", "נוסח", "מינכן", "Munich, Bayerische Staatsbibliothek, Cod. hebr. 95"],
            locale: english))
    }

    func testWithoutAMajorityTheInterfaceLanguageDecides() {
        for texts in [[], ["", "12", "—"], ["מקור", "Source"]] {
            XCTAssertTrue(PinkhaTableDirectionPolicy.isRightToLeft(cellTexts: texts, locale: hebrew))
            XCTAssertFalse(PinkhaTableDirectionPolicy.isRightToLeft(cellTexts: texts, locale: english))
        }
    }
}
