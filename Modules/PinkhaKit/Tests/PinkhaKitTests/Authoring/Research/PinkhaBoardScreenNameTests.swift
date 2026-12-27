import Foundation
import XCTest
@testable import PinkhaKit

/// The study board shows a name or a plain text, while search and stored names keep the id.
final class PinkhaBoardScreenNameTests: XCTestCase {
    private let id = "bafyreigq6x2m4k7p5w3t9s8r1v0n6b4c2d7f5h3j1l9z8y6x4w2a"
    private let hebrew = Locale(identifier: "he")
    private let english = Locale(identifier: "en")

    private func item(_ key: String, kind: TorahAssociationKind = .topic, provider: String = "sefaria",
                      labelled: Bool = false) -> TorahAssociationItem {
        .init(id: UUID().uuidString, kind: kind, role: .context, providerID: provider,
              externalID: key, canonicalKey: key, labelHe: labelled ? "שבת" : key,
              labelEn: labelled ? "Shabbat" : nil, createdAt: Date(timeIntervalSince1970: 100))
    }

    private func choice(_ item: TorahAssociationItem) -> PinkhaResearchQuestionTopics.Choice {
        .init(id: .init(providerID: item.providerID, canonicalKey: item.canonicalKey),
              association: item, questionCount: 1)
    }

    func testSourceWithoutANameIsReadableAndStillFoundByItsID() throws {
        let source = try PinkhaCollectedSource(association: item(id, kind: .ref))
        XCTAssertEqual(source.screenTitle(prefersHebrew: true), "מקור ללא שם")
        XCTAssertEqual(source.screenTitle(prefersHebrew: false), "Source without a name")
        XCTAssertEqual(source.title(prefersHebrew: true), id)

        let found = PinkhaSourceComparisonChoice.matching([source], query: id, locale: hebrew)
        XCTAssertEqual(found.map(\.id), [source.id])
        XCTAssertEqual(found.first?.referenceTitle, id)
        XCTAssertEqual(found.first?.screenTitle(locale: hebrew), "מקור ללא שם")
    }

    func testReadableNamesAreShownAsTheyAre() {
        XCTAssertEqual(choice(item(id, labelled: true)).screenLabel(locale: hebrew), "שבת")
        XCTAssertEqual(choice(item("shabbat")).screenLabel(locale: hebrew), "shabbat")
    }

    func testRowsWithAnUnlinkButtonCanBeToldApart() {
        let items = [item(id), item("shabbat", labelled: true), item(String(id.reversed()))]
        XCTAssertEqual(items.map { TorahAssociationDisplayFormatter.screenLabel(for: $0, among: items, locale: hebrew) },
                       ["מקור ללא שם · 1", "שבת", "מקור ללא שם · 2"])
        XCTAssertEqual(TorahAssociationDisplayFormatter.screenLabel(for: items[0], among: [items[0]], locale: hebrew),
                       "מקור ללא שם")
    }

    func testTopicsWithoutANameCanBeToldApart() {
        let other = String(id.reversed())
        let choices = [choice(item(id)), choice(item("shabbat", labelled: true)), choice(item(other)),
                       choice(item(id, provider: "library"))]
        XCTAssertEqual(PinkhaResearchQuestionTopics.Choice.menuLabels(for: choices, locale: hebrew),
                       ["נושא ללא שם · sefaria · 1", "שבת", "נושא ללא שם · sefaria · 2", "נושא ללא שם · library"])
        XCTAssertEqual(choices[0].screenLabel(locale: english), "Topic without a name")
        XCTAssertEqual(choices[0].label(locale: hebrew), id)
    }
}
