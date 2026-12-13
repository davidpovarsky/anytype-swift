import Foundation
import XCTest
import CryptoKit
import TorahInspectorCore
@testable import PinkhaKit

/// Additional coverage for the Request qualification boundary. The original
/// Core22, QuotePlan and insertion fixtures remain unchanged.
@MainActor
final class PinkhaQuoteRequestEditionQualificationTests: XCTestCase {
    private struct Fixture: Decodable { let transfer: TorahSourceTransfer }

    private func capture(provider: String = "sefaria", editionID: String) throws -> PinkhaCollectedSource {
        let name = "PinkhaSefariaGenesis126Miqra20261204"
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(),
                       "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114")
        let original = try JSONDecoder().decode(Fixture.self, from: data).transfer
        var fields = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(original))
            as? [String: Any])
        var context = try XCTUnwrap(fields["sourceContext"] as? [String: Any])
        fields["providerID"] = provider
        context["providerID"] = provider
        context["editionID"] = editionID
        fields["sourceContext"] = context
        let transfer = try JSONDecoder().decode(TorahSourceTransfer.self,
            from: JSONSerialization.data(withJSONObject: fields, options: [.sortedKeys]))
        let association = TorahAssociationItem(kind: .ref, role: .context,
            providerID: provider, externalID: transfer.canonicalRef, canonicalKey: transfer.canonicalRef,
            labelHe: transfer.hebrewRef ?? "", labelEn: transfer.canonicalRef)
        return try .init(association: association, excerpt: transfer, permitsExcerptRetention: true,
                         sourceContext: transfer.sourceContext)
    }

    private func bytes(_ transfer: TorahSourceTransfer) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(transfer)
    }

    func testUnavailableSefariaEditionsStayReadableWithoutBecomingRequests() throws {
        let editions = [
            "edition-A",
            #"{"language":"he","title":"Miqra"}"#,
            #"{"language":"he","title":"Miqra","family":"hebrew|fallback"}"#,
            #"{"language":"","title":"Miqra","family":"hebrew"}"#,
            #"{"language":"he","title":"Miqra|fallback","family":"hebrew"}"#
        ]
        for edition in editions {
            let source = try capture(editionID: edition)
            let original = try bytes(try XCTUnwrap(source.excerpt))
            XCTAssertNotNil(source.capturedDocument)
            XCTAssertEqual(try source.readingSelection().sourceContext?.editionID, edition)
            XCTAssertEqual(try bytes(source.transferForInsertion()), original)
            XCTAssertThrowsError(try PinkhaSourceComparisonInsertion.Request(source: source)) {
                XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
            }
            XCTAssertEqual(try bytes(try XCTUnwrap(source.excerpt)), original)
        }
    }

    func testOtherProvidersKeepTheirOriginalOpaqueEditionIdentity() throws {
        for provider in ["otzaria", "original-other-provider"] {
            let source = try capture(provider: provider, editionID: "edition-A")
            let original = try bytes(source.transferForInsertion())
            let request = try PinkhaSourceComparisonInsertion.Request(source: source)
            XCTAssertEqual(try bytes(request.transfer), original)
            XCTAssertEqual(request.transfer.sourceContext?.editionID, "edition-A")
            XCTAssertTrue(request.matches(source))
        }
    }
}
