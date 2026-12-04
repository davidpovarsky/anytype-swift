import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaCollectedSourceTitleTests: XCTestCase {
    func testCollectedRangeTitleAndSearchUseVerifiedProviderFormatting() throws {
        let source = try PinkhaCollectedSource(association: providerSource())
        let original = try encoded(source)
        XCTAssertEqual(source.title(prefersHebrew: true), "ברכות ט״ו ע״ב-ט״ז ע״א")
        XCTAssertEqual(source.title(prefersHebrew: false), "Berakhot 15b-16a")

        let displayed = board([source], query: "ט״ו ע״ב")
        XCTAssertEqual(displayed.sources.map(\.id), [source.id])
        XCTAssertEqual(board([source], query: "Berakhot 15b-16a").sources.map(\.id), [source.id])
        XCTAssertEqual(try encoded(source), original)
    }

    func testCustomCollectedTitleIsSearchableWithoutReplacingCanonicalSearch() throws {
        var association = try providerSource()
        association.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "סוגיית תפילה"]
        let labelled = try PinkhaCollectedSource(association: association)
        let ordinary = try PinkhaCollectedSource(association: providerSource())
        let original = try encoded(labelled)

        XCTAssertEqual(labelled.title(prefersHebrew: true), "סוגיית תפילה")
        XCTAssertEqual(labelled.title(prefersHebrew: false), "סוגיית תפילה")
        XCTAssertEqual(board([labelled, ordinary], query: "סוגיית תפילה").sources.map(\.id), [labelled.id])
        XCTAssertEqual(board([labelled, ordinary], query: "Berakhot 15b-16a").sources.map(\.id),
                       [labelled.id, ordinary.id])
        XCTAssertEqual(board([labelled, ordinary], query: "").sources.map(\.id),
                       [labelled.id, ordinary.id])
        XCTAssertEqual(try encoded(labelled), original)
    }

    func testCollectedTitleFallsBackToVerifiedLabelWithoutInventingMissingHebrew() throws {
        var association = try providerSource()
        association.labelEn = nil
        let hebrewOnly = try PinkhaCollectedSource(association: association)
        XCTAssertEqual(hebrewOnly.title(prefersHebrew: false), "ברכות ט״ו ע״ב-ט״ז ע״א")

        association.labelHe = ""
        let unlabelled = try PinkhaCollectedSource(association: association)
        XCTAssertEqual(unlabelled.title(prefersHebrew: true), "Berakhot 15b-16a")
        XCTAssertEqual(unlabelled.title(prefersHebrew: false), "Berakhot 15b-16a")
        XCTAssertEqual(board([unlabelled], query: "Berakhot").sources.map(\.id), [unlabelled.id])
        XCTAssertEqual(unlabelled.association.canonicalKey, "Berakhot 15b-16a")
        XCTAssertEqual(unlabelled.association.providerPayload, association.providerPayload)
    }

    private func board(_ sources: [PinkhaCollectedSource], query: String) -> PinkhaResearchBoardProjection {
        .init(spaceID: "space", sources: sources, questions: [], related: nil, query: query)
    }

    private func providerSource() throws -> TorahAssociationItem {
        // Reuse the accepted original provider fixture, without replaying the
        // formatter's existing methods or introducing another formatter.
        let name = "PinkhaFormatterSefariaBavliRange20261204"
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json"))
        let bytes = try Data(contentsOf: url)
        let payload = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes) as? [String: Any])
        let canonical = try XCTUnwrap(payload["normalized"] as? String)
        return .init(id: name, kind: .ref, role: .sourceQuote, providerID: "sefaria",
                     externalID: canonical, canonicalKey: canonical,
                     labelHe: try XCTUnwrap(payload["hebrew"] as? String), labelEn: canonical,
                     providerPayload: String(decoding: bytes, as: UTF8.self))
    }

    private func encoded(_ source: PinkhaCollectedSource) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = .sortedKeys
        return try encoder.encode(source)
    }
}
