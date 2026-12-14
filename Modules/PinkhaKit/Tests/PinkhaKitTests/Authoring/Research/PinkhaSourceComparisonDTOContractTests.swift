import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// Contract-correct controls beside the frozen original IDEA09 fixture.
/// The original failing method and its result remain unchanged.
final class PinkhaSourceComparisonDTOContractTests: XCTestCase {
    private typealias Differences = PinkhaSourceComparisonDifferences

    private struct Fixture: Decodable {
        let document: TorahTextDocument
        let transfer: TorahSourceTransfer
        let requestedSource: TorahSourceReference
    }

    private func fixture(_ name: String, sha256: String) throws -> Fixture {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(), sha256)
        return try JSONDecoder().decode(Fixture.self, from: data)
    }

    private func editions() throws -> (Fixture, Fixture) {
        (try fixture("PinkhaSefariaGenesis126Miqra20261204",
                     sha256: "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114"),
         try fixture("PinkhaSefariaGenesis126Taamei20261204",
                     sha256: "f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f"))
    }

    private func capture(_ fixture: Fixture) throws -> PinkhaCollectedSource {
        let source = fixture.requestedSource
        let item = TorahAssociationItem(id: source.canonicalRef, kind: .ref, role: .context,
            providerID: source.providerID, externalID: source.canonicalRef, canonicalKey: source.canonicalRef,
            labelHe: fixture.document.hebrewRef ?? source.canonicalRef, labelEn: source.canonicalRef)
        return try .init(association: item, excerpt: fixture.transfer,
                         permitsExcerptRetention: true, sourceContext: source)
    }

    private func encoded(_ document: TorahTextDocument) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(document)
    }

    private func patch(_ document: TorahTextDocument,
                       _ change: (inout [String: Any]) -> Void) throws -> TorahTextDocument {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded(document)) as? [String: Any])
        change(&object)
        return try JSONDecoder().decode(TorahTextDocument.self,
            from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
    }

    func testActualOptionalMetadataRetainsNilVersusEmptyInCompleteReviewWitness() throws {
        let (left, right) = try editions()
        let absent = try patch(left.document) { $0.removeValue(forKey: "hebrewSectionRef") }
        let empty = try patch(absent) { $0["hebrewSectionRef"] = "" }
        XCTAssertNil(absent.hebrewSectionRef)
        XCTAssertEqual(empty.hebrewSectionRef, "")
        XCTAssertNotEqual(try encoded(absent), try encoded(empty))
        XCTAssertEqual(Data(absent.rawProviderPayload.utf8), Data(left.document.rawProviderPayload.utf8))
        XCTAssertEqual(Data(empty.rawProviderPayload.utf8), Data(left.document.rawProviderPayload.utf8))

        let pair = Differences.Pair(left: .init(try capture(left)), right: .init(try capture(right)),
                                    leftRetry: 0, rightRetry: 0)
        var presentation = Differences.Presentation()
        let request = try XCTUnwrap(presentation.begin(pair))
        XCTAssertTrue(presentation.complete(request, left: absent, right: right.document))
        let review = try XCTUnwrap(presentation.review(for: pair))
        let row = try XCTUnwrap(review.rows.first)
        XCTAssertEqual(try encoded(review.document(for: .first)), try encoded(absent))
        XCTAssertThrowsError(try review.validatedRow(row.id, pair: pair, left: empty, right: right.document)) {
            XCTAssertEqual($0 as? Differences.Review.Failure, .changedDocument)
        }
        XCTAssertNoThrow(try review.validate(pair: pair, left: absent, right: right.document))
        XCTAssertThrowsError(try review.validate(pair: pair, left: nil, right: right.document)) {
            XCTAssertEqual($0 as? Differences.Review.Failure, .changedDocument)
        }
        XCTAssertEqual(Data(row.first.text.utf8), Data(left.document.segments[0].text.utf8))
    }

    func testRequiredProviderPayloadRejectsMissingAndNullWhileEmptyRemainsExplicit() throws {
        let (left, right) = try editions()
        XCTAssertThrowsError(try patch(left.document) { $0.removeValue(forKey: "rawProviderPayload") }) { error in
            guard case DecodingError.keyNotFound(let key, let context) = error else {
                return XCTFail("Expected original required-key refusal, got \(error)")
            }
            XCTAssertEqual(key.stringValue, "rawProviderPayload")
            XCTAssertTrue(context.codingPath.isEmpty)
        }
        XCTAssertThrowsError(try patch(left.document) { $0["rawProviderPayload"] = NSNull() }) { error in
            guard case DecodingError.valueNotFound(_, let context) = error else {
                return XCTFail("Expected original required-value refusal, got \(error)")
            }
            XCTAssertEqual(context.codingPath.map(\.stringValue), ["rawProviderPayload"])
        }

        let empty = try patch(left.document) { $0["rawProviderPayload"] = "" }
        XCTAssertEqual(empty.rawProviderPayload, "")
        XCTAssertFalse(left.document.rawProviderPayload.isEmpty)
        XCTAssertNotEqual(try encoded(left.document), try encoded(empty))
        let pair = Differences.Pair(left: .init(try capture(left)), right: .init(try capture(right)),
                                    leftRetry: 0, rightRetry: 0)
        var presentation = Differences.Presentation()
        let request = try XCTUnwrap(presentation.begin(pair))
        XCTAssertTrue(presentation.complete(request, left: left.document, right: right.document))
        let review = try XCTUnwrap(presentation.review(for: pair))
        XCTAssertThrowsError(try review.validate(pair: pair, left: empty, right: right.document)) {
            XCTAssertEqual($0 as? Differences.Review.Failure, .changedDocument)
        }
        XCTAssertNoThrow(try review.validate(pair: pair, left: left.document, right: right.document))
    }
}
