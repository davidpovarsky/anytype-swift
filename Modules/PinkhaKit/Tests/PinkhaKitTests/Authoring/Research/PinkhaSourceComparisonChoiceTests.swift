import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaSourceComparisonChoiceTests: XCTestCase {
    func testActualCapturedEditionsRemainDistinctChoicesWithOriginalAttribution() throws {
        let sources = try captures()
        let original = try encoded(sources)
        let choices = PinkhaSourceComparisonChoice.matching(sources, query: "", locale: Locale(identifier: "he"))

        XCTAssertEqual(choices.map(\.id), sources.map(\.id))
        XCTAssertEqual(choices.map(\.canonicalReference), ["Genesis 1:26", "Genesis 1:26"])
        XCTAssertEqual(choices[0].referenceTitle, choices[1].referenceTitle)
        XCTAssertEqual(choices.map(\.versionTitle),
                       ["Miqra according to the Masorah", "Tanach with Ta'amei Hamikra"])
        XCTAssertEqual(choices.map(\.providerID), ["sefaria", "sefaria"])
        XCTAssertEqual(choices.map(\.license), ["CC-BY-SA", "Public Domain"])
        XCTAssertNotEqual(choices[0].id, choices[1].id)
        for (choice, source) in zip(choices, sources) {
            XCTAssertEqual(choice.excerpt.map { Data($0.utf8) }, source.excerpt.map { Data($0.text.utf8) })
        }
        XCTAssertEqual(try encoded(sources), original)
    }

    func testEditionAndReferenceSearchKeepsNativeOrderAndCaptureIdentity() throws {
        let sources = try captures()
        let selectedID = sources[1].id
        let locale = Locale(identifier: "he")
        XCTAssertEqual(PinkhaSourceComparisonChoice.matching(sources, query: "Miqra Genesis", locale: locale).map(\.id),
                       [sources[0].id])
        XCTAssertEqual(PinkhaSourceComparisonChoice.matching(sources, query: "Ta'amei", locale: locale).map(\.id),
                       [selectedID])
        XCTAssertEqual(PinkhaSourceComparisonChoice.matching(sources, query: "בראשית sefaria", locale: locale).map(\.id),
                       sources.map(\.id))
        XCTAssertEqual(PinkhaSourceComparisonChoice.matching(sources, query: " \n\t", locale: locale).map(\.id),
                       sources.map(\.id))
        XCTAssertTrue(PinkhaSourceComparisonChoice.matching(sources, query: "missing-edition", locale: locale).isEmpty)
    }

    func testMissingCapturedTitleIsNotInferredFromOpaqueEditionIdentity() throws {
        let source = try captures()[0]
        let linkOnly = try PinkhaCollectedSource(association: source.association,
                                                sourceContext: source.sourceContext)
        let choice = PinkhaSourceComparisonChoice(source: linkOnly, locale: Locale(identifier: "en"))
        XCTAssertNil(choice.versionTitle)
        XCTAssertNil(choice.excerpt)
        XCTAssertNil(choice.license)
        XCTAssertEqual(choice.id, linkOnly.id)
        XCTAssertEqual(choice.canonicalReference, source.association.canonicalKey)
        XCTAssertNotNil(linkOnly.sourceContext?.editionID)

        let old = try XCTUnwrap(source.excerpt)
        let missingTitle = TorahSourceTransfer(providerID: old.providerID, canonicalRef: old.canonicalRef,
            hebrewRef: old.hebrewRef, sectionRef: old.sectionRef, text: old.text,
            versionTitle: " \n", license: old.license, direction: old.direction,
            rawProviderPayload: old.rawProviderPayload, retrievedAt: old.retrievedAt,
            sourceContext: old.sourceContext)
        let captured = try PinkhaCollectedSource(association: source.association,
            excerpt: missingTitle, permitsExcerptRetention: true)
        let unknown = PinkhaSourceComparisonChoice(source: captured, locale: Locale(identifier: "he"))
        XCTAssertNil(unknown.versionTitle)
        XCTAssertEqual(unknown.excerpt.map { Data($0.utf8) }, Data(old.text.utf8))
        XCTAssertEqual(captured.excerpt?.versionTitle, " \n")
        XCTAssertEqual(captured.sourceContext, source.sourceContext)
    }

    func testCustomReferenceLabelRemainsSearchableAlongsideActualEditionAndCanonicalRef() throws {
        let source = try captures()[0]
        var association = source.association
        association.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "דיון בבריאה"]
        let labelled = try PinkhaCollectedSource(id: source.id, association: association,
            excerpt: source.excerpt, permitsExcerptRetention: true, group: "צלם האדם")
        let original = try encoded([labelled])
        for locale in [Locale(identifier: "he"), Locale(identifier: "en")] {
            let choice = PinkhaSourceComparisonChoice(source: labelled, locale: locale)
            XCTAssertEqual(choice.referenceTitle, "דיון בבריאה")
            XCTAssertEqual(choice.versionTitle, source.excerpt?.versionTitle)
            for query in ["דיון בבריאה", "Genesis 1:26", "Miqra", "צלם האדם"] {
                XCTAssertEqual(PinkhaSourceComparisonChoice.matching([labelled], query: query, locale: locale).map(\.id),
                               [source.id])
            }
        }
        XCTAssertEqual(try encoded([labelled]), original)
    }

    private func captures() throws -> [PinkhaCollectedSource] {
        try ["PinkhaSefariaGenesis126Miqra20261204", "PinkhaSefariaGenesis126Taamei20261204"].map { name in
            // These are the accepted actual-provider fixtures. This new consumer
            // test neither recaptures them nor repeats repository acceptance.
            let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json"))
            let fixture = try JSONDecoder().decode(CaptureFixture.self, from: Data(contentsOf: url))
            let transfer = fixture.transfer
            let association = TorahAssociationItem(id: name, kind: .ref, role: .sourceQuote,
                providerID: transfer.providerID, externalID: transfer.canonicalRef,
                canonicalKey: transfer.canonicalRef, labelHe: transfer.hebrewRef ?? "",
                labelEn: transfer.canonicalRef, providerPayload: transfer.rawProviderPayload)
            return try PinkhaCollectedSource(association: association, excerpt: transfer,
                                             permitsExcerptRetention: true)
        }
    }

    private func encoded(_ sources: [PinkhaCollectedSource]) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = .sortedKeys
        return try encoder.encode(sources)
    }

    private struct CaptureFixture: Decodable { let transfer: TorahSourceTransfer }
}
