import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchBasketSourceIdentityTests: XCTestCase {
    func testMainBasketFindsActualCapturedEditionProviderAndLicense() throws {
        let sources = try captures()
        let original = try encoded(sources)

        XCTAssertEqual(matches(sources, "Miqra sefaria").map(\.id), [sources[0].id])
        XCTAssertEqual(matches(sources, "Ta'amei Genesis").map(\.id), [sources[1].id])
        XCTAssertEqual(matches(sources, "CC-BY-SA").map(\.id), [sources[0].id])
        XCTAssertEqual(matches(sources, "Public Domain").map(\.id), [sources[1].id])
        XCTAssertEqual(matches(sources, "בראשית SEFARIA").map(\.id), sources.map(\.id))
        XCTAssertTrue(matches(sources, "Miqra Public Domain").isEmpty)
        XCTAssertEqual(try encoded(sources), original)
    }

    func testMissingEditionAndLicenseAreNotInferredFromOpaqueIdentityOrPayload() throws {
        let source = try captures()[0]
        let linkOnly = try PinkhaCollectedSource(association: source.association,
                                                sourceContext: source.sourceContext)
        let old = try XCTUnwrap(source.excerpt)
        let unknown = TorahSourceTransfer(providerID: old.providerID, canonicalRef: old.canonicalRef,
            hebrewRef: old.hebrewRef, sectionRef: old.sectionRef, text: old.text,
            versionTitle: " \n", license: nil, direction: old.direction,
            rawProviderPayload: old.rawProviderPayload, retrievedAt: old.retrievedAt,
            sourceContext: old.sourceContext)
        let unknownCapture = try PinkhaCollectedSource(association: source.association,
            excerpt: unknown, permitsExcerptRetention: true)
        let sources = [linkOnly, unknownCapture]
        let original = try encoded(sources)

        // The retained original identity and payload still describe Miqra, but
        // neither may invent a missing display title, license or saved excerpt.
        XCTAssertNotNil(linkOnly.sourceContext?.editionID)
        XCTAssertEqual(linkOnly.sourceContext, source.sourceContext)
        XCTAssertEqual(unknownCapture.sourceContext, source.sourceContext)
        XCTAssertEqual(matches(sources, "sefaria").map(\.id), sources.map(\.id))
        XCTAssertEqual(matches(sources, "Genesis 1:26").map(\.id), sources.map(\.id))
        XCTAssertTrue(matches(sources, "Miqra").isEmpty)
        XCTAssertTrue(matches(sources, "CC-BY-SA").isEmpty)
        XCTAssertNil(linkOnly.excerpt)
        XCTAssertEqual(unknownCapture.excerpt?.versionTitle, " \n")
        XCTAssertEqual(try encoded(sources), original)
    }

    func testCombinedSearchAndGroupKeepOriginalCaptureOrderAndCustomLabels() throws {
        let captured = try captures()
        var labelledAssociation = captured[0].association
        labelledAssociation.customMetadata = [
            TorahAssociationDisplayFormatter.customLabelKey: "דיון בבריאה",
            "unrelatedFutureField": "retain-this-value"
        ]
        let labelled = try PinkhaCollectedSource(id: captured[0].id, association: labelledAssociation,
            excerpt: captured[0].excerpt, permitsExcerptRetention: true, group: "צלם האדם")
        var second = captured[1]
        second.group = "צלם האדם"
        let otherGroup = try PinkhaCollectedSource(association: captured[0].association,
            group: "סוגיה אחרת", sourceContext: captured[0].sourceContext)
        let sources = [second, labelled, otherGroup]
        let original = try encoded(sources)

        XCTAssertEqual(matches(sources, "sefaria").map(\.id), sources.map(\.id))
        XCTAssertEqual(matches(sources, " \n\t").map(\.id), sources.map(\.id))
        XCTAssertEqual(matches(sources, "sefaria", group: "צלם האדם").map(\.id),
                       [second.id, labelled.id])
        XCTAssertEqual(matches(sources, "דיון Miqra CC-BY-SA", group: "צלם האדם").map(\.id),
                       [labelled.id])
        XCTAssertEqual(matches(sources, "Ta'amei Public Domain", group: "צלם האדם").map(\.id),
                       [second.id])
        XCTAssertTrue(matches(sources, "Miqra", group: "סוגיה אחרת").isEmpty)
        XCTAssertEqual(try encoded(sources), original)
        XCTAssertEqual(labelled.association.customMetadata?["unrelatedFutureField"], "retain-this-value")
    }

    private func matches(_ sources: [PinkhaCollectedSource], _ query: String,
                         group: String = "") -> [PinkhaCollectedSource] {
        PinkhaResearchBoardProjection(spaceID: "basket-source-identity-component",
            sources: sources, questions: [], related: nil, query: query, group: group).sources
    }

    private func captures() throws -> [PinkhaCollectedSource] {
        try ["PinkhaSefariaGenesis126Miqra20261204", "PinkhaSefariaGenesis126Taamei20261204"].map { name in
            // Frozen actual provider captures already accepted by their owner.
            // This new consumer gate makes no network call or provider claim.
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
